"""The 2.12.0 tests (RN-T01 .. RN-T08): the note rename, the markdown
checks, the tasks and the HTML export.

The model layer runs without Qt against the installed engine (the
0.10.2 floor) and pins the request's engine values on the bundled
sample vault's copy - the rename plan, the undo totals, the task
counts and the line ranges.  The page tests ride the real inputs like
the rest of the suite: QTest mouse clicks for the buttons, the IME
commit event for the Japanese text entry, and the file dialogs stubbed
(no modal exec inside a tested flow).  The engine calls leave the UI
thread, so every page test pumps the queued signal deliveries with the
bounded no-clock pump.  The distribution smoke (RN-T08) builds the
wheel, installs it into a fresh venv in a fresh folder and reads the
new screens out of the installed tree.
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
import sieve_tray_rename as rename_model
from test_pk_2_11_0 import _stage_smoke_modules
from test_notes_page_gui import _pump
from test_v1_4_scan import _require_qt

REPO_ROOT = Path(__file__).resolve().parent.parent

# the bundled sample vault, byte for byte (\n only - the same bytes on
# every OS; the sample itself is never touched, the tests write this
# copy in tmp_path)
SAMPLE_FILES = {
    "はじめに.md": "---\ntags: [サンプル]\n---\n# はじめに\n\n"
                   "このフォルダは、Sieve Tray で試せるサンプルのノートです。\n"
                   "\n- 書き方は [[使い方]] を見てください。\n"
                   "- 言葉の意味は [[用語#リンク]] にあります。\n"
                   "- これから書くノート: [[まだ無いノート]]\n",
    "使い方.md": "# 使い方\n\n## 保存と復旧\n\n"
                 "保存するまで、元のファイルは変わりません。\n\n"
                 "## 戻る\n\n最初のノートは [[はじめに]] です。"
                 "今日の記録は [[日記/2026-12-05]]。\n",
    "日記/2026-12-05.md": "# 2026-12-05\n\n今日は [[使い方]] を読んだ。\n",
    "用語.md": "# 用語\n\n## リンク\n\n"
               "`[[ノート名]]` で、別のノートへつなぎます。 #メモ\n",
}

# the checks fixture (the request's own file, UTF-8, LF): the fences
# below are three real back-quote lines in the file
CHECK_LINES = [
    "---",
    "title: x",
    "---",
    "# 見出し",
    "",
    "### 飛んだ見出し",
    "",
    "```",
    "言語なし",
    "```",
    "",
    "```py",
    "ok",
    "```",
    "",
    "- [ ] 未完 1",
    "- [x] 済み",
    "- [X] 済み 2",
    "- [ ] 未完 2",
    "- [-] 対象外",
]
CHECK_MD = "\n".join(CHECK_LINES) + "\n"


def _write_vault(root: Path, extra=None) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for rel, data in SAMPLE_FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data.encode("utf-8"))
    for rel, data in (extra or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data.encode("utf-8"))
    return root


def _write_check_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "check.md").write_bytes(CHECK_MD.encode("utf-8"))
    return root


def _vault_hashes(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = \
                hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _commit_ime(app, widget, text):
    """The IME commit event - the real text-entry path for Japanese."""
    from PySide6.QtGui import QInputMethodEvent
    event = QInputMethodEvent()
    event.setCommitString(text)
    app.sendEvent(widget, event)


def _replace_text(app, widget, text):
    """Select all and commit the IME string - the way a user replaces
    the suggested name with the typed one."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.keyClick(widget, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
    _commit_ime(app, widget, text)


