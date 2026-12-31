"""The 2.15.0 tests (MA-T01 .. MA-T05): the math render and the table
of contents on the HTML export lanes.

The model layer runs without Qt against the installed engine (the
0.17.0 floor) and pins the request's Chapter 5 values on the math note:
the export return's math counts, the two MathML fragments in the body,
the refused expression kept as the raw text, the off call's
byte-identical output, the count rows, the engine call arguments of the
two checkboxes, and the browser check folder's fixed per-note places.
The page tests ride the real inputs like the rest of the suite: QTest
mouse clicks for the buttons, the default-browser open replaced with a
recorder, the file dialogs stubbed (no modal exec inside a tested
flow), and the queued signal deliveries pumped with the bounded
no-clock pump.  The distribution smoke (MA-T05) builds the wheel,
installs it into a fresh venv in a fresh folder and reads the new
controls out of the installed tree.

The measured engine values (the published PyPI 0.17.0, the request's
math note): rendered 3, not_rendered 1, unsupported_command 1, the
inline and the block fragments byte-identical to the request's strings,
and the call without the math argument byte-identical to the 2.14.0
output (the sha256 pinned below; the published 0.13.0 through 0.17.0
engines all write the same bytes).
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
from test_ex_2_13_0 import _export_window, _set_out_dir
from test_ex_2_14_0 import _vault_stats
from test_pk_2_11_0 import _stage_smoke_modules
from test_notes_page_gui import _pump
from test_rn_2_12_0 import (_click, _commit_ime, _editor_window,
                            _pairs, _require_qt, _vault_hashes)

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's math note (UTF-8, LF, one trailing newline)
MATH_MD = ("# 数式\n\nインラインは $x^2$ と $\\alpha_1$ です。\n\n"
           "$$\n\\frac{a}{b}\n$$\n\n未対応は $\\foo{x}$ です。\n")

# the request's Chapter 5 pins, measured on the published 0.17.0
INLINE_FRAGMENT = ('<math xmlns="http://www.w3.org/1998/Math/MathML">'
                   '<semantics><msup><mi>x</mi><mn>2</mn></msup>'
                   '<annotation encoding="application/x-tex">x^2</annotation>'
                   '</semantics></math>')
BLOCK_FRAGMENT = ('<div class="math-block"><math '
                  'xmlns="http://www.w3.org/1998/Math/MathML" '
                  'display="block"><semantics><mfrac><mi>a</mi><mi>b</mi>'
                  '</mfrac><annotation encoding="application/x-tex">'
                  '\\frac{a}{b}</annotation></semantics></math></div>')
MATH_COUNTS = {"rendered": 3, "not_rendered": 1,
               "reasons": {"empty": 0, "unbalanced": 0,
                           "unsupported_command": 1,
                           "unsupported_environment": 0}}
# the off call's output bytes: the 2.14.0 bytes, measured on the
# published 0.13.0, 0.14.0, 0.14.1, 0.15.0, 0.16.0, 0.17.0 and 0.25.0
# (the engine 0.25.0's own defaults leave them untouched: the note
# carries no footnote, no embed and no alias link to draw)
PLAIN_SHA256 = ("7a4661f386a2166dc4ce918b02387bc9a10050df7d75c93e4"
                "5b41ed8029ab822")


def _write_math_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "math.md").write_bytes(MATH_MD.encode("utf-8"))
    return root


# ---------------------------------------------------------------------------
# MA-T01: the model layer against the engine's own values (no Qt) - the
# math counts, the two fragments, the raw refusal, the off bytes, the
# count rows, the checkbox arguments and the browser check folder.
# ---------------------------------------------------------------------------

def test_ma_t01_math_export_model(tmp_path):
    vault = _write_math_vault(tmp_path / "vault")
    before = _vault_hashes(vault)

    # the engine's own return: the measured math counts
    out_math = tmp_path / "out-math"
    result = sieve_notes.export_html(vault, "math.md", out_math,
                                     math="mathml")
    assert result.get("error") is None
    assert result["math"] == MATH_COUNTS
    html = (out_math / "math.html").read_bytes()
    assert b"\r" not in html
    assert INLINE_FRAGMENT.encode("utf-8") in html
    assert BLOCK_FRAGMENT.encode("utf-8") in html
    # the refused expression stays the raw text in the code element
    assert b'<code class="math">$\\foo{x}$</code>' in html

    # the count rows: the same rows the editor's status and the export
    # page's table show
    rows = export_html_model.math_rows(result["math"])
    assert rows == [("math_rendered", 3), ("math_not_rendered", 1),
                    ("math_reason_unsupported_command", 1)]
    # no value, an empty value and an all-zero value: no rows
    assert export_html_model.math_rows(None) == []
    assert export_html_model.math_rows({}) == []
    assert export_html_model.math_rows(
        {"rendered": 0, "not_rendered": 0,
         "reasons": {"empty": 0, "unbalanced": 0,
                     "unsupported_command": 0,
                     "unsupported_environment": 0}}) == []
    # a rendered-only note keeps its two count lines
    assert export_html_model.math_rows(
        {"rendered": 2, "not_rendered": 0, "reasons": {}}) == \
        [("math_rendered", 2), ("math_not_rendered", 0)]

    # the reason words ride the engine's own closed list, mapped in
    # both languages
    assert export_html_model.math_reason_words() == \
        tuple(sieve_notes.MATHML_REASON_WORDS)
    from sieve_tray_i18n import tr
    for word in export_html_model.math_reason_words():
        key = export_html_model.math_reason_key(word)
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, word)
    for key in ("math_rendered", "math_not_rendered",
                "editor_html_math_cb", "editor_html_toc_cb",
                "editor_html_browser_button",
                "editor_html_browser_tooltip",
                "export_site_math_cb", "export_site_toc_cb",
                "export_site_preview_stale"):
        for lang in ("en", "ja"):
            assert tr(lang, key) != key, (lang, key)

    # the two checkboxes' engine arguments: both off hands no argument
    assert export_html_model.call_args(False, False) == {}
    assert export_html_model.call_args(True, False) == {"math": "mathml"}
    assert export_html_model.call_args(False, True) == {"toc": True}
    assert export_html_model.call_args(True, True) == \
        {"math": "mathml", "toc": True}

    # the off call: the engine's own defaults, the 2.14.0 bytes
    out_plain = tmp_path / "out-plain"
    plain = sieve_notes.export_html(vault, "math.md", out_plain)
    assert plain.get("error") is None
    assert "math" not in plain
    phtml = (out_plain / "math.html").read_bytes()
    assert hashlib.sha256(phtml).hexdigest() == PLAIN_SHA256
    assert b'<code class="math">$x^2$</code>' in phtml
    assert b'<pre class="math">' in phtml
    assert b"<math" not in phtml

    # the whole-vault export carries the same counts, the same rows
    r_site = sieve_notes.export_vault(vault, tmp_path / "site",
                                      math="mathml")
    assert r_site.get("error") is None
    assert r_site["math"] == MATH_COUNTS
    # the math rows ride before the footnote rows (the engine 0.25.0's
    # own default carries the footnote counts, zero on this vault)
    site_rows = export_site_model.result_rows(r_site)
    assert site_rows[-6:-3] == [
        ("math_rendered", 3), ("math_not_rendered", 1),
        ("math_reason_unsupported_command", 1)]
    assert site_rows[-3:] == [("footnote_rendered", 0),
                              ("footnote_undefined", 0),
                              ("footnote_unused", 0)]
    r_plain = sieve_notes.export_vault(vault, tmp_path / "site-plain")
    assert "math" not in r_plain
    # the engine 0.25.0's own defaults carry the embed expansion states
    # and the footnote counts, so the plain answer closes with the
    # footnote rows and the embed block carries the four expansion rows
    plain_rows = export_site_model.result_rows(r_plain)
    assert plain_rows[-3:] == [("footnote_rendered", 0),
                               ("footnote_undefined", 0),
                               ("footnote_unused", 0)]
    assert plain_rows[-9:-3] == [("export_site_embed_attached", 0),
                                 ("export_site_embed_unresolved", 0),
                                 ("embed_expand_expanded", 0),
                                 ("embed_expand_cycle", 0),
                                 ("embed_expand_depth_limit", 0),
                                 ("embed_expand_fragment_missing", 0)]

    # the browser check folder: one fixed place per note under the
    # tray's own store, never inside a vault, swept at startup
    store = tmp_path / "store"
    store.mkdir()
    one = export_html_model.browser_check_note_dir(store, "math.md")
    nested = export_html_model.browser_check_note_dir(
        store, "日記/2026-12-05.md")
    assert one == export_html_model.browser_check_note_dir(store, "math.md")
    assert one != nested
    assert one.parent == export_html_model.browser_check_dir(store)
    assert one.is_relative_to(store.resolve())
    assert not one.is_relative_to(vault.resolve())
    one.mkdir(parents=True)
    (one / "math.html").write_bytes(b"<math")
    nested.mkdir(parents=True)
    (nested / "x.html").write_bytes(b"x")
    export_html_model.clear_browser_checks(store)
    assert not (store / "browser-check").exists()
    export_html_model.clear_browser_checks(store)  # a missing folder is fine

    # the model runs never touch the vault
    assert _vault_hashes(vault) == before


# ---------------------------------------------------------------------------
# MA-T02: the editor - the browser check opens the saved note as MathML
# HTML from the tray's own store, on its own click only, with the math
# counts on the status line; the checkboxes flip the folder export's
# bytes; the vault stays byte for byte.
# ---------------------------------------------------------------------------

def test_ma_t02_editor_browser_check(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_math_vault(tmp_path / "vault")
    # a leftover of the last session: the startup sweep takes it
    stale = tmp_path / "browser-check" / "math.md"
    stale.mkdir(parents=True)
    (stale / "math.html").write_bytes(b"stale")
    win = _editor_window(tmp_path, vault)
    page = win.editor_page
    assert not (tmp_path / "browser-check").exists()
    try:
        page.open_note_relpath("math.md")
        count, before_stats = _vault_stats(vault)
        _click(app, page.html_button)
        assert not page.export_panel.isHidden()
        # the two checkboxes sit off by default
        assert page.html_math_cb.isChecked() is False
        assert page.html_toc_cb.isChecked() is False

        # the browser open is replaced with a recorder; before the
        # click nothing opened and the store holds no file
        opened = []
        monkeypatch.setattr(
            QDesktopServices, "openUrl",
            staticmethod(lambda url: opened.append(url.toLocalFile())))
        check_root = export_html_model.browser_check_dir(
            page._settings_dir)
        leftovers = list(check_root.rglob("*")) if check_root.exists() \
            else []
        assert leftovers == []
        assert not list(Path(page._settings_dir).glob("*.html"))
        _click(app, page.html_browser_button)
        assert _pump(lambda: page.html_browser_button.isEnabled()
                     and page.html_status_label.text())
        assert len(opened) == 1
        url_path = Path(opened[0])
        assert url_path.suffix == ".html"
        assert url_path.exists()
        assert check_root.resolve() in url_path.resolve().parents
        assert b"<math" in url_path.read_bytes()
        assert b"annotation" in url_path.read_bytes()
        # the place sits in the tray's own store, outside the vault
        assert not check_root.resolve().is_relative_to(vault.resolve())
        # the status line carries the counts only, no note body (the
        # math counts, then the embed expansion and footnote rows the
        # engine 0.25.0's own answer carries - all zero on this note)
        zero_rows = [("embed_expand_expanded", "0"),
                     ("embed_expand_cycle", "0"),
                     ("embed_expand_depth_limit", "0"),
                     ("embed_expand_fragment_missing", "0"),
                     ("footnote_rendered", "0"),
                     ("footnote_undefined", "0"),
                     ("footnote_unused", "0")]
        expected = "\n".join(
            [tr("ja", "editor_html_status_exported", name="math.html"),
             tr("ja", "math_rendered") + ": 3",
             tr("ja", "math_not_rendered") + ": 1",
             tr("ja", "math_reason_unsupported_command") + ": 1"]
            + [tr("ja", key) + ": " + value for key, value in zero_rows])
        assert page.html_status_label.text() == expected
        assert "x^2" not in page.html_status_label.text()
        assert "インライン" not in page.html_status_label.text()

        # the second click reuses the same place and overwrites
        _click(app, page.html_browser_button)
        assert _pump(lambda: page.html_browser_button.isEnabled())
        assert len(opened) == 2 and opened[1] == opened[0]

        # an unsaved buffer rides the same one-line notice, and the
        # check still writes the saved content
        widget = page._current_editor()
        _commit_ime(app, widget, "追記です。")
        assert widget.document().isModified()
        _click(app, page.html_browser_button)
        assert not page.html_unsaved_hint.isHidden()
        assert _pump(lambda: page.html_browser_button.isEnabled())
        assert len(opened) == 3
        saved_html = Path(opened[2]).read_bytes()
        assert "追記です。".encode("utf-8") not in saved_html
        assert "インライン".encode("utf-8") in saved_html

        # the folder export: the off choice writes the 2.14.0 bytes,
        # the on choice writes MathML
        out = tmp_path / "html"
        out.mkdir()
        from PySide6.QtWidgets import QFileDialog
        monkeypatch.setattr(
            QFileDialog, "getExistingDirectory",
            staticmethod(lambda *a, **k: str(out)))
        _click(app, page.html_dir_button)
        assert page.html_export_button.isEnabled()
        _click(app, page.html_export_button)
        assert _pump(lambda: page.html_open_button.isEnabled())
        assert hashlib.sha256((out / "math.html").read_bytes()) \
            .hexdigest() == PLAIN_SHA256
        (out / "math.html").unlink()
        _click(app, page.html_math_cb)
        _click(app, page.html_export_button)
        # the second export runs on the worker thread while the open
        # button stays enabled from the first one, so the pump watches
        # the export button (off while the job runs, on again only on
        # the worker's finish - the export page's own watch) and the
        # written file
        assert _pump(lambda: page.html_export_button.isEnabled()
                     and (out / "math.html").exists())
        rendered = (out / "math.html").read_bytes()
        assert hashlib.sha256(rendered).hexdigest() != PLAIN_SHA256
        assert b"<math" in rendered

        # the editor never wrote into the vault
        count_after, after_stats = _vault_stats(vault)
        assert (count_after, after_stats) == (count, before_stats)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MA-T03: the export page - the off choice keeps the table at the
# embed rows, a changed choice voids the check until the next one, and
# the on choice runs the math counts through the check and the export.
# ---------------------------------------------------------------------------

def test_ma_t03_export_page_math_choice(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_math_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # the checkboxes sit off by default
        assert page.export_site_math_cb.isChecked() is False
        assert page.export_site_toc_cb.isChecked() is False
        page.export_site_vault_edit.setText(str(vault))
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        # the off check: no math rows - the plain return carries none;
        # the footnote counts close the table as zero rows (the engine
        # 0.25.0's own default draws the footnotes)
        rows = _pairs(page.export_site_result_table)
        keys = [label for label, _ in rows]
        for key in ("math_rendered", "math_not_rendered",
                    "math_reason_unsupported_command"):
            assert tr("ja", key) not in keys
        assert rows[-3:] == [(tr("ja", "footnote_rendered"), "0"),
                             (tr("ja", "footnote_undefined"), "0"),
                             (tr("ja", "footnote_unused"), "0")]
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()

        # a changed choice voids the check: the table empties, the
        # export waits for the next check, one line says so
        _click(app, page.export_site_math_cb)
        assert page.export_site_run_button.isEnabled() is False
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")
        _click(app, page.export_site_toc_cb)
        _click(app, page.export_site_math_cb)
        assert page.export_site_run_button.isEnabled() is False

        # the next check runs with the on choice, the table carries
        # the engine's counts (the math rows ride before the footnote
        # rows the engine 0.25.0's own default adds, zero here)
        _click(app, page.export_site_math_cb)
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = _pairs(page.export_site_result_table)
        assert rows[-6:-3] == [(tr("ja", "math_rendered"), "3"),
                               (tr("ja", "math_not_rendered"), "1"),
                               (tr("ja", "math_reason_unsupported_command"),
                                "1")]
        assert rows[-3:] == [(tr("ja", "footnote_rendered"), "0"),
                             (tr("ja", "footnote_undefined"), "0"),
                             (tr("ja", "footnote_unused"), "0")]
        _click(app, page.export_site_run_button)
        assert _pump(lambda: page.export_site_open_sitemap_button
                     .isEnabled())
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_manifest_same")
        assert b"<math" in (out / "math.html").read_bytes()
        # the check's temporary folder is gone
        assert list(Path(page._settings_dir).glob("export-preview-*")) \
            == []
    finally:
        win.close()


# ---------------------------------------------------------------------------
# MA-T04: the registration and the wording - PAGE_DEFS stays as it is,
# the registry document still agrees, the i18n keys are complete in
# both languages, the docs and the READMEs name the feature, and the
# public-text watch passes on the whole tree.
# ---------------------------------------------------------------------------

def test_ma_t04_registration_i18n_public_text():
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_i18n import STRINGS, tr
    # no registration change: the sidebar keeps its rows and its order
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert len(keys) == 40  # 2.53.0: the two rows join
    assert keys.index("attachments") == keys.index("export_site") + 2
    registry = (REPO_ROOT / "docs" / "page-registry.md") \
        .read_text(encoding="utf-8")
    assert "Sieve Tray 2.55.0" in registry
    assert "40 行（ページ 33 + 見出し 7）" in registry

    # the i18n keys: both languages carry the same set
    en, ja = set(STRINGS["en"]), set(STRINGS["ja"])
    assert en == ja

    # the docs and the READMEs name the feature
    editor_doc = (REPO_ROOT / "docs" / "editor-page.md") \
        .read_text(encoding="utf-8")
    export_doc = (REPO_ROOT / "docs" / "export-page.md") \
        .read_text(encoding="utf-8")
    assert "ブラウザで確認" in editor_doc
    assert "数式を描画する（MathML）" in editor_doc
    assert "目次を付ける" in editor_doc
    assert "数式を描画する（MathML）" in export_doc
    assert "目次を付ける" in export_doc
    assert "Check in browser" in (REPO_ROOT / "README.md") \
        .read_text(encoding="utf-8")
    assert "ブラウザで確認" in (REPO_ROOT / "README.ja.md") \
        .read_text(encoding="utf-8")

    # the public-text watch passes on the whole tree
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "check_public_text.py")],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# MA-T05: the distribution smoke - the wheel installs into a fresh
# venv in a fresh folder and the new controls ride the installed tree.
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
       "browser_button": hasattr(win.editor_page, "html_browser_button"),
       "math_cb": hasattr(win.editor_page, "html_math_cb"),
       "toc_cb": hasattr(win.editor_page, "html_toc_cb"),
       "site_math_cb": hasattr(win.export_site_page,
                               "export_site_math_cb"),
       "site_toc_cb": hasattr(win.export_site_page,
                              "export_site_toc_cb")}
win.close()
print(json.dumps(out))
"""


def test_ma_t05_wheel_new_controls(tmp_path):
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
    for key in ("browser_button", "math_cb", "toc_cb",
                "site_math_cb", "site_toc_cb"):
        assert out[key] is True, key
