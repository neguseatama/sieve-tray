"""The 2.27.0 tests: the export lanes' color-coding, paper and
orientation, and the book's author, description and cover.

The pure layer runs without Qt and re-pins the design values:
``call_args`` answers the measured engine arguments (the syntax word
carries ``{'highlight': 'syntax'}``, the engine's own default word
carries nothing, the a4 paper with the landscape orientation carries
both values, the unspecified entries and the defaults carry nothing,
the book's author, description and cover carry their own values and
the book's empty fields carry nothing), the highlight rows answer the
measured count rows (the block count with the languages' own words,
the plain count above zero), the cover row answers the measured path
with the bytes - the wording pinned in both languages - and
``cover_choices`` answers the vault's own image listing (the four
cover extensions, hidden folders out, other files out).

The GUI tests ride the real inputs like the rest of the suite: the
combos carry the engine's own words and switch by the item lookup (the
popup interaction no QTest can drive offscreen), the checkboxes and
the buttons take real QTest clicks, the author and the description
ride the IME commit path, and the exports run on the real clicks - the
written site and the written book carry the print rules and the book's
metadata, the result tables carry the new count rows, and a changed
choice voids the check like every other choice.  The book validates
with epubcheck when the environment carries it (the run is skipped
where it does not).  The wheel smoke builds the wheel, installs it
into a fresh venv and reads the new pure decisions and the installed
wheel's own Requires-Dist floor out of the installed tree.
"""

import json
import os
import shutil
import struct
import subprocess
import sys
import venv as venv_mod
import zipfile
from pathlib import Path

import pytest

import sieve_tray

import sieve_notes
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
import sieve_tray_export_site as site_model
import sieve_tray_export_slides as slides_model
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _commit_ime, _editor_window, _pairs,
                            _require_qt)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _lang_fn(lang):
    from sieve_tray_i18n import tr
    return lambda key, **kw: tr(lang, key, **kw)


