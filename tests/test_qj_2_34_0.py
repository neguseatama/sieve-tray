"""The 2.34.0 quick-jump palette: the pure rows, the design values,
the real clicks and the shortcut collision survey.

The pure layer (``palette_rows``) answers the request's design values
with small inputs: an empty query leads with the recent items, the
"ocr" word puts the OCR page first, a chapter-heading word answers a
"manual"-kinded row, and a no-hit query answers the one not-found row.
The match folds the letter case and the full/half-width shapes away and
the same input always builds the same rows.  The GUI tests click the
real palette: the Ctrl/Cmd+K shortcut opens it, the typing narrows it,
Enter moves and Esc closes, and the window menu opens it too.  The
collision survey reads the real keyboard map: no other Ctrl/Cmd+K
assignment exists, and the editor's Ctrl+Shift+K stays the line
delete."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _require_qt  # noqa: E402

import sieve_tray_gui as gui  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from sieve_tray_storage import Storage  # noqa: E402


_PAGES = (
    ("start", "はじめに", "入り口の画面"),
    ("ocr", "ページ画像と OCR", "PDF を画像にして文字にします"),
    ("probe", "応答分布を測る", "観測を読む"),
)
_CHAPTERS = (
    {"chapter_id": "start", "title": "はじめにの画面",
     "summary": "入り口", "body": "本文"},
    {"chapter_id": "probe", "title": "応答分布を測る",
     "summary": "観測の章", "body": "OCR の言葉は本文にもある"},
)
_NOT_FOUND = "一致する項目はありません"


def _window(tmp_path, lang="ja"):
    """The real main window with its own temp storage."""
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


# ---------------------------------------------------------------------------
# the pure rows (the design values)
# ---------------------------------------------------------------------------

def test_qj_t01_empty_query_leads_with_the_recent_items():
    """The design value: an empty query answers the recent items
    first - the newest note, then the bookmarked ones, then the
    pages."""
    rows = gui.palette_rows("", _PAGES, _CHAPTERS,
                            ("notes/a.md", "notes/b.md"),
                            ("notes/c.md",), _NOT_FOUND)
    assert [r[:3] for r in rows[:3]] == [
        ("note", "notes/a.md", "notes/a.md"),
        ("note", "notes/b.md", "notes/b.md"),
        ("note", "notes/c.md", "notes/c.md")]
    assert rows[3][0] == "page" and rows[3][1] == "start"
    kinds = {r[0] for r in rows}
    assert kinds == {"note", "page", "chapter"}


def test_qj_t02_ocr_word_puts_the_ocr_page_first():
    """The design value: the "ocr" word answers with the OCR page at
    the head of the list."""
    rows = gui.palette_rows("ocr", _PAGES, _CHAPTERS, (), (), _NOT_FOUND)
    assert rows[0][:2] == ("page", "ocr")
    assert rows[0][2] == "ページ画像と OCR"


def test_qj_t03_chapter_word_answers_a_manual_kind():
    """The design value: a chapter-heading word answers that chapter
    as a "manual"-kinded row (the manual's own search does the
    matching)."""
    rows = gui.palette_rows("はじめに", _PAGES, _CHAPTERS, (), (),
                            _NOT_FOUND)
    manual_rows = [r for r in rows if r[0] == "chapter"]
    assert manual_rows, rows
    assert manual_rows[0][1] == "start"
    assert manual_rows[0][2] == "はじめにの画面"


def test_qj_t04_no_hit_answers_the_one_not_found_row():
    """The design value: a query nothing matches answers the empty
    list and the one not-found row."""
    rows = gui.palette_rows("存在しない語", _PAGES, _CHAPTERS, (), (),
                            _NOT_FOUND)
    assert rows == (("none", "", _NOT_FOUND, ""),)


def test_qj_t05_the_match_folds_case_and_width():
    """The words match without the letter case and the full/half-width
    shapes: OCR / ocr / ＯＣＲ answer the same rows."""
    half = gui.palette_rows("OCR", _PAGES, _CHAPTERS, (), (), _NOT_FOUND)
    lower = gui.palette_rows("ocr", _PAGES, _CHAPTERS, (), (), _NOT_FOUND)
    full = gui.palette_rows("ＯＣＲ", _PAGES, _CHAPTERS, (), (), _NOT_FOUND)
    assert half == lower == full


def test_qj_t06_the_same_input_builds_the_same_rows():
    """The rows are deterministic: two calls on the same inputs answer
    the same tuples (the display never rides the run time)."""
    args = ("かんじ", _PAGES, _CHAPTERS, ("a.md",), ("b.md",), _NOT_FOUND)
    assert gui.palette_rows(*args) == gui.palette_rows(*args)


# ---------------------------------------------------------------------------
# the real clicks
# ---------------------------------------------------------------------------

def test_qj_t07_shortcut_opens_typing_narrows_enter_moves(tmp_path):
    """The real palette: Ctrl+K opens it, a real keystroke narrows the
    rows, Enter jumps to the chosen page and the palette closes."""
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win.activateWindow()
        # the activation change settles across one event-loop pass
        # before the first keystroke (the offscreen dispatcher holds
        # the shortcut map's view of the active window)
        QApplication.processEvents()
        assert not getattr(win, "_palette", None)
        QTest.keyClick(win, Qt.Key.Key_K,
                       Qt.KeyboardModifier.ControlModifier)
        assert _pump(lambda: getattr(win, "_palette", None) is not None)
        palette = win._palette
        assert palette.isVisible()
        assert _pump(lambda: palette.jump_edit.hasFocus())
        # the real keystrokes narrow the list - the OCR page leads it
        # (the manual chapters that carry the same word follow as
        # manual-kinded rows, the design value checks the head row)
        for ch in "ocr":
            QTest.keyClicks(palette.jump_edit, ch)
        assert _pump(lambda: palette.jump_list.count() >= 1)
        assert palette.jump_list.item(0).text() == \
            "ページ画像と OCR (ページ)"
        # Enter moves the app to that page and closes the palette
        QTest.keyClick(palette.jump_edit, Qt.Key.Key_Return,
                       Qt.KeyboardModifier.NoModifier)
        assert _pump(lambda: not palette.isVisible())
        assert win._page_keys[win.pages.currentIndex()] == "ocr"
    finally:
        win.close()


def test_qj_t08_esc_closes_the_palette(tmp_path):
    """Esc closes the palette (the dialog's own handling)."""
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win.activateWindow()
        win.open_palette()
        palette = win._palette
        assert _pump(lambda: palette.isVisible())
        QTest.keyClick(palette.jump_edit, Qt.Key.Key_Escape,
                       Qt.KeyboardModifier.NoModifier)
        assert _pump(lambda: not palette.isVisible())
    finally:
        win.close()


def test_qj_t09_the_menu_opens_the_palette(tmp_path):
    """The window menu's item opens the same palette (the keyboard
    stays one of two entrances)."""
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._act_palette.trigger()
        assert _pump(lambda: getattr(win, "_palette", None) is not None
                     and win._palette.isVisible())
        win._palette.close()
    finally:
        win.close()


def test_qj_t10_note_rows_read_the_existing_records(tmp_path):
    """The note rows come from the app's own records: the opened tabs
    (newest first) and the tab bookmarks - never the note bodies."""
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "a.md").write_text("# a\n", encoding="utf-8")
        (vault / "b.md").write_text("# b\n", encoding="utf-8")
        win.editor_page._vault = str(vault)
        win.editor_page.open_note_relpath("a.md")
        win.editor_page.open_note_relpath("b.md")
        editor_widget = win.editor_page.tabs.widget(1)
        editor_widget.bookmarks = (1,)
        win.open_palette()
        palette = win._palette
        assert _pump(lambda: palette.isVisible())
        assert palette.jump_list.item(0).text() == "b.md (ノート)"
        assert palette.jump_list.item(1).text() == "a.md (ノート)"
        palette.jump_edit.setText("zzzqqx-nomatch")
        assert _pump(lambda: palette.jump_list.count() == 1)
        assert palette.jump_list.item(0).text() == \
            tr("ja", "palette_not_found")
        assert not (palette.jump_list.item(0).flags()
                    & Qt.ItemFlag.ItemIsSelectable)
        palette.close()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the collision survey
