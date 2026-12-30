"""The 2.23.0 tests: the footnote draw choice on the four export
lanes and the footnote count rows of the returns.

The pure layer runs without Qt against the installed engine (the
0.25.0 floor) and re-pins the measured footnote values: the one-note
HTML export renders 2 / 1 / 1, the three-note vault and the book carry
5 / 1 / 1, the two-slide deck carries 2 / 1 / 0, and the engine 0.25.0
answers its own defaults with the same counts (it draws the footnotes
by default).  The argument
builders pin that an off choice hands the engine no argument at all
and an on one carries the engine's own draw word, read from the
engine's ``EXPORT_FOOTNOTES`` - Tray carries no copy of the word.  The
row builders pin that a return without the counts adds no row and a
zero count rides as a zero row.  The default-outputs test keeps every
lane byte-identical between the Tray's own call and the engine's plain
call, and the preview test keeps the engine's own footnote HTML
verbatim.  The page tests ride the real inputs like the rest of the
suite: QTest mouse clicks for the buttons and the checkboxes, the file
dialogs stubbed, and the queued signal deliveries pumped with the
bounded no-clock pump - the worker arguments are read after the real
engine ran the call, the changed choice voids the check, and the saved
value is shared across the format switch.  The wheel smoke builds the
wheel, installs it into a fresh venv and reads the three checkboxes
out of the installed tree.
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
import sieve_tray_editor as editor
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
import sieve_tray_export_site as export_site_model
import sieve_tray_export_slides as slides_model
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _click_box, _pairs, _require_qt,
                            _vault_hashes, _editor_window)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the chapter-5 fixture (the footnote vault): three notes - the n1
# note with two defined footnotes (one with an indented continuation
# line), one undefined marker and one unused definition; the n2 note
# with one footnote of its own; the deck note whose two slides each
# carry one footnote and whose second slide re-references the first
# slide's definition (no definition inside that slide)
FN_NOTES = {
    "n1.md": ("# 一\n\n一[^a] 二[^b] 未[^x]\n\n"
              "[^a]: 甲\n    続き\n\n[^b]: 乙\n\n"
              "[^y]: 使われない\n"),
    "n2.md": ("# 二\n\nに[^c]\n\n[^c]: しー\n"),
    "deck.md": ("# デッキ\n\n一枚目の本文[^s]\n\n[^s]: えす\n\n"
                "---\n\n二枚目の本文[^t] さい[^s]\n\n"
                "[^t]: てぃー\n"),
}


def _write_fn_vault(root: Path) -> Path:
    for rel, text in FN_NOTES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    return root


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# FN-T01: the draw word and the call arguments - the off choice hands
# no argument at all, the on one carries the engine's own word, and
# the word rides the engine's own EXPORT_FOOTNOTES (no Tray copy).
# ---------------------------------------------------------------------------

def test_fn_t01_draw_word_and_call_args():
    # the draw word: the engine's own default word (the engine 0.25.0
    # draws the footnotes on its own default), read from the engine's
    # call signature at call time
    word = export_html_model.footnotes_draw_word()
    assert word == "render"
    assert word in sieve_notes.EXPORT_FOOTNOTES
    default = inspect_default()
    assert word == default

    # the export lanes' call arguments: off hands no argument at all
    assert export_html_model.call_args(False, False) == {}
    assert export_html_model.call_args(False, False, False) == {}
    assert export_html_model.call_args(False, False, footnotes=False) == {}
    # the footnote draw alone
    assert export_html_model.call_args(False, False, footnotes=True) == \
        {"footnotes": word}
    # combined with every other choice (the site lane's shape)
    assert export_html_model.call_args(
        True, True, True, theme="dark", aliases=True, tag_pages=True,
        date_pages=True, footnotes=True, component=True,
        where_lines=["tag: x"], exclude_lines=["a.md"]) == {
        "math": "mathml", "toc": True, "embeds": "expand",
        "theme": "dark", "aliases": True, "tag_pages": True,
        "date_pages": True, "footnotes": word, "component": True,
        "where": ["tag: x"], "exclude": ["a.md"]}
    # combined with the speaker notes (the slides lane's shape)
    assert export_html_model.call_args(
        False, False, theme=None, aliases=False,
        speaker_notes="split", footnotes=True) == {
        "speaker_notes": "split", "footnotes": word}

    # the book lane's own builder: off hands no argument, on carries
    # the same engine word, and the site-only choices never ride
    assert epub_model.call_args(False, False) == {}
    assert epub_model.call_args(False, False, footnotes=True) == \
        {"footnotes": word}
    assert epub_model.call_args(True, True, "Title", footnotes=True) == \
        {"math": "mathml", "aliases": True, "title": "Title",
         "footnotes": word}

    # the count words: the closed 0.19.1 return shape the rows ride
    assert export_html_model.FOOTNOTE_COUNT_WORDS == \
        ("rendered", "undefined", "unused")


def inspect_default():
    """The engine's own raw default of the footnotes argument (read
    from the engine's own call signature at call time)."""
    import inspect
    return inspect.signature(sieve_notes.export_html).parameters[
        "footnotes"].default


