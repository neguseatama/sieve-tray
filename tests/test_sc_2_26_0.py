"""The 2.26.0 tests: the editor's bookmarks, snippets and word
completion.

The pure layer runs without Qt and re-pins the design values:
``toggle_bookmark`` / ``shift_bookmarks`` / ``next_bookmark`` answer
the measured mark moves (the delete of a marked line drops the mark,
the ends wrap), ``expand_snippet`` answers the measured {{cursor}} /
{{date}} / {{time}} expansions (every other {{...}} stays literal),
``filter_snippets`` answers the measured partial match, and
``word_candidates`` answers the measured candidate order (the
frequency first, the first appearance for the ties, the word being
typed stays out).

The GUI tests ride the real inputs like the rest of the suite: the
bookmark pair rides the menu actions and the mark column appears
beside the line numbers, an insert and a delete of lines move the
marks with the lines (the document signal carries the change once per
edit), the snippet dialog lists the built-ins and the user's own
rows, the filter keeps the list's order and the insert lands at the
caret with the {{cursor}} offset, the add form refuses a duplicate
name, and the word completion opens on the action only - the keys
choose, Enter replaces the typed fragment, Esc closes.

The IME events go through the same QInputMethodEvent path the 2.24.0
tests use, the wheel smoke builds the wheel, installs it into a fresh
venv and reads the new actions and the pure decisions out of the
installed tree.
"""

import json
import os
import subprocess
import sys
import venv as venv_mod
from datetime import datetime
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_editor as editor
from test_rn_2_12_0 import _editor_window, _require_qt

REPO_ROOT = Path(__file__).resolve().parent.parent


def _write_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "marks.md").write_bytes(
        "一行目\n二行目\n三行目\n四行目\n五行目\n".encode("utf-8"))
    (root / "words.md").write_bytes(
        "alpha alpine alpha beta alp\n".encode("utf-8"))
    (root / "ja.md").write_bytes(
        "設計 設計図 設計\n".encode("utf-8"))
    (root / "other.md").write_bytes("# 他\n\nほかのノート\n".encode("utf-8"))
    return root


# ---------------------------------------------------------------------------
# SC-T01: the bookmark pure layer - the design values.
# ---------------------------------------------------------------------------

def test_sc_t01_bookmark_pure():
    assert editor.toggle_bookmark((2, 5), 5) == (2,)
    assert editor.toggle_bookmark((2, 5), 3) == (2, 3, 5)
    assert editor.next_bookmark((2, 5, 9), 5, +1) == 9
    assert editor.next_bookmark((2, 5, 9), 9, +1) == 2
    assert editor.next_bookmark((2, 5, 9), 2, -1) == 9
    assert editor.next_bookmark((), 1, +1) is None
    assert editor.shift_bookmarks((2, 5, 9), 4, +2) == (2, 7, 11)
    assert editor.shift_bookmarks((2, 5, 9), 5, -1) == (2, 8)
    # the mark of a deleted line disappears, the lines after it slide
    assert editor.shift_bookmarks((2, 5, 9), 5, -2) == (2, 7)
    # the marks keep their lines when no line moved
    assert editor.bookmark_shift_from_lines(["a", "b"], ["a", "b"]) is None
    assert editor.bookmark_shift_from_lines(
        ["a", "b", "c"], ["a", "x", "y", "c"]) == (2, +1)
    assert editor.bookmark_shift_from_lines(
        ["a", "b", "c"], ["a", "c"]) == (2, -1)
    # the marks never lose their ascending order
    marks = editor.toggle_bookmark(editor.toggle_bookmark((5,), 2), 3)
    assert marks == (2, 3, 5)


# ---------------------------------------------------------------------------
# SC-T02: the snippet pure layer - the design values and the symbols.
# ---------------------------------------------------------------------------

