"""The 2.13.0 tests (EX-T01 .. EX-T08): the vault export and the
document/outline conversion.

The model layer runs without Qt against the installed engine (the
0.25.0 floor) and pins the request's engine values on a copy of the
bundled sample vault - the export counts, the two manifest digests,
the converted text and the save-as-new verdicts.  The page tests ride
the real inputs like the rest of the suite: QTest mouse clicks for the
buttons, the IME commit event for the Japanese text entry, and the file
dialogs stubbed (no modal exec inside a tested flow).  The engine calls
leave the UI thread, so every page test pumps the queued signal
deliveries with the bounded no-clock pump.  The distribution smoke
(EX-T08) builds the wheel, installs it into a fresh venv in a fresh
folder and reads the new screens out of the installed tree.
"""

import json
import os
import subprocess
import sys
import venv as venv_mod
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_convert as convert_model
import sieve_tray_export_site as export_site_model
from test_pk_2_11_0 import _stage_smoke_modules
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _commit_ime, _editor_window,
                            _pairs, _replace_text, _require_qt,
                            _table_cells, _vault_hashes, _write_vault)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's Chapter 5 pins, measured against sieve-notes 0.25.0 on
# a copy of samples/notes_sample
FULL_MANIFEST = "b0b63f07d65abf83e13f7b43b64d5a16eebd7525d37f9f2b90c8f75292a6abb4"
SEL_MANIFEST = "65cfd5d201813a3a6eef1bab7df4e99e25717bf3bc7c5d7b8e9ee19ed82103e2"
FULL_FILES = ["sitemap.html", "はじめに.html", "使い方.html",
              "日記/2026-12-05.html", "用語.html"]
SEL_FILES = ["sitemap.html", "はじめに.html", "使い方.html", "用語.html"]
USAGE_OUTLINE = ("- # 使い方\n  - ## 保存と復旧\n"
                 "    - 保存するまで、元のファイルは変わりません。\n"
                 "  - ## 戻る\n"
                 "    - 最初のノートは [[はじめに]] です。"
                 "今日の記録は [[日記/2026-12-05]]。\n")
NUM_LIST_OUT = "- 一\n- 二\n"


def _export_window(tmp_path, vault, lang="ja"):
    """The main window with the export page selected."""
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang=lang)
    win._select_page("export_site")
    return win


def _set_out_dir(app, page, monkeypatch, path):
    """The real click on the destination button, with the folder
    dialog stubbed (no modal exec inside a tested flow)."""
    from PySide6.QtWidgets import QFileDialog
    monkeypatch.setattr(
        QFileDialog, "getExistingDirectory",
        staticmethod(lambda *a, **k: str(path)))
    _click(app, page.export_site_outdir_button)


# ---------------------------------------------------------------------------
# EX-T01: the export model layer against the engine's own values (no
# Qt) - the request's full and selected exports, the manifest digests,
# and the closed guidance tables.
# ---------------------------------------------------------------------------

