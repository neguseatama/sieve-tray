"""The 2.41.0 diagrams and math: the engine lane, the preview's pure
layer, the naming tables, the export counts, the byte identity and the
record cleanliness.

The measured values ride the request's chapter 5 (the engine's own
functions on the bundled shapes) and the bundled samples: the fictional
diagram note the screenshot lane uses is rebuilt here from the same
text, so the request's numbers stay pinned without a real capture.
The wheel test installs the built wheel into a fresh folder and answers
the same numbers through the installed modules.
"""
import base64
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_tray_diagrams as diagrams_model  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_export_html as export_html_model  # noqa: E402
import sieve_tray_export_epub as epub_model  # noqa: E402
import sieve_tray_export_site as site_model  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
JA_DIR = REPO_ROOT / "manual" / "ja"
EN_DIR = REPO_ROOT / "manual" / "en"

FIGURE_1 = ("flowchart LR\n"
            "A[Start] --> B{Ok?}\n"
            "B -->|yes| C(Done)\n"
            "B -->|no| D[Retry]\n"
            "D --> A")
FIGURE_2 = ("graph TD\n"
            "A --> B\n"
            "subgraph S\n"
            "B --> C\n"
            "end\n"
            "style A fill:#f00")

# the request's own note shape: the fence opens at the note's 3rd line,
# so the block's 1-based lines ride the note's own 4..9
NOTE_T = "# T\n\n```mermaid\n" + FIGURE_2 + "\n```\n\n本文。\n"


def _svg_attrs(svg):
    tag = re.search(r"<svg[^>]*>", svg).group(0)
    width = re.search(r'width="([0-9.]+)"', tag).group(1)
    height = re.search(r'height="([0-9.]+)"', tag).group(1)
    return float(width), float(height)


# ---------------------------------------------------------------------------
# the engine lane: the request's chapter 5 values on the real functions
# ---------------------------------------------------------------------------

def test_dg_t01_the_engine_values_reproduce():
    result = sieve_notes.render_mermaid(FIGURE_1, "ja")
    assert result["errors"] == [] and result["notices"] == []
    assert result["nodes"] == 4 and result["edges"] == 4
    width, height = _svg_attrs(result["svg"])
    assert (width, height) == (360.0, 144.0)
    assert result["svg"].count("<text") == 6
    assert "currentColor" in result["svg"]
    assert sieve_notes.MERMAID_WORDS["aria"]["ja"] % (4, 4) in result["svg"]

    result2 = sieve_notes.render_mermaid(FIGURE_2, "ja")
    assert result2["nodes"] == 3 and result2["edges"] == 2
    assert result2["notices"] == [
        {"kind": "unsupported_subgraph", "line": 3},
        {"kind": "unsupported_style", "line": 6}]

    bad_edge = sieve_notes.render_mermaid("flowchart TD\nA -->", "ja")
    assert bad_edge["errors"] == [{"word": "bad_edge", "line": 2}]
    assert bad_edge["svg"] is None
    missing = sieve_notes.render_mermaid("A --> B", "ja")
    assert missing["errors"] == [{"word": "missing_header", "line": 1}]
    # 0.36.0: the class diagram draws now (the one-class member form
    # answers clean with its own aria word).  0.39.0: the journeys and
    # the quadrant charts draw now (the header without the tasks
    # answers journey_none), so the unsupported answer rides a header
    # the engine does not carry
    other = sieve_notes.render_mermaid(
        'C4Context\nPerson(customer, "Customer")', "ja")
    assert other["errors"] == [{"word": "unsupported_diagram_type",
                                "line": 1}]
    assert other["svg"] is None
    class_body = sieve_notes.render_mermaid("classDiagram\nA : b", "ja")
    assert class_body["errors"] == [] and class_body["notices"] == []
    assert class_body["classes"] == 1 and class_body["svg"] is not None
    sequence = sieve_notes.render_mermaid("sequenceDiagram\nA->>B: hi",
                                          "ja")
    assert sequence["errors"] == [] and sequence["notices"] == []
    assert sequence["svg"] is not None

    converted = sieve_notes.latex_to_unicode("\\alpha+\\beta")
    assert converted == {"text": "α+β", "state": "converted"}
    refused = sieve_notes.latex_to_unicode("\\frac{a+b}{c}")
    assert refused["state"] == "not_converted"
    color = sieve_notes.latex_to_mathml("\\color{red}{x}")
    assert color["state"] == "not_rendered"
    assert color["reason"] == "unsupported_command"
    assert color["command"] == "color"


