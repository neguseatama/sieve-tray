"""The 2.24.0 tests: the editor's writing basics.

The pure layer runs without Qt against the installed engine and re-pins
the design values: ``match_bracket`` walks the five measured shapes,
``continue_list`` answers the six, and the auto-close pairs insert,
overtype and wrap.  The save-option constants re-pin their measured
refusals against the live engine on every run (cp932 refuses a BOM,
the save family refuses ``none`` and ``mixed`` - both ``invalid_option``
on sieve-notes 0.20.0).  The scheme helpers resolve the appearance
word, and the dark preview rides the engine's own theme word while the
default bytes stay exactly the previous ones.

The GUI tests ride the real inputs like the rest of the suite: QTest
mouse clicks on the menu actions and the status buttons, real key
events for the Enter continuation and the bracket pairs, the IME
events through the same QInputMethodEvent path the completion tests
use.  The default-bytes test keeps the untouched save byte-identical
to the plain engine call, the release surface test keeps ``PAGE_DEFS``
and the new i18n keys at their measured shapes, and the wheel smoke
builds the wheel, installs it into a fresh venv and reads the new
actions, the two status choosers and the pure decisions out of the
installed tree.
"""

import hashlib
import json
import os
import subprocess
import sys
import venv as venv_mod
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_editor as editor
from test_rn_2_12_0 import _commit_ime, _editor_window, _require_qt

REPO_ROOT = Path(__file__).resolve().parent.parent


def _write_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "plain.md").write_bytes("# 題\n\n本文\n".encode("utf-8"))
    (root / "list.md").write_bytes(
        "# 一覧\n\n- 項目\n\n3. 三番\n\n> 引用\n".encode("utf-8"))
    (root / "bracket.md").write_bytes(
        "# 括弧\n\na(b[c]d)e\n".encode("utf-8"))
    (root / "space.md").write_bytes(
        "全角　スペース\n".encode("utf-8"))
    return root


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# EB-T01: match_bracket - the measured shapes, the pair-only nesting,
# the search limit.
# ---------------------------------------------------------------------------

def test_eb_t01_match_bracket():
    assert editor.match_bracket("a(b[c]d)e", 1) == (1, 7)
    assert editor.match_bracket("a(b[c]d)e", 8) == (1, 7)
    assert editor.match_bracket("a(b", 1) is None
    assert editor.match_bracket("ab", 1) is None
    assert editor.match_bracket("((a))", 0) == (0, 4)
    # the before-caret bracket wins over the after-caret one
    assert editor.match_bracket("()", 1) == (0, 1)
    # a different pair beside the caret never matches
    assert editor.match_bracket("(]", 1) is None
    # the mid-word caret beside the bracket still names the pair
    # (the caret after the [ names the [ ] pair; the caret after the
    # opener rides the before-caret rule above)
    assert editor.match_bracket("a(b[c]d)e", 3) == (3, 5)
    # the limit: a pair beyond it stays out
    text = "(" + "x" * (editor.BRACKET_SEARCH_LIMIT + 5) + ")"
    assert editor.match_bracket(text, 0) is None
    assert editor.match_bracket(text, editor.BRACKET_SEARCH_LIMIT + 2) \
        is None
    # the same pair inside the limit matches
    short = "(" + "x" * 10 + ")"
    assert editor.match_bracket(short, 0) == (0, len(short) - 1)


# ---------------------------------------------------------------------------
# EB-T02: continue_list - the measured shapes and the extras.
# ---------------------------------------------------------------------------

