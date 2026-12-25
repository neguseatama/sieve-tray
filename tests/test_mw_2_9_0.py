"""The 2.9.0 tests (MW-T01 .. MW-T09): the everyday-notes round.

The round puts one note file one open away, gives the masking
operations their own page, opens the write and browse pages in
standalone windows, and grays the sidebar headings.  The GUI tests
ride the same pump as the editor page (the 10 ms breath, the real
thread's end waited for); no test reads a clock - the folder-size
judgment is the pure counter handed the cap, and the history rows are
compared without their timestamp column.
"""

import shutil

import pytest

import sieve_tray_editor as editor
from sieve_tray_storage import Storage
from test_v1_4_scan import _require_qt
from test_editor_page_gui import _pump, _shell_gone

REPO_ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent


# ===========================================================================
# MW-T01 - the registration table: 27 rows / 21 pages, the mask row
# between crowd and doc, the card order, the drop candidates.
# ===========================================================================

def test_mw_t01_registration_table(tmp_path):
    from sieve_tray_gui import PAGE_DEFS, START_CARDS, drop_candidates
    _require_qt()
    assert len(PAGE_DEFS) == 38
    pages = [d for d in PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in PAGE_DEFS if d["kind"] == "head"]
    assert len(pages) == 32 and len(heads) == 6
    keys = [d["key"] for d in PAGE_DEFS]
    assert keys.index("mask") == keys.index("crowd") + 1
    assert keys[keys.index("mask") + 1] == "doc"
    # the mask def: the folder drop fills the page's own field, the
    # PNG drop enters the image flow
    defs = {d["key"]: d for d in PAGE_DEFS}
    d = defs["mask"]
    assert d["name_key"] == "mask_tab" and d["tip_key"] == "mask_tip"
    assert d["folder_input"] is True and d["folder_delivers"] is True
    assert d["file_exts"] == frozenset({".png"})
    assert d["file_delivers"] is True
    # the card: mask joins between crowd and doc
    assert dict(START_CARDS)["start_card_before_ai"] == \
        ("gate", "crowd", "mask", "doc")
    # the drop candidates: a folder lands in the mask page's field,
    # a PNG enters the image flow, a .md file never matches the mask
    folder = tmp_path / "somefolder"
    folder.mkdir()
    assert ("mask", "input", "all") in drop_candidates([folder])
    png = tmp_path / "picture.png"
    png.write_bytes(b"png")
    assert [c for c in drop_candidates([png]) if c[0] == "mask"] == \
        [("mask", "input", "all")]
    md = tmp_path / "note.md"
    md.write_bytes(b"# n\n")
    assert [c for c in drop_candidates([md]) if c[0] == "mask"] == []


# ===========================================================================
# MW-T02 - the scan row loses the two masking buttons and the mask
# page gains the flows: the same input and the same rules leave the
# same summary message and the same history row as the scan-row flow
# (the 2.8.2 shape, kept as the window method) left.
# ===========================================================================

class _DialogSpy:
    captured = []

    @classmethod
    def information(cls, *args, **kwargs):
        cls.captured.append(("information",
                             args[2] if len(args) > 2 else None))

    @classmethod
    def warning(cls, *args, **kwargs):
        cls.captured.append(("warning",
                             args[2] if len(args) > 2 else None))

    @classmethod
    def critical(cls, *args, **kwargs):
        cls.captured.append(("critical",
                             args[2] if len(args) > 2 else None))


def _mask_input(tmp_path):
    import sieve_tray
    input_dir = tmp_path / "in"
    input_dir.mkdir()
    (input_dir / "a.txt").write_text("hello 090-1234-5678\n",
                                     encoding="utf-8")
    rules = tmp_path / "rules.txt"
    rules.write_text("builtin phone-jp:mosaic\n", encoding="utf-8")
    return input_dir, rules, sieve_tray


def _row_shape(rows):
    """The history rows without the id and the timestamp (the two
    columns that must differ between two runs)."""
    return [{k: v for k, v in row.items()
             if k not in ("id", "timestamp")} for row in rows]