# ---------------------------------------------------------------------------
# the preview's pure layer: the note lines, the sizes, the color pass
# ---------------------------------------------------------------------------

def test_dg_t02_the_preview_draws_the_figures():
    out = editor.render_preview(NOTE_T, [], lang="ja", scale=1.0)
    records = out["diagrams"]
    assert [r["state"] for r in records] == ["drawn"]
    record = records[0]
    # the block's notices ride the note's own lines 6 and 9
    assert record["notices"] == [
        {"kind": "unsupported_subgraph", "line": 6},
        {"kind": "unsupported_style", "line": 9}]
    assert (record["width"], record["height"]) == (56, 292) \
        or (record["width"], record["height"]) == (57, 292)
    html = out["html"]
    # the engine's own quiet word, the distinct lines' count
    assert "2 行は描いていません" in html
    assert 'href="sieve-viewer://note-view/preview-list/diagrams?index=1"' \
        in html
    assert 'href="sieve-viewer://note-view/preview-list/save?index=1"' \
        in html
    svg = out["images"][record["name"]]
    assert "currentColor" not in svg
    assert editor.PREVIEW_TEXT_COLORS["light"] in svg
    # the image's size attributes ride the canvas through the scale
    assert re.search(r'<img src="preview-diagram-1" width="56" height="292"',
                     html) or re.search(
        r'<img src="preview-diagram-1" width="57" height="292"', html)

    wide = editor.render_preview(
        "# T\n\n```mermaid\n" + FIGURE_1 + "\n```\n", [], lang="ja",
        scale=1.0)
    assert (wide["diagrams"][0]["width"],
            wide["diagrams"][0]["height"]) == (360, 144)
    twice = editor.render_preview(
        "# T\n\n```mermaid\n" + FIGURE_1 + "\n```\n", [], lang="ja",
        scale=2.0)
    assert (twice["diagrams"][0]["width"],
            twice["diagrams"][0]["height"]) == (720, 288)

    dark = editor.render_preview(
        "# T\n\n```mermaid\n" + FIGURE_1 + "\n```\n", [], lang="en",
        theme=sieve_notes.EXPORT_THEMES[1])
    dark_svg = dark["images"][dark["diagrams"][0]["name"]]
    assert editor.PREVIEW_TEXT_COLORS["dark"] in dark_svg
    assert "currentColor" not in dark_svg


