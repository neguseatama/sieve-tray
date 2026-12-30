"""The 2.22.0 tests: the Probe page (the read-only observation
reader).

The pure layer runs without Qt against the installed engine (the 0.6.0
floor) and pins the measured values of the four read commands: the
compare's nearest and margin, the stability's per-cell noise, the
coverage's unseen shares and the series' rows, the exit codes (0 and 1
are results, 2 is an error or a too-few result) and the error words
(the format reasons ride the output channel, the usage reasons ride
the error channel, and the command line's own usage errors leave
through SystemExit).  The argument builders pin that an empty field
hands the engine no argument at all, and the reference rows keep the
engine's own words for the invalid spec and the duplicate name.  The
word completeness test pins the word map and the i18n keys against the
probe module's own constants in both languages (no word missing, no
key extra).  The page tests ride the real inputs like the rest of the
suite: QTest mouse clicks for the buttons, the file dialogs stubbed,
and the queued signal deliveries pumped with the bounded no-clock
pump.  The answer strings of the fixture files never reach the page,
the tables or any channel text, and the input files stay
byte-identical through every run.  The wheel smoke builds the wheel,
installs it into a fresh venv and reads the page and the pure call out
of the installed tree.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import venv as venv_mod
import zipfile
from pathlib import Path

import pytest

import sieve_tray_probe as probe_model
from sieve_tray_i18n import STRINGS, tr
from test_notes_page_gui import _pump
from test_pk_2_11_0 import _click, _stage_smoke_modules
from test_v1_4_scan import _require_qt

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures_probe"
FIXTURE_NAMES = ("obs.json", "obs2.json", "refA.json", "refB.json")

# the answer strings of the fixture files: none of them may reach the
# page, the tables, the notices or the channel texts.  The check is a
# word-boundary check: the engine's own closed words carry some of the
# answers as substrings (declared_separated carries red), and a
# substring read would flag them.
ANSWERS = ("seven", "three", "five", "blue", "red", "apple",
           "banana", "pear")


def _answers_in(text):
    """The answer words present in one text as standalone words."""
    import re
    return [a for a in ANSWERS
            if re.search(r"\b" + re.escape(a) + r"\b", text)]


def _copy_fixtures(tmp_path):
    """The four fixture files in a run folder of their own."""
    out = tmp_path / "probe"
    out.mkdir()
    for name in FIXTURE_NAMES:
        shutil.copyfile(FIXTURES / name, out / name)
    return out


def _dir_hashes(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _refs(paths):
    return [("A", str(paths / "refA.json")),
            ("B", str(paths / "refB.json"))]


def _view_strings(view, lang="ja"):
    """Every string one view hands the page (the summary labels, the
    titles, the headers and the cells, as the page would show them)."""
    def cell_text(cell):
        kind, value = cell
        return tr(lang, value) if kind == "key" else value

    out = []
    for label_key, _cell in view.get("summary") or []:
        out.append(tr(lang, label_key))
    for t in view.get("tables") or []:
        out.append(cell_text(t["title"]))
        for h in t["headers"]:
            out.append(cell_text(h))
        for row in t["rows"]:
            for cell in row:
                out.append(cell_text(cell))
    return out


# ---------------------------------------------------------------------------
# the measured values: the compare on the two observations
# ---------------------------------------------------------------------------

def test_pr_t01_compare_obs_measured(tmp_path):
    root = _copy_fixtures(tmp_path)
    before = _dir_hashes(root)
    r = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs.json"), _refs(root), "A", "5", "2", "2"))
    assert r["exit_code"] == 0
    assert r["error_word"] is None
    doc = r["json"]
    assert doc["status"] == "within_noise_allowance"
    assert doc["nearest"] == "nearest_is_declared"
    assert doc["common_cells"] == 3
    assert doc["s_obs"] == "0.013012"
    assert doc["margin"] == {"word": "declared_separated",
                             "value": "+0.051529", "next": "B",
                             "next_distance": "0.060126"}
    assert doc["references"] == [
        {"name": "A", "rank": 1, "distance": "0.008597",
         "s_ref": "0.021300"},
        {"name": "B", "rank": 2, "distance": "0.060126",
         "s_ref": "0.011617"}]
    per = {entry["cell"]: entry for entry in doc["per_cell"]}
    assert per["p01"]["distances"] == {"A": "0.010546", "B": "0.084675"}
    assert per["p01"]["noise_obs"] == "0.039036"
    assert per["p02"]["distances"] == {"A": "0.007947", "B": "0.029049"}
    assert per["p02"]["noise_obs"] == "0.000000"
    assert per["p03"]["distances"] == {"A": "0.007299", "B": "0.066654"}
    assert per["p03"]["noise_obs"] == "0.000000"
    top = {entry["cell"]: entry["contribution"]
           for entry in doc["top_cells"]}
    assert top == {"p01": "0.003515", "p02": "0.002649"}
    inputs = {entry["name"]: entry for entry in doc["inputs"]}
    obs_sha = inputs["observation"]["sha256"]
    assert obs_sha == hashlib.sha256(
        (FIXTURES / "obs.json").read_bytes()).hexdigest()
    assert obs_sha.startswith("4b2bdd3d")
    # the run reads only: every fixture file keeps its bytes
    assert _dir_hashes(root) == before


def test_pr_t02_compare_obs2_measured(tmp_path):
    root = _copy_fixtures(tmp_path)
    r = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs2.json"), _refs(root), "A", "5", "2", "2"))
    # the beyond-noise result is a result, not an error: exit 1
    assert r["exit_code"] == 1
    assert r["error_word"] is None
    doc = r["json"]
    assert doc["status"] == "beyond_noise_allowance"
    assert doc["nearest"] == "nearest_is_other"
    assert doc["s_obs"] == "0.051187"
    assert doc["margin"]["word"] == "confusable"
    assert doc["margin"]["value"] == "-0.064239"
    assert doc["margin"]["next"] == "B"
    refs = {entry["name"]: entry for entry in doc["references"]}
    assert refs["A"]["rank"] == 2 and refs["A"]["distance"] == "0.084264"
    assert refs["B"]["rank"] == 1 and refs["B"]["distance"] == "0.020025"


# ---------------------------------------------------------------------------
# the stability: the too-few result keeps its (empty) table
# ---------------------------------------------------------------------------

def test_pr_t03_stability_measured(tmp_path):
    root = _copy_fixtures(tmp_path)
    r = probe_model.call_probe(probe_model.stability_argv(
        str(root / "obs.json")))
    # the engine's own defaults leave the three-cell fixture short:
    # exit 2, the status word rides and the per-cell table is empty
    assert r["exit_code"] == 2
    assert r["json"]["status"] == "too_few_samples"
    assert r["json"]["per_cell"] == []
    assert r["error_word"] is None
    r2 = probe_model.call_probe(probe_model.stability_argv(
        str(root / "obs.json"), "5", "2"))
    assert r2["exit_code"] == 0
    doc = r2["json"]
    assert doc["status"] == "measured"
    assert doc["noise"] == "0.013012"
    assert doc["per_cell"] == [
        {"cell": "p01", "samples": 10, "distinct": 3,
         "mode_share": "0.500000", "noise": "0.039036"},
        {"cell": "p02", "samples": 10, "distinct": 2,
         "mode_share": "0.600000", "noise": "0.000000"},
        {"cell": "p03", "samples": 10, "distinct": 2,
         "mode_share": "0.600000", "noise": "0.000000"}]


# ---------------------------------------------------------------------------
# the coverage: the unseen shares of both observations
# ---------------------------------------------------------------------------

def test_pr_t04_coverage_measured(tmp_path):
    root = _copy_fixtures(tmp_path)
    r = probe_model.call_probe(probe_model.coverage_argv(
        str(root / "obs.json"), _refs(root)))
    assert r["exit_code"] == 0
    refs = {entry["name"]: entry for entry in r["json"]["references"]}
    for name in ("A", "B"):
        assert refs[name]["samples"] == 30
        assert refs[name]["unseen_samples"] == 0
        assert refs[name]["unseen_share"] == "0.000000"
        assert refs[name]["per_cell"] == []
    r2 = probe_model.call_probe(probe_model.coverage_argv(
        str(root / "obs2.json"), _refs(root)))
    refs2 = {entry["name"]: entry for entry in r2["json"]["references"]}
    for name in ("A", "B"):
        assert refs2[name]["unseen_samples"] == 1
        assert refs2[name]["unseen_share"] == "0.033333"
        assert refs2[name]["per_cell"] == [
            {"cell": "p03", "samples": 10, "unseen": 1,
             "share": "0.100000"}]


# ---------------------------------------------------------------------------
# the series: the room columns ride only with the gaps choice
# ---------------------------------------------------------------------------

def test_pr_t05_series_measured(tmp_path):
    root = _copy_fixtures(tmp_path)
    obs = [str(root / "obs.json"), str(root / "obs2.json")]
    r = probe_model.call_probe(probe_model.series_argv(
        obs, _refs(root), "A", "5", "2", gaps=True))
    assert r["exit_code"] == 1
    rows = r["json"]["rows"]
    assert rows[0]["file"] == "obs.json"
    assert rows[0]["distance"] == "0.008597"
    assert rows[0]["margin"]["word"] == "declared_separated"
    assert rows[0]["room"] == "+0.025715"
    assert rows[0]["room_change"] is None
    assert rows[0]["collected_on"] is None
    assert rows[1]["file"] == "obs2.json"
    assert rows[1]["distance"] == "0.084264"
    assert rows[1]["margin"]["word"] == "confusable"
    assert rows[1]["room"] == "-0.011777"
    assert rows[1]["room_change"] == "-0.037492"
    assert rows[1]["collected_on"] == "2026-12-01"
    assert rows[1]["status"] == "beyond_noise_allowance"
    # the plain call carries no room keys at all
    r2 = probe_model.call_probe(probe_model.series_argv(
        obs, _refs(root), "A", "5", "2"))
    assert r2["exit_code"] == 1
    for row in r2["json"]["rows"]:
        assert "room" not in row and "room_change" not in row
    # the view adds the two columns only when the rows carry them
    plain_view = probe_model.series_view(r2["json"])
    header_keys = [c[1] for c in plain_view["tables"][0]["headers"]]
    assert "probe_col_room" not in header_keys
    gaps_view = probe_model.series_view(r["json"])
    header_keys = [c[1] for c in gaps_view["tables"][0]["headers"]]
    assert "probe_col_room" in header_keys
    assert "probe_col_room_change" in header_keys


# ---------------------------------------------------------------------------
# the error words: the format reasons ride the output channel, the
# usage reasons the error channel, and the command line's own usage
# errors leave through SystemExit
# ---------------------------------------------------------------------------

def test_pr_t06_error_words(tmp_path):
    root = _copy_fixtures(tmp_path)
    # a missing file
    r = probe_model.call_probe(probe_model.stability_argv(
        str(root / "nope.json")))
    assert r["exit_code"] == 2
    assert r["error_word"] == "unreadable_file"
    # a file without the version key
    bad = root / "bad.json"
    bad.write_bytes(b'{"foo": 1}\n')
    r = probe_model.call_probe(probe_model.coverage_argv(
        str(bad), _refs(root)))
    assert r["exit_code"] == 2
    assert r["error_word"] == "probe_version_mismatch"
    # an unknown declared name (the word rides the error channel)
    r = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs.json"), _refs(root), "ZZZ"))
    assert r["exit_code"] == 2
    assert r["error_word"] == "declared_not_in_references"
    # a coverage without references
    r = probe_model.call_probe(probe_model.coverage_argv(
        str(root / "obs.json"), []))
    assert r["exit_code"] == 2
    assert r["error_word"] == "missing_reference"
    # the command line's own usage error: SystemExit, no closed word
    r = probe_model.call_probe(["compare", "--format", "json"])
    assert r["exit_code"] == 2
    assert r["error_word"] is None
    assert "usage" in r["stderr"]
    # the compare without the declaration is refused the same way
    r = probe_model.call_probe(
        ["compare", str(root / "obs.json"),
         "--reference", "A=" + str(root / "refA.json"),
         "--format", "json"])
    assert r["exit_code"] == 2
    assert r["error_word"] is None


# ---------------------------------------------------------------------------
# the argument builders: an empty field hands no argument at all
# ---------------------------------------------------------------------------

def test_pr_t07_argv_building():
    refs = [("A", "/data/refA.json"), ("B", "/data/refB.json")]
    # the plain call: the references and the declaration only
    assert probe_model.compare_argv("/data/obs.json", refs, "A") == [
        "compare", "/data/obs.json",
        "--reference", "A=/data/refA.json",
        "--reference", "B=/data/refB.json",
        "--declare", "A", "--format", "json"]
    # every filled field carries its own argument, in order
    assert probe_model.compare_argv("/data/obs.json", refs, "A",
                                    "5", "2", "2") == [
        "compare", "/data/obs.json",
        "--reference", "A=/data/refA.json",
        "--reference", "B=/data/refB.json",
        "--declare", "A",
        "--min-samples", "5", "--min-cells", "2", "--top", "2",
        "--format", "json"]
    # the stability carries no references and no declaration
    assert probe_model.stability_argv("/data/obs.json") == [
        "stability", "/data/obs.json", "--format", "json"]
    assert probe_model.stability_argv("/data/obs.json", "5", "2") == [
        "stability", "/data/obs.json",
        "--min-samples", "5", "--min-cells", "2", "--format", "json"]
    # the coverage carries no thresholds
    assert probe_model.coverage_argv("/data/obs.json", refs[:1]) == [
        "coverage", "/data/obs.json",
        "--reference", "A=/data/refA.json", "--format", "json"]
    # the gaps flag rides before the format flag
    assert probe_model.series_argv(
        ["/data/obs.json", "/data/obs2.json"], refs, "A",
        "5", "2", gaps=True) == [
        "series", "/data/obs.json", "/data/obs2.json",
        "--reference", "A=/data/refA.json",
        "--reference", "B=/data/refB.json",
        "--declare", "A",
        "--min-samples", "5", "--min-cells", "2",
        "--gaps", "--format", "json"]


def test_pr_t08_reference_rows():
    # the name=file shape and the bare path (the name is the stem)
    refs, error = probe_model.parse_reference_lines(
        "A=/data/refA.json\n/data/refB.json\n")
    assert error is None
    assert refs == [("A", "/data/refA.json"), ("refB", "/data/refB.json")]
    # blank lines and the surrounding whitespace never reach the rows
    refs, error = probe_model.parse_reference_lines(
        "  A=/data/refA.json  \n\n   \n")
    assert error is None
    assert refs == [("A", "/data/refA.json")]
    # a path with an equals sign keeps the first = as the separator
    refs, error = probe_model.parse_reference_lines(
        "A=/data/a=b.json")
    assert error is None
    assert refs == [("A", "/data/a=b.json")]
    # the duplicate name keeps the engine's own word
    refs, error = probe_model.parse_reference_lines(
        "A=/data/a.json\nB=/data/b.json\nA=/data/c.json")
    assert refs == []
    assert error == "duplicate_reference_name"
    # the invalid spec keeps the engine's own word too
    for line in ("A=", "=file", "="):
        refs, error = probe_model.parse_reference_lines(line)
        assert refs == []
        assert error == "invalid_reference_spec"
    # the words ride the engine's own constants
    assert error == probe_model.usage_error_words()[2]
    # an all-empty input hands no rows and no error
    assert probe_model.parse_reference_lines("") == ([], None)
    assert probe_model.obs_paths("\n \n") == []


# ---------------------------------------------------------------------------
# the views: every key, the nulls, the empty per-cell table and the
# absent top table
# ---------------------------------------------------------------------------

def test_pr_t09_views_null_and_empty(tmp_path):
    root = _copy_fixtures(tmp_path)
    # the compare view on the real document: the summary order, the
    # three tables and the per-cell headers carrying the reference
    # names as plain text
    r = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs.json"), _refs(root), "A", "5", "2", "2"))
    view = probe_model.compare_view(r["json"])
    assert [k for k, _c in view["summary"]] == [
        "probe_summary_status", "probe_summary_nearest",
        "probe_summary_margin", "probe_summary_margin_value",
        "probe_summary_next", "probe_summary_next_distance",
        "probe_summary_s_obs", "probe_summary_common_cells"]
    assert dict(view["summary"])[
        "probe_summary_status"] == ("key",
                                    "probe_status_within_noise_allowance")
    titles = [t["title"][1] for t in view["tables"]]
    assert titles == ["probe_table_references", "probe_table_per_cell",
                      "probe_table_top_cells"]
    per = view["tables"][1]
    assert per["headers"] == [("key", "probe_col_cell"),
                              ("text", "A"), ("text", "B"),
                              ("key", "probe_col_noise_obs")]
    assert per["rows"][0] == [("text", "p01"), ("text", "0.010546"),
                              ("text", "0.084675"), ("text", "0.039036")]
    # without the top choice the top table stays out
    r_plain = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs.json"), _refs(root), "A", "5", "2"))
    view_plain = probe_model.compare_view(r_plain["json"])
    assert [t["title"][1] for t in view_plain["tables"]] == [
        "probe_table_references", "probe_table_per_cell"]
    # the too-few compare carries no distances: only the summary
    r_short = probe_model.call_probe(probe_model.compare_argv(
        str(root / "obs.json"), _refs(root), "A"))
    view_short = probe_model.compare_view(r_short["json"])
    assert view_short["tables"] == []
    assert view_short["status_word"] == "too_few_samples"
    assert dict(view_short["summary"])[
        "probe_summary_s_obs"] == ("text", "")
    # the nulls keep their empty cells: the series' room change and
    # the collected-on date of the first row
    r_series = probe_model.call_probe(probe_model.series_argv(
        [str(root / "obs.json"), str(root / "obs2.json")], _refs(root),
        "A", "5", "2", gaps=True))
    view_series = probe_model.series_view(r_series["json"])
    first = view_series["tables"][0]["rows"][0]
    assert first[3] == ("text", "")          # collected_on
    assert first[12] == ("text", "")         # room_change
    assert first[4][0] == "key"              # the status word cell
    # the stability's too-few result keeps its empty per-cell table
    r_stab = probe_model.call_probe(probe_model.stability_argv(
        str(root / "obs.json")))
    view_stab = probe_model.stability_view(r_stab["json"])
    assert len(view_stab["tables"]) == 1
    assert view_stab["tables"][0]["rows"] == []
    # the coverage's per-reference unseen tables ride the reference
    # names as their titles
    r_cov = probe_model.call_probe(probe_model.coverage_argv(
        str(root / "obs.json"), _refs(root)))
    view_cov = probe_model.coverage_view(r_cov["json"])
    assert [t["title"] for t in view_cov["tables"]] == [
        ("key", "probe_table_references"),
        ("text", "A"), ("text", "B")]
    # a null margin and a null s_obs never raise
    view_null = probe_model.compare_view(
        {"status": None, "nearest": None, "margin": None,
         "s_obs": None, "common_cells": None})
    assert all(cell == ("text", "")
               for _k, cell in view_null["summary"][1:])
    # an unknown command hands None back
    assert probe_model.view({}, "plan") is None


# ---------------------------------------------------------------------------
# the word completeness: the map and the i18n keys ride the engine's
# own constants, in both languages, with nothing missing and nothing
# extra
# ---------------------------------------------------------------------------

def test_pr_t10_words_cover_constants():
    words = (probe_model.status_words() + probe_model.nearest_words()
             + probe_model.margin_words()
             + probe_model.format_error_words()
             + probe_model.usage_error_words())
    assert len(words) == len(set(words))
    keys = set()
    for word in words:
        key = probe_model.word_display_key(word)
        assert key is not None, word
        keys.add(key)
        for lang in ("en", "ja"):
            assert key in STRINGS[lang], (lang, key)
            assert STRINGS[lang][key] != key, (lang, key)
    # nothing extra: the i18n carries exactly these word keys
    prefixes = ("probe_status_", "probe_nearest_", "probe_margin_",
                "probe_error_")
    i18n_keys = {k for k in STRINGS["en"] if k.startswith(prefixes)}
    assert i18n_keys == keys
    # the closed groups stay closed
    assert probe_model.status_words() == (
        "within_noise_allowance", "beyond_noise_allowance",
        "measured", "too_few_samples")
    assert probe_model.nearest_words() == (
        "nearest_is_declared", "nearest_is_other")
    assert probe_model.margin_words() == (
        "declared_separated", "confusable", "other_separated")
    assert probe_model.missing_reference_word() == "missing_reference"
    assert probe_model.too_few_word() == "too_few_samples"
    # an unknown word keeps the raw word (no key, no invention)
    assert probe_model.word_display_key("not_a_word_yet") is None


# ---------------------------------------------------------------------------
# the answer strings never reach any output
# ---------------------------------------------------------------------------

def test_pr_t11_answers_never_reach_output(tmp_path):
    root = _copy_fixtures(tmp_path)
    before = _dir_hashes(root)
    obs = [str(root / "obs.json"), str(root / "obs2.json")]
    runs = [
        probe_model.call_probe(probe_model.compare_argv(
            obs[0], _refs(root), "A", "5", "2", "2")),
        probe_model.call_probe(probe_model.stability_argv(obs[0], "5", "2")),
        probe_model.call_probe(probe_model.coverage_argv(obs[0], _refs(root))),
        probe_model.call_probe(probe_model.series_argv(
            obs, _refs(root), "A", "5", "2", gaps=True)),
    ]
    for r in runs:
        assert _answers_in(r["stdout"]) == [], _answers_in(r["stdout"])
        assert _answers_in(r["stderr"]) == []
        doc = r["json"]
        command = doc.get("command", "compare")
        view = probe_model.view(doc, command)
        shown = " ".join(_view_strings(view))
        assert _answers_in(shown) == [], _answers_in(shown)
    assert _dir_hashes(root) == before


# ---------------------------------------------------------------------------
# the registration: the page row, the drop lanes, the card and the
# page-registry wording
# ---------------------------------------------------------------------------

def test_pr_t12_registration_and_docs():
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 40
    pages = [d for d in gui.PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in gui.PAGE_DEFS if d["kind"] == "head"]
    assert len(pages) == 33 and len(heads) == 7
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("draw") + 1] == "probe"
    # 2.53.0: the seventh group joins between probe and history
    assert keys[keys.index("probe") + 1] == "grp_memory"
    assert keys[keys.index("grp_memory") + 1] == "memory"
    assert keys[keys.index("memory") + 1] == "grp_history"
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "probe")
    assert d["name_key"] == "probe_tab" and d["tip_key"] == "probe_tip"
    assert d["folder_input"] is False
    assert d["file_exts"] == frozenset({".json"})
    assert d["file_delivers"] is False
    # the card: the probe rides the records card after the draw
    assert dict(gui.START_CARDS)["start_card_records"] == \
        ("manifest", "draw", "probe")
    # the drop lanes: a .json file opens the page, a folder never
    # matches it
    import tempfile
    folder = Path(tempfile.mkdtemp()) / "probe-drop"
    folder.mkdir()
    obs_file = folder / "obs.json"
    obs_file.write_bytes(b"{}\n")
    cands = gui.drop_candidates([obs_file])
    assert ("probe", "open", "all") in cands
    assert all(c[0] != "probe" for c in gui.drop_candidates([folder]))
    # the page-registry wording stays in step with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "40 行（ページ 33 + 見出し 7）" in registry
    assert "`probe` は `grp_records` の見出しの下" in registry
    for lang in ("en", "ja"):
        assert tr(lang, "probe_tab") != "probe_tab"
        assert tr(lang, "probe_tip") != "probe_tip"


def test_pr_t13_gui_compare_run(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_storage import Storage
    root = _copy_fixtures(tmp_path)
    before = _dir_hashes(root)
    app = QApplication.instance() or QApplication([])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("probe")
    page = win.probe_page
    # the two picks ride the real files through the stubbed dialog
    picked = {"obs": [str(root / "obs.json")],
              "refs": [str(root / "refA.json"), str(root / "refB.json")]}
    calls = []

    def _fake_dialog(_parent, _caption):
        calls.append(1)
        key = "obs" if len(calls) == 1 else "refs"
        return picked[key], ""

    monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                        staticmethod(_fake_dialog))
    _click(app, page.probe_obs_pick_button)
    _click(app, page.probe_refs_pick_button)
    assert page.probe_obs_edit.toPlainText() == picked["obs"][0]
    assert page.probe_refs_edit.toPlainText() == \
        "\n".join(picked["refs"])
    # the bare paths name the references after their stems
    names = [page.probe_declare_combo.itemText(i)
             for i in range(page.probe_declare_combo.count())]
    assert names == ["refA", "refB"]
    assert page.probe_declare_combo.currentText() == "refA"
    page.probe_min_samples_edit.setText("5")
    page.probe_min_cells_edit.setText("2")
    page.probe_top_edit.setText("2")
    _click(app, page.probe_run_compare_button)
    assert _pump(lambda: page.probe_run_compare_button.isEnabled())
    assert page.probe_status_label.text() == tr(
        "ja", "probe_run_status", command=tr("ja", "probe_run_compare"),
        n=0)
    assert page.probe_notice_label.text() == ""
    tables = page.probe_result_tables
    assert len(tables) == 4
    # the summary table: the labels in the engine's own order and the
    # values as the engine wrote them
    summary = []
    for r in range(tables[0].rowCount()):
        summary.append((tables[0].item(r, 0).text(),
                        tables[0].item(r, 1).text()))
    assert summary[0] == (tr("ja", "probe_summary_status"),
                          tr("ja", "probe_status_within_noise_allowance"))
    assert summary[1] == (tr("ja", "probe_summary_nearest"),
                          tr("ja", "probe_nearest_nearest_is_declared"))
    assert summary[4] == (tr("ja", "probe_summary_next"), "refB")
    assert summary[6] == (tr("ja", "probe_summary_s_obs"), "0.013012")
    # the per-cell table: the reference names as the column heads
    per = tables[2]
    assert [per.horizontalHeaderItem(c).text() for c in
            range(per.columnCount())] == [
        tr("ja", "probe_col_cell"), "refA", "refB",
        tr("ja", "probe_col_noise_obs")]
    assert per.item(0, 0).text() == "p01"
    assert per.item(0, 1).text() == "0.010546"
    assert per.item(0, 3).text() == "0.039036"
    # the top table rides the top choice
    top = tables[3]
    assert top.rowCount() == 2
    assert top.item(0, 1).text() == "0.003515"
    # the answers never reach the tables, and the files keep their
    # bytes
    shown = []
    for table in tables:
        for r in range(table.rowCount()):
            for c in range(table.columnCount()):
                item = table.item(r, c)
                if item:
                    shown.append(item.text())
    joined = " ".join(shown)
    assert _answers_in(joined) == [], _answers_in(joined)
    assert _dir_hashes(root) == before
    win.close()


def test_pr_t14_gui_duplicate_reference_refused(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication, QFileDialog
    from sieve_tray_storage import Storage
    root = _copy_fixtures(tmp_path)
    app = QApplication.instance() or QApplication([])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("probe")
    page = win.probe_page
    page.probe_obs_edit.setPlainText(str(root / "obs.json"))
    # the two lines carry the same name: the refusal keeps the
    # engine's own word's guide, no call runs, no table appears
    page.probe_refs_edit.setPlainText(
        "A=%s\nA=%s" % (root / "refA.json", root / "refB.json"))
    _click(app, page.probe_run_compare_button)
    assert _pump(lambda: page.probe_run_compare_button.isEnabled())
    assert page.probe_notice_label.text() == tr(
        "ja", "probe_error_duplicate_reference_name")
    assert page.probe_status_label.text() == ""
    assert page.probe_result_tables == []
    win.close()


def test_pr_t15_gui_stability(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication
    from sieve_tray_storage import Storage
    root = _copy_fixtures(tmp_path)
    app = QApplication.instance() or QApplication([])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("probe")
    page = win.probe_page
    page.probe_obs_edit.setPlainText(str(root / "obs.json"))
    # the engine's own defaults: the too-few result keeps its empty
    # per-cell table and shows its own guide
    _click(app, page.probe_run_stability_button)
    assert _pump(lambda: page.probe_run_stability_button.isEnabled())
    assert page.probe_notice_label.text() == tr(
        "ja", "probe_notice_too_few")
    tables = page.probe_result_tables
    assert len(tables) == 2
    assert tables[0].item(0, 1).text() == tr(
        "ja", "probe_status_too_few_samples")
    assert tables[1].rowCount() == 0
    # the lowered thresholds measure: the guide clears and the rows
    # carry the engine's own values
    page.probe_min_samples_edit.setText("5")
    page.probe_min_cells_edit.setText("2")
    _click(app, page.probe_run_stability_button)
    assert _pump(lambda: page.probe_run_stability_button.isEnabled())
    assert page.probe_notice_label.text() == ""
    tables = page.probe_result_tables
    assert len(tables) == 2
    assert tables[0].item(1, 1).text() == "0.013012"
    per = tables[1]
    assert per.rowCount() == 3
    assert [per.item(0, c).text() for c in range(per.columnCount())] == \
        ["p01", "10", "3", "0.500000", "0.039036"]
    assert page.probe_status_label.text() == tr(
        "ja", "probe_run_status", command=tr("ja", "probe_run_stability"),
        n=0)
    win.close()


def test_pr_t16_gui_coverage_and_series(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication
    from sieve_tray_storage import Storage
    root = _copy_fixtures(tmp_path)
    app = QApplication.instance() or QApplication([])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("probe")
    page = win.probe_page
    page.probe_obs_edit.setPlainText(
        "%s\n%s" % (root / "obs.json", root / "obs2.json"))
    page.probe_refs_edit.setPlainText(
        "A=%s\nB=%s" % (root / "refA.json", root / "refB.json"))
    page.probe_min_samples_edit.setText("5")
    page.probe_min_cells_edit.setText("2")
    # the coverage: one table per reference under the per-reference
    # rows, both empty here
    _click(app, page.probe_run_coverage_button)
    assert _pump(lambda: page.probe_run_coverage_button.isEnabled())
    tables = page.probe_result_tables
    assert len(tables) == 3
    refs = tables[0]
    assert refs.rowCount() == 2
    assert refs.item(0, 0).text() == "A"
    assert refs.item(0, 3).text() == "0.000000"
    assert all(t.rowCount() == 0 for t in tables[1:])
    # the series with the gaps choice: the room columns ride
    from test_rn_2_12_0 import _click_box
    _click_box(app, page.probe_gaps_cb)
    _click(app, page.probe_run_series_button)
    assert _pump(lambda: page.probe_run_series_button.isEnabled())
    tables = page.probe_result_tables
    assert len(tables) == 1
    rows = tables[0]
    headers = [rows.horizontalHeaderItem(c).text()
               for c in range(rows.columnCount())]
    assert tr("ja", "probe_col_room") in headers
    assert tr("ja", "probe_col_room_change") in headers
    assert rows.rowCount() == 2
    assert rows.item(0, 1).text() == "obs.json"
    assert rows.item(0, 8).text() == "0.008597"
    assert rows.item(0, 11).text() == "+0.025715"
    assert rows.item(0, 12).text() == ""       # the null room change
    assert rows.item(1, 3).text() == "2026-12-01"
    assert rows.item(1, 4).text() == tr(
        "ja", "probe_status_beyond_noise_allowance")
    assert rows.item(1, 12).text() == "-0.037492"
    # the plain series: the two columns stay out
    _click_box(app, page.probe_gaps_cb)
    _click(app, page.probe_run_series_button)
    assert _pump(lambda: page.probe_run_series_button.isEnabled())
    rows = page.probe_result_tables[0]
    headers = [rows.horizontalHeaderItem(c).text()
               for c in range(rows.columnCount())]
    assert tr("ja", "probe_col_room") not in headers
    assert rows.columnCount() == 11
    win.close()


def test_pr_t17_gui_input_guides(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication
    from sieve_tray_storage import Storage
    root = _copy_fixtures(tmp_path)
    app = QApplication.instance() or QApplication([])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("probe")
    page = win.probe_page
    # no observation file: the guide, no call
    _click(app, page.probe_run_compare_button)
    assert _pump(lambda: page.probe_run_compare_button.isEnabled())
    assert page.probe_notice_label.text() == tr(
        "ja", "probe_need_observation")
    assert page.probe_result_tables == []
    # one observation only: the series guide
    page.probe_obs_edit.setPlainText(str(root / "obs.json"))
    _click(app, page.probe_run_series_button)
    assert _pump(lambda: page.probe_run_series_button.isEnabled())
    assert page.probe_notice_label.text() == tr("ja", "probe_need_series")
    # references missing: the engine's own word's guide
    page.probe_obs_edit.setPlainText(str(root / "obs.json"))
    page.probe_refs_edit.setPlainText("")
    _click(app, page.probe_run_coverage_button)
    assert _pump(lambda: page.probe_run_coverage_button.isEnabled())
    assert page.probe_notice_label.text() == tr(
        "ja", "probe_error_missing_reference")
    win.close()


# ---------------------------------------------------------------------------
# the wheel: the module and the pure call ride the installed tree
# ---------------------------------------------------------------------------

PR_SMOKE_SCRIPT = """\
import json, os, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sieve_probe
import sieve_tray_probe as probe_model
fix = os.environ["PR_FIX"]
r = probe_model.call_probe(probe_model.compare_argv(
    fix + "/obs.json",
    [("A", fix + "/refA.json"), ("B", fix + "/refB.json")],
    "A", "5", "2", "2"))
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
from sieve_tray_storage import Storage
win = gui.MainWindow(storage=Storage(os.path.join(tempfile.mkdtemp(),
                                                  "h.db")))