def _click(app, button):
    """A real mouse click on a button (the QTest path)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)


def _click_box(app, checkbox):
    """A real mouse click on a checkbox's own indicator (the QTest
    path).  A checkbox's click area is the indicator plus the label
    text, and the text's pixel width rides the platform's font
    metrics: the rect centre that QTest aims at by default can fall
    past the text on a stretched grid cell, and the click silently
    misses - the toggle then never happens and the acceptance run sees
    the off state everywhere a runner's label renders narrower.  The
    leading edge of the indicator is the one spot every style keeps
    clickable, so the click lands there whatever the fonts do."""
    from PySide6.QtCore import Qt, QPoint
    from PySide6.QtTest import QTest
    QTest.mouseClick(checkbox, Qt.MouseButton.LeftButton,
                     pos=QPoint(8, checkbox.height() // 2))


def _pairs(table):
    """The (label, value) pairs of a two-column table as shown."""
    out = []
    for r in range(table.rowCount()):
        item = table.item(r, 0)
        value = table.item(r, 1)
        out.append((item.text() if item else None,
                    value.text() if value else None))
    return out


def _table_cells(table):
    out = []
    for r in range(table.rowCount()):
        out.append(tuple(table.item(r, c).text()
                         if table.item(r, c) else ""
                         for c in range(table.columnCount())))
    return out


def _editor_window(tmp_path, vault, lang="ja"):
    """The main window with the editor page selected and the vault
    already indexed (synchronous injection, the ED tests' shape)."""
    import sieve_tray_gui as gui
    import sieve_tray_editor as editor
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang=lang)
    page = win.editor_page
    page._recovery_timer.stop()
    page._vault = Path(vault)
    page._recovery_dir = editor.recovery_dir_for(page._settings_dir)
    page._check_recovery_dir()
    page._index = sieve_notes.build_vault_index(page._vault)
    page._fill_tree()
    win._select_page("editor")
    return win


def _notes_window(tmp_path, lang="ja"):
    """The main window with the notes page selected."""
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang=lang)
    win._select_page("notes")
    return win


def _double_click_row(app, table, row, column=0):
    """A real double click on a table row (the jump path): the press
    and the double-click event, the way a hand delivers them."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    rect = table.visualItemRect(table.item(row, column))
    QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton,
                     pos=rect.center())
    QTest.mouseDClick(table.viewport(),
                      Qt.MouseButton.LeftButton, pos=rect.center())


def _select_notes_tab(app, page, index):
    """A real mouse click on a notes-page tab (the view switch)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    bar = page.notes_tabs.tabBar()
    QTest.mouseClick(bar, Qt.MouseButton.LeftButton,
                     pos=bar.tabRect(index).center())


# ---------------------------------------------------------------------------
# RN-T01: the model layer against the engine's own values (no Qt) - the
# request's rename, undo, task and export values, and the closed
# guidance tables.
# ---------------------------------------------------------------------------