# ---------------------------------------------------------------------------
# FN-T02: the footnote count rows - a return without the footnotes
# value adds no row, a zero count rides as a zero row, and the rows
# land at the place each lane's table keeps them.
# ---------------------------------------------------------------------------

def test_fn_t02_footnote_rows():
    build = export_html_model.footnote_rows
    # no value at all: no rows
    assert build(None) == []
    assert build({}) == []
    assert build("x") == []
    # the zero row: a count of zero rides as a zero row
    assert build({"rendered": 0, "undefined": 0, "unused": 0}) == [
        ("footnote_rendered", 0),
        ("footnote_undefined", 0),
        ("footnote_unused", 0),
    ]
    # the words the return carries only (a partial dict keeps its keys)
    assert build({"rendered": 2}) == [("footnote_rendered", 2)]

    # the lane tables: the site carries the rows at the end (after the
    # math), the book carries them before the closing sha256 row, the
    # slides carry them at the end
    site_rows = export_site_model.result_rows(
        {"pages": 3, "attachments": 0,
         "links": {"resolved": 0, "outside": 0, "broken": 0,
                   "ambiguous": 0, "fragment_missing": 0},
         "embeds": {"attached": 0, "unresolved": 0},
         "footnotes": {"rendered": 5, "undefined": 1, "unused": 1}})
    assert site_rows[-3:] == [
        ("footnote_rendered", 5),
        ("footnote_undefined", 1),
        ("footnote_unused", 1),
    ]
    site_plain = export_site_model.result_rows(
        {"pages": 3, "attachments": 0,
         "links": {"resolved": 0, "outside": 0, "broken": 0,
                   "ambiguous": 0, "fragment_missing": 0},
         "embeds": {"attached": 0, "unresolved": 0}})
    assert all(k not in dict(site_plain)
               for k in ("footnote_rendered", "footnote_undefined",
                         "footnote_unused"))

    epub_rows = epub_model.result_rows(
        {"chapters": 3, "attachments": 0, "attachments_skipped": 0,
         "links": {"resolved": 0, "outside": 0, "broken": 0,
                   "ambiguous": 0, "fragment_missing": 0},
         "embeds": {"attached": 0, "unresolved": 0},
         "footnotes": {"rendered": 5, "undefined": 1, "unused": 1},
         "sha256": "abc"})
    keys = [k for k, _ in epub_rows]
    assert keys.index("footnote_rendered") == len(keys) - 4
    assert keys.index("export_epub_sha256") == len(keys) - 1

    slides_rows = slides_model.result_rows(
        {"slides": 2, "split": "hr", "attachments": 0,
         "links": {"resolved": 0, "outside": 0, "broken": 0,
                   "ambiguous": 0, "fragment_missing": 0},
         "embeds": {"attached": 0, "unresolved": 0},
         "path": "deck.slides.html", "sha256": "abc",
         "footnotes": {"rendered": 2, "undefined": 1, "unused": 0}})
    assert slides_rows[-3:] == [
        ("footnote_rendered", 2),
        ("footnote_undefined", 1),
        ("footnote_unused", 0),
    ]