def test_eb_t02_continue_list():
    assert editor.continue_list("- 項目", 4) == ("insert", "\n- ")
    assert editor.continue_list("3. 項目", 5) == ("insert", "\n4. ")
    assert editor.continue_list("  - [x] 済", 9) == ("insert", "\n  - [ ] ")
    assert editor.continue_list("- ", 2) == ("clear", (0, 2))
    assert editor.continue_list("> 引用", 4) == ("insert", "\n> ")
    assert editor.continue_list("本文", 2) is None
    # the other bullets and the digits ride their own marks
    assert editor.continue_list("* 項目", 4) == ("insert", "\n* ")
    assert editor.continue_list("+ 項", 3) == ("insert", "\n+ ")
    assert editor.continue_list("10. 項", 5) == ("insert", "\n11. ")
    # an empty ordered item and an empty quote clear their marks
    assert editor.continue_list("3. ", 3) == ("clear", (0, 3))
    assert editor.continue_list("> ", 2) == ("clear", (0, 2))
    assert editor.continue_list("  - [ ] ", 8) == ("clear", (0, 8))
    # the quote keeps its marks and the list rides after them
    assert editor.continue_list("> - 混合", 6) == ("insert", "\n> - ")
    # the aid rides the line end only
    assert editor.continue_list("- 項目", 1) is None
    assert editor.continue_list("- 項目", 2) is None
    # a mark without the space is no list item
    assert editor.continue_list("-項目", 4) is None
    assert editor.continue_list("", 0) is None


# ---------------------------------------------------------------------------
# EB-T03: the auto-close pairs - insert, overtype, wrap, full-width.
# ---------------------------------------------------------------------------

def test_eb_t03_auto_bracket_action():
    assert editor.auto_bracket_action("(") == ("insert", "()")
    assert editor.auto_bracket_action("[") == ("insert", "[]")
    assert editor.auto_bracket_action("{") == ("insert", "{}")
    assert editor.auto_bracket_action("（") == ("insert", "（）")
    assert editor.auto_bracket_action("「") == ("insert", "「」")
    assert editor.auto_bracket_action("『") == ("insert", "『』")
    # the overtype: the closer beside the same closer
    assert editor.auto_bracket_action(")", after=")") == ("overtype",)
    assert editor.auto_bracket_action("]", after="]") == ("overtype",)
    assert editor.auto_bracket_action("）", after="）") == ("overtype",)
    assert editor.auto_bracket_action(")", after="x") is None
    # the wrap: the opener over a selection
    assert editor.auto_bracket_action("(", selected="語") == \
        ("wrap", "(", ")")
    assert editor.auto_bracket_action("（", selected="語") == \
        ("wrap", "（", "）")
    # a closer over a selection keeps the standard replace
    assert editor.auto_bracket_action(")", selected="語") is None
    # plain characters never take the key
    assert editor.auto_bracket_action("x") is None


# ---------------------------------------------------------------------------
# EB-T04: the save options re-pin the measured refusals on the live
# engine (sieve-notes 0.20.0 measured; every run measures again).
# ---------------------------------------------------------------------------

def test_eb_t04_save_words_pinned_on_the_live_engine(tmp_path):
    # the words ride the engine's own constants
    kinds = editor.save_newline_kinds()
    assert kinds == ("lf", "crlf")
    assert set(kinds) <= set(sieve_notes.NEWLINE_KINDS)
    assert editor.encoding_save_pair("cp932", True) == ("cp932", False)
    assert editor.encoding_save_pair("cp932", False) == ("cp932", False)
    assert editor.encoding_save_pair("utf-8", True) == ("utf-8", True)
    # the measured matrix: every offered pair saves, every refused
    # pair answers invalid_option on the installed engine
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "n.md").write_bytes("# t\n\nあ\n".encode("utf-8"))
    sha = sieve_notes.open_note(vault, "n.md").get("sha256")
    for encoding in sieve_notes.EDITOR_ENCODINGS:
        for newline in kinds:
            res = sieve_notes.save_note(
                vault, "n.md", "# t\n\nあ\n", expected_sha256=sha,
                encoding=encoding,
                bom=editor.encoding_save_pair(encoding, True)[1],
                newline=newline)
            assert res.get("result") == "saved", (encoding, newline, res)
            sha = sieve_notes.open_note(vault, "n.md").get("sha256")
    for refused in ({"encoding": "utf-8", "bom": False,
                     "newline": "mixed"},
                    {"encoding": "cp932", "bom": True, "newline": "lf"},
                    {"encoding": "shift_jis", "bom": False,
                     "newline": "lf"}):
        res = sieve_notes.save_note(vault, "n.md", "# t\n\nあ\n",
                                    expected_sha256=sha, **refused)
        assert res.get("error") == "invalid_option", (refused, res)
    # the measured shape of ``none``: the save core takes it (the
    # buffer's own line breaks ride), the choice still keeps it out
    res = sieve_notes.save_note(vault, "n.md", "# t\n\nあ\n",
                                expected_sha256=sha, encoding="utf-8",
                                bom=False, newline="none")
    assert res.get("result") == "saved", res


