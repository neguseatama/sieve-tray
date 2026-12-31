"""The 2.25.0 tests: the outline, the heading folds, the split view
and the line operations.

The pure layer runs without Qt and re-pins the design values:
``heading_sections`` answers the measured twelve-line shape (the
frontmatter, the code fence, the closing hashes, the levels),
``move_lines`` and ``duplicate_lines`` answer their measured moves, and
``delete_lines`` answers the measured 案 A (the selection reaching a
line's first character touches that line too, the touched lines go
whole).

The GUI tests ride the real inputs like the rest of the suite: a real
mouse click on the outline tree moves the caret, a real click on the
fold mark hides and shows the section (the buffer's characters never
move), the split pane shares the tab's very document (the typing in
one pane lands in the other, the modified marker stays one), and the
line operations ride the menu actions with one undo step per
operation.  The IME events go through the same QInputMethodEvent path
the 2.24.0 tests use, the default-bytes test keeps the untouched save
byte-identical after a fold round trip, and the wheel smoke builds the
wheel, installs it into a fresh venv and reads the new actions and the
pure decisions out of the installed tree.
"""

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
from test_eb_2_24_0 import _ime_preedit, _press_char

REPO_ROOT = Path(__file__).resolve().parent.parent


def _write_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "outline.md").write_bytes(
        "# 題\n\n序\n## 一\n本文一\n### 一の一\n深い\n## 二\n本文二\n"
        "# 終\n\nおわり\n".encode("utf-8"))
    (root / "plain.md").write_bytes("# 題\n\n本文\n".encode("utf-8"))
    (root / "lines.md").write_bytes("a\nb\nc\nd\n".encode("utf-8"))
    (root / "other.md").write_bytes("# 他\n\nほかのノート\n".encode("utf-8"))
    (root / "long.md").write_bytes(
        ("\n".join(f"# 見出し{i}\n\n本文{i}" for i in range(120))
         + "\n").encode("utf-8"))
    return root


def _hidden_lines(widget):
    """The hidden block numbers of one editor (the fold's own view)."""
    hidden = []
    block = widget.document().firstBlock()
    while block.isValid():
        if not block.isVisible():
            hidden.append(block.blockNumber())
        block = block.next()
    return hidden


# ---------------------------------------------------------------------------
# OL-T01: heading_sections - the measured twelve-line shape and the
# engine's own judgment riding behind it.
# ---------------------------------------------------------------------------

def test_ol_t01_heading_sections():
    text = ("---\ntitle: x\n# コメント（フロントマターの中）\n---\n"
            "# 一\n本文\n## 一の一\n```py\n# 見出しではない\n```\n"
            "## 一の二 ##\n# 二")
    assert editor.heading_sections(text) == [
        (1, "一", 4, 10), (2, "一の一", 6, 9),
        (2, "一の二", 10, 10), (1, "二", 11, 11)]
    # the closing hashes leave the title; a glued hash stays
    assert editor.heading_title("## 題 ##") == "題"
    assert editor.heading_title("## C#") == "C#"
    # the engine's own words: no blank after #, no level seven, the
    # frontmatter and the fences stay out
    assert editor.heading_sections("#見出しではない\n#######  七\n###### 六") \
        == [(6, "六", 2, 2)]
    assert editor.heading_sections("---\n# a\n---\n# b") == [(1, "b", 3, 3)]
    assert editor.heading_sections("```py\n# a\n```\n# b") == [(1, "b", 3, 3)]
    # no heading at all and the empty buffer
    assert editor.heading_sections("本文だけ") == []
    assert editor.heading_sections("") == []
    # the last section rides to the buffer's last line
    assert editor.heading_sections("# a\nbody") == [(1, "a", 0, 1)]


# ---------------------------------------------------------------------------
# OL-T02: move_lines - the measured moves, the edge no-change, the
# repeat-safe selection.
# ---------------------------------------------------------------------------

