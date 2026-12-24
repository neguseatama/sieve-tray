"""The offline viewer and the preview's math rendering.

The viewer renders an in-memory HTML string in an in-app WebEngine
surface and keeps its constraint set itself: JavaScript stays dead, no
request reaches the network, the context menu stays closed, a second
set_html replaces the first, and an environment without QtWebEngine
reports the component unusable instead of raising.  The MathML sample
paints a solid horizontal run (the fraction bar) that the raw-text
version of the same formula does not have.  A link click never
navigates: the page hook refuses the navigation and the link target
surfaces through link_activated, the in-page anchors included, and the
scroll position rides over to the next document without any page
script.

The pure side runs without Qt: the math switch in render_preview swaps
the rendered math elements for the engine's MathML (the output stays
byte-identical when the switch is off), and the engine agreement check
pins the conversion to sieve_notes alone.  The screen checks ride the
real inputs: QTest mouse clicks for the pane's links, the page's own
scroll signal for the scroll positions, and the real triggered()
emissions for the menu check.

The fixed sample page lives in tests/fixed_viewer_html.py.  The
offscreen headless runs carry the Chromium flags the environment needs
through QTWEBENGINE_CHROMIUM_FLAGS; desktop runs keep their own flags.
"""

import os
import re
import socket
import sys

import pytest

if (os.environ.get("QT_QPA_PLATFORM") == "offscreen"
        and "QTWEBENGINE_CHROMIUM_FLAGS" not in os.environ):
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--no-sandbox --disable-gpu --disable-dev-shm-usage")

import sieve_notes
import sieve_tray_editor as editor
import sieve_tray_viewer
from sieve_tray_viewer import CSP_META, OfflineViewer, insert_csp_meta
from fixed_viewer_html import FIXED_HTML
from test_v1_4_scan import _require_qt
from test_pv_2_10_0 import _sample_vault, _shown_page

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

# the positioned variant of the sample link (the plain sample's link
# sits in the text flow; the click needs a known spot on screen)
POSITIONED_LINK_HTML = (
    '<html><body style="margin:0">'
    '<a href="ideas/plan.md" style="position:absolute;left:4px;top:4px">'
    "計画</a><p>本文の段落です。</p></body></html>")

# the in-page anchor sample: the anchor goes to the page hook through
# the component's own rewrite (a bare #href would jump without a hook)
POSITIONED_ANCHOR_HTML = (
    '<html><body style="margin:0">'
    '<a href="#x" style="position:absolute;left:4px;top:4px">go</a>'
    + "".join("<p>段落 %d です。</p>" % i for i in range(60))
    + '<span id="x" style="position:absolute;left:0;top:600px;'
      'width:0;height:0"></span>'
    "</body></html>")

LONG_HTML = (
    "<html><body>"
    + "".join("<p>段落 %d です。これは十分に長い本文の一部です。</p>" % i
              for i in range(120))
    + "</body></html>")

LONG_HTML_OTHER = (
    "<html><body>"
    + "".join("<p>別の段落 %d です。ここも長い本文の続きです。</p>" % i
              for i in range(120))
    + "</body></html>")

# the math note the engine values ride (the same text on both sides of
# the engine agreement check)
MATH_NOTE = (
    "# 数式\n\n"
    "インラインは $x^2$ と $\\alpha_1$ です。\n\n"
    "$$\n"
    "\\frac{a}{b}\n"
    "$$\n\n"
    "未対応は $\\foo{x}$ です。\n")

# the unicode display the three convertible formulas ride since 2.41.0
# (the engine's own latex_to_unicode values, the display never carries
# the code) and the verbatim element for the refused one
UNICODE_X2 = '<code class="preview-math-inline">x²</code>'
UNICODE_ALPHA = '<code class="preview-math-inline">α₁</code>'
UNICODE_BLOCK = '<div class="preview-math-block">a/b</div>'
RAW_ELEMENTS = (
    '<code class="preview-math-inline">$x^2$</code>',
    '<code class="preview-math-inline">$\\alpha_1$</code>',
    '<pre class="preview-math">$$\n\\frac{a}{b}\n$$</pre>',
    '<code class="preview-math-inline">$\\foo{x}$</code>')