# ---------------------------------------------------------------------------
# FN-T03: the engine's own values, re-pinned on the installed 0.19.1
# (the chapter-5 fixture): the one-note HTML, the three-note vault,
# the book and the slide deck - and the calls without the choice
# answer without the footnotes key.  The i18n keys cover the words in
# both languages, with none missing and none extra.
# ---------------------------------------------------------------------------

def test_fn_t03_engine_values(tmp_path):
    from sieve_tray_i18n import tr
    vault = _write_fn_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    out1 = tmp_path / "html"
    r1 = sieve_notes.export_html(vault, "n1.md", out1, footnotes="render")
    assert r1.get("error") is None
    assert r1["footnotes"] == {"rendered": 2, "undefined": 1, "unused": 1}

    out2 = tmp_path / "site"
    r2 = sieve_notes.export_vault(vault, out2, footnotes="render")
    assert r2.get("error") is None
    assert r2["pages"] == 3
    assert r2["footnotes"] == {"rendered": 5, "undefined": 1, "unused": 1}

    book = tmp_path / "book" / "notes.epub"
    r3 = sieve_notes.export_epub(vault, book, footnotes="render")
    assert r3.get("error") is None
    assert r3["chapters"] == 3
    assert r3["footnotes"] == {"rendered": 5, "undefined": 1, "unused": 1}

    out4 = tmp_path / "slides"
    r4 = sieve_notes.export_slides(vault, "deck.md", out4,
                                   footnotes="render")
    assert r4.get("error") is None
    assert r4["slides"] == 2
    # the footnote definitions resolve inside the slide that references
    # them only: the second slide's re-reference of the first slide's
    # definition has none of its own
    assert r4["footnotes"] == {"rendered": 2, "undefined": 1, "unused": 0}

    # the defaults: the engine 0.25.0 draws the footnotes on its own
    # default, so every lane answers with the same counts the explicit
    # render calls answer with
    out1b = tmp_path / "html-d"
    r1b = sieve_notes.export_html(vault, "n1.md", out1b)
    assert r1b["footnotes"] == {"rendered": 2, "undefined": 1,
                                "unused": 1}
    out2b = tmp_path / "site-d"
    r2b = sieve_notes.export_vault(vault, out2b)
    assert r2b["footnotes"] == {"rendered": 5, "undefined": 1,
                                "unused": 1}
    book2 = tmp_path / "book-d" / "notes.epub"
    r3b = sieve_notes.export_epub(vault, book2)
    assert r3b["footnotes"] == {"rendered": 5, "undefined": 1,
                                "unused": 1}
    out4b = tmp_path / "slides-d"
    r4b = sieve_notes.export_slides(vault, "deck.md", out4b)
    assert r4b["footnotes"] == {"rendered": 2, "undefined": 1,
                                "unused": 0}

    # the word completeness: the row words and the return's own keys
    # agree, and every word carries its display name in both languages
    words = list(r2["footnotes"].keys())
    assert sorted(words) == sorted(export_html_model.FOOTNOTE_COUNT_WORDS)
    for word in export_html_model.FOOTNOTE_COUNT_WORDS:
        key = export_html_model.footnote_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, key)
    assert tr("ja", "footnotes_draw_cb") != "footnotes_draw_cb"
    assert tr("en", "footnotes_draw_cb") != "footnotes_draw_cb"

    # the vault stays byte-identical through every run
    assert _vault_hashes(vault) == before


# ---------------------------------------------------------------------------
# FN-T04: the default bytes - the Tray's own call (the pure builder's
# empty dict) writes the same bytes the engine's plain call writes,
# and the drawn footnotes change the bytes.
# ---------------------------------------------------------------------------

