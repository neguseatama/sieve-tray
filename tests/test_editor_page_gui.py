"""The editor-page tests (prefix ED-).

The page never re-decides an engine verdict, so the tests feed the
engine's own return shapes back and check the screen shows them
verbatim.  Most tests inject the index directly (built synchronously)
so they never wait on the worker; ED-T16 and ED-T17 ride the real
worker (the same QThread wiring the app runs) and wait on the pump,
and the worker's thread structure is pinned by ED-T13.  No test reads
a clock: the recovery decisions ride the engine's pure function with
synthetic values, and the debounced refresh is driven by the pure
`debounce_due` judgment.
"""

import hashlib
import inspect
import shutil

import pytest

import sieve_notes
import sieve_tray_editor as editor
from sieve_tray_storage import Storage
from test_v1_4_scan import _require_qt

REPO_ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent


def QApplication_sendEvent(widget, event):
    """sendEvent indirection so every test shares one import site."""
    from PySide6.QtWidgets import QApplication
    QApplication.sendEvent(widget, event)


def _pump(ready, limit=2000):
    """Pump the queued signal deliveries until ``ready()`` holds - a
    bounded pump with no clock reads.  Each waiting iteration yields
    10 ms after the processEvents call: what the call itself does on
    an empty queue is the dispatcher's business (the windows
    dispatcher returns at once, so a worker that stalls for a few
    seconds on the loaded runner burns the whole 2000-call budget in
    milliseconds), so the pump carries its own breath.  2000 x 10 ms
    is a ~20 s ceiling; a satisfied pump pays nothing."""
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


def _make_page(tmp_path, lang="ja", vault=None):
    """One editor page on a throwaway settings store; the recovery
    timer is stopped so no test depends on the wall clock (the
    recovery tests drive the decision methods directly)."""
    from sieve_tray_gui import EditorPage
    storage = Storage(str(tmp_path / "history.db"))
    page = EditorPage(lang, storage)
    page._recovery_timer.stop()
    if vault is not None:
        page._vault = vault
        page._recovery_dir = editor.recovery_dir_for(page._settings_dir)
        page._check_recovery_dir()
    return page


def _inject_index(page, vault):
    """Build the index synchronously - the value tests never wait on
    the worker (the worker itself is pinned by ED-T13)."""
    page._vault = vault
    page._recovery_dir = editor.recovery_dir_for(page._settings_dir)
    page._index = sieve_notes.build_vault_index(vault)
    page._fill_tree()


def _open(page, relpath):
    page.open_note_relpath(relpath)
    return page._current_editor()


def _fixture_vault(tmp_path, name="vault_health"):
    src = REPO_ROOT / "tests" / "fixtures_notes" / name
    dst = tmp_path / name
    shutil.copytree(src, dst)
    return dst


# ===========================================================================
# ED-T01 - the screen strings: the shown text is never
# the key itself, the key sets agree between the languages, and the
# はじめに card's wording carries no internal word.
# ===========================================================================

def test_ed_t01_screen_strings_and_keys():
    from sieve_tray_gui import PAGE_DEFS, START_CARDS
    from sieve_tray_i18n import STRINGS, tr
    _require_qt()
    en, ja = STRINGS["en"], STRINGS["ja"]
    assert set(en) == set(ja), "the key sets differ between the languages"
    # the sidebar: every name and tip resolves to a display string
    # that is not its own key
    for d in PAGE_DEFS:
        for k in (d["name_key"], d["tip_key"]):
            assert tr("en", k) != k, k
            assert tr("ja", k) != k, k
    # the はじめに cards: the titles resolve too
    for title_key, _keys in START_CARDS:
        assert tr("en", title_key) != title_key, title_key
        assert tr("ja", title_key) != title_key, title_key
    # the fixed card wording of the request (the title is a want)
    assert tr("ja", "start_card_notes") == "ノートを書きたい・見たい"
    assert tr("en", "start_card_notes") == "I want to write or browse notes"
    # the card description loses the internal word
    for lang in ("en", "ja"):
        assert "vault" not in tr(lang, "notes_tip")
    # the group heading reads ノート / Notes; the pages read
    # ノートを書く / Write notes and ノートを見る / Browse notes
    assert tr("ja", "grp_notes_tab") == "ノート"
    assert tr("en", "grp_notes_tab") == "Notes"
    assert tr("ja", "editor_tab") == "ノートを書く"
    assert tr("en", "editor_tab") == "Write notes"
    assert tr("ja", "notes_tab") == "ノートを見る"
    # the editor's own strings: no value equals its key (menus, buttons,
    # the dialogs, the status pieces - the whole editor_* set)
    for key, value in en.items():
        if key.startswith("editor_"):
            assert value != key, key
            assert ja[key] != key, key


# ===========================================================================
# ED-T02 - the registration table: 24 rows / 18 pages, the editor row
# ahead of notes, the drop lanes, the card order, the existing pages
# untouched (the counts and the neighbour pins).
# ===========================================================================