def _require_viewer():
    _require_qt()
    if not sieve_tray_viewer.available():
        pytest.skip("QtWebEngine unusable in this environment")


def _pump(ready, limit=1500):
    """Bounded pump with no clock reads (the suite's established shape)."""
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    assert app is not None
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


def _settle(app, tenths):
    """Pump a fixed number of tenths so the compositor keeps up."""
    from PySide6.QtCore import QThread
    for _ in range(tenths):
        app.processEvents()
        QThread.msleep(10)


def _plain_text(page):
    out = {}
    page.toPlainText(lambda text: out.__setitem__("text", text))
    assert _pump(lambda: "text" in out, limit=300)
    return out["text"]


def _scroll_down(page, view, rounds=40):
    """Real wheel events and real keys to the render widget until the
    page scrolls - the closed loop reads the page's own scroll signal,
    no script runs.  The compositor attaches its input widget after the
    load, so the widget is re-read each round, and every round pumps a
    few tenths so the compositor catches up before the next read."""
    from PySide6.QtCore import QThread
    app = QApplication.instance()
    view.setFocus()
    for _ in range(rounds):
        proxy = view.focusProxy()
        if proxy is None:
            app.processEvents()
            continue
        event = QWheelEvent(QPointF(60.0, 60.0), QPointF(60.0, 60.0),
                            QPoint(0, 0), QPoint(0, -120),
                            Qt.MouseButton.NoButton,
                            Qt.KeyboardModifier.NoModifier,
                            Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(proxy, event)
        for _ in range(6):
            app.processEvents()
            QThread.msleep(10)
        if page.scrollPosition().y() > 40:
            return page.scrollPosition().y()
        QTest.keyClick(proxy, Qt.Key.Key_PageDown)
        for _ in range(8):
            app.processEvents()
            QThread.msleep(10)
        if page.scrollPosition().y() > 40:
            return page.scrollPosition().y()
    return page.scrollPosition().y()


@pytest.fixture()
def viewer():
    _require_viewer()
    v = OfflineViewer()
    v.resize(420, 320)
    v.show()
    yield v
    v.close()
    # the page rides the view's destruction (the viewer widget's own
    # deleteLater takes both together) - an explicit page deleteLater
    # first would leave the view holding a dead page through its own
    # destructor
    v.deleteLater()
    app = QApplication.instance()
    app.processEvents()


def _load(viewer_obj, html, settle_tenths=60):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    state = {"loaded": False}
    viewer_obj._view.page().loadFinished.connect(
        lambda ok: state.__setitem__("loaded", True))
    viewer_obj.set_html(html)
    assert _pump(lambda: state["loaded"]), "loadFinished did not arrive"
    _settle(app, settle_tenths)


def _grab(viewer_obj):
    return viewer_obj._view.grab().toImage()


def _gray_rows(image):
    """Per-pixel luminance rows (plain lists) out of a QImage."""
    bits = bytes(image.constBits())
    width, stride = image.width(), image.bytesPerLine()
    rows = []
    for y in range(image.height()):
        line = bits[y * stride:(y + 1) * stride]
        rows.append([
            (line[4 * x + 2] * 299 + line[4 * x + 1] * 587
             + line[4 * x] * 114) // 1000
            for x in range(width)
        ])
    return rows


def _stats(rows, threshold=110):
    dark = sum(1 for row in rows for value in row if value < threshold)
    longest = 0
    for row in rows:
        run = 0
        for value in row:
            run = run + 1 if value < threshold else 0
            if run > longest:
                longest = run
    return dark, longest


def _dark_bands(rows, threshold=110):
    """Vertical dark bands as (y0, y1, x-set) triples."""
    bands = []
    current = None
    for y, row in enumerate(rows):
        xs = {x for x, value in enumerate(row) if value < threshold}
        if xs:
            if current is None:
                current = [y, y, xs]
            else:
                current[1] = y
                current[2] |= xs
        else:
            if current is not None:
                bands.append(current)
                current = None
    if current is not None:
        bands.append(current)
    return bands


def _stacked_band_count(bands, window=60, common=6):
    """How many dark bands share one x-slice inside a vertical window.

    A stacked fraction paints its numerator, its bar and its
    denominator as separate bands over the same columns; plain text
    lines paint one band per line and stay far apart.
    """
    best = 0
    for index, (y0, _y1, xs0) in enumerate(bands):
        count = 1
        for ya, _yb, xs in bands[index + 1:]:
            if ya - y0 > window:
                break
            if len(xs0 & xs) >= common:
                count += 1
        best = max(best, count)
    return best


def _first_text_point(view, rounds=40):
    """The viewport point inside the first text run: the leftmost dark
    column of the first band, a few pixels in (the run opens the line,
    so the left edge sits on its first glyph).  The grab is pumped
    until the compositor paints - the paint trails the load."""
    from PySide6.QtCore import QThread
    app = QApplication.instance()
    for _ in range(rounds):
        bands = _dark_bands(_gray_rows(view.grab().toImage()))
        if bands:
            y0, y1, xs = bands[0]
            left = min(xs)
            return QPoint(left + 3, (y0 + y1) // 2)
        app.processEvents()
        QThread.msleep(100)
    raise AssertionError("the page paints nothing")


# ---------------------------------------------------------------------------
# 1. the pure insertion and the availability probe (no WebEngine needed)
# ---------------------------------------------------------------------------

def test_csp_insertion_is_the_one_change():
    _require_qt()
    assert insert_csp_meta(FIXED_HTML) == FIXED_HTML.replace(
        "<head>", "<head>" + CSP_META)
    assert insert_csp_meta("<p>no head</p>").startswith("<meta")


def test_available_is_false_without_webengine(monkeypatch):
    _require_qt()
    monkeypatch.setitem(sys.modules, "PySide6.QtWebEngineWidgets", None)
    monkeypatch.setitem(sys.modules, "PySide6.QtWebEngineCore", None)
    assert sieve_tray_viewer.available() is False


# ---------------------------------------------------------------------------
# 2. the constraint set (real loads, real clicks)
# ---------------------------------------------------------------------------

def test_javascript_stays_dead(viewer):
    _load(viewer, '<html><head><title>t</title></head><body>'
                  '<script>document.title="js"</script>'
                  '<p>marker</p></body></html>')
    assert viewer._view.page().title() == "t"


def test_no_remote_connections(viewer):
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(4)
    listener.setblocking(False)
    try:
        port = listener.getsockname()[1]
        _load(viewer, (
            f'<html><head><link rel="stylesheet" '
            f'href="http://127.0.0.1:{port}/x.css"></head><body>'
            f'<img src="http://127.0.0.1:{port}/x.png">'
            f'<p>marker</p></body></html>'), settle_tenths=80)
        hits = []
        while True:
            try:
                conn, _ = listener.accept()
                hits.append(conn)
                conn.close()
            except BlockingIOError:
                break
        assert hits == []
    finally:
        listener.close()


def test_link_mechanism_emits_and_blocks(viewer):
    """The page hook: a link navigation is refused, surfaces once."""
    from PySide6.QtCore import QUrl
    from PySide6.QtWebEngineCore import QWebEnginePage
    hits = []
    viewer.link_activated.connect(hits.append)
    accepted = viewer._page.acceptNavigationRequest(
        QUrl("ideas/plan.md"),
        QWebEnginePage.NavigationType.NavigationTypeLinkClicked, True)
    assert accepted is False
    assert hits == ["ideas/plan.md"]


def test_scheme_path_delivers_the_link(viewer):
    """A real click on the sample link: the page hook refuses the
    navigation, the link target surfaces, the page stays."""
    _load(viewer, POSITIONED_LINK_HTML)
    hits = []
    viewer.link_activated.connect(hits.append)
    page = viewer._view.page()
    target = viewer._view.focusProxy() or viewer._view
    QTest.mouseClick(target, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, QPoint(14, 14))
    assert _pump(lambda: len(hits) >= 1, limit=300), "no link signal"
    assert len(hits) == 1
    assert "ideas/plan.md" in hits[0]
    assert page.url().scheme() == "sieve-viewer"
    assert "計画" in _plain_text(page)


def test_in_page_anchor_click_stays_and_signals(viewer):
    """A real click on an in-page anchor: no jump, the same signal, the
    page stays where it was."""
    _load(viewer, POSITIONED_ANCHOR_HTML)
    hits = []
    viewer.link_activated.connect(hits.append)
    page = viewer._view.page()
    before_y = page.scrollPosition().y()
    target = viewer._view.focusProxy() or viewer._view
    QTest.mouseClick(target, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, QPoint(14, 14))
    assert _pump(lambda: len(hits) >= 1, limit=300), "no link signal"
    assert hits[-1].endswith("#x")
    _settle(QApplication.instance(), 30)
    assert page.scrollPosition().y() == before_y
    # the page never moved to the anchor: the viewer's own load url
    # stays on screen (whatever canonical form the browser keeps it in)
    url_text = page.url().toString()
    assert page.url().scheme() == "sieve-viewer"
    assert "#x" not in url_text
    assert "pv-restore" in url_text


def test_mathml_paints_the_fraction(viewer):
    code_html = re.sub(r"<math.*?</math>", "<code>x^2</code>",
                       FIXED_HTML, count=1)
    code_html = re.sub(r"<math.*?</math>", "<code>\\frac{a}{b}</code>",
                       code_html, count=1)
    _load(viewer, FIXED_HTML, settle_tenths=90)
    math_image = _grab(viewer)
    _load(viewer, code_html, settle_tenths=90)
    code_image = _grab(viewer)
    math_dark, _ = _stats(_gray_rows(math_image))
    code_dark, _ = _stats(_gray_rows(code_image))
    assert math_dark > 200, math_dark
    assert code_dark > 200, code_dark
    assert bytes(math_image.constBits()) != bytes(code_image.constBits())
    # the fraction paints as three stacked bands over the same columns
    # (numerator, bar, denominator); the raw text paints one band a line
    math_stacked = _stacked_band_count(_dark_bands(_gray_rows(math_image)))
    code_stacked = _stacked_band_count(_dark_bands(_gray_rows(code_image)))
    assert math_stacked >= 3, math_stacked
    assert code_stacked < math_stacked, (code_stacked, math_stacked)


def test_no_context_menu(viewer):
    _load(viewer, FIXED_HTML)
    view = viewer._view
    target = view.focusProxy() or view
    QTest.mouseClick(target, Qt.MouseButton.RightButton,
                     Qt.KeyboardModifier.NoModifier, QPoint(30, 30))
    QApplication.instance().processEvents()
    assert QApplication.activePopupWidget() is None


def test_set_html_replaces(viewer):
    _load(viewer, FIXED_HTML)
    _load(viewer, "<html><body><p>second marker</p></body></html>")
    text = _plain_text(viewer._view.page())
    assert "second marker" in text
    assert "計画" not in text


def test_scroll_position_rides_over(viewer):
    """A reload keeps the scroll offset with no script in the page."""
    _load(viewer, LONG_HTML)
    page = viewer._view.page()
    y = _scroll_down(page, viewer._view)
    assert y > 40, y
    _load(viewer, LONG_HTML_OTHER)
    _settle(QApplication.instance(), 60)
    assert page.scrollPosition().y() > 40
    assert "別の段落" in _plain_text(page)


# ---------------------------------------------------------------------------
# 3. the math switch in the pure renderer
# ---------------------------------------------------------------------------

_STATES_EMPTY = {"link_states": []}


def test_math_off_stays_byte_identical():
    out = editor.render_preview(MATH_NOTE, _STATES_EMPTY)
    plain = editor.render_preview(MATH_NOTE, _STATES_EMPTY, math=False)
    assert out["html"] == plain["html"]
    assert out["links"] == plain["links"]
    for element in RAW_ELEMENTS:
        assert element in plain["html"]
    assert "preview-math-block" not in plain["html"]
    assert editor.PREVIEW_MATH_CSS not in plain["html"]
    assert editor.PREVIEW_CSS in plain["html"]


def test_math_on_carries_the_engine_values():
    out = editor.render_preview(MATH_NOTE, _STATES_EMPTY, math=True)
    html = out["html"]
    # 2.41.0: the three convertible formulas ride their own unicode
    # characters (the engine's own latex_to_unicode values), the
    # refused one stays the verbatim element
    assert UNICODE_X2 in html
    assert UNICODE_ALPHA in html
    assert UNICODE_BLOCK in html
    assert '<code class="preview-math-inline">$\\foo{x}$</code>' in html
    assert "$$" not in html
    # the preview carries the one note line for the formulas the
    # export keeps as code: the line and the reason word only, the
    # body stays out
    assert out["math_notes"] == [{"line": 9,
                                  "reason": "unsupported_command",
                                  "command": "foo"}]
    assert "preview-list/math" in html
    assert out["links"] == []


def test_math_matches_the_engine_conversion():
    out = editor.render_preview(MATH_NOTE, _STATES_EMPTY, math=True)
    # the convertible formulas show their own characters, so the
    # document carries no <math> element any more - the refusal stays
    # the raw code and the note row reads the engine's own verdict
    assert re.findall(r"<math .*?</math>", out["html"]) == []
    engine = sieve_notes.render_html_body(MATH_NOTE, math="mathml")
    engine_body = engine[0] if isinstance(engine, tuple) else engine
    engine_mathml = re.findall(r"<math .*?</math>", engine_body)
    assert len(engine_mathml) == 3
    for latex, shown in (("x^2", UNICODE_X2),
                         ("\\alpha_1", UNICODE_ALPHA),
                         ("\\frac{a}{b}", UNICODE_BLOCK)):
        converted = sieve_notes.latex_to_unicode(latex)
        assert converted["state"] == "converted"
        assert converted["text"] in shown


def test_math_block_shapes():
    # the one-line block rides the unicode div now, the refused block
    # keeps the verbatim shape
    one_line = "前\n\n$$\\frac{a}{b}$$\n\n後\n"
    out = editor.render_preview(one_line, _STATES_EMPTY, math=True)
    assert UNICODE_BLOCK in out["html"]
    # a pre the block shape does not fit stays verbatim (the shape guard
    # rides the substitution itself, on a crafted document)
    crafted = ('<html><body><pre class="preview-math">$$\n\\frac{a}{b}\n'
               "（閉じのない行）</pre></body></html>")
    assert '<pre class="preview-math">' in editor._replace_math(crafted)
    refused = "前\n\n$$\n\\foo{x}\n$$\n\n後\n"
    out = editor.render_preview(refused, _STATES_EMPTY, math=True)
    assert '<pre class="preview-math">' in out["html"]
    fenced = "前\n\n```text\n$$\n\\frac{a}{b}\n$$\n```\n\n後\n"
    out = editor.render_preview(fenced, _STATES_EMPTY, math=True)
    assert '<div class="preview-math-block">' not in out["html"]
    assert "preview-code" in out["html"]


# ---------------------------------------------------------------------------
# 4. the preview pane on the offline viewer (real clicks, real keys)
# ---------------------------------------------------------------------------

def _pane_text(pane, marker, limit=600):
    """The viewer page's plain text once the marker shows (the render
    landed and the compositor caught up).  The read shares one dict
    across the rounds: the toPlainText callback lands on a later pump
    round than the call."""
    assert pane._viewer is not None
    page = pane._viewer._view.page()
    out = {}

    def _read():
        if "value" not in out or marker not in out["value"]:
            page.toPlainText(lambda value: out.__setitem__("value", value))
        return marker in out.get("value", "")

    assert _pump(_read, limit=limit), "the preview text never showed"
    return out["value"]


def _pane_text_without(pane, marker, limit=600):
    """The viewer page's plain text once the marker is gone (the
    re-render replaced the verbatim form)."""
    assert pane._viewer is not None
    page = pane._viewer._view.page()
    out = {}

    def _read():
        page.toPlainText(lambda value: out.__setitem__("value", value))
        return "value" in out and marker not in out["value"]

    assert _pump(_read, limit=limit), "the preview never re-rendered"
    return out["value"]


def _pane_vault(tmp_path, extra=None):
    vault = _sample_vault(tmp_path)
    if extra:
        sieve_notes.write_vault_files(vault, extra)
    return vault


def test_pane_link_click_reports_the_target(tmp_path):
    _require_viewer()
    vault = _pane_vault(
        tmp_path,
        {"リンクの頁.md": "[[使い方]] の最初の行です。\n"})
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("リンクの頁.md")
        page._act_preview_side.trigger()
        pane = page.preview_pane
        assert _pump(lambda: pane._links)
        text = _pane_text(pane, "使い方")
        assert "$" not in text  # the math default stays on; no dollars
        hits = []
        pane.link_activated.connect(lambda entry: hits.append(entry))
        view = pane._viewer._view
        point = _first_text_point(view)
        QTest.mouseClick(view.focusProxy() or view,
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, point)
        assert _pump(lambda: len(hits) >= 1, limit=300), "no pane signal"
        assert len(hits) == 1
        assert hits[0]["target"] == "使い方"
        assert hits[0]["state"] == editor.STATE_RESOLVED
        # the page stayed (no navigation, the text still there)
        assert pane._viewer._view.page().url().scheme() == "sieve-viewer"
        assert "使い方" in _pane_text(pane, "使い方")
    finally:
        page.shutdown_thread()
        page.close()


def test_pane_fragment_target_rides_the_string(tmp_path):
    _require_viewer()
    vault = _pane_vault(
        tmp_path,
        {"断片の頁.md": "[[使い方#保存と復旧]] の最初の行です。\n"})
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("断片の頁.md")
        page._act_preview_side.trigger()
        pane = page.preview_pane
        assert _pump(lambda: pane._links)
        assert pane._links[0]["target"] == "使い方#保存と復旧"
        assert pane._links[0]["state"] == editor.STATE_RESOLVED
        _pane_text(pane, "保存と復旧")
        hits = []
        pane.link_activated.connect(lambda entry: hits.append(entry))
        view = pane._viewer._view
        point = _first_text_point(view)
        QTest.mouseClick(view.focusProxy() or view,
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, point)
        assert _pump(lambda: len(hits) >= 1, limit=300), "no pane signal"
        assert len(hits) == 1
        assert hits[0]["target"] == "使い方#保存と復旧"
    finally:
        page.shutdown_thread()
        page.close()


def test_pane_ambiguous_and_broken_click_nothing(tmp_path):
    _require_viewer()
    vault = _pane_vault(
        tmp_path,
        {"sub/使い方.md": "# 使い方\n\n二つ目の使い方。\n",
         "a/案内.md": "# 案内\n\nこちらの案内。\n",
         "b/案内.md": "# 案内\n\nあちらの案内。\n",
         "壊れの頁.md": "[[まだ無い]] と [[使い方]] と [[案内]] の行。\n"})
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("壊れの頁.md")
        page._act_preview_side.trigger()
        pane = page.preview_pane
        assert _pump(lambda: pane._links)
        states = {link["target"]: link["state"] for link in pane._links}
        assert states["まだ無い"] == "broken"
        # the shared name rides the engine's 0.26.0 answer: the root
        # note owns the shortest vault path and the state reads
        # resolved
        assert states["使い方"] == "resolved"
        # the same-depth pair keeps the ambiguous state, as before
        assert states["案内"] == "ambiguous"
        _pane_text(pane, "まだ無い")
        hits = []
        pane.link_activated.connect(lambda entry: hits.append(entry))
        view = pane._viewer._view
        # the broken span opens the note list - the click lands on the
        # first text run (the broken link) and nothing reports
        point = _first_text_point(view)
        QTest.mouseClick(view.focusProxy() or view,
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, point)
        _settle(QApplication.instance(), 40)
        assert hits == []
    finally:
        page.shutdown_thread()
        page.close()


def test_pane_shortest_path_click_opens_the_root_note(tmp_path):
    _require_viewer()
    vault = _pane_vault(
        tmp_path,
        {"sub/使い方.md": "# 使い方\n\n二つ目の使い方。\n",
         "リンクの頁.md": "[[使い方]] の最初の行です。\n"})
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("リンクの頁.md")
        page._act_preview_side.trigger()
        pane = page.preview_pane
        assert _pump(lambda: pane._links)
        # the shared name's link state rides the engine's shortest
        # vault path (0.26.0): resolved - and the click opens the note
        # that state names, the root one
        states = {link["target"]: link["state"] for link in pane._links}
        assert states["使い方"] == editor.STATE_RESOLVED
        _pane_text(pane, "使い方")
        view = pane._viewer._view
        point = _first_text_point(view)
        QTest.mouseClick(view.focusProxy() or view,
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier, point)
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "使い方.md")
        assert page._current_editor().relpath == "使い方.md"
    finally:
        page.shutdown_thread()
        page.close()


def test_pane_math_check_switches_the_preview(tmp_path):
    _require_viewer()
    vault = _pane_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        editor_widget = page._current_editor()
        editor_widget.setPlainText(MATH_NOTE)
        page._act_preview_side.trigger()
        pane = page.preview_pane
        # the default rides on: the engine's MathML, no dollar marks
        text = _pane_text(pane, "数式")
        assert "$$" not in text
        assert "$x^2$" not in text
        # the check off: the math verbatim, the viewer stays
        page._act_preview_math.trigger()
        assert page.storage.get_setting("editor_preview_render_math") == "0"
        text = _pane_text(pane, "$$")
        assert "$$" in text
        assert "$x^2$" in text
        # the check on again: the MathML comes back
        page._act_preview_math.trigger()
        assert page.storage.get_setting("editor_preview_render_math") == "1"
        text = _pane_text_without(pane, "$$")
        assert "$$" not in text
    finally:
        page.shutdown_thread()
        page.close()


def test_pane_math_choice_survives_the_reopen(tmp_path):
    _require_viewer()
    vault = _pane_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        page._current_editor().setPlainText(MATH_NOTE)
        page._act_preview_side.trigger()
        pane = page.preview_pane
        _pane_text(pane, "数式")
        page._act_preview_math.trigger()
        assert page.storage.get_setting("editor_preview_render_math") == "0"
    finally:
        page.shutdown_thread()
        page.close()
    reloaded = _shown_page(tmp_path, vault)
    try:
        assert reloaded._preview_math is False
        assert reloaded._act_preview_math.isChecked() is False
        reloaded.open_note_relpath("はじめに.md")
        reloaded._current_editor().setPlainText(MATH_NOTE)
        reloaded._act_preview_side.trigger()
        pane = reloaded.preview_pane
        text = _pane_text(pane, "$$")
        assert "$$" in text
        # the check back on: the stored value follows
        reloaded._act_preview_math.trigger()
        assert reloaded.storage.get_setting(
            "editor_preview_render_math") == "1"
    finally:
        reloaded.shutdown_thread()
        reloaded.close()


def test_pane_update_keeps_the_scroll_position(tmp_path):
    _require_viewer()
    vault = _pane_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        body = "# 長い頁\n\n" + "".join(
            "段落 %d です。これは長い本文の一部です。\n\n" % i
            for i in range(60))
        page._current_editor().setPlainText(body)
        page._act_preview_side.trigger()
        pane = page.preview_pane
        _pane_text(pane, "段落 59")
        view = pane._viewer._view
        page_obj = view.page()
        y = _scroll_down(page_obj, view)
        assert y > 40, y
        # one edit + the manual update: the render replaces the document
        # and the offset comes back (no script in the page)
        page._current_editor().setPlainText(
            body.replace("段落 0 です", "段落 0 です（追記）"))
        pane.update_button.click()
        seen = {}
        assert _pump(lambda: pane._viewer is not None
                     and _read_once(pane, "（追記）", seen), limit=600)
        assert _pump(lambda: page_obj.scrollPosition().y() > 40,
                     limit=200)
    finally:
        page.shutdown_thread()
        page.close()


def _read_once(pane, marker, out):
    """One read of the viewer page's plain text into the shared out."""
    pane._viewer._view.page().toPlainText(
        lambda value: out.__setitem__("value", value))
    return marker in out.get("value", "")


# ---------------------------------------------------------------------------
# 5. the QTextBrowser fallback and the startup order
# ---------------------------------------------------------------------------

def test_pane_fallback_keeps_the_previous_preview(tmp_path, monkeypatch):
    _require_qt()
    monkeypatch.setattr(sieve_tray_viewer, "available", lambda: False)
    vault = _pane_vault(
        tmp_path,
        {"リンクの頁.md": "$x^2$ の行です。\n\n$$\n\\frac{a}{b}\n$$\n\n"
                          "[[使い方]] の行。\n"})
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("リンクの頁.md")
        page._act_preview_side.trigger()
        pane = page.preview_pane
        assert _pump(lambda: pane._links)
        assert pane._viewer is None
        assert pane.browser is not None
        html = pane.browser.toHtml()
        assert 'href="使い方"' in html
        # 2.41.0: the MathML-less surface keeps the unicode pass - the
        # converted formulas show their own characters (the toHtml
        # rewrite drops the classes, the plain text carries the values)
        plain = pane.browser.toPlainText()
        assert "a/b" in plain
        assert "$$" not in plain
        assert "x²" in plain
        # the anchor path reports the same entry it always did
        from PySide6.QtCore import QUrl
        hits = []
        pane.link_activated.connect(lambda entry: hits.append(entry))
        pane._on_anchor(QUrl("使い方"))
        assert len(hits) == 1
        assert hits[0]["target"] == "使い方"
    finally:
        page.shutdown_thread()
        page.close()


def test_main_registers_the_scheme_before_the_application(monkeypatch):
    _require_viewer()
    import sieve_tray_gui as gui
    from PySide6.QtWebEngineCore import QWebEngineUrlScheme
    order = []
    real_register = sieve_tray_viewer.register_scheme

    def recording_register():
        real_register()
        order.append("register")

    monkeypatch.setattr(sieve_tray_viewer, "register_scheme",
                        recording_register)

    class _FakeApp:
        def __init__(self, *_args):
            order.append("app")

        def setWindowIcon(self, *_args):
            pass

        def exec(self):
            return 0

    class _FakeWindow:
        def __init__(self, *_args):
            pass

        def show(self):
            pass

    monkeypatch.setattr(gui, "QApplication", _FakeApp)
    monkeypatch.setattr(gui, "MainWindow", _FakeWindow)
    with pytest.raises(SystemExit):
        gui.main()
    assert order == ["register", "app"]
    scheme = QWebEngineUrlScheme.schemeByName(b"sieve-viewer")
    assert scheme.name() == b"sieve-viewer"
    assert (scheme.flags() & QWebEngineUrlScheme.Flag.SecureScheme) \
        == QWebEngineUrlScheme.Flag.SecureScheme
