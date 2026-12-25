"""The 2.10.0 tests (PV-T01 .. PV-T08): writing while linking.

The completion, the link navigation and the read-only preview.  The
pure decisions run without Qt; every screen check rides the real
inputs - QTest key events for the typed characters, the IME commit
event for the Japanese text entry (the real text-entry path, QTest
keystrokes are ASCII-only), QTest mouse clicks for the Ctrl/Cmd+click
and the pane's links, and the real triggered() emissions for the menu
actions - with the dialogs stubbed (no modal exec inside a tested
flow).  No test reads a clock: the refresh decisions ride the pure
`debounce_due` judgment with synthetic values, and the debounced lane
is driven by calling the timeout method directly.
"""

import inspect

import pytest

import sieve_notes
import sieve_tray_editor as editor
import sieve_tray_viewer
from sieve_tray_storage import Storage
from test_v1_4_scan import _require_qt
from test_editor_page_gui import _pump, _shell_gone

REPO_ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _plain_preview_surface(monkeypatch):
    """This suite pins the QTextBrowser preview - the surface the
    preview keeps where QtWebEngine is unusable (2.17.0 renders the
    math on the offline viewer) - so the viewer path stays out of
    these tests."""
    monkeypatch.setattr(sieve_tray_viewer, "available", lambda: False)
    yield

SAMPLE_PATHS = ["はじめに.md", "使い方.md", "日記/2026-12-05.md", "用語.md"]


def _sample_vault(tmp_path):
    """The bundled four notes in a writable vault (the sample itself is
    never edited)."""
    src = REPO_ROOT / "samples" / "notes_sample"
    dst = tmp_path / "vault"
    files = {}
    for path in sorted(src.rglob("*")):
        if path.is_file():
            files[path.relative_to(src).as_posix()] = \
                path.read_text(encoding="utf-8")
    sieve_notes.write_vault_files(dst, files)
    return dst


def _sample_text(name):
    return (REPO_ROOT / "samples" / "notes_sample" / name) \
        .read_text(encoding="utf-8")


def _shown_page(tmp_path, vault, lang="ja"):
    """One editor page on a throwaway settings store, shown (the
    offscreen widgets need their geometry for the caret and click
    rectangles); the recovery timer is stopped."""
    from sieve_tray_gui import EditorPage
    storage = Storage(str(tmp_path / "history.db"))
    page = EditorPage(lang, storage)
    page._recovery_timer.stop()
    page._set_vault(vault)
    page.resize(1000, 700)
    page.show()
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    assert _pump(lambda: _shell_gone(page))
    return page


def _commit_ime(app, widget, text):
    """The IME commit event - the real text-entry path for Japanese."""
    from PySide6.QtGui import QInputMethodEvent
    event = QInputMethodEvent()
    event.setCommitString(text)
    app.sendEvent(widget, event)


def _breathe(cycles=5):
    """A few pump rounds with no condition - the queued deliveries
    (the popup geometry, the click's cursor mapping) flush."""
    _pump(lambda: False, cycles)


def _esc_closes(app, widget, popup):
    """Esc closes through the editor's key handler: the window-routed
    QTest delivery goes first (the real key path); when the state does
    not move, the same KeyPress goes straight to the widget - the
    direct delivery the IME commit rides (the macOS runner can hold
    the window-routed key in flight).  The check precedes every send,
    so a landed key sends nothing more."""
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtTest import QTest
    QTest.keyClick(widget, Qt.Key.Key_Escape)
    if not _pump(lambda: not popup.isVisible(), 200):
        app.sendEvent(widget, QKeyEvent(
            QEvent.Type.KeyPress, Qt.Key.Key_Escape,
            Qt.KeyboardModifier.NoModifier))
    assert _pump(lambda: not popup.isVisible())