def _png_bytes():
    """A minimal valid one-pixel grayscale PNG (the cover fixture)."""
    import zlib

    def chunk(typ, data):
        body = struct.pack(">I", len(data)) + typ + data
        return body + struct.pack(">I",
                                  zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    idat = zlib.compress(b"\x00\x00", 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def _write_vault(root: Path) -> Path:
    """The export vault: one note with one toml block and one plain
    block, and one cover image."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "note.md").write_bytes(
        "# 題\n\n本文です。\n\n```toml\n[tool]\na = 1\n```\n\n"
        "```\nplain\n```\n".encode("utf-8"))
    (root / "figures").mkdir()
    (root / "figures" / "c.png").write_bytes(_png_bytes())
    return root


# ---------------------------------------------------------------------------
# HC-T01: the site lane's call arguments - the design values.
# ---------------------------------------------------------------------------

def test_hc_t01_call_args_site():
    assert export_html_model.call_args(
        False, False, highlight="syntax") == {"highlight": "syntax"}
    # the engine's own default word hands no argument at all
    assert export_html_model.call_args(
        False, False, highlight="none") == {}
    assert export_html_model.call_args(False, False) == {}
    assert export_html_model.call_args(
        False, False, paper="a4", orientation="landscape") == {
        "paper": "a4", "orientation": "landscape"}
    # each of the two alone carries its own value, both unspecified
    # hand nothing
    assert export_html_model.call_args(
        False, False, paper="a4") == {"paper": "a4"}
    assert export_html_model.call_args(
        False, False, orientation="portrait") == {"orientation": "portrait"}
    assert export_html_model.call_args(
        False, False, paper=None, orientation=None) == {}
    # one choice's change never drags the others in
    assert export_html_model.call_args(
        False, False, paper="a5", highlight="syntax") == {
        "paper": "a5", "highlight": "syntax"}


# ---------------------------------------------------------------------------
# HC-T02: the book lane's call arguments - the design values.
# ---------------------------------------------------------------------------

def test_hc_t02_call_args_epub():
    assert epub_model.call_args(
        False, False, author="著者名", description="説明",
        cover="figures/c.png") == {
        "author": "著者名", "description": "説明", "cover": "figures/c.png"}
    # an empty or blank field hands the engine no value at all, the
    # none cover hands no cover
    assert epub_model.call_args(
        False, False, author="", description="", cover=None) == {}
    assert epub_model.call_args(
        False, False, author="  ", description="  ", cover="") == {}
    # the color-coding word rides the book call the site way
    assert epub_model.call_args(
        False, False, highlight="syntax") == {"highlight": "syntax"}
    assert epub_model.call_args(
        False, False, highlight="none") == {}
    # one choice's change never drags the others in
    assert epub_model.call_args(
        False, False, author="著者名") == {"author": "著者名"}


# ---------------------------------------------------------------------------
# HC-T03: the highlight rows and the cover row - the design values, the
# wording pinned in both languages.
# ---------------------------------------------------------------------------

def test_hc_t03_highlight_rows():
    ja = _lang_fn("ja")
    en = _lang_fn("en")
    measured = {"blocks": 1, "languages": {"toml": 1}, "plain": 0}
    assert export_html_model.highlight_rows(measured, ja) == [
        ("highlight_blocks", "1 ブロック（toml 1）")]
    assert export_html_model.highlight_rows(measured, en) == [
        ("highlight_blocks", "1 block(s) (toml 1)")]
    # the plain row joins only when the plain count is above zero, and
    # the languages' words ride the return verbatim in its own order
    two = {"blocks": 2, "languages": {"toml": 1, "css": 2}, "plain": 3}
    assert export_html_model.highlight_rows(two, ja) == [
        ("highlight_blocks", "2 ブロック（toml 1, css 2）"),
        ("highlight_plain", 3)]
    # the raw call's shape: no highlight value, no rows at all
    assert export_html_model.highlight_rows(None) == []
    assert export_html_model.highlight_rows({}) == []
    assert export_html_model.highlight_rows({"blocks": 1, "plain": 0}) == [
        ("highlight_blocks", 1)]


def test_hc_t03b_cover_row():
    ja = _lang_fn("ja")
    en = _lang_fn("en")
    result = {"links": {}, "cover": {"path": "figures/c.png", "bytes": 69}}
    rows = epub_model.result_rows(result, tr_fn=ja)
    assert rows[-2] == ("epub_cover", "figures/c.png（69 バイト）")
    rows = epub_model.result_rows(result, tr_fn=en)
    assert rows[-2] == ("epub_cover", "figures/c.png (69 bytes)")
    # the raw call's return carries no cover value and no cover row
    plain_rows = epub_model.result_rows({"links": {}})
    assert [r[0] for r in plain_rows].count("epub_cover") == 0
    # the site and the slides rows carry the highlight rows, the site
    # carries no cover row
    site = site_model.result_rows(
        {"pages": 1, "highlight": measured_hl()}, tr_fn=ja)
    assert ("highlight_blocks", "1 ブロック（toml 1）") in site
    slides = slides_model.result_rows(
        {"slides": 1, "highlight": measured_hl()}, tr_fn=ja)
    assert ("highlight_blocks", "1 ブロック（toml 1）") in slides


def measured_hl():
    return {"blocks": 1, "languages": {"toml": 1}, "plain": 0}


# ---------------------------------------------------------------------------
# HC-T04: the engine's own values, re-pinned on the installed wheel.
# ---------------------------------------------------------------------------

def test_hc_t04_engine_values(tmp_path):
    # the words ride the engine's own constants - Tray carries no copy
    assert sieve_notes.EXPORT_HIGHLIGHT == ("none", "syntax")
    assert sieve_notes.EXPORT_PAPER == ("a4", "a5", "b5", "letter")
    assert sieve_notes.EXPORT_ORIENTATION == ("portrait", "landscape")
    assert export_html_model.highlight_words() == \
        tuple(sieve_notes.EXPORT_HIGHLIGHT)
    assert export_html_model.paper_words() == \
        tuple(sieve_notes.EXPORT_PAPER)
    assert export_html_model.orientation_words() == \
        tuple(sieve_notes.EXPORT_ORIENTATION)
    assert export_html_model.highlight_default_word() == \
        inspect_default("highlight")
    # the print theme with the paper and the orientation writes the two
    # print rules into the page's style, each once
    vault = tmp_path / "vault"
    _write_vault(vault)
    out = tmp_path / "out"
    result = sieve_notes.export_html(vault, "note.md", out, theme="print",
                                     paper="a4", orientation="landscape")
    assert result.get("error") is None
    html = (out / "note.html").read_text(encoding="utf-8")
    style = html[html.index("<style"):html.index("</style>")]
    assert style.count("@page{margin:18mm}") == 1
    assert style.count("@page{size:A4 landscape}") == 1
    assert style.count("@page{") == 2
    # the highlight choice colors the toml block, the plain block stays
    # plain, and the return carries the measured counts
    out2 = tmp_path / "out_hl"
    result = sieve_notes.export_html(vault, "note.md", out2,
                                     highlight="syntax")
    assert result.get("highlight") == {
        "blocks": 1, "languages": {"toml": 1}, "plain": 1}
    html = (out2 / "note.html").read_text(encoding="utf-8")
    assert 'class="language-toml"' in html and 'class="tok-n"' in html
    # the engine refuses a cover outside the four extensions, and a
    # cover outside the vault, with invalid_arguments
    book = tmp_path / "b.epub"
    bad = sieve_notes.export_epub(vault, book, title="t",
                                  cover="figures/c.svg")
    assert bad.get("error") == "invalid_arguments"
    bad = sieve_notes.export_epub(vault, tmp_path / "b2.epub", title="t",
                                  cover="figures/missing.png")
    assert bad.get("error") == "invalid_arguments"
    # the good cover rides: the return carries the path and the bytes
    # (the 0.23.0 return also carries the cover page's own flag)
    good = sieve_notes.export_epub(vault, tmp_path / "b3.epub", title="t",
                                   cover="figures/c.png")
    assert good.get("error") is None
    assert good.get("cover") == {"path": "figures/c.png",
                                 "bytes": len(_png_bytes()),
                                 "page": True}


def inspect_default(name):
    import inspect
    return inspect.signature(sieve_notes.export_html).parameters[name].default


# ---------------------------------------------------------------------------
# HC-T05: the cover listing - the vault's own images, nothing else.
# ---------------------------------------------------------------------------

def test_hc_t05_cover_choices(tmp_path):
    assert epub_model.COVER_IMAGE_EXTS == ("png", "jpg", "jpeg", "gif")
    vault = tmp_path / "vault"
    (vault / "figures").mkdir(parents=True)
    (vault / "figures" / "c.png").write_bytes(b"x")
    (vault / "C2.PNG").write_bytes(b"x")
    (vault / "d.jpg").write_bytes(b"x")
    (vault / "e.jpeg").write_bytes(b"x")
    (vault / "f.gif").write_bytes(b"x")
    (vault / "doc.svg").write_bytes(b"x")
    (vault / "doc.webp").write_bytes(b"x")
    (vault / "doc.pdf").write_bytes(b"x")
    (vault / "n.md").write_bytes(b"# a\n")
    (vault / ".hid").mkdir()
    (vault / ".hid" / "g.gif").write_bytes(b"x")
    assert epub_model.cover_choices(vault) == [
        "C2.PNG", "d.jpg", "e.jpeg", "f.gif", "figures/c.png"]
    # a missing folder and a file list nothing
    assert epub_model.cover_choices(tmp_path / "none") == []
    (tmp_path / "plain.md").write_bytes(b"# a\n")
    assert epub_model.cover_choices(tmp_path / "plain.md") == []


# ---------------------------------------------------------------------------
# HC-T06: the new i18n keys - the display words pinned in both
# languages (the key parity rides the suite's own completeness test).
# ---------------------------------------------------------------------------

def test_hc_t06_i18n_wordings():
    from sieve_tray_i18n import tr
    pinned = {
        "export_highlight_label": ("色分け", "Color coding"),
        "export_highlight_none": ("色分けしない", "No color coding"),
        "export_highlight_syntax": ("構文ごとに色分け", "By syntax"),
        "export_paper_label": ("用紙", "Paper"),
        "export_paper_unspecified": ("未指定", "Unspecified"),
        "export_paper_a4": ("A4", "A4"),
        "export_paper_letter": ("レター", "Letter"),
        "export_orientation_label": ("向き", "Orientation"),
        "export_orientation_unspecified": ("未指定", "Unspecified"),
        "export_orientation_portrait": ("縦", "Portrait"),
        "export_orientation_landscape": ("横", "Landscape"),
        "export_epub_author_label": ("著者", "Author"),
        "export_epub_description_label": ("説明", "Description"),
        "export_epub_cover_label": ("表紙", "Cover"),
        "export_epub_cover_none": ("なし", "None"),
        "highlight_blocks": ("色分け", "Color coding"),
        "highlight_plain": ("色分けなし", "Plain blocks"),
        "epub_cover": ("表紙", "Cover"),
    }
    for key, (ja_text, en_text) in pinned.items():
        assert tr("ja", key) == ja_text, key
        assert tr("en", key) == en_text, key
    # the composed values carry the numbers and the engine's own words
    assert tr("ja", "highlight_blocks_value", n=1, langs="toml 1") == \
        "1 ブロック（toml 1）"
    assert tr("en", "highlight_blocks_value", n=1, langs="toml 1") == \
        "1 block(s) (toml 1)"
    assert tr("ja", "epub_cover_value", path="figures/c.png", n=69) == \
        "figures/c.png（69 バイト）"
    assert tr("en", "epub_cover_value", path="figures/c.png", n=69) == \
        "figures/c.png (69 bytes)"
    # the display keys are complete against the engine's own words
    for word in sieve_notes.EXPORT_HIGHLIGHT:
        assert export_html_model.highlight_key(word) == \
            "export_highlight_" + word
        assert tr("ja", export_html_model.highlight_key(word))
        assert tr("en", export_html_model.highlight_key(word))
    for word in sieve_notes.EXPORT_PAPER:
        assert tr("ja", export_html_model.paper_key(word))
        assert tr("en", export_html_model.paper_key(word))
    for word in sieve_notes.EXPORT_ORIENTATION:
        assert tr("ja", export_html_model.orientation_key(word))
        assert tr("en", export_html_model.orientation_key(word))


# ---------------------------------------------------------------------------
# HC-T07: the export page's site lane at the GUI level - the choices
# ride the check and the export, the written page carries the print
# rules and the colors, the table carries the count rows.
# ---------------------------------------------------------------------------

def test_hc_t07_site_lane_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # the combos carry the engine's own words, both unspecified
        # entries first, and every combo starts on its default
        words = [page.export_site_highlight_combo.itemData(i)
                 for i in range(page.export_site_highlight_combo.count())]
        assert words == list(sieve_notes.EXPORT_HIGHLIGHT)
        assert page.export_site_highlight_combo.currentData() == "none"
        assert page.export_site_paper_combo.itemData(0) is None
        assert page.export_site_paper_combo.currentData() is None
        assert page.export_site_orientation_combo.itemData(0) is None
        assert page.export_site_orientation_combo.currentData() is None

        page.export_site_vault_edit.setText(str(vault))
        _switch_combo(page.export_site_highlight_combo, "syntax")
        _switch_combo(page.export_site_paper_combo, "a4")
        _switch_combo(page.export_site_orientation_combo, "landscape")
        # the print theme carries the 18mm margin rule (the engine's
        # own measured pairing); the size rule rides the paper alone
        _switch_combo(page.export_site_theme_combo, "print")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[_ja("highlight_blocks")] == "1 ブロック（toml 1）"
        assert rows[_ja("highlight_plain")] == "1"

        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button.isEnabled())
        html = (out / "note.html").read_text(encoding="utf-8")
        style = html[html.index("<style"):html.index("</style>")]
        assert style.count("@page{margin:18mm}") == 1
        assert style.count("@page{size:A4 landscape}") == 1
        assert 'class="tok-n"' in html
        # a changed choice voids the check: the table empties, the
        # export waits for the next one
        _switch_combo(page.export_site_paper_combo, "a5")
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_run_button.isEnabled() is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HC-T08: the book lane at the GUI level - the author, the description
# and the cover ride the check and the export, the written book carries
# them in its metadata, and epubcheck passes where it runs.
# ---------------------------------------------------------------------------

def test_hc_t08_epub_lane_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    book = tmp_path / "book.epub"
    try:
        page.export_site_vault_edit.setText(str(vault))
        _switch_combo(page.export_format_combo, "epub")
        # the book rows show in the book mode, the site-only paper and
        # orientation gray out
        assert page.export_epub_author_edit.isVisibleTo(page)
        assert page.export_epub_description_edit.isVisibleTo(page)
        assert page.export_epub_cover_combo.isVisibleTo(page)
        assert page.export_site_paper_combo.isEnabled() is False
        assert page.export_site_orientation_combo.isEnabled() is False
        assert page.export_site_highlight_combo.isEnabled() is True
        # the cover combo lists the vault's own image with the none
        # entry first
        words = [page.export_epub_cover_combo.itemData(i)
                 for i in range(page.export_epub_cover_combo.count())]
        assert words == [None, "figures/c.png"]
        _commit_ime(app, page.export_epub_author_edit, "著者名")
        _commit_ime(app, page.export_epub_description_edit, "説明")
        _switch_combo(page.export_epub_cover_combo, "figures/c.png")
        _switch_combo(page.export_site_highlight_combo, "syntax")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        cover_value = _ja("epub_cover_page_value",
                          path="figures/c.png",
                          n=len(_png_bytes()))
        assert rows[_ja("epub_cover")] == cover_value
        assert rows[_ja("highlight_blocks")] == "1 ブロック（toml 1）"
        # the export writes the book and the sha matches the check's
        monkeypatch.setattr(
            "PySide6.QtWidgets.QFileDialog.getSaveFileName",
            staticmethod(lambda *a, **k: (str(book), "")))
        _click(app, page.export_site_outdir_button)
        assert page.export_site_run_button.isEnabled()
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        assert book.is_file()
        with zipfile.ZipFile(book) as z:
            names = z.namelist()
            opf = z.read([n for n in names
                          if n.endswith("content.opf")][0]).decode("utf-8")
        assert opf.count("<dc:creator>著者名</dc:creator>") == 1
        assert opf.count("<dc:description>説明</dc:description>") == 1
        assert opf.count('properties="cover-image"') == 1
        _run_epubcheck(book)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HC-T09: the defaults ride the plain run at the GUI level - a fresh
# window's choices hand the engine no argument at all, and the none
# cover falls back when the vault changes.
# ---------------------------------------------------------------------------

def test_hc_t09_defaults_and_cover_fallback(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        # the fresh window's choices sit on the engine's own defaults -
        # the plain call, byte-identical to the previous version's
        assert page.export_site_highlight_combo.currentData() == "none"
        assert page.export_site_paper_combo.currentData() is None
        assert page.export_site_orientation_combo.currentData() is None
        assert epub_model.call_args(
            False, False,
            highlight=page.export_site_highlight_combo.currentData(),
            author=page.export_epub_author_edit.text(),
            description=page.export_epub_description_edit.text(),
            cover=page.export_epub_cover_combo.currentData()) == {}
        assert export_html_model.call_args(
            False, False,
            highlight=page.export_site_highlight_combo.currentData(),
            paper=page.export_site_paper_combo.currentData(),
            orientation=page.export_site_orientation_combo.currentData()) \
            == {}
        # the cover listing follows the vault; a chosen image that is
        # gone falls back to the none entry
        page.export_site_vault_edit.setText(str(vault))
        page.export_format_combo.setCurrentIndex(1)
        assert page.export_epub_cover_combo.currentData() is None
        _switch_combo(page.export_epub_cover_combo, "figures/c.png")
        assert page.export_epub_cover_combo.currentData() == "figures/c.png"
        _switch_combo(page.export_format_combo, "site")
        _switch_combo(page.export_format_combo, "epub")
        assert page.export_epub_cover_combo.currentData() == "figures/c.png"
        page.export_site_vault_edit.setText(str(tmp_path / "empty"))
        assert page.export_epub_cover_combo.currentData() is None
        # the site mode hides the book rows again
        _switch_combo(page.export_format_combo, "site")
        assert page.export_epub_author_edit.isVisibleTo(page) is False
        assert page.export_epub_cover_combo.isVisibleTo(page) is False
        # the editor's own choices sit on the defaults too
        editor = win.editor_page
        assert editor.html_highlight_combo.currentData() == "none"
        assert editor.html_paper_combo.currentData() is None
        assert editor.html_orientation_combo.currentData() is None
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HC-T10: the slides lane at the GUI level - the color-coding choice
# rides the export, the written deck carries the colors, the table
# carries the count rows.
# ---------------------------------------------------------------------------

def test_hc_t10_slides_lane_gui(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = gui.MainWindow(storage=_storage(tmp_path), lang="ja")
    win._select_page("slides")
    page = win.slides_page
    out = tmp_path / "decks"
    try:
        page.slides_vault_edit.setText(str(vault))
        page.slides_note_edit.setText("note")
        page.slides_outdir_edit.setText(str(out))
        _switch_combo(page.slides_highlight_combo, "syntax")
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        deck = out / "note.slides.html"
        assert deck.is_file()
        html = deck.read_text(encoding="utf-8")
        assert 'class="tok-n"' in html
        rows = dict(_pairs(page.slides_result_table))
        assert rows[_ja("highlight_blocks")] == "1 ブロック（toml 1）"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HC-T11: the editor's export panel at the GUI level - the choices ride
# the export and the browser check, the written file carries the print
# rules, the status carries the count rows.
# ---------------------------------------------------------------------------

def test_hc_t11_editor_lane_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    page.open_note_relpath("note.md")
    out = tmp_path / "html"
    try:
        # the panel's second row carries the three new combos
        assert page.html_highlight_combo.currentData() == "none"
        assert page.html_paper_combo.currentData() is None
        assert page.html_orientation_combo.currentData() is None
        page._toggle_export_panel()
        _switch_combo(page.html_highlight_combo, "syntax")
        _switch_combo(page.html_paper_combo, "a4")
        _switch_combo(page.html_orientation_combo, "landscape")
        # the print theme carries the 18mm margin rule (the engine's
        # own measured pairing); the size rule rides the paper alone
        _switch_combo(page.html_theme_combo, "print")
        monkeypatch.setattr(
            "PySide6.QtWidgets.QFileDialog.getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.html_dir_button)
        assert page.html_export_button.isEnabled()
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_export_button.isEnabled())
        written = out / "note.html"
        assert written.is_file()
        html = written.read_text(encoding="utf-8")
        style = html[html.index("<style"):html.index("</style>")]
        assert style.count("@page{margin:18mm}") == 1
        assert style.count("@page{size:A4 landscape}") == 1
        assert 'class="tok-n"' in html
        status = page.html_status_label.text()
        assert _ja("highlight_blocks") + ": 1 ブロック（toml 1）" in status
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HC-T12: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the new pure decisions and the new floor.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import importlib.metadata, json
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
out = {
    "site_syntax": export_html_model.call_args(False, False,
                                               highlight="syntax"),
    "site_paper": export_html_model.call_args(False, False,
                                              paper="a4",
                                              orientation="landscape"),
    "site_defaults": export_html_model.call_args(False, False,
                                                 highlight="none"),
    "book_values": epub_model.call_args(False, False, author="著者名",
                                        description="説明",
                                        cover="figures/c.png",
                                        highlight="syntax"),
    "book_empty": epub_model.call_args(False, False),
    "exts": list(epub_model.COVER_IMAGE_EXTS),
    "requires": [r for r in importlib.metadata.requires("sieve-tray")
                 if r.startswith("sieve-notes")],
    "version": importlib.metadata.version("sieve-tray"),
}
print(json.dumps(out))
"""


def test_hc_t12_wheel_smoke(tmp_path):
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
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the engines travel from the running environment (the smoke
    # measures the wheel's own completeness)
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
    assert out["site_syntax"] == {"highlight": "syntax"}
    assert out["site_paper"] == {"paper": "a4", "orientation": "landscape"}
    assert out["site_defaults"] == {}
    assert out["book_values"] == {
        "highlight": "syntax", "author": "著者名", "description": "説明",
        "cover": "figures/c.png"}
    assert out["book_empty"] == {}
    assert out["exts"] == ["png", "jpg", "jpeg", "gif"]
    # the installed wheel's own Requires-Dist carries the new floor
    assert out["requires"] == ["sieve-notes>=0.52.0"]
    assert out["version"] == sieve_tray.__version__


# ---------------------------------------------------------------------------
# the helpers
# ---------------------------------------------------------------------------

def _storage(tmp_path):
    from sieve_tray_storage import Storage
    return Storage(str(tmp_path / "history.db"))


def _ja(key, **kw):
    from sieve_tray_i18n import tr
    return tr("ja", key, **kw)


def _switch_combo(combo, data):
    """The combo's item lookup (the popup interaction no QTest can
    drive offscreen - the suite's combo shape)."""
    words = [combo.itemData(i) for i in range(combo.count())]
    assert data in words, (data, words)
    combo.setCurrentIndex(words.index(data))


def _run_epubcheck(book):
    """epubcheck where the environment carries it (the request's own
    rule: the check runs when it can run, the skip is honest)."""
    if shutil.which("epubcheck"):
        run = subprocess.run(["epubcheck", str(book)],
                             capture_output=True, text=True)
        assert run.returncode == 0, run.stdout + run.stderr
        return
    try:
        import epubcheck  # noqa: F401
    except ImportError:
        pytest.skip("epubcheck is not available in this environment")
    run = subprocess.run([sys.executable, "-m", "epubcheck", str(book)],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