def test_ol_t02_move_lines():
    assert editor.move_lines("a\nb\nc", (2, 2), "up") == ("b\na\nc", (0, 1))
    assert editor.move_lines("a\nb\nc", (0, 0), "up") == ("a\nb\nc", (0, 0))
    # the down move and the multi-line block (the selection reaching a
    # line's first character touches that line too)
    assert editor.move_lines("a\nb\nc", (0, 0), "down") == ("b\na\nc", (2, 3))
    assert editor.move_lines("a\nb\nc\nd", (2, 4), "up") == \
        ("b\nc\na\nd", (0, 3))
    assert editor.move_lines("a\nb\nc\nd", (2, 4), "down") == \
        ("a\nd\nb\nc", (4, 7))
    # the edges move nowhere and carry the input unchanged
    assert editor.move_lines("a\nb", (2, 2), "down") == ("a\nb", (2, 2))
    assert editor.move_lines("a\nb\nc", (0, 5), "up") == ("a\nb\nc", (0, 5))
    # the returned selection touches the moved lines only - the same
    # operation repeats on it
    text, (start, end) = editor.move_lines("a\nb\nc\nd", (2, 4), "up")
    assert editor._touched_lines(text, (start, end)) == (0, 1)
    text, (start, end) = editor.move_lines("a\nb\nc\nd", (2, 4), "down")
    assert editor._touched_lines(text, (start, end)) == (2, 3)
    # the trailing newline keeps its own line
    assert editor.move_lines("a\nb\n", (0, 0), "down")[0] == "b\na\n"


# ---------------------------------------------------------------------------
# OL-T03: duplicate_lines and delete_lines - the measured values, the
# 案 A delete (the touched lines go whole).
# ---------------------------------------------------------------------------

def test_ol_t03_duplicate_and_delete():
    assert editor.duplicate_lines("a\nb", (0, 0)) == ("a\na\nb", (2, 3))
    assert editor.duplicate_lines("a\nb\nc", (2, 4)) == \
        ("a\nb\nc\nb\nc", (6, 9))
    text, (start, end) = editor.duplicate_lines("a\nb", (0, 0))
    assert editor._touched_lines(text, (start, end)) == (1, 1)
    # the 案 A delete: the positions are 0-based, the selection that
    # reaches c touches b and c, both go whole
    assert editor.delete_lines("a\nb\nc", (2, 4)) == ("a", (1, 1))
    assert editor.delete_lines("a\nb\nc", (0, 5))[0] == ""
    assert editor.delete_lines("a\nb\nc", (0, 0)) == ("b\nc", (0, 0))
    assert editor.delete_lines("a\nb\nc", (2, 3))[0] == "a\nc"
    assert editor.delete_lines("", (0, 0)) == ("", (0, 0))


# ---------------------------------------------------------------------------
# OL-T04: the outline on the real click - the nested tree, the caret
# move, the highlight, the debounced fill.
# ---------------------------------------------------------------------------

def test_ol_t04_outline_click_and_highlight(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("outline.md")
        widget = page._current_editor()
        page._fill_side_panel(widget)
        # the nested tree: 題 owns 一 and 二 (and 一 owns 一の一), 終
        # rides its own top level
        tree = page.outline_tree
        assert tree.topLevelItemCount() == 2
        top = tree.topLevelItem(0)
        assert top.text(0) == "題"
        assert top.data(0, Qt.ItemDataRole.UserRole) == 0
        assert top.childCount() == 2
        assert top.child(0).text(0) == "一"
        assert top.child(0).childCount() == 1
        assert top.child(0).child(0).text(0) == "一の一"
        assert top.child(1).text(0) == "二"
        assert tree.topLevelItem(1).text(0) == "終"
        # a real mouse click on the 終 item moves the caret to line 8
        caret_item = tree.topLevelItem(1)
        rect = tree.visualItemRect(caret_item)
        QTest.mouseClick(tree.viewport(), Qt.MouseButton.LeftButton,
                         pos=rect.center())
        assert widget.textCursor().blockNumber() == 9
        # the highlight rides the caret: the caret inside 終's section
        # bolds the 終 item, the others stay regular
        page._highlight_outline(widget)
        bold = tree.topLevelItem(1).font(0).bold()
        assert bold is True
        assert top.font(0).bold() is False
        # the caret back under 一: the highlight follows
        cursor = widget.textCursor()
        cursor.setPosition(widget.document().findBlockByNumber(4).position())
        widget.setTextCursor(cursor)
        page._highlight_outline(widget)
        assert top.child(0).font(0).bold() is True
        assert tree.topLevelItem(1).font(0).bold() is False
        # a note without headings shows the one-line message
        page.open_note_relpath("lines.md")
        widget2 = page._current_editor()
        page._fill_side_panel(widget2)
        assert page.outline_tree.topLevelItemCount() == 1
        assert page.outline_tree.topLevelItem(0).text(0) \
            == page._("editor_headings_none")
        # the fill never touches the buffer
        assert widget2.toPlainText() == "a\nb\nc\nd\n"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# OL-T05: the fold marks - the real click on the gutter hides and
# shows the section, the buffer stays, the fold-all and the expand-all
# ride their actions, the fold clears on the change and never saves.
# ---------------------------------------------------------------------------

def test_ol_t05_fold_click_and_menus(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt, QPoint
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    # the harness injects the index synchronously - the tab pane takes
    # its visible place the way the finished index worker leaves it
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("outline.md")
        widget = page._current_editor()
        page._fill_side_panel(widget)
        text = widget.toPlainText()
        assert text == ("# 題\n\n序\n## 一\n本文一\n### 一の一\n深い\n"
                        "## 二\n本文二\n# 終\n\nおわり\n")
        assert widget.fold_sections == [(0, 8), (3, 6), (5, 6), (7, 8),
                                        (9, 12)]
        gutter = widget._fold_gutter
        assert gutter.isVisible()

        def _click_line(block_no):
            block = widget.document().findBlockByNumber(block_no)
            top = round(widget.blockBoundingGeometry(block)
                        .translated(widget.contentOffset()).top())
            height = round(widget.blockBoundingRect(block).height())
            QTest.mouseClick(gutter, Qt.MouseButton.LeftButton,
                             pos=QPoint(8, top + height // 2))

        # the click on 題's mark folds the whole first section: the
        # heading's line stays, the body to line 8 hides (the nested
        # headings ride inside their parent's fold)
        _click_line(0)
        assert widget.folded_lines == {0}
        assert _hidden_lines(widget) == [1, 2, 3, 4, 5, 6, 7, 8]
        assert widget.toPlainText() == text   # the buffer never moves
        # the click again unfolds
        _click_line(0)
        assert widget.folded_lines == set()
        assert _hidden_lines(widget) == []
        # a click on a non-heading line does nothing
        _click_line(1)
        assert widget.folded_lines == set()
        assert _hidden_lines(widget) == []

        # the fold-all action: every section folds, the top-level
        # headings stay (the nested ones ride their parents' folds)
        page._act_fold_all.trigger()
        assert _hidden_lines(widget) == [1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12]
        page._act_expand_all.trigger()
        assert _hidden_lines(widget) == []
        # the actions carry no shortcut (the measured lane: no free
        # key pair, the menu carries them)
        assert page._act_fold_all.shortcut().isEmpty()
        assert page._act_expand_all.shortcut().isEmpty()

        # the fold clears on the buffer's change, and the undo carries
        # no fold step (one undo restores the typed word only)
        page._act_fold_all.trigger()
        assert widget.folded_lines
        cursor = widget.textCursor()
        cursor.setPosition(0)
        cursor.insertText("x")
        assert widget.folded_lines == set()
        assert _hidden_lines(widget) == []
        widget.undo()
        assert widget.toPlainText() == text

        # the fold never saves: a folded note saves the very bytes the
        # plain save does
        page._act_fold_all.trigger()
        before = (vault / "outline.md").read_bytes()
        page._save_widget(widget)
        assert (vault / "outline.md").read_bytes() == before
        page._act_expand_all.trigger()

        # a reopened note starts fully expanded (the fold state never
        # saved)
        page._on_close_tab(page.tabs.indexOf(widget))
        page.open_note_relpath("outline.md")
        widget2 = page._current_editor()
        assert widget2.folded_lines == set()
        page._fill_side_panel(widget2)
        assert _hidden_lines(widget2) == []
        # a note without headings carries no gutter
        page.open_note_relpath("lines.md")
        widget3 = page._current_editor()
        page._fill_side_panel(widget3)
        assert widget3.fold_sections == []
        assert not widget3._fold_gutter.isVisibleTo(widget3)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# OL-T06: the folded section opens for the caret - the outline click
# and the search hit land inside the hidden lines and unfold.
# ---------------------------------------------------------------------------

def test_ol_t06_fold_reveals_for_caret_and_find(tmp_path):
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("outline.md")
        widget = page._current_editor()
        page._fill_side_panel(widget)
        page._act_fold_all.trigger()
        assert _hidden_lines(widget)

        # the caret into the hidden body: the section unfolds
        block = widget.document().findBlockByNumber(4)   # 本文一
        cursor = widget.textCursor()
        cursor.setPosition(block.position())
        widget.setTextCursor(cursor)
        page._reveal_folded_cursor(widget)
        assert block.isVisible()
        assert 0 not in widget.folded_lines

        # the search hit inside a folded section unfolds the same way
        page._act_fold_all.trigger()
        assert _hidden_lines(widget)
        page.find_edit.setText("本文二")
        page._find_in_editor(backward=False)
        cursor = widget.textCursor()
        hit = widget.document().findBlockByNumber(8)   # 本文二
        assert cursor.blockNumber() == 8
        page._reveal_folded_cursor(widget)
        assert hit.isVisible()
        page._act_expand_all.trigger()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# OL-T07: the split view - the real menu actions, the shared document
# (the typing lands in both panes, the marker stays one), the combo,
# the sync check, the unsplit that closes nothing.
# ---------------------------------------------------------------------------

def test_ol_t07_split_view(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    try:
        page.open_note_relpath("outline.md")
        page.open_note_relpath("other.md")
        main = page._current_editor()
        assert main.relpath == "other.md"

        # the split action: the pane shows, the very document shares,
        # the combo lists the open tabs with the current note first in
        # the pane
        page._act_split.trigger()
        assert page.split_pane.isVisible()
        assert page.split_editor.document() is main.document()
        assert page.split_combo.count() == 2
        assert page.split_combo.currentData() is main
        # the sync check: default off, enabled for the same note
        assert page.split_sync_cb.isChecked() is False
        assert page.split_sync_cb.isEnabled() is True

        # the typing in the pane lands in the tab (one document, one
        # modified flag, one ● on the tab)
        cursor = page.split_editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        page.split_editor.setTextCursor(cursor)
        _type_char(page.split_editor, "追")
        assert main.toPlainText() == "# 他\n\nほかのノート\n追"
        assert main.document().isModified()
        assert page.tabs.tabText(page.tabs.indexOf(main)).count("●") == 1
        main.undo()
        assert main.toPlainText() == "# 他\n\nほかのノート\n"

        # the undo rides the same stack from either pane
        cursor = main.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        main.setTextCursor(cursor)
        _type_char(main, "一")
        assert page.split_editor.toPlainText() \
            == "# 他\n\nほかのノート\n一"
        page.undo_current()
        assert page.split_editor.toPlainText() == "# 他\n\nほかのノート\n"

        # the combo moves the pane to the other tab's document
        outline_widget = None
        for i in range(page.split_combo.count()):
            data = page.split_combo.itemData(i)
            if data.relpath == "outline.md":
                outline_widget = data
        page.split_combo.setCurrentIndex(
            page.split_combo.findData(outline_widget))
        assert page.split_editor.document() is outline_widget.document()
        # a different note in the pane greys the sync check out
        assert page.split_sync_cb.isEnabled() is False
        # and the sync never moves the pane's scroll then
        page.split_sync_cb.setChecked(True)
        sb = outline_widget.verticalScrollBar()
        sb.setValue(sb.maximum())
        assert page.split_editor.verticalScrollBar().value() == 0
        page.split_sync_cb.setChecked(False)

        # back to the same note: the sync rides the ratio
        page.split_combo.setCurrentIndex(
            page.split_combo.findData(main))
        assert page.split_sync_cb.isEnabled() is True
        # put the long note in the pane through the tabs themselves
        page.open_note_relpath("long.md")
        current = page._current_editor()
        page.split_combo.setCurrentIndex(
            page.split_combo.findData(current))
        assert page.split_editor.document() is current.document()
        page.split_sync_cb.setChecked(True)
        target = current.verticalScrollBar()
        target.setValue(target.maximum())
        split_sb = page.split_editor.verticalScrollBar()
        assert split_sb.maximum() > 0
        assert split_sb.value() == split_sb.maximum()
        target.setValue(0)
        assert split_sb.value() == 0
        page.split_sync_cb.setChecked(False)

        # the unsplit action: the pane leaves, the tabs stay
        count = page.tabs.count()
        page._act_unsplit.trigger()
        assert not page.split_pane.isVisible()
        assert page.tabs.count() == count
        # the split state never saved (no settings key, no restore)
        assert win.storage.get_setting("editor_split") == ""
        assert win.storage.get_setting("editor_fold") == ""
        assert win.storage.get_setting("editor_outline") == ""
    finally:
        win.close()


# ---------------------------------------------------------------------------
# OL-T08: the line operations on the menu actions - one undo per
# operation, the multi-line selection carries the reached line, the
# keys hold no conflict.
# ---------------------------------------------------------------------------

def test_ol_t08_line_operations(tmp_path):
    _require_qt()
    from PySide6.QtGui import QKeySequence
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("lines.md")
        widget = page._current_editor()

        def _caret_at(pos):
            cursor = widget.textCursor()
            cursor.setPosition(pos)
            widget.setTextCursor(cursor)

        def _select(start, end):
            cursor = widget.textCursor()
            cursor.setPosition(start)
            cursor.setPosition(end, cursor.MoveMode.KeepAnchor)
            widget.setTextCursor(cursor)

        # the duplicate: the caret's line copies below, one undo
        widget.setPlainText("a\nb\nc")
        _caret_at(2)
        page._act_line_duplicate.trigger()
        assert widget.toPlainText() == "a\nb\nb\nc"
        widget.undo()
        assert widget.toPlainText() == "a\nb\nc"

        # the up move: the caret's line swaps with the one above
        widget.setPlainText("a\nb\nc")
        _caret_at(2)
        page._act_line_up.trigger()
        assert widget.toPlainText() == "b\na\nc"
        assert widget.textCursor().blockNumber() == 0
        widget.undo()
        assert widget.toPlainText() == "a\nb\nc"

        # the down move at the bottom edge moves nowhere (no undo
        # step: the history keeps its shape)
        widget.setPlainText("a\nb\nc")
        _caret_at(4)
        page._act_line_down.trigger()
        assert widget.toPlainText() == "a\nb\nc"
        widget.undo()
        assert widget.toPlainText() == "a\nb\nc"

        # the delete: the 案 A ruling - the selection reaching a
        # line's first character deletes that line too, the touched
        # lines go whole, one undo brings both back
        widget.setPlainText("a\nb\nc")
        _select(2, 4)          # "b\n" - b's head to c's head
        page._act_line_delete.trigger()
        assert widget.toPlainText() == "a"
        widget.undo()
        assert widget.toPlainText() == "a\nb\nc"

        # a multi-line selection moves as one block
        widget.setPlainText("a\nb\nc\nd")
        _select(2, 4)
        page._act_line_up.trigger()
        assert widget.toPlainText() == "b\nc\na\nd"
        widget.undo()
        assert widget.toPlainText() == "a\nb\nc\nd"

        # the keys: no Qt standard and no other action here holds them
        assert page._act_line_duplicate.shortcut().toString(
            QKeySequence.NativeText) in ("Ctrl+Shift+D", "Meta+Shift+D",
                                         "⌘⇧D", "⇧⌘D")
        assert page._act_line_up.shortcut().toString(
            QKeySequence.NativeText) in ("Alt+Up", "Alt+↑", "Meta+Up",
                                         "⌥↑")
        assert page._act_line_down.shortcut().toString(
            QKeySequence.NativeText) in ("Alt+Down", "Alt+↓", "Meta+Down",
                                         "⌥↓")
        assert page._act_line_delete.shortcut().toString(
            QKeySequence.NativeText) in ("Ctrl+Shift+K", "Meta+Shift+K",
                                         "⌘⇧K", "⇧⌘K")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# OL-T09: the IME conversion keeps the operations out - the preedit
# turns the composing flag and the line operations and the fold pair
# do nothing.
# ---------------------------------------------------------------------------

def test_ol_t09_ime_gate(tmp_path):
    _require_qt()
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    try:
        page.open_note_relpath("lines.md")
        widget = page._current_editor()
        widget.setPlainText("a\nb\nc")
        cursor = widget.textCursor()
        cursor.setPosition(0)
        widget.setTextCursor(cursor)
        _ime_preedit(widget, "こん")
        assert widget.composing is True
        # the four operations stay out
        page._act_line_duplicate.trigger()
        page._act_line_up.trigger()
        page._act_line_down.trigger()
        page._act_line_delete.trigger()
        assert widget.toPlainText() == "a\nb\nc"
        # the fold pair stays out too
        page._act_fold_all.trigger()
        assert widget.folded_lines == set()
        assert _hidden_lines(widget) == []
        # the commit ends the conversion: the operations answer again
        _commit_ime(QApplication_instance(), widget, "字")
        assert widget.composing is False
        assert widget.toPlainText() == "字a\nb\nc"   # the commit landed
        page._act_line_duplicate.trigger()
        assert widget.toPlainText() == "字a\n字a\nb\nc"
        widget.undo()
        assert widget.toPlainText() == "字a\nb\nc"
        page._act_fold_all.trigger()
        assert widget.folded_lines == set()   # no headings: nothing folds
        page._act_expand_all.trigger()
    finally:
        win.close()


def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _type_char(widget, ch):
    """The real key event for one character into a plain editor pane
    (the same sendEvent path the suite uses - the text rides the
    event, the key is an ordinary printable one)."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QKeyEvent
    event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_A,
                      Qt.KeyboardModifier.NoModifier, ch)
    QApplication_instance().sendEvent(widget, event)


# ---------------------------------------------------------------------------
# OL-T10: the default bytes stay exactly the previous ones - the
# outline fill, the fold round trip and the split round trip leave the
# untouched save byte-identical to the plain engine call.
# ---------------------------------------------------------------------------

def test_ol_t10_default_bytes_identical(tmp_path):
    _require_qt()
    import shutil
    vault = _write_vault(tmp_path / "vault")
    twin = tmp_path / "twin"
    twin.mkdir()
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    try:
        page.open_note_relpath("outline.md")
        widget = page._current_editor()
        before = (vault / "outline.md").read_bytes()
        # the display features work their full round trip first
        page._fill_side_panel(widget)
        page._act_fold_all.trigger()
        page._act_expand_all.trigger()
        page._act_split.trigger()
        page._act_unsplit.trigger()
        page._save_widget(widget)
        assert (vault / "outline.md").read_bytes() == before
        # the same bytes the engine writes on the plain call
        shutil.copyfile(vault / "outline.md", twin / "n.md")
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
# OL-T11: the release surface - PAGE_DEFS untouched, the version and
# the new i18n keys at their measured shapes with the ja/en sets
# aligned.
# ---------------------------------------------------------------------------

def test_ol_t11_page_defs_version_and_i18n():
    import sieve_tray
    assert sieve_tray.__version__ == "2.55.0"
    from sieve_tray_gui import PAGE_DEFS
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
    from sieve_tray_i18n import STRINGS, tr
    # the ja and the en sets carry exactly the same keys (no missing,
    # no extra)
    assert set(STRINGS["ja"].keys()) == set(STRINGS["en"].keys())
    new_keys = {
        "editor_outline_title": ("アウトライン", "Outline"),
        "editor_menu_fold_all": ("すべて折りたたむ", "Fold All"),
        "editor_menu_expand_all": ("すべて展開する", "Expand All"),
        "editor_menu_split": ("画面を左右に分割",
                              "Split the View Left and Right"),
        "editor_menu_unsplit": ("分割を解除", "Remove the Split"),
        "editor_split_sync": ("スクロールを同期する", "Synchronize Scrolling"),
        "editor_menu_duplicate_line": ("行を複製", "Duplicate the Line"),
        "editor_menu_move_line_up": ("行を上へ移動", "Move the Line Up"),
        "editor_menu_move_line_down": ("行を下へ移動", "Move the Line Down"),
        "editor_menu_delete_line": ("行を削除", "Delete the Line"),
    }
    for key, (ja, en) in new_keys.items():
        assert tr("ja", key) == ja, key
        assert tr("en", key) == en, key


# ---------------------------------------------------------------------------
# OL-T12: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the new actions and the pure decisions.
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
    "has_outline": hasattr(page, "outline_tree"),
    "has_fold_all": hasattr(page, "_act_fold_all"),
    "has_expand_all": hasattr(page, "_act_expand_all"),
    "has_split": hasattr(page, "_act_split"),
    "has_unsplit": hasattr(page, "_act_unsplit"),
    "has_split_editor": hasattr(page, "split_editor"),
    "has_sync_check": hasattr(page, "split_sync_cb"),
    "has_line_ops": all(hasattr(page, name) for name in (
        "_act_line_duplicate", "_act_line_up", "_act_line_down",
        "_act_line_delete")),
    "sections": editor.heading_sections(
        "---\\ntitle: x\\n# a\\n---\\n# b\\n本文\\n## c\\n"),
    "move": editor.move_lines("a\\nb\\nc", (2, 2), "up"),
    "dup": editor.duplicate_lines("a\\nb", (0, 0)),
    "delete": editor.delete_lines("a\\nb\\nc", (2, 4)),
    "fold_width": editor.FOLD_MARK_WIDTH,
}
win.close()
print(json.dumps(out))
"""


def test_ol_t12_wheel_smoke(tmp_path):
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
    for key in ("has_outline", "has_fold_all", "has_expand_all",
                "has_split", "has_unsplit", "has_split_editor",
                "has_sync_check", "has_line_ops"):
        assert out[key] is True, key
    assert out["sections"] == [[1, "b", 4, 7], [2, "c", 6, 7]]
    assert out["move"] == ["b\na\nc", [0, 1]]
    assert out["dup"] == ["a\na\nb", [2, 3]]
    assert out["delete"] == ["a", [1, 1]]
    assert out["fold_width"] == 16