def test_rn_t01_rename_and_tasks_model(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # the plan rows: the request's preview values
    plan = sieve_notes.rename_vault(str(vault), "使い方.md", "手引き.md",
                                    execute=False)
    rows = rename_model.rename_plan_rows(plan)
    assert rows["totals"] == [("rename_plan_total_moves", 1),
                              ("rename_plan_total_rewrites", 2),
                              ("rename_plan_total_ambiguous", 0)]
    assert rows["moves"] == [{"from": "使い方.md", "to": "手引き.md"}]
    assert rows["rewrites"] == [{"path": "はじめに.md", "line": 8},
                                {"path": "日記/2026-12-05.md", "line": 3}]
    assert rename_model.rewrite_locations(rows["rewrites"]) == \
        ["はじめに.md:8", "日記/2026-12-05.md:3"]
    # the preview writes nothing
    assert _vault_hashes(vault) == before

    # the extension the tray hands the engine: bare names gain .md, a
    # typed .md stays, a typed .MD stays (the engine answers
    # case_only itself)
    assert rename_model.with_md_extension("手引き") == "手引き.md"
    assert rename_model.with_md_extension("手引き.md") == "手引き.md"
    assert rename_model.with_md_extension("使い方.MD") == "使い方.MD"
    assert rename_model.with_md_extension("  ") == ""

    # the refusal guidance is complete in both languages: the engine's
    # own word lists plus the two generic words
    from sieve_tray_i18n import tr
    for word in rename_model.rename_error_words():
        key = rename_model.rename_error_guidance_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for reason in rename_model.rename_reason_words():
        key = rename_model.rename_reason_key(reason)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, reason)
    for word in rename_model.html_export_error_words():
        key = "export_error_" + word
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)

    # the undo rows: the engine's own totals, verbatim
    undo = {"action": "undone",
            "totals": {"moves": 1, "rewritten_links": 2,
                       "rewritten_notes": 2},
            "plans": [{"path": "手引き.md", "new_path": "使い方.md"}],
            "rewrites": [{"note": "はじめに.md", "line": 8},
                         {"note": "日記/2026-12-05.md", "line": 3}],
            "blocked": []}
    assert rename_model.undo_result_rows(undo) == [
        ("rename_undo_word_undone", "undone"),
        ("rename_undo_total_moves", 1),
        ("rename_undo_total_links", 2),
        ("rename_undo_total_notes", 2),
        ("rename_undo_total_blocked", 0)]
    already = dict(undo, action="already_undone", totals={
        "moves": 0, "rewritten_links": 0, "rewritten_notes": 0},
        plans=[], rewrites=[])
    assert rename_model.undo_result_rows(already)[0] == \
        ("rename_undo_word_already_undone", "already_undone")
    assert rename_model.undo_affected_paths(undo) == \
        ["はじめに.md", "使い方.md", "手引き.md", "日記/2026-12-05.md"]

    # the tasks rows: the request's counts and the compact line ranges
    check = _write_check_vault(tmp_path / "checkvault")
    tasks = sieve_notes.tasks_vault(str(check))
    model = rename_model  # noqa: F841  (kept for the reader)
    import sieve_tray_notes as notes_model
    rows = notes_model.notes_tasks_model(tasks)
    assert rows["totals"] == [
        ("notes_tasks_total_notes", 1),
        ("notes_tasks_total_with", 1),
        ("notes_tasks_total_open", 2),
        ("notes_tasks_total_done", 2),
        ("notes_tasks_total_other", 1)]
    assert rows["rows"] == [{"note": "check.md", "open": 2, "done": 2,
                             "other": 1, "lines": "16-20"}]
    assert notes_model.line_ranges([3, 7, 8]) == "3, 7-8"
    assert notes_model.line_ranges([]) == ""

    # the export status: the engine's own words map onto guidance
    assert rename_model.html_export_status(
        {"path": "check.html"}) == ("editor_html_status_exported",
                                    {"name": "check.html"})
    key, kwargs = rename_model.html_export_status({"error": "output_exists"})
    assert key == "export_error_output_exists" and kwargs == {}

    # the undo-log store: the newest twenty stay, the rest go
    logs = tmp_path / "logs"
    logs.mkdir()
    for n in range(25):
        (logs / rename_model.rename_log_name(
        f"20260101T000000{n:03d}000")).write_text("{}")
    kept = rename_model.prune_rename_logs(logs)
    assert len(kept) == 20
    assert kept[0] > kept[1]  # newest first
    assert rename_model.newest_rename_log(logs) == logs / kept[0]
    assert not rename_model.is_rename_log_name("other.json")
    (logs / "other.json").write_text("{}")
    assert rename_model.newest_rename_log(logs) == logs / kept[0]
    empty = tmp_path / "empty"
    assert rename_model.newest_rename_log(empty) is None


# ---------------------------------------------------------------------------
# RN-T02: the rename cycle in the editor page - the preview writes
# nothing, the execute runs on its own button only, the editor reopens
# at the new path, the undo restores the vault byte for byte and the
# undo log never lands in the vault.
# ---------------------------------------------------------------------------