def test_dg_t03_the_refused_diagram_keeps_the_code_form():
    out = editor.render_preview("# B\n\n```mermaid\nflowchart TD\nA -->\n```\n",
                                [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "failed"
    assert record["word"] == "bad_edge" and record["line"] == 5
    html = out["html"]
    assert '<pre class="preview-code">' in html
    assert "この図は描けません：" in html
    assert "線の書き方が正しくありません" in html
    assert "（5 行目）" in html
    assert out["images"] == {}
    # the diagram sheet rides the figure notes and not the plain notes
    assert editor.PREVIEW_DIAGRAM_CSS in html
    plain = editor.render_preview("# P\n\nただの段落。\n", [])
    assert editor.PREVIEW_DIAGRAM_CSS not in plain["html"]
    # the plain preview keeps the previous bytes (the math CSS only
    # rides the math switch)
    assert plain["html"].count("<style>") == 1


def test_dg_t04_the_math_note_and_the_unicode_display():
    note = ("# M\n\n$$\\frac{a+b}{c}$$\n\n$\\alpha+\\beta$\n\n"
            "$\\color{red}{x}$\n")
    out = editor.render_preview(note, [], math=True, lang="ja")
    assert "α+β" in out["html"]
    # \frac{a+b}{c} does not convert to unicode, the MathML carries it
    assert "<math" in out["html"]
    assert out["math_notes"] == [{"line": 7,
                                  "reason": "unsupported_command",
                                  "command": "color"}]
    assert "1 個の式は、書き出しではコードのまま出ます" in out["html"]
    assert 'href="sieve-viewer://note-view/preview-list/math?index=0"' \
        in out["html"]
    # the buffer's own text never moves (the pure function reads only)
    assert out["headings"] == [(1, "M")]


def test_dg_t05_the_color_pass_and_the_data_url():
    colored = diagrams_model.replace_current_color(
        sieve_notes.render_mermaid(FIGURE_1, "ja")["svg"], "#202020")
    assert "currentColor" not in colored
    assert "#202020" in colored
    # the size pair reads off the engine's own tag either way
    assert diagrams_model.svg_size(colored) == (360.0, 144.0)
    url = diagrams_model.svg_data_url(colored)
    head, _sep, payload = url.partition(",")
    assert head == "data:image/svg+xml;charset=utf-8;base64"
    assert base64.b64decode(payload).decode("utf-8") == colored
    doc = ('<img src="preview-diagram-1" width="360" height="144">')
    inlined = diagrams_model.inline_images(doc, {"preview-diagram-1":
                                                 colored})
    assert inlined.startswith('<img src="data:image/svg+xml;')
    assert diagrams_model.inline_images(doc, {}) == doc


# ---------------------------------------------------------------------------
# the naming tables: the engine's own closed words, one name each
# ---------------------------------------------------------------------------

def test_dg_t06_every_engine_word_carries_its_name():
    for word in sieve_notes.MERMAID_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "diagram_error_" + word)
            assert name and name != "diagram_error_" + word, (word, lang)
    for kind in sieve_notes.MERMAID_NOTICE_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "diagram_notice_" + kind)
            assert name and name != "diagram_notice_" + kind, (kind, lang)
    for reason in ("empty", "unbalanced", "unsupported_command",
                   "unsupported_environment", "macro_recursion"):
        for lang in ("ja", "en"):
            name = tr(lang, "math_reason_" + reason)
            assert name and name != "math_reason_" + reason, (reason, lang)
    # the engine's own reasons dict carries exactly the five words
    result = sieve_notes.export_html(
        str(_math_vault(_tmp())), "math.md", str(_tmp()),
        math="mathml")
    assert set(result["math"]["reasons"]) == {
        "empty", "unbalanced", "unsupported_command",
        "unsupported_environment"}


def test_dg_t07_the_screen_words_and_the_sheets_agree():
    # the preview text colors name the same hex strings the sheets carry
    assert editor.PREVIEW_TEXT_COLORS["light"] in editor.PREVIEW_CSS
    assert editor.PREVIEW_TEXT_COLORS["dark"] in editor.PREVIEW_DARK_CSS
    # the engine's own quiet note words stay the screen's words
    assert sieve_notes.MERMAID_WORDS["note"]["ja"] == "%d 行は描いていません"
    assert sieve_notes.MERMAID_WORDS["note"]["en"] == \
        "%d line(s) are not drawn"
    # the reason with the command rides the frame
    name = diagrams_model.math_reason_name("ja", "unsupported_command",
                                           "color")
    assert name == "対応していないコマンド（color）"
    assert diagrams_model.math_reason_name("ja", "unbalanced") == \
        "括弧が閉じていません"


# ---------------------------------------------------------------------------
# the registration: the chapters, the cards, the keys
# ---------------------------------------------------------------------------

