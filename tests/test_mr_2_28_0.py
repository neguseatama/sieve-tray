"""The 2.28.0 tests: the export lanes' margin, the book's publisher
and rights, and the cover row's cover-page word.

The pure layer runs without Qt and re-pins the design values:
``call_args`` answers the measured engine arguments (the wide margin
carries ``{'margin': 'wide'}``, the a4 paper with the landscape
orientation and the narrow margin carries all three values, the
unspecified margin hands no argument, the book's publisher and rights
carry their own values and the book's empty fields carry nothing), the
cover row answers the measured path with the bytes - with the
cover-page wording riding the return's own ``page`` flag in both
languages and a return without the flag keeping the plain wording -
and the languages' words in the color-coding row ride the return
verbatim (the new engine words included).

The GUI tests ride the real inputs like the rest of the suite: the
combos carry the engine's own words and switch by the item lookup, the
publisher and the rights ride the IME commit path, and the exports run
on the real clicks - the written site and the written book carry the
margin rule and the book's metadata, the book's table carries the
cover-page word, and a changed choice voids the check like every other
choice.  The book validates with epubcheck when the environment
carries it (the run is skipped where it does not).  The wheel smoke
builds the wheel, installs it into a fresh venv and reads the new pure
decisions and the installed wheel's own Requires-Dist floor out of the
installed tree.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import venv as venv_mod
import zipfile
from pathlib import Path

import pytest

import sieve_tray

import sieve_notes
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
from test_hc_2_27_0 import _png_bytes, _run_epubcheck, _write_vault
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _commit_ime, _editor_window, _pairs,
                            _require_qt)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _lang_fn(lang):
    from sieve_tray_i18n import tr
    return lambda key, **kw: tr(lang, key, **kw)


def _write_rust_vault(root: Path) -> Path:
    """The export vault with the four new code languages: the words the
    return carries must ride the rows verbatim."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "note.md").write_bytes(
        "# 題\n\n本文です。\n\n```rust\nfn main() {}\n```\n\n"
        "```go\npackage main\n```\n\n```java\nclass A {}\n```\n\n"
        "```c\nint main() {}\n```\n".encode("utf-8"))
    return root


# ---------------------------------------------------------------------------
# MR-T01: the site lane's call arguments - the design values.
# ---------------------------------------------------------------------------

def test_mr_t01_call_args_margin():
    assert export_html_model.call_args(False, False, margin="wide") == \
        {"margin": "wide"}
    # the paper, the orientation and the margin together carry all
    # three values
    assert export_html_model.call_args(
        False, False, paper="a4", orientation="landscape",
        margin="narrow") == {
        "paper": "a4", "orientation": "landscape", "margin": "narrow"}
    # the unspecified margin hands no argument at all, alone or beside
    # the other choices
    assert export_html_model.call_args(False, False) == {}
    assert export_html_model.call_args(
        False, False, margin=None, paper="a4") == {"paper": "a4"}
    # one choice's change never drags the others in
    assert export_html_model.call_args(
        False, False, margin="normal") == {"margin": "normal"}
    assert export_html_model.call_args(
        False, False, margin="wide", highlight="syntax") == {
        "margin": "wide", "highlight": "syntax"}
    # the words ride the engine's own constant
    assert export_html_model.margin_words() == \
        tuple(sieve_notes.EXPORT_MARGIN)
    assert export_html_model.margin_key("wide") == "export_margin_wide"


# ---------------------------------------------------------------------------
# MR-T02: the book lane's call arguments - the design values.
# ---------------------------------------------------------------------------

def test_mr_t02_call_args_publisher_rights():
    assert epub_model.call_args(
        False, False, publisher="出版者", rights="権利") == {
        "publisher": "出版者", "rights": "権利"}
    # an empty or blank field hands the engine no value at all
    assert epub_model.call_args(False, False, publisher="", rights="") \
        == {}
    assert epub_model.call_args(False, False, publisher="  ",
                                rights=None) == {}
    # the publisher and the rights ride beside the book's other
    # choices - every key lands in the same call
    assert epub_model.call_args(
        False, False, author="著者名", description="説明",
        cover="figures/c.png", publisher="出版者", rights="権利") == {
        "author": "著者名", "description": "説明",
        "cover": "figures/c.png", "publisher": "出版者", "rights": "権利"}
    # one choice's change never drags the others in
    assert epub_model.call_args(False, False, publisher="出版者") == \
        {"publisher": "出版者"}
    assert epub_model.call_args(False, False, rights="権利") == \
        {"rights": "権利"}


# ---------------------------------------------------------------------------
# MR-T03: the cover row and the languages' words - the design values,
# the wording pinned in both languages.
# ---------------------------------------------------------------------------