def _click_opens(app, browser, pos, opened):
    """The link click opens its note: the window-routed QTest click
    goes first (the real mouse path); when the state does not move,
    the same press and release go straight to the viewport - the
    browser's own mouse handling does the rest (only the window's hit
    testing is skipped, the layer the macOS runner misses).  The check
    precedes every send, so a landed click sends nothing more."""
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtTest import QTest
    viewport = browser.viewport()
    QTest.mouseClick(viewport, Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, pos)
    if not _pump(opened, 200):
        for etype, buttons in (
                (QEvent.Type.MouseButtonPress,
                 Qt.MouseButton.LeftButton),
                (QEvent.Type.MouseButtonRelease,
                 Qt.MouseButton.NoButton)):
            app.sendEvent(viewport, QMouseEvent(
                etype, QPointF(pos), QPointF(viewport.mapToGlobal(pos)),
                Qt.MouseButton.LeftButton, buttons,
                Qt.KeyboardModifier.NoModifier))
    assert _pump(opened)


def _anchor_point(app, browser, found, rounds=150):
    """The viewport point that rides the anchor itself.  The found
    span's boundary strips sit ON the character boundaries - each is
    one pixel wide and its center is the boundary itself, which the
    macOS font metrics can attribute to the plain text beside the
    anchor - so the search walks the span's own middle and a small
    neighbourhood, with ``anchorAt`` (the judgment the click itself
    rides) as the judge.  ``None`` when no point rides the anchor
    inside the budget."""
    from PySide6.QtCore import QPoint, QThread
    from PySide6.QtGui import QTextCursor
    from PySide6.QtWidgets import QApplication
    assert QApplication.instance() is not None
    left_cursor = QTextCursor(found)
    left_cursor.setPosition(found.anchor())
    right_cursor = QTextCursor(found)
    right_cursor.setPosition(found.position())
    left = browser.cursorRect(left_cursor).center()
    right = browser.cursorRect(right_cursor).center()
    if abs(left.y() - right.y()) <= 4:
        base_x = (min(left.x(), right.x())
                  + max(left.x(), right.x())) // 2
        base_y = (left.y() + right.y()) // 2
    else:                       # a wrapped span rides the end strip
        base_x, base_y = right.x(), right.y()
    points = [QPoint(base_x, base_y)]
    for dx in (-3, 3, -6, 6, -9, 9):
        points.append(QPoint(base_x + dx, base_y))
    for dy in (-3, 3, -6, 6):
        points.append(QPoint(base_x, base_y + dy))
    points.append(QPoint(right.x() - 3, right.y()))
    points.append(QPoint(left.x() + 3, left.y()))
    points.append(right)
    points.append(left)
    for _round in range(rounds):
        for point in points:
            if browser.anchorAt(point) != "":
                return point
        app.processEvents()
        QThread.msleep(10)
    return None


# ===========================================================================
# PV-T01 - the pure completion decisions: the three candidate groups in
# order (name prefix, name contains, folder contains), the code-point
# order inside a group, the extension that never joins the match, and
# the confirm text (the name alone when unique, the shortest unique
# path when the name is shared).
# ===========================================================================

def test_pv_t01_link_candidates():
    assert editor.link_candidates("", SAMPLE_PATHS) == [
        "日記/2026-12-05.md", "はじめに.md", "使い方.md", "用語.md"]
    assert editor.link_candidates("使", SAMPLE_PATHS) == ["使い方.md"]
    assert editor.link_candidates("い", SAMPLE_PATHS) == ["使い方.md"]
    assert editor.link_candidates("2026", SAMPLE_PATHS) == \
        ["日記/2026-12-05.md"]
    # the folder part matches, the name 2026-12-05 does not
    assert editor.link_candidates("日記", SAMPLE_PATHS) == \
        ["日記/2026-12-05.md"]
    # the extension never joins the match
    assert editor.link_candidates("md", SAMPLE_PATHS) == []
    assert editor.link_candidates("zzz", SAMPLE_PATHS) == []


def test_pv_t01_candidate_groups_and_order():
    paths = ["b/中身.md", "a/はじめに.md", "はじめに.md", "中身だけ.md"]
    # はじめに: the name-prefix group keeps both notes; equal names
    # order by the path (code-point ascending)
    assert editor.link_candidates("はじめに", paths) == \
        ["a/はじめに.md", "はじめに.md"]
    # 中身: the name contains (two notes, name order); the folder of
    # a/はじめに.md matches nothing and stays out
    assert editor.link_candidates("中身", paths) == \
        ["b/中身.md", "中身だけ.md"]
    # the folder group joins after the name groups
    paths2 = ["日記/はじめに.md", "はじめに.md"]
    assert editor.link_candidates("日記", paths2) == \
        ["日記/はじめに.md"]