def test_fn_t04_default_bytes_identical(tmp_path):
    vault = _write_fn_vault(tmp_path / "vault")

    # the export_html lane
    a = tmp_path / "a"
    b = tmp_path / "b"
    r = sieve_notes.export_html(vault, "n1.md", a,
                                **export_html_model.call_args(False, False))
    assert r.get("error") is None
    r2 = sieve_notes.export_html(vault, "n1.md", b)
    assert _sha256(a / "n1.html") == _sha256(b / "n1.html")

    # the site lane
    c = tmp_path / "c"
    d = tmp_path / "d"
    sieve_notes.export_vault(vault, c,
                             **export_html_model.call_args(False, False))
    sieve_notes.export_vault(vault, d)
    for name in ("n1.html", "n2.html", "deck.html"):
        assert _sha256(c / name) == _sha256(d / name), name

    # the slides lane
    e = tmp_path / "e"
    f = tmp_path / "f"
    re_ = sieve_notes.export_slides(
        vault, "deck.md", e,
        **export_html_model.call_args(False, False))
    re2 = sieve_notes.export_slides(vault, "deck.md", f)
    assert re_["sha256"] == re2["sha256"]

    # the book lane
    g = tmp_path / "g" / "a.epub"
    h = tmp_path / "h" / "a.epub"
    rg = sieve_notes.export_epub(vault, g,
                                 **epub_model.call_args(False, False))
    rh = sieve_notes.export_epub(vault, h)
    assert rg["sha256"] == rh["sha256"]
    assert rg["footnotes"] == {"rendered": 5, "undefined": 1,
                               "unused": 1}

    # the drawn footnotes differ from the kept-raw bytes and carry the
    # counts (the engine 0.25.0's own default draws them, so the drawn
    # form is compared against the engine's explicit raw word)
    raw = tmp_path / "raw"
    rr = sieve_notes.export_html(vault, "n1.md", raw, footnotes="raw")
    assert rr.get("error") is None
    assert "footnotes" not in rr
    drawn = tmp_path / "drawn"
    rd = sieve_notes.export_html(
        vault, "n1.md", drawn,
        **export_html_model.call_args(False, False, footnotes=True))
    assert rd["footnotes"] == {"rendered": 2, "undefined": 1, "unused": 1}
    assert _sha256(drawn / "n1.html") == _sha256(b / "n1.html")
    assert _sha256(drawn / "n1.html") != _sha256(raw / "n1.html")
    html = (drawn / "n1.html").read_text(encoding="utf-8")
    assert '<section class="footnotes">' in html
    assert 'href="#fn-a"' in html


# ---------------------------------------------------------------------------
# FN-T05: the preview - the engine's own footnote HTML rides the pane
# verbatim (Tray draws no footnote of its own), and the default call
# keeps the previous bytes.
# ---------------------------------------------------------------------------

def test_fn_t05_preview_footnotes():
    text = FN_NOTES["n1.md"]
    plain = editor.render_preview(text, [], math=False)
    drawn = editor.render_preview(text, [], math=False, footnotes=True)

    # the default doc stays the previous shape: no footnote section,
    # the definition paragraphs stay verbatim paragraphs
    assert '<section class="footnotes">' not in plain["html"]
    assert "[^a]: 甲" in plain["html"]
    assert "footnote" not in plain["html"]

    # the drawn doc: the engine's own section and references
    assert '<section class="footnotes">' in drawn["html"]
    assert '<li id="fn-a">' in drawn["html"]
    assert '<li id="fn-b">' in drawn["html"]
    assert 'href="#fnref-a"' in drawn["html"]
    # the definition paragraphs left the body, the referenced ones
    # gather at the end
    assert "<p>[^a]" not in drawn["html"]
    assert drawn["html"].index('<section class="footnotes">') > \
        drawn["html"].index("一")
    # the marker without a definition stays as written
    assert "[^x]" in drawn["html"]
    # the unused definition does not appear
    assert "使われない" not in drawn["html"]
    # the links and the headings stay the plain shape's lists
    assert drawn["links"] == plain["links"]
    assert drawn["headings"] == plain["headings"]

    # the same input always produces the same bytes
    again = editor.render_preview(text, [], math=False, footnotes=True)
    assert again["html"] == drawn["html"]