def test_ed_t02_registration_table(tmp_path):
    from sieve_tray_gui import (EditorPage, MainWindow, PAGE_DEFS,
                                START_CARDS, drop_candidates)
    from sieve_tray_i18n import tr
    _require_qt()
    assert len(PAGE_DEFS) == 38
    pages = [d for d in PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in PAGE_DEFS if d["kind"] == "head"]
    assert len(pages) == 32 and len(heads) == 6
    keys = [d["key"] for d in PAGE_DEFS]
    assert keys.index("editor") == keys.index("grp_notes") + 1
    assert keys[keys.index("editor") + 1] == "notes"
    # 2.40.0: the Explore notes page joins after the browse page
    assert keys[keys.index("notes") + 1] == "explore_notes"
    assert keys[keys.index("explore_notes") + 1] == "pack"
    assert keys[keys.index("pack") + 1] == "reply_check"
    assert keys[keys.index("reply_check") + 1] == "export_site"
    # 2.13.0: the export page joins after the reply check; 2.14.0: the
    # attachments page joins after the export page, before the records
    # heading
    assert keys[keys.index("export_site") + 1] == "slides"
    assert keys[keys.index("export_site") + 2] == "attachments"
    assert keys[keys.index("attachments") + 1] == "scratch"
    assert keys[keys.index("scratch") + 1] == "grp_records"
    # the editor def rides the notes lane shape
    defs = {d["key"]: d for d in PAGE_DEFS}
    d = defs["editor"]
    assert d["name_key"] == "editor_tab" and d["tip_key"] == "editor_tip"
    assert d["folder_input"] is True and d["folder_delivers"] is True
    assert d["file_exts"] == frozenset({".md"})
    assert d["file_delivers"] is False
    # the row names stay unique per language (the heading vs the pages)
    for lang in ("en", "ja"):
        names = [tr(lang, dd["name_key"]) for dd in pages]
        assert len(set(names)) == len(names), (lang, sorted(names))
    # the drop candidates: the folder opens the editor, the .md file
    # only opens the page (the notes ruling)
    folder = tmp_path / "somevault"
    folder.mkdir()
    (folder / "a.md").write_bytes(b"# a\n")
    cands = [c for c in drop_candidates([folder]) if c[0] == "editor"]
    assert cands == [("editor", "input", "all")]
    cands = [c for c in drop_candidates([folder / "a.md"])
             if c[0] == "editor"]
    assert cands == [("editor", "open", "all")]
    # the はじめに card order: editor ahead of notes, the pack pages
    # after them
    cards = dict(START_CARDS)
    assert cards["start_card_notes"] == \
        ("editor", "notes", "explore_notes", "pack", "reply_check",
         "export_site", "slides", "attachments", "scratch")
    # the widget is registered under the key and is an EditorPage
    win = MainWindow(storage=Storage(str(tmp_path / "history.db")))
    try:
        page = win._page_widgets["editor"]
        assert page is win.editor_page
        assert isinstance(page, EditorPage)
        assert "editor" in win._page_keys
        # the existing pages keep their keys and their order
        assert win._page_keys.index("notes") == \
            win._page_keys.index("editor") + 1
    finally:
        win.editor_page.shutdown_thread()
        win.close()


# ===========================================================================
# ED-T03 - the vault_health values: the tree (9 notes, 0 attachments),
# the outgoing links of d.md against the engine's resolve_note, the
# index --explain row, and the backlinks after the save + rebuild.
# ===========================================================================

def test_ed_t03_vault_health_values(tmp_path):
    _require_qt()
    from sieve_tray_gui import EditorPage
    vault = _fixture_vault(tmp_path)
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    _inject_index(page, vault)
    # the tree: the 9 notes, the attachments stay out (0 here)
    def leaves(items):
        out = []
        for it in items:
            if it.childCount():
                out += leaves([it.child(i) for i in range(it.childCount())])
            else:
                out.append(it)
        return out
    leaf_items = leaves([page.tree.topLevelItem(i)
                         for i in range(page.tree.topLevelItemCount())])
    from PySide6.QtCore import Qt as _Qt
    note_paths_tree = sorted(
        it.data(0, _Qt.ItemDataRole.UserRole) for it in leaf_items
        if it.data(0, _Qt.ItemDataRole.UserRole))
    assert note_paths_tree == sorted(page._index.note_paths())
    assert len(note_paths_tree) == 9
    assert page._index.attachment_paths() == []
    # the outgoing links of d.md, verbatim against the engine
    widget = _open(page, "d.md")
    initial = editor.outlink_model(widget.toPlainText(), page._index, "d.md")
    assert initial["counts"] == {"resolved": 1, "broken": 1,
                                 "ambiguous": 1, "fragment_missing": 1}
    # the ambiguous row carries the engine's own candidates
    row = [r for r in initial["rows"] if r["state"] == "ambiguous"][0]
    assert row["candidates"] == ["a/x.md", "b/x.md"]
    assert row["reason"] == "several_notes"
    # the same row the engine prints for index --explain
    explain = sieve_notes.index_vault(vault, explain=True)
    explain_rows = [r for r in explain["broken_links"]
                    if r.get("note") == "d.md"]
    assert initial["rows"] == explain_rows
    # the screen carries the same numbers (the summary row text)
    page._fill_side_panel(widget)
    summary = page.outlinks_list.item(0).text()
    from sieve_tray_i18n import tr
    for word, want in (("resolved", 1), ("broken", 1), ("ambiguous", 1),
                       ("fragment_missing", 1)):
        assert f"{tr('ja', 'editor_link_state_' + word)} {want}" in summary
    # drop the [[nope]] line: 切れ 0
    text = widget.toPlainText()
    widget.setPlainText("\n".join(l for l in text.split("\n")
                                  if "[[nope]]" not in l))
    model2 = editor.outlink_model(widget.toPlainText(), page._index, "d.md")
    assert model2["counts"] == {"resolved": 1, "broken": 0,
                                "ambiguous": 1, "fragment_missing": 1}
    # [[x]] -> [[a/x]]: 解決 2・曖昧 0
    text = widget.toPlainText().replace("[[x]]", "[[a/x]]")
    widget.setPlainText(text)
    model3 = editor.outlink_model(widget.toPlainText(), page._index, "d.md")
    assert model3["counts"] == {"resolved": 2, "broken": 0,
                                "ambiguous": 0, "fragment_missing": 1}
    # the save through the page, then rebuild(): the backlink of a/x.md
    widget.sha256 = sieve_notes.open_note(vault, "d.md")["sha256"]
    page.save_current()
    assert widget.relpath == "d.md"
    assert sieve_notes.open_note(vault, "d.md")["text"] == \
        widget.toPlainText()
    page._index.rebuild()
    assert page._index.backlinks("a/x.md") == 1