def test_pv_t01_link_text_for():
    assert editor.link_text_for("使い方.md", SAMPLE_PATHS) == "使い方"
    assert editor.link_text_for("日記/2026-12-05.md", SAMPLE_PATHS) == \
        "2026-12-05"
    dup = ["a/x.md", "b/x.md"]
    assert editor.link_text_for("a/x.md", dup) == "a/x"
    assert editor.link_text_for("b/x.md", dup) == "b/x"
    # the confirm text always resolves to one note
    paths = ["x.md", "a/x.md"]
    assert editor.link_text_for("x.md", paths) == "x"
    assert editor.link_text_for("a/x.md", paths) == "a/x"


def test_pv_t01_resolve_link_target():
    assert editor.resolve_link_target("使い方", SAMPLE_PATHS) == \
        ("使い方.md", [])
    assert editor.resolve_link_target("まだ無い", SAMPLE_PATHS) == \
        (None, [])
    # the fragment drops before the mapping
    assert editor.resolve_link_target("使い方#保存と復旧", SAMPLE_PATHS) \
        == ("使い方.md", [])
    assert editor.resolve_link_target("日記/2026-12-05#リンク",
                                      SAMPLE_PATHS) == \
        ("日記/2026-12-05.md", [])
    # the engine's 0.26.0 answer: the shared name rides the shortest
    # vault path (the root note wins), a depth tie keeps the
    # ambiguous state with the candidate paths for the picker
    dup = ["sub/使い方.md", "使い方.md"]
    assert editor.resolve_link_target("使い方", dup) == ("使い方.md", [])
    nested = ["a/x.md", "a/b/x.md"]
    assert editor.resolve_link_target("x", nested) == ("a/x.md", [])
    tie = ["a/x.md", "b/x.md"]
    assert editor.resolve_link_target("x", tie) == \
        (None, ["a/x.md", "b/x.md"])
    # the path-shaped target keeps the direct mapping
    assert editor.resolve_link_target("sub/使い方", dup) == \
        ("sub/使い方.md", [])


# ===========================================================================
# PV-T02 - the completion screen: the real key events open the popup,
# the IME commit narrows it, Enter confirms through the closed bracket,
# Esc closes without writing, the conversion hides the popup the moment
# it starts and the commit brings it back, and the heading candidates
# ride the target note's headings in document order.
# ===========================================================================

