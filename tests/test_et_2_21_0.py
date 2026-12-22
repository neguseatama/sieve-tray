"""The 2.21.0 tests: the six LaTeX math note templates.

The six files ride the tree byte-identical to the design side's
originals (the sha256 values are pinned), and the spec table appends
them after the six originals, whose places, keys and behavior do not
move.  The dialog lists twelve items in the spec order and the ask
fields of every template still follow the file's own ``{{ask:...}}``
holes (the LaTeX ones have none).  The fill stays one plain pass: a
LaTeX template's only hole is the first line's ``{{title}}``, so the
filled text is byte-for-byte the original file with that one
replacement, and the same equality holds for a note the page creates
through the real build worker.  The wheel and the sdist carry all
twelve template files unchanged, and the wheel-installed environment
creates one new note per LaTeX template with the same byte equality.
This version's tests do not depend on the math rendering counts (the
drawing itself is a later engine release, outside 2.21.0's scope).
The public-text watch closes the suite.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import venv as venv_mod
import zipfile
from pathlib import Path

import pytest

import sieve_tray_editor as editor
from test_notes_page_gui import _pump
from test_rn_2_12_0 import _require_qt
from test_editor_page_gui import _fixture_vault

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the pinned design-side originals (byte-exact, in spec order)
# ---------------------------------------------------------------------------

LATEX_SPECS = (
    ("latex_basic.md", "editor_template_latex_basic"),
    ("latex_reference.md", "editor_template_latex_reference"),
    ("latex_equations.md", "editor_template_latex_equations"),
    ("latex_matrix.md", "editor_template_latex_matrix"),
    ("latex_statistics.md", "editor_template_latex_statistics"),
    ("latex_logic.md", "editor_template_latex_logic"),
)

ORIGINAL_SPECS = (
    ("empty.md", "editor_template_empty"),
    ("dev_doc.md", "editor_template_dev_doc"),
    ("personal_memo.md", "editor_template_personal"),
    ("release_notes.md", "editor_template_release"),
    ("writing_draft.md", "editor_template_writing"),
    ("rules_checklist.md", "editor_template_rules"),
)

LATEX_SHA256 = {
    "latex_basic.md":
        "15cf54a378f50d5ad7f9f8aaba90c2be83fa6e6b29171fbc03fc4afaeb7d98cf",
    "latex_reference.md":
        "2042032b66fd882f6db9a70242d1aaa0ba308525870b1fbedeb0853e82d0ccda",
    "latex_equations.md":
        "b9c02eca8c8e9aae3781172fcec7a38b25f240a6c086ca834755179688287616",
    "latex_matrix.md":
        "7a8fa04a99c11bf0274666940e97958142db480f05b48de64ec24c733bbe9004",
    "latex_statistics.md":
        "eeca3f2215b8bcfa103d472811ff5414ba33eaef4503626d337402d0351d1506",
    "latex_logic.md":
        "ccf356bbc49e8a1fdaad57cc69921fc3d68c740cc94e5e556239c8c600c77819",
}

# 2.40.0: the four property templates ride between the originals and
# the LaTeX ones (the frontmatter the property panel edits; the files
# stay the plain {{title}} / {{date}} fill the originals carry)
PROPS_SPECS = (
    ("props_memo.md", "editor_template_props_memo"),
    ("props_meeting.md", "editor_template_props_meeting"),
    ("props_reading.md", "editor_template_props_reading"),
    ("props_daily.md", "editor_template_props_daily"),
)

LATEX_NAMES_JA = {
    "editor_template_latex_basic": "LaTeX 数式の基本",
    "editor_template_latex_reference": "LaTeX 数式リファレンス",
    "editor_template_latex_equations": "方程式・連立方程式",
    "editor_template_latex_matrix": "行列・ベクトル",
    "editor_template_latex_statistics": "統計・確率",
    "editor_template_latex_logic": "論理式・集合論",
}

LATEX_NAMES_EN = {
    "editor_template_latex_basic": "LaTeX math basics",
    "editor_template_latex_reference": "LaTeX math reference",
    "editor_template_latex_equations": "Equations and systems",
    "editor_template_latex_matrix": "Matrices and vectors",
    "editor_template_latex_statistics": "Statistics and probability",
    "editor_template_latex_logic": "Logic and set theory",
}


def _template_dir():
    return REPO_ROOT / "samples" / "note_templates"


# ---------------------------------------------------------------------------
# ET-T01 - the tree: twelve files, the six LaTeX ones byte-identical
# to the design side's originals, each one carrying only the first
# line's {{title}} hole.
# ---------------------------------------------------------------------------

def test_et_t01_tree_files_byte_identical():
    names = sorted(p.name for p in _template_dir().glob("*.md"))
    assert len(names) == 16, names
    for filename, _key in ORIGINAL_SPECS + PROPS_SPECS + LATEX_SPECS:
        assert (_template_dir() / filename).is_file(), filename
    for filename, sha in LATEX_SHA256.items():
        raw = (_template_dir() / filename).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha, filename
        text = raw.decode("utf-8")
        # one line one hole: the first line is the title, nothing
        # else in the file holds a {{...}} hole
        assert text.splitlines()[0] == "# {{title}}", filename
        assert editor._iter_holes(text) == [("title", None)], filename
        assert text.count("{{title}}") == 1, filename


# ---------------------------------------------------------------------------
# ET-T02 - the spec table: the six originals first, their pairs
# unchanged, then the six LaTeX ones in the request's order; every
# filename names a bundled file.
# ---------------------------------------------------------------------------

def test_et_t02_specs_order_and_keys():
    from sieve_tray_gui import EditorPage
    assert EditorPage.TEMPLATE_SPECS == ORIGINAL_SPECS + PROPS_SPECS \
        + LATEX_SPECS
    for filename, _key in EditorPage.TEMPLATE_SPECS:
        assert (_template_dir() / filename).is_file(), filename
    # the loaded texts follow the same table (no stray file)
    loaded = sorted(_load_specs_texts().keys())
    assert loaded == sorted(name for name, _key in EditorPage.TEMPLATE_SPECS)


def _load_specs_texts():
    from sieve_tray_gui import EditorPage, resource_path
    texts = {}
    for filename, _key in EditorPage.TEMPLATE_SPECS:
        path = resource_path("samples/note_templates") / filename
        if path.exists():
            texts[filename] = path.read_text(encoding="utf-8")
    return texts


# ---------------------------------------------------------------------------
# ET-T03 - the display names: the twelve spec keys resolve in both
# languages, the key sets agree, and the six LaTeX names read exactly
# the request's strings.
# ---------------------------------------------------------------------------

def test_et_t03_i18n_names():
    from sieve_tray_gui import EditorPage
    from sieve_tray_i18n import STRINGS, tr
    en, ja = STRINGS["en"], STRINGS["ja"]
    assert set(en) == set(ja), "the key sets differ between the languages"
    for lang, expected in (("ja", LATEX_NAMES_JA), ("en", LATEX_NAMES_EN)):
        for key, want in expected.items():
            assert tr(lang, key) == want, (lang, key)
    for filename, key in EditorPage.TEMPLATE_SPECS:
        for lang in ("ja", "en"):
            shown = tr(lang, key)
            assert shown and shown != key, (lang, filename, key)


# ---------------------------------------------------------------------------
# ET-T04 - the dialog: twelve items in the spec order, the display
# name on the label and the filename on the data, and the ask fields
# still follow each template's own holes (the originals keep theirs,
# the LaTeX ones have none).
# ---------------------------------------------------------------------------

def test_et_t04_dialog_lists_twelve():
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_tray_gui as gui
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    templates = _load_specs_texts()
    for lang in ("ja", "en"):
        dlg = gui._NewNoteDialog(
            gui.EditorPage.TEMPLATE_SPECS,
            lambda key, _lang=lang, **kw: tr(_lang, key, **kw))
        dlg.attach_templates(templates)
        combo = dlg.template_combo
        assert combo.count() == 16, lang
        for index, (filename, key) in enumerate(
                gui.EditorPage.TEMPLATE_SPECS):
            assert combo.itemText(index) == tr(lang, key), (lang, filename)
            assert combo.itemData(index) == filename, (lang, filename)
            combo.setCurrentIndex(index)
            # the ask edits follow the file's own {{ask:...}} holes
            # (the layout carries a hint row per ask, so the edit
            # dict, not the row count, is the check)
            assert sorted(dlg._ask_edits) == sorted(
                inner for inner, _ph in
                editor.template_asks(templates[filename])), filename
        # the concrete pins: the originals keep their ask fields, the
        # LaTeX ones open with none
        combo.setCurrentIndex(1)          # dev_doc.md
        assert sorted(dlg._ask_edits) == ["何をするものか"]
        for index in range(6, 12):
            combo.setCurrentIndex(index)
            assert dlg._ask_edits == {}, index
        combo.setCurrentIndex(0)
        dlg.deleteLater()
        app.processEvents()


# ---------------------------------------------------------------------------
# ET-T05 - the fill and the page's creation: the fill is one plain
# pass (the LaTeX files' bytes with only the first line's {{title}}
# replaced), and the real worker's creation writes exactly those
# bytes.
# ---------------------------------------------------------------------------

def test_et_t05_fill_one_pass():
    for filename, _key in LATEX_SPECS:
        raw = (_template_dir() / filename).read_bytes()
        text = raw.decode("utf-8")
        filled = editor.fill_template(text, title="数式テスト",
                                      date="2026-12-12", ask={})
        want = raw.replace(b"{{title}}", "数式テスト".encode("utf-8"))
        assert filled.encode("utf-8") == want, filename


def test_et_t05_page_creation_bytes(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from sieve_tray_gui import EditorPage
    from sieve_tray_storage import Storage
    app = QApplication.instance() or QApplication([])
    vault = _fixture_vault(tmp_path)
    page = EditorPage("ja", Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    page._set_vault(vault)
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    assert _pump(lambda: _shell_gone(page))
    page._prompt_new_note = lambda: {"name": "数式ノート",
                                     "template_filename": "latex_basic.md",
                                     "asks": {}}
    page.new_note()
    raw = (_template_dir() / "latex_basic.md").read_bytes()
    want = raw.replace(b"{{title}}", "数式ノート".encode("utf-8"))
    assert (vault / "数式ノート.md").read_bytes() == want
    widget = page._current_editor()
    assert widget is not None and widget.relpath == "数式ノート.md"
    # the original six's creation behavior does not move: the same
    # flow with empty.md still lands its one-line note
    page._prompt_new_note = lambda: {"name": "からっぽ",
                                     "template_filename": "empty.md",
                                     "asks": {}}
    page.new_note()
    empty_raw = (_template_dir() / "empty.md").read_bytes()
    assert (vault / "からっぽ.md").read_bytes() == \
        empty_raw.replace(b"{{title}}", "からっぽ".encode("utf-8"))
    # settle: the creation's own rebuild rides to its done handler
    # before the test hands the page to the reclaim fixture (a worker
    # alive across the fixture's gc aborts a later processEvents)
    assert _pump(lambda: _shell_gone(page))
    app.processEvents()


def _shell_gone(page):
    """True once the current thread reference is a deleted shell (the
    same state ED-T16 reads before it creates)."""
    t = page._thread
    if t is None:
        return False
    try:
        t.isRunning()
        return False
    except RuntimeError:
        return True


# ---------------------------------------------------------------------------
# ET-T06 - the wheel: twelve template files ride it unchanged, and a
# wheel-installed environment creates one new note per LaTeX template
# with the byte equality above.
# ---------------------------------------------------------------------------

ET_SMOKE_SCRIPT = """\
import hashlib, importlib.util, json, tempfile
from pathlib import Path
import sieve_notes
import sieve_tray_editor as editor