# ===========================================================================
# ED-T04 - the save round-trips: BOM+CRLF stays
# byte-identical, cp932 + an unencodable character never touches the
# file and names the position, an external change never overwrites
# silently, the mixed newline opens read-only.
# ===========================================================================

def test_ed_t04_save_roundtrips(tmp_path):
    _require_qt()
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "bom_crlf.md").write_bytes(b"\xef\xbb\xbf# \xe3\x81\x82\r\n")
    (vault / "cp932.md").write_bytes(b"\x82\xa0\n")
    (vault / "mixed.md").write_bytes(b"a\r\nb\nc\n")
    (vault / "plain.md").write_bytes(b"# plain\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)

    # -- the BOM + CRLF round-trip: unchanged body, unchanged bytes
    original = (vault / "bom_crlf.md").read_bytes()
    widget = _open(page, "bom_crlf.md")
    assert widget.opened["encoding"] == "utf-8"
    assert widget.opened["bom"] is True
    assert widget.opened["newline"] == "crlf"
    page.save_current()
    assert (vault / "bom_crlf.md").read_bytes() == original
    page._refresh_status()
    status = page.status_label.text()
    assert "3文字 ｜ 1行 ｜ 10 B ｜ 約3トークン（目安）" in status
    # 2.24.0: the encoding and the newline moved onto their own
    # choosers in the status row (the words the save carries)
    assert "UTF-8（BOM）" in page.enc_button.text()
    assert "CRLF" in page.newline_button.text()

    # -- cp932 + 😀: unencodable, the file keeps its bytes, the cursor
    # moves to the engine's own line/column pair
    widget = _open(page, "cp932.md")
    assert widget.opened["encoding"] == "cp932"
    cursor = widget.textCursor()
    cursor.movePosition(cursor.MoveOperation.EndOfBlock)
    cursor.insertText("\U0001f600")
    before = (vault / "cp932.md").read_bytes()
    page.save_current()
    assert (vault / "cp932.md").read_bytes() == before
    res = sieve_notes.save_note(
        vault, "cp932.md", widget.toPlainText(),
        expected_sha256=widget.sha256, encoding="cp932", bom=False,
        newline="lf")
    assert res["result"] == "unencodable"
    assert (res["line"], res["column"]) == (1, 2)
    assert "保存できない文字があります" in page.status_label.text() or \
        "保存できません" in page.status_label.text()
    cursor = widget.textCursor()
    assert cursor.blockNumber() == 0  # line 1
    assert cursor.positionInBlock() == 1  # column 2

    # -- an external change: the 3-choice dialog never overwrites by
    # itself; それでも上書き saves
    widget = _open(page, "plain.md")
    (vault / "plain.md").write_bytes(b"# externally changed\n")
    actions = []
    page._external_change_dialog = lambda: actions.append(1) or "cancel"
    page.save_current()
    assert (vault / "plain.md").read_bytes() == b"# externally changed\n"
    page._external_change_dialog = lambda: "overwrite"
    page._confirm = lambda text: True
    page.save_current()
    assert (vault / "plain.md").read_text(encoding="utf-8") == \
        widget.toPlainText()

    # -- the mixed newline opens read-only with its one-line band
    widget = _open(page, "mixed.md")
    assert widget.opened["mode"] == "read_only"
    assert widget.opened["reason"] == "mixed_newline"
    assert widget.isReadOnly()
    # the read-only lane blocks the user's own keystrokes (the
    # programmatic cursor writes are not user input)
    from PySide6.QtCore import QEvent, Qt as _Qt
    from PySide6.QtGui import QKeyEvent
    key = QKeyEvent(QEvent.KeyPress, ord("n"),
                    _Qt.KeyboardModifier.NoModifier, "n")
    QApplication_sendEvent(widget, key)
    assert widget.toPlainText() == ""
    band = page.read_only_band
    assert band.isVisible() or band.text()
    assert "改行が混在" in band.text()


# ===========================================================================
# ED-T05 - the verdicts the engine names: the write_failed causes ride
# the engine's words (mocked one by one), the read_only reasons ride
# the engine's six words, the external-change choices stay three.
# ===========================================================================

def test_ed_t05_verdict_words(tmp_path, monkeypatch):
    _require_qt()
    from sieve_tray_gui import QMessageBox
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"# x\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    # the message boxes never block: the exec turns into a no-op
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)

    # -- every write_failed cause names its own line (each pass
    # re-patches the engine; the QMessageBox mock stays alive)
    for cause in sieve_notes.WRITE_FAILED_REASONS:
        def fake_save(*args, _cause=cause, **kwargs):
            return {"notes_version": 1, "path": "x.md",
                    "result": "write_failed", "cause": _cause}
        monkeypatch.setattr(sieve_notes, "save_note", fake_save)
        widget = _open(page, "x.md")
        widget.document().setModified(False)
        cursor = widget.textCursor()
        cursor.insertText("more\n")
        page.save_current()
        shown = page.status_label.text()
        # the dialog text is the cause's own guidance line (every
        # cause has its own line; only the fallback mentions other)
        box_text = page._write_failed_text(cause)
        assert box_text, cause
        if cause != "other":
            assert box_text != page._write_failed_text("other"), cause
        # the tab stays unsaved
        assert widget.document().isModified()
        page.tabs.removeTab(page.tabs.indexOf(widget))
    # -- the read_only reasons: the six engine words all carry a
    # display name
    from sieve_tray_i18n import tr
    for reason in sieve_notes.READ_ONLY_REASONS:
        line = tr("ja", editor.read_only_reason_key(reason))
        assert line and line != editor.read_only_reason_key(reason), reason
    # -- the external-change dialog keeps exactly the three choices
    choices = set()
    orig_exec = QMessageBox.exec
    captured = {}

    def capture_exec(self):
        captured["buttons"] = [b.text() for b in self.buttons()]
        return 0
    monkeypatch.setattr(QMessageBox, "exec", capture_exec)
    from sieve_tray_i18n import tr as _tr
    widget = _open(page, "x.md")
    page._external_change_dialog()
    texts = set(captured["buttons"])
    for key in ("editor_external_reload", "editor_external_save_as",
                "editor_external_overwrite"):
        assert _tr("ja", key) in texts, key