def test_pv_t02_completion_screen(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtGui import QInputMethodEvent
    app = QApplication.instance() or QApplication([])
    vault = _sample_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        widget = page._current_editor()
        widget.moveCursor(widget.textCursor().MoveOperation.End)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        QTest.keyClicks(widget, "[[")
        _breathe()
        popup = page._completion._popups.get(widget)
        assert popup is not None
        assert popup.isVisible()
        assert [popup.list.item(i).text()
                for i in range(popup.list.count())] == [
            "2026-12-05", "はじめに", "使い方", "用語"]
        # the commit narrows; Enter confirms through the closed bracket
        _commit_ime(app, widget, "使")
        _breathe()
        assert popup.list.count() == 1
        assert popup.list.item(0).text() == "使い方"
        QTest.keyClick(widget, Qt.Key.Key_Return)
        _breathe()
        assert widget.toPlainText().rstrip("\n").endswith("[[使い方]]")
        assert not popup.isVisible()
        # Esc closes without writing anything
        QTest.keyClicks(widget, "[[")
        _breathe()
        assert popup.isVisible()
        before = widget.toPlainText()
        _esc_closes(app, widget, popup)
        assert widget.toPlainText() == before
        # the conversion hides the popup the moment it starts; the
        # commit brings it back (the narrowed one)
        QTest.keyClicks(widget, "[[")
        _breathe()
        assert popup.isVisible()
        event = QInputMethodEvent("こん", [])
        app.sendEvent(widget, event)
        assert not popup.isVisible()
        _commit_ime(app, widget, "使")
        _breathe()
        assert popup.isVisible() and popup.list.count() == 1
        _esc_closes(app, widget, popup)
        # the heading mode: the target note's headings in document
        # order, the confirm writes the fragment through
        widget.moveCursor(widget.textCursor().MoveOperation.End)
        QTest.keyClick(widget, Qt.Key.Key_Return)
        QTest.keyClicks(widget, "[[")
        _commit_ime(app, widget, "使い方")
        QTest.keyClicks(widget, "#")
        _breathe()
        assert popup.isVisible()
        assert [popup.list.item(i).text()
                for i in range(popup.list.count())] == \
            ["使い方", "保存と復旧", "戻る"]
        QTest.keyClick(widget, Qt.Key.Key_Down)
        assert popup.list.currentRow() == 1
        QTest.keyClick(widget, Qt.Key.Key_Return)
        _breathe()
        assert widget.toPlainText().rstrip("\n").endswith(
            "[[使い方#保存と復旧]]")
        assert not popup.isVisible()
        # the code fence and the inline code stay out of the completion
        widget.setPlainText("```python\n[[")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        _breathe()
        assert not popup.isVisible()
        widget.setPlainText("閉じたコード `x` のあとは補完が出る")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        _breathe()
        assert not popup.isVisible()
        widget.setPlainText("`x [[` の中は出ない")
        cursor = widget.textCursor()
        cursor.setPosition(5)   # right before the closing backtick
        widget.setTextCursor(cursor)
        _breathe()
        assert not popup.isVisible()
    finally:
        page.shutdown_thread()
        page.close()


# ===========================================================================
# PV-T03 - the link navigation: the Ctrl+click on a real link opens its
# note, a fragment link moves to the heading, the broken link's menu
# action carries 新しいノートとして作る and creating rides the engine
# verdicts (the tab opens, the tree joins), and the ambiguous link asks
# with the candidate paths.
# ===========================================================================

def test_pv_t03_link_navigation(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication([])
    vault = _sample_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        widget = page._current_editor()
        document = widget.document()
        found = document.find("[[使い方]]")
        assert not found.isNull()
        pos = widget.cursorRect(found).center()
        QTest.mouseClick(widget.viewport(),
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier, pos)
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "使い方.md")
        assert page.tabs.count() == 2
        # the fragment link moves to the heading line (用語.md: the
        # リンク heading is the third line)
        page.open_note_relpath("はじめに.md")
        widget = page._current_editor()
        found = widget.document().find("[[用語#リンク]]")
        assert not found.isNull()
        pos = widget.cursorRect(found).center()
        QTest.mouseClick(widget.viewport(),
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier, pos)
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "用語.md")
        moved = page._current_editor()
        assert moved.textCursor().blockNumber() + 1 == 3
        # the broken link: the menu action names the creation and the
        # real trigger runs the engine's create_note
        page.open_note_relpath("はじめに.md")
        widget = page._current_editor()
        found = widget.document().find("[[まだ無いノート]]")
        cursor = widget.cursorForPosition(
            widget.cursorRect(found).center())
        actions = page.link_menu_actions(widget, cursor)
        assert len(actions) == 1
        assert actions[0].text() == page._("editor_create_missing")
        assert not (vault / "まだ無いノート.md").exists()
        actions[0].trigger()
        assert _pump(lambda: page._index is not None
                     and "まだ無いノート.md"
                     in page._index.note_paths())
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath
                     == "まだ無いノート.md")
        assert (vault / "まだ無いノート.md").is_file()
        # a link off the brackets keeps the standard click
        found = widget.document().find("サンプル")
        cursor = widget.cursorForPosition(
            widget.cursorRect(found).center())
        assert page.link_menu_actions(widget, cursor) == []
        assert not page.open_link_at(widget, cursor)
        # the ambiguous link asks with the engine's candidates
        amb_vault = tmp_path / "amb"
        sieve_notes.write_vault_files(amb_vault, {
            "a/x.md": "# x\n\n中身 a\n",
            "b/x.md": "# x\n\n中身 b\n",
            "c.md": "# c\n\n[[x]] へ。\n",
        })
        page._set_vault(amb_vault)
        # the new vault's index must have arrived before the open (the
        # tree alone fills from the old index, too)
        assert _pump(lambda: page._index is not None
                     and "c.md" in page._index.note_paths())
        page.open_note_relpath("c.md")
        widget = page._current_editor()
        found = widget.document().find("[[x]]")
        cursor = widget.cursorForPosition(
            widget.cursorRect(found).center())
        picked = []

        def _picker(paths):
            picked.append(list(paths))
            return "a/x.md"

        page._prompt_ambiguous = _picker
        actions = page.link_menu_actions(widget, cursor)
        assert actions[0].text() == page._("editor_goto_link")
        actions[0].trigger()
        assert picked == [["a/x.md", "b/x.md"]]
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "a/x.md")
    finally:
        page.shutdown_thread()
        page.close()