# ---------------------------------------------------------------------------
# FN-T06: the editor's export panel GUI - the draw checkbox rides the
# real clicks: the export carries the draw word and the drawn file
# carries the engine's own section, the browser check carries the same
# choice, the choice rides the settings, and the vault stays intact.
# ---------------------------------------------------------------------------

def test_fn_t06_editor_footnotes_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_fn_vault(tmp_path / "vault")
    (vault / "check.md").write_bytes(FN_NOTES["n1.md"].encode("utf-8"))
    before = _vault_hashes(vault)
    out = tmp_path / "html"
    out.mkdir()
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("check.md")
        _click(app, page.html_button)
        assert not page.export_panel.isHidden()
        # the checkbox starts off (the off choice hands the engine no
        # argument)
        assert page.html_footnotes_cb.isChecked() is False

        # the draw choice rides the settings (the real click on the
        # indicator)
        _click_box(app, page.html_footnotes_cb)
        assert page.html_footnotes_cb.isChecked() is True
        assert page.storage.get_setting("editor_html_footnotes") == "1"

        # the export folder (the dialog stubbed), the real click
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.html_dir_button)
        assert page.html_export_button.isEnabled()
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_open_button.isEnabled())
        # the worker carried exactly the draw word (the other choices
        # start on the engine's own defaults)
        word = export_html_model.footnotes_draw_word()
        assert page._html_worker.extra == {"footnotes": word,
                                           "diagrams": True}
        # the real engine ran the call: the drawn file carries the
        # engine's own footnote section
        assert b'<section class="footnotes">' in \
            (out / "check.html").read_bytes()
        # the status carries the count rows of the return
        status = page.html_status_label.text()
        for key, count in (("footnote_rendered", "2"),
                           ("footnote_undefined", "1"),
                           ("footnote_unused", "1")):
            assert tr("ja", key) + ": " + count in status
        # the note body never reaches the status
        assert "甲" not in status and "乙" not in status \
            and "続き" not in status

        # the browser check carries the same choice (the open is
        # replaced with a recorder)
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        _click(app, page.html_browser_button)
        assert _pump(lambda: page.html_browser_button.isEnabled()
                     and opened)
        assert page._html_worker.extra == {
            "math": "mathml", "footnotes": word, "diagrams": True}
        check_file = Path(opened[0])
        assert check_file.exists()
        assert b'<section class="footnotes">' in check_file.read_bytes()
        check_status = page.html_status_label.text()
        assert tr("ja", "footnote_rendered") + ": 2" in check_status
        assert "甲" not in check_status

        # the vault stays byte-identical through every run
        assert _vault_hashes(vault) == before

        # the choice rides the settings: a second window restores it
        win.close()
        win2 = _editor_window(tmp_path, vault)
        assert win2.editor_page.html_footnotes_cb.isChecked() is True
        win2.close()
        return
    finally:
        try:
            win.close()
        except RuntimeError:
            pass


# ---------------------------------------------------------------------------
# FN-T07: the export page GUI - the shared draw checkbox rides the
# site lane and the book lane with the same saved value, the check
# runs the real engine, the counts land in the table, and a changed
# choice voids the check (the re-confirmation rule).
# ---------------------------------------------------------------------------