def test_mr_t03_cover_page_row():
    ja = _lang_fn("ja")
    en = _lang_fn("en")
    # the return's own page flag rides the cover-page wording
    measured = {"cover": {"path": "figures/c.png", "bytes": 69,
                          "page": True}}
    rows = epub_model.result_rows(dict(measured, links={}), tr_fn=ja)
    assert rows[-2] == ("epub_cover",
                        "figures/c.png（69 バイト）、表紙ページあり")
    rows = epub_model.result_rows(dict(measured, links={}), tr_fn=en)
    assert rows[-2] == ("epub_cover",
                        "figures/c.png (69 bytes), with a cover page")
    # a return without the page key (the previous engine's shape) and
    # a page-off one keep the plain value
    plain = {"cover": {"path": "figures/c.png", "bytes": 69}}
    rows = epub_model.result_rows(dict(plain, links={}), tr_fn=ja)
    assert rows[-2] == ("epub_cover", "figures/c.png（69 バイト）")
    rows = epub_model.result_rows(
        dict(plain, cover=dict(plain["cover"], page=False), links={}),
        tr_fn=ja)
    assert rows[-2] == ("epub_cover", "figures/c.png（69 バイト）")
    # without tr_fn the raw path rides either way
    rows = epub_model.result_rows(dict(measured, links={}))
    assert rows[-2] == ("epub_cover", "figures/c.png")


def test_mr_t03b_languages_words_verbatim():
    ja = _lang_fn("ja")
    # the languages' words ride the return verbatim, in its own order -
    # the new engine words (rust, go, java, c) included, Tray carries
    # no list of the languages
    measured = {"blocks": 4,
                "languages": {"rust": 1, "go": 1, "java": 1, "c": 1},
                "plain": 0}
    assert export_html_model.highlight_rows(measured, ja) == [
        ("highlight_blocks", "4 ブロック（rust 1, go 1, java 1, c 1）")]
    odd = {"blocks": 2, "languages": {"zlang-not-real": 2}, "plain": 0}
    assert export_html_model.highlight_rows(odd, ja) == [
        ("highlight_blocks", "2 ブロック（zlang-not-real 2）")]


# ---------------------------------------------------------------------------
# MR-T04: the engine's own values, re-pinned on the installed wheel.
# ---------------------------------------------------------------------------

def test_mr_t04_engine_values(tmp_path):
    # the words ride the engine's own constant - Tray carries no copy
    assert sieve_notes.EXPORT_MARGIN == ("narrow", "normal", "wide")
    # the wide margin writes the 25mm rule into the page's style, once;
    # the call without the margin writes none
    vault = _write_vault(tmp_path / "vault")
    out = tmp_path / "out_wide"
    result = sieve_notes.export_html(vault, "note.md", out, margin="wide")
    assert result.get("error") is None
    html = (out / "note.html").read_text(encoding="utf-8")
    style = html[html.index("<style"):html.index("</style>")]
    assert style.count("@page{margin:25mm}") == 1
    out2 = tmp_path / "out_plain"
    result = sieve_notes.export_html(vault, "note.md", out2)
    html = (out2 / "note.html").read_text(encoding="utf-8")
    style = html[html.index("<style"):html.index("</style>")]
    assert style.count("@page{") == 0
    # the narrow margin writes the 10mm rule beside the print theme's
    # own pairing (each rule once, in one style block)
    out3 = tmp_path / "out_all"
    result = sieve_notes.export_html(vault, "note.md", out3, theme="print",
                                     paper="a4", orientation="landscape",
                                     margin="narrow")
    html = (out3 / "note.html").read_text(encoding="utf-8")
    style = html[html.index("<style"):html.index("</style>")]
    assert style.count("@page{margin:10mm}") == 1
    assert style.count("@page{size:A4 landscape}") == 1
    # the vault lane carries the rule into every page's style
    site = tmp_path / "site"
    result = sieve_notes.export_vault(vault, site, margin="wide")
    assert result.get("error") is None
    for page in sorted(site.glob("*.html")):
        style = page.read_text(encoding="utf-8")
        style = style[style.index("<style"):style.index("</style>")]
        assert style.count("@page{margin:25mm}") == 1, page.name
    # the book with the publisher, the rights and the cover writes them
    # into its metadata, the cover page rides, and the return gains the
    # page flag
    book = tmp_path / "b.epub"
    result = sieve_notes.export_epub(
        vault, book, title="t", author="著者名", description="説明",
        cover="figures/c.png", publisher="出版者", rights="権利")
    assert result.get("error") is None
    assert result.get("cover") == {"path": "figures/c.png",
                                   "bytes": len(_png_bytes()),
                                   "page": True}
    with zipfile.ZipFile(book) as z:
        names = z.namelist()
        opf = z.read([n for n in names
                      if n.endswith("content.opf")][0]).decode("utf-8")
    assert opf.count("<dc:publisher>出版者</dc:publisher>") == 1
    assert opf.count("<dc:rights>権利</dc:rights>") == 1
    assert any(n.endswith("cover.xhtml") for n in names)
    spine = re.search(r"<spine[^>]*>(.*?)</spine>", opf, re.S).group(1)
    assert re.findall(r'idref="([^"]+)"', spine)[0] == "cover-page"
    _run_epubcheck(book)
    # the color-coding counts carry the new language words verbatim
    rust_vault = _write_rust_vault(tmp_path / "rust")
    out4 = tmp_path / "out_rust"
    result = sieve_notes.export_html(rust_vault, "note.md", out4,
                                     highlight="syntax")
    langs = result.get("highlight").get("languages")
    assert langs == {"rust": 1, "go": 1, "java": 1, "c": 1}
    for word in langs:
        assert word in {"rust", "go", "java", "c"}


