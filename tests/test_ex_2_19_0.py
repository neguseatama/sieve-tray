"""The 2.19.0 tests: the export page's electronic book (EPUB) format.

The model layer runs without Qt against the installed engine (the
0.25.0 floor) and pins the request's Chapter 5 values: the book's
default return (the chapter, link, embed and sha256 values), the
roots/hops/aliases selection, the title and language digest, the math
summary on a vault without formulas, and the refusals (the second run
on the same file, a book inside the vault, and the theme word the page
never sends).  The pure layer pins the engine call arguments of the
book's own choices (every off or empty choice hands no argument at
all, the site-only choices never ride the book call) and the row
builders (a return without the math value carries no math rows, the
sha256 row closes the table).  The page tests ride the real inputs
like the rest of the suite: QTest mouse clicks for the buttons and the
checkboxes, the default-app open replaced with a recorder, the file
dialogs stubbed, and the queued signal deliveries pumped with the
bounded no-clock pump.  The distribution smoke builds the wheel,
installs it into a fresh venv in a fresh folder and reads the new
controls out of the installed tree; the release gate parses every
Requires-Dist line of the built wheel with packaging.Requirement.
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
import sieve_tray_export_epub as epub_model
import sieve_tray_export_html as export_html_model
import sieve_tray_export_site as export_site_model
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_notes_page_gui import _pump
from test_pk_2_11_0 import _stage_smoke_modules
from test_rn_2_12_0 import (_click, _click_box, _pairs, _require_qt,
                            _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's Chapter 5 vault (UTF-8, LF): the same bytes every
# measurement and every pin of this file runs on.  The vault FOLDER
# NAME rides the book's default title (measured: the same bytes under
# another folder name produce a different digest), so the folder is
# always va2
VA2_NOTES = {
    "index.md": "# 索引\n\n[[計画書]] と [[プラン#先頭]] と [[plan]] と [[無い]]\n",
    "ideas/plan.md": "---\naliases: [計画書, プラン]\ntags: [t]\n---\n# 計画\n\n本文\n",
    "dup1.md": "# 重複\n\n本文\n",
    "dup2.md": "# 重複\n\n本文\n",
}


def _write_va2(root: Path) -> Path:
    for rel, text in VA2_NOTES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    att = root / "figures" / "u.png"
    att.parent.mkdir(parents=True, exist_ok=True)
    att.write_bytes(b"x")
    return root


# the request's Chapter 5 digests, measured with sieve-notes 0.25.0
# (the engine writes the zip with the fixed timestamp, so the same
# vault always produces the same bytes)
EPUB_DEFAULT_SHA256 = ("5e609c1310828fd3a12e646ce98010fe95226fee41bdbb4"
                       "fcc0bc4644e51c54c")
EPUB_ROOTS_SHA256 = ("389bfd83bfe0a2dc6b55518c520d986bb57f6cf61767f7348"
                     "6c2327b5cc3ddc2")
EPUB_TITLE_SHA256_PREFIX = "806001624c099ec8"


def _set_out_file(app, page, monkeypatch, path):
    """The real click on the destination button in the book mode, with
    the save dialog stubbed (no modal exec inside a tested flow)."""
    from PySide6.QtWidgets import QFileDialog
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName",
        staticmethod(lambda *a, **k: (str(path), "EPUB (*.epub)")))
    _click(app, page.export_site_outdir_button)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# the Chapter 5 values, pinned on the installed engine
# ---------------------------------------------------------------------------

def test_chapter5_epub_default(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    before = _vault_hashes(vault)
    out = tmp_path / "notes.epub"
    r = sieve_notes.export_epub(vault, str(out))
    assert r.get("error") is None
    assert r.get("chapters") == 4
    assert r.get("attachments") == 0
    assert r.get("attachments_skipped") == 0
    assert {k: v for k, v in r["links"].items() if v} == \
        {"resolved": 1, "broken": 3}
    assert r.get("embeds") == {"attached": 0, "unresolved": 0}
    assert r.get("path") == "notes.epub"
    assert r.get("sha256") == EPUB_DEFAULT_SHA256
    # the second run on the same file refuses (the engine's own
    # on-exists default), and a book inside the vault refuses
    r2 = sieve_notes.export_epub(vault, str(out))
    assert r2.get("error") == "output_exists"
    r3 = sieve_notes.export_epub(vault, str(vault / "inner.epub"))
    assert r3.get("error") == "output_inside_vault"
    assert _vault_hashes(vault) == before


def test_chapter5_epub_selection(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    r = sieve_notes.export_epub(vault, str(tmp_path / "notes.epub"),
                                roots=["index.md"], hops=1, aliases=True)
    assert r.get("chapters") == 2
    assert {k: v for k, v in r["links"].items() if v} == \
        {"resolved": 2, "broken": 1, "fragment_missing": 1}
    assert r.get("sha256") == EPUB_ROOTS_SHA256


def test_chapter5_epub_title_and_math(tmp_path):
    vault = _write_va2(tmp_path / "va2")
    titled = sieve_notes.export_epub(
        vault, str(tmp_path / "t.epub"), title="題名", lang="en")
    assert titled.get("chapters") == 4
    assert titled.get("sha256").startswith(EPUB_TITLE_SHA256_PREFIX)
    plain = sieve_notes.export_epub(vault, str(tmp_path / "p.epub"))
    mathed = sieve_notes.export_epub(vault, str(tmp_path / "m.epub"),
                                     math="mathml")
    # the math summary rides the return; on a vault without formulas
    # every count stays zero and no byte changes
    assert mathed.get("math") == {
        "rendered": 0, "not_rendered": 0,
        "reasons": {"empty": 0, "unbalanced": 0,
                    "unsupported_command": 0,
                    "unsupported_environment": 0}}
    assert mathed.get("sha256") == plain.get("sha256")
    # the theme word exists in the engine signature, the engine takes
    # the default only - the page never sends it (measured, not
    # assumed)
    themed = sieve_notes.export_epub(vault, str(tmp_path / "th.epub"),
                                     theme="dark")
    assert themed.get("error") == "invalid_arguments"


# ---------------------------------------------------------------------------
# the pure layer: the book's call arguments, the rows and the digest
# ---------------------------------------------------------------------------

def test_model_error_words_and_keys():
    # the refusal words are the engine's own list - Tray carries no
    # copy
    assert epub_model.error_words() == \
        tuple(sieve_notes.EXPORT_EPUB_ERROR_WORDS)
    for word in sieve_notes.EXPORT_EPUB_ERROR_WORDS:
        assert epub_model.error_key(word) == "export_epub_error_" + word
    # the on-exists words are the engine's own; the page sends error
    # and overwrite only (the alias word stays the engine's)
    assert "error" in sieve_notes.EXPORT_EPUB_ON_EXISTS
    assert "overwrite" in sieve_notes.EXPORT_EPUB_ON_EXISTS


def test_model_call_args():
    # every off or empty choice hands no argument at all
    assert epub_model.call_args(False, False) == {}
    assert epub_model.call_args(False, False, "") == {}
    assert epub_model.call_args(False, False, "   ") == {}
    # each choice carries its own value
    assert epub_model.call_args(True, False) == {"math": "mathml"}
    assert epub_model.call_args(False, True) == {"aliases": True}
    assert epub_model.call_args(False, False, "題名") == \
        {"title": "題名"}
    # the full combination - and never a site-only word
    extra = epub_model.call_args(True, True, "題名")
    assert extra == {"math": "mathml", "aliases": True,
                     "title": "題名"}
    assert set(extra) <= {"math", "aliases", "title"}


def test_model_rows():
    # a plain success return: the fixed rows in the engine's own
    # order, the sha256 row closing the table
    plain = {"chapters": 4, "attachments": 0, "attachments_skipped": 0,
             "links": {"resolved": 1, "broken": 3},
             "embeds": {"attached": 0, "unresolved": 0},
             "sha256": "a" * 64}
    rows = epub_model.result_rows(plain)
    d = dict(rows)
    keys = [k for k, _ in rows]
    assert d["export_epub_chapters"] == 4
    assert d["export_epub_attachments"] == 0
    assert d["export_epub_attachments_skipped"] == 0
    for w in sieve_notes.EXPORT_SITE_LINK_STATES:
        assert "export_epub_link_" + w in keys
    assert d["export_epub_link_resolved"] == 1
    assert d["export_epub_link_broken"] == 3
    for w in sieve_notes.EXPORT_SITE_EMBED_STATES:
        assert "export_epub_embed_" + w in keys
    assert "math_rendered" not in keys
    assert d["export_epub_sha256"] == "a" * 64
    assert keys[-1] == "export_epub_sha256"
    # the math rows ride before the closing sha256 row
    mathed = dict(plain, math={"rendered": 2, "not_rendered": 1,
                               "reasons": {}})
    keys = [k for k, _ in epub_model.result_rows(mathed)]
    assert "math_rendered" in keys
    assert "math_not_rendered" in keys
    assert keys.index("math_rendered") < keys.index(
        "export_epub_sha256")


def test_model_sha_matches():
    assert epub_model.sha_matches("aa", "aa") is True
    assert epub_model.sha_matches(None, "aa") is False
    assert epub_model.sha_matches("aa", "bb") is False


def test_model_default_site_call_unchanged():
    # the site lane's own arguments stay untouched by the format
    # choice: the default extras stay empty and the site rows keep
    # their shape
    assert export_html_model.call_args(False, False) == {}
    rows = export_site_model.result_rows({"pages": 1, "files": ["a"]})
    assert ("export_site_total_pages", 1) in rows
    assert ("export_site_manifest", None) in rows


# ---------------------------------------------------------------------------
# the GUI: the format choice on the export page (real clicks, the real
# engine)
# ---------------------------------------------------------------------------

def test_gui_export_page_epub(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out_file = tmp_path / "book" / "notes.epub"
    try:
        # the page starts on the site: the format combo carries the
        # two words, the title row is hidden, the site-only choices
        # are live
        assert page.export_format_combo.currentData() == "site"
        assert page.export_epub_title_edit.isHidden() is True
        assert page.export_site_theme_combo.isEnabled() is True
        assert page.export_site_attachments_cb.isEnabled() is True

        # the theme on first: the grayed choices keep their values
        # through the book excursion
        page.export_site_theme_combo.setCurrentIndex(
            list(sieve_notes.EXPORT_THEMES).index("dark"))

        # the format change (the real combo signal): the site-only
        # choices gray out, the title row shows, the sitemap button
        # goes gray (its open belongs to the site), the destination
        # row starts empty with the file wording
        page.export_format_combo.setCurrentIndex(1)
        assert page.export_format_combo.currentData() == "epub"
        for widget in (page.export_site_theme_combo,
                       page.export_site_embeds_cb,
                       page.export_site_toc_cb,
                       page.export_site_tag_pages_cb,
                       page.export_site_date_pages_cb,
                       page.export_site_attachments_cb):
            assert widget.isEnabled() is False
        assert page.export_epub_title_edit.isHidden() is False
        assert page.export_site_open_sitemap_button.isEnabled() is False
        assert page.export_site_outdir_edit.text() == ""
        assert page.export_site_outdir_edit.placeholderText() == \
            tr("ja", "export_epub_outfile_placeholder")
        assert page.export_site_outdir_button.text() == \
            tr("ja", "export_epub_browse_file")
        assert page.export_site_theme_combo.currentData() == "dark"

        # the worker carries exactly the book's arguments - the
        # site-only words never ride (the real engine ran the call)
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.job == "epub_preview"
        assert worker.roots is None
        assert worker.lang == "ja"
        assert worker.include_frontmatter is False
        # the 2.41.0 diagram choice starts on, so the book call
        # carries the engine's own diagrams flag
        assert worker.extra == {"diagrams": True}

        # the table carries the book's rows (the Chapter 5 values)
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_epub_chapters")] == "4"
        assert rows[tr("ja", "export_epub_attachments")] == "0"
        assert rows[tr("ja", "export_epub_attachments_skipped")] == "0"
        assert rows[tr("ja", "export_epub_link_resolved")] == "1"
        assert rows[tr("ja", "export_epub_link_broken")] == "3"
        assert rows[tr("ja", "export_epub_embed_attached")] == "0"
        assert tr("ja", "export_epub_sha256") in rows

        # the destination: the save dialog stubbed, the real click
        _set_out_file(app, page, monkeypatch, out_file)
        assert page.export_site_run_button.isEnabled()
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        assert out_file.exists()
        assert len(opened) == 0  # the open waits for its own click
        assert page.export_site_status_label.text() == \
            tr("ja", "export_epub_sha_same")
        assert page.export_site_open_sitemap_button.isEnabled() is False

        # the open: the parent folder of the written book, on this
        # click only
        _click(app, page.export_site_open_out_button)
        assert _pump(lambda: len(opened) == 1)
        assert Path(opened[0]).resolve() == out_file.parent.resolve()

        # the choices ride the settings: a second window on the same
        # store restores the book format and the title wording
        win2 = _export_window(tmp_path, vault)
        page2 = win2.export_site_page
        try:
            assert page2.export_format_combo.currentData() == "epub"
            assert page2.export_epub_title_edit.isHidden() is False
            assert page2.export_site_theme_combo.isEnabled() is False
        finally:
            win2.close()

        # back to the site: the grayed choices come back enabled with
        # their values, the title row hides, the destination row
        # starts empty with the folder wording
        page.export_format_combo.setCurrentIndex(0)
        assert page.export_format_combo.currentData() == "site"
        for widget in (page.export_site_theme_combo,
                       page.export_site_embeds_cb,
                       page.export_site_toc_cb,
                       page.export_site_tag_pages_cb,
                       page.export_site_date_pages_cb,
                       page.export_site_attachments_cb):
            assert widget.isEnabled() is True
        assert page.export_epub_title_edit.isHidden() is True
        assert page.export_site_outdir_edit.text() == ""
        assert page.export_site_outdir_edit.placeholderText() == \
            tr("ja", "export_site_outdir_placeholder")
        assert page.export_site_theme_combo.currentData() == "dark"

        # the site export in the site mode writes byte-identical pages
        # to the direct engine call on the same choices (the book
        # excursion adds nothing - the dark theme keeps riding the site
        # call, like every other choice)
        out = tmp_path / "site"
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        _set_out_dir(app, page, monkeypatch, out)
        _click(app, page.export_site_run_button)
        # the done handler's own line is the completion signal - the
        # open button stayed lit from the book's export, so it cannot
        # mark this run's end
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_site_manifest_same"))
        plain_dir = tmp_path / "plain"
        sieve_notes.export_vault(vault, str(plain_dir), theme="dark")
        assert _sha256(out / "index.html") == \
            _sha256(plain_dir / "index.html")
        # the site's sitemap button lights with the site's export
        assert page.export_site_open_sitemap_button.isEnabled() is True

        assert _vault_hashes(vault) == _vault_hashes(_write_va2(
            tmp_path / "va2-ref"))
    finally:
        win.close()


def test_gui_export_page_epub_refusals(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_va2(tmp_path / "va2")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out_file = tmp_path / "book" / "notes.epub"
    try:
        page.export_format_combo.setCurrentIndex(1)
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())

        # a book inside the vault refuses, and the word's guidance
        # shows (the save dialog stubbed to the vault's inner path)
        _set_out_file(app, page, monkeypatch, vault / "inner.epub")
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_epub_error_output_inside_vault"))
        assert "inner.epub" not in [p.name for p in vault.iterdir()]

        # the real destination: the export writes and the book's
        # digest matches the check's
        _set_out_file(app, page, monkeypatch, out_file)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        assert out_file.exists()
        assert page.export_site_status_label.text() == \
            tr("ja", "export_epub_sha_same")

        # the second export on the same file refuses (the overwrite
        # checkbox is off): the file's guidance shows, the check's
        # digest stays, so the retry can compare
        page.export_site_open_out_button.setEnabled(False)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_epub_error_output_exists"))
        assert page.export_site_open_out_button.isEnabled() is False

        # the overwrite on: the export writes over the file
        _click_box(app, page.export_site_overwrite_cb)
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_out_button.isEnabled())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_epub_sha_same")

        # a changed title voids the check: the table empties, the
        # export waits for the next check, one line says so
        page.export_epub_title_edit.setText("題名")
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_run_button.isEnabled() is False
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")

        # the next check runs with the title (the book's own choice
        # rides the call), the export writes, the digest matches
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.extra == {"title": "題名", "diagrams": True}
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_epub_chapters")] == "4"
        _click(app, page.export_site_run_button)
        # the completion signal is the done handler's own line - the
        # open button stayed lit from the overwrite's export, so the
        # label pump is what waits for this run's end
        assert _pump(lambda: page.export_site_status_label.text() ==
                     tr("ja", "export_epub_sha_same"))
        assert page.export_site_open_out_button.isEnabled()

        # the roots mode rides the same parts the site uses
        _click(app, page.scope_roots_radio)
        page.export_site_roots_edit.setPlainText("index.md")
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        worker = page._export_worker
        assert worker.roots == ["index.md"]
        assert worker.hops == 1
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_epub_chapters")] == "2"

        assert _vault_hashes(vault) == _vault_hashes(_write_va2(
            tmp_path / "va2-ref"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the registration, the i18n completeness and the public-text watch
# ---------------------------------------------------------------------------

def test_registration_i18n_word_completeness():
    # the page registration stays the 30-row table (the book rides the
    # export page, no new page)
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 40
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert "export_site" in keys

    # every engine word carries a display name in both languages
    from sieve_tray_i18n import STRINGS, tr
    for lang in ("ja", "en"):
        for word in sieve_notes.EXPORT_EPUB_ERROR_WORDS:
            key = epub_model.error_key(word)
            assert tr(lang, key) != key
        for word in sieve_notes.EXPORT_SITE_LINK_STATES:
            key = epub_model.link_state_key(word)
            assert tr(lang, key) != key
        for word in sieve_notes.EXPORT_SITE_EMBED_STATES:
            key = epub_model.embed_state_key(word)
            assert tr(lang, key) != key
        for key in ("export_format_label", "export_format_tooltip",
                    "export_format_site", "export_format_epub",
                    "export_epub_title_label",
                    "export_epub_title_tooltip",
                    "export_epub_title_placeholder",
                    "export_epub_outfile_label",
                    "export_epub_outfile_placeholder",
                    "export_epub_browse_file",
                    "export_epub_chapters",
                    "export_epub_attachments",
                    "export_epub_attachments_skipped",
                    "export_epub_sha256",
                    "export_epub_sha_same", "export_epub_sha_differs"):
            assert tr(lang, key) != key
        # ja and en carry the same key set
        assert set(STRINGS["en"]) == set(STRINGS["ja"])

    # the docs and the CHANGELOG carry the release
    text = (REPO_ROOT / "docs" / "export-page.md").read_text(
        encoding="utf-8")
    assert "2.19.0" in text
    assert "電子書籍（EPUB）" in text
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [2.19.0]" in changelog

    # the public-text watch passes on the whole tree
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# the distribution smoke: the wheel carries the new controls, and the
# release gate reads the wheel's own METADATA
# ---------------------------------------------------------------------------

EP_SMOKE_SCRIPT = """\
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
out = {"rows": len(gui.PAGE_DEFS),
       "format_combo": hasattr(win.export_site_page,
                               "export_format_combo"),
       "epub_title_edit": hasattr(win.export_site_page,
                                  "export_epub_title_edit")}
win.close()
print(json.dumps(out))
"""


def test_wheel_carries_epub_controls(tmp_path):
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
        [str(py), "-c", EP_SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["rows"] == 40
    assert out["format_combo"] is True
    assert out["epub_title_edit"] is True


@pytest.fixture(scope="module")
def gate_wheel_path(tmp_path_factory):
    """Build the wheel once for the release gate (the PD-T06 way)."""
    dist = tmp_path_factory.mktemp("ep-gate-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_wheel_requires_dist_gate(gate_wheel_path):
    """The release gate: every Requires-Dist line of the built wheel's
    METADATA parses with packaging.Requirement - one broken line stops
    the release here, before anything ships."""
    reqs_mod = pytest.importorskip("packaging.requirements")
    import zipfile
    with zipfile.ZipFile(gate_wheel_path) as z:
        meta_name = next(n for n in z.namelist()
                         if n.endswith(".dist-info/METADATA"))
        meta = z.read(meta_name).decode("utf-8")
    reqs = [line for line in meta.splitlines()
            if line.startswith("Requires-Dist:")]
    assert reqs, "the wheel METADATA carries no Requires-Dist"
    for line in reqs:
        reqs_mod.Requirement(line.split(":", 1)[1].strip())