def test_dg_t08_the_chapter_and_the_cards_register():
    ja = {c["chapter_id"]: c for c in manual.load_chapters(JA_DIR)}
    en = {c["chapter_id"]: c for c in manual.load_chapters(EN_DIR)}
    for chapters in (ja, en):
        chapter = chapters["diagrams_math"]
        assert chapter["page"] == ""  # the standalone chapter's shape
        assert chapter["order"] == 37
    assert ja["diagrams_math"]["title"] == "図と数式"
    assert en["diagrams_math"]["title"] == "Diagrams and math"
    intents = {i["id"]: i for i in help_mod.HELP_INTENTS}
    assert intents["draw_diagram"]["page"] == "editor"
    assert intents["draw_diagram"]["ja"] == "図を描きたい"
    assert intents["draw_diagram"]["en"] == "Draw a diagram"
    assert intents["write_math"]["page"] == "editor"
    assert intents["write_math"]["ja"] == "数式を書きたい"
    assert intents["write_math"]["en"] == "Write math"
    # the page keys the manual covers stay untouched (no new sidebar page)
    assert "diagrams_math" not in manual.PAGE_KEYS


def test_dg_t09_the_questions_reach_the_chapter_first():
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    for query, chapters, locale in (
            ("図", ja, "ja"), ("フローチャート", ja, "ja"),
            ("mermaid", ja, "ja"), ("mermaid", en, "en"),
            ("数式", ja, "ja"), ("LaTeX", ja, "ja"),
            ("LaTeX", en, "en"), ("diagram", en, "en")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["chapter_id"] == "diagrams_math", (query,
                                                             answers[0])
    # the same inputs build the same answers
    again = help_mod.help_answers("図", ja, "ja")
    assert again == help_mod.help_answers("図", ja, "ja")


def test_dg_t10_the_insert_template():
    assert editor.diagram_insert_text("開始", "終了") == (
        "```mermaid\nflowchart LR\n  開始 --> 終了\n```")
    assert editor.diagram_insert_text("Start", "End") == (
        "```mermaid\nflowchart LR\n  Start --> End\n```")
    assert tr("ja", "diagram_insert_start") == "開始"
    assert tr("en", "diagram_insert_start") == "Start"


# ---------------------------------------------------------------------------
# the export's counts: the covered notes, the diagnose filter, the rows
# ---------------------------------------------------------------------------

def _tmp():
    import tempfile
    return Path(tempfile.mkdtemp())


def _math_vault(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "math.md").write_bytes(
        ("# 数式\n\nインラインは $x^2$ と $\\alpha_1$ です。\n\n"
         "$$\n\\frac{a}{b}\n$$\n\n未対応は $\\foo{x}$ です。\n")
        .encode("utf-8"))
    return root


def _diagram_vault(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_bytes(
        ("# A\n\n```mermaid\nflowchart TD\nA -->\n```\n\n"
         "[[b]] へのリンク。\n").encode("utf-8"))
    (root / "b.md").write_bytes(
        "# B\n\n```mermaid\nflowchart LR\nX --> Y\n```\n\n"
        "本文です。\n".encode("utf-8"))
    return root


def test_dg_t11_the_covered_notes_come_off_the_return_value():
    vault = _diagram_vault(_tmp())
    out = _tmp()
    result = sieve_notes.export_vault(str(vault), str(out), diagrams=True)
    covered = diagrams_model.covered_note_rels(str(vault), result)
    assert covered == {"a.md", "b.md"}  # the sitemap names no note file
    counts = diagrams_model.diagram_export_counts(str(vault), covered)
    assert counts == {"bad_edge": 1}
    # the book lane's covered set reads the epub's own listing
    book = out / "book.epub"
    book_result = sieve_notes.export_epub(str(vault), str(book),
                                          title="題名", diagrams=True)
    book_covered = diagrams_model.covered_note_rels(
        str(vault), book_result, epub_path=str(book))
    assert book_covered == {"a.md", "b.md"}
    # the one note lane rides the return's own path
    one = sieve_notes.export_html(str(vault), "a.md", str(_tmp()),
                                  diagrams=True)
    assert diagrams_model.covered_note_rels(str(vault), one) == {"a.md"}


def test_dg_t12_the_rows_carry_the_error_words():
    rows = diagrams_model.diagram_rows({"bad_edge": 1, "bad_node": 2})
    assert rows == [("diagram_failed", 3),
                    ("diagram_error_bad_edge", 1),
                    ("diagram_error_bad_node", 2)]
    assert diagrams_model.diagram_rows({}) == []
    assert diagrams_model.diagram_rows(None) == []
    # a word outside the engine's own tuple still counts
    rows = diagrams_model.diagram_rows({"mystery_word": 1})
    assert rows == [("diagram_failed", 1),
                    ("diagram_error_mystery_word", 1)]
    # the site and the book models append the rows when the return
    # carries them
    site = site_model.result_rows({"pages": 1, "files": [],
                                   "diagram_counts": {"bad_edge": 1}})
    assert ("diagram_failed", 1) in site
    book = epub_model.result_rows({"chapters": 1,
                                   "diagram_counts": {"bad_edge": 2}})
    assert ("diagram_error_bad_edge", 2) in book


def test_dg_t13_the_off_choice_keeps_the_previous_bytes():
    vault = _diagram_vault(_tmp())
    plain_out = _tmp()
    plain = sieve_notes.export_vault(str(vault), str(plain_out))
    off_out = _tmp()
    off = sieve_notes.export_vault(str(vault), str(off_out), diagrams=False)
    assert plain["manifest_sha256"] == off["manifest_sha256"]
    # and the tray's own assembly hands no argument at all when the
    # choice is off
    assert "diagrams" not in export_html_model.call_args(False, False,
                                                         diagrams_on=False)
    assert export_html_model.call_args(False, False, diagrams_on=True) == {
        "diagrams": True}
    # the on choice draws the figures (the engine's own markup)
    on_out = _tmp()
    on = sieve_notes.export_vault(str(vault), str(on_out), diagrams=True)
    assert on["manifest_sha256"] != plain["manifest_sha256"]
    page = (on_out / "b.html").read_text(encoding="utf-8")
    assert '<figure class="diagram">' in page
    assert "arrow-1" in page
    plain_page = (plain_out / "b.html").read_text(encoding="utf-8")
    assert '<figure class="diagram">' not in plain_page


def test_dg_t14_the_book_keeps_the_arrow_ids_unique():
    vault = _tmp()
    (vault / "two.md").write_bytes(
        ("# 二つの図\n\n```mermaid\n" + FIGURE_1 + "\n```\n\n"
         "```mermaid\n" + FIGURE_2 + "\n```\n").encode("utf-8"))
    book = _tmp() / "book.epub"
    result = sieve_notes.export_epub(str(vault), str(book),
                                     title="図の本", diagrams=True)
    assert result["chapters"] == 1
    with zipfile.ZipFile(book) as z:
        page = z.read("OEBPS/two.xhtml").decode("utf-8")
    ids = re.findall(r'id="([^"]+)"', page)
    arrows = [i for i in ids if i.startswith("arrow-")]
    assert arrows == ["arrow-1", "arrow-2"]
    assert len(ids) == len(set(ids)), ids
    # every chapter file carries no duplicate id (the epubcheck lane's
    # own rule, read straight off the bytes)
    with zipfile.ZipFile(book) as z:
        for name in z.namelist():
            if not name.endswith(".xhtml"):
                continue
            text = z.read(name).decode("utf-8")
            found = re.findall(r'\b(?:xml:)?id="([^"]+)"', text)
            assert len(found) == len(set(found)), (name, found)


# ---------------------------------------------------------------------------
# the record cleanliness: the bodies stay out of the history
# ---------------------------------------------------------------------------

def test_dg_t15_the_history_carries_no_bodies(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click, _require_qt
    from PySide6.QtWidgets import QApplication
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    app = QApplication.instance() or QApplication([])
    vault = _diagram_vault(tmp_path / "vault")
    (vault / "b.md").write_bytes(
        ("# B\n\n```mermaid\nflowchart LR\nX -- 特別なラベル --> Y\n```\n\n"
         "$\\theta_9$ の式。\n\n[[a]]\n").encode("utf-8"))
    db = tmp_path / "history.db"
    win = gui.MainWindow(storage=Storage(str(db)), lang="ja")
    try:
        win.show()
        page = win.editor_page
        page._set_vault(vault)
        page.open_note_relpath("b.md")
        out_dir = tmp_path / "out"
        out_dir.mkdir()
        monkey_out = str(out_dir)
        from PySide6.QtWidgets import QFileDialog
        real_dir = QFileDialog.getExistingDirectory
        QFileDialog.getExistingDirectory = \
            staticmethod(lambda *a, **k: monkey_out)
        try:
            page.choose_export_folder()
            assert page.html_export_button.isEnabled()
            _click(app, page.html_export_button)
            assert _pump(lambda: page.html_open_button.isEnabled())
        finally:
            QFileDialog.getExistingDirectory = real_dir
        # the preview ran too (the records carry the diagram)
        page._act_preview_side.trigger()
        # the t18 first-render shape: the same 12000-call budget (the
        # mermaid pass rides the first render on the loaded runner -
        # the windows runner measured the whole render past this
        # pump's 2000-call ceiling at run 51302988256 and past the
        # 6000 budget's middle at run 51325215719, so both pumps of
        # the pair wait on the same 12000 now; a satisfied pump pays
        # nothing)
        assert _pump(lambda: len(page.preview_pane._diagrams) == 1,
                     limit=12000), \
            "the first preview render never landed: diagrams=%r" \
            % (page.preview_pane._diagrams,)
    finally:
        page.shutdown_thread()
        win.close()
    raw = db.read_bytes()
    for marker in ("特別なラベル", "\\theta_9", "flowchart LR",
                   "theta", "X --> Y"):
        assert marker.encode("utf-8") not in raw, marker


# ---------------------------------------------------------------------------
# the screen: the export page's choice, the slides lane's disabled item,
# the preview's redraw and the save
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="ja"):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                          lang=lang)


def test_dg_t16_the_export_page_carries_the_choice(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click, _require_qt
    _require_qt()
    import sieve_tray_gui as gui
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("export_site")
        page = win.export_site_page
        # the choice starts on and rides the settings
        assert page.export_site_diagrams_cb.isChecked()
        page.export_site_diagrams_cb.setChecked(False)
        assert win.storage.get_setting("export_site_diagrams") == "0"
        page.export_site_diagrams_cb.setChecked(True)
        assert win.storage.get_setting("export_site_diagrams") == "1"
        # the check runs with the choice (the worker carries the flag)
        vault = _diagram_vault(tmp_path / "vault")
        page.export_site_vault_edit.setText(str(vault))
        _click(QApplication_instance(), page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.extra.get("diagrams") is True
    finally:
        win.close()


def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance()


def test_dg_t17_the_slides_lane_shows_the_reason(tmp_path):
    pytest.importorskip("PySide6")
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("slides")
        page = win.slides_page
        assert not page.slides_diagrams_cb.isEnabled()
        note = page.slides_diagrams_note.text()
        assert note == tr("ja", "diagrams_slides_unavailable")
        assert "スライド" in note
    finally:
        win.close()


def test_dg_t18_the_scheme_redraws_and_the_save_writes_the_svg(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    import sieve_tray_gui as gui
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("editor")
        page = win.editor_page
        page._set_vault(_diagram_vault(tmp_path / "vault"))
        page.open_note_relpath("b.md")
        # the index lane lands before the mode switch (the windows
        # runner lost the first render to this boundary, run
        # 51352633350: the switch's guard saw no index, dropped the
        # render, and the pump waited on diagrams=[] with nothing in
        # flight - the index landing runs the dropped render now, and
        # this pump keeps the test off that race's timing)
        assert _pump(lambda: page._index is not None, limit=2000)
        page._act_preview_side.trigger()
        # the first render carries the whole mermaid pass (the windows
        # runner lost this pump's 2000-call ceiling to it, run
        # 51302988256, and the 6000 budget barely held at run
        # 51325215719) - both pumps of this test wait on the same
        # 12000-call budget now
        assert _pump(lambda: len(page.preview_pane._diagrams) == 1,
                     limit=12000), \
            "the first preview render never landed: diagrams=%r" \
            % (page.preview_pane._diagrams,)
        light_svg = page.preview_pane.diagram_svg(1)
        assert editor.PREVIEW_TEXT_COLORS["light"] in light_svg
        assert "currentColor" not in light_svg
        # the scheme change redraws the figures in the dark sheet's
        # own text color (the same call the settings dialog runs)
        win.storage.set_setting("appearance", "dark")
        page.refresh_appearance()
        # the redraw is one more full render on the worker lane - the
        # same budget the first render waits on (the windows runner's
        # dark render ran past the 6000 ceiling at run 51325215719)
        assert _pump(lambda: editor.PREVIEW_TEXT_COLORS["dark"]
                     in page.preview_pane.diagram_svg(1), limit=12000), \
            ("the dark redraw never landed: images=%r, svg=%r"
             % (sorted(page.preview_pane._images),
                page.preview_pane.diagram_svg(1)[:160]))
        # the save writes the colored SVG outside every vault
        svg = page.preview_pane.diagram_svg(1)
        place = tmp_path / "figure.svg"
        assert gui._write_svg_file(str(place), svg)
        assert place.read_text(encoding="utf-8") == svg
        assert not gui._write_svg_file(str(tmp_path / "no" / "place.svg"),
                                       svg)
    finally:
        page.shutdown_thread()
        win.close()


def test_dg_t19_the_notes_page_runs_the_two_new_checks(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click, _require_qt
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("notes")
        page = win.notes_page
        # the engine's own checks list carries the two new words, and
        # the checkboxes ride the same loop the older words ride
        assert "mermaid" in sieve_notes.DIAGNOSE_CHECKS
        assert "math" in sieve_notes.DIAGNOSE_CHECKS
        assert set(page._notes_check_cbs) == set(sieve_notes.DIAGNOSE_CHECKS)
        page._notes_check_cbs["mermaid"].setChecked(True)
        page._notes_check_cbs["math"].setChecked(True)
        vault = _diagram_vault(tmp_path / "vault")
        (vault / "c.md").write_bytes(
            ("# C\n\n$\\color{red}{x}$ の式。\n\n[[a]]\n").encode("utf-8"))
        page.notes_input_edit.setText(str(vault))
        _click(QApplication_instance(), page.notes_run_button)
        assert _pump(lambda: page.notes_findings_table.rowCount() > 0)
        counts = {}
        table = page.notes_counts_table
        for r in range(table.rowCount()):
            counts[table.item(r, 0).text()] = table.item(r, 1).text()
        assert counts[tr("ja", "notes_kind_mermaid_syntax_error")] == "1"
        assert counts[tr("ja", "notes_kind_math_not_rendered")] == "1"
        # the findings rows carry the note, the line and the kind word
        # only - no formula body and no diagram code
        kinds = set()
        for r in range(page.notes_findings_table.rowCount()):
            kinds.add(page.notes_findings_table.item(r, 2).text())
        assert "mermaid_syntax_error" in kinds
        assert "math_not_rendered" in kinds
        raw = "\n".join(
            page.notes_findings_table.item(r, c).text() or ""
            for r in range(page.notes_findings_table.rowCount())
            for c in range(page.notes_findings_table.columnCount()))
        assert "color{red}" not in raw
        assert "flowchart" not in raw
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the module, the chapters, the installed answers
# ---------------------------------------------------------------------------

_DG_WHEEL_SCRIPT = r"""
import json, sys
sys.path.insert(0, ".")
import sieve_notes
import sieve_tray_editor as editor
out = {}
out["notes_version"] = sieve_notes.__version__
result = sieve_notes.render_mermaid(
    "flowchart LR\nA[Start] --> B{Ok?}\nB -->|yes| C(Done)\n"
    "B -->|no| D[Retry]\nD --> A", "ja")
width = result["svg"].split('width="')[1].split('"')[0]
height = result["svg"].split('height="')[1].split('"')[0]
out["canvas"] = [float(width), float(height)]
out["nodes_edges"] = [result["nodes"], result["edges"]]
preview = editor.render_preview(
    "# T\n\n```mermaid\ngraph TD\nA --> B\nsubgraph S\nB --> C\n"
    "end\nstyle A fill:#f00\n```\n", [], lang="ja", scale=1.0)
out["notice_lines"] = [n["line"] for n in preview["diagrams"][0]["notices"]]
out["quiet_word"] = "2 行は描いていません" in preview["html"]
math = editor.render_preview(
    "# M\n\n$\\alpha+\\beta$\n\n$\\color{red}{x}$\n", [], math=True,
    lang="ja")
out["alpha"] = "α+β" in math["html"]
out["math_notes"] = len(math["math_notes"])
out["insert"] = editor.diagram_insert_text("開始", "終了")
print(json.dumps(out, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def dg_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("dg-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("dg-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_dg_t20_the_wheel_carries_the_module_and_the_chapters(
        dg_wheel_path):
    with zipfile.ZipFile(dg_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_diagrams.py" in names
    assert "sieve_tray_editor.py" in names
    assert "manual/ja/diagrams_math.md" in names
    assert "manual/en/diagrams_math.md" in names
    # the metadata carries the raised floor
    with zipfile.ZipFile(dg_wheel_path) as z:
        meta = next(n for n in z.namelist()
                    if n.endswith("METADATA"))
        text = z.read(meta).decode("utf-8")
    assert "sieve-notes>=0.49.0" in text


def test_dg_t21_the_installed_wheel_answers_the_values(tmp_path, \
        dg_wheel_path):
    venv_dir = tmp_path / "dg-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = str(venv_dir / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python"))
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    # the child's own stdio rides utf-8 (the windows console defaults
    # to cp1252 and the json answer carries the Japanese insert text -
    # the print died in UnicodeEncodeError, run 51302988256)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-notes==0.34.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(dg_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _DG_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["notes_version"] == "0.34.0"
    assert out["canvas"] == [360.0, 144.0]
    assert out["nodes_edges"] == [4, 4]
    assert out["notice_lines"] == [6, 9]
    assert out["quiet_word"] is True
    assert out["alpha"] is True
    assert out["math_notes"] == 1
    assert out["insert"] == "```mermaid\nflowchart LR\n  開始 --> 終了\n```"


def test_dg_t22_the_insert_menu_places_the_fence_in_one_undo(tmp_path):
    pytest.importorskip("PySide6")
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    import sieve_tray_gui as gui
    win = _window(tmp_path, lang="ja")
    try:
        win.show()
        win._select_page("editor")
        page = win.editor_page
        page._set_vault(_diagram_vault(tmp_path / "vault"))
        page.open_note_relpath("b.md")
        widget = page._current_editor()
        widget.setPlainText("前\n")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        page._act_insert_diagram.trigger()
        assert widget.toPlainText() == (
            "前\n```mermaid\nflowchart LR\n  開始 --> 終了\n```")
        # one undo takes the fence back out, the redo brings it back
        widget.undo()
        assert widget.toPlainText() == "前\n"
        widget.redo()
        assert widget.toPlainText() == (
            "前\n```mermaid\nflowchart LR\n  開始 --> 終了\n```")
    finally:
        page.shutdown_thread()
        win.close()
    # the English screen carries its own node labels
    win2 = _window(tmp_path, lang="en")
    try:
        win2.show()
        win2._select_page("editor")
        page2 = win2.editor_page
        page2._set_vault(_diagram_vault(tmp_path / "vault"))
        page2.open_note_relpath("b.md")
        widget2 = page2._current_editor()
        widget2.clear()
        page2._act_insert_diagram.trigger()
        assert widget2.toPlainText() == (
            "```mermaid\nflowchart LR\n  Start --> End\n```")
        widget2.undo()
        assert widget2.toPlainText() == ""
    finally:
        page2.shutdown_thread()
        win2.close()
