"""The 2.18.0 tests: the export choices (theme, aliases, tag pages,
date pages, speaker notes), the new observations (the alias resolution,
the unreferenced attachments, the same-content note groups) and the
materials page's alias resolution.

The model layer runs without Qt against the installed engine (the
0.18.0 floor) and pins the request's Chapter 5 values: the
alias-resolved totals and the 7-finding diagnosis on the observation
vault, the tag and date page counts, the speaker-notes split return on
the deck note, the theme style override and the bogus-theme refusal.
The pure layer pins the engine call arguments of every new choice (all
defaults hand no argument at all, each choice carries its own value,
the words ride the engine's own constants and a replaced constant
flows through).  The page tests ride the real inputs like the rest of
the suite: QTest mouse clicks for the buttons and the checkboxes, the
default-browser open replaced with a recorder, the file dialogs
stubbed, and the queued signal deliveries pumped with the bounded
no-clock pump.  The distribution smoke builds the wheel, installs it
into a fresh venv in a fresh folder and reads the new controls out of
the installed tree.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import venv as venv_mod
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_export_html as export_html_model
import sieve_tray_export_slides as slides_model
import sieve_tray_export_site as export_site_model
from sieve_tray_notes import (notes_check_words, notes_finding_name_cell,
                              notes_findings_model,
                              notes_overview_totals_rows)
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_pk_2_11_0 import _stage_smoke_modules
from test_rn_2_12_0 import (_click, _click_box, _editor_window,
                            _notes_window, _pairs, _require_qt,
                            _table_cells, _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's Chapter 5 vaults (UTF-8, LF)
VA2_NOTES = {
    "index.md": "# 索引\n\n[[計画書]] と [[プラン#先頭]] と [[plan]] と [[無い]]\n",
    "ideas/plan.md": "---\naliases: [計画書, プラン]\ntags: [t]\n---\n\n"
                     "# 計画\n\n本文\n",
    "dup1.md": "# 重複\n\n本文\n",
    "dup2.md": "# 重複\n\n本文\n",
}
VA2_DUP_SHA256 = ("bc56daf89ba5ed17535de675852f9b2099dbc5d39119b97bb"
                  "d86ad7ff6f6cc9b")

DECK_MD = (
    "# デッキ\n\nスライド 1 の本文。\n\n"
    "> [!speaker] 1 枚目のノート。\n> 続きの行。\n\n"
    "---\n\n## スライド 2\n\nスライド 2 の本文。\n\n"
    "> [!speaker] 2 枚目のノート。\n\n"
    "---\n\n## スライド 3\n\nスライド 3 の本文。\n")


def _write_va2(root: Path) -> Path:
    for rel, text in VA2_NOTES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    att = root / "figures" / "u.png"
    att.parent.mkdir(parents=True, exist_ok=True)
    att.write_bytes(b"x")
    return root


def _write_vt(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_bytes("# 甲\n\n#idea と #x/y\n".encode("utf-8"))
    (root / "b.md").write_bytes(
        "---\ntags: [idea]\n---\n\n# 乙\n".encode("utf-8"))
    (root / "c.md").write_bytes("# 丙\n".encode("utf-8"))
    return root


def _write_vd(root: Path) -> Path:
    for rel, text in {
        "daily/2026-11-28.md": "# 日記 A\n",
        "daily/2026-12-01.md": "---\ndate: 2026-12-02\n---\n\n# 日記 B\n",
        "notes/x.md": "---\ndate: \"2026-11-28T09:30\"\n---\n\n# X\n",
        "notes/bad.md": "---\ndate: 2026-02-30\n---\n\n# BAD\n",
        "c.md": "# 丙\n",
    }.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    return root


def _write_deck_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "deck.md").write_bytes(DECK_MD.encode("utf-8"))
    return root


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# the pure layer: the engine call arguments of the new choices
# ---------------------------------------------------------------------------

def test_model_call_args_defaults_and_words():
    # all off and on the defaults: no argument at all
    assert export_html_model.call_args(False, False) == {}
    assert export_html_model.call_args(False, False, False) == {}
    # each on one carries its own value
    assert export_html_model.call_args(True, False) == {"math": "mathml"}
    assert export_html_model.call_args(False, True) == {"toc": True}
    assert export_html_model.call_args(False, False, True) == \
        {"embeds": "expand"}
    assert export_html_model.call_args(False, False, aliases=True) == \
        {"aliases": True}
    assert export_html_model.call_args(False, False, tag_pages=True) == \
        {"tag_pages": True}
    assert export_html_model.call_args(False, False, date_pages=True) == \
        {"date_pages": True}
    # the theme words are the engine's own; the word the engine itself
    # starts on rides no argument
    assert export_html_model.theme_words() == \
        tuple(sieve_notes.EXPORT_THEMES)
    default = export_html_model.theme_default_word()
    assert default in sieve_notes.EXPORT_THEMES
    for word in sieve_notes.EXPORT_THEMES:
        kwargs = export_html_model.call_args(False, False, theme=word)
        assert kwargs == ({} if word == default else {"theme": word})
    # the speaker-notes words are the engine's own; keep rides none
    assert export_html_model.speaker_notes_words() == \
        tuple(sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES)
    sp_default = export_html_model.speaker_notes_default_word()
    assert sp_default in sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES
    for word in sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES:
        kwargs = export_html_model.call_args(
            False, False, speaker_notes=word)
        assert kwargs == ({} if word == sp_default
                          else {"speaker_notes": word})
    # the full combination
    assert export_html_model.call_args(
        True, True, True, theme=sieve_notes.EXPORT_THEMES[-1],
        aliases=True, tag_pages=True, date_pages=True,
        speaker_notes=sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES[-1]) == {
        "math": "mathml", "toc": True, "embeds": "expand",
        "theme": sieve_notes.EXPORT_THEMES[-1], "aliases": True,
        "tag_pages": True, "date_pages": True,
        "speaker_notes": sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES[-1]}


def test_model_words_follow_a_replaced_constant(monkeypatch):
    # a replaced engine constant flows through - Tray carries no copy
    monkeypatch.setattr(sieve_notes, "EXPORT_THEMES",
                        ("classic", "night"))
    assert export_html_model.theme_words() == ("classic", "night")
    # the signature default still suppresses the engine's own word
    assert export_html_model.call_args(
        False, False, theme="classic") == {"theme": "classic"}
    monkeypatch.setattr(sieve_notes, "EXPORT_SLIDES_SPEAKER_NOTES",
                        ("hold", "split-off"))
    assert export_html_model.speaker_notes_words() == \
        ("hold", "split-off")
    monkeypatch.setattr(sieve_notes, "DIAGNOSE_CHECKS",
                        ("markdown", "orphans"))
    assert notes_check_words({"markdown": True, "orphans": True}) == \
        ("markdown", "orphans")
    assert notes_check_words({"markdown": True}) == ("markdown",)
    assert notes_check_words({}) == ()
    assert notes_check_words({"orphans": False}) == ()


def test_model_overview_alias_resolved_row(tmp_path):
    vault = _write_va2(tmp_path / "vault")
    plain = sieve_notes.index_vault(vault, explain=True)
    rows = notes_overview_totals_rows(plain)
    keys = [k for k, _ in rows]
    # a return without the count carries no row
    assert "notes_alias_resolved" not in keys
    aliased = sieve_notes.index_vault(vault, explain=True, aliases=True)
    rows = notes_overview_totals_rows(aliased)
    keys = [k for k, _ in rows]
    # the row rides after the link states, before the orphan count
    assert "notes_alias_resolved" in keys
    assert dict(rows)["notes_alias_resolved"] == 2
    assert keys.index("notes_alias_resolved") > keys.index(
        "notes_link_state_" + sieve_notes.LINK_STATES[-1])
    assert keys.index("notes_alias_resolved") < keys.index("notes_orphan")


def test_model_findings_new_kinds(tmp_path):
    vault = _write_va2(tmp_path / "vault")
    index = sieve_notes.index_vault(vault, explain=True, aliases=True)
    diagnose = sieve_notes.diagnose_vault(
        vault, aliases=True,
        checks=notes_check_words({"attachments": True,
                                  "duplicates": True}))
    model = notes_findings_model(diagnose, index)
    # the counts carry the two new kinds
    assert model["counts"]["unreferenced_attachment"] == 1
    assert model["counts"]["duplicate_note_content"] == 1
    # the duplicate row carries the group's paths and the checksum
    dups = [r for r in model["rows"]
            if r["kind"] == "duplicate_note_content"]
    assert len(dups) == 1
    assert dups[0]["name"] == VA2_DUP_SHA256
    assert dups[0]["paths"] == ["dup1.md", "dup2.md"]
    # the name cell joins the paths and the checksum; the other kinds
    # keep the name column they always had
    assert notes_finding_name_cell(dups[0]) == \
        "dup1.md, dup2.md / " + VA2_DUP_SHA256
    broken = [r for r in model["rows"]
              if r["kind"] == "broken_link"]
    assert notes_finding_name_cell(broken[0]) == "無い"
    orphan = [r for r in model["rows"] if r["kind"] == "orphan_note"][0]
    assert notes_finding_name_cell(orphan) is None
    # the row count is the request's 7
    assert len(model["rows"]) == 7


def test_model_export_site_tag_date_rows():
    # a return without the values carries no row
    rows = export_site_model.result_rows({"pages": 1, "files": ["a"]})
    keys = [k for k, _ in rows]
    assert "export_site_tag_pages" not in keys
    assert "export_site_date_pages" not in keys
    # the values ride after the embed block, before the math rows
    rows = export_site_model.result_rows(
        {"pages": 3, "files": ["a"], "tag_pages": 2, "date_pages": 0})
    d = dict(rows)
    assert d["export_site_tag_pages"] == 2
    assert d["export_site_date_pages"] == 0
    keys = [k for k, _ in rows]
    assert keys.index("export_site_tag_pages") > keys.index(
        "export_site_embed_" + sieve_notes.EXPORT_SITE_EMBED_STATES[-1])


def test_model_slides_speaker_rows():
    # keep: the return carries none of the values
    keep = sieve_notes_style = {"slides": 3, "split": "hr",
                                "path": "deck.slides.html"}
    rows = slides_model.result_rows(keep)
    keys = [k for k, _ in rows]
    for key in ("slides_speaker_with_notes", "slides_speaker_notes",
                "slides_notes_path", "slides_notes_sha256"):
        assert key not in keys
    # hide: the counts without the file
    hide = dict(keep, speaker_notes={"slides_with_notes": 2, "notes": 2})
    d = dict(slides_model.result_rows(hide))
    assert d["slides_speaker_with_notes"] == 2
    assert d["slides_speaker_notes"] == 2
    keys = [k for k, _ in slides_model.result_rows(hide)]
    assert "slides_notes_path" not in keys
    # split: the file name and the digest too
    split = dict(hide, notes_path="deck.notes.html",
                 notes_sha256="a" * 64)
    d = dict(slides_model.result_rows(split))
    assert d["slides_notes_path"] == "deck.notes.html"
    assert d["slides_notes_sha256"] == "a" * 64


def test_model_default_export_byte_identical(tmp_path):
    # with every choice at its default, the export carries no new
    # argument - the output stays byte-identical to the plain call
    vault = _write_va2(tmp_path / "vault")
    note = tmp_path / "n.md"
    note.write_bytes("# 甲\n\n本文 [[plan]]\n".encode("utf-8"))
    plain_dir = tmp_path / "plain"
    extra_dir = tmp_path / "extra"
    plain = sieve_notes.export_html(vault, "index.md", str(plain_dir))
    extra = sieve_notes.export_html(
        vault, "index.md", str(extra_dir),
        **export_html_model.call_args(False, False))
    assert plain.get("error") is None and extra.get("error") is None
    assert _sha256(plain_dir / "index.html") == \
        _sha256(extra_dir / "index.html")
    # the site lane: the manifest digest of the plain call matches
    site_plain = sieve_notes.export_vault(vault, str(tmp_path / "s1"))
    site_extra = sieve_notes.export_vault(
        vault, str(tmp_path / "s2"),
        **export_html_model.call_args(False, False))
    assert site_plain["manifest_sha256"] == site_extra["manifest_sha256"]
    # the slides lane: the deck bytes match
    dvault = _write_deck_vault(tmp_path / "deck")
    sl_plain = sieve_notes.export_slides(
        dvault, "deck.md", str(tmp_path / "sl1"))
    sl_extra = sieve_notes.export_slides(
        dvault, "deck.md", str(tmp_path / "sl2"),
        **export_html_model.call_args(False, False))
    assert _sha256(tmp_path / "sl1" / "deck.slides.html") == \
        _sha256(tmp_path / "sl2" / "deck.slides.html")
    assert sl_plain["sha256"] == sl_extra["sha256"]


# ---------------------------------------------------------------------------
# the Chapter 5 values, pinned on the installed engine
# ---------------------------------------------------------------------------

def test_chapter5_observations(tmp_path):
    vault = _write_va2(tmp_path / "vault")
    plain = sieve_notes.index_vault(vault, explain=True)
    assert {k: v for k, v in plain["totals"]["link_states"].items() if v} \
        == {"resolved": 1, "broken": 3}
    diagnose = sieve_notes.diagnose_vault(vault)
    assert {k: diagnose["counts"][k]
            for k in ("broken_link", "orphan_note")} == \
        {"broken_link": 3, "orphan_note": 3}
    aliased = sieve_notes.index_vault(vault, explain=True, aliases=True)
    assert aliased["totals"]["alias_resolved"] == 2
    assert {k: v for k, v in aliased["totals"]["link_states"].items()
            if v} == {"resolved": 2, "broken": 1, "fragment_missing": 1}
    diagnose = sieve_notes.diagnose_vault(
        vault, aliases=True,
        checks=notes_check_words({"attachments": True,
                                  "duplicates": True}))
    assert {k: v for k, v in diagnose["counts"].items() if v} == {
        "broken_link": 1, "fragment_missing": 1, "orphan_note": 3,
        "unreferenced_attachment": 1, "duplicate_note_content": 1}
    findings = [(f.get("note"), f.get("kind")) for f in
                diagnose["findings"]]
    assert len(findings) == 7
    dup = [f for f in diagnose["findings"]
           if f["kind"] == "duplicate_note_content"][0]
    assert dup["name"] == VA2_DUP_SHA256
    assert dup["paths"] == ["dup1.md", "dup2.md"]


def test_chapter5_export_pages(tmp_path):
    vt = _write_vt(tmp_path / "vt")
    r = sieve_notes.export_vault(vt, str(tmp_path / "out-t"),
                                 tag_pages=True)
    assert r.get("tag_pages") == 2
    vd = _write_vd(tmp_path / "vd")
    r = sieve_notes.export_vault(vd, str(tmp_path / "out-d"),
                                 date_pages=True)
    assert r.get("date_pages") == 2


def test_chapter5_speaker_notes(tmp_path):
    vault = _write_deck_vault(tmp_path / "deck")
    split = sieve_notes.export_slides(
        vault, "deck.md", str(tmp_path / "s1"), speaker_notes="split")
    assert split.get("slides") == 3
    assert split.get("speaker_notes") == \
        {"slides_with_notes": 2, "notes": 2}
    assert split.get("notes_path") == "deck.notes.html"
    assert re.fullmatch(r"[0-9a-f]{64}", split.get("notes_sha256") or "")
    hide = sieve_notes.export_slides(
        vault, "deck.md", str(tmp_path / "s2"), speaker_notes="hide")
    assert "notes_path" not in hide
    assert hide.get("speaker_notes") == \
        {"slides_with_notes": 2, "notes": 2}
    keep = sieve_notes.export_slides(
        vault, "deck.md", str(tmp_path / "s3"))
    assert "speaker_notes" not in keep


def test_chapter5_theme(tmp_path):
    vault = _write_va2(tmp_path / "vault")
    plain_dir = tmp_path / "t1"
    dark_dir = tmp_path / "t2"
    sieve_notes.export_html(vault, "index.md", str(plain_dir))
    sieve_notes.export_html(vault, "index.md", str(dark_dir),
                            theme="dark")
    style = re.compile(r"<style>(.*?)</style>", re.S)
    plain_style = style.search(
        (plain_dir / "index.html").read_text(encoding="utf-8")).group(1)
    dark_style = style.search(
        (dark_dir / "index.html").read_text(encoding="utf-8")).group(1)
    # the fixed default style, with the dark override appended after it
    assert len(plain_style) == 667
    assert dark_style.startswith(plain_style)
    assert len(dark_style) > len(plain_style)
    bogus = sieve_notes.export_html(vault, "index.md",
                                    str(tmp_path / "t3"), theme="bogus")
    assert bogus.get("error") == "invalid_arguments"


# ---------------------------------------------------------------------------
# the GUI: the notes page's new checks (real clicks, the real engine)
# ---------------------------------------------------------------------------

def test_gui_notes_new_checks(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "vault")
    win = _notes_window(tmp_path)
    win.show()
    page = win.notes_page
    try:
        # one checkbox per diagnose check word, all off, plus the
        # aliases checkbox; the 2.12.0 attribute rides the row's first
        assert page.notes_markdown_cb.isChecked() is False
        assert page.notes_aliases_cb.isChecked() is False
        states = {w: cb.isChecked()
                  for w, cb in page._notes_check_cbs.items()}
        assert states == {w: False for w in sieve_notes.DIAGNOSE_CHECKS}
        assert notes_check_words(states) == ()
        # the plain run keeps the seven rows
        page.notes_input_edit.setText(str(vault))
        _click(app, page.notes_run_button)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        rows = _pairs(page.notes_counts_table)
        kinds = [k for k, _ in rows]
        for word in ("unreferenced_attachment", "duplicate_note_content"):
            assert "notes_kind_" + word not in kinds
        assert "notes_alias_resolved" not in [
            k for k, _ in _pairs(page.notes_totals_table)]

        # the aliases and the two new checks on: the overview carries
        # the alias-resolved row, the counts carry the two kinds and
        # the findings table shows the group beside the checksum
        _click(app, page.notes_aliases_cb)
        _click(app, page._notes_check_cbs["attachments"])
        _click(app, page._notes_check_cbs["duplicates"])
        _click(app, page.notes_run_button)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        totals = dict(_pairs(page.notes_totals_table))
        assert totals[tr("ja", "notes_alias_resolved")] == "2"
        counts = dict(_pairs(page.notes_counts_table))
        assert counts[tr("ja", "notes_kind_unreferenced_attachment")] \
            == "1"
        assert counts[tr("ja", "notes_kind_duplicate_note_content")] \
            == "1"
        cells = _table_cells(page.notes_findings_table)
        assert ("dup1.md", "0", "duplicate_note_content", "dup1.md, "
                "dup2.md / " + VA2_DUP_SHA256, "") in cells

        # the choices ride the settings: a second window on the same
        # store restores them
        win2 = _notes_window(tmp_path)
        page2 = win2.notes_page
        try:
            assert page2.notes_aliases_cb.isChecked() is True
            assert page2._notes_check_cbs["attachments"].isChecked() \
                is True
            assert page2._notes_check_cbs["duplicates"].isChecked() \
                is True
            assert page2._notes_check_cbs["markdown"].isChecked() \
                is False
        finally:
            win2.close()

        # the vault stays byte for byte
        assert _vault_hashes(vault) == _vault_hashes(_write_va2(
            tmp_path / "vault-ref"))
    finally:
        win.close()


def test_gui_notes_graph_aliases_choice(tmp_path, monkeypatch):
    """The graph run carries the aliases choice the same way."""
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "vault")
    win = _notes_window(tmp_path)
    win.show()
    page = win.notes_page
    try:
        page.notes_input_edit.setText(str(vault))
        _click(app, page.notes_aliases_cb)
        # the graph tab is the third tab
        page.notes_tabs.setCurrentIndex(2)
        _click(app, page.notes_draw_button)
        assert _pump(lambda: page.notes_draw_button.isEnabled())
        # the graph text view shows the engine's own output
        out = page._notes_graph_output_text
        assert isinstance(out, str) and out
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the GUI: the export page's four new choices
# ---------------------------------------------------------------------------

def test_gui_export_page_choices(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    import sieve_tray_export_html as export_html_model
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vt(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # the combo carries the engine's own words with the per-word
        # display names, starting on the engine's own default
        words = [page.export_site_theme_combo.itemData(i)
                 for i in range(page.export_site_theme_combo.count())]
        assert words == list(sieve_notes.EXPORT_THEMES)
        assert page.export_site_theme_combo.currentData() == \
            export_html_model.theme_default_word()
        assert page.export_site_theme_combo.currentText() == \
            tr("ja", "export_theme_default")
        for cb in (page.export_site_aliases_cb,
                   page.export_site_tag_pages_cb,
                   page.export_site_date_pages_cb):
            assert cb.isChecked() is False

        # the tag pages on: the check runs and the table carries the
        # tag-page count
        page.export_site_vault_edit.setText(str(vault))
        _click_box(app, page.export_site_tag_pages_cb)
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_site_tag_pages")] == "2"

        # a changed choice voids the check (the re-confirmation rule)
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()
        _click_box(app, page.export_site_date_pages_cb)
        assert page.export_site_result_table.rowCount() == 0
        assert not page.export_site_run_button.isEnabled()
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_site_tag_pages")] == "2"
        # the vt vault carries no dated note - the count row reads 0
        assert rows[tr("ja", "export_site_date_pages")] == "0"

        # the theme on: the export writes and the pages carry the dark
        # override; the digest still matches the check's
        page.export_site_theme_combo.setCurrentIndex(
            list(sieve_notes.EXPORT_THEMES).index("dark"))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        written = (out / "a.html").read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", written, re.S).group(1)
        assert len(style) > 667

        # the choices ride the settings: a second window restores them
        win2 = _export_window(tmp_path, vault)
        page2 = win2.export_site_page
        try:
            assert page2.export_site_theme_combo.currentData() == "dark"
            assert page2.export_site_aliases_cb.isChecked() is False
            assert page2.export_site_tag_pages_cb.isChecked() is True
            assert page2.export_site_date_pages_cb.isChecked() is True
        finally:
            win2.close()
        assert _vault_hashes(vault) == _vault_hashes(_write_vt(
            tmp_path / "vault-ref"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the GUI: the slides page's speaker notes
# ---------------------------------------------------------------------------

def test_gui_slides_speaker_notes(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    import sieve_tray_export_html as export_html_model
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_deck_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.slides_page
    out = tmp_path / "slides"
    try:
        # the combos carry the engine's own words with the per-word
        # display names, starting on the engine's own defaults
        words = [page.slides_speaker_combo.itemData(i)
                 for i in range(page.slides_speaker_combo.count())]
        assert words == list(sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES)
        assert page.slides_speaker_combo.currentData() == \
            export_html_model.speaker_notes_default_word()
        assert page.slides_theme_combo.currentData() == \
            export_html_model.theme_default_word()
        assert page.slides_aliases_cb.isChecked() is False
        assert page.slides_open_notes_button.isEnabled() is False

        # the split export: the notes file rides the export, the table
        # carries the counts and the file name, and nothing opens on
        # its own - the open waits for its own click
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        page.slides_vault_edit.setText(str(vault))
        page.slides_note_edit.setText("deck")
        page.slides_speaker_combo.setCurrentIndex(
            list(sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES)
            .index("split"))
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.slides_outdir_button)
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        assert len(opened) == 0
        rows = dict(_pairs(page.slides_result_table))
        assert rows[tr("ja", "slides_speaker_with_notes")] == "2"
        assert rows[tr("ja", "slides_speaker_notes")] == "2"
        assert rows[tr("ja", "slides_notes_path")] == "deck.notes.html"
        notes_file = out / "deck.notes.html"
        assert notes_file.exists()
        assert page.slides_open_notes_button.isEnabled() is True

        # the open: its own click only
        _click(app, page.slides_open_notes_button)
        assert _pump(lambda: len(opened) == 1)
        assert Path(opened[0]).resolve() == notes_file.resolve()

        # keep: no notes file, the button goes dark again.  The open
        # buttons stay enabled from the first export, so disable them
        # before the re-export and pump for the re-enable (the table
        # re-fills before it).
        page.slides_open_slides_button.setEnabled(False)
        page.slides_open_notes_button.setEnabled(False)
        page.slides_speaker_combo.setCurrentIndex(
            list(sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES).index("keep"))
        (out / "deck.slides.html").unlink()
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        rows = dict(_pairs(page.slides_result_table))
        assert tr("ja", "slides_speaker_with_notes") not in rows
        assert page.slides_open_notes_button.isEnabled() is False

        # the choices ride the settings
        win2 = _export_window(tmp_path, vault)
        page2 = win2.slides_page
        try:
            assert page2.slides_speaker_combo.currentData() == "keep"
            assert page2.slides_theme_combo.currentData() == \
                export_html_model.theme_default_word()
            assert page2.slides_aliases_cb.isChecked() is False
        finally:
            win2.close()
        assert _vault_hashes(vault) == _vault_hashes(_write_deck_vault(
            tmp_path / "vault-ref"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the GUI: the editor's theme and alias choices, and the materials
# page's alias resolution
# ---------------------------------------------------------------------------

def test_gui_editor_theme_and_aliases(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    import sieve_tray_export_html as export_html_model
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "vault")
    out = tmp_path / "html"
    win = _editor_window(tmp_path, vault)
    win.show()
    page = win.editor_page
    try:
        page.open_note_relpath("index.md")
        assert _pump(lambda: page._current_editor() is not None)
        # the theme combo and the alias check sit on the export panel,
        # on the engine's own defaults
        assert page.html_theme_combo.currentData() == \
            export_html_model.theme_default_word()
        assert page.html_aliases_cb.isChecked() is False

        # the default export stays byte-identical to the plain call
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.html_button)
        assert not page.export_panel.isHidden()
        _click(app, page.html_dir_button)
        assert page.html_export_button.isEnabled()
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_export_button.isEnabled())
        plain_dir = tmp_path / "plain"
        sieve_notes.export_html(vault, "index.md", str(plain_dir))
        assert _sha256(out / "index.html") == \
            _sha256(plain_dir / "index.html")

        # the dark export: the written style carries the override
        out2 = tmp_path / "html-dark"
        page.html_theme_combo.setCurrentIndex(
            list(sieve_notes.EXPORT_THEMES).index("dark"))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(lambda *a, **k: str(out2)))
        _click(app, page.html_dir_button)
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_export_button.isEnabled()
                     and (out2 / "index.html").exists())
        dark_style = re.search(
            r"<style>(.*?)</style>",
            (out2 / "index.html").read_text(encoding="utf-8"),
            re.S).group(1)
        assert len(dark_style) > 667

        # the choices ride the settings
        win2 = _editor_window(tmp_path, vault)
        page2 = win2.editor_page
        try:
            assert page2.html_theme_combo.currentData() == "dark"
            assert page2.html_aliases_cb.isChecked() is False
        finally:
            win2.close()
        assert _vault_hashes(vault) == _vault_hashes(_write_va2(
            tmp_path / "vault-ref"))
    finally:
        win.close()


def test_gui_pack_aliases(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_storage import Storage
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "vault")
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("pack")
    page = win.pack_page
    try:
        assert page.pack_aliases_cb.isChecked() is False
        page.pack_vault_edit.setText(str(vault))
        page.pack_roots_edit.setPlainText("index.md")
        # off: the plain build, the receipt carries no aliases flag
        _click(app, page.pack_run_button)
        assert _pump(lambda: page.pack_copy_button.isEnabled())
        receipt = page._last_receipt
        assert receipt is not None
        assert receipt["selection"].get("aliases") is not True

        # on: the alias links resolve into the selection (the copy
        # button stays enabled from the first build, so disable it and
        # pump for the re-enable - the receipt lands before it)
        page.pack_copy_button.setEnabled(False)
        _click_box(app, page.pack_aliases_cb)
        _click(app, page.pack_run_button)
        assert _pump(lambda: page.pack_copy_button.isEnabled())
        receipt = page._last_receipt
        assert receipt["selection"].get("aliases") is True
        assert _vault_hashes(vault) == _vault_hashes(_write_va2(
            tmp_path / "vault-ref"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the registration, the i18n completeness and the public-text watch
# ---------------------------------------------------------------------------

def test_registration_i18n_word_completeness():
    # the page registration stays the 30-row table
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 40
    keys = [d["key"] for d in gui.PAGE_DEFS]
    for key in ("notes", "editor", "pack", "export_site", "slides"):
        assert key in keys

    # every engine word carries a display name in both languages
    from sieve_tray_i18n import STRINGS, tr
    for lang in ("ja", "en"):
        for word in sieve_notes.EXPORT_THEMES:
            key = export_html_model.theme_key(word)
            assert tr(lang, key) != key
        for word in sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES:
            key = export_html_model.speaker_notes_key(word)
            assert tr(lang, key) != key
        for word in sieve_notes.DIAGNOSE_CHECKS:
            key = "notes_check_" + word
            assert tr(lang, key) != key
            assert tr(lang, key + "_tooltip") != key + "_tooltip"
        # the result rows and the shared alias check ride both
        for key in ("notes_alias_resolved", "aliases_resolve_cb",
                    "aliases_resolve_tooltip", "export_theme_label",
                    "export_theme_tooltip", "export_site_tag_pages",
                    "export_site_date_pages", "slides_speaker_label",
                    "slides_speaker_tooltip", "slides_speaker_keep",
                    "slides_speaker_hide", "slides_speaker_split",
                    "slides_speaker_with_notes", "slides_speaker_notes",
                    "slides_notes_path", "slides_notes_sha256",
                    "slides_open_notes_button",
                    "slides_open_notes_tooltip"):
            assert tr(lang, key) != key
        # ja and en carry the same key set
        assert set(STRINGS["en"]) == set(STRINGS["ja"])

    # the docs and the READMEs carry the release
    for name in ("notes-page.md", "editor-page.md", "export-page.md",
                 "slides-page.md", "pack-page.md"):
        text = (REPO_ROOT / "docs" / name).read_text(encoding="utf-8")
        assert "2.18.0" in text, name
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [2.18.0]" in changelog

    # the public-text watch passes on the whole tree
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# the distribution smoke: the wheel carries the new controls
# ---------------------------------------------------------------------------

SL_SMOKE_SCRIPT = """\
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
out = {"rows": len(gui.PAGE_DEFS),
       "notes_aliases_cb": hasattr(win.notes_page, "notes_aliases_cb"),
       "notes_check_cbs": len(win.notes_page._notes_check_cbs),
       "site_theme_combo": hasattr(win.export_site_page,
                                   "export_site_theme_combo"),
       "site_tag_cb": hasattr(win.export_site_page,
                              "export_site_tag_pages_cb"),
       "site_date_cb": hasattr(win.export_site_page,
                               "export_site_date_pages_cb"),
       "slides_speaker_combo": hasattr(win.slides_page,
                                       "slides_speaker_combo"),
       "slides_theme_combo": hasattr(win.slides_page,
                                     "slides_theme_combo"),
       "slides_open_notes": hasattr(win.slides_page,
                                    "slides_open_notes_button"),
       "editor_theme_combo": hasattr(win.editor_page,
                                     "html_theme_combo"),
       "pack_aliases_cb": hasattr(win.pack_page, "pack_aliases_cb")}
win.close()
print(json.dumps(out))
"""


def test_wheel_carries_new_controls(tmp_path):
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
    staging = tmp_path / "staging"
    staging.mkdir()
    _stage_smoke_modules(staging)
    proc = subprocess.run(
        [str(py), "-c", SL_SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["rows"] == 40
    assert out["notes_aliases_cb"] is True
    assert out["notes_check_cbs"] == len(sieve_notes.DIAGNOSE_CHECKS)
    assert out["site_theme_combo"] is True
    assert out["site_tag_cb"] is True
    assert out["site_date_cb"] is True
    assert out["slides_speaker_combo"] is True
    assert out["slides_theme_combo"] is True
    assert out["slides_open_notes"] is True
    assert out["editor_theme_combo"] is True
    assert out["pack_aliases_cb"] is True