# ===========================================================================
# PV-T04 - the preview renderer: the link list rides the resolve_note
# result (the states the engine named, the unmatched links resolved),
# the html carries the state classes, the headings ride the block tree
# in document order, the same arguments give the same bytes, the body's
# script stays text, the LaTeX stays verbatim in monospace, the front
# matter stays verbatim, and the code keeps its links as text.
# ===========================================================================

def test_pv_t04_render_preview():
    vault = REPO_ROOT / "samples" / "notes_sample"
    index = sieve_notes.build_vault_index(vault)

    text = _sample_text("はじめに.md")
    states = index.resolve_note("はじめに.md", text)
    out = editor.render_preview(text, states)
    assert [(link["line"], link["target"], link["state"])
            for link in out["links"]] == [
        (8, "使い方", "resolved"), (9, "用語#リンク", "resolved"),
        (10, "まだ無いノート", "broken")]
    assert out["links"][0]["kind"] == "wikilink"
    assert out["html"].count('class="link-broken"') == 1
    assert out["html"].count('class="link-resolved"') == 2
    assert out["headings"] == [(1, "はじめに")]
    # the heading text lands in the h1 without the # marks
    assert "<h1>はじめに</h1>" in out["html"]
    # the same arguments give the same bytes
    again = editor.render_preview(text, states)
    assert again["html"] == out["html"]
    assert again["links"] == out["links"]
    assert again["headings"] == out["headings"]
    # the front matter stays verbatim, uninterpreted
    assert "tags: [サンプル]" in out["html"]

    # the inline code keeps its brackets as text (no links at all)
    term = _sample_text("用語.md")
    term_out = editor.render_preview(
        term, index.resolve_note("用語.md", term))
    assert term_out["links"] == []
    assert "<a " not in term_out["html"]
    assert "[[ノート名]]" in term_out["html"]
    assert term_out["headings"] == [(1, "用語"), (2, "リンク")]

    usage = _sample_text("使い方.md")
    usage_out = editor.render_preview(
        usage, index.resolve_note("使い方.md", usage))
    assert usage_out["headings"] == [
        (1, "使い方"), (2, "保存と復旧"), (2, "戻る")]
    assert [(link["line"], link["target"], link["state"])
            for link in usage_out["links"]] == [
        (9, "はじめに", "resolved"), (9, "日記/2026-12-05", "resolved")]

    doc = ("# 試験\n\n`[[ノート名]]` の行\n\n<script>alert(1)</script>\n\n"
           "$$\\int_0^1 x\\,dx$$\n\n```python\n[[コード内]]\n```\n")
    safe = editor.render_preview(doc, {"broken_links": []})
    assert "<script" not in safe["html"]
    assert "$$\\int_0^1 x\\,dx$$" in safe["html"]
    assert "[[コード内]]" in safe["html"]
    assert "<a " not in safe["html"]
    # the embeds and the images show as the file names, nothing loads
    media = ("![[画像.png]]\n\n![alt](外.png)\n\n"
             "[どこか](https://example.invalid/x)\n")
    media_out = editor.render_preview(media, {"broken_links": []})
    assert "<img" not in media_out["html"]
    assert "画像.png" in media_out["html"]
    assert "外.png" in media_out["html"]
    assert 'href="https' not in media_out["html"]
    assert "https://example.invalid/x" in media_out["html"]