def test_fn_t07_export_page_footnotes_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_fn_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    word = export_html_model.footnotes_draw_word()
    try:
        assert page.export_site_footnotes_cb.isChecked() is False
        page.export_site_vault_edit.setText(str(vault))

        # the plain check: no argument, and the engine 0.25.0's own
        # default draws the footnotes, so the count rows ride already
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        # the 2.41.0 diagram choice starts on (the site call carries
        # the engine's own diagrams flag)
        assert page._export_worker.extra == {"diagrams": True}
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "footnote_rendered")] == "5"
        assert rows[tr("ja", "footnote_undefined")] == "1"
        assert rows[tr("ja", "footnote_unused")] == "1"

        # draw the footnotes: the real click, the saved value (shared
        # by the two lanes), the check carries the draw word, the
        # table gains the count rows
        _click_box(app, page.export_site_footnotes_cb)
        assert page.export_site_footnotes_cb.isChecked() is True
        assert page.storage.get_setting("export_footnotes") == "1"
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert page._export_worker.extra == {"footnotes": word,
                                             "diagrams": True}
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "footnote_rendered")] == "5"
        assert rows[tr("ja", "footnote_undefined")] == "1"
        assert rows[tr("ja", "footnote_unused")] == "1"

        # the export rides the same values the check ran with (the
        # dialog stubbed, the real click)
        out = tmp_path / "site"
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        assert page._export_worker.extra == {"footnotes": word,
                                             "diagrams": True}
        assert b'<section class="footnotes">' in \
            (out / "n1.html").read_bytes()

        # a changed choice voids the check (the re-confirmation rule)
        _click_box(app, page.export_site_footnotes_cb)
        assert page.export_site_footnotes_cb.isChecked() is False
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")
        assert page.storage.get_setting("export_footnotes") == "0"

        # the book lane shares the saved value: draw again, switch the
        # format, the check carries the same draw word
        _click_box(app, page.export_site_footnotes_cb)
        page.export_format_combo.setCurrentIndex(1)
        assert page.export_format_combo.currentData() == "epub"
        assert page.export_site_footnotes_cb.isChecked() is True
        book = tmp_path / "book" / "notes.epub"
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert page._export_worker.job == "epub_preview"
        assert page._export_worker.extra == {"footnotes": word,
                                             "diagrams": True}
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_epub_chapters")] == "3"
        assert rows[tr("ja", "footnote_rendered")] == "5"
        assert rows[tr("ja", "footnote_undefined")] == "1"
        assert rows[tr("ja", "footnote_unused")] == "1"

        # the book export: the save dialog stubbed, the real click
        monkeypatch.setattr(
            QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(book), "EPUB (*.epub)")))
        _click(app, page.export_site_outdir_button)
        assert page.export_site_run_button.isEnabled()
        _click(app, page.export_site_run_button)
        assert _pump(lambda: book.exists()
                     and page.export_site_status_label.text()
                     == tr("ja", "export_epub_sha_same"))
        assert page._export_worker.extra == {"footnotes": word,
                                             "diagrams": True}
        assert book.exists()

        # the vault stays byte-identical through every run
        assert _vault_hashes(vault) == before

        # the shared saved value: a second window on the site restores
        # the drawn state
        win.close()
        win2 = _export_window(tmp_path, vault)
        assert win2.export_site_page.export_site_footnotes_cb \
            .isChecked() is True
        win2.close()
        return
    finally:
        try:
            win.close()
        except RuntimeError:
            pass


# ---------------------------------------------------------------------------
# FN-T08: the slides page GUI - the draw checkbox rides the browser
# check and the export, the counts land in the table, and the choice
# rides the settings.
# ---------------------------------------------------------------------------

def test_fn_t08_slides_footnotes_gui(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_fn_vault(tmp_path / "vault")
    before = _vault_hashes(vault)
    win = _export_window(tmp_path, vault)
    page = win.slides_page
    word = export_html_model.footnotes_draw_word()
    try:
        assert page.slides_footnotes_cb.isChecked() is False
        page.slides_vault_edit.setText(str(vault))
        page.slides_note_edit.setText("deck")

        # draw the footnotes (the real click, the saved value)
        _click_box(app, page.slides_footnotes_cb)
        assert page.slides_footnotes_cb.isChecked() is True
        assert page.storage.get_setting("slides_footnotes") == "1"

        # the browser check carries the draw word (the open is
        # replaced with a recorder)
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        _click(app, page.slides_browser_button)
        assert _pump(lambda: page.slides_browser_button.isEnabled()
                     and opened)
        assert page._slides_worker.extra["footnotes"] == word
        check_file = Path(opened[0])
        assert check_file.exists()
        assert b'<section class="footnotes">' in check_file.read_bytes()
        assert "えす" not in page.slides_status_label.text()

        # the export (the dialog stubbed, the real click): the counts
        # land in the table
        out = tmp_path / "slides"
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.slides_outdir_button)
        assert page.slides_run_button.isEnabled()
        _click(app, page.slides_run_button)
        assert _pump(lambda: page.slides_open_slides_button.isEnabled())
        assert page._slides_worker.extra["footnotes"] == word
        rows = dict(_pairs(page.slides_result_table))
        assert rows[tr("ja", "footnote_rendered")] == "2"
        assert rows[tr("ja", "footnote_undefined")] == "1"
        assert rows[tr("ja", "footnote_unused")] == "0"
        assert b'<section class="footnotes">' in \
            (out / "deck.slides.html").read_bytes()

        # the vault stays byte-identical through every run
        assert _vault_hashes(vault) == before

        # the choice rides the settings: a second window restores it
        win.close()
        win2 = _export_window(tmp_path, vault)
        assert win2.slides_page.slides_footnotes_cb.isChecked() is True
        win2.close()
        return
    finally:
        try:
            win.close()
        except RuntimeError:
            pass


