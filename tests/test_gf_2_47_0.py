"""The 2.47.0 link-graph focus, the saved-search filter, the colors.

The tests ride the installed engine's own values: the graph's new
arguments rest at the plain call (the nothing-selected run answers the
same bytes the 2.46.0 screen drew, in all four formats), the focus
note and the depth narrow the drawn graph the measured way, the saved
searches' filter and the color choice carry the engine's own answers
(the legend rows ride the engine's groups verbatim), the engine's own
error words carry their names in both languages, and the screen keeps
the words' parts alive offscreen.  The wheel answers the same values
in a fresh folder against the pinned engine 0.37.0.
"""
import hashlib
import json
import os
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_tray  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from test_v1_4_scan import _require_qt  # noqa: E402

import sieve_tray_diagrams as diagrams_model  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_notes as notes_model  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's sample vault: a links to b and c (and a missing zz),
# b links to c, d stands alone; a carries the x tag and b the y tag
VAULT_FILES = {
    "a.md": "---\ntags: [x]\n---\n\n[[b]] [[c]] [[zz]]\n",
    "b.md": "---\ntags: [y]\n---\n\n[[c]]\n",
    "c.md": "plain\n",
    "d.md": "alone\n",
}

# the nothing-selected run's own bytes, pinned against the published
# 2.46.0 screen's answer (the engine 0.36.0 and 0.37.0 agree on them;
# the four formats ride the same hashes)
PINNED_SHA256 = {
    "svg": "9215201075e7df6e5ca1307f4ac7571916bc6ded8f0ac3c7ea9a56ed1cbfc4ba",
    "dot": "0b4d6c1997a56dd59b873635dc3a8de9270acc9da8a16bce14d93f24fb8a4fc2",
    "mermaid": "4aa45795a6926d4e9ec23e00b0a838c0a778ac1b48efd0c5457648f6de2fb35b",
    "json": "44d8c4577a46f9658f8519bd7ed2ca9ccc8aad01aa34ed5916f838f3c0321408",
}

_GRAPH_FIXED_THEME, _GRAPH_CURRENTCOLOR_THEME = sieve_notes.GRAPH_THEMES


def _write_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, body in VAULT_FILES.items():
        (root / name).write_text(body, encoding="utf-8")
    return root


def _pump(app, ready, limit=2000):
    from PySide6.QtCore import QThread
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


@pytest.fixture
def qapp():
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


# ---------------------------------------------------------------------------
# the words' names: the engine's graph error words and the color keys
# carry a name each, in both languages
# ---------------------------------------------------------------------------

def test_gf_t01_every_graph_word_carries_its_name():
    for word in sieve_notes.GRAPH_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "notes_graph_error_" + word)
            assert name and name != "notes_graph_error_" + word, (word,
                                                                  lang)
    for word in sieve_notes.GRAPH_COLOR_KEYS:
        for lang in ("ja", "en"):
            name = tr(lang, "notes_graph_color_" + word)
            assert name and name != "notes_graph_color_" + word, (word,
                                                                  lang)


# ---------------------------------------------------------------------------
# the arguments: the plain call when nothing is selected, the new
# arguments only when their item is chosen
# ---------------------------------------------------------------------------

def test_gf_t02_the_args_rest_at_the_plain_call():
    for fmt in sieve_notes.GRAPH_FORMATS:
        assert notes_model.notes_graph_args(
            view="links", fmt=fmt, include_hidden_dirs=False) == {
            "view": "links", "fmt": fmt, "include_hidden_dirs": False}
        assert notes_model.notes_graph_args(
            view="links", fmt=fmt, include_hidden_dirs=True,
            aliases=True) == {
            "view": "links", "fmt": fmt, "include_hidden_dirs": True,
            "aliases": True}


def test_gf_t03_the_focus_and_depth_ride_together():
    args = notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        focus="b.md", depth=1)
    assert args["focus"] == "b.md"
    assert args["depth"] == 1
    # the svg display draws with the engine's own currentcolor theme
    assert args["theme"] == _GRAPH_CURRENTCOLOR_THEME
    # the depth never rides alone
    assert "depth" not in notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False, depth=1)
    assert "depth" not in notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        focus="b.md", depth=None)
    # an empty focus is no focus
    assert "focus" not in notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        focus="", depth=1)