# ===========================================================================
# PV-T05 - the preview screen: the three modes ride the view menu and
# the settings, the switch mode hands the place between the editor and
# the pane, a click on a resolved link opens its note, and nothing
# outside the note ever opens (no outside address, no image load).
# ===========================================================================

def test_pv_t05_preview_modes(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    app = QApplication.instance() or QApplication([])
    vault = _sample_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    try:
        page.open_note_relpath("はじめに.md")
        assert page._preview_mode == "off"
        assert not page.preview_pane.isVisible()
        # the side mode: the pane beside the editor, the choice saved
        page._act_preview_side.trigger()
        assert page._preview_mode == "side"
        assert page.preview_pane.isVisible()
        assert page.editor_stack.isVisible()
        assert page.storage.get_setting("editor_preview_mode") == "side"
        assert page._act_preview_side.isChecked()
        assert not page._act_preview_off.isChecked()
        assert _pump(lambda: page.preview_pane._links)
        # the tab mode: the pane takes the editor's place
        page._act_preview_tab.trigger()
        assert page._preview_mode == "tab"
        assert page.preview_pane.isVisible()
        assert not page.editor_stack.isVisible()
        assert page.preview_show_button.isVisible()
        assert page.preview_pane.back_button.isVisible()
        page.preview_pane.back_button.click()
        assert page.editor_stack.isVisible()
        assert not page.preview_pane.isVisible()
        page.preview_show_button.click()
        assert page.preview_pane.isVisible()
        assert not page.editor_stack.isVisible()
        # a resolved link clicked in the pane opens its note: the
        # anchor rides into view first and the click lands on a point
        # the anchor itself reports
        browser = page.preview_pane.browser
        found = browser.document().find("使い方")
        assert not found.isNull()
        browser.setTextCursor(found)
        browser.ensureCursorVisible()
        pos = _anchor_point(app, browser, found)
        assert pos is not None
        _click_opens(app, browser, pos,
                     lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "使い方.md")
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "使い方.md")
        # off: everything back, the choice rides the settings
        page._act_preview_off.trigger()
        assert page._preview_mode == "off"
        assert not page.preview_pane.isVisible()
        assert page.editor_stack.isVisible()
        assert page.storage.get_setting("editor_preview_mode") == "off"
        # the choice restores on the next page (the same store)
        page._act_preview_side.trigger()
        assert _pump(lambda: page.preview_pane._links)
        page.shutdown_thread()
        page.close()
        reloaded = _shown_page(tmp_path, vault)
        try:
            assert reloaded._preview_mode == "side"
            assert reloaded.preview_pane.isVisible()
        finally:
            reloaded.shutdown_thread()
            reloaded.close()
    finally:
        page.shutdown_thread()
        page.close()