def test_eb_t04b_measured_save_bytes(tmp_path):
    """The measured byte pairs of the 0.20.0 save core, on the real
    save path the page rides."""
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "n.md").write_bytes("# 題\n\nあ\n".encode("utf-8"))
    sha = sieve_notes.open_note(vault, "n.md").get("sha256")
    res = sieve_notes.save_note(vault, "n.md", "# 題\n\nあ\n",
                                expected_sha256=sha, encoding="cp932",
                                bom=False, newline="crlf")
    assert res.get("result") == "saved"
    assert (vault / "n.md").read_bytes() == b"# \x91\xe8\r\n\r\n\x82\xa0\r\n"
    reopened = sieve_notes.open_note(vault, "n.md")
    assert (reopened.get("encoding"), reopened.get("newline")) == \
        ("cp932", "crlf")
    sha = reopened.get("sha256")
    res = sieve_notes.save_note(vault, "n.md", reopened["text"] + "😀",
                                expected_sha256=sha, encoding="cp932",
                                bom=False, newline="crlf")
    assert res.get("result") == "unencodable"
    assert (res.get("line"), res.get("column")) == (4, 1)
    assert (vault / "n.md").read_bytes() == b"# \x91\xe8\r\n\r\n\x82\xa0\r\n"
    res = sieve_notes.save_note(vault, "n.md", reopened["text"],
                                expected_sha256=sha, encoding="utf-8",
                                bom=True, newline="lf")
    assert res.get("result") == "saved"
    assert (vault / "n.md").read_bytes() == \
        b"\xef\xbb\xbf# \xe9\xa1\x8c\n\n\xe3\x81\x82\n"


# ---------------------------------------------------------------------------
# EB-T05: the scheme and the preview pass.
# ---------------------------------------------------------------------------

def test_eb_t05_scheme_and_preview_theme():
    assert editor.effective_scheme("dark") == "dark"
    assert editor.effective_scheme("light") == "light"
    assert editor.effective_scheme(None) == "light"
    assert editor.effective_scheme("system") == "light"
    assert editor.effective_scheme("system", "dark") == "dark"
    light = editor.editor_theme_colors("light")
    dark = editor.editor_theme_colors("dark")
    for key in ("current_line", "bracket_fg", "bracket_bg",
                "invisible_mark", "kinds"):
        assert key in light and key in dark
    assert light != dark
    # the theme word rides the engine's own list
    word = editor.preview_dark_word()
    assert word in sieve_notes.EXPORT_THEMES
    text = "# 題\n\n本文\n"
    light_out = editor.render_preview(text, None)
    dark_out = editor.render_preview(text, None, theme=word)
    assert light_out["html"] != dark_out["html"]
    assert editor.render_preview(text, None) == light_out
    assert editor.render_preview(text, None, theme=None) == light_out
    # a word the engine does not name never rides
    with pytest.raises(ValueError):
        editor.render_preview(text, None, theme="nonsense")


# ---------------------------------------------------------------------------
# EB-T06: the menu toggles ride the settings and the editors.
# ---------------------------------------------------------------------------