keys = [d["key"] for d in gui.PAGE_DEFS]
out = {"rows": len(gui.PAGE_DEFS),
       "probe_version": sieve_probe.__version__,
       "exit_code": r["exit_code"],
       "status": r["json"]["status"],
       "has_probe": "probe" in keys,
       "probe_page": hasattr(win, "probe_page"),
       "compare_button": hasattr(win.probe_page,
                                 "probe_run_compare_button")}
win.close()
print(json.dumps(out))
"""


def test_pr_t18_wheel_ride(tmp_path):
    _require_qt()
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(tmp_path))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    with zipfile.ZipFile(wheels[0]) as zf:
        assert "sieve_tray_probe.py" in zf.namelist()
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
        [str(py), "-c", PR_SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging),
                 PR_FIX=str(FIXTURES)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["probe_version"] == "0.6.0"
    assert out["rows"] == 40
    assert out["has_probe"] is True
    assert out["probe_page"] is True
    assert out["compare_button"] is True
    assert out["exit_code"] == 0
    assert out["status"] == "within_noise_allowance"


# ---------------------------------------------------------------------------
# the public-text watch over the whole tree (the new README, docs and
# CHANGELOG lines included)
# ---------------------------------------------------------------------------

def test_pr_t19_public_text_watch():
    tools = REPO_ROOT / "tools" / "check_public_text.py"
    if not tools.is_file():
        pytest.skip("tools/ is not in the sdist")
    proc = subprocess.run(
        [sys.executable, str(tools)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert proc.returncode == 0, proc.stdout + proc.stderr