def test_sc_t02_snippet_pure():
    now = datetime(2026, 12, 14, 3, 12)
    assert editor.expand_snippet("a{{cursor}}b", now) == ("ab", 1)
    assert editor.expand_snippet("{{date}} x", now) == ("2026-12-14 x", 12)
    assert editor.expand_snippet("{{x}}", now) == ("{{x}}", 5)
    assert editor.expand_snippet("{{time}}", now) == ("03:12", 5)
    assert editor.filter_snippets(("日付", "表", "Table"), "ta") == ("Table",)
    assert editor.filter_snippets(("日付", "表", "Table"), "") \
        == ("日付", "表", "Table")
    # the three symbols and the literal rest: the built-in bodies
    bodies = dict(editor.SNIPPET_PRESETS)
    assert len(editor.SNIPPET_PRESETS) == 8
    assert editor.expand_snippet(bodies["date"], now)[0] == "2026-12-14"
    assert editor.expand_snippet(bodies["time"], now)[0] == "03:12"
    assert editor.expand_snippet(bodies["heading"], now) == ("## ", 3)
    text, at = editor.expand_snippet(bodies["table"], now)
    assert text == "|  |  |  |\n|---|---|---|\n|  |  |  |" and at == 2
    text, at = editor.expand_snippet(bodies["callout"], now)
    assert text == "> [!note]\n> " and at == len(text)
    text, at = editor.expand_snippet(bodies["code_block"], now)
    assert text == "```\n\n```" and at == 4
    text, at = editor.expand_snippet(bodies["footnote"], now)
    assert text == "[^1]\n\n[^1]: " and at == len(text)
    text, at = editor.expand_snippet(bodies["math_block"], now)
    assert text == "$$\n\n$$" and at == 3
    # the ask holes of the templates stay literal in a snippet body
    assert editor.expand_snippet("{{ask:名前}} {{title}}", now) \
        == ("{{ask:名前}} {{title}}", len("{{ask:名前}} {{title}}"))


# ---------------------------------------------------------------------------
# SC-T03: the word completion pure layer - the design values, the word
# kinds and the caret fragment.
# ---------------------------------------------------------------------------

def test_sc_t03_word_candidates_pure():
    assert editor.word_candidates(
        "alpha alpine alpha beta alp", "al") == ("alpha", "alpine")
    assert editor.word_candidates("abc", "a") == ()
    assert editor.word_candidates("設計 設計図 設計", "設計") == ("設計図",)
    # the ties ride the first appearance
    assert editor.word_candidates(
        "baa bab baa zap", "ba") == ("baa", "bab")
    assert editor.word_candidates(
        "bab baa zap", "ba") == ("bab", "baa")
    # the limit holds
    words = " ".join(f"w{i:02d}" for i in range(12))
    assert len(editor.word_candidates(words, "w0")) == 8
    # the word kinds: a kind change splits, the other characters
    # separate
    assert editor._split_words("IPv6対応とラーメン、人々のこだま") \
        == ["IPv6", "対応", "と", "ラーメン", "人々", "のこだま"]
    assert editor._split_words("word_2 word_2") == ["word_2", "word_2"]
    # the caret fragment: one kind's run before the caret
    assert editor.word_prefix_at("alpha alp", 8) == "al"
    assert editor.word_prefix_at("設計図の", 3) == "設計図"
    assert editor.word_prefix_at("a b", 3) == "b"
    assert editor.word_prefix_at("a b", 0) == ""
    assert editor.word_prefix_at("a+b", 3) == "b"


# ---------------------------------------------------------------------------
# SC-T04: the bookmark marks - the actions, the F2 pair, the follow of
# the lines and the tab's own state (never saved).
# ---------------------------------------------------------------------------