# ---------------------------------------------------------------------------
# FN-T09: the in-app preview - the draw checkbox rides the preview
# worker's own call, and the pane shows the engine's rendered HTML.
# ---------------------------------------------------------------------------

def test_fn_t09_preview_worker_footnotes(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_fn_vault(tmp_path / "vault")
    (vault / "check.md").write_bytes(FN_NOTES["n1.md"].encode("utf-8"))
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    try:
        page.open_note_relpath("check.md")
        widget = page._current_editor()
        assert widget is not None
        # the pane's display is replaced with a recorder (the pure
        # render is pinned in FN-T05; the worker's own arguments are
        # what the checkbox drives)
        shown = []
        monkeypatch.setattr(page.preview_pane, "set_result",
                            lambda out: shown.append(out))

        # the default: the worker hands no footnote choice
        page._run_preview_update(widget)
        assert page._preview_worker.footnotes is False
        assert _pump(lambda: len(shown) == 1)
        assert '<section class="footnotes">' not in shown[0]["html"]

        # the drawn choice: the worker hands the choice and the pane
        # receives the engine's own footnote HTML
        _click_box(app, page.html_footnotes_cb)
        page._run_preview_update(widget)
        assert page._preview_worker.footnotes is True
        assert _pump(lambda: len(shown) == 2)
        assert '<section class="footnotes">' in shown[1]["html"]
        assert '<li id="fn-a">' in shown[1]["html"]
    finally:
        win.close()


# ---------------------------------------------------------------------------
# FN-T10: the wheel smoke - the wheel installs into a fresh venv and
# the installed tree carries the three checkboxes and the word map.
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
import sieve_tray_export_html as export_html_model
from sieve_tray_i18n import tr
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
out = {"rows": len(gui.PAGE_DEFS),
       "editor_footnotes": hasattr(win.editor_page, "html_footnotes_cb"),
       "site_footnotes": hasattr(win.export_site_page,
                                 "export_site_footnotes_cb"),
       "slides_footnotes": hasattr(win.slides_page,
                                   "slides_footnotes_cb"),
       "draw_word": export_html_model.footnotes_draw_word(),
       "ja_draw": tr("ja", "footnotes_draw_cb"),
       "en_draw": tr("en", "footnotes_draw_cb"),
       "ja_count": tr("ja", "footnote_rendered"),
       "en_count": tr("en", "footnote_rendered")}
win.close()
print(json.dumps(out))
"""


def test_fn_t10_wheel_smoke(tmp_path):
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
    # smoke measures the wheel's own completeness)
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
    assert out["rows"] == 40
    assert out["editor_footnotes"] is True
    assert out["site_footnotes"] is True
    assert out["slides_footnotes"] is True
    assert out["draw_word"] == "render"
    assert out["ja_draw"] != "footnotes_draw_cb"
    assert out["en_draw"] != "footnotes_draw_cb"
    assert out["ja_count"] != "footnote_rendered"
    assert out["en_count"] != "footnote_rendered"