# ===========================================================================
# ED-T06 - the new note: the creation, the engine's five name errors,
# the exists verdict, the bundled templates and their holes.
# ===========================================================================

def test_ed_t06_new_note(tmp_path, monkeypatch):
    _require_qt()
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "a.md").write_bytes(b"# a\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    templates = page._load_templates()
    assert set(templates) == {name for name, _k in page.TEMPLATE_SPECS}
    assert len(templates) == 16
    # the hole sets of the six templates
    assert editor.template_asks(templates["empty.md"]) == []
    assert "{{title}}" in templates["empty.md"]
    asks = editor.template_asks(templates["dev_doc.md"])
    assert [a[0] for a in asks] == ["何をするものか"]
    asks = editor.template_asks(templates["release_notes.md"])
    assert [a[0] for a in asks] == ["版"]
    assert "{{date}}" in templates["release_notes.md"]
    assert "{{date}}" in templates["personal_memo.md"]
    # the fill: one pass, no re-expansion, the empty ask is fine
    filled = editor.fill_template(
        templates["dev_doc.md"], title="設計メモ", date="2026-12-06",
        ask={"何をするものか": "メモを {{title}} に集める"})
    assert "# 設計メモ" in filled
    assert "メモを {{title}} に集める" in filled  # never re-expanded
    assert "{{ask:" not in filled and "{{date}}" not in filled
    empty_ask = editor.fill_template(
        templates["dev_doc.md"], title="t", date="2026-12-06", ask=None)
    assert "{{ask:" not in empty_ask
    # -- the creation flow through the page
    page._prompt_new_note = lambda: {"name": "made/notes.md",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    assert (vault / "made" / "notes.md").read_text(encoding="utf-8") == \
        "# notes\n"  # the title is the name without the extension
    widget = page._current_editor()
    assert widget.relpath == "made/notes.md"
    # -- the engine's five name errors, one by one, each with its line
    from sieve_tray_i18n import tr
    names = {"empty": "", "reserved_char": "a:b.md",
             "reserved_name": "CON.md", "trailing_dot_or_space": "x. ",
             "too_long": "n" * 300}
    for reason, name in names.items():
        page._prompt_new_note = lambda name=name: {
            "name": name, "template_filename": "empty.md", "asks": {}}
        page.new_note()
        shown = page.status_label.text()
        want = tr("ja", "editor_name_error_" + reason)
        assert shown == want, (reason, shown)
    # -- the exists verdict
    page._prompt_new_note = lambda: {"name": "a.md",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    assert page.status_label.text() == \
        tr("ja", "editor_new_note_exists")
    # -- the suffix completion (a pure function; the 2.8.1 fix)
    assert editor.complete_note_suffix("メモ") == "メモ.md"
    assert editor.complete_note_suffix("日記/メモ") == "日記/メモ.md"
    assert editor.complete_note_suffix("ノートB.md") == "ノートB.md"
    assert editor.complete_note_suffix("メモ.txt") == "メモ.txt"
    assert editor.complete_note_suffix("x.") == "x."  # the engine's word
    assert editor.complete_note_suffix(".hidden") == ".hidden.md"
    assert editor.complete_note_suffix("a.b/メモ") == "a.b/メモ.md"
    # -- a suffix-less name joins the tree as a note (a gray attachment
    # can never open; the 2.8.0 device report)
    page._prompt_new_note = lambda: {"name": "メモ",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    widget = page._current_editor()
    assert widget.relpath == "メモ.md"
    assert (vault / "メモ.md").exists()
    page._index = sieve_notes.build_vault_index(vault)
    page._fill_tree()
    assert "メモ.md" in page._index.note_paths()
    row = None
    stack = [page.tree.topLevelItem(i)
             for i in range(page.tree.topLevelItemCount())]
    while stack and row is None:
        it = stack.pop()
        if it is None:
            continue
        if it.data(0, 256) == "メモ.md":  # 256 = Qt.ItemDataRole.UserRole
            row = it
        stack.extend([it.child(j) for j in range(it.childCount())])
    assert row is not None and not row.isDisabled(), "メモ.md is a note"
    # -- a folder-prefixed suffix-less name gets .md after the last part
    page._prompt_new_note = lambda: {"name": "日記/こまめ",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    assert (vault / "日記" / "こまめ.md").exists()
    # -- a bundle without the templates refuses to create (no silent
    # empty note; the 2.8.0 device report)
    page._prompt_new_note = lambda: {"name": "のこされ.md",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    saved_loader = page._load_templates
    page._load_templates = lambda: {}
    tabs_before = page.tabs.count()
    page.new_note()
    page._load_templates = saved_loader
    assert page.status_label.text() == \
        tr("ja", "editor_new_note_template_missing")
    assert page.tabs.count() == tabs_before
    assert not (vault / "のこされ.md").exists()
    # the rebuilds the creations started must be fully gone before the
    # teardown reclaims the page: the deleted shell proves every queued
    # quit has landed (the old guard used to drop them, so this flow
    # never reaped more than one live thread)
    assert _pump(lambda: _shell_gone(page))


# ===========================================================================
# ED-T07 - the recovery: the engine's pure boundary with synthetic
# values, the write / list / restore / discard flow, the
# base_unchanged mark, the inside-vault refusal.
# ===========================================================================

def test_ed_t07_recovery(tmp_path, monkeypatch):
    _require_qt()
    from sieve_tray_gui import _RecoveryDialog, _NoteEditor
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"# x\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    # -- the boundary of the engine's pure function (synthetic values;
    # measured on the published 0.7.1 wheel)
    assert editor.recovery_due(0, 0) is False
    assert editor.recovery_due(19, 4) is False
    assert editor.recovery_due(20, 4) is True
    assert editor.recovery_due(20, 5) is True
    assert editor.recovery_due(0, 10) is False
    assert editor.recovery_due(1, 10) is True
    # -- the write: 20 changes later the draft sits outside the vault
    widget = _open(page, "x.md")
    widget.sha256 = sieve_notes.open_note(vault, "x.md")["sha256"]
    assert page._recovery_enabled
    widget.change_count = 20
    # a timestamp far in the past makes the idle time huge without
    # reading any clock (the invariant forbids one in the tests)
    widget.last_change_monotonic = 0.0
    page._maybe_write_recovery(widget)
    listing = editor.list_recovery(page._recovery_dir, vault)
    assert [r["relpath"] for r in listing["recovery"]] == ["x.md"]
    assert listing["recovery"][0]["base_unchanged"] is True
    assert not (vault / "recovery").exists()
    # -- the dialog shows the note and, when the base moved, the mark
    dialog = _RecoveryDialog(listing["recovery"], page._, page)
    labels = [box.text() for box, _r in dialog._checks]
    assert labels == ["x.md"]
    # -- the restore: the tab opens with the draft as its unsaved body
    real_exec = _RecoveryDialog.exec

    def fake_exec(self):
        self._mode = "restore"
        self.chosen_rows = [r for box, r in self._checks
                            if box.isChecked()]
        return 1
    monkeypatch.setattr(_RecoveryDialog, "exec", fake_exec)
    page._check_recovery_on_open()
    widget = page._current_editor()
    assert isinstance(widget, _NoteEditor)
    assert widget.relpath == "x.md"
    assert widget.document().isModified()
    # -- the discard: the listing empties
    editor.write_recovery(page._recovery_dir, vault, "x.md",
                          "again\n", base_sha256=widget.sha256)
    listing = editor.list_recovery(page._recovery_dir, vault)
    assert len(listing["recovery"]) == 1
    editor.discard_recovery(page._recovery_dir, vault, "x.md")
    assert editor.list_recovery(page._recovery_dir, vault)["recovery"] == []
    # -- the vault's inside: the engine refuses, the page turns the
    # recovery off and says so in one line
    inside = vault / "recovery"
    res = editor.write_recovery(inside, vault, "x.md", "d",
                                base_sha256=widget.sha256)
    assert res.get("error") == "recovery_inside_vault"
    page2 = _make_page(tmp_path / "p2", vault=vault)
    page2._recovery_dir = editor.recovery_dir_for(vault)
    page2._check_recovery_dir()
    assert not page2._recovery_enabled
    assert page2.status_label.text() == \
        page2._("editor_recovery_disabled")


# ===========================================================================
# ED-T08 - the tabs: never twice, the ● marker, the close confirmation,
# the undo across a save.
# ===========================================================================

def test_ed_t08_tabs(tmp_path, monkeypatch):
    _require_qt()
    from sieve_tray_gui import _NoteEditor
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"# x\n")
    (vault / "y.md").write_bytes(b"# y\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    marker = page._("editor_tab_modified_marker")
    # -- the same note never opens twice
    w1 = _open(page, "x.md")
    assert page.tabs.count() == 1
    page.open_note_relpath("x.md")
    assert page.tabs.count() == 1
    assert page.tabs.currentWidget() is w1
    # -- the marker rides the unsaved state
    assert marker not in page.tabs.tabText(0)
    w1.textCursor().insertText("typed\n")
    assert marker in page.tabs.tabText(0)
    assert w1.document().isModified()
    # -- the close confirmation: 取り消し keeps the tab, 破棄 closes
    page._close_confirm = lambda: "cancel"
    page._on_close_tab(0)
    assert page.tabs.count() == 1
    page._close_confirm = lambda: "discard"
    page._on_close_tab(0)
    assert page.tabs.count() == 0
    # -- the save keeps the undo history across the boundary
    w = _open(page, "y.md")
    w.moveCursor(w.textCursor().MoveOperation.End)
    w.textCursor().insertText("one\n")
    page.save_current()
    assert w.document().isModified() is False
    assert marker not in page.tabs.tabText(page.tabs.indexOf(w))
    w.moveCursor(w.textCursor().MoveOperation.End)
    w.textCursor().insertText("two\n")
    page.save_current()
    assert page.tabs.count() == 1
    assert w.document().isUndoAvailable()
    w.undo()
    assert w.toPlainText() == "# y\none\n"
    # -- 保存 saves; the discarded tab drops its recovery draft
    assert editor.list_recovery(
        page._recovery_dir, vault)["recovery"] == []


# ===========================================================================
# ED-T09 - the IME: the pre-edit shows without joining the buffer, the
# commit lands, the cancel drops, the undo takes the commit back.
# ===========================================================================

def test_ed_t09_ime_injection(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QInputMethodEvent, QTextCharFormat
    from PySide6.QtWidgets import QApplication
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"# x\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    widget = _open(page, "x.md")

    def preedit(text):
        attrs = [QInputMethodEvent.Attribute(
            QInputMethodEvent.AttributeType.Cursor, len(text), 1, None)]
        return QInputMethodEvent(text, attrs)

    def commit(text):
        ev = QInputMethodEvent()
        ev.setCommitString(text)
        return ev
    # -- the pre-edit: visible to the input method, never in the buffer
    QApplication.sendEvent(widget, preedit("かんじ"))
    _pump(lambda: True)
    assert "かんじ" not in widget.toPlainText()
    assert widget.document().characterCount() == len("# x\n") + 1
    # -- the commit replaces the pre-edit and lands in the buffer
    ev = QInputMethodEvent("かんじ", [QInputMethodEvent.Attribute(
        QInputMethodEvent.AttributeType.Cursor, len("かんじ"), 1, None)])
    ev.setCommitString("漢字", 0, len("かんじ"))
    QApplication.sendEvent(widget, ev)
    _pump(lambda: True)
    assert widget.toPlainText().startswith("漢字")
    # -- the cancel: an empty pre-edit event drops the pre-edit
    QApplication.sendEvent(widget, preedit("みかんてい"))
    QApplication.sendEvent(widget, QInputMethodEvent())
    _pump(lambda: True)
    assert "みかんてい" not in widget.toPlainText()
    # -- the committed string is one undo step
    QApplication.sendEvent(widget, commit("です"))
    _pump(lambda: True)
    assert "です" in widget.toPlainText()
    widget.undo()
    assert "です" not in widget.toPlainText()


# ===========================================================================
# ED-T10 - the find and replace: the case, the regex, the replace-all
# count with its single undo, the broken pattern's one-line report.
# ===========================================================================

def test_ed_t10_find_replace(tmp_path):
    _require_qt()
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"alpha Beta alpha BETA alpha\n")
    page = _make_page(tmp_path, vault=vault)
    _inject_index(page, vault)
    widget = _open(page, "x.md")
    page.show_find_bar()
    assert not page.find_bar.isHidden()
    page.find_edit.setText("alpha")
    page._find_in_editor()
    assert widget.textCursor().hasSelection()
    # -- the case sensitivity
    cursor = widget.textCursor()
    cursor.clearSelection()
    cursor.movePosition(cursor.MoveOperation.Start)
    widget.setTextCursor(cursor)
    page.find_edit.setText("beta")
    page.find_case_cb.setChecked(True)
    page._find_in_editor()
    assert not widget.textCursor().hasSelection()  # BETA/Beta do not hit
    page.find_case_cb.setChecked(False)
    page._find_in_editor()
    assert widget.textCursor().hasSelection()
    # -- the regex finds and replaces with the count and one undo
    page.find_edit.setText(r"a..ha")
    page.find_regex_cb.setChecked(True)
    page.replace_edit.setText("X")
    page._replace_all_in_editor()
    assert widget.toPlainText() == "X Beta X BETA X\n"
    assert page.find_status.text() == \
        page._("editor_replace_done", n=3)
    widget.undo()
    assert widget.toPlainText() == "alpha Beta alpha BETA alpha\n"
    widget.redo()
    assert widget.toPlainText() == "X Beta X BETA X\n"
    widget.undo()
    # -- the broken pattern reports one line and never raises
    page.find_edit.setText("(")
    page._find_in_editor()
    assert page.find_status.text() == page._("editor_regex_error")
    count, error = page.replace_all_in_note("(", "X", regex=True)
    assert count == 0 and error
    # -- the back-reference rides the regex replace
    page.find_edit.setText(r"(Beta)")
    page.find_regex_cb.setChecked(True)
    page.find_case_cb.setChecked(True)
    page.replace_edit.setText(r"[\1]")
    page._replace_all_in_editor()
    assert "[Beta]" in widget.toPlainText()


# ===========================================================================
# ED-T11 - the status line: the engine's own numbers, the selection
# ahead, the unencodable size, the unit boundaries, the pure debounce.
# ===========================================================================

def test_ed_t11_status_line(tmp_path):
    _require_qt()
    from sieve_tray_gui import EditorPage
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "ja.md").write_bytes("こんにちは".encode())
    (vault / "en.md").write_bytes(b"hello world")
    (vault / "empty.md").write_bytes(b"")
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    _inject_index(page, vault)
    widget = _open(page, "ja.md")
    page._refresh_status()
    # 2.24.0: the numbers ride the label, the two words ride their own
    # choosers beside it
    assert page.status_label.text() == \
        "5文字 ｜ 1行 ｜ 15 B ｜ 約8トークン（目安）"
    assert page.enc_button.text() == "UTF-8"
    assert page.newline_button.text() == "改行なし"
    widget = _open(page, "en.md")
    page._refresh_status()
    assert page.status_label.text() == \
        "11文字 ｜ 1行 ｜ 11 B ｜ 約3トークン（目安）"
    widget = _open(page, "empty.md")
    page._refresh_status()
    assert page.status_label.text().startswith(
        "0文字 ｜ 0行 ｜ 0 B ｜ 約0トークン（目安）")
    # -- the selection wins, with the [選択中] prefix
    widget = _open(page, "ja.md")
    cursor = widget.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(2, cursor.MoveMode.KeepAnchor)
    widget.setTextCursor(cursor)
    page._refresh_status()
    assert page.status_label.text() == \
        "[選択中] 2文字 ｜ 1行 ｜ 6 B ｜ 約3トークン（目安）"
    assert page.enc_button.text() == "UTF-8"
    assert page.newline_button.text() == "改行なし"
    # -- the unencodable size turns into the one-line report
    parts = editor.status_parts("あ\U0001f600", "cp932", False, "lf")
    assert parts["bytes"] is None
    # -- the unit boundaries (the ED-T11 pins)
    assert editor.size_label(1023) == "1023 B"
    assert editor.size_label(1024) == "1.0 KB"
    assert editor.size_label(1024 * 1024 - 1) == "1024.0 KB"
    assert editor.size_label(1024 * 1024) == "1.0 MB"
    assert editor.thousands(1240) == "1,240"
    # -- the debounce is a pure judgment
    assert editor.debounce_due(1000, 500, 250) is True
    assert editor.debounce_due(1000, 800, 250) is False
    assert editor.debounce_due(1050, 800, 250) is True
    assert editor.debounce_due(1000, 900, 250) is False


# ===========================================================================
# ED-T12 - the color coding: the five kinds from the engine's block
# tree, a pure function of the body; the cutoff above the limit with
# its notice; the typing never recomputes the spans (the debounce does).
# ===========================================================================

def test_ed_t12_highlight(tmp_path):
    _require_qt()
    from sieve_tray_gui import EditorPage, _EditorHighlighter
    vault = tmp_path / "vault"
    vault.mkdir()
    body = ("---\ntags: [a]\n---\n"           # frontmatter 1-3
            "# Big\n"                          # heading 4
            "\n"
            "- one\n- two\n"                   # list 6-7
            "\n"
            "> quoted\n"                       # quote 9
            "\n"
            "```py\ncode()\n```\n")            # code 11-13
    (vault / "x.md").write_bytes(body.encode())
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    _inject_index(page, vault)
    widget = _open(page, "x.md")
    hl = widget.highlighter
    assert isinstance(hl, _EditorHighlighter)
    # the spans are the engine's own block lines, five kinds only
    spans = editor.highlight_spans(body)
    kinds = {k for _s, _e, k in spans}
    assert kinds == {"frontmatter", "heading", "list_item", "quote", "code"}
    assert hl.kind_of_line(1) == "frontmatter"
    assert hl.kind_of_line(4) == "heading"
    assert hl.kind_of_line(6) == "list_item"
    assert hl.kind_of_line(9) == "quote"
    assert hl.kind_of_line(11) == "code"
    assert hl.kind_of_line(5) is None
    # the same body colors the same way (a pure function of the body)
    assert editor.highlight_spans(body) == spans
    # -- the cutoff: a note above the limit loses the coloring with the
    # one-line notice
    big = "x" * (editor.EDITOR_HIGHLIGHT_LIMIT + 1)
    widget.setPlainText(big)
    page._refresh_highlight(widget)
    assert widget.highlighter.kind_of_line(1) is None
    assert page.highlight_notice.text() == page._("editor_highlight_off")
    # -- the structure: the typing handler never recomputes the spans;
    # the debounced refresh does
    changed_src = inspect.getsource(EditorPage._on_editor_text_changed)
    timeout_src = inspect.getsource(EditorPage._on_status_timeout)
    assert "highlight_spans" not in changed_src
    assert "_refresh_highlight" in timeout_src
    # -- a 50k-character note keeps the typing at milliseconds (the
    # structure check, not a time pin: one insert must not walk the
    # whole document through the highlighter)
    (vault / "big.md").write_bytes(("行です。\n" * 13000).encode())
    widget = _open(page, "big.md")
    assert len(widget.toPlainText()) >= 50000
    widget.moveCursor(widget.textCursor().MoveOperation.End)
    widget.textCursor().insertText("あ")
    assert widget.toPlainText().endswith("\nあ")


# ===========================================================================
# ED-T13 - the worker structure and the OS-standard shortcuts that
# live on this page only.
# ===========================================================================

def test_ed_t13_worker_and_shortcuts(tmp_path):
    _require_qt()
    from sieve_tray_gui import EditorIndexWorker, EditorPage
    # -- the index rides a QThread (the structure pin)
    src = inspect.getsource(EditorPage._start_index_worker)
    assert "QThread(self)" in src and "moveToThread" in src
    assert inspect.getsource(EditorPage.rebuild_index).count(
        "EditorIndexWorker") == 1
    # the worker builds with the engine's own function and emits back
    vault = tmp_path / "v"
    vault.mkdir()
    (vault / "x.md").write_bytes(b"# x\n")
    worker = EditorIndexWorker(vault, "build")
    holder = {}
    worker.finished.connect(lambda payload: holder.update(result=payload))
    worker.run()
    assert holder["result"][0] == "build"
    assert hasattr(holder["result"][1], "note_paths")
    # -- the shortcuts are the OS standards, alive on this page only
    page = _make_page(tmp_path)
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QKeySequence
    assert page._act_save.shortcut() == QKeySequence.Save
    assert page._act_save_as.shortcut() == QKeySequence.SaveAs
    assert page._act_undo.shortcut() == QKeySequence.Undo
    assert page._act_redo.shortcut() == QKeySequence.Redo
    assert page._act_find.shortcut() == QKeySequence.Find
    assert page._act_new.shortcut() == QKeySequence.New
    for act in (page._act_save, page._act_undo, page._act_find,
                page._act_new, page._act_save_as, page._act_redo):
        assert act.shortcutContext() == \
            Qt.ShortcutContext.WidgetWithChildrenShortcut, act.text()


# ===========================================================================
# ED-T14 - the writes ride the engine only: the editor modules carry no
# write-mode open, no os.replace, no shutil; the observation-only
# operations leave every vault byte unchanged.
# ===========================================================================

def test_ed_t14_writes_through_the_engine(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_tray_gui as gui
    app = QApplication.instance() or QApplication([])
    # -- the structure: the editor layer's own sources never write
    editor_src = (REPO_ROOT / "sieve_tray_editor.py").read_text(
        encoding="utf-8")
    assert 'open(' not in editor_src
    assert 'os.replace' not in editor_src
    assert 'shutil' not in editor_src
    assert 'write_text' not in editor_src
    assert 'write_bytes' not in editor_src
    for cls in (gui.EditorPage, gui.EditorIndexWorker, gui._NoteEditor,
                gui._EditorHighlighter, gui._RecoveryDialog,
                gui._NewNoteDialog):
        src = inspect.getsource(cls)
        assert "shutil" not in src, cls.__name__
        assert "os.replace" not in src, cls.__name__
        assert '.write_text(' not in src, cls.__name__
        assert '.write_bytes(' not in src, cls.__name__
        assert 'open("' not in src and "open('" not in src, cls.__name__
    # -- the observation-only run: the vault's hashes hold
    vault = _fixture_vault(tmp_path)
    page = gui.EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    _inject_index(page, vault)

    def vault_hashes():
        out = {}
        for p in sorted(vault.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(vault))] = \
                    hashlib.sha256(p.read_bytes()).hexdigest()
        return out
    before = vault_hashes()
    page.open_note_relpath("d.md")
    page.open_note_relpath("a/x.md")
    page.open_note_relpath("a.md")
    page.search_edit.setText("x")     # the filter narrows the view only
    page.search_edit.setText("")
    page._fill_side_panel(page._current_editor())
    page.tabs.setCurrentIndex(0)
    app.processEvents()
    assert vault_hashes() == before


# ===========================================================================
# ED-T15 - the release surface: the version, the floor measured on the
# installed wheel, the CHANGELOG, the registry, the public-text watch.
# ===========================================================================

def test_ed_t15_release_surface():
    import sieve_tray
    # -- the version reads from the module (single-sourced)
    assert sieve_tray.__version__ == "2.44.0"
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"sieve-notes>=0.34.0"' in pyproject
    assert 'version = { attr = "sieve_tray.__version__" }' in pyproject
    # -- the floor is the published 0.7.1, read as a floor: the
    # installed wheel moves with the engine's own releases (0.8.0
    # shipped while this branch was in review) and the page pins the
    # API surface below, not the wheel's number
    release = []
    for piece in sieve_notes.__version__.split("."):
        if not piece.isdigit():
            break
        release.append(int(piece))
    assert tuple(release) >= (0, 7, 1), sieve_notes.__version__
    for name in ("open_note", "save_note", "save_note_as", "create_note",
                 "write_recovery", "list_recovery", "discard_recovery",
                 "should_write_recovery", "build_vault_index",
                 "text_metrics", "estimate_tokens", "block_tree"):
        assert hasattr(sieve_notes, name), name
    for name in ("note_paths", "attachment_paths", "backlinks",
                 "resolve_note", "update_note", "rebuild"):
        assert hasattr(sieve_notes.VaultIndex, name), name
    # -- the CHANGELOG and the registry
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith("# Changelog\n\n## [2.44.0] - 2026-12-25")
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "Sieve Tray 2.44.0" in registry
    assert "38 行（ページ 32 + 見出し 6）" in registry
    assert (REPO_ROOT / "docs" / "editor-page.md").is_file()
    # -- the bundled sample and the templates travel with the tree
    for name in ("はじめに.md", "使い方.md", "用語.md", "日記/2026-12-05.md"):
        assert (REPO_ROOT / "samples" / "notes_sample" / name).is_file()
    assert len(list((REPO_ROOT / "samples" / "note_templates")
                    .glob("*.md"))) == 16
    # -- the release build bundles both folders (Windows and macOS
    # alike; the 2.8.0 device report had them missing)
    release = (REPO_ROOT / ".github" / "workflows" / "release.yml").read_text(
        encoding="utf-8")
    for sep in (";", ":"):
        for name in ("samples/note_templates", "samples/notes_sample"):
            assert f'--add-data "{name}{sep}{name}"' in release, (name, sep)
    # -- the public-text watch passes on the whole tree
    import subprocess
    import sys
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ===========================================================================
# ED-T16 - the new-note flow rides the real worker: after the real build
# has come and gone (the thread's shell deleted), the creation still
# opens its tab, joins the tree and leaves the file on disk, twice in a
# row.  This is the v2.8.1 device report: the file was written, nothing
# else happened, no line was shown.
# ===========================================================================

def _tree_texts(page):
    """The visible texts of the whole tree, folders included."""
    out, stack = [], [page.tree.topLevelItem(i)
                      for i in range(page.tree.topLevelItemCount())]
    while stack:
        it = stack.pop(0)
        out.append(it.text(0))
        stack.extend(it.child(i) for i in range(it.childCount()))
    return out


def _shell_gone(page):
    """True once the current thread reference is a deleted shell (the
    deleteLater has landed): touching it raises RuntimeError."""
    t = page._thread
    if t is None:
        return False
    try:
        t.isRunning()
        return False
    except RuntimeError:
        return True


def test_ed_t16_new_note_opens_after_the_real_build(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from sieve_tray_gui import EditorPage
    app = QApplication.instance() or QApplication([])
    vault = _fixture_vault(tmp_path)
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    page._set_vault(vault)          # the real build worker starts here
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    # the real app's loop has processed the delete long before the user
    # acts; the creation's guard reads exactly this state
    assert _pump(lambda: _shell_gone(page))
    page._prompt_new_note = lambda: {"name": "追加上",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    editor_widget = page._current_editor()
    assert editor_widget is not None
    assert editor_widget.relpath == "追加上.md"
    assert (vault / "追加上.md").is_file()
    # the tree joins through the rebuild the creation started
    assert _pump(lambda: "追加上.md" in _tree_texts(page))
    assert _pump(lambda: _shell_gone(page))
    # the second creation reads the second deleted shell
    page._prompt_new_note = lambda: {"name": "追加上2",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    editor_widget = page._current_editor()
    assert editor_widget is not None
    assert editor_widget.relpath == "追加上2.md"
    assert (vault / "追加上2.md").is_file()
    assert _pump(lambda: "追加上2.md" in _tree_texts(page))
    # the created notes are real notes in the index, not attachments
    assert "追加上.md" in page._index.note_paths()
    assert "追加上2.md" in page._index.note_paths()
    # the last rebuild's thread must be a deleted shell before the
    # teardown reclaims the page (the same reap the notes tests do)
    assert _pump(lambda: _shell_gone(page))


# ===========================================================================
# ED-T17 - the shutdown and the direct rebuild survive the deleted
# shell: after the real build has come and gone, the window-close path
# and a rebuild start raise nothing.
# ===========================================================================

def test_ed_t17_shutdown_and_rebuild_after_the_deleted_shell(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from sieve_tray_gui import EditorPage
    app = QApplication.instance() or QApplication([])
    vault = _fixture_vault(tmp_path)
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    page._set_vault(vault)
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    assert _pump(lambda: _shell_gone(page))
    page.shutdown_thread()          # the window-close path; must not raise
    page.rebuild_index()            # a start on the deleted shell
    def settled():
        t = page._thread
        try:
            return t is None or not t.isRunning()
        except RuntimeError:
            return True
    assert _pump(settled)
    assert page.tree.topLevelItemCount() > 0
    assert page._index is not None
    assert len(page._index.note_paths()) == 9
    # the rebuild's thread must be a deleted shell before the teardown
    # reclaims the page
    assert _pump(lambda: _shell_gone(page))