def test_sc_t04_bookmarks_gui(tmp_path):
    _require_qt()
    from PySide6.QtGui import QKeySequence
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("marks.md")
        widget = page._current_editor()

        def _caret_line(no):
            cursor = widget.textCursor()
            cursor.setPosition(
                widget.document().findBlockByNumber(no - 1).position())
            widget.setTextCursor(cursor)

        # no marks, no column - the layout is the previous release's
        assert widget.bookmarks == ()
        assert not widget._bookmark_gutter.isVisibleTo(widget)

        # the toggle rides the action: the mark column appears
        page._act_bookmark_toggle.trigger()
        assert widget.bookmarks == (1,)
        assert widget._bookmark_gutter.isVisibleTo(widget)
        # the second toggle takes the mark back and closes the column
        page._act_bookmark_toggle.trigger()
        assert widget.bookmarks == ()
        assert not widget._bookmark_gutter.isVisibleTo(widget)
        page._act_bookmark_toggle.trigger()

        # the marks of two lines: 二行目 and 四行目
        _caret_line(2)
        page._act_bookmark_toggle.trigger()
        _caret_line(4)
        page._act_bookmark_toggle.trigger()
        assert widget.bookmarks == (1, 2, 4)

        # the next mark from 四行目 (the last) wraps to 一行目, then
        # the walk visits 二行目 and 四行目 in order
        page._goto_next_bookmark()
        assert widget.textCursor().blockNumber() + 1 == 1
        page._goto_next_bookmark()
        assert widget.textCursor().blockNumber() + 1 == 2
        page._goto_next_bookmark()
        assert widget.textCursor().blockNumber() + 1 == 4
        # the previous mark from 一行目 wraps to 四行目, then to 二行目
        _caret_line(1)
        page._goto_prev_bookmark()
        assert widget.textCursor().blockNumber() + 1 == 4
        page._goto_prev_bookmark()
        assert widget.textCursor().blockNumber() + 1 == 2

        # the lines carry the marks: two new lines above move both
        cursor = widget.textCursor()
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        cursor.insertText("新\n新\n")
        assert widget.bookmarks == (3, 4, 6)
        widget.undo()
        assert widget.bookmarks == (1, 2, 4)

        # the delete of a marked line drops that mark, the others slide
        block = widget.document().findBlockByNumber(1)
        cursor = widget.textCursor()
        cursor.setPosition(block.position())
        cursor.setPosition(widget.document()
                           .findBlockByNumber(2).position(),
                           cursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        assert widget.bookmarks == (1, 3)
        widget.undo()   # the line returns, its dropped mark stays gone
        assert widget.bookmarks == (1, 4)

        # the mark state is the tab's own: the other tab holds none
        page.open_note_relpath("other.md")
        other = page._current_editor()
        assert other.bookmarks == ()
        assert not other._bookmark_gutter.isVisibleTo(other)
        page._goto_next_bookmark()   # no marks, the caret stays
        assert other.textCursor().blockNumber() == 0

        # the keys ride the actions (the pairs no Qt standard claims)
        assert page._act_bookmark_toggle.shortcut().toString(
            QKeySequence.NativeText) in ("Ctrl+F2", "Meta+F2", "⌘F2")
        assert page._act_bookmark_next.shortcut().toString(
            QKeySequence.NativeText) in ("F2",)
        assert page._act_bookmark_prev.shortcut().toString(
            QKeySequence.NativeText) in ("Shift+F2", "Meta+Shift+F2",
                                         "⇧⌘F2", "⌘⇧F2", "⇧F2")
        assert page._act_snippets.shortcut().toString(
            QKeySequence.NativeText) in ("Ctrl+Shift+I", "Meta+Shift+I",
                                         "⌘⇧I", "⇧⌘I")
        assert page._act_word_complete.shortcut().toString(
            QKeySequence.NativeText) in ("Ctrl+Space", "Meta+Space",
                                         "⌘Space", "⌥Space", "Ctrl+Space")
    finally:
        win.close()


def test_sc_t04b_bookmarks_not_saved(tmp_path):
    """A reopened note starts without the marks (the tab's own state,
    never saved)."""
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("marks.md")
        widget = page._current_editor()
        page._act_bookmark_toggle.trigger()
        assert widget.bookmarks == (1,)
        # a real save keeps the bytes as they were
        before = (vault / "marks.md").read_bytes()
        page.save_current()
        assert (vault / "marks.md").read_bytes() == before
        # the tab closes, the same note comes back without the marks
        page._close_current_tab()
        page.open_note_relpath("marks.md")
        widget = page._current_editor()
        assert widget.bookmarks == ()
        assert not widget._bookmark_gutter.isVisibleTo(widget)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# SC-T05: the snippet dialog - the list, the filter, the insert at the
# caret, the user's own rows and the duplicate refusal.
# ---------------------------------------------------------------------------

def test_sc_t05_snippets_gui(tmp_path):
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("marks.md")
        widget = page._current_editor()

        # the built-ins first, in the preset order, then the user's
        # own (none yet)
        dialog = _snippet_dialog(page)
        names = [dialog.list.item(i).text()
                 for i in range(dialog.list.count())]
        assert names == ["日付", "時刻", "見出し", "表", "コールアウト",
                         "コードブロック", "脚注", "数式ブロック"]

        # the filter keeps the partial case-insensitive matches in the
        # list's own order
        dialog.filter_edit.setText("コ")
        names = [dialog.list.item(i).text()
                 for i in range(dialog.list.count())]
        assert names == ["コールアウト", "コードブロック"]
        dialog.filter_edit.setText("")
        assert dialog.list.count() == 8

        # the insert lands at the caret; the {{cursor}} mark holds the
        # caret spot (one undo step brings the note back)
        cursor = widget.textCursor()
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        dialog.list.setCurrentRow(2)   # 見出し
        dialog._accept_choice()
        assert dialog.result() == dialog.DialogCode.Accepted
        page._insert_snippet(widget, dialog.chosen_body)
        assert widget.toPlainText().startswith("## 一行目")
        widget.undo()
        assert widget.toPlainText() == "一行目\n二行目\n三行目\n四行目\n五行目\n"

        # the table: the caret lands in the first cell
        cursor = widget.textCursor()
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        page._insert_snippet(widget, dict(editor.SNIPPET_PRESETS)["table"])
        assert widget.toPlainText().startswith(
            "|  |  |  |\n|---|---|---|\n|  |  |  |")
        assert widget.textCursor().columnNumber() == 2
        widget.undo()

        # the date and the time expand at the insert moment
        cursor = widget.textCursor()
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        page._insert_snippet(widget, dict(editor.SNIPPET_PRESETS)["date"])
        assert widget.toPlainText().startswith("20")
        widget.undo()

        # the user's own snippet joins the list (the add form is the
        # dialog's own; the values land in the settings store)
        page._user_snippets.append({"name": "署名", "body": "―― {{cursor}}"})
        page._save_user_snippets()
        dialog = _snippet_dialog(page)
        names = [dialog.list.item(i).text()
                 for i in range(dialog.list.count())]
        assert names[-1] == "署名"
        assert len(page._user_snippets) == 1
        assert json.loads(page.storage.get_setting("editor_snippets")) \
            == [{"name": "署名", "body": "―― {{cursor}}"}]

        # the delete rides the same dialog and the store follows
        dialog.list.setCurrentRow(dialog.list.count() - 1)
        assert dialog.delete_btn.isEnabled()
        dialog._delete_snippet()
        assert page._user_snippets == []
        assert page.storage.get_setting("editor_snippets") == "[]"

        # the built-ins never leave: the delete button stays off
        dialog.list.setCurrentRow(0)
        assert not dialog.delete_btn.isEnabled()

        # the duplicate refusal: the built-in names and the user's own
        # names are both taken
        from PySide6.QtWidgets import QDialog
        taken = {"日付"}
        add = _snippet_add_form(page, taken)
        add.name_edit.setText("日付")
        add._on_accept()
        assert not add.result() == QDialog.DialogCode.Accepted
        assert "すでに" in add.message_label.text()
        add.name_edit.setText("新しい名前")
        add._on_accept()
        assert add.result() == QDialog.DialogCode.Accepted
        assert add.values() == {"name": "新しい名前", "body": ""}
        # an empty name stays out too
        add2 = _snippet_add_form(page, set())
        add2.name_edit.setText("   ")
        add2._on_accept()
        assert not add2.result() == QDialog.DialogCode.Accepted
    finally:
        win.close()


def _snippet_dialog(page):
    import sieve_tray_gui as gui
    return gui._SnippetDialog(page)


def _snippet_add_form(page, taken):
    import sieve_tray_gui as gui
    return gui._SnippetAddDialog(taken, page._)


# ---------------------------------------------------------------------------
# SC-T06: the word completion - the action opens, the keys choose, the
# confirm replaces the typed fragment, Esc closes, the IME keeps out.
# ---------------------------------------------------------------------------

def test_sc_t06_word_completion_gui(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QKeyEvent
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("words.md")
        widget = page._current_editor()
        controller = page._word_completion

        def _caret_end_of_word():
            cursor = widget.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            cursor.movePosition(cursor.MoveOperation.Left)
            widget.setTextCursor(cursor)

        # the action's own open: the note's own words, the frequency
        # first, the typed fragment stays out
        _caret_end_of_word()
        page._act_word_complete.trigger()
        popup = controller._popups[widget]
        assert popup.isVisible()
        assert [popup.list.item(i).text()
                for i in range(popup.list.count())] == ["alpha", "alpine"]

        # the Down key moves the selection, the Enter key confirms:
        # the typed fragment becomes the word
        popup.list.setCurrentRow(0)
        widget.keyPressEvent(QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_Down,
            Qt.KeyboardModifier.NoModifier))
        assert popup.list.currentRow() == 1
        widget.keyPressEvent(QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_Return,
            Qt.KeyboardModifier.NoModifier))
        assert not popup.isVisible()
        assert widget.toPlainText() == "alpha alpine alpha beta alpine\n"

        # the Esc key closes the list, the note keeps its text
        widget.setPlainText("alpha alpine alpha beta alp\n")
        widget._bookmark_prev_text = widget.toPlainText()
        _caret_end_of_word()
        page._act_word_complete.trigger()
        popup = controller._popups[widget]
        assert popup.isVisible()
        widget.keyPressEvent(QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape,
            Qt.KeyboardModifier.NoModifier))
        assert not popup.isVisible()
        assert widget.toPlainText() == "alpha alpine alpha beta alp\n"

        # the typing goes on while the list is open and the list
        # follows it (nothing left closes it)
        widget.setPlainText("alpha alpine alpha beta alpi\n")
        widget._bookmark_prev_text = widget.toPlainText()
        _caret_end_of_word()
        page._act_word_complete.trigger()
        popup = controller._popups[widget]
        assert popup.isVisible()
        widget.keyPressEvent(QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_A,
            Qt.KeyboardModifier.NoModifier, "a"))
        assert widget.toPlainText() == "alpha alpine alpha beta alpia\n"
        assert not popup.isVisible()   # "alpia" matches nothing

        # the Japanese words ride the same list (the kanji run is one
        # word; the word being typed stays out)
        page.open_note_relpath("ja.md")
        widget = page._current_editor()
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.movePosition(cursor.MoveOperation.Left)
        widget.setTextCursor(cursor)
        page._act_word_complete.trigger()
        popup = controller._popups[widget]
        assert popup.isVisible()
        assert [popup.list.item(i).text()
                for i in range(popup.list.count())] == ["設計図"]

        # the IME conversion closes the list
        from test_eb_2_24_0 import _ime_preedit
        _ime_preedit(widget, "せっけい")
        assert not popup.isVisible()
        from test_rn_2_12_0 import _commit_ime
        from PySide6.QtWidgets import QApplication
        _commit_ime(QApplication.instance(), widget, "せっけい")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# SC-T07: the version, the page roster and the i18n completeness.