def test_rn_t02_rename_execute_undo(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("使い方.md")
        assert page._current_editor().relpath == "使い方.md"
        # the buttons follow the open note; the panel opens on the
        # click and the input carries the current name, no extension
        assert page.rename_button.isEnabled()
        _click(app, page.rename_button)
        assert not page.rename_panel.isHidden()
        assert page.rename_edit.text() == "使い方"
        # the typed name gains .md on the engine call only
        _replace_text(app, page.rename_edit, "手引き")
        _click(app, page.rename_preview_button)
        assert _pump(lambda: page.rename_preview_button.isEnabled())
        assert _pairs(page.rename_totals_table) == [
            ("移動", "1"), ("書き換えるリンク", "2"),
            ("そのままの曖昧リンク", "0")]
        assert _table_cells(page.rename_moves_table) == [
            ("使い方.md", "手引き.md")]
        assert _table_cells(page.rename_rewrites_table) == [
            ("はじめに.md", "8"), ("日記/2026-12-05.md", "3")]
        assert page.rename_execute_button.isEnabled()
        assert _vault_hashes(vault) == before

        # the execute: the editor reopens at the new path, the list is
        # rebuilt, the rewritten line carries the new name
        _click(app, page.rename_execute_button)
        assert _pump(lambda: page._current_editor() is not None
                     and page._current_editor().relpath == "手引き.md"
                     and "手引き.md" in page._index.note_paths()
                     and "使い方.md" not in page._index.note_paths())
        lines = (vault / "はじめに.md").read_text(
            encoding="utf-8").splitlines()
        assert lines[7] == "- 書き方は [[手引き]] を見てください。"
        files = sorted(p.relative_to(vault).as_posix()
                       for p in vault.rglob("*") if p.is_file())
        assert files == ["はじめに.md", "手引き.md",
                         "日記/2026-12-05.md", "用語.md"]

        # the undo log lives in the tray's store, never in the vault
        log_dir = Path(page._settings_dir) / \
            rename_model.RENAME_LOGS_DIR_NAME
        logs = list(log_dir.iterdir())
        assert len(logs) == 1
        assert not logs[0].resolve().is_relative_to(vault.resolve())

        # the undo restores the vault byte for byte
        _click(app, page.rename_undo_button)
        assert _pump(lambda: page.rename_undo_button.isEnabled()
                     and page.rename_status_label.text()
                     == tr("ja", "editor_rename_undo_status"))
        assert _vault_hashes(vault) == before
        assert _pairs(page.rename_totals_table)[0] == \
            ("戻しました (undone)", "undone")
        assert _pairs(page.rename_totals_table)[1][1] == "1"
        assert _pairs(page.rename_totals_table)[2][1] == "2"
        assert _pairs(page.rename_totals_table)[3][1] == "2"

        # the second undo says so itself, with zero counts
        _click(app, page.rename_undo_button)
        assert _pump(lambda: page.rename_undo_button.isEnabled()
                     and _pairs(page.rename_totals_table)[0]
                     == ("すでに戻っています (already_undone)",
                         "already_undone"))
        assert _pairs(page.rename_totals_table)[1][1] == "0"
        assert _vault_hashes(vault) == before
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T03: the refusals ride the guidance table - the words the engine
# answers (target_exists, invalid_name with its reason, case_only) and
# the empty name that cannot even ask for the preview.
# ---------------------------------------------------------------------------

def test_rn_t03_rename_refusals(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("使い方.md")
        _click(app, page.rename_button)

        # the empty name cannot ask for the preview
        page.rename_edit.setText("")
        assert not page.rename_preview_button.isEnabled()

        # target_exists: the guidance names the collision
        page.rename_edit.setText("用語")
        _click(app, page.rename_preview_button)
        assert _pump(lambda: page.rename_preview_button.isEnabled())
        assert page.rename_status_label.text() == \
            tr("ja", "rename_error_target_exists")
        assert not page.rename_execute_button.isEnabled()
        assert _vault_hashes(vault) == before

        # invalid_name carries the reason's own display string
        page.rename_edit.setText("a:b")
        _click(app, page.rename_preview_button)
        assert _pump(lambda: page.rename_preview_button.isEnabled())
        assert page.rename_status_label.text() == tr(
            "ja", "rename_error_invalid_name",
            reason=tr("ja", "rename_reason_reserved_char"))
        assert _vault_hashes(vault) == before

        # case_only: the tray hands the typed .MD over unchanged and
        # the engine refuses it
        page.rename_edit.setText("使い方.MD")
        _click(app, page.rename_preview_button)
        assert _pump(lambda: page.rename_preview_button.isEnabled())
        assert page.rename_status_label.text() == \
            tr("ja", "rename_error_case_only")
        assert _vault_hashes(vault) == before
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T04: the unsaved guard - an open note with unsaved changes inside
# the rename's reach refuses the execution, nothing is written.
# ---------------------------------------------------------------------------

def test_rn_t04_unsaved_guard(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("はじめに.md")
        # the real key path makes the tab dirty
        editor_widget = page._current_editor()
        QTest.keyClicks(editor_widget, "X")
        assert editor_widget.document().isModified()
        page.open_note_relpath("使い方.md")
        _click(app, page.rename_button)
        _replace_text(app, page.rename_edit, "手引き")
        _click(app, page.rename_preview_button)
        assert _pump(lambda: page.rename_preview_button.isEnabled())
        _click(app, page.rename_execute_button)
        assert page.rename_status_label.text() == \
            tr("ja", "editor_rename_unsaved_block")
        assert _vault_hashes(vault) == before
        assert (vault / "使い方.md").exists()
        assert page._current_editor().relpath == "使い方.md"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T05: the markdown checks - off keeps the seven counts, on adds the
# three kinds with the settled wording, the require-keys field adds the
# front kind, and a findings row opens the note at the line.
# ---------------------------------------------------------------------------

def test_rn_t05_markdown_checks(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_check_vault(tmp_path / "vault")
    win = _notes_window(tmp_path)
    win.show()
    page = win.notes_page
    try:
        page.notes_input_edit.setText(str(vault))
        _click(app, page.notes_run_button)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        # off: the plain run keeps the seven rows
        assert page.notes_counts_table.rowCount() == 7

        # on: the three kinds join the counts with the settled wording
        _click(app, page.notes_markdown_cb)
        _commit_ime(app, page.notes_require_keys_edit, "title, date")
        _click(app, page.notes_run_button)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert page.notes_counts_table.rowCount() == 10
        rows = _pairs(page.notes_counts_table)
        assert ("見出しレベルの飛び (heading_jump)", "1") in rows
        assert ("言語指定のないコードフェンス (fence_no_language)",
                "1") in rows
        assert ("欠落した frontmatter キー (missing_front_key)",
                "1") in rows
        assert ("孤立ノート (orphan_note)", "1") in rows
        cells = _table_cells(page.notes_findings_table)
        assert ("check.md", "6", "heading_jump", "1-3", "") in cells
        assert ("check.md", "8", "fence_no_language", "", "") in cells
        assert ("check.md", "1", "missing_front_key", "date", "") in cells

        # a findings row opens the note in the editor at the line
        _select_notes_tab(app, page, 1)
        jump_row = [r for r, cell in enumerate(cells)
                    if cell[2] == "heading_jump"][0]
        _double_click_row(app, page.notes_findings_table, jump_row)
        editor_page = win.editor_page
        assert _pump(lambda: editor_page._current_editor() is not None
                     and editor_page._current_editor().relpath
                     == "check.md")
        assert win.sidebar.currentRow() >= 0
        assert editor_page._current_editor().textCursor().blockNumber() \
            == 5
        assert tr("ja", "notes_tasks_tab") == "タスク"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T06: the tasks tab - the totals and the per-note row verbatim, and
# the double click that opens the note.
# ---------------------------------------------------------------------------

def test_rn_t06_tasks_tab(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_check_vault(tmp_path / "vault")
    win = _notes_window(tmp_path)
    win.show()
    page = win.notes_page
    try:
        page.notes_input_edit.setText(str(vault))
        _click(app, page.notes_run_button)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert _pairs(page.notes_tasks_totals_table) == [
            ("ノート数", "1"), ("タスクのあるノート", "1"),
            ("未完", "2"), ("完了", "2"), ("その他", "1")]
        assert _table_cells(page.notes_tasks_table) == [
            ("check.md", "2", "2", "1", "16-20")]
        # the double click opens the note in the editor
        _select_notes_tab(app, page, 2)
        _double_click_row(app, page.notes_tasks_table, 0)
        editor_page = win.editor_page
        assert _pump(lambda: editor_page._current_editor() is not None
                     and editor_page._current_editor().relpath
                     == "check.md")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T07: the HTML export - the folder pick, the output_exists
# refusal, the numbered second file, the LF bytes, and the Open button
# that only rides its own click (the call is replaced in the test).
# ---------------------------------------------------------------------------

def _export_status(tr, lang, name):
    """The exported status text the editor page builds: the exported
    line plus the embed expansion and footnote rows the engine 0.25.0's
    own answer carries (all zero on the check note - the math and the
    color-coding values stay out of it)."""
    return "\n".join(
        [tr(lang, "editor_html_status_exported", name=name)]
        + [tr(lang, key) + ": 0" for key in (
            "embed_expand_expanded", "embed_expand_cycle",
            "embed_expand_depth_limit", "embed_expand_fragment_missing",
            "footnote_rendered", "footnote_undefined",
            "footnote_unused")])


def test_rn_t07_html_export(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_check_vault(tmp_path / "vault")
    out = tmp_path / "html"
    out.mkdir()
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("check.md")
        _click(app, page.html_button)
        assert not page.export_panel.isHidden()
        assert not page.html_export_button.isEnabled()
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.html_dir_button)
        assert page.html_export_button.isEnabled()

        # the Open call is replaced; it must stay silent until its
        # own click
        opened = []
        monkeypatch.setattr(page, "open_exported_html",
                            lambda: opened.append(str(
                                page._html_export_path)))

        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_open_button.isEnabled())
        assert (out / "check.html").exists()
        assert b"\r" not in (out / "check.html").read_bytes()
        # the status carries the exported line plus the embed expansion
        # and footnote rows the engine 0.25.0's own answer carries (all
        # zero on this note)
        assert page.html_status_label.text() == _export_status(
            tr, "ja", "check.html")
        assert opened == []

        # the same name again: the engine's own refusal
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_export_button.isEnabled()
                     and page.html_status_label.text()
                     == tr("ja", "export_error_output_exists"))
        assert not page.html_open_button.isEnabled()

        # the numbering writes check-2.html
        _click(app, page.html_alias_cb)
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_open_button.isEnabled())
        assert (out / "check-2.html").exists()
        assert page.html_status_label.text() == _export_status(
            tr, "ja", "check-2.html")

        # the Open button rides its click only, and the click opens
        # the newest export
        _click(app, page.html_open_button)
        assert opened == [str(out / "check-2.html")]
    finally:
        win.close()


# ---------------------------------------------------------------------------
# RN-T08: the distribution smoke - the wheel installs into a fresh
# venv in a fresh folder and the new screens ride the installed tree.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
keys = [d["key"] for d in gui.PAGE_DEFS]
out = {"rows": len(gui.PAGE_DEFS),
       "rename_panel": hasattr(win.editor_page, "rename_panel"),
       "export_panel": hasattr(win.editor_page, "export_panel"),
       "tasks_tab": hasattr(win.notes_page, "notes_tasks_table"),
       "markdown_cb": hasattr(win.notes_page, "notes_markdown_cb")}
win.close()
print(json.dumps(out))
"""


def test_rn_t08_wheel_new_screens(tmp_path):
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
    # smoke measures the wheel's own completeness, not the engines')
    staging = tmp_path / "staging"
    staging.mkdir()
    _stage_smoke_modules(staging)
    proc = subprocess.run(
        [str(py), "-c", SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    # 2.13.0: the export page joins the sidebar (22 pages, 28 rows)
    assert out["rows"] == 40
    assert out["rename_panel"] is True
    assert out["export_panel"] is True
    assert out["tasks_tab"] is True
    assert out["markdown_cb"] is True
