"""The 2.20.0 tests: the shared selection parts (the connected
component, the where predicates and the exclude paths) on the export
site lane, the export epub lane and the pack lane.

The pure layer runs without Qt against the installed engine (the
0.25.0 floor) and pins the request's Chapter 5 values: the export
site's pages and manifest digest under each selection, the export
epub's chapters and sha256, the pack's notes and totals, and the two
refusal words (the export lanes' invalid_option and the pack lane's
bad_selection).  The pure layer also pins the input parsers (the
multi-line where and exclude inputs hand the engine the non-empty
stripped lines, an all-empty input hands no argument at all) and the
call_args combinations of every lane (the default hands no extra
argument, each on one carries its own value).  The page tests ride the
real inputs like the rest of the suite: QTest mouse clicks for the
buttons and the checkboxes, the file dialogs stubbed, and the queued
signal deliveries pumped with the bounded no-clock pump.  The
defaults test pins that the site, the book and the materials write
byte-identical output to the direct engine call when no selection part
is on.  The registration, the i18n completeness and the public-text
watch close the suite.
"""

import hashlib
import tempfile
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
import sieve_tray_pack as pack_model
import sieve_tray_selection as selection_model
from test_ex_2_19_0 import _write_va2, _sha256, _set_out_file
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_pk_2_11_0 import _pack_window, _build
from test_rn_2_12_0 import (_click, _click_box, _pairs, _require_qt,
                            _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the Chapter 5 values, pinned on the installed engine
# ---------------------------------------------------------------------------

def test_chapter5_export_vault_selection(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    before = _vault_hashes(vault)

    def run(label, **kwargs):
        out = tmp_path / f"v-{label}"
        return sieve_notes.export_vault(vault, str(out), **kwargs)

    # no args: 4 pages, manifest starts a89e246e6158
    r = run("noargs")
    assert r.get("pages") == 4
    assert r.get("manifest_sha256", "").startswith("a89e246e6158")

    # where=['tag:t']: 1, 1f339046eefd (path:ideas/* the same)
    r = run("where-tag", where=["tag:t"])
    assert r.get("pages") == 1
    assert r.get("manifest_sha256", "").startswith("1f339046eefd")
    r = run("where-path", where=["path:ideas/*"])
    assert r.get("pages") == 1
    assert r.get("manifest_sha256", "").startswith("1f339046eefd")

    # where=['name:dup*']: 2, 0e804a2c57b8
    r = run("where-name", where=["name:dup*"])
    assert r.get("pages") == 2
    assert r.get("manifest_sha256", "").startswith("0e804a2c57b8")

    # where=['orphan']: 3, 63f5ae7ac5b7
    r = run("where-orphan", where=["orphan"])
    assert r.get("pages") == 3
    assert r.get("manifest_sha256", "").startswith("63f5ae7ac5b7")

    # where=['links-to:ideas/plan']: 1, 9032f8f99d62
    r = run("where-links", where=["links-to:ideas/plan"])
    assert r.get("pages") == 1
    assert r.get("manifest_sha256", "").startswith("9032f8f99d62")

    # roots=['index.md'], component=True: 2, cc6e8ce762aa
    r = run("roots-component", roots=["index.md"], component=True)
    assert r.get("pages") == 2
    assert r.get("manifest_sha256", "").startswith("cc6e8ce762aa")

    # exclude=['dup1.md']: 3, a408dcb3113d
    r = run("exclude", exclude=["dup1.md"])
    assert r.get("pages") == 3
    assert r.get("manifest_sha256", "").startswith("a408dcb3113d")

    # roots=['index.md'], hops=1, exclude=['ideas/plan.md']: 1, 9032f8f99d62
    r = run("roots-hops-exclude", roots=["index.md"], hops=1,
            exclude=["ideas/plan.md"])
    assert r.get("pages") == 1
    assert r.get("manifest_sha256", "").startswith("9032f8f99d62")

    # the refusals: invalid_option (exit_code 2)
    for bad in (["bogus"], ["name:"], ["path:ideas/"]):
        r = run(f"bad-{bad[0]}", where=bad)
        assert r.get("error") == "invalid_option"
        assert r.get("exit_code") == 2

    assert _vault_hashes(vault) == before


def test_chapter5_export_epub_selection(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    before = _vault_hashes(vault)

    def run(label, **kwargs):
        out = tmp_path / f"e-{label}.epub"
        return sieve_notes.export_epub(vault, str(out), **kwargs)

    # roots=['index.md'], component=True: chapters 2, sha256 bd145637c305…
    r = run("roots-component", roots=["index.md"], component=True)
    assert r.get("chapters") == 2
    assert r.get("sha256", "").startswith("bd145637c305")

    # where=['tag:t']: chapters 1, sha256 762b4d606168…
    r = run("where-tag", where=["tag:t"])
    assert r.get("chapters") == 1
    assert r.get("sha256", "").startswith("762b4d606168")

    # where=['name:dup*'], exclude=['dup2.md']: chapters 1
    r = run("where-exclude", where=["name:dup*"], exclude=["dup2.md"])
    assert r.get("chapters") == 1

    assert _vault_hashes(vault) == before


def test_chapter5_pack_vault_selection(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    before = _vault_hashes(vault)

    def notes_of(r):
        return sorted(n.get("path") if isinstance(n, dict) else str(n)
                      for n in (r.get("notes") or []))

    # hops=1, where=['tag:t']: only ideas/plan.md
    r = sieve_notes.pack_vault(vault, roots=["index.md"], hops=1,
                               where=["tag:t"])
    assert r.get("error") is None
    assert notes_of(r) == ["ideas/plan.md"]

    # hops=1, exclude=['ideas/plan.md']: only index.md
    r = sieve_notes.pack_vault(vault, roots=["index.md"], hops=1,
                               exclude=["ideas/plan.md"])
    assert r.get("error") is None
    assert notes_of(r) == ["index.md"]

    # component=True: ideas/plan.md and index.md (totals.notes 2)
    r = sieve_notes.pack_vault(vault, roots=["index.md"], component=True)
    assert r.get("error") is None
    assert notes_of(r) == ["ideas/plan.md", "index.md"]
    assert (r.get("totals") or {}).get("notes") == 2

    # component=True, exclude=['index.md']: only ideas/plan.md (totals 1)
    r = sieve_notes.pack_vault(vault, roots=["index.md"], component=True,
                               exclude=["index.md"])
    assert r.get("error") is None
    assert notes_of(r) == ["ideas/plan.md"]
    assert (r.get("totals") or {}).get("notes") == 1

    # where or exclude alone (no roots): bad_selection (exit_code 2)
    r = sieve_notes.pack_vault(vault, where=["tag:t"])
    assert r.get("error") == "bad_selection"
    assert r.get("exit_code") == 2
    r = sieve_notes.pack_vault(vault, exclude=["ideas/plan.md"])
    assert r.get("error") == "bad_selection"
    assert r.get("exit_code") == 2

    assert _vault_hashes(vault) == before


# ---------------------------------------------------------------------------
# the pure layer: the input parsers and the call_args combinations
# ---------------------------------------------------------------------------

def test_selection_predicate_words():
    # the predicate words are the engine's own PLAN_PREDICATES - Tray
    # carries no copy
    assert selection_model.predicate_words() == \
        tuple(sieve_notes.PLAN_PREDICATES)


def test_selection_lines_to_list():
    # empty and all-whitespace yield no lines
    assert selection_model.lines_to_list("") == []
    assert selection_model.lines_to_list("   \n  \n\n") == []
    # each line is stripped, empty lines drop
    assert selection_model.lines_to_list("  tag:t  \n\n name:dup* \n c") == \
        ["tag:t", "name:dup*", "c"]
    # None hands no lines
    assert selection_model.lines_to_list(None) == []


def test_selection_call_args():
    # the default hands no argument at all
    assert selection_model.call_args(False, [], []) == {}
    assert selection_model.call_args(False, None, None) == {}
    # each on one carries its own value
    assert selection_model.call_args(True, [], []) == {"component": True}
    assert selection_model.call_args(False, ["tag:t"], []) == \
        {"where": ["tag:t"]}
    assert selection_model.call_args(False, [], ["dup1.md"]) == \
        {"exclude": ["dup1.md"]}
    # the full combination
    extra = selection_model.call_args(True, ["tag:t"], ["dup1.md"])
    assert extra == {"component": True, "where": ["tag:t"],
                     "exclude": ["dup1.md"]}
    # the lists ride as copies (the engine's own list shape)
    where = ["tag:t"]
    extra = selection_model.call_args(False, where, [])
    assert extra["where"] is not where


def test_html_call_args_with_selection():
    # the default hands no argument at all (backward compat)
    assert export_html_model.call_args(False, False) == {}
    # the selection parts ride through the shared layer
    assert export_html_model.call_args(
        False, False, component=True) == {"component": True}
    assert export_html_model.call_args(
        False, False, where_lines=["tag:t"]) == {"where": ["tag:t"]}
    assert export_html_model.call_args(
        False, False, exclude_lines=["dup1.md"]) == {"exclude": ["dup1.md"]}
    # the selection parts combine with the render choices
    extra = export_html_model.call_args(
        True, True, theme="dark", component=True,
        where_lines=["tag:t"], exclude_lines=["dup1.md"])
    assert extra == {"math": "mathml", "toc": True, "theme": "dark",
                     "component": True, "where": ["tag:t"],
                     "exclude": ["dup1.md"]}


def test_epub_call_args_with_selection():
    # the default hands no argument at all (backward compat)
    assert epub_model.call_args(False, False) == {}
    # the selection parts ride through the shared layer
    assert epub_model.call_args(
        False, False, component=True) == {"component": True}
    assert epub_model.call_args(
        False, False, where_lines=["tag:t"]) == {"where": ["tag:t"]}
    assert epub_model.call_args(
        False, False, exclude_lines=["dup1.md"]) == {"exclude": ["dup1.md"]}
    # the selection parts combine with the book's own choices
    extra = epub_model.call_args(
        True, True, "題名", component=True,
        where_lines=["tag:t"], exclude_lines=["dup1.md"])
    assert extra == {"math": "mathml", "aliases": True, "title": "題名",
                     "component": True, "where": ["tag:t"],
                     "exclude": ["dup1.md"]}
    # the site-only words never ride the book call
    assert set(extra) <= {"math", "aliases", "title",
                          "component", "where", "exclude"}


def test_pack_call_args_with_selection():
    # the default hands no argument at all
    assert pack_model.call_args(False, [], []) == {}
    # each on one carries its own value
    assert pack_model.call_args(True, [], []) == {"component": True}
    assert pack_model.call_args(False, ["tag:t"], []) == {"where": ["tag:t"]}
    assert pack_model.call_args(False, [], ["index.md"]) == \
        {"exclude": ["index.md"]}
    # the full combination
    extra = pack_model.call_args(True, ["tag:t"], ["index.md"])
    assert extra == {"component": True, "where": ["tag:t"],
                     "exclude": ["index.md"]}


# ---------------------------------------------------------------------------
# the GUI: the selection parts on the export page (real clicks, the
# real engine)
# ---------------------------------------------------------------------------

def test_gui_export_site_selection_args(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_site_vault_edit.setText(str(vault))
        # the three selection parts: the component checkbox, the where
        # input and the exclude input
        _click_box(app, page.export_site_component_cb)
        page.export_site_where_edit.setPlainText("tag:t")
        page.export_site_exclude_edit.setPlainText("dup1.md")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        # the worker carries exactly the selection the page shows
        assert worker.extra.get("component") is True
        assert worker.extra.get("where") == ["tag:t"]
        assert worker.extra.get("exclude") == ["dup1.md"]
        # the table carries the Chapter 5 values (where tag:t → 1 page)
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_site_total_pages")] == "1"
        assert _vault_hashes(vault) == _vault_hashes(
            _write_va2(tmp_path / "va2-ref"))
    finally:
        win.close()


def test_gui_export_site_selection_invalidates(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert page.export_site_result_table.rowCount() > 0
        # a changed where voids the check (the re-confirmation rule)
        page.export_site_where_edit.setPlainText("tag:t")
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")
        # a changed exclude voids too
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        page.export_site_exclude_edit.setPlainText("dup1.md")
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")
    finally:
        win.close()


def test_gui_export_selection_shared_site_epub(tmp_path, monkeypatch):
    """The export site and the export epub share the same selection
    widgets and the same settings keys - a value set on one rides the
    other."""
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_site_vault_edit.setText(str(vault))
        _click_box(app, page.export_site_component_cb)
        page.export_site_where_edit.setPlainText("tag:t")
        # switch to the book: the selection parts stay (the site-only
        # choices gray out, the selection parts do not)
        page.export_format_combo.setCurrentIndex(1)
        assert page.export_format_combo.currentData() == "epub"
        assert page.export_site_component_cb.isChecked() is True
        assert page.export_site_where_edit.toPlainText() == "tag:t"
        # the book's check rides the selection
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.extra.get("component") is True
        assert worker.extra.get("where") == ["tag:t"]
    finally:
        win.close()


def test_gui_export_selection_settings_persist(tmp_path, monkeypatch):
    """The selection parts ride the settings - a second window on the
    same store restores them."""
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        _click_box(app, page.export_site_component_cb)
        page.export_site_where_edit.setPlainText("tag:t")
        page.export_site_exclude_edit.setPlainText("dup1.md")
        win2 = _export_window(tmp_path, vault)
        page2 = win2.export_site_page
        try:
            assert page2.export_site_component_cb.isChecked() is True
            assert page2.export_site_where_edit.toPlainText() == "tag:t"
            assert page2.export_site_exclude_edit.toPlainText() == "dup1.md"
        finally:
            win2.close()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the GUI: the selection parts on the pack page (real clicks, the real
# engine)
# ---------------------------------------------------------------------------

def test_gui_pack_selection_args(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(str(vault))
        page.pack_roots_edit.setPlainText("index.md")
        _click_box(app, page.pack_component_cb)
        page.pack_where_edit.setPlainText("tag:t")
        page.pack_exclude_edit.setPlainText("dup1.md")
        _build(page, app)
        worker = page._pack_worker
        # the worker carries exactly the selection the page shows
        assert worker.selection_kwargs == {"component": True,
                                           "where": ["tag:t"],
                                           "exclude": ["dup1.md"]}
        assert _vault_hashes(vault) == _vault_hashes(
            _write_va2(tmp_path / "va2-ref"))
    finally:
        win.close()


def test_gui_pack_selection_settings_persist(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        _click_box(app, page.pack_component_cb)
        page.pack_where_edit.setPlainText("tag:t")
        page.pack_exclude_edit.setPlainText("dup1.md")
        win2 = _pack_window(tmp_path)
        page2 = win2.pack_page
        try:
            assert page2.pack_component_cb.isChecked() is True
            assert page2.pack_where_edit.toPlainText() == "tag:t"
            assert page2.pack_exclude_edit.toPlainText() == "dup1.md"
        finally:
            win2.close()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the defaults: the site, the book and the materials write
# byte-identical output to the direct engine call when no selection
# part is on
# ---------------------------------------------------------------------------

def test_defaults_byte_identical(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")

    # the site export: the GUI's written index.html matches the direct
    # engine call (all choices at the default)
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        # no selection part is on: the extra carries none of them
        assert "component" not in worker.extra
        assert "where" not in worker.extra
        assert "exclude" not in worker.extra
        out = tmp_path / "site"
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_site_manifest_same"))
        plain_dir = tmp_path / "plain"
        sieve_notes.export_vault(vault, str(plain_dir))
        assert _sha256(out / "index.html") == \
            _sha256(plain_dir / "index.html")
    finally:
        win.close()

    # the book export: the GUI's written sha256 matches the direct
    # engine call
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_format_combo.setCurrentIndex(1)
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.job == "epub_preview"
        assert "component" not in worker.extra
        assert "where" not in worker.extra
        assert "exclude" not in worker.extra
        out_file = tmp_path / "book" / "notes.epub"
        _set_out_file(app, page, monkeypatch, out_file)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_epub_sha_same"))
        plain_file = tmp_path / "plain.epub"
        sieve_notes.export_epub(vault, str(plain_file))
        assert _sha256(out_file) == _sha256(plain_file)
    finally:
        win.close()

    # the materials: the GUI's materials text matches the direct engine
    # call (the selection parts add nothing)
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(str(vault))
        page.pack_roots_edit.setPlainText("index.md")
        _build(page, app)
        worker = page._pack_worker
        assert worker.selection_kwargs == {}
        gui_text = page.pack_preview.toPlainText()
        direct = sieve_notes.pack_vault(vault, roots=["index.md"])
        assert gui_text == direct["text"]
    finally:
        win.close()

    assert _vault_hashes(vault) == _vault_hashes(
        _write_va2(tmp_path / "va2-ref"))


# ---------------------------------------------------------------------------
# the registration, the i18n completeness and the public-text watch
# ---------------------------------------------------------------------------

def test_registration_page_defs_unchanged():
    # the page registration stays the 31-page table (2.39.0 adds the
    # Compare Versions page to the compare group)
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 38
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert "export_site" in keys
    assert "pack" in keys


def test_i18n_selection_keys_complete():
    # every selection key carries a display string in both languages
    from sieve_tray_i18n import tr
    keys = ("selection_component_cb", "selection_component_tooltip",
            "selection_where_label", "selection_where_placeholder",
            "selection_where_tooltip", "selection_where_hint",
            "selection_exclude_label", "selection_exclude_placeholder",
            "selection_exclude_tooltip")
    for lang in ("ja", "en"):
        for key in keys:
            assert tr(lang, key, words="name, path") != key, (lang, key)
    # the where hint carries the engine's own predicate words
    for lang in ("ja", "en"):
        hint = tr(lang, "selection_where_hint",
                  words=", ".join(selection_model.predicate_words()))
        for word in sieve_notes.PLAN_PREDICATES:
            assert word in hint, (lang, word)


def test_public_text_watch_clean():
    # the public-text watch stays clean on the current tree
    import sys
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from check_public_text import scan_repository
    findings, _noted, mismatches = scan_repository()
    assert not findings, findings
    assert not mismatches, mismatches