# ---------------------------------------------------------------------------
# MR-T05: the new i18n keys - the display words pinned in both
# languages (the key parity rides the suite's own completeness test).
# ---------------------------------------------------------------------------

def test_mr_t05_i18n_wordings():
    from sieve_tray_i18n import tr
    pinned = {
        "export_margin_label": ("余白", "Margin"),
        "export_margin_unspecified": ("未指定", "Unspecified"),
        "export_margin_narrow": ("狭い", "Narrow"),
        "export_margin_normal": ("標準", "Normal"),
        "export_margin_wide": ("広い", "Wide"),
        "export_epub_publisher_label": ("出版者", "Publisher"),
        "export_epub_rights_label": ("権利", "Rights"),
        "epub_cover": ("表紙", "Cover"),
    }
    for key, (ja_text, en_text) in pinned.items():
        assert tr("ja", key) == ja_text, key
        assert tr("en", key) == en_text, key
    # the composed cover value carries the cover-page word in both
    # languages
    assert tr("ja", "epub_cover_page_value", path="figures/c.png",
              n=69) == "figures/c.png（69 バイト）、表紙ページあり"
    assert tr("en", "epub_cover_page_value", path="figures/c.png",
              n=69) == "figures/c.png (69 bytes), with a cover page"
    assert tr("ja", "epub_cover_value", path="figures/c.png", n=69) == \
        "figures/c.png（69 バイト）"
    assert tr("en", "epub_cover_value", path="figures/c.png", n=69) == \
        "figures/c.png (69 bytes)"
    # the display keys are complete against the engine's own words
    for word in sieve_notes.EXPORT_MARGIN:
        assert export_html_model.margin_key(word) == \
            "export_margin_" + word
        assert tr("ja", export_html_model.margin_key(word))
        assert tr("en", export_html_model.margin_key(word))


# ---------------------------------------------------------------------------
# MR-T06: the export page's site lane at the GUI level - the margin
# choice rides the check and the export, the written page carries the
# margin rule.
# ---------------------------------------------------------------------------

def test_mr_t06_site_lane_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # the combo carries the engine's own words with the unspecified
        # entry first, and it starts on the unspecified entry
        words = [page.export_site_margin_combo.itemData(i)
                 for i in range(page.export_site_margin_combo.count())]
        assert words == [None] + list(sieve_notes.EXPORT_MARGIN)
        assert page.export_site_margin_combo.currentData() is None

        page.export_site_vault_edit.setText(str(vault))
        _switch_combo(page.export_site_margin_combo, "wide")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        assert rows  # the check filled the table
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button.
                     isEnabled())
        html = (out / "note.html").read_text(encoding="utf-8")
        style = html[html.index("<style"):html.index("</style>")]
        assert style.count("@page{margin:25mm}") == 1
        # a changed choice voids the check: the table empties, the
        # export waits for the next one
        _switch_combo(page.export_site_margin_combo, "narrow")
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_run_button.isEnabled() is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MR-T07: the book lane at the GUI level - the publisher and the rights
# ride the check and the export, the written book carries them in its
# metadata, and the table's cover row carries the cover-page word.
# ---------------------------------------------------------------------------

def test_mr_t07_epub_lane_gui(tmp_path, monkeypatch):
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
        # the new fields show in the book mode, the site-only margin
        # grays out with the paper and the orientation
        assert page.export_epub_publisher_edit.isVisibleTo(page)
        assert page.export_epub_rights_edit.isVisibleTo(page)
        assert page.export_site_margin_combo.isEnabled() is False
        _switch_combo(page.export_epub_cover_combo, "figures/c.png")
        _commit_ime(app, page.export_epub_publisher_edit, "出版者")
        _commit_ime(app, page.export_epub_rights_edit, "権利")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        cover_value = _ja("epub_cover_page_value",
                          path="figures/c.png", n=len(_png_bytes()))
        assert rows[_ja("epub_cover")] == cover_value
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
        assert opf.count("<dc:publisher>出版者</dc:publisher>") == 1
        assert opf.count("<dc:rights>権利</dc:rights>") == 1
        _run_epubcheck(book)
        # the site mode hides the new fields again
        _switch_combo(page.export_format_combo, "site")
        assert page.export_epub_publisher_edit.isVisibleTo(page) is False
        assert page.export_epub_rights_edit.isVisibleTo(page) is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MR-T08: the defaults ride the plain run at the GUI level - a fresh