# ---------------------------------------------------------------------------

def test_sc_t07_page_defs_version_and_i18n():
    import sieve_tray
    assert sieve_tray.__version__ == "2.57.0"
    from sieve_tray_gui import PAGE_DEFS
    assert len(PAGE_DEFS) == 40
    from sieve_tray_i18n import STRINGS, tr
    # the ja and the en sets carry exactly the same keys (no missing,
    # no extra)
    assert set(STRINGS["ja"].keys()) == set(STRINGS["en"].keys())
    new_keys = {
        "editor_menu_bookmark_toggle": ("栞を付け外し", "Toggle the Bookmark"),
        "editor_menu_bookmark_next": ("次の栞", "Next Bookmark"),
        "editor_menu_bookmark_prev": ("前の栞", "Previous Bookmark"),
        "editor_menu_snippets": ("スニペット…", "Snippets..."),
        "editor_menu_word_complete": ("単語補完", "Complete the Word"),
        "editor_snippet_title": ("スニペット", "Snippets"),
        "editor_snippet_filter": ("絞り込み", "Filter"),
        "editor_snippet_insert": ("挿入", "Insert"),
        "editor_snippet_add": ("追加…", "Add..."),
        "editor_snippet_delete": ("削除", "Delete"),
        "editor_snippet_add_title": ("スニペットを追加", "Add a Snippet"),
        "editor_snippet_name_label": ("名前", "Name"),
        "editor_snippet_body_label": ("本文", "Body"),
        "editor_snippet_name_needed": ("名前を入れてください。", "Put a name in."),
        "editor_snippet_duplicate": ("同じ名前のスニペットがすでにあります。",
                                     "A snippet with that name already "
                                     "exists."),
        "editor_snippet_name_date": ("日付", "Date"),
        "editor_snippet_name_time": ("時刻", "Time"),
        "editor_snippet_name_heading": ("見出し", "Heading"),
        "editor_snippet_name_table": ("表", "Table"),
        "editor_snippet_name_callout": ("コールアウト", "Callout"),
        "editor_snippet_name_code_block": ("コードブロック", "Code Block"),
        "editor_snippet_name_footnote": ("脚注", "Footnote"),
        "editor_snippet_name_math_block": ("数式ブロック", "Math Block"),
    }
    for key, (ja, en) in new_keys.items():
        assert tr("ja", key) == ja, key
        assert tr("en", key) == en, key
    # the symbols hint carries the same three words on both sides
    for lang in ("ja", "en"):
        hint = tr(lang, "editor_snippet_symbols_hint")
        assert "{{cursor}}" in hint and "{{date}}" in hint \
            and "{{time}}" in hint