def test_mw_t02_buttons_move_and_outputs_stay(tmp_path, monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_tray_gui as gui
    app = QApplication.instance() or QApplication([])
    input_dir, rules, _st = _mask_input(tmp_path)
    out_a = tmp_path / "out"
    out_b = tmp_path / "out"          # the same output root on purpose
    storage_a = Storage(str(tmp_path / "a.db"))
    storage_b = Storage(str(tmp_path / "b.db"))
    storage_a.set_setting("export_dir", str(out_a))
    storage_b.set_setting("export_dir", str(out_b))
    win = gui.MainWindow(storage=storage_a)
    try:
        win.show()
        # -- the row: no sanitize button on the window, two run
        # buttons on the mask page
        assert not hasattr(win, "sanitize_btn")
        assert not hasattr(win, "sanitize_image_btn")
        assert win.mask_page.isAncestorOf(win.mask_page.mask_run_button)
        assert win.mask_page.isAncestorOf(win.mask_page.mask_image_btn)
        # -- the 2.8.2 shape: the window's folder flow
        win.path_edit.setText(str(input_dir))
        monkeypatch.setattr(gui, "QMessageBox", _DialogSpy)
        _DialogSpy.captured = []
        monkeypatch.setattr(
            gui.QFileDialog, "getOpenFileName",
            staticmethod(lambda *a, **k: (str(rules), "")))
        win.sanitize_folder()
        assert _pump(lambda: storage_a.load_sanitizations())
        message_a = win.summary_label.text()
        rows_a = _row_shape(storage_a.load_sanitizations())
        assert len(rows_a) == 1
        # -- the mask page's flow: same input, same rules
        page = gui.MaskPage("en", storage_b)
        page.set_window(win)
        page.mask_folder_edit.setText(str(input_dir))
        page.mask_rules_edit.setText(str(rules))
        assert page.mask_run_button.isEnabled()
        page.run_folder_masking()
        assert _pump(lambda: storage_b.load_sanitizations()
                     and page.mask_run_button.isEnabled())
        message_b = page.mask_result_label.text()
        rows_b = _row_shape(storage_b.load_sanitizations())
        assert len(rows_b) == 1
        # -- the same message and the same row (the counts and the
        # integrity verdict ride the same engine call)
        assert message_b == message_a
        assert rows_b == rows_a
        assert rows_a[0]["n_files"] == 1 and rows_a[0]["ok_count"] == 1
        assert rows_a[0]["masked_total"] == 1
        assert rows_a[0]["integrity_bad_count"] == 0
        assert _DialogSpy.captured, "the summary dialog never shown"
    finally:
        win.mask_page.shutdown_thread()
        try:
            page.shutdown_thread()
            page.deleteLater()
        except RuntimeError:
            pass
        win.close()


# ===========================================================================
# MW-T03 - the pure folder counter: 7 entries, cap 7 -> (7, False);
# cap 6 -> (6, True).  Files and folders count together.
# ===========================================================================

def test_mw_t03_count_entries_capped(tmp_path):
    d = tmp_path / "seven"
    d.mkdir()
    for i in range(5):
        (d / ("f%d" % i)).write_text("x", encoding="utf-8")
    sub = d / "sub"
    sub.mkdir()
    (sub / "in.md").write_text("x", encoding="utf-8")
    (sub / "in2.md").write_text("x", encoding="utf-8")
    # 5 files + the subfolder + its 2 files = 8 entries: cap 7 stops
    # one short, cap 8 counts everything
    assert editor.count_entries_capped(d, cap=7) == (7, True)
    assert editor.count_entries_capped(d, cap=8) == (8, False)
    # exactly 7 entries: the cap is met, not exceeded
    seven = tmp_path / "exactly"
    seven.mkdir()
    for i in range(6):
        (seven / ("g%d" % i)).write_text("x", encoding="utf-8")
    (seven / "h").mkdir()
    assert editor.count_entries_capped(seven, cap=7) == (7, False)
    assert editor.count_entries_capped(seven, cap=6) == (6, True)
    # the default cap is the constant
    assert editor.FOLDER_ENTRY_CAP == 20000


# ===========================================================================
# MW-T04 - the file lanes.  Write side: a file inside the current
# folder opens as a tab, a file outside switches the folder (the
# confirm; a cancel keeps everything), the same file twice stays one
# tab.  Browse side: the picked file's parent becomes the target.
# ===========================================================================

def test_mw_t04_open_one_file(tmp_path, monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_notes
    import sieve_tray_editor as editor
    from sieve_tray_gui import EditorPage, NotesPage
    app = QApplication.instance() or QApplication([])
    vault = tmp_path / "vault"
    vault.mkdir()
    sieve_notes.write_vault_files(vault, {"a.md": "# a\n",
                                          "b.md": "# b\n"})
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "c.md").write_bytes("# c\n".encode("utf-8"))
    storage = Storage(str(tmp_path / "history.db"))
    page = EditorPage("ja", storage)
    page._recovery_timer.stop()
    page._set_vault(vault)
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    assert _pump(lambda: _shell_gone(page))
    try:
        # -- inside: the tab opens, nothing else moves
        page.open_note_file(str(vault / "a.md"))
        widget = page._current_editor()
        assert widget is not None and widget.relpath == "a.md"
        assert page._vault == vault
        # -- the same file twice: one tab
        page.open_note_file(str(vault / "a.md"))
        assert page.tabs.count() == 1
        # -- outside, declined: nothing changes (the page's ask is
        # replaced directly - no modal exec inside the tested flow)
        page._ask_folder_entries = lambda folder: False
        page.open_note_file(str(outside / "c.md"))
        assert page._vault == vault
        assert page.tabs.count() == 1
        # -- outside, cancelled at the unsaved-tab confirm: the folder
        # and the tab stay (the big-folder ask passes, the tab confirm
        # cancels)
        page._ask_folder_entries = lambda folder: True
        page._close_confirm = lambda: "cancel"
        page._current_editor().setPlainText("# a changed\n")
        page._current_editor().document().setModified(True)
        page.open_note_file(str(outside / "c.md"))
        assert page._vault == vault
        assert page.tabs.count() == 1
        assert page._current_editor().document().isModified()
        # -- outside, accepted: the parent becomes the folder, the tab
        # opens, the tree lists the parent's notes
        page._ask_folder_entries = lambda folder: True
        page._close_confirm = lambda: "discard"
        page.open_note_file(str(outside / "c.md"))
        assert page._vault == outside
        # the build worker replaces the old index; wait for the new
        # vault's own note to arrive in it
        assert _pump(lambda: page._index is not None
                     and "c.md" in page._index.note_paths()
                     and page.tree.topLevelItemCount() > 0)
        assert page._current_editor() is not None
        assert page._current_editor().relpath == "c.md"
        assert page.tabs.count() == 1
        assert sorted(page._index.note_paths()) == ["c.md"]
        assert _pump(lambda: _shell_gone(page))
    finally:
        page.shutdown_thread()
        page.close()

    # -- the browse side: the file's parent becomes the target
    notes = NotesPage("ja")
    try:
        monkeypatch.setattr(
            __import__("sieve_tray_gui", fromlist=["QFileDialog"])
            .QFileDialog, "getOpenFileName",
            staticmethod(lambda *a, **k: (str(vault / "a.md"), "")))
        notes.choose_note_file()
        assert notes.notes_input_edit.text() == str(vault)
    finally:
        notes.deleteLater()


# ===========================================================================
# MW-T05 - the window registry (the pure model): claim / held /
# release / release_owner.
# ===========================================================================

def test_mw_t05_note_window_registry():
    r = editor.NoteWindowRegistry()
    assert r.claim("/a/x.md", "w1") == ("granted", "w1")
    assert r.claim("/a/x.md", "w2") == ("held", "w1")
    # a non-holder's release changes nothing
    assert r.release("/a/x.md", "w2") is False
    assert r.owner_of("/a/x.md") == "w1"
    # the holder's release frees the key
    assert r.release("/a/x.md", "w1") is True
    assert r.claim("/a/x.md", "w2") == ("granted", "w2")
    # release_owner frees everything the owner holds
    r.claim("/a/y.md", "w1")
    r.claim("/a/z.md", "w1")
    assert sorted(r.release_owner("w1")) == ["/a/y.md", "/a/z.md"]
    assert r.owner_of("/a/y.md") is None
    assert r.owner_of("/a/x.md") == "w2"
    # the key normalization: one file, two spellings, one key
    assert editor.NoteWindowRegistry.key_for("/a/x.md") == \
        editor.NoteWindowRegistry.key_for("/a/./x.md")


# ===========================================================================
# MW-T06 - the standalone windows: the write window is exclusive per
# note (the held verdict raises the holding window), the close runs
# the same confirm and a cancel keeps the window (and the app), the
# size rides the per-kind setting, and the browse window opens and
# closes with nothing to confirm.
# ===========================================================================

def _make_main(tmp_path):
    from sieve_tray_gui import MainWindow
    storage = Storage(str(tmp_path / "history.db"))
    win = MainWindow(storage=storage)
    win.show()
    return win, storage


def test_mw_t06_standalone_windows(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_notes
    from sieve_tray_gui import (StandaloneEditorWindow,
                                StandaloneNotesWindow)
    app = QApplication.instance() or QApplication([])
    vault = tmp_path / "vault"
    vault.mkdir()
    sieve_notes.write_vault_files(vault, {"a.md": "# a\n",
                                          "b.md": "# b\n"})
    win, storage = _make_main(tmp_path)
    try:
        win.editor_page._set_vault(vault)
        assert _pump(lambda: win.editor_page._index is not None)
        win.editor_page.open_note_relpath("a.md")
        key = editor.NoteWindowRegistry.key_for(vault / "a.md")
        assert win.note_window_registry.owner_of(key) == "main"
        # -- the standalone write window: the held note redirects
        win._open_editor_window()
        ewin = win._note_windows[-1]
        assert isinstance(ewin, StandaloneEditorWindow)
        assert ewin.windowTitle().endswith(vault.name)
        ewin.page.open_note_relpath("a.md")
        assert ewin.page.tabs.count() == 0
        assert win.note_window_registry.owner_of(key) == "main"
        # -- its own note opens, and the close confirm runs per tab
        ewin.page.open_note_relpath("b.md")
        assert ewin.page.tabs.count() == 1
        assert win.note_window_registry.owner_of(
            editor.NoteWindowRegistry.key_for(vault / "b.md")) == \
            ewin.owner
        ewin.page._current_editor().setPlainText("# b changed\n")
        ewin.page._current_editor().document().setModified(True)
        ewin.page._close_confirm = lambda: "cancel"
        assert ewin.close_with_confirm() is False
        assert ewin.page.tabs.count() == 1, "a cancel keeps the window"
        assert win.note_window_registry.owner_of(
            editor.NoteWindowRegistry.key_for(vault / "b.md")) == \
            ewin.owner
        ewin.page._close_confirm = lambda: "discard"
        assert ewin.close_with_confirm() is True
        assert win.note_window_registry.owner_of(
            editor.NoteWindowRegistry.key_for(vault / "b.md")) is None
        # -- the size rides the per-kind setting
        assert storage.get_setting("editor_window_geometry")
        # -- the main window's close runs the same confirm in the
        # standalone window first, and one cancel keeps the app open
        win._open_editor_window()
        ewin2 = win._note_windows[-1]
        ewin2.page.open_note_relpath("b.md")
        ewin2.page._current_editor().setPlainText("# a changed\n")
        ewin2.page._current_editor().document().setModified(True)
        ewin2.page._close_confirm = lambda: "cancel"
        win.close()
        QApplication.processEvents()
        assert win.isVisible(), "the cancel keeps the app open"
        assert ewin2.page.tabs.count() == 1
        # -- the browse window: nothing to confirm
        win._open_notes_window()
        nwin = win._notes_windows[-1]
        assert isinstance(nwin, StandaloneNotesWindow)
        nwin.page.notes_input_edit.setText(str(vault))
        assert nwin.windowTitle().endswith(vault.name)
        assert nwin.close_with_confirm() is True
        assert storage.get_setting("notes_window_geometry")
        # -- now the close succeeds
        ewin2.page._close_confirm = lambda: "discard"
        assert win.close() is True or not win.isVisible()
    finally:
        for w in list(getattr(win, "_note_windows", [])):
            try:
                w.page._close_confirm = lambda: "discard"
                w.close_with_confirm()
            except RuntimeError:
                pass
        for w in list(getattr(win, "_notes_windows", [])):
            try:
                w.close_with_confirm()
            except RuntimeError:
                pass
        win.editor_page.shutdown_thread()
        win.close()


# ===========================================================================
# MW-T07 - the heading rows: the light gray background (#eceff3), the
# page rows untouched.
# ===========================================================================

def test_mw_t07_heading_rows_background(tmp_path):
    _require_qt()
    from sieve_tray_gui import MainWindow
    win = MainWindow(storage=Storage(str(tmp_path / "history.db")))
    try:
        heads, page_rows = [], []
        for row, (kind, _key) in enumerate(win._sidebar_rows):
            (heads if kind == "head" else page_rows).append(
                win.sidebar.item(row))
        assert len(heads) == 6
        for item in heads:
            assert item.background().color().name() == "#eceff3", \
                item.text()
        for item in page_rows:
            assert item.background().color().name() != "#eceff3", \
                item.text()
    finally:
        win.close()


# ===========================================================================
# MW-T08 - the screenshots: the 20 files, the README references and
# the intro structure (the top carries the feature sentences first).
# ===========================================================================

SHOT_KEYS = ("main-window", "anonymize-tab", "manifest-page", "draw-page",
             "clean-page", "normalize-page", "table-diff-page",
             "editor-page", "notes-page", "mask-page",
             # 2.10.0: the write-notes page with the preview beside it
             "editor-preview",
             # 2.38.0: the purpose sections' result screens
             "gate-result", "office-detail", "docx-mask", "crowd-link",
             "rename-plan", "pdf-page", "help-page",
             # 2.39.0: the version comparison of the two fictional
             # versions
             "compare-versions-page",
             # 2.40.0: the property screens
             "editor-properties", "explore-properties-page",
             "props-plan",
             # 2.41.0: the diagram preview over the fictional
             # diagram note
             "editor-diagram",
             # 2.43.0: the saved searches' tab over the four fictional
             # searches
             "explore-searches-page",
             # 2.44.0: the note tables' tab over the three fictional
             # tables
             "explore-tables-page")


def test_mw_t08_screenshots_and_readme_head():
    import re
    shots = REPO_ROOT / "docs" / "screenshots"
    present = {p.name for p in shots.glob("*.png")}
    expected = {"%s-%s.png" % (key, lang)
                for key in SHOT_KEYS for lang in ("ja", "en")}
    assert present == expected, sorted(present ^ expected)
    refs = set()
    for name in ("README.md", "README.ja.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        found = re.findall(r"docs/screenshots/[A-Za-z0-9._-]+\.png", text)
        assert found, name
        refs |= {found_ref.split("/")[-1] for found_ref in found}
        for rel in found:
            assert (REPO_ROOT / rel).is_file(), rel
    # 2.40.0: the docs pages carry their own screenshot references
    # (the bulk plan rides docs/properties.md, not the READMEs)
    for path in sorted((REPO_ROOT / "docs").glob("*.md")):
        found = re.findall(r"docs/screenshots/[A-Za-z0-9._-]+\.png",
                           path.read_text(encoding="utf-8"))
        refs |= {found_ref.split("/")[-1] for found_ref in found}
    assert refs == expected, sorted(refs ^ expected)
    # the intro structure: the top carries the purpose sentences (the
    # note screens first), no "new in" chain there, and the note
    # purpose section is the README's first section
    for name, intro_word, notes_head, gate_word in (
            ("README.md", "Write and view notes",
             "## ✍️ Write and view notes", "Export for Sharing"),
            ("README.ja.md", "ノートを書く", "## ✍️ ノートを書く・見る",
             "共有前の書き出し")):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        first_section = text.find("\n## ")
        intro = text[:first_section]
        assert intro_word in intro, name
        assert "new in" not in intro, name
        assert notes_head in text, name
        # the notes purpose section sits ahead of the sharing export
        assert text.find(notes_head) < text.find(gate_word), name


# ===========================================================================
# MW-T09 - the public surface: the version pack, the CHANGELOG
# section, the registry wording, the editor-page doc, and the
# public-text watch.
# ===========================================================================

def test_mw_t09_release_surface():
    import sieve_tray
    from tools.check_public_text import scan_repository
    assert sieve_tray.__version__ == "2.44.1"
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"sieve-notes>=0.34.0"' in pyproject
    assert 'version = { attr = "sieve_tray.__version__" }' in pyproject
    for name in ("README.md", "README.ja.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert text.startswith("**") or "# Sieve Tray v2.38.1" in text
        assert "# Sieve Tray v2.44.1" in text, name
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith("# Changelog\n\n## [2.44.1] - 2026-12-26")
    section = changelog.split("## [2.9.0] - 2026-12-07", 1)[1] \
        .split("\n## [", 1)[0]
    items = [ln for ln in section.splitlines() if ln.startswith("- ")]
    assert 3 <= len(items) <= 5, items
    registry = (REPO_ROOT / "docs" / "page-registry.md") \
        .read_text(encoding="utf-8")
    assert "Sieve Tray 2.44.1" in registry
    assert "38 行（ページ 32 + 見出し 6）" in registry
    editor_doc = (REPO_ROOT / "docs" / "editor-page.md") \
        .read_text(encoding="utf-8")
    assert "## ファイルを開く" in editor_doc
    assert "## 別窓で開く" in editor_doc
    # the public-text watch: the repo scan (the checker's own exit
    # rules - zero findings, the baseline exact)
    findings, _noted, mismatches = scan_repository()
    assert findings == [], findings
    assert mismatches == [], mismatches