def test_gf_t04_the_filter_color_and_orphan_args():
    args = notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        search="xtag")
    assert args["search"] == "xtag"
    none_word = inspect_default_color()
    for word in sieve_notes.GRAPH_COLOR_KEYS:
        args = notes_model.notes_graph_args(
            view="links", fmt="svg", include_hidden_dirs=False,
            color_by=word)
        if word == none_word:
            assert "color_by" not in args
        else:
            assert args["color_by"] == word
    args = notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        mark_orphans=True)
    assert args["mark_orphans"] is True
    assert args["theme"] == _GRAPH_CURRENTCOLOR_THEME
    # the theme and the orphan mark ride the svg figure only
    args = notes_model.notes_graph_args(
        view="links", fmt="json", include_hidden_dirs=False,
        focus="b.md", depth=1, mark_orphans=True)
    assert args["focus"] == "b.md"
    assert "theme" not in args
    assert "mark_orphans" not in args


def inspect_default_color():
    """The engine's own no-color word (the color argument's default)."""
    import inspect
    return inspect.signature(
        sieve_notes.graph_vault).parameters["color_by"].default


# ---------------------------------------------------------------------------
# the bytes: the nothing-selected run answers the pinned 2.46.0 bytes
# ---------------------------------------------------------------------------

def test_gf_t05_the_plain_run_answers_the_pinned_bytes(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    for fmt, sha in PINNED_SHA256.items():
        result = sieve_notes.graph_vault(
            str(vault), **notes_model.notes_graph_args(
                view="links", fmt=fmt, include_hidden_dirs=False))
        out = notes_model.notes_graph_output(result)
        assert "error" not in out, fmt
        assert hashlib.sha256(
            out["output_text"].encode("utf-8")).hexdigest() == sha, fmt


# ---------------------------------------------------------------------------
# the measured answers ride the tray's own argument builder
# ---------------------------------------------------------------------------

def test_gf_t06_the_narrowed_runs_answer_the_measured_counts(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    saved = sieve_notes.save_search(str(vault), "x のみ", where=["tag:x"],
                                    execute=True)
    assert saved.get("error") is None
    sieve_notes.save_search(str(vault), "空の組",
                            where=["tag:x", "tag:y"], execute=True)

    def run(**kw):
        return sieve_notes.graph_vault(
            str(vault), **notes_model.notes_graph_args(
                view="links", fmt="svg", include_hidden_dirs=False, **kw))

    # the focus b.md depth 1 keeps a, b and c (nodes 3, edges 3,
    # components 1)
    result = run(focus="b.md", depth=1)
    assert len(result["nodes"]) == 3
    assert len(result["edges"]) == 3
    assert len(result["components"]) == 1
    # the center d.md keeps d alone (nodes 1, no edges)
    result = run(focus="d.md", depth=1)
    assert len(result["nodes"]) == 1
    assert len(result["edges"]) == 0
    # the x search keeps a alone (nodes 1, no edges)
    result = run(search="x のみ")
    assert len(result["nodes"]) == 1
    assert len(result["edges"]) == 0
    # the x-and-y search keeps no note: the engine's own word
    out = notes_model.notes_graph_output(run(search="空の組"))
    assert out["error"]["error"] == "graph_empty"
    # a focus outside the vault names the engine's own word
    out = notes_model.notes_graph_output(run(focus="nope.md", depth=1))
    assert out["error"]["error"] == "focus_not_found"
    # a search name the file does not carry names the searches' word
    out = notes_model.notes_graph_output(
        run(search="such name does not exist"))
    assert out["error"]["error"] == "name_not_found"
    # the tag colors ride the engine's groups verbatim (x #0072B2 and
    # y #E69F00, one note each)
    result = run(color_by="tag")
    out = notes_model.notes_graph_output(result)
    assert notes_model.notes_graph_legend_rows(out["groups"]) == [
        ("x", "#0072B2", 1), ("y", "#E69F00", 1)]


def test_gf_t07_the_focus_choices_ride_the_observation(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    index = sieve_notes.index_vault(str(vault))
    assert notes_model.notes_graph_focus_choices(index) == [
        "a.md", "b.md", "c.md", "d.md"]


# ---------------------------------------------------------------------------
# the screen: the new parts, the fills and the named errors, offscreen
# ---------------------------------------------------------------------------

def test_gf_t08_the_tab_carries_the_new_parts(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.NotesPage("ja", None)
    try:
        # the color words ride the engine's own keys, the no-color
        # word first
        none_word = inspect_default_color()
        words = [page.notes_color_combo.itemData(i) for i in
                 range(page.notes_color_combo.count())]
        assert words == [none_word] + [w for w in
                                       sieve_notes.GRAPH_COLOR_KEYS
                                       if w != none_word]
        labels = [page.notes_color_combo.itemText(i) for i in
                  range(page.notes_color_combo.count())]
        assert labels == [tr("ja", "notes_graph_color_" + w)
                          for w in words]
        # the depth spin rides the engine's own cap and rests at 1
        assert page.notes_depth_spin.maximum() == \
            sieve_notes.GRAPH_FOCUS_DEPTH_MAX
        assert page.notes_depth_spin.minimum() == 1
        assert page.notes_depth_spin.value() == 1
        # no focus yet: the depth rests disabled, the combo carries
        # the whole-vault choice alone
        assert page.notes_focus_combo.currentData() is None
        assert page.notes_focus_combo.count() == 1
        assert not page.notes_depth_spin.isEnabled()
        # the orphan mark rests off and answers the format
        assert page.notes_orphans_cb.isChecked() is False
        page.notes_fmt_combo.setCurrentText("json")
        assert not page.notes_orphans_cb.isEnabled()
        # the reason rides the greyed mark out (the theme and the
        # orphan marks are svg-only); the own hidden state answers
        # (the tab itself rests behind the others here)
        assert not page.notes_graph_svg_only_label.isHidden()
        page.notes_fmt_combo.setCurrentText("svg")
        assert page.notes_orphans_cb.isEnabled()
        assert page.notes_graph_svg_only_label.isHidden()
        # the legend rests hidden before a colored run
        assert page.notes_graph_legend_box.isHidden()
        # the saved searches' combo rests at the no-filter choice
        assert page.notes_search_combo.currentData() is None
    finally:
        page.shutdown_thread()


def test_gf_t09_the_focus_answers_the_lists(qapp, tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    vault = _write_vault(tmp_path / "vault")
    page = gui.NotesPage("ja", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page.run_observe()
        assert _pump(qapp, lambda: page.notes_focus_combo.count()
                     == 1 + len(VAULT_FILES))
        paths = [page.notes_focus_combo.itemData(i) for i in
                 range(1, page.notes_focus_combo.count())]
        assert paths == ["a.md", "b.md", "c.md", "d.md"]
        # the overview selection's entry puts the note in the box
        # (the row rides its own path cell, the sort aside)
        for row in range(page.notes_note_table.rowCount()):
            if page.notes_note_table.item(row, 0).text() == "b.md":
                page.notes_note_table.selectRow(row)
                break
        page._on_graph_focus_pick()
        assert page.notes_focus_combo.currentData() == "b.md"
        assert page.notes_depth_spin.isEnabled()
        # clearing the choice returns to the whole vault
        page.notes_focus_combo.setCurrentIndex(0)
        assert page.notes_focus_combo.currentData() is None
        assert not page.notes_depth_spin.isEnabled()
    finally:
        page.shutdown_thread()


def test_gf_t10_the_screen_draws_the_pinned_bytes(qapp, tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer
    vault = _write_vault(tmp_path / "vault")
    page = gui.NotesPage("en", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page.run_graph()
        assert _pump(qapp, lambda: page._notes_graph_output_text
                     is not None)
        assert hashlib.sha256(
            page._notes_graph_output_text.encode("utf-8")).hexdigest() \
            == PINNED_SHA256["svg"]
        assert page.notes_graph_save_button.isEnabled()
        # the svg the widget receives renders (the color pass changes
        # no byte on the fixed-theme figure)
        renderer = QSvgRenderer(QByteArray(
            page._notes_graph_output_text.encode("utf-8")))
        assert renderer.isValid()
        assert page.notes_graph_legend_box.isHidden()
        # the colored run carries the legend beside the figure: two
        # colored rows, the engine's own names and counts
        tag_index = page.notes_color_combo.findData("tag")
        assert tag_index >= 0
        page.notes_color_combo.setCurrentIndex(tag_index)
        page.run_graph()
        assert _pump(qapp, lambda:
                     page.notes_graph_legend_table.rowCount() == 2
                     and not page.notes_graph_legend_box.isHidden())
        table = page.notes_graph_legend_table
        assert table.item(0, 0).text() == "x"
        assert table.item(0, 1).text() == "#0072B2"
        assert table.item(0, 2).text() == "1"
        assert table.item(1, 0).text() == "y"
        assert table.item(1, 1).text() == "#E69F00"
        assert table.item(1, 2).text() == "1"
        assert table.item(0, 1).background().color().name() == "#0072b2"
        assert table.item(1, 1).background().color().name() == "#e69f00"
        # the colorless choice hides the legend again
        page.notes_color_combo.setCurrentIndex(
            page.notes_color_combo.findData(inspect_default_color()))
        page.run_graph()
        assert _pump(qapp, lambda: page.notes_graph_legend_box.isHidden())
    finally:
        page.shutdown_thread()


def test_gf_t11_the_errors_name_themselves(qapp, tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    vault = _write_vault(tmp_path / "vault")
    saved = sieve_notes.save_search(str(vault), "空の組",
                                    where=["tag:x", "tag:y"],
                                    execute=True)
    assert saved.get("error") is None
    page = gui.NotesPage("ja", None)
    try:
        page.notes_input_edit.setText(str(vault))
        # the saved searches' listing rides the reload entry
        page._run_graph_searches()
        assert _pump(qapp, lambda: page.notes_search_combo.count() == 2)
        index = page.notes_search_combo.findData("空の組")
        assert index >= 0
        page.notes_search_combo.setCurrentIndex(index)
        # the x-and-y filter keeps no note: the engine's word carries
        # its own name and the parts stay alive
        page.run_graph()
        assert _pump(qapp, lambda: page._notes_graph_error is not None)
        assert page.notes_graph_text.toPlainText() == \
            tr("ja", "notes_graph_error_graph_empty")
        assert page.notes_draw_button.isEnabled()
        # the raw dict keeps its verbatim display (the unnamed words)
        page._fill_graph({"error": "invalid_option", "exit_code": 2})
        assert page.notes_graph_text.toPlainText().startswith("{")
    finally:
        page.shutdown_thread()


def test_gf_t12_the_search_word_names_itself(qapp, tmp_path):
    """A name the file carried when the listing loaded and lost before
    the draw: the searches' own word, named."""
    _require_qt()
    import sieve_tray_gui as gui
    vault = _write_vault(tmp_path / "vault")
    saved = sieve_notes.save_search(str(vault), "x のみ", where=["tag:x"],
                                    execute=True)
    assert saved.get("error") is None
    page = gui.NotesPage("ja", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page._run_graph_searches()
        assert _pump(qapp, lambda: page.notes_search_combo.count() == 2)
        index = page.notes_search_combo.findData("x のみ")
        page.notes_search_combo.setCurrentIndex(index)
        sieve_notes.remove_search(str(vault), "x のみ", execute=True)
        page.run_graph()
        assert _pump(qapp, lambda: page._notes_graph_error is not None)
        assert page.notes_graph_text.toPlainText() == \
            tr("ja", "search_error_name_not_found")
    finally:
        page.shutdown_thread()


def test_gf_t13_the_appearance_pass_keeps_the_bytes(qapp, tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    vault = _write_vault(tmp_path / "vault")
    page = gui.NotesPage("en", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page.run_graph()
        assert _pump(qapp, lambda: page._notes_graph_output_text
                     is not None)
        raw = page._notes_graph_output_text
        # the plain run's bytes ride the pass unchanged (a fixed-theme
        # svg carries no currentcolor)
        assert page._graph_display_text(raw) == raw
        # a focused run's svg carries the currentcolor words, and the
        # pass swaps them for the scheme's own text color (the focus
        # box fills on the observe run, the same source the overview
        # table reads)
        page.run_observe()
        assert _pump(qapp, lambda: page.notes_focus_combo.count() == 5)
        page.notes_focus_combo.setCurrentIndex(
            page.notes_focus_combo.findData("b.md"))
        page.run_graph()
        assert _pump(qapp, lambda:
                     page._notes_graph_output_text is not None
                     and page._notes_graph_output_text != raw)
        focused = page._notes_graph_output_text
        assert "currentColor" in focused
        colored = page._graph_display_text(focused)
        assert colored == diagrams_model.replace_current_color(
            focused, editor.preview_text_color(page._graph_scheme()))
        assert editor.PREVIEW_TEXT_COLORS["light"] in colored
        assert "currentColor" not in colored
        # the appearance change redraws with the new color and keeps
        # the engine's own bytes
        page.refresh_appearance()
        assert page._notes_graph_output_text == focused
    finally:
        page.shutdown_thread()


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_GF_WHEEL_SCRIPT = r'''
import hashlib, inspect, json, os, sys, tempfile
from pathlib import Path
import sieve_notes, sieve_tray
from sieve_tray_i18n import tr
import sieve_tray_notes as notes_model

out = {"tray": sieve_tray.__version__, "engine": sieve_notes.__version__ if
       hasattr(sieve_notes, "__version__") else "?"}
vault = Path(tempfile.mkdtemp()) / "vault"
vault.mkdir()
files = {
    "a.md": "---\ntags: [x]\n---\n\n[[b]] [[c]] [[zz]]\n",
    "b.md": "---\ntags: [y]\n---\n\n[[c]]\n",
    "c.md": "plain\n",
    "d.md": "alone\n",
}
for name, body in files.items():
    (vault / name).write_text(body, encoding="utf-8")

pins = {
    "svg": "9215201075e7df6e5ca1307f4ac7571916bc6ded8f0ac3c7ea9a56ed1cbfc4ba",
    "dot": "0b4d6c1997a56dd59b873635dc3a8de9270acc9da8a16bce14d93f24fb8a4fc2",
    "mermaid": "4aa45795a6926d4e9ec23e00b0a838c0a778ac1b48efd0c5457648f6de2fb35b",
    "json": "44d8c4577a46f9658f8519bd7ed2ca9ccc8aad01aa34ed5916f838f3c0321408",
}
out["plain_bytes"] = all(
    hashlib.sha256(notes_model.notes_graph_output(
        sieve_notes.graph_vault(str(vault), **notes_model.notes_graph_args(
            view="links", fmt=fmt, include_hidden_dirs=False)))
        ["output_text"].encode("utf-8")).hexdigest() == sha
    for fmt, sha in pins.items())

sieve_notes.save_search(str(vault), "x のみ", where=["tag:x"], execute=True)
args = notes_model.notes_graph_args(view="links", fmt="svg",
                                    include_hidden_dirs=False,
                                    focus="b.md", depth=1)
result = sieve_notes.graph_vault(str(vault), **args)
out["focus_counts"] = [len(result.get("nodes") or []),
                       len(result.get("edges") or []),
                       len(result.get("components") or [])]
out["focus_theme"] = args.get("theme")
result = sieve_notes.graph_vault(
    str(vault), **notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        search="x のみ"))
out["filter_counts"] = [len(result.get("nodes") or []),
                        len(result.get("edges") or [])]
result = sieve_notes.graph_vault(
    str(vault), **notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        color_by="tag"))
out["legend"] = notes_model.notes_graph_legend_rows(
    notes_model.notes_graph_output(result)["groups"])
empty = sieve_notes.graph_vault(
    str(vault), **notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        focus="nope.md", depth=1))
out["focus_error"] = empty.get("error")
missing = sieve_notes.graph_vault(
    str(vault), **notes_model.notes_graph_args(
        view="links", fmt="svg", include_hidden_dirs=False,
        search="such name does not exist"))
out["search_error"] = missing.get("error")
none_word = inspect.signature(sieve_notes.graph_vault).parameters[
    "color_by"].default
out["color_words"] = [none_word] + [w for w in
                                    sieve_notes.GRAPH_COLOR_KEYS
                                    if w != none_word]
out["words_named"] = (
    all(tr(lang, "notes_graph_error_" + w) != "notes_graph_error_" + w
        for w in sieve_notes.GRAPH_ERROR_WORDS for lang in ("ja", "en"))
    and all(tr(lang, "notes_graph_color_" + w) != "notes_graph_color_" + w
            for w in sieve_notes.GRAPH_COLOR_KEYS for lang in ("ja", "en")))
print(json.dumps(out, ensure_ascii=False))
'''


@pytest.fixture(scope="module")
def gf_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("gf-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("gf-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_gf_t14_the_wheel_carries_the_graph_lanes(gf_wheel_path):
    with zipfile.ZipFile(gf_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_notes.py" in names
    assert "manual/ja/notes.md" in names
    assert "manual/en/notes.md" in names
    with zipfile.ZipFile(gf_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    assert "sieve-notes>=0.47.0" in meta


def test_gf_t15_the_installed_wheel_answers_the_values(tmp_path,
        gf_wheel_path):
    venv_dir = tmp_path / "gf-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = str(venv_dir / ("Scripts" if os.name == "nt" else "bin")
             / ("python.exe" if os.name == "nt" else "python"))
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-notes==0.37.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(gf_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _GF_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.37.0"
    assert out["plain_bytes"] is True
    assert out["focus_counts"] == [3, 3, 1]
    assert out["focus_theme"] == _GRAPH_CURRENTCOLOR_THEME
    assert out["filter_counts"] == [1, 0]
    assert out["legend"] == [["x", "#0072B2", 1], ["y", "#E69F00", 1]]
    assert out["focus_error"] == "focus_not_found"
    assert out["search_error"] == "name_not_found"
    assert out["color_words"][0] == inspect_default_color()
    assert out["words_named"] is True
