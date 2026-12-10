"""The offline viewer trial: the prototype behaviors, measured.

The trial component renders an in-memory HTML string in an in-app
WebEngine surface and keeps its constraint set itself: JavaScript
stays dead, no request reaches the network, the context menu stays
closed, a second set_html replaces the first, and an environment
without QtWebEngine reports the component unusable instead of
raising.  The MathML sample paints a solid horizontal run (the
fraction bar) that the raw-text version of the same formula does not
have.  The link halves carry the trial's measurement: on the data:
load path the click never reaches the page hook (Chromium refuses
top-level navigations away from data: pages and would replace the
content with its blocked marker - the viewer holds the clicks back so
the page stays), while the in-process scheme path delivers the link
target through the same hook without a transition.

The fixed sample page lives in tests/fixed_viewer_html.py and is
shared with the trial dialog.  The offscreen headless runs carry the
Chromium flags the environment needs through QTWEBENGINE_CHROMIUM_FLAGS;
desktop runs keep their own flags.
"""

import os
import socket
import sys

import pytest

if (os.environ.get("QT_QPA_PLATFORM") == "offscreen"
        and "QTWEBENGINE_CHROMIUM_FLAGS" not in os.environ):
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--no-sandbox --disable-gpu --disable-dev-shm-usage")

import sieve_tray_viewer
from sieve_tray_viewer import CSP_META, OfflineViewer, insert_csp_meta
from fixed_viewer_html import FIXED_HTML
from test_v1_4_scan import _require_qt

from PySide6.QtWidgets import QApplication

# the positioned variant of the sample link (the plain sample's link
# sits in the text flow; the click needs a known spot on screen)
POSITIONED_LINK_HTML = (
    '<html><body style="margin:0">'
    '<a href="ideas/plan.md" style="position:absolute;left:4px;top:4px">'
    "計画</a><p>本文の段落です。</p></body></html>")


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


@pytest.fixture()
def viewer():
    _require_viewer()
    v = OfflineViewer()
    v.resize(420, 320)
    v.show()
    yield v
    v.close()
    if v._page is not None:
        v._page.deleteLater()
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


def test_link_click_keeps_the_page(viewer):
    """Real click on the sample link, data: path: the page stays put."""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    _load(viewer, POSITIONED_LINK_HTML)
    hits = []
    viewer.link_activated.connect(hits.append)
    view = viewer._view
    before_url = view.page().url().toString()
    before_text = _plain_text(view.page())
    assert "計画" in before_text
    target = view.focusProxy() or view
    QTest.mouseClick(target, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, QPoint(14, 14))
    _settle(QApplication.instance(), 50)
    assert view.page().url().toString() == before_url
    assert _plain_text(view.page()) == before_text
    assert hits == []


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
    """The measured alternative path: a real click reaches the hook,
    the link target surfaces, the page stays."""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    _load(viewer, POSITIONED_LINK_HTML)
    hits = []
    viewer.link_activated.connect(hits.append)
    page = viewer._view.page()
    viewer.set_html_via_scheme(POSITIONED_LINK_HTML)
    assert _pump(lambda: page.url().scheme() == "sieve-viewer", limit=800)
    _settle(QApplication.instance(), 40)
    target = viewer._view.focusProxy() or viewer._view
    QTest.mouseClick(target, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, QPoint(14, 14))
    assert _pump(lambda: len(hits) >= 1, limit=300), "no link signal"
    assert len(hits) == 1
    assert "ideas/plan.md" in hits[0]
    assert page.url().scheme() == "sieve-viewer"
    assert "計画" in _plain_text(page)


def test_mathml_paints_the_fraction(viewer):
    import re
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
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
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


# ---------------------------------------------------------------------------
# 3. the trial screen and its wiring
# ---------------------------------------------------------------------------

def test_trial_dialog_shows_the_sample_page():
    _require_viewer()
    from sieve_tray_viewer import TrialViewerDialog
    dlg = TrialViewerDialog()
    dlg.show()
    try:
        state = {"loaded": False}
        page = dlg.viewer._view.page()
        page.loadFinished.connect(
            lambda ok: state.__setitem__("loaded", True))
        assert _pump(lambda: state["loaded"], limit=1000)
        assert "計画" in _plain_text(page)
        assert dlg.viewer._view.grab().toImage().width() > 0
    finally:
        dlg.close()
        dlg.deleteLater()
        QApplication.instance().processEvents()


def _make_window(tmp_path):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(storage=Storage(tmp_path / "trial.db"))


def test_trial_menu_absent_without_the_variable(monkeypatch, tmp_path):
    _require_qt()
    monkeypatch.delenv("SIEVE_TRAY_VIEWER_TRIAL", raising=False)
    win = _make_window(tmp_path)
    try:
        titles = [action.text() for action in win.menuBar().actions()]
        assert "Trial" not in titles
    finally:
        win.close()
        del win


def test_trial_menu_present_with_the_variable(monkeypatch, tmp_path):
    _require_qt()
    monkeypatch.setenv("SIEVE_TRAY_VIEWER_TRIAL", "1")
    win = _make_window(tmp_path)
    try:
        menus = [action for action in win.menuBar().actions()
                 if action.text() == "Trial"]
        assert len(menus) == 1
        names = [action.text() for action in menus[0].menu().actions()]
        assert names == ["Offline viewer"]
    finally:
        win.close()
        del win