spec = importlib.util.find_spec("samples")
root = Path(list(spec.submodule_search_locations)[0]) / "note_templates"
NAMES = ["latex_basic.md", "latex_reference.md", "latex_equations.md",
         "latex_matrix.md", "latex_statistics.md", "latex_logic.md"]
title = "数式テスト"
vault = Path(tempfile.mkdtemp()) / "vault"
vault.mkdir(parents=True)
files = sorted(p.name for p in root.glob("*.md"))
detail = {}
for name in NAMES:
    raw = (root / name).read_bytes()
    text = raw.decode("utf-8")
    filled = editor.fill_template(text, title=title,
                                  date="2026-12-12", ask={})
    res = sieve_notes.create_note(vault, name, filled)
    if res.get("error") is not None or res.get("result") != "saved":
        detail[name] = res
        continue
    created = (vault / name).read_bytes()
    want = raw.replace(b"{{title}}", title.encode("utf-8"))
    detail[name] = created == want
hashes = {n: hashlib.sha256((root / n).read_bytes()).hexdigest()
          for n in NAMES}
print(json.dumps({"count": len(files), "files": files,
                  "detail": detail, "hashes": hashes}))
"""


def _stage_sieve_notes(dest: Path) -> None:
    """The engine rides from the running environment (the smoke
    measures the wheel's own completeness, not the engine's)."""
    import sieve_notes
    src = Path(sieve_notes.__file__)
    if src.name == "__init__.py":
        shutil.copytree(src.parent, dest / "sieve_notes",
                        ignore=shutil.ignore_patterns("__pycache__"))
    else:
        shutil.copy2(src, dest / src.name)


def test_et_t06_wheel_ride_and_installed_creation(tmp_path):
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(tmp_path))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    # the wheel's own listing: the twelve files, byte-identical
    with zipfile.ZipFile(wheels[0]) as zf:
        names = zf.namelist()
        bundled = sorted(
            n.rsplit("/", 1)[-1] for n in names
            if n.startswith("samples/note_templates/")
            and n.endswith(".md"))
        assert len(bundled) == 16, bundled
        for filename, sha in LATEX_SHA256.items():
            want = "samples/note_templates/" + filename
            assert want in names, want
            raw = zf.read(want)
            assert hashlib.sha256(raw).hexdigest() == sha, filename
    # the installed environment: the same twelve files and the same
    # creation bytes
    venv_dir = tmp_path / "venv"
    venv_mod.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    staging = tmp_path / "staging"
    staging.mkdir()
    _stage_sieve_notes(staging)
    proc = subprocess.run(
        [str(py), "-c", ET_SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["count"] == 16
    assert out["files"] == sorted(
        name for name, _key in ORIGINAL_SPECS + PROPS_SPECS
            + LATEX_SPECS)
    for filename, sha in LATEX_SHA256.items():
        assert out["hashes"][filename] == sha, filename
        assert out["detail"][filename] is True, filename


# ---------------------------------------------------------------------------
# ET-T07 - the sdist: the twelve files ride it unchanged too.
# ---------------------------------------------------------------------------

def test_et_t07_sdist_ride(tmp_path):
    if importlib.util.find_spec("build") is None:
        pytest.skip("the build package is not installed")
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "build", "--sdist", "--no-isolation",
         "--outdir", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(tmp_path))
    assert build.returncode == 0, build.stdout + build.stderr
    sdists = sorted((*dist.glob("sieve_tray-*.tar.gz"), *dist.glob("sieve-tray-*.tar.gz")))
    assert len(sdists) == 1
    with tarfile.open(sdists[0]) as tf:
        names = tf.getnames()
        bundled = sorted(
            n.rsplit("/", 1)[-1] for n in names
            if "/samples/note_templates/" in n and n.endswith(".md"))
        assert len(bundled) == 16, bundled
        for filename, sha in LATEX_SHA256.items():
            want = [n for n in names
                    if n.endswith("samples/note_templates/" + filename)]
            assert len(want) == 1, filename
            raw = tf.extractfile(want[0]).read()
            assert hashlib.sha256(raw).hexdigest() == sha, filename


# ---------------------------------------------------------------------------
# ET-T08 - the public-text watch over the whole tree (the new README
# and docs lines included).
# ---------------------------------------------------------------------------

def test_et_t08_public_text_watch():
    tools = REPO_ROOT / "tools" / "check_public_text.py"
    if not tools.is_file():
        pytest.skip("tools/ is not in the sdist")
    proc = subprocess.run(
        [sys.executable, str(tools)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr
