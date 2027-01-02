"""The 2.48.0 site export's graph items: the per-page backlinks, the
per-page neighborhood graphs with their depth, the whole-site graph
page and the graph's color choice.

The tests ride the installed engine's own values: the new items rest
at the plain call (the nothing-selected run hands the engine no new
argument at all, so the written site stays the 2.47.0 bytes - the
engine 0.37.0 and the 0.38.0 answer the same pins, measured), the
request's measured line reproduces through the tray's own argument
builder, the engine's own refusal words keep the dead combinations off
the screen, the notice word carries its name in both languages, and
the page keeps the parts alive offscreen.  The wheel answers the same
values in a fresh folder against the pinned engine 0.38.0.  No test
reads a clock.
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

import sieve_tray_export_site as export_site_model  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's sample vault: a links to b and c (and a missing zz),
# b links to c, d stands alone; a carries the x tag and b the y tag
VAULT_FILES = {
    "a.md": "---\ntags: [x]\n---\n\n[[b]] [[c]] [[zz]]\n",
    "b.md": "---\ntags: [y]\n---\n\n[[c]]\n",
    "c.md": "plain\n",
    "d.md": "alone\n",
}

# the nothing-selected run's own bytes, pinned against the 2.47.0
# screen's answer (the engine 0.37.0 and the 0.38.0 agree on them; the
# digest rides the written bytes only - no absolute path, no clock)
PINNED_FILES = {
    "a.html": "8424dc6bb3591e59a0f64b0e4335e9c5fa3bbae4bf17ce7db1a7bcd2c0d9ab3a",
    "b.html": "c2d99e6b3e96d5c06a2c6544fe0f1aa2e4c7a4c85de35ffc4da086ad6901bd4c",
    "c.html": "d96456fb1a3037f7b3cd1911af6ec1f256d7f4dc618f91c8bc93552a2401ce69",
    "d.html": "04c24213fa25b58b94dfa0fe42623864fbb6fcb88d0b9769c2168b1c988973dc",
    "sitemap.html": "7e3df8ebf86a7beb8f060c42ca1a93ae98c8dd251c3dd86251ca42df13b02c03",
}
PINNED_MANIFEST = "e456e8d61e4811c43dce8da14ffb8f54e1b28b825bbd1b6aa6f90eb7a1c5c898"


def _write_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for name, body in VAULT_FILES.items():
        (root / name).write_text(body, encoding="utf-8")
    return root


@pytest.fixture
def qapp():
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


# ---------------------------------------------------------------------------
# the words' names: the engine's export notices carry a name each, in
# both languages
# ---------------------------------------------------------------------------

def test_es_t01_every_notice_word_carries_its_name():
    for word in export_site_model.notice_words():
        key = export_site_model.notice_key(word)
        for lang in ("ja", "en"):
            name = tr(lang, key)
            assert name and name != key, (word, lang)
    assert tr("ja", "export_site_notice_graph_empty") \
        != tr("en", "export_site_notice_graph_empty")


# ---------------------------------------------------------------------------
# the arguments: the plain call when nothing is selected, the new
# arguments only when their item is chosen
# ---------------------------------------------------------------------------

def test_es_t02_the_args_rest_at_the_plain_call():
    assert export_site_model.graph_args() == {}
    # an off choice is no choice, whatever its spin and combo carry
    assert export_site_model.graph_args(
        backlinks=False, local_graph=False, local_depth=1,
        graph_page=False, graph_color="none") == {}


def test_es_t03_the_item_args_ride_their_choices():
    assert export_site_model.graph_args(backlinks=True) \
        == {"backlinks": True}
    assert export_site_model.graph_args(local_graph=True) \
        == {"local_graph": True}
    assert export_site_model.graph_args(local_graph=True, local_depth=2) \
        == {"local_graph": True, "local_depth": 2}
    assert export_site_model.graph_args(graph_page=True) \
        == {"graph_page": True}
    # the depth never rides without its lane (the engine's own refusal)
    assert export_site_model.graph_args(local_depth=2) == {}
    # the request's own full call
    assert export_site_model.graph_args(
        backlinks=True, local_graph=True, local_depth=1, graph_page=True,
        graph_color="tag") == {"backlinks": True, "local_graph": True,
                               "local_depth": 1, "graph_page": True,
                               "graph_color": "tag"}


def test_es_t04_the_color_args_follow_the_lanes():
    none_word = export_site_model.graph_color_default()
    words = export_site_model.graph_color_words()
    # the screen's own order: the no-color word first, the rest in the
    # engine's own order
    assert words[0] == none_word
    assert words[1:] == [w for w in sieve_notes.GRAPH_COLOR_KEYS
                         if w != none_word]
    # the no-color word rides no argument, with a lane on or off
    assert export_site_model.graph_args(
        graph_page=True, graph_color=none_word) == {"graph_page": True}
    assert export_site_model.graph_args(graph_color=none_word) == {}
    # a color without a graph lane rides no argument (the engine's own
    # invalid_option, kept off the screen); with a lane it rides
    for word in sieve_notes.GRAPH_COLOR_KEYS:
        if word == none_word:
            continue
        assert export_site_model.graph_args(graph_color=word) == {}
        assert export_site_model.graph_args(
            graph_page=True, graph_color=word) \
            == {"graph_page": True, "graph_color": word}
        assert export_site_model.graph_args(
            local_graph=True, graph_color=word) \
            == {"local_graph": True, "graph_color": word}


# ---------------------------------------------------------------------------
# the bytes: the nothing-selected run answers the pinned 2.47.0 bytes
# ---------------------------------------------------------------------------

def test_es_t05_the_plain_run_answers_the_pinned_bytes(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    out = tmp_path / "site"
    result = sieve_notes.export_vault(str(vault), str(out),
                                      **export_site_model.graph_args())
    assert result.get("error") is None
    assert result["exit_code"] == 0
    assert sorted(result["files"]) == sorted(PINNED_FILES)
    assert result["manifest_sha256"] == PINNED_MANIFEST
    for name, sha in PINNED_FILES.items():
        assert hashlib.sha256(
            (out / name).read_bytes()).hexdigest() == sha, name


# ---------------------------------------------------------------------------
# the request's measured line rides the tray's own argument builder
# ---------------------------------------------------------------------------

def test_es_t06_the_measured_line_rides_the_builder(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    out = tmp_path / "site"
    result = sieve_notes.export_vault(
        str(vault), str(out),
        **export_site_model.graph_args(
            backlinks=True, local_graph=True, local_depth=1,
            graph_page=True, graph_color="tag"))
    assert result.get("error") is None
    assert result["exit_code"] == 0
    assert result["pages"] == 4
    assert sorted(result["files"]) == [
        "a.html", "b.html", "c.html", "d.html", "graph.html",
        "sitemap.html"]
    assert result["links"]["resolved"] == 3
    assert result["links"]["broken"] == 1
    # the existing rows keep counting the files as they come: the
    # graph page rides the file count with no new row of its own
    rows = dict(export_site_model.result_rows(result))
    assert rows["export_site_total_files"] == 6
    assert rows["export_site_total_pages"] == 4
    # the plain run keeps graph.html out of the count (5 files)
    plain = sieve_notes.export_vault(
        str(vault), str(tmp_path / "plain"),
        **export_site_model.graph_args())
    assert len(plain["files"]) == 5
    assert "graph.html" not in plain["files"]
    assert dict(export_site_model.result_rows(
        plain))["export_site_total_files"] == 5


def test_es_t07_the_check_and_the_export_share_one_manifest(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    none_word = export_site_model.graph_color_default()
    # the check (a temporary place) and the export (the picked place)
    # hand the engine the same arguments, so the written manifest
    # digest still compares - with the new arguments too
    preview = sieve_notes.export_vault(
        str(vault), str(tmp_path / "pv"),
        **export_site_model.graph_args(
            backlinks=True, local_graph=True, local_depth=1,
            graph_page=True, graph_color="tag"))
    export = sieve_notes.export_vault(
        str(vault), str(tmp_path / "ex"),
        **export_site_model.graph_args(
            backlinks=True, local_graph=True, local_depth=1,
            graph_page=True, graph_color="tag"))
    assert export_site_model.manifest_matches(
        preview["manifest_sha256"], export["manifest_sha256"])
    # the colorless word writes the same bytes the omitted color
    # writes (the engine normalizes it to its own no-color word)
    colored = sieve_notes.export_vault(
        str(vault), str(tmp_path / "col"),
        **export_site_model.graph_args(graph_page=True,
                                       graph_color=none_word))
    plain = sieve_notes.export_vault(
        str(vault), str(tmp_path / "pl"),
        **export_site_model.graph_args(graph_page=True))
    assert colored["manifest_sha256"] == plain["manifest_sha256"]
    assert export_site_model.manifest_matches(
        colored["manifest_sha256"], plain["manifest_sha256"])
    assert colored.get("error") is None and plain.get("error") is None


def test_es_t08_the_engine_refuses_the_dead_combinations(tmp_path):
    """The combinations the engine answers invalid_option to (measured
    against the installed engine): the screen keeps them from being
    assembled, and the empty vault's own refusal stays an answer, not
    an exception."""
    vault = _write_vault(tmp_path / "vault")
    none_word = export_site_model.graph_color_default()
    for word in sieve_notes.GRAPH_COLOR_KEYS:
        if word == none_word:
            continue
        result = sieve_notes.export_vault(
            str(vault), str(tmp_path / ("c-" + word)), graph_color=word)
        assert result.get("error") == "invalid_option", word
    result = sieve_notes.export_vault(
        str(vault), str(tmp_path / "d"), local_depth=1)
    assert result.get("error") == "invalid_option"
    # the vault without notes: the selection phase refuses the run
    # before any graph lane runs (the measured engine behavior - the
    # export's own notice word answers only the return's own notices)
    empty = tmp_path / "empty"
    empty.mkdir()
    result = sieve_notes.export_vault(
        str(empty), str(tmp_path / "e"), graph_page=True)
    assert result.get("error") == "invalid_option"
    assert result.get("exit_code") == 2
    # the refusal keeps its own guidance name in both languages
    for lang in ("ja", "en"):
        assert tr(lang, export_site_model.error_key("invalid_option")) \
            != export_site_model.error_key("invalid_option"), lang


# ---------------------------------------------------------------------------
# the screen: the new parts, the enabled rule and the notice, offscreen
# ---------------------------------------------------------------------------

def test_es_t09_the_page_carries_the_graph_items(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ExportSitePage("ja", None)
    try:
        # the four items with their own names, all off (the plain run)
        assert page.export_site_backlinks_cb.text() \
            == tr("ja", "export_site_backlinks_cb")
        assert page.export_site_localgraph_cb.text() \
            == tr("ja", "export_site_localgraph_cb")
        assert page.export_site_graphpage_cb.text() \
            == tr("ja", "export_site_graphpage_cb")
        assert page.export_site_graphcolor_label.text() \
            == tr("ja", "export_site_graphcolor_label")
        assert not page.export_site_backlinks_cb.isChecked()
        assert not page.export_site_localgraph_cb.isChecked()
        assert not page.export_site_graphpage_cb.isChecked()
        # the depth: 1 to 3, starting on 1, answering the local-graph
        # choice alone
        assert page.export_site_localdepth_spin.minimum() == 1
        assert page.export_site_localdepth_spin.maximum() == 3
        assert page.export_site_localdepth_spin.value() == 1
        # the color words ride the engine's own keys, the no-color
        # word first
        words = [page.export_site_graphcolor_combo.itemData(i)
                 for i in range(page.export_site_graphcolor_combo.count())]
        assert words == export_site_model.graph_color_words()
        assert page.export_site_graphcolor_combo.currentData() \
            == export_site_model.graph_color_default()
        assert page.export_site_graphcolor_combo.itemText(
            page.export_site_graphcolor_combo.currentIndex()) \
            == tr("ja", "notes_graph_color_"
                  + str(export_site_model.graph_color_default()))
        # the engine's own refusals stay off the screen
        assert not page.export_site_localdepth_spin.isEnabled()
        assert not page.export_site_graphcolor_combo.isEnabled()
        # the color picks up with the whole-site graph page too
        page.export_site_graphpage_cb.setChecked(True)
        assert page.export_site_graphcolor_combo.isEnabled()
        assert not page.export_site_localdepth_spin.isEnabled()
        page.export_site_graphpage_cb.setChecked(False)
        assert not page.export_site_graphcolor_combo.isEnabled()
        # the depth answers the neighborhood's own choice
        page.export_site_localgraph_cb.setChecked(True)
        assert page.export_site_localdepth_spin.isEnabled()
        assert page.export_site_graphcolor_combo.isEnabled()
        page.export_site_localgraph_cb.setChecked(False)
        assert not page.export_site_localdepth_spin.isEnabled()
        assert not page.export_site_graphcolor_combo.isEnabled()
    finally:
        page.shutdown_thread()


def test_es_t10_the_notice_shows_above_the_result(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ExportSitePage("ja", None)
    try:
        assert page.export_site_notice_label.isHidden()
        # the engine's notice word rides its own name
        page._fill_notices({"notices": ["graph_empty"]})
        assert not page.export_site_notice_label.isHidden()
        assert page.export_site_notice_label.text() \
            == tr("ja", "export_site_notice_graph_empty")
        # a run without notices leaves the slot empty again
        page._fill_notices({})
        assert page.export_site_notice_label.isHidden()
        # the refusal's own answer empties the slot too
        page._fill_notices({"notices": ["graph_empty"]})
        assert not page.export_site_notice_label.isHidden()
        page._fill_notices({"error": "invalid_option", "exit_code": 2})
        assert page.export_site_notice_label.isHidden()
    finally:
        page.shutdown_thread()


def test_es_t11_the_screen_hands_the_builder_args(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ExportSitePage("ja", None)
    try:
        # the nothing-selected page hands the engine no new argument at
        # all (the plain run's own call - the 2.47.0 bytes)
        assert page._site_extra_args(False, [], []) == {}
        # the choices ride the pure layer's own builder
        page.export_site_backlinks_cb.setChecked(True)
        page.export_site_localgraph_cb.setChecked(True)
        page.export_site_localdepth_spin.setValue(2)
        page.export_site_graphpage_cb.setChecked(True)
        index = page.export_site_graphcolor_combo.findData("tag")
        assert index >= 0
        page.export_site_graphcolor_combo.setCurrentIndex(index)
        extra = page._site_extra_args(False, [], [])
        assert extra == {"backlinks": True, "local_graph": True,
                         "local_depth": 2, "graph_page": True,
                         "graph_color": "tag"}
        # the same widgets hand the same arguments again (the check and
        # the export read the same values)
        assert page._site_extra_args(False, [], []) == extra
        # the colorless choice rides no argument again
        page.export_site_graphcolor_combo.setCurrentIndex(
            page.export_site_graphcolor_combo.findData(
                export_site_model.graph_color_default()))
        extra = page._site_extra_args(False, [], [])
        assert extra == {"backlinks": True, "local_graph": True,
                         "local_depth": 2, "graph_page": True}
        # turning the neighborhood off drops its depth alone
        page.export_site_localgraph_cb.setChecked(False)
        extra = page._site_extra_args(False, [], [])
        assert extra == {"backlinks": True, "graph_page": True}
    finally:
        page.shutdown_thread()


def test_es_t12_the_screen_check_rides_the_plain_bytes(qapp, tmp_path):
    _require_qt()
    from test_ex_2_13_0 import _export_window
    from test_rn_2_12_0 import _click
    from test_notes_page_gui import _pump
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    try:
        page.export_site_vault_edit.setText(str(vault))
        # the nothing-selected check: the page hands the engine the
        # plain call, and the written manifest digest stays the pinned
        # 2.47.0 bytes
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert page._preview_sha256 == PINNED_MANIFEST
        assert page.export_site_result_table.rowCount() > 0
        # the notice slot stays empty on the all-clear run
        assert page.export_site_notice_label.isHidden()
    finally:
        page.shutdown_thread()


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_ES_WHEEL_SCRIPT = r'''
import hashlib, json, sys, tempfile
from pathlib import Path
import sieve_notes, sieve_tray
from sieve_tray_i18n import tr
import sieve_tray_export_site as es_model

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
    "a.html": "8424dc6bb3591e59a0f64b0e4335e9c5fa3bbae4bf17ce7db1a7bcd2c0d9ab3a",
    "b.html": "c2d99e6b3e96d5c06a2c6544fe0f1aa2e4c7a4c85de35ffc4da086ad6901bd4c",
    "c.html": "d96456fb1a3037f7b3cd1911af6ec1f256d7f4dc618f91c8bc93552a2401ce69",
    "d.html": "04c24213fa25b58b94dfa0fe42623864fbb6fcb88d0b9769c2168b1c988973dc",
    "sitemap.html": "7e3df8ebf86a7beb8f060c42ca1a93ae98c8dd251c3dd86251ca42df13b02c03",
}
base = Path(tempfile.mkdtemp())
plain = sieve_notes.export_vault(str(vault), str(base / "plain"),
                                 **es_model.graph_args())
out["plain_manifest"] = plain.get("manifest_sha256")
out["plain_files"] = sorted(plain.get("files") or [])
out["plain_bytes"] = all(
    hashlib.sha256((base / "plain" / name).read_bytes()).hexdigest() == sha
    for name, sha in pins.items()) if plain.get("error") is None else False

full = sieve_notes.export_vault(
    str(vault), str(base / "full"),
    **es_model.graph_args(backlinks=True, local_graph=True, local_depth=1,
                          graph_page=True, graph_color="tag"))
out["measured"] = [
    full.get("pages"), full.get("exit_code"),
    sorted(full.get("files") or []),
    (full.get("links") or {}).get("resolved"),
    (full.get("links") or {}).get("broken"),
]
out["total_files_row"] = dict(
    es_model.result_rows(full, tr_fn=lambda lang_key: tr("ja", lang_key))
    if full.get("error") is None else []).get("export_site_total_files")

check = sieve_notes.export_vault(
    str(vault), str(base / "check"),
    **es_model.graph_args(backlinks=True, local_graph=True, local_depth=1,
                          graph_page=True, graph_color="tag"))
out["manifest_matches"] = es_model.manifest_matches(
    check.get("manifest_sha256"), full.get("manifest_sha256"))

out["notice_named"] = all(
    tr(lang, es_model.notice_key(w)) != es_model.notice_key(w)
    for w in sieve_notes.EXPORT_SITE_NOTICE_WORDS for lang in ("ja", "en"))
out["color_words"] = es_model.graph_color_words()
out["dead_combinations"] = [
    sieve_notes.export_vault(str(vault), str(base / "d1"),
                             graph_color="tag").get("error"),
    sieve_notes.export_vault(str(vault), str(base / "d2"),
                             local_depth=1).get("error"),
]
print(json.dumps(out, ensure_ascii=False))
'''


@pytest.fixture(scope="module")
def es_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("es-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("es-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_es_t13_the_wheel_carries_the_site_lanes(es_wheel_path):
    with zipfile.ZipFile(es_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_export_site.py" in names
    with zipfile.ZipFile(es_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    assert "sieve-notes>=0.52.0" in meta


def test_es_t14_the_installed_wheel_answers_the_values(tmp_path,
        es_wheel_path):
    venv_dir = tmp_path / "es-venv"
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
         "--quiet", "sieve-notes==0.38.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(es_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _ES_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.38.0"
    assert out["plain_files"] == sorted(PINNED_FILES)
    assert out["plain_manifest"] == PINNED_MANIFEST
    assert out["plain_bytes"] is True
    assert out["measured"] == [4, 0,
                               ["a.html", "b.html", "c.html", "d.html",
                                "graph.html", "sitemap.html"], 3, 1]
    assert out["total_files_row"] == 6
    assert out["manifest_matches"] is True
    assert out["notice_named"] is True
    assert out["color_words"][0] == export_site_model.graph_color_default()
    assert out["color_words"][1:] == [w for w in
                                      sieve_notes.GRAPH_COLOR_KEYS
                                      if w != out["color_words"][0]]
    assert out["dead_combinations"] == ["invalid_option", "invalid_option"]