def test_pv_t05_preview_opens_nothing_outside(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QDesktopServices
    app = QApplication.instance() or QApplication([])
    vault = tmp_path / "vault2"
    sieve_notes.write_vault_files(vault, {
        "リンクの頁.md": "# リンクの頁\n\n[[はじめに]] と [[まだ無い]] と "
                        "[あちら](https://example.invalid/x) と "
                        "![絵](絵.png)。\n",
    })
    page = _shown_page(tmp_path, vault)
    opened = []

    def _no_open(_url):
        opened.append(_url)
        return False

    original = QDesktopServices.openUrl
    QDesktopServices.openUrl = staticmethod(_no_open)
    try:
        page.open_note_relpath("リンクの頁.md")
        page._act_preview_side.trigger()
        assert _pump(lambda: page.preview_pane._links)
        html = page.preview_pane.browser.toHtml()
        # the pane shows the embeds and the outside address as text and
        # never an image element (the state classes themselves ride the
        # pure renderer, pinned in the preview test)
        assert "絵.png" in html
        assert "<img" not in html.lower()
        assert "https://example.invalid/x" in html
        assert opened == []
        # clicking the outside text and the broken span opens nothing
        browser = page.preview_pane.browser
        found = browser.document().find("example.invalid")
        assert not found.isNull()
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        QTest.mouseClick(browser.viewport(),
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         browser.cursorRect(found).center())
        _breathe()
        found = browser.document().find("まだ無い")
        QTest.mouseClick(browser.viewport(),
                         Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.NoModifier,
                         browser.cursorRect(found).center())
        _breathe()
        assert page.tabs.count() == 1
        assert opened == []
    finally:
        QDesktopServices.openUrl = original
        page.shutdown_thread()
        page.close()


# ===========================================================================
# PV-T06 - the update decision: the pure debounce judgment pins the
# interval, the timeout method consults it, a buffer over the auto
# limit stops the auto update with the one-line reason and the pane's
# update button drives the render, and the render runs off the screen
# thread.
# ===========================================================================

def test_pv_t06_update_decision(tmp_path, monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_tray_gui as gui
    import threading
    app = QApplication.instance() or QApplication([])
    # the pure judgment with synthetic values (no clock): due from the
    # interval on, not before
    assert editor.debounce_due(1400, 1000, editor.PREVIEW_DEBOUNCE_MS)
    assert editor.debounce_due(600, 200, editor.PREVIEW_DEBOUNCE_MS)
    assert not editor.debounce_due(1399, 1000, editor.PREVIEW_DEBOUNCE_MS)
    assert not editor.debounce_due(1000, 1000, editor.PREVIEW_DEBOUNCE_MS)
    vault = _sample_vault(tmp_path)
    page = _shown_page(tmp_path, vault)
    calls = []
    real_debounce = editor.debounce_due

    def _recording(now_ms, last_ms, interval_ms):
        calls.append(interval_ms)
        return real_debounce(now_ms, last_ms, interval_ms)

    monkeypatch.setattr(editor, "debounce_due", _recording)
    ran_in = []
    real_render = editor.render_preview

    def _recording_render(text, states, *, math=False, footnotes=False,
                                theme=None, **kwargs):
        ran_in.append(threading.get_ident())
        return real_render(text, states, math=math, footnotes=footnotes,
                           **kwargs)

    monkeypatch.setattr(editor, "render_preview", _recording_render)
    main_ident = threading.get_ident()
    try:
        page.open_note_relpath("はじめに.md")
        page._act_preview_side.trigger()
        # the open arms the status singleShot through the text-change
        # lane, and on a loaded runner its timeout lands inside the pump
        # below; the window under test holds only the mode change, so
        # the debounced timers stop before the pump (the timeout methods
        # stay the driven entries)
        page._status_timer.stop()
        page._preview_timer.stop()
        assert _pump(lambda: page.preview_pane._links)
        # the mode change renders right away (no debounce); the debounced
        # lane drives the edits after it
        assert calls == []
        widget = page._current_editor()
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        cursor.insertText("\n追記の行")
        page._preview_last_ms = 0   # the pause is long past (synthetic)
        page._on_preview_timeout()
        assert calls and calls[-1] == editor.PREVIEW_DEBOUNCE_MS
        assert _pump(lambda: "追記の行"
                     in page.preview_pane.browser.toHtml())
        assert ran_in and ran_in[-1] != main_ident
        # the worker rides its own QThread (the screen never renders)
        assert page._preview_worker is not None
        # a buffer over the auto limit: the auto update stops, the
        # reason rides the one line, the button drives the render
        monkeypatch.setattr(gui, "PREVIEW_AUTO_LIMIT_CHARS", 100)
        widget = page._current_editor()
        widget.setPlainText("大きい文書\n" + "行\n" * 150)
        page._preview_last_ms = 0   # the pause is long past (synthetic)
        page._on_preview_timeout()
        assert page.preview_pane.notice.text() == \
            page._("editor_preview_manual_notice")
        links_before = list(page.preview_pane._links)
        page.preview_pane.update_button.click()
        assert _pump(lambda: page.preview_pane._links != links_before)
        assert page.preview_pane.notice.text() == ""
        assert ran_in[-1] != main_ident
    finally:
        page.shutdown_thread()
        page.close()


# ===========================================================================
# PV-T07 - the preview never writes: the save bytes with the preview
# beside the editor equal the save bytes with it off, the renderer's
# source carries no write call, and the write functions raise if the
# render flow ever called one.
# ===========================================================================

def test_pv_t07_save_bytes_match(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    text_before = _sample_text("はじめに.md")
    saved = {}
    for mode in ("side", "off"):
        vault = _sample_vault(tmp_path / mode)
        page = _shown_page(tmp_path / mode, vault)
        try:
            page.open_note_relpath("はじめに.md")
            widget = page._current_editor()
            getattr(page, "_act_preview_" + mode).trigger()
            if mode == "side":
                assert _pump(lambda: page.preview_pane._links)
            cursor = widget.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            cursor.insertText("\n追記の行")
            page.save_current()
            assert widget.sha256 is not None
            saved[mode] = (vault / "はじめに.md").read_bytes()
        finally:
            page.shutdown_thread()
            page.close()
    assert saved["side"] == saved["off"]
    assert saved["off"] != text_before.encode("utf-8")
    assert saved["off"].endswith("追記の行".encode("utf-8"))


def test_pv_t07_preview_never_writes(tmp_path, monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    source = inspect.getsource(editor.render_preview) \
        + inspect.getsource(editor._render_inline) \
        + inspect.getsource(editor.preview_links) \
        + inspect.getsource(editor._take_state)
    for token in ("save_note", "save_note_as", "create_note",
                  "write_recovery", "write_vault_files"):
        assert token not in source, token
    vault = _sample_vault(tmp_path)
    page = _shown_page(tmp_path, vault)

    def _forbidden(*_a, **_kw):
        raise AssertionError("the preview called a write function")

    for name in ("save_note", "save_note_as", "create_note",
                 "write_recovery", "write_vault_files"):
        monkeypatch.setattr(sieve_notes, name, _forbidden)
    try:
        page.open_note_relpath("はじめに.md")
        page._act_preview_side.trigger()
        assert _pump(lambda: page.preview_pane._links)
        widget = page._current_editor()
        widget.setPlainText("# 新しい本文\n\n[[まだ無いノート]]\n")
        page._on_preview_timeout()
        assert _pump(lambda: page.preview_pane.notice.text() == ""
                     and page.preview_pane._links
                     and page.preview_pane._links[-1]["target"]
                     == "まだ無いノート")
    finally:
        page.shutdown_thread()
        page.close()


# ===========================================================================
# PV-T08 - the release surface: the version, the CHANGELOG section, the
# editor-page doc and the READMEs carry the three features, the
# screenshots carry the preview pair, and the public-text watch runs
# clean.
# ===========================================================================

def test_pv_t08_release_surface():
    import sieve_tray
    from tools.check_public_text import scan_repository
    assert sieve_tray.__version__ == "2.43.1"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith("# Changelog\n\n## [2.43.1]")
    section = changelog.split("\n## [", 1)[1]
    section = section.split("\n## [", 1)[0] if "\n## [" in section \
        else section
    items = [ln for ln in section.splitlines() if ln.startswith("- ")]
    assert 2 <= len(items) <= 5, items
    editor_doc = (REPO_ROOT / "docs" / "editor-page.md") \
        .read_text(encoding="utf-8")
    assert "## プレビュー" in editor_doc
    assert "リンクの補完" in editor_doc
    assert "リンク先へ移動" in editor_doc
    assert "editor_preview_mode" in editor_doc
    for name in ("README.md", "README.ja.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "# Sieve Tray v2.43.1" in text, name
        assert "docs/screenshots/editor-preview-" + \
            ("ja" if name.endswith("ja.md") else "en") + ".png" in text
        assert "プレビュー" in text or "preview" in text.lower(), name
    for lang in ("ja", "en"):
        assert (REPO_ROOT / "docs" / "screenshots"
                / f"editor-preview-{lang}.png").is_file()
    sys_mod = __import__("sys")
    assert sys_mod.modules.get("tools.make_screenshots") is None
    shots = (REPO_ROOT / "tools" / "make_screenshots.py") \
        .read_text(encoding="utf-8")
    assert "editor-preview" in shots
    # the public-text watch: the repo scan stays clean
    findings, _noted, mismatches = scan_repository()
    assert not findings, findings
    assert not mismatches, mismatches
