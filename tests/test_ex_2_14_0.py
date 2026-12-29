"""The 2.14.0 tests (AT-T01 .. AT-T05): the attachments page.

The model layer runs without Qt against the installed engine (the
0.12.0 floor) and pins the request's acceptance values on a vault
built to the acceptance composition (the example vault's note set, the
commission's index.md and the five attachments).  The page tests ride
the real inputs like the rest of the suite: QTest mouse clicks for the
buttons, the queued signal deliveries pumped with the bounded no-clock
pump.  The distribution smoke (AT-T05) builds the wheel, installs it
into a fresh venv in a fresh folder and reads the new page out of the
installed tree.

The measured engine values (the published PyPI 0.12.0, the acceptance
composition): 5 attachments, 3 referenced, 2 unreferenced, 506 bytes,
1 duplicate group of 2 files.  The comment reference
(![[docs/spec.pdf]] inside %% .. %%) counts as a reference on the
published 0.12.0 - measured; the same holds on the published 0.13.0 -
so docs/spec.pdf answers referenced_by 1 / referenced.  The report
table carries the measured row; the tests pin the measured values.
"""

import json
import os
import subprocess
import sys
import venv as venv_mod
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_attachments as attachments_model
from test_notes_page_gui import _pump
from test_pk_2_11_0 import _stage_smoke_modules
from test_rn_2_12_0 import (_click, _commit_ime, _editor_window, _pairs,
                            _require_qt, _table_cells, _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the acceptance vault: the example note set with the commission's
# index.md and the five attachments (the example vault's own figures
# ride their own bytes here; the sha256 values stay composition-bound,
# the counts and the states are the engine's own answers)
INDEX_MD = ("# 索引\n"
            "- [[daily/2026-11-28|きょうの記録]]\n"
            "- ![[figures/diagram.png]]\n"
            "- ![[figures/report.pdf#page=3]]\n"
            "%%\n"
            "![[docs/spec.pdf]]\n"
            "%%\n")
DAILY_MD = ("---\n"
            "date: 2026-11-28\n"
            "tags:\n"
            "- plan\n"
            "---\n"
            "# きょう\n\n"
            "本文です。[[index]] への自己リンク。\n")
PLAN_MD = ("# 企画\n\n## 進め方\n\nまず索引 [[index]] を読む。\n")
SPEC_PDF = b"%PDF-1.4 " + b"a" * 7 + b"\n"          # 17 bytes
DIAGRAM_PNG = (b"\x89PNG\r\n\x1a\n" + b"a" * 19)    # 27 bytes
REPORT_PDF = (b"%PDF-1.6 report" + b"b" * 17)       # 32 bytes
BAK_FILLER = ("index backup copy: the same heading lines as the note it "
              "backs up, used only as a deterministic 403-byte attachment "
              "with no reference from any note.\n")
INDEX_BAK = (BAK_FILLER.encode("utf-8")
             + b"x" * (403 - len(BAK_FILLER.encode("utf-8"))))


def _write_acceptance_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    files = {
        "index.md": INDEX_MD,
        "daily/2026-11-28.md": DAILY_MD,
        "ideas/plan.md": PLAN_MD,
    }
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data.encode("utf-8"))
    for rel, data in (("docs/spec.pdf", SPEC_PDF),
                      ("figures/diagram.png", DIAGRAM_PNG),
                      ("figures/report.pdf", REPORT_PDF),
                      ("figures/unused.png", DIAGRAM_PNG),
                      ("index.bak", INDEX_BAK)):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return root


def _vault_stats(root: Path):
    """The (count, {rel: (size, mtime_ns, sha256)}) snapshot of the
    vault - the invariance check's surface (the contents, the stamps
    and the number)."""
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            import hashlib
            st = p.stat()
            out[p.relative_to(root).as_posix()] = (
                st.st_size, st.st_mtime_ns,
                hashlib.sha256(p.read_bytes()).hexdigest())
    return (len(out), out)


def _attachments_window(tmp_path, lang="ja"):
    """The main window with the attachments page selected."""
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang=lang)
    win._select_page("attachments")
    return win


def _observe(app, page, vault):
    """The real click on 観測, then the bounded pump until the run
    button comes back (the run's own end signal)."""
    page.attachments_vault_edit.setText(str(vault))
    _click(app, page.attachments_run_button)
    assert _pump(lambda: page.attachments_run_button.isEnabled()
                 and not page.attachments_progress.isVisible())