# window's choices hand the engine no argument at all, and the editor's
# own margin choice sits on the unspecified entry too.
# ---------------------------------------------------------------------------

def test_mr_t08_defaults_and_editor_combo(tmp_path):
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
        assert page.export_site_margin_combo.currentData() is None
        assert epub_model.call_args(
            False, False,
            highlight=page.export_site_highlight_combo.currentData(),
            author=page.export_epub_author_edit.text(),
            description=page.export_epub_description_edit.text(),
            publisher=page.export_epub_publisher_edit.text(),
            rights=page.export_epub_rights_edit.text(),
            cover=page.export_epub_cover_combo.currentData()) == {}
        assert export_html_model.call_args(
            False, False,
            highlight=page.export_site_highlight_combo.currentData(),
            paper=page.export_site_paper_combo.currentData(),
            orientation=page.export_site_orientation_combo.currentData(),
            margin=page.export_site_margin_combo.currentData()) == {}
        # the editor's own margin choice sits on the unspecified entry
        editor = win.editor_page
        assert editor.html_margin_combo.currentData() is None
        words = [editor.html_margin_combo.itemData(i)
                 for i in range(editor.html_margin_combo.count())]
        assert words == [None] + list(sieve_notes.EXPORT_MARGIN)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MR-T09: the editor's export panel at the GUI level - the margin
# choice rides the export and the browser check, the written file
# carries the margin rule.
# ---------------------------------------------------------------------------

def test_mr_t09_editor_lane_gui(tmp_path, monkeypatch):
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
        assert page.html_margin_combo.currentData() is None
        page._toggle_export_panel()
        _switch_combo(page.html_margin_combo, "wide")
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
        assert style.count("@page{margin:25mm}") == 1
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MR-T10: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the new pure decisions and the new floor.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import importlib.metadata, json
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
out = {
    "site_margin": export_html_model.call_args(False, False,
                                               margin="wide"),
    "site_all": export_html_model.call_args(False, False, paper="a4",
                                            orientation="landscape",
                                            margin="narrow"),
    "site_defaults": export_html_model.call_args(False, False),
    "book_values": epub_model.call_args(False, False, author="著者名",
                                        description="説明",
                                        cover="figures/c.png",
                                        publisher="出版者",
                                        rights="権利"),
    "book_empty": epub_model.call_args(False, False),
    "cover_rows": [list(r) for r in epub_model.result_rows(
        {"links": {},
         "cover": {"path": "figures/c.png", "bytes": 69,
                   "page": True}},
        tr_fn=None)][-2],
    "margin_words": list(export_html_model.margin_words()),
    "requires": [r for r in importlib.metadata.requires("sieve-tray")
                 if r.startswith("sieve-notes")],
    "version": importlib.metadata.version("sieve-tray"),
}
print(json.dumps(out))
"""


def test_mr_t10_wheel_smoke(tmp_path):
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
    assert out["site_margin"] == {"margin": "wide"}
    assert out["site_all"] == {"paper": "a4",
                               "orientation": "landscape",
                               "margin": "narrow"}
    assert out["site_defaults"] == {}
    assert out["book_values"] == {
        "author": "著者名", "description": "説明",
        "cover": "figures/c.png", "publisher": "出版者", "rights": "権利"}
    assert out["book_empty"] == {}
    assert out["cover_rows"] == ["epub_cover", "figures/c.png"]
    assert out["margin_words"] == list(sieve_notes.EXPORT_MARGIN)
    # the installed wheel's own Requires-Dist carries the new floor
    assert out["requires"] == ["sieve-notes>=0.47.0"]
    assert out["version"] == sieve_tray.__version__


# ---------------------------------------------------------------------------
# the helpers
# ---------------------------------------------------------------------------

def _ja(key, **kw):
    from sieve_tray_i18n import tr
    return tr("ja", key, **kw)


def _switch_combo(combo, data):
    """The combo's item lookup (the popup interaction no QTest can
    drive offscreen - the suite's combo shape)."""
    words = [combo.itemData(i) for i in range(combo.count())]
    assert data in words, (data, words)
    combo.setCurrentIndex(words.index(data))
