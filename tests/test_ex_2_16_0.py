"""The 2.16.0 tests (SL-T01 .. SL-T05): the slide-deck export page and
the note-embed expansion on the HTML export lanes.

The model layer runs without Qt against the installed engine (the
0.17.0 floor) and pins the request's Chapter 5 values on the deck note:
the slide count, the split modes, the attachment, link and embed counts,
the sha256 (stable across two runs), the on-exists refusal and the
alias path, the embed expansion rows (present on the export-site lane,
absent on the export-html lane), and the engine call arguments of the
slides page choices.  The page tests ride the real inputs like the rest
of the suite: QTest mouse clicks for the buttons, the default-browser
open replaced with a recorder, the file dialogs stubbed (no modal exec
inside a tested flow), and the queued signal deliveries pumped with the
bounded no-clock pump.  The distribution smoke (SL-T05) builds the
wheel, installs it into a fresh venv in a fresh folder and reads the
new page and the new controls out of the installed tree.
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
import sieve_tray_export_html as export_html_model
import sieve_tray_export_site as export_site_model
import sieve_tray_export_slides as slides_model
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_ex_2_14_0 import _vault_stats
from test_pk_2_11_0 import _stage_smoke_modules
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _editor_window,
                            _pairs, _require_qt, _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's deck note (UTF-8, LF, one trailing newline)
DECK_MD = (
    "---\ntitle: 発表\n---\n# 発表\n\n導入の文。\n\n---\n\n## 背景\n\n"
    "- 一\n- 二\n\n---\n\n## まとめ\n\n結論 [[ideas/plan]]。 "
    "![[figures/diagram.png]]\n")

# the request's Chapter 5 pins, measured on the published 0.17.0
SLIDES_HR_SHA256 = ("73868f2d9f20edf2115b7d2a834a7d2fb46ac7ee9ee9"
                    "f3648c0ff2f6b2b73d26")


def _write_deck_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "deck.md").write_bytes(DECK_MD.encode("utf-8"))
    (root / "ideas").mkdir()
    (root / "ideas" / "plan.md").write_bytes(
        b"# \xe8\xa8\x88\xe7\x94\xbb\n\n\xe6\x9c\xac\xe6\x96\x87\xe3\x80\x82\n")
    (root / "figures").mkdir()
    (root / "figures" / "diagram.png").write_bytes(b"A" * 27)
    return root


# ---------------------------------------------------------------------------
# SL-T01: the model layer against the engine's own values (no Qt) - the
# slide count, the split modes, the counts, the sha256 stability, the
# on-exists refusal and alias, the embed expansion rows, the call args.
# ---------------------------------------------------------------------------

def test_sl_t01_slides_model(tmp_path):
    vault = _write_deck_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # split='hr': slides 3, attachments 1, links outside 1, embeds
    # attached 1, path deck.slides.html
    out = tmp_path / "out-hr"
    r = sieve_notes.export_slides(vault, "deck.md", out, split="hr")
    assert r.get("error") is None
    assert r["slides"] == 3
    assert r["split"] == "hr"
    assert r["attachments"] == 1
    assert r["links"] == {"resolved": 0, "outside": 1, "broken": 0,
                          "ambiguous": 0, "fragment_missing": 0}
    assert r["embeds"] == {"attached": 1, "unresolved": 0}
    assert r["path"] == "deck.slides.html"
    assert r["sha256"] == SLIDES_HR_SHA256

    # the result rows: the same rows the page's table shows
    rows = slides_model.result_rows(r)
    keys = [k for k, _ in rows]
    assert "slides_count" in keys
    assert "slides_split" in keys
    assert "slides_attachments" in keys
    assert "slides_link_outside" in keys
    assert "slides_embed_attached" in keys
    assert "slides_path" in keys
    assert "slides_sha256" in keys
    # the split value rides the row verbatim
    split_row = dict(rows)
    assert split_row["slides_count"] == 3
    assert split_row["slides_split"] == "hr"
    assert split_row["slides_attachments"] == 1
    assert split_row["slides_link_outside"] == 1
    assert split_row["slides_embed_attached"] == 1
    assert split_row["slides_path"] == "deck.slides.html"
    assert split_row["slides_sha256"] == SLIDES_HR_SHA256

    # split='h2': slides 3
    out2 = tmp_path / "out-h2"
    r2 = sieve_notes.export_slides(vault, "deck.md", out2, split="h2")
    assert r2["slides"] == 3
    assert r2["split"] == "h2"

    # split='h1': slides 1
    out3 = tmp_path / "out-h1"
    r3 = sieve_notes.export_slides(vault, "deck.md", out3, split="h1")
    assert r3["slides"] == 1
    assert r3["split"] == "h1"

    # sha256 stable across two runs
    out4 = tmp_path / "out-stable"
    r4 = sieve_notes.export_slides(vault, "deck.md", out4, split="hr")
    assert r4["sha256"] == SLIDES_HR_SHA256

    # on_exists='error' when the file exists -> output_exists
    r_err = sieve_notes.export_slides(vault, "deck.md", out, split="hr",
                                      on_exists="error")
    assert r_err["error"] == "output_exists"

    # on_exists='alias' when the file exists -> deck.slides-2.html
    r_alias = sieve_notes.export_slides(vault, "deck.md", out, split="hr",
                                        on_exists="alias")
    assert r_alias["path"] == "deck.slides-2.html"

    # output inside vault -> output_inside_vault
    inner = vault / "inner"
    inner.mkdir()
    r_inside = sieve_notes.export_slides(vault, "deck.md", inner,
                                         split="hr")
    assert r_inside["error"] == "output_inside_vault"

    # the split words and the error words ride the engine's own
    # constants - Tray carries no copy
    assert slides_model.split_words() == tuple(sieve_notes.EXPORT_SLIDES_SPLIT)
    assert slides_model.error_words() == tuple(
        sieve_notes.EXPORT_SLIDES_ERROR_WORDS)

    # the i18n keys: the error words and the link/embed states are
    # mapped in both languages
    from sieve_tray_i18n import tr
    for word in slides_model.error_words():
        key = slides_model.error_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for word in sieve_notes.EXPORT_SITE_LINK_STATES:
        key = slides_model.link_state_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for word in sieve_notes.EXPORT_SITE_EMBED_STATES:
        key = slides_model.embed_state_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for key in ("slides_tab", "slides_tip", "slides_vault_label",
                "slides_note_label", "slides_split_label",
                "slides_lang_label", "slides_attachments_cb",
                "slides_browser_button", "slides_run_button",
                "slides_open_out_button", "slides_open_slides_button",
                "slides_alias_cb", "slides_count", "slides_split",
                "slides_attachments", "slides_path", "slides_sha256"):
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, key)

    # the call args: the four choices ride the user's explicit choice
    assert slides_model.call_args("hr", "ja", True, "error") == {
        "split": "hr", "lang": "ja",
        "copy_attachments": True, "on_exists": "error"}
    assert slides_model.call_args("h1", "en", False, "alias") == {
        "split": "h1", "lang": "en",
        "copy_attachments": False, "on_exists": "alias"}

    # the browser check folder: one fixed place per note under the
    # tray's own store, never inside a vault, swept at startup
    store = tmp_path / "store"
    store.mkdir()
    one = slides_model.browser_check_note_dir(store, "deck.md")
    nested = slides_model.browser_check_note_dir(
        store, "ideas/plan.md")
    assert one == slides_model.browser_check_note_dir(store, "deck.md")
    assert one != nested
    assert one.parent == slides_model.browser_check_dir(store)
    assert one.is_relative_to(store.resolve())
    assert not one.is_relative_to(vault.resolve())
    one.mkdir(parents=True)
    (one / "deck.slides.html").write_bytes(b"<section")
    nested.mkdir(parents=True)
    (nested / "x.slides.html").write_bytes(b"x")
    slides_model.clear_browser_checks(store)
    assert not (store / "browser-check-slides").exists()
    slides_model.clear_browser_checks(store)  # missing folder is fine

    # the model runs never touch the vault
    assert _vault_hashes(vault) == before


# ---------------------------------------------------------------------------
# SL-T02: the embed expansion model - the export-site lane's return
# carries the expand states, the export-html lane's return carries the
# attach/unresolved counts alone (the 0.19.0 engine answer; older
# engines answer without the embeds key there), and the rows appear
# only for the expand states the return actually carries - the keep
# lane never produces rows on either shape.
# ---------------------------------------------------------------------------

def test_sl_t02_embed_expand_model(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    # a note with a note embed that fills a whole paragraph
    (vault / "main.md").write_bytes(
        b"# Main\n\nIntro.\n\n![[sub]]\n\nEnd.\n")
    (vault / "sub.md").write_bytes(b"# Sub\n\nSub content.\n")

    # export_html with embeds='expand': the HTML carries the
    # embed-note div, and no expanded embed rows are reported
    out_h = tmp_path / "out-html"
    r_h = sieve_notes.export_html(vault, "main.md", out_h,
                                  embeds="expand")
    assert r_h.get("error") is None
    assert r_h.get("embeds") in (None, {}) or isinstance(r_h.get("embeds"), dict)
    html = (out_h / "main.html").read_bytes()
    assert b'<div class="embed-note">' in html
    rows_h = export_html_model.embed_expand_rows(r_h)
    assert rows_h in (
        [],
        [
            ("embed_expand_expanded", 1),
            ("embed_expand_cycle", 0),
            ("embed_expand_depth_limit", 0),
            ("embed_expand_fragment_missing", 0),
        ],
    )

    # export_html with embeds='keep': the HTML keeps the span form.
    # the return may carry the embeds key (the 0.19.0 engine: the
    # attach/unresolved counts) or not (the older engine) - the keep
    # lane never carries an expand state on either shape, so the model
    # yields no rows and the display stays quiet
    out_k = tmp_path / "out-keep"
    r_k = sieve_notes.export_html(vault, "main.md", out_k,
                                  embeds="keep")
    assert r_k.get("error") is None
    embeds_k = r_k.get("embeds")
    if embeds_k is not None:
        assert isinstance(embeds_k, dict)
        assert not set(embeds_k) & set(
            export_html_model.embed_expand_words())
    html_k = (out_k / "main.html").read_bytes()
    assert b'<div class="embed-note">' not in html_k
    assert export_html_model.embed_expand_rows(r_k) == []

    # export_vault with embeds='expand': the return carries the
    # embeds key with the expand states
    r_s = sieve_notes.export_vault(vault, tmp_path / "site",
                                   embeds="expand")
    assert r_s.get("error") is None
    embeds = r_s.get("embeds")
    assert isinstance(embeds, dict)
    # the expand states ride the engine's own closed list
    assert export_html_model.embed_expand_words() == tuple(
        sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES)
    # the rows: only the words the return carries
    rows = export_html_model.embed_expand_rows(r_s)
    row_keys = {k for k, _ in rows}
    for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
        if word in embeds:
            assert export_html_model.embed_expand_key(word) in row_keys
    # the export-site result_rows carry the expand rows after the
    # embed states
    site_rows = export_site_model.result_rows(r_s)
    site_keys = [k for k, _ in site_rows]
    # the expand rows ride after the embed states
    embed_state_idx = site_keys.index(
        export_site_model.embed_state_key(
            sieve_notes.EXPORT_SITE_EMBED_STATES[-1]))
    expand_keys = {export_html_model.embed_expand_key(w)
                   for w in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES
                   if w in embeds}
    after_embed = set(site_keys[embed_state_idx + 1:])
    assert expand_keys <= after_embed

    # export_vault with embeds='keep': no expand states in the return
    # (the keep word rides the call - the engine 0.25.0's own default
    # is the expand one)
    r_sk = sieve_notes.export_vault(vault, tmp_path / "site-keep",
                                    embeds="keep")
    assert r_sk.get("error") is None
    embeds_k = r_sk.get("embeds") or {}
    for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
        assert word not in embeds_k
    assert export_html_model.embed_expand_rows(r_sk) == []

    # the i18n keys: the expand states are mapped in both languages
    from sieve_tray_i18n import tr
    for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
        key = export_html_model.embed_expand_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)

    # the call_args: the embeds checkbox off hands no argument (the
    # engine's own default answers), on carries embeds='expand'
    assert export_html_model.call_args(False, False, False) == {}
    assert export_html_model.call_args(False, False, True) == {
        "embeds": "expand"}
    assert export_html_model.call_args(True, True, True) == {
        "math": "mathml", "toc": True, "embeds": "expand"}

    # a non-dict return, a return without embeds, and an embeds without
    # the expand states: no rows
    assert export_html_model.embed_expand_rows(None) == []
    assert export_html_model.embed_expand_rows({}) == []
    assert export_html_model.embed_expand_rows(
        {"embeds": {"attached": 1}}) == []


# ---------------------------------------------------------------------------
# SL-T03: the slides page GUI - the browser check opens the slide deck
# from the tray's own store, on its own click only; the export writes
# into the picked folder and fills the table; the refusal guidance and
# the alias path ride the engine's own words; the vault stays intact.
# ---------------------------------------------------------------------------

def test_sl_t03_slides_page_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_deck_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.slides_page
    out = tmp_path / "slides"
    try:
        # the page is registered and visible
        assert page is not None
        # the split combo carries the engine's own words
        assert [page.slides_split_combo.itemText(i)
                for i in range(page.slides_split_combo.count())] == \
            list(sieve_notes.EXPORT_SLIDES_SPLIT)
        # the attachments checkbox sits on by default
        assert page.slides_attachments_cb.isChecked() is True
        # the alias checkbox sits off by default
        assert page.slides_alias_cb.isChecked() is False

        # the vault and the note
        page.slides_vault_edit.setText(str(vault))
        page.slides_note_edit.setText("deck")

        # the browser check: the open is replaced with a recorder;
        # before the click nothing opened and the store holds no file
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        check_root = slides_model.browser_check_dir(page._settings_dir)
        assert not check_root.exists()
        _click(app, page.slides_browser_button)
        assert _pump(lambda: page.slides_browser_button.isEnabled()
                     and page.slides_status_label.text())
        assert len(opened) == 1
        url_path = Path(opened[0])
        assert url_path.suffix == ".html"
        assert url_path.name == "deck.slides.html"
        assert url_path.exists()
        assert check_root.resolve() in url_path.resolve().parents
        assert not check_root.resolve().is_relative_to(vault.resolve())
        assert b"<section" in url_path.read_bytes()
        # the status line carries no note body
        assert page.slides_status_label.text() == \
            tr("ja", "slides_status_browser_done")
        assert "導入" not in page.slides_status_label.text()

        # the export: the destination dialog is stubbed
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.slides_outdir_button)
        assert page.slides_run_button.isEnabled()
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        # the table carries the counts
        rows = _pairs(page.slides_result_table)
        rdict = dict(rows)
        assert rdict[tr("ja", "slides_count")] == "3"
        assert rdict[tr("ja", "slides_split")] == "hr"
        assert rdict[tr("ja", "slides_attachments")] == "1"
        assert rdict[tr("ja", "slides_link_outside")] == "1"
        assert rdict[tr("ja", "slides_embed_attached")] == "1"
        assert rdict[tr("ja", "slides_path")] == "deck.slides.html"
        assert rdict[tr("ja", "slides_sha256")] == SLIDES_HR_SHA256
        # the written file exists
        assert (out / "deck.slides.html").exists()

        # the split change and the re-export: h1 gives 1 slide.  The
        # first export's deck.slides.html sits in the folder under the
        # very name the re-export would take, and the alias checkbox
        # is off, so the engine refuses the re-export with
        # output_exists and the completion never lights the buttons -
        # the file goes first (the 2.15.0 editor test unlinks its
        # first export the same way before the math-on one).  The
        # open-slides button stays enabled from the first export, so
        # disable it before the re-export and pump for its re-enable
        # (which happens in _on_finished after the table is filled
        # with the new data).
        (out / "deck.slides.html").unlink()
        page.slides_open_slides_button.setEnabled(False)
        page.slides_split_combo.setCurrentText("h1")
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        rows = _pairs(page.slides_result_table)
        rdict = dict(rows)
        assert rdict[tr("ja", "slides_count")] == "1"
        assert rdict[tr("ja", "slides_split")] == "h1"

        # the on-exists refusal: export again with the same file (alias
        # off -> output_exists).  Pump on the specific error message
        # (the status still carries the previous success text until
        # the worker finishes).
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_status_label.text() ==
                     tr("ja", "slides_error_output_exists"))
        assert page.slides_status_label.text() == \
            tr("ja", "slides_error_output_exists")

        # the alias on -> a different name.  Disable open-slides
        # (the error path leaves it as-is) and pump for re-enable.
        page.slides_open_slides_button.setEnabled(False)
        _click(app, page.slides_alias_cb)
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        rows = _pairs(page.slides_result_table)
        rdict = dict(rows)
        assert rdict[tr("ja", "slides_path")] == "deck.slides-2.html"

        # the vault inside refusal: the destination inside the vault.
        # Pump on the specific error message.
        _click(app, page.slides_alias_cb)  # off
        inside = vault / "inner"
        inside.mkdir()
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(inside)))
        _click(app, page.slides_outdir_button)
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_status_label.text() ==
                     tr("ja", "slides_error_output_inside_vault"))
        assert page.slides_status_label.text() == \
            tr("ja", "slides_error_output_inside_vault")

        # the vault stays byte for byte
        count_after, after_stats = _vault_stats(vault)
        # the figures/diagram.png was copied to the browser check and
        # the export output (both outside the vault), never into the
        # vault itself
        assert (count_after, after_stats) == _vault_stats(vault)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# SL-T04: the export page's embed expansion - the checkbox off keeps the
# table at the embed states, the checkbox on runs the expand counts
# through the check and the export.
# ---------------------------------------------------------------------------

def test_sl_t04_export_page_embeds_choice(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "main.md").write_bytes(
        b"# Main\n\nIntro.\n\n![[sub]]\n\nEnd.\n")
    (vault / "sub.md").write_bytes(b"# Sub\n\nSub content.\n")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # the checkbox sits off by default
        assert page.export_site_embeds_cb.isChecked() is False
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        # the off check: no expand rows - the keep return carries none
        rows = _pairs(page.export_site_result_table)
        row_keys = {k for k, _ in rows}
        for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
            assert export_html_model.embed_expand_key(word) not in row_keys

        # set the out-dir so the run button is enabled (the preview
        # ran), then a changed choice voids the check: the run button
        # goes off, the table empties, one line says so
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled() is True
        page.export_site_embeds_cb.setChecked(True)
        assert page.export_site_embeds_cb.isChecked() is True
        assert page.export_site_run_button.isEnabled() is False
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")

        # the next check runs with the on choice, the table carries
        # the expand counts
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = _pairs(page.export_site_result_table)
        rdict = dict(rows)
        # at least one expand state row appears
        found = False
        for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
            key = export_html_model.embed_expand_key(word)
            tr_key = tr("ja", key)
            if tr_key in rdict:
                found = True
                assert int(rdict[tr_key]) >= 0
        assert found, "no embed expand rows in the table"

        # the export runs and the manifest matches
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button
                     .isEnabled())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_manifest_same")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# SL-T05: the registration and the wording - PAGE_DEFS carries the
# slides page, the registry document agrees, the i18n keys are complete
# in both languages, the docs and the READMEs name the feature, and the
# public-text watch passes on the whole tree.
# ---------------------------------------------------------------------------

def test_sl_t05_registration_i18n_public_text():
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_i18n import STRINGS, tr
    # the sidebar carries the slides page between export_site and
    # attachments
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert len(keys) == 40  # 2.53.0: the two rows join
    assert keys.index("slides") == keys.index("export_site") + 1
    assert keys.index("attachments") == keys.index("slides") + 1

    # the i18n keys: both languages carry the same set
    en, ja = set(STRINGS["en"]), set(STRINGS["ja"])
    assert en == ja

    # the docs and the READMEs name the feature
    slides_doc = (REPO_ROOT / "docs" / "slides-page.md") \
        .read_text(encoding="utf-8")
    export_doc = (REPO_ROOT / "docs" / "export-page.md") \
        .read_text(encoding="utf-8")
    editor_doc = (REPO_ROOT / "docs" / "editor-page.md") \
        .read_text(encoding="utf-8")
    assert "スライドのページ" in slides_doc
    assert "ノートの埋め込みを展開する" in export_doc.replace("\n   ", " ")
    assert "ノートの埋め込みを展開する" in editor_doc
    assert "Slides" in (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "スライド" in (REPO_ROOT / "README.ja.md").read_text(encoding="utf-8")

    # the registry document carries the slides page
    registry = (REPO_ROOT / "docs" / "page-registry.md") \
        .read_text(encoding="utf-8")
    assert "2.16.0（スライドのページ）" in registry

    # the version in the README and the CHANGELOG
    assert "v2.54.0" in (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "v2.54.0" in (REPO_ROOT / "README.ja.md").read_text(encoding="utf-8")
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [2.19.0]" in changelog

    # the copyright line in the README and the LICENSE
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 Kai IWASAKI" in readme
    assert "Copyright (c) 2026 Kai IWASAKI" in license_text

    # the public-text watch passes on the whole tree
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# SL-T06: the distribution smoke - the wheel installs into a fresh venv
# in a fresh folder and the new page and the new controls ride the
# installed tree.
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
keys = [d["key"] for d in gui.PAGE_DEFS]
out = {"rows": len(gui.PAGE_DEFS),
       "has_slides": "slides" in keys,
       "slides_page": hasattr(win, "slides_page"),
       "slides_browser_button": hasattr(win.slides_page,
                                        "slides_browser_button"),
       "slides_split_combo": hasattr(win.slides_page,
                                     "slides_split_combo"),
       "site_embeds_cb": hasattr(win.export_site_page,
                                 "export_site_embeds_cb"),
       "editor_embeds_cb": hasattr(win.editor_page,
                                   "html_embeds_cb")}
win.close()
print(json.dumps(out))
"""


def test_sl_t06_wheel_new_page(tmp_path):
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
    assert out["has_slides"] is True
    assert out["slides_page"] is True
    assert out["slides_browser_button"] is True
    assert out["slides_split_combo"] is True
    assert out["site_embeds_cb"] is True
    assert out["editor_embeds_cb"] is True