# ---------------------------------------------------------------------------

def test_qj_t11_the_keyboard_map_holds_one_ctrl_k():
    """The measured keyboard map: the palette's action is the only
    Ctrl/Cmd+K assignment, and the editor's Ctrl+Shift+K stays the
    line delete (a different key)."""
    _require_qt()
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        win = gui.MainWindow(storage=Storage(str(Path(td) / "h.db")),
                             lang="ja")
        try:
            win.show()
            matches = []
            for act in win.findChildren(type(win._act_palette)):
                if act is win._act_palette:
                    continue  # the palette's own application entry
                seq = act.shortcut()
                if seq.toString().lower() in ("ctrl+k", "meta+k"):
                    matches.append(act.objectName() or act.text())
            assert matches == [], \
                "an unexpected widget-level Ctrl+K: %s" % matches
            assert win._act_palette.shortcut().toString().lower() == \
                "ctrl+k"
            # the editor's line delete stays Ctrl+Shift+K
            assert win.editor_page._act_line_delete.shortcut() \
                .toString() == "Ctrl+Shift+K"
        finally:
            win.close()


# ---------------------------------------------------------------------------
# the naming and the records
# ---------------------------------------------------------------------------

def test_qj_t12_probe_page_name_and_manual_heading_agree():
    """The Probe page reads 応答分布を測る in Japanese and Measure
    response distribution in English; the manual chapter heading and
    the bundled text carry the same word, the id stays probe."""
    assert tr("ja", "probe_tab") == "応答分布を測る"
    assert tr("en", "probe_tab") == "Measure response distribution"
    chapter = next(c for c in gui.PAGE_DEFS if c["key"] == "probe")
    assert chapter["icon"] == "probe"
    from sieve_tray_i18n import SUPPORTED_LANGUAGES
    for lang in SUPPORTED_LANGUAGES:
        assert tr(lang, "probe_tip") != "probe_tip"
    chapters = manual.load_chapters(manual.default_manual_dir())
    probe_chapter = next(c for c in chapters if c["page"] == "probe")
    assert probe_chapter["chapter_id"] == "probe"
    assert probe_chapter["title"] == "応答分布を測る"
    docs = (gui.Path(gui.__file__).parent / "docs"
            / "probe-page.md").read_text(encoding="utf-8")
    assert docs.startswith("# 応答分布を測るページ（probe）")


def test_qj_t13_palette_i18n_completeness():
    """The palette's own keys answer both languages (the i18n
    completeness the other pages' suites ride)."""
    keys = ("palette_menu_action", "palette_title", "palette_placeholder",
            "palette_kind_page", "palette_kind_chapter",
            "palette_kind_note", "palette_not_found")
    for lang in ("en", "ja"):
        for key in keys:
            assert tr(lang, key) != key, (lang, key)