def _filter_view(page, index):
    """One filter choice, and the visible paths as they stand."""
    page.attachments_filter_combo.setCurrentIndex(index)
    return [page.attachments_table.item(r, 0).text()
            for r in range(page.attachments_table.rowCount())]


# ---------------------------------------------------------------------------
# AT-T01: the model layer against the engine's own values (no Qt) - the
# acceptance composition's totals, rows, duplicates, the display-only
# filter, the duplicate lookup, the save bytes, and the guidance tables
# pinned against the engine's measured returns.
# ---------------------------------------------------------------------------

def test_ex_t01_attachments_model(tmp_path):
    vault = _write_acceptance_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # the engine's own return: the measured acceptance values
    result = sieve_notes.attachments_vault(vault)
    assert result.get("error") is None
    assert result["totals"] == {
        "attachments": 5, "referenced": 3, "unreferenced": 2,
        "bytes": 506, "duplicate_groups": 1, "duplicate_files": 2}
    rows = result["attachments"]
    assert [r["path"] for r in rows] == [
        "docs/spec.pdf", "figures/diagram.png", "figures/report.pdf",
        "figures/unused.png", "index.bak"]
    by_path = {r["path"]: r for r in rows}
    assert by_path["docs/spec.pdf"]["referenced_by"] == 1
    assert by_path["docs/spec.pdf"]["state"] == "referenced"
    assert by_path["figures/diagram.png"]["referenced_by"] == 1
    assert by_path["figures/report.pdf"]["referenced_by"] == 1
    assert by_path["figures/unused.png"]["referenced_by"] == 0
    assert by_path["figures/unused.png"]["state"] == "unreferenced"
    assert by_path["index.bak"]["referenced_by"] == 0
    # the duplicate group: the engine's own pair, in its own order
    assert result["duplicates"] == [["figures/diagram.png",
                                     "figures/unused.png"]]
    assert by_path["figures/diagram.png"]["sha256"] == \
        by_path["figures/unused.png"]["sha256"]
    assert len(by_path["figures/diagram.png"]["sha256"]) == 64

    # the summary rows: the engine's own totals, verbatim values
    srows = attachments_model.summary_rows(result)
    assert [k for k, _v in srows] == [
        "attachments_total", "attachments_used", "attachments_unused",
        "attachments_bytes", "attachments_dup_groups",
        "attachments_dup_files"]
    assert [v for _k, v in srows] == [5, 3, 2, 506, 1, 2]

    # the list rows: the engine's own dicts, verbatim (the NO-T09
    # rule: the layer reshapes, it never recomputes)
    lrows = attachments_model.attachment_rows(result)
    assert lrows == result["attachments"]
    assert attachments_model.row_state(lrows[0]) == "referenced"

    # the display-only filter: the four views, the engine's own order
    # kept, the engine never re-run inside the filter
    assert attachments_model.filter_rows(lrows, "all") == lrows
    assert [r["path"] for r in
            attachments_model.filter_rows(lrows, "unreferenced")] == \
        ["figures/unused.png", "index.bak"]
    assert [r["path"] for r in
            attachments_model.filter_rows(lrows, "referenced")] == \
        ["docs/spec.pdf", "figures/diagram.png", "figures/report.pdf"]
    dup = attachments_model.filter_rows(lrows, "duplicates",
                                        result["duplicates"])
    assert [r["path"] for r in dup] == ["figures/diagram.png",
                                        "figures/unused.png"]
    # the duplicate lookup: the group verbatim, None outside a group
    assert attachments_model.duplicate_group(
        result, "figures/unused.png") == \
        ["figures/diagram.png", "figures/unused.png"]
    assert attachments_model.duplicate_group(
        result, "figures/diagram.png") == \
        ["figures/diagram.png", "figures/unused.png"]
    assert attachments_model.duplicate_group(result, "index.bak") is None

    # the save bytes: one JSON text, LF only, the engine's own return
    # value - no note body rides it
    raw = attachments_model.result_to_bytes(result)
    assert b"\r" not in raw
    data = json.loads(raw.decode("utf-8"))
    assert data["totals"] == result["totals"]
    assert data["attachments"] == result["attachments"]
    text = raw.decode("utf-8")
    for body_word in ("きょうの記録", "本文です", "まず索引"):
        assert body_word not in text

    # the guidance table: the words the engine answers with, and the
    # one mapping table complete in both languages
    assert attachments_model.error_words() == ("input_not_found",
                                               "not_a_directory")
    missing = sieve_notes.attachments_vault(tmp_path / "no-such-folder")
    assert missing["error"] == "input_not_found"
    a_file = sieve_notes.attachments_vault(vault / "index.md")
    assert a_file["error"] == "not_a_directory"
    from sieve_tray_i18n import tr
    for word in attachments_model.error_words():
        key = attachments_model.error_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)

    # the observation never touches the vault
    assert _vault_hashes(vault) == before