# ---------------------------------------------------------------------------
# SC-T08: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the new actions and the pure decisions.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import datetime, json, os, tempfile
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
    "has_bookmark_toggle": hasattr(page, "_act_bookmark_toggle"),
    "has_bookmark_next": hasattr(page, "_act_bookmark_next"),
    "has_bookmark_prev": hasattr(page, "_act_bookmark_prev"),
    "has_snippets": hasattr(page, "_act_snippets"),
    "has_word_complete": hasattr(page, "_act_word_complete"),
    "marks": editor.toggle_bookmark(editor.toggle_bookmark((2,), 5), 5),
    "shift": editor.shift_bookmarks((2, 5, 9), 4, +2),
    "expand": editor.expand_snippet("a{{cursor}}b",
                                    datetime.datetime(2026, 1, 1)),
    "preset_count": len(editor.SNIPPET_PRESETS),
    "width": editor.BOOKMARK_MARK_WIDTH,
    "candidates": editor.word_candidates(
        "alpha alpine alpha beta alp", "al"),
}
win.close()
print(json.dumps(out))
"""


def test_sc_t08_wheel_smoke(tmp_path):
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
    assert out["rows"] == 40
    for key in ("has_bookmark_toggle", "has_bookmark_next",
                "has_bookmark_prev", "has_snippets", "has_word_complete"):
        assert out[key] is True, key
    assert out["marks"] == [2]
    assert out["shift"] == [2, 7, 11]
    assert out["expand"][0] == "ab" and out["expand"][1] == 1
    assert out["preset_count"] == 8
    assert out["width"] == 16
    assert out["candidates"] == ["alpha", "alpine"]