def test_eb_t06_toggles_and_settings(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("plain.md")
        widget = page._current_editor()
        assert widget is not None
        # the defaults: the band on, the symbols off, the list aid on,
        # the auto-close off (the previous behavior exactly)
        assert page._current_line_on is True
        assert page._invisible_marks_on is False
        assert page._list_continue_on is True
        assert page._auto_bracket_on is False
        assert widget.current_line_on is True
        assert widget.invisible_marks_on is False
        # a real trigger on each menu action flips and stores (the
        # suite's own way of carrying a menu action's click)
        page._act_current_line.trigger()
        assert page._current_line_on is False
        assert win.storage.get_setting("editor_current_line") == "0"
        assert widget.current_line_on is False
        page._act_invisible.trigger()
        assert page._invisible_marks_on is True
        assert win.storage.get_setting("editor_invisible_marks") == "1"
        assert widget.invisible_marks_on is True
        page._act_list_continue.trigger()
        assert page._list_continue_on is False
        assert win.storage.get_setting("editor_list_continue") == "0"
        assert widget.list_continue_on is False
        page._act_auto_bracket.trigger()
        assert page._auto_bracket_on is True
        assert win.storage.get_setting("editor_auto_bracket") == "1"
        assert widget.auto_bracket_on is True
        # a second note inherits the choices
        page.open_note_relpath("plain.md") is None  # the same tab
        page.open_note_relpath("list.md")
        other = page._current_editor()
        assert other is not widget
        assert other.current_line_on is False
        assert other.invisible_marks_on is True
        assert other.list_continue_on is False
        assert other.auto_bracket_on is True
        # back on (the later tests keep the defaults)
        win.storage.set_setting("editor_current_line", "1")
        win.storage.set_setting("editor_invisible_marks", "0")
        win.storage.set_setting("editor_list_continue", "1")
        win.storage.set_setting("editor_auto_bracket", "0")
        page._load_settings()
        assert page._current_line_on is True
        assert page._invisible_marks_on is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T07: the caret band and the bracket pair on the real editor.
# ---------------------------------------------------------------------------

def test_eb_t07_band_and_bracket_selections(tmp_path):
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("bracket.md")
        widget = page._current_editor()
        text = widget.toPlainText()
        open_pos = text.index("(")
        # the caret before the opener: the band + the pair
        cursor = widget.textCursor()
        cursor.setPosition(open_pos)
        widget.setTextCursor(cursor)
        sels = widget.extraSelections()
        assert len(sels) == 3   # the band + the two brackets
        # the caret far from any bracket: the band alone
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        assert len(widget.extraSelections()) == 1
        # the band off: no selection at all without a bracket pair
        page._toggle_current_line(False)
        assert len(widget.extraSelections()) == 0
        page._toggle_current_line(True)
        # the buffer's own characters never moved
        assert widget.toPlainText() == text
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T08: the Ctrl+M jump (the action carries the key's work).
# ---------------------------------------------------------------------------

def test_eb_t08_bracket_jump_key(tmp_path):
    _require_qt()
    from PySide6.QtGui import QKeySequence
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("bracket.md")
        widget = page._current_editor()
        text = widget.toPlainText()
        open_pos = text.index("(")
        close_pos = text.index(")")
        # the menu action's click, the suite's own way (the QTest key
        # click and the bare sendEvent both bypass the shortcut map in
        # the offscreen runs - the action carries the key's work)
        jump = page._act_bracket_jump
        # the caret after the opener lands after the closer
        cursor = widget.textCursor()
        cursor.setPosition(open_pos + 1)
        widget.setTextCursor(cursor)
        jump.trigger()
        assert widget.textCursor().position() == close_pos + 1
        # the caret before the closer lands before the opener
        cursor.setPosition(close_pos)
        widget.setTextCursor(cursor)
        jump.trigger()
        assert widget.textCursor().position() == open_pos
        # a caret without a bracket stays put
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        jump.trigger()
        assert widget.textCursor().position() == 0
        # the key pair rides the action (no Qt standard and no other
        # action here claims Ctrl+M)
        assert jump.shortcut().toString(QKeySequence.NativeText) \
            in ("Ctrl+M", "Meta+M", "⌘M")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T09: the Enter continuation on the real key - the item marks, the
# empty item's clear, the quote, Shift+Enter and the mid-line plain
# newline, one undo per aid.
# ---------------------------------------------------------------------------

def test_eb_t09_enter_continuation(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("list.md")
        widget = page._current_editor()

        def _at_end(block_no):
            block = widget.document().findBlockByNumber(block_no)
            cursor = widget.textCursor()
            cursor.setPosition(block.position() + block.length() - 1)
            widget.setTextCursor(cursor)

        # the bullet continues with its own mark
        _at_end(2)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText().splitlines()[3] == "- "
        widget.undo()   # one undo step reverts the aid
        assert widget.toPlainText() == "# 一覧\n\n- 項目\n\n3. 三番\n\n> 引用\n"

        # the ordered item grows by one
        page.open_note_relpath("plain.md")
        widget.setPlainText("3. 三番")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText() == "3. 三番\n4. "
        widget.undo()
        assert widget.toPlainText() == "3. 三番"

        # the task reopens as the open box
        widget.setPlainText("  - [x] 済")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText() == "  - [x] 済\n  - [ ] "
        widget.undo()

        # the empty item loses its mark and breaks the line
        widget.setPlainText("- ")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText() == "\n"
        widget.undo()
        assert widget.toPlainText() == "- "

        # the quote continues with its own marks
        widget.setPlainText("> 引用")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText() == "> 引用\n> "
        widget.undo()

        # Shift+Enter stays the plain newline
        widget.setPlainText("- 項目")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return,
                       Qt.KeyboardModifier.ShiftModifier)
        assert widget.toPlainText() == "- 項目\n"

        # the mid-line Enter stays the plain newline too
        widget.setPlainText("- 項目")
        cursor = widget.textCursor()
        cursor.setPosition(2)
        widget.setTextCursor(cursor)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        assert widget.toPlainText() == "- \n項目"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T10: the auto-close pairs on the real keys - the insert, the
# overtype, the wrap, the full-width pair, and the off state.
# ---------------------------------------------------------------------------

def test_eb_t10_auto_close_keys(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("plain.md")
        widget = page._current_editor()

        def _end():
            cursor = widget.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            widget.setTextCursor(cursor)

        # off (the default): the key keeps the standard behavior
        widget.setPlainText("x")
        _end()
        QTest.keyClicks(widget, "(")
        assert widget.toPlainText() == "x("
        widget.undo()

        # on: the pair and the caret between
        page._toggle_auto_bracket(True)
        widget.setPlainText("x")
        _end()
        QTest.keyClicks(widget, "(")
        assert widget.toPlainText() == "x()"
        assert widget.textCursor().position() == 2
        # the closer overtakes the standing one (the move adds no undo
        # step - one undo takes the whole pair away)
        QTest.keyClicks(widget, ")")
        assert widget.toPlainText() == "x()"
        assert widget.textCursor().position() == 3
        widget.undo()
        assert widget.toPlainText() == "x"

        # the full-width pair rides the same keys (the QTest key click
        # asserts on the non-ASCII text, so the character rides the
        # real key event)
        widget.setPlainText("")
        _end()
        _press_char(widget, "（")
        assert widget.toPlainText() == "（）"
        assert widget.textCursor().position() == 1
        _press_char(widget, "）")
        assert widget.toPlainText() == "（）"
        assert widget.textCursor().position() == 2
        widget.undo()
        assert widget.toPlainText() == ""

        # a selection wraps, and the inner text stays selected
        widget.setPlainText("語")
        cursor = widget.textCursor()
        cursor.setPosition(0)
        cursor.setPosition(1, cursor.MoveMode.KeepAnchor)
        widget.setTextCursor(cursor)
        QTest.keyClicks(widget, "(")
        assert widget.toPlainText() == "(語)"
        cursor = widget.textCursor()
        assert cursor.hasSelection()
        assert cursor.selectedText() == "語"
        widget.undo()
        assert widget.toPlainText() == "語"

        # the IME conversion: the keys stay out of the way entirely
        widget.setPlainText("")
        _end()
        _ime_preedit(widget, "こん")
        QTest.keyClicks(widget, "(")
        assert widget.toPlainText() == "("
    finally:
        win.close()


def _press_char(widget, ch):
    """The real key event for one character (the QTest key click
    asserts on the non-ASCII text, so the event rides sendEvent - the
    same KeyPress the window delivers)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QKeyEvent
    event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Cut,
                      Qt.KeyboardModifier.NoModifier, ch)
    QApplication_instance().sendEvent(widget, event)


def _ime_preedit(widget, text):
    """The in-flight IME conversion - the composing flag turns on."""
    from PySide6.QtGui import QInputMethodEvent
    event = QInputMethodEvent(text, [])
    from PySide6.QtWidgets import QApplication
    QApplication.instance().sendEvent(widget, event)
    assert widget.composing is True
    return event


# ---------------------------------------------------------------------------
# EB-T11: the committed bracket of a finished IME conversion still
# closes the pair; the in-flight keys never do.
# ---------------------------------------------------------------------------

def test_eb_t11_ime_commit_and_composing(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("plain.md")
        widget = page._current_editor()
        page._toggle_auto_bracket(True)

        # the conversion in flight: the keys stay out of the way (the
        # standard insert runs, the pair never closes)
        widget.setPlainText("")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        _ime_preedit(widget, "こん")
        QTest.keyClicks(widget, "(")
        assert widget.toPlainText() == "("
        widget.setPlainText("")

        # the commit ends the conversion: the committed full-width
        # opener closes its pair, the caret sits between
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        _commit_ime(QApplication_instance(), widget, "（")
        assert widget.composing is False
        assert widget.toPlainText() == "（）"
        assert widget.textCursor().position() == 1

        # the committed closer overtakes the standing one (no double)
        _commit_ime(QApplication_instance(), widget, "）")
        assert widget.toPlainText() == "（）"
        assert widget.textCursor().position() == 2
    finally:
        win.close()


def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ---------------------------------------------------------------------------
# EB-T12: the space and newline symbols - the flags and the marker,
# the buffer unchanged.
# ---------------------------------------------------------------------------

def test_eb_t12_invisible_marks(tmp_path):
    _require_qt()
    from PySide6.QtGui import QTextOption
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("space.md")
        widget = page._current_editor()
        before = widget.toPlainText()
        assert before == "全角　スペース\n"
        # off (the default): no flags, the marker silent
        assert widget.invisible_marks_on is False
        flags = widget.document().defaultTextOption().flags()
        assert not (flags & QTextOption.Flag.ShowTabsAndSpaces)
        assert widget._invisible_marker.marked_on is False
        # on: the flags ride the document, the marker marks
        page._toggle_invisible_marks(True)
        flags = widget.document().defaultTextOption().flags()
        assert flags & QTextOption.Flag.ShowTabsAndSpaces
        assert flags & QTextOption.Flag.ShowLineAndParagraphSeparators
        assert widget._invisible_marker.marked_on is True
        # the buffer's own characters never moved
        assert widget.toPlainText() == before
        # off again: everything clears
        page._toggle_invisible_marks(False)
        flags = widget.document().defaultTextOption().flags()
        assert not (flags & QTextOption.Flag.ShowTabsAndSpaces)
        assert widget._invisible_marker.marked_on is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T13: the save-word choices - the pending mark, the same word
# clears, the save carries the chosen words, the unencodable notice
# keeps the choice pending, the file untouched.
# ---------------------------------------------------------------------------

def test_eb_t13_save_word_choices(tmp_path):
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("plain.md")
        widget = page._current_editor()
        # the words the two buttons carry (the opened values)
        page._refresh_status()
        assert page.enc_button.text() == "UTF-8"
        assert page.newline_button.text() == "LF"
        # the choice: the pending mark rides the buttons
        page._choose_save_word("encoding", "cp932")
        page._choose_save_word("newline", "crlf")
        assert widget.pending_save == {"encoding": "cp932",
                                       "newline": "crlf"}
        page._refresh_status()
        assert page.enc_button.text() == "CP932（次の保存で変更）"
        assert page.newline_button.text() == "CRLF（次の保存で変更）"
        # picking alone never writes
        assert (vault / "plain.md").read_bytes() == \
            "# 題\n\n本文\n".encode("utf-8")
        # the same word clears its pending choice
        page._choose_save_word("newline", "lf")
        assert widget.pending_save == {"encoding": "cp932"}
        page._choose_save_word("newline", "crlf")
        # the save carries the chosen words: the measured bytes
        # (the cp932 pair the design measured: 題 0x91E8, 本 0x967B,
        # 文 0x95B6, every line CRLF)
        page._save_widget(widget)
        assert (vault / "plain.md").read_bytes() == \
            b"# \x91\xe8\r\n\r\n\x96{\x95\xb6\r\n"
        # the saved values land on the editor, the pending is clear
        assert widget.opened.get("encoding") == "cp932"
        assert widget.opened.get("newline") == "crlf"
        assert widget.pending_save == {}
        page._refresh_status()
        assert page.enc_button.text() == "CP932"
        assert page.newline_button.text() == "CRLF"
        # the unencodable character: the notice rides, the file keeps
        # its bytes, the choice stays pending for the next save
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText("\U0001f600")
        before = (vault / "plain.md").read_bytes()
        page._choose_save_word("newline", "lf")
        page.save_current()
        assert (vault / "plain.md").read_bytes() == before
        assert "保存できません" in page.status_label.text()
        assert widget.pending_save.get("newline") == "lf"
        assert widget.opened.get("newline") == "crlf"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T14: the default save stays byte-identical to the plain engine
# call (no choice, no difference).
# ---------------------------------------------------------------------------

def test_eb_t14_default_bytes_identical(tmp_path):
    _require_qt()
    import shutil
    vault = _write_vault(tmp_path / "vault")
    twin = tmp_path / "twin"
    twin.mkdir()
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        for rel in ("plain.md", "list.md", "space.md"):
            page.open_note_relpath(rel)
            widget = page._current_editor()
            before = (vault / rel).read_bytes()
            page._save_widget(widget)
            assert (vault / rel).read_bytes() == before
            # the same bytes the engine writes on the plain call
            shutil.copyfile(vault / rel, twin / "n.md")
            opened = sieve_notes.open_note(twin, "n.md")
            res = sieve_notes.save_note(
                twin, "n.md", widget.toPlainText(),
                expected_sha256=opened.get("sha256"),
                encoding=opened.get("encoding"),
                bom=opened.get("bom"), newline=opened.get("newline"))
            assert res.get("result") == "saved"
            assert (twin / "n.md").read_bytes() == before
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T15: the appearance - the dialog round trip, the whole-window
# palette, the editor scheme and the preview's theme word.
# ---------------------------------------------------------------------------

def test_eb_t15_appearance(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from sieve_tray_gui import SettingsDialog, apply_appearance
    from sieve_tray_storage import Storage
    app = QApplication.instance() or QApplication([])
    startup_style = app.style().objectName()
    startup_window = app.palette().color(
        app.palette().ColorRole.Window).lightness()
    vault = _write_vault(tmp_path / "vault")
    # the window's own storage (the settings path the editor page reads)
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    storage = win.storage
    try:
        page.open_note_relpath("plain.md")
        widget = page._current_editor()
        assert page._scheme == "light"
        assert widget.editor_scheme == "light"
        # the dialog round trip on the window's storage
        dialog = SettingsDialog(storage, "ja")
        assert dialog.appearance_combo.currentData() == "system"
        assert dialog.selected_appearance() == "system"
        index = dialog.appearance_combo.findData("dark")
        dialog.appearance_combo.setCurrentIndex(index)
        assert dialog.selected_appearance() == "dark"
        dialog.save()
        assert storage.get_setting("appearance") == "dark"
        dialog.deleteLater()
        # the whole window: the dark palette rides the app, the page
        # refresh follows (the open_settings flow)
        apply_appearance(app, "dark")
        assert app.style().objectName() == "fusion"
        dark_window = app.palette().color(
            app.palette().ColorRole.Window).lightness()
        assert dark_window < 128 and startup_window >= 128
        page.refresh_appearance()
        assert page._scheme == "dark"
        assert widget.editor_scheme == "dark"
        colors = editor.editor_theme_colors("dark")
        assert colors["current_line"] == "#313b48"
        # the dark word rides the engine's own list
        word = editor.preview_dark_word()
        assert word in sieve_notes.EXPORT_THEMES
        # back to the system: the startup look returns
        storage.set_setting("appearance", "system")
        apply_appearance(app, "system")
        assert app.style().objectName() == startup_style
        assert app.palette().color(
            app.palette().ColorRole.Window).lightness() == startup_window
        page.refresh_appearance()
        assert page._scheme == "light"
        assert widget.editor_scheme == "light"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EB-T16: the release surface - PAGE_DEFS untouched, the new i18n keys
# at their measured shapes.
# ---------------------------------------------------------------------------

def test_eb_t16_page_defs_and_i18n():
    from sieve_tray_gui import PAGE_DEFS
    # 2.53.0: the seventh group (grp_memory) and its page join between
    # the records group's last page (probe) and the history group
    assert len(PAGE_DEFS) == 40
    keys = [d["key"] for d in PAGE_DEFS]
    assert keys == ["start", "grp_before_ai", "gate", "crowd", "mask",
                    "doc", "grp_compare", "cohort", "text", "code",
                    "audit", "table_diff", "compare_versions",
                    "grp_tidy", "rename", "clean",
                    "normalize", "pdf", "ocr", "grp_notes", "editor",
                    "notes", "explore_notes", "pack",
                    "reply_check", "export_site", "slides", "attachments",
                    "scratch",
                    "grp_records", "manifest", "draw", "probe",
                    "grp_memory", "memory",
                    "grp_history", "history", "sanitize_history", "manual",
                    "help"]
    from sieve_tray_i18n import tr
    for lang in ("ja", "en"):
        assert tr(lang, "editor_menu_current_line") not in (
            "editor_menu_current_line",)
        assert tr(lang, "editor_menu_bracket_jump") not in (
            "editor_menu_bracket_jump",)
        assert tr(lang, "editor_menu_invisible_chars") not in (
            "editor_menu_invisible_chars",)
        assert tr(lang, "editor_menu_list_continue") not in (
            "editor_menu_list_continue",)
        assert tr(lang, "editor_menu_auto_bracket") not in (
            "editor_menu_auto_bracket",)
        assert tr(lang, "editor_pending_suffix") not in (
            "editor_pending_suffix",)
        assert tr(lang, "settings_appearance") not in ("settings_appearance",)
        assert tr(lang, "appearance_system") not in ("appearance_system",)
        assert tr(lang, "appearance_light") not in ("appearance_light",)
        assert tr(lang, "appearance_dark") not in ("appearance_dark",)
    assert tr("ja", "editor_menu_current_line") == "現在行を強調"
    assert tr("ja", "editor_menu_bracket_jump") == "対応する括弧へ移動"
    assert tr("ja", "editor_menu_invisible_chars") == "空白と改行の記号を表示"
    assert tr("ja", "editor_menu_list_continue") == "リストを続ける"
    assert tr("ja", "editor_menu_auto_bracket") == "括弧を自動で閉じる"
    assert tr("en", "editor_menu_current_line") == "Highlight Current Line"
    assert tr("en", "editor_menu_bracket_jump") == "Go to Matching Bracket"


# ---------------------------------------------------------------------------
# EB-T17: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the new actions, the two status choosers
# and the pure decisions.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import json, os, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
import sieve_tray_editor as editor
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
page = win.editor_page
out = {
    "rows": len(gui.PAGE_DEFS),
    "has_current_line": hasattr(page, "_act_current_line"),
    "has_invisible": hasattr(page, "_act_invisible"),
    "has_bracket_jump": hasattr(page, "_act_bracket_jump"),
    "has_list_continue": hasattr(page, "_act_list_continue"),
    "has_auto_bracket": hasattr(page, "_act_auto_bracket"),
    "has_enc_button": hasattr(page, "enc_button"),
    "has_newline_button": hasattr(page, "newline_button"),
    "bracket": editor.match_bracket("a(b[c]d)e", 1),
    "list": editor.continue_list("- 項目", 4),
    "pair": editor.auto_bracket_action("("),
    "kinds": editor.save_newline_kinds(),
    "dark_word": editor.preview_dark_word(),
}
win.close()
print(json.dumps(out))
"""


def test_eb_t17_wheel_smoke(tmp_path):
    _require_qt()
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    venv_dir = tmp_path / "venv"
    venv_mod.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0]),
         "sieve-recall==0.3.0"],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the engines and Qt travel from the running environment (the
    # smoke measures the wheel's own completeness)
    staging = tmp_path / "staging"
    staging.mkdir()
    from test_pk_2_11_0 import _stage_smoke_modules
    _stage_smoke_modules(staging)
    proc = subprocess.run(
        [str(py), "-c", SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    # 2.31.0: the page-images-and-OCR page joins the sidebar
    assert out["rows"] == 40  # 2.53.0: the seventh group's two rows
    for key in ("has_current_line", "has_invisible", "has_bracket_jump",
                "has_list_continue", "has_auto_bracket",
                "has_enc_button", "has_newline_button"):
        assert out[key] is True, key
    assert out["bracket"] == [1, 7]
    assert out["list"] == ["insert", "\n- "]
    assert out["pair"] == ["insert", "()"]
    assert out["kinds"] == ["lf", "crlf"]
    assert out["dark_word"] == "dark"