def test_ex_t01b_empty_vault_model(tmp_path):
    """The empty vault: the engine's own zeros, the layer keeps them
    verbatim."""
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "のみ.md").write_text("# のみ\n本文。\n", encoding="utf-8")
    result = sieve_notes.attachments_vault(empty)
    assert result.get("error") is None
    assert result["totals"] == {
        "attachments": 0, "referenced": 0, "unreferenced": 0,
        "bytes": 0, "duplicate_groups": 0, "duplicate_files": 0}
    assert result["attachments"] == []
    assert result["duplicates"] == []
    assert attachments_model.summary_rows(result) == [
        ("attachments_total", 0), ("attachments_used", 0),
        ("attachments_unused", 0), ("attachments_bytes", 0),
        ("attachments_dup_groups", 0), ("attachments_dup_files", 0)]
    assert attachments_model.attachment_rows(result) == []


# ---------------------------------------------------------------------------
# AT-T02: the page - one 観測 click fills the two tables with the
# engine's own values, the filter reshapes the list without running the
# engine again, the duplicate row lights its companions, the path copy
# lands on the clipboard, the hash cell copies on its double click, and
# no delete or move control exists anywhere on the page.
# ---------------------------------------------------------------------------

def test_ex_t02_attachments_page(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_acceptance_vault(tmp_path / "vault")
    win = _attachments_window(tmp_path)
    page = win.attachments_page
    try:
        # the pre-run page: the row actions stay off
        assert page.attachments_copy_button.isEnabled() is False
        assert page.attachments_show_folder_button.isEnabled() is False
        assert page.attachments_save_button.isEnabled() is False
        assert page.attachments_filter_combo.isEnabled() is False

        # the observation: a real click fills the two tables with the
        # engine's own values
        _observe(app, page, vault)
        rows = _pairs(page.attachments_summary_table)
        assert rows[0] == (tr("ja", "attachments_total"), "5")
        assert rows[1] == (tr("ja", "attachments_used"), "3")
        assert rows[2] == (tr("ja", "attachments_unused"), "2")
        assert rows[3] == (tr("ja", "attachments_bytes"), "506")
        assert rows[4] == (tr("ja", "attachments_dup_groups"), "1")
        assert rows[5] == (tr("ja", "attachments_dup_files"), "2")
        cells = _table_cells(page.attachments_table)
        assert len(cells) == 5
        assert [c[0] for c in cells] == [
            "docs/spec.pdf", "figures/diagram.png", "figures/report.pdf",
            "figures/unused.png", "index.bak"]
        assert cells[0][2] == "1" and cells[0][3] == "referenced"
        assert cells[3][2] == "0" and cells[3][3] == "unreferenced"
        assert len(cells[0][4]) == 64  # the full sha256
        assert page.attachments_filter_combo.isEnabled()
        assert page.attachments_save_button.isEnabled()

        # no note body on the screen
        for row in cells:
            for value in row:
                assert "きょうの記録" not in value
                assert "本文です" not in value

        # the filter: the display-only choice - the engine never runs
        # again (the real worker's run is replaced with a recorder)
        runs = []
        monkeypatch.setattr(
            gui.AttachmentsWorker, "run",
            lambda self: runs.append("run"), raising=True)
        page.attachments_filter_combo.setCurrentIndex(1)  # unused
        assert page.attachments_table.rowCount() == 2
        assert page.attachments_table.item(0, 0).text() == \
            "figures/unused.png"
        page.attachments_filter_combo.setCurrentIndex(2)  # in use
        assert page.attachments_table.rowCount() == 3
        page.attachments_filter_combo.setCurrentIndex(3)  # duplicates
        assert page.attachments_table.rowCount() == 2
        page.attachments_filter_combo.setCurrentIndex(0)  # all
        assert page.attachments_table.rowCount() == 5
        assert runs == []  # the filter never re-runs the engine
        monkeypatch.undo()

        # the duplicate row lights its companions up
        page.attachments_table.selectRow(1)  # figures/diagram.png
        bg = "#fff5f5"
        lit = []
        for r in range(page.attachments_table.rowCount()):
            if page.attachments_table.item(r, 0).background().color() \
                    .name() == bg:
                lit.append(page.attachments_table.item(r, 0).text())
        assert lit == ["figures/diagram.png", "figures/unused.png"]
        # a row outside a group leaves nothing lit
        page.attachments_table.selectRow(4)  # index.bak
        lit = []
        for r in range(page.attachments_table.rowCount()):
            if page.attachments_table.item(r, 0).background().color() \
                    .name() == bg:
                lit.append(page.attachments_table.item(r, 0).text())
        assert lit == []

        # the path copy: the clipboard rides the click only, the
        # vault-relative path as it is
        from PySide6.QtGui import QGuiApplication
        page.attachments_table.selectRow(0)
        clipboard = QGuiApplication.clipboard()
        clipboard.setText("before")
        _click(app, page.attachments_copy_button)
        assert clipboard.text() == "docs/spec.pdf"

        # the reveal: the open fires on its own click only (the call
        # is replaced in the test), with the row's own folder
        opened = []
        monkeypatch.setattr(page, "show_folder",
                            lambda: opened.append("folder"))
        _click(app, page.attachments_show_folder_button)
        assert opened == ["folder"]

        # the hash cell: the double click copies the full sha256, the
        # hash column only
        from PySide6.QtCore import Qt
        sha_cell = page.attachments_table.item(0, 4)
        full = sha_cell.data(Qt.ItemDataRole.UserRole)
        assert full and len(full) == 64
        clipboard.setText("before")
        page._on_hash_double_click(sha_cell)
        assert clipboard.text() == full
        clipboard.setText("before")
        page._on_hash_double_click(page.attachments_table.item(0, 0))
        assert clipboard.text() == "before"  # not the hash column

        # the save: the dialog is stubbed, the bytes are the engine's
        # own return value, LF only, no note body
        from PySide6.QtWidgets import QFileDialog
        out = tmp_path / "result.json"
        monkeypatch.setattr(
            QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out), "")))
        _click(app, page.attachments_save_button)
        raw = out.read_bytes()
        assert b"\r" not in raw
        data = json.loads(raw.decode("utf-8"))
        assert data["totals"]["attachments"] == 5
        assert "本文です" not in raw.decode("utf-8")

        # the page is a look only: no delete, no move, no merge
        # control exists (the names the page would carry, it does not)
        for absent in ("delete", "remove", "move", "merge"):
            assert not hasattr(page, "attachments_" + absent + "_button")
        assert page.attachments_table.columnCount() == 5
    finally:
        win.close()