def test_ex_t01_export_model(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # the full export: the request's counts and the digest
    out_full = tmp_path / "export-full"
    r1 = sieve_notes.export_vault(vault, out_full)
    assert r1["pages"] == 4
    assert r1["attachments"] == 0
    assert r1["links"] == {"resolved": 5, "outside": 0, "broken": 1,
                           "ambiguous": 0, "fragment_missing": 0}
    assert r1["embeds"] == {"attached": 0, "unresolved": 0,
                            "expanded": 0, "cycle": 0, "depth_limit": 0,
                            "fragment_missing": 0}
    assert r1["footnotes"] == {"rendered": 0, "undefined": 0,
                               "unused": 0}
    assert r1["files"] == FULL_FILES
    assert r1["manifest_sha256"] == FULL_MANIFEST
    rows = export_site_model.result_rows(r1)
    assert rows[:4] == [("export_site_total_pages", 4),
                        ("export_site_total_attachments", 0),
                        ("export_site_total_files", 5),
                        ("export_site_manifest", FULL_MANIFEST)]
    assert rows[4] == ("export_site_link_resolved", 5)
    assert rows[6] == ("export_site_link_broken", 1)
    assert rows[9:11] == [("export_site_embed_attached", 0),
                          ("export_site_embed_unresolved", 0)]
    assert rows[11:15] == [("embed_expand_expanded", 0),
                           ("embed_expand_cycle", 0),
                           ("embed_expand_depth_limit", 0),
                           ("embed_expand_fragment_missing", 0)]
    assert rows[-3:] == [("footnote_rendered", 0),
                         ("footnote_undefined", 0),
                         ("footnote_unused", 0)]
    # the vault itself carries no html (the export wrote outside it)
    assert _vault_hashes(vault) == before

    # the selected export: the request's roots/hops/direction meaning
    out_sel = tmp_path / "export-sel"
    r2 = sieve_notes.export_vault(vault, out_sel, roots=["はじめに.md"],
                                  hops=1, direction="out")
    assert r2["pages"] == 3
    assert r2["files"] == SEL_FILES
    assert r2["links"] == {"resolved": 3, "outside": 1, "broken": 1,
                           "ambiguous": 0, "fragment_missing": 0}
    assert r2["manifest_sha256"] == SEL_MANIFEST

    # the refusals: the words the engine answers, the one mapping table
    assert export_site_model.error_words() == \
        tuple(sieve_notes.EXPORT_SITE_ERROR_WORDS)
    from sieve_tray_i18n import tr
    for word in export_site_model.error_words():
        key = export_site_model.error_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for word in export_site_model.link_state_words():
        for lang in ("en", "ja"):
            key = export_site_model.link_state_key(word)
            assert tr(lang, key) != key, (lang, word)
    for word in export_site_model.embed_state_words():
        for lang in ("en", "ja"):
            key = export_site_model.embed_state_key(word)
            assert tr(lang, key) != key, (lang, word)

    # the digest comparison: the equal-value check only
    assert export_site_model.manifest_matches(FULL_MANIFEST, FULL_MANIFEST)
    assert not export_site_model.manifest_matches(FULL_MANIFEST, SEL_MANIFEST)
    assert not export_site_model.manifest_matches(None, FULL_MANIFEST)

    # the refusals the engine answers on this lane (the request's two)
    inside = sieve_notes.export_vault(vault, vault / "out")
    assert inside["error"] == "output_inside_vault"
    out3 = tmp_path / "export-exists"
    out3.mkdir()
    (out3 / "sitemap.html").write_bytes(b"pre-existing\n")
    exists = sieve_notes.export_vault(vault, out3)
    assert exists["error"] == "output_exists"
    assert sorted(p.name for p in out3.iterdir()) == ["sitemap.html"]
    assert (out3 / "sitemap.html").read_bytes() == b"pre-existing\n"


# ---------------------------------------------------------------------------
# EX-T02: the conversion model layer (no Qt) - the request's converted
# texts, the shape and kept counts, the suggested names, the round-trip
# verdict words and the save-as-new contract.
# ---------------------------------------------------------------------------

def test_ex_t02_convert_model(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # the converted text: the request's pin (document -> outline)
    t_usage = (vault / "使い方.md").read_text(encoding="utf-8")
    c1 = sieve_notes.convert_text(t_usage, "outline")
    assert c1["kept"] == {"kept_as_text_fold_state": 0,
                          "kept_as_text_block_id": 0,
                          "kept_as_text_properties": 0,
                          "kept_as_text_frontmatter": 0,
                          "kept_as_text_unsupported": 0}
    assert c1["shape_changes"] == {"list_became_paragraphs": 0,
                                   "ordered_list_became_bullets": 0,
                                   "lists_merged": 0}
    assert c1["output_text"] == USAGE_OUTLINE
    rows = convert_model.convert_rows(c1)
    assert [k for k, _ in rows[:5]] == \
        ["convert_kept_" + w for w in convert_model.kept_words()]
    assert [k for k, _ in rows[5:]] == \
        ["convert_shape_" + w for w in convert_model.shape_words()]

    # the round trip: the back conversion lands on the starting bytes
    back = sieve_notes.convert_text(USAGE_OUTLINE, "document")
    assert back["output_text"] == t_usage
    assert convert_model.round_trip_word(
        back["output_text"] == t_usage) == "same"
    assert convert_model.round_trip_word(False) == "differs"
    assert convert_model.round_trip_key("same") == "round_trip_same"
    assert convert_model.reverse_dialect("outline") == "document"
    assert convert_model.reverse_dialect("document") == "outline"
    assert convert_model.dialect_words() == tuple(sieve_notes.DIALECTS)

    # the frontmatter note keeps its frontmatter as text
    t_intro = (vault / "はじめに.md").read_text(encoding="utf-8")
    c3 = sieve_notes.convert_text(t_intro, "outline")
    assert c3["kept"]["kept_as_text_frontmatter"] == 1

    # the numbered list: the shape changes the request pins
    c4 = sieve_notes.convert_text("1. 一\n2. 二\n", "outline")
    assert c4["shape_changes"] == {"list_became_paragraphs": 2,
                                   "ordered_list_became_bullets": 2,
                                   "lists_merged": 0}
    assert c4["output_text"] == NUM_LIST_OUT

    # the suggested names: the marker before the original extension
    assert convert_model.suggested_name("使い方.md", "outline") == \
        "使い方.outline.md"
    assert convert_model.suggested_name("日記/2026-12-05.md", "document") \
        == "日記/2026-12-05.document.md"
    assert convert_model.suggested_name("ノート", "outline") == \
        "ノート.outline.md"
    assert convert_model.suggested_name("", "outline") == ""

    # the save-as-new verdicts: the words and the one mapping table
    assert convert_model.save_result_words() == \
        ("saved", "exists", "invalid_name")
    from sieve_tray_i18n import tr
    for word in convert_model.save_result_words():
        for lang in ("en", "ja"):
            assert tr(lang, convert_model.save_result_key(word)) != word
    assert convert_model.save_status(
        {"result": "saved", "path": "使い方.outline.md"}) == \
        ("convert_save_saved", {"name": "使い方.outline.md"})
    assert convert_model.save_status({"result": "exists"}) == \
        ("convert_save_exists", {})
    assert convert_model.save_status(
        {"result": "invalid_name", "reason": "reserved_char"}) == \
        ("convert_save_invalid_name", {"reason_word": "reserved_char"})

    # the conversion refusals: the engine's own words, fully mapped
    assert convert_model.error_words() == tuple(sieve_notes.ERROR_WORDS)
    for word in convert_model.error_words():
        for lang in ("en", "ja"):
            assert tr(lang, convert_model.error_key(word)) != word

    # the save itself: LF bytes, an existing name writes nothing
    saved = sieve_notes.save_note_as(vault, "使い方.outline.md",
                                     USAGE_OUTLINE,
                                     encoding="utf-8", bom=False,
                                     newline="lf")
    assert saved["result"] == "saved"
    assert (vault / "使い方.outline.md").read_bytes() == \
        USAGE_OUTLINE.encode("utf-8")
    again = sieve_notes.save_note_as(vault, "使い方.outline.md", "x",
                                     encoding="utf-8", bom=False,
                                     newline="lf")
    assert again["result"] == "exists"
    assert (vault / "使い方.outline.md").read_bytes() == \
        USAGE_OUTLINE.encode("utf-8")
    invalid = sieve_notes.save_note_as(vault, "a<b>.md", "x",
                                       encoding="utf-8", bom=False,
                                       newline="lf")
    assert invalid["result"] == "invalid_name"
    assert invalid["reason"] == "reserved_char"
    # the original note is never touched
    assert _vault_hashes(vault) == dict(before, **{
        "使い方.outline.md":
            _vault_hashes(vault)["使い方.outline.md"]})


# ---------------------------------------------------------------------------
# EX-T03: the export page - the check writes nothing permanently (the
# temporary folder is gone, nothing lands in the vault), the export
# rides its own click only, the manifest digest matches the check's,
# and the two opens ride their own clicks (the calls are replaced in
# the test).  No note body shows in the table.
# ---------------------------------------------------------------------------

def test_ex_t03_export_check_and_run(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        page.export_site_vault_edit.setText(str(vault))
        assert page.export_site_run_button.isEnabled() is False
        # the check: a real click; the counts land in the table
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert not page.export_site_progress.isVisible()
        rows = _pairs(page.export_site_result_table)
        assert rows[0] == (tr("ja", "export_site_total_pages"), "4")
        assert rows[1] == (tr("ja", "export_site_total_attachments"), "0")
        assert rows[2] == (tr("ja", "export_site_total_files"), "5")
        assert rows[3] == (tr("ja", "export_site_manifest"), FULL_MANIFEST)
        assert rows[4] == (tr("ja", "export_site_link_resolved"), "5")
        assert rows[6] == (tr("ja", "export_site_link_broken"), "1")
        # no note body on the screen
        body_words = ["ノートを書く", "保存するまで"]
        for label, value in rows:
            for w in body_words:
                assert w not in label and w not in value
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_status_preview_done")
        # the temporary folder is gone and the vault is untouched
        leftovers = list(Path(page._settings_dir).glob("export-preview-*"))
        assert leftovers == []
        assert _vault_hashes(vault) == before

        # the export runs after a check ran, on its own click only;
        # the destination dialog is stubbed
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()
        # the two opens stay silent until their own clicks
        opened = []
        monkeypatch.setattr(page, "open_out_dir",
                            lambda: opened.append("out"))
        monkeypatch.setattr(page, "open_sitemap",
                            lambda: opened.append("sitemap"))
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button.isEnabled())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_manifest_same")
        written = sorted(p.relative_to(out).as_posix()
                         for p in out.rglob("*") if p.is_file())
        assert written == FULL_FILES
        assert opened == []

        # the opens ride their own clicks only
        _click(app, page.export_site_open_out_button)
        _click(app, page.export_site_open_sitemap_button)
        assert opened == ["out", "sitemap"]
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EX-T04: the refusals ride the guidance table - the overwrite-off
# existing name writes nothing, and a destination inside the vault is
# refused before anything is written.
# ---------------------------------------------------------------------------

def test_ex_t04_export_refusals(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    out.mkdir()
    (out / "sitemap.html").write_bytes(b"pre-existing\n")
    try:
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())

        # the overwrite-off refusal: nothing is written
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        # the run's end signal is the confirm button coming back
        assert _pump(lambda: page.export_site_confirm_button.isEnabled()
                     and not page.export_site_progress.isVisible())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_error_output_exists")
        assert sorted(p.name for p in out.iterdir()) == ["sitemap.html"]
        assert (out / "sitemap.html").read_bytes() == b"pre-existing\n"

        # a destination inside the vault: the engine's own refusal
        _set_out_dir(app, page, monkeypatch, vault)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled()
                     and not page.export_site_progress.isVisible())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_error_output_inside_vault")
        assert not list(vault.rglob("*.html"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EX-T05: the selection - the roots mode enables the materials page's
# parts, the check counts the selection, and the export writes the
# selection's four files.
# ---------------------------------------------------------------------------

def test_ex_t05_export_selection(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site-sel"
    try:
        page.export_site_vault_edit.setText(str(vault))
        # the roots mode: the parts ride the materials page's shape
        assert page.export_site_roots_edit.isEnabled() is False
        _click(app, page.scope_roots_radio)
        assert page.export_site_roots_edit.isEnabled()
        assert page.export_site_hops_spin.isEnabled()
        assert page.export_site_direction_combo.isEnabled()
        assert page.export_site_hops_spin.value() == 1
        _commit_ime(app, page.export_site_roots_edit, "はじめに.md")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = _pairs(page.export_site_result_table)
        assert rows[0] == (tr("ja", "export_site_total_pages"), "3")
        assert rows[3] == (tr("ja", "export_site_manifest"), SEL_MANIFEST)
        assert rows[4] == (tr("ja", "export_site_link_resolved"), "3")
        assert rows[5] == (tr("ja", "export_site_link_outside"), "1")

        # the export writes the selection's four files
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button.isEnabled())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_manifest_same")
        written = sorted(p.relative_to(out).as_posix()
                         for p in out.rglob("*") if p.is_file())
        assert written == SEL_FILES
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EX-T06: the conversion in the editor - the current (unsaved) content
# is converted, the original note stays byte for byte, the round trip
# says the same, the shape counts show before the save, and the
# save-as-new writes LF bytes under the suggested name; the second save
# to the same name writes nothing.
# ---------------------------------------------------------------------------

def test_ex_t06_convert_save(tmp_path):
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
        widget = page._current_editor()
        assert page.convert_button.isEnabled()
        _click(app, page.convert_button)
        assert not page.convert_panel.isHidden()
        # the current shape is the engine's own judgement
        assert page.convert_shape_label.text() == tr(
            "ja", "editor_convert_shape_value",
            shape=tr("ja", "dialect_document"))
        assert page.convert_to_outline_button.isEnabled()
        assert page.convert_to_document_button.isEnabled()

        # the unsaved edit joins the conversion (the current content;
        # the Japanese text rides the IME commit event)
        _commit_ime(app, widget, "追記です。")
        assert widget.document().isModified()
        _click(app, page.convert_to_outline_button)
        # the run's end signal is the convert buttons coming back
        assert _pump(lambda: page.convert_to_outline_button.isEnabled())
        assert page.convert_direction_label.text() == tr(
            "ja", "editor_convert_direction_value",
            frm=tr("ja", "dialect_document"),
            to=tr("ja", "dialect_outline"))
        # the result table: the kept and the shape counts, all zero
        want = [(tr("ja", "convert_kept_" + w), "0")
                for w in convert_model.kept_words()]
        want += [(tr("ja", "convert_shape_" + w), "0")
                 for w in convert_model.shape_words()]
        assert _pairs(page.convert_table) == want
        # the converted text carries the unsaved edit
        assert "追記です。" in page.convert_output.toPlainText()
        assert page.convert_output.toPlainText() == \
            sieve_notes.convert_text(widget.toPlainText(), "outline")[
                "output_text"]
        # the round trip says the same
        assert page.convert_roundtrip_label.text() == tr(
            "ja", "editor_convert_roundtrip_value",
            verdict=tr("ja", "round_trip_same"))
        # the suggested name rides the converted direction
        assert page.convert_save_name_edit.text() == "使い方.outline.md"
        # the original note is untouched so far
        assert _vault_hashes(vault) == before

        # the save-as-new: the LF bytes under the suggested name
        _click(app, page.convert_save_button)
        converted = page.convert_output.toPlainText()
        assert _pump(lambda: not page.convert_save_button.isEnabled())
        assert page.convert_status_label.text() == tr(
            "ja", "convert_save_saved", name="使い方.outline.md")
        assert (vault / "使い方.outline.md").read_bytes() == \
            converted.encode("utf-8")
        assert b"\r" not in (vault / "使い方.outline.md").read_bytes()
        # the original note is still byte for byte
        for rel, digest in before.items():
            assert _vault_hashes(vault)[rel] == digest

        # the same name again: the refusal writes nothing
        _commit_ime(app, widget, "二行目。")
        _click(app, page.convert_to_outline_button)
        assert _pump(lambda: page.convert_to_outline_button.isEnabled())
        _click(app, page.convert_save_button)
        assert _pump(lambda: page.convert_status_label.text()
                     == tr("ja", "convert_save_exists"))
        assert (vault / "使い方.outline.md").read_bytes() == \
            converted.encode("utf-8")

        # an invalid name rides the reason's own display string
        _replace_text(app, page.convert_save_name_edit, "a<b>.outline.md")
        _click(app, page.convert_save_button)
        assert page.convert_status_label.text() == tr(
            "ja", "convert_save_invalid_name",
            reason=tr("ja", "rename_reason_reserved_char"))

        # the shape counts show before the save: the numbered list
        _replace_text(app, widget, "1. 一\n2. 二\n")
        _click(app, page.convert_to_outline_button)
        assert _pump(lambda: page.convert_to_outline_button.isEnabled())
        want_shape = [(tr("ja", "convert_shape_list_became_paragraphs"),
                       "2"),
                      (tr("ja", "convert_shape_ordered_list_became_bullets"),
                       "2"),
                      (tr("ja", "convert_shape_lists_merged"), "0")]
        assert _pairs(page.convert_table)[5:] == want_shape
        assert page.convert_output.toPlainText() == NUM_LIST_OUT
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EX-T07: the open-after-save choice - the checkbox is off by default,
# and a checked box opens the new note in the editor.
# ---------------------------------------------------------------------------

def test_ex_t07_convert_open_new(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("使い方.md")
        _click(app, page.convert_button)
        assert page.convert_open_new_cb.isChecked() is False
        _click(app, page.convert_to_outline_button)
        assert _pump(lambda: page.convert_save_button.isEnabled())
        _click(app, page.convert_save_button)
        assert _pump(lambda: not page.convert_save_button.isEnabled())
        assert page._current_editor().relpath == "使い方.md"

        # the checked box opens the new note (the second save carries
        # another name - the first save already took the default)
        _click(app, page.convert_open_new_cb)
        _click(app, page.convert_to_outline_button)
        assert _pump(lambda: page.convert_save_button.isEnabled())
        _replace_text(app, page.convert_save_name_edit,
                      "使い方-2.outline.md")
        _click(app, page.convert_save_button)
        assert _pump(lambda: page._current_editor().relpath
                     == "使い方-2.outline.md")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# EX-T08: the distribution smoke - the wheel installs into a fresh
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
       "export_site_row": "export_site" in keys,
       "export_page": hasattr(win, "export_site_page"),
       "export_table": hasattr(win.export_site_page,
                               "export_site_result_table"),
       "convert_panel": hasattr(win.editor_page, "convert_panel"),
       "convert_buttons": hasattr(win.editor_page,
                                  "convert_to_outline_button")}
win.close()
print(json.dumps(out))
"""


def test_ex_t08_wheel_new_screens(tmp_path):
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
    assert out["rows"] == 40  # 2.53.0: the seventh group's two rows
    assert out["export_site_row"] is True
    assert out["export_page"] is True
    assert out["export_table"] is True
    assert out["convert_panel"] is True
    assert out["convert_buttons"] is True