# ---------------------------------------------------------------------------
# AT-T03: the entry from the editor - the button only moves the page
# and fills the input (the observation runs on its own click there);
# the observation leaves the vault byte for byte, mtime for mtime; and
# the refusals ride the guidance table with the tables emptied.
# ---------------------------------------------------------------------------

def test_ex_t03_entry_invariance_refusals(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_acceptance_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.attachments_page
    editor = win.editor_page
    try:
        # the editor's entry: the button joins with the vault on
        count, before = _vault_stats(vault)
        assert editor.attachments_button.isEnabled() is False
        editor._set_vault(Path(vault))
        assert editor.attachments_button.isEnabled()
        editor.attachments_button.click()
        assert win.pages.currentWidget() is page
        assert page.attachments_vault_edit.text() == str(vault)
        # the observation rides its own click: the run button sits
        # idle, the progress stays hidden, the tables stay empty
        assert page.attachments_run_button.isEnabled()
        assert not page.attachments_progress.isVisible()
        assert page.attachments_summary_table.rowCount() == 0
        assert page.attachments_table.rowCount() == 0

        # the real click observes; the vault is byte for byte the same
        _observe(app, page, vault)
        assert page.attachments_summary_table.rowCount() == 6
        assert page.attachments_table.rowCount() == 5
        count_after, after = _vault_stats(vault)
        assert (count_after, after) == (count, before)

        # the refusals ride the guidance table, the tables emptied
        page.attachments_vault_edit.setText(str(tmp_path / "gone"))
        _click(app, page.attachments_run_button)
        assert _pump(lambda: page.attachments_run_button.isEnabled())
        assert page.attachments_status_label.text() == \
            tr("ja", "attachments_error_input_not_found")
        assert page.attachments_summary_table.rowCount() == 0
        assert page.attachments_table.rowCount() == 0
        page.attachments_vault_edit.setText(str(vault / "index.md"))
        _click(app, page.attachments_run_button)
        assert _pump(lambda: page.attachments_run_button.isEnabled())
        assert page.attachments_status_label.text() == \
            tr("ja", "attachments_error_not_a_directory")

        # the empty vault: not an error, the tables stay empty and one
        # line says so
        empty = tmp_path / "empty"
        empty.mkdir()
        (empty / "のみ.md").write_text("# のみ\n本文。\n", encoding="utf-8")
        page.attachments_vault_edit.setText(str(empty))
        _click(app, page.attachments_run_button)
        assert _pump(lambda: page.attachments_run_button.isEnabled())
        assert page.attachments_status_label.text() == \
            tr("ja", "attachments_empty")
        assert page.attachments_summary_table.rowCount() == 6
        assert page.attachments_table.rowCount() == 0
        assert page.attachments_save_button.isEnabled() is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# AT-T04: the registration and the wording - PAGE_DEFS carries the
# attachments page in the notes group after the export page, the
# registry document agrees, the i18n keys are complete in both
# languages, and the public-text watch passes on the whole tree.
# ---------------------------------------------------------------------------

def test_ex_t04_registration_i18n_public_text():
    import sieve_tray_gui as gui
    from sieve_tray_i18n import STRINGS, tr
    keys = [d["key"] for d in gui.PAGE_DEFS]
    # the attachments page rides in the notes group, after the export
    assert keys.index("attachments") == keys.index("export_site") + 2
    assert keys.index("scratch") == keys.index("attachments") + 1
    assert keys.index("grp_records") == keys.index("scratch") + 1
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "attachments")
    assert d["folder_input"] is True
    assert d["folder_delivers"] is True
    assert d["file_exts"] == frozenset({".md"})
    assert d["file_delivers"] is False

    # the drop delivery fills the page's own folder field
    win_field = gui.MainWindow._FOLDER_INPUT_FIELDS.get("attachments")
    assert win_field == "attachments_vault_edit"

    # the start card carries the page after the export page
    cards = dict(gui.START_CARDS)
    note_card = cards["start_card_notes"]
    assert note_card.index("attachments") == \
        note_card.index("export_site") + 2

    # the i18n keys: both languages carry the same set, the page's
    # name and tooltip exist, and every key the page asks for exists
    en, ja = set(STRINGS["en"]), set(STRINGS["ja"])
    assert en == ja
    page_keys = [k for k in en if k.startswith("attachments_")]
    assert "attachments_tab" in en and "attachments_tip" in en
    for lang in ("en", "ja"):
        for key in page_keys:
            assert tr(lang, key) != key, (lang, key)
        assert tr(lang, "editor_attachments_button") != \
            "editor_attachments_button"
        assert tr(lang, "editor_attachments_tooltip") != \
            "editor_attachments_tooltip"

    # the registry document agrees with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md") \
        .read_text(encoding="utf-8")
    assert "Sieve Tray 2.53.0" in registry
    assert "40 行（ページ 33 + 見出し 7）" in registry
    assert "`attachments` は `grp_notes` の見出しの下、\n`export_site` の後" \
        in registry

    # the page document exists and the READMEs name the feature
    assert (REPO_ROOT / "docs" / "attachments-page.md").exists()
    for name in ("README.md", "README.ja.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "attachments-page.md" in text

    # the public-text watch passes on the whole tree
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# AT-T05: the distribution smoke - the wheel installs into a fresh
# venv in a fresh folder and the new page rides the installed tree.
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
       "attachments_row": "attachments" in keys,
       "attachments_page": hasattr(win, "attachments_page"),
       "attachments_table": hasattr(win.attachments_page,
                                    "attachments_table"),
       "attachments_summary": hasattr(win.attachments_page,
                                      "attachments_summary_table"),
       "editor_entry": hasattr(win.editor_page, "attachments_button")}
win.close()
print(json.dumps(out))
"""


def test_ex_t05_wheel_new_screens(tmp_path):
    _require_qt()
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(tmp_path))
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
    assert out["rows"] == 40
    assert out["attachments_row"] is True
    assert out["attachments_page"] is True
    assert out["attachments_table"] is True
    assert out["attachments_summary"] is True
    assert out["editor_entry"] is True
