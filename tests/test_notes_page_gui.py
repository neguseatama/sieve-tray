"""NO-T01..T12 (Tray 2.7.0 Notes page, request §3 + §5).

The read-only Sieve Notes observation page: the registration-table
growth (NO-T01), the i18n wording and the closed vocabularies
(NO-T02), the screen models against the same engine return values
(NO-T03..T07), the worker thread (NO-T08), the no-copy structure
(NO-T09), the drop/navigation integration (NO-T10), the release
pack (NO-T11) and the two request items the 2026-12-03 correction
added as NO-T12 - the vault-immutability test (every file's hash is
the same before and after the whole observation pipeline) and the
structural confirmation that the plan tab carries no execution
operation (no button, no menu, no engine call beyond the five
observation functions).

Two halves, the established split of this suite:

- the model-layer tests (NO-T02, NO-T03, NO-T04, the graph/plan model
  halves of NO-T05/T07, NO-T09, NO-T11, NO-T12's hash and structure
  tests) import only sieve_tray_notes and sieve_notes - they run
  everywhere, without PySide6, against the installed engine (the
  0.5.0 floor);
- the window/page tests (NO-T01, the SVG half of NO-T05, NO-T08,
  NO-T10, NO-T12's page-run half) call ``_require_qt`` like every GUI
  module and skip where a usable Qt is missing (headless Linux has no
  libEGL); the Mac / CI acceptance runs exercise them.

The fixtures are tray-local vaults written byte for byte at runtime
(``\\n`` only, so ``plan --order`` style size values and the note
bytes are identical on every OS); the pinned numbers were measured
against the published sieve-notes 0.5.0 wheel.  The vaults are built
in tmp_path and never ship.
"""

import hashlib
import json
import re
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_notes
from sieve_tray_storage import Storage
from test_v1_4_scan import _require_qt

REPO_ROOT = Path(__file__).resolve().parent.parent


def _pump(ready, limit=2000):
    """Pump the queued signal deliveries until ``ready()`` holds - a
    bounded pump with no clock reads (the CK-T11 rule).  Each waiting
    iteration yields 10 ms after the processEvents call: what the call
    itself does on an empty queue is the dispatcher's business (the
    windows dispatcher returns at once, so a worker that stalls for a
    few seconds on the loaded runner burns the whole 2000-call budget
    in milliseconds - the windows CI job lost exactly that race at the
    first pump of the page-run test), so the pump carries its own
    breath.  2000 x 10 ms is a ~20 s ceiling, above the 15 s the
    waits before fix2 spent; a satisfied pump pays nothing."""
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    assert app is not None
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


# ---------------------------------------------------------------------------
# the tray-local fixtures (byte-for-byte, \n only, tmp_path only)
# ---------------------------------------------------------------------------

LINKS_FILES = {
    "index.md": b"---\ntags: [plan, hub]\n---\n# Index\n\n"
                b"To [[alpha]] and [[beta]] and [[missing-one]].\n\n"
                b"A markdown link: [alpha](alpha.md).\n",
    "alpha.md": b"# Alpha\n\nPoint to [[beta]] and back to [[index]].\n\n"
                b"Inline tag #a-tag here.\n",
    "beta.md": b"# Beta\n\nBack to [[index]].\n\nInline tag #b-tag.\n",
    "gama.md": b"# Gama\n\nAmbiguous: [[a]].\n\nTag #gama.\n",
    "dup/a.md": b"# A one\n",
    "dup/b.md": b"# B two\n",
}
HEALTH_FILES = {
    "d.md": b"# D\n\nAmbiguous [[x]].\n",
    "dup1/x.md": b"# X one\n",
    "dup2/x.md": b"# X two\n",
    "frag.md": b"# Frag\n\nMissing fragment [[d.md#nope]].\n",
    "empty.md": b"",
    "zeta.md": b"# Zeta\n\n[[alpha]] nowhere.\n",
    "lone.md": b"# Lone\n",
}
MOVE_FILES = {
    "index.md": b"# Index\n\nSee [[sub/plan]].\n",
    "sub/plan.md": b"# Plan\n",
}


def _write_vault(root: Path, files: dict) -> str:
    root.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return str(root)


# the pins (measured on the published sieve-notes 0.5.0 wheel)
LINKS_TOTALS = {
    "notes": 6,
    "links": {"wikilink": 7, "embed": 0, "markdown_link": 1,
              "block_ref": 0},
    "link_states": {"resolved": 7, "broken": 1, "ambiguous": 0,
                    "fragment_missing": 0},
    "orphan_notes": 2,
}
HEALTH_TOTALS = {
    "notes": 7,
    "links": {"wikilink": 3, "embed": 0, "markdown_link": 0,
              "block_ref": 0},
    "link_states": {"resolved": 0, "broken": 1, "ambiguous": 1,
                    "fragment_missing": 1},
    "orphan_notes": 7,
}
HEALTH_COUNTS = {
    "broken_link": 1, "ambiguous_link": 1, "fragment_missing": 1,
    "orphan_note": 7, "duplicate_name": 1, "empty_note": 1,
    "skipped_file": 0}
HEALTH_CANDIDATES = ["dup1/x.md", "dup2/x.md"]
LINKS_TAGS_TOTALS = {"notes": 6, "notes_with_tags": 4, "tags_distinct": 5,
                     "tag_occurrences": 5}
LINKS_TAGS_ROWS = [
    {"name": "a-tag", "notes": 1, "occurrences": 1, "inline": 1,
     "frontmatter": 0},
    {"name": "b-tag", "notes": 1, "occurrences": 1, "inline": 1,
     "frontmatter": 0},
    {"name": "gama", "notes": 1, "occurrences": 1, "inline": 1,
     "frontmatter": 0},
    {"name": "hub", "notes": 1, "occurrences": 1, "inline": 0,
     "frontmatter": 1},
    {"name": "plan", "notes": 1, "occurrences": 1, "inline": 0,
     "frontmatter": 1},
]
LINKS_PLAN_TOTALS = {"notes": 6, "move": 3, "stay": 0, "unmatched": 3,
                     "blocked_collision": 0}
LINKS_PLAN_ROWS = [
    {"path": "dup/b.md", "state": "move", "destination": "lonely",
     "rule": 2},
    {"path": "gama.md", "state": "move", "destination": "lonely",
     "rule": 2},
    {"path": "index.md", "state": "move", "destination": "tagged",
     "rule": 1},
]
LINKS_ORDER_ROWS = [
    {"folder": ".", "rank": 1, "path": "alpha.md", "value": "alpha"},
    {"folder": ".", "rank": 2, "path": "beta.md", "value": "beta"},
    {"folder": ".", "rank": 3, "path": "gama.md", "value": "gama"},
    {"folder": ".", "rank": 4, "path": "index.md", "value": "index"},
    {"folder": "dup", "rank": 1, "path": "dup/a.md", "value": "a"},
    {"folder": "dup", "rank": 2, "path": "dup/b.md", "value": "b"},
]
MOVE_TRANSITIONS = {"resolved\u2192broken": 1}
MOVE_CHANGED = [{"note": "index.md", "line": 3, "link_type": "wikilink",
                 "from": "sub/plan.md", "to": None}]
TOO_MANY_NODES = {"notes_version": 1, "command": "graph",
                  "error": "too_many_nodes", "exit_code": 2}
INVALID_OPTION = {"notes_version": 1, "command": "plan",
                  "error": "invalid_option", "exit_code": 2}


# ---------------------------------------------------------------------------
# NO-T01: the registration table grows by one heading and one page
# (23 rows = 17 pages + 6 headings); the notes page rides the gate /
# cohort lane shape (folder drop delivers); the addresses stay by key
# (NV-T13's method).
# ---------------------------------------------------------------------------

def test_no_t01_sidebar_structure(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_i18n import tr
    # the counts
    assert len(gui.PAGE_DEFS) == 40
    assert sum(1 for d in gui.PAGE_DEFS if d["kind"] == "page") == 33
    # 2.53.0: the seventh group's heading joins
    assert sum(1 for d in gui.PAGE_DEFS if d["kind"] == "head") == 7
    keys = [d["key"] for d in gui.PAGE_DEFS]
    # the position: its own heading after the canon pages, before the
    # records heading - addressed by neighbour keys, not by row number
    assert keys.index("pdf") == keys.index("normalize") + 1
    # 2.31.0: the page-images-and-OCR page joins after the tidy-PDF
    # page, before the notes heading
    assert keys.index("ocr") == keys.index("pdf") + 1
    assert keys.index("grp_notes") == keys.index("ocr") + 1
    assert keys[keys.index("grp_notes") + 1] == "editor"
    assert keys[keys.index("notes") + 1] == "explore_notes"
    assert keys[keys.index("explore_notes") + 1] == "pack"
    assert keys[keys.index("pack") + 1] == "reply_check"
    assert keys[keys.index("reply_check") + 1] == "export_site"
    # 2.13.0: the export page joins after the reply check; 2.14.0: the
    # attachments page joins after the export page, before the records
    # heading
    assert keys[keys.index("export_site") + 1] == "slides"
    assert keys[keys.index("export_site") + 2] == "attachments"
    assert keys[keys.index("attachments") + 1] == "scratch"
    assert keys[keys.index("scratch") + 1] == "grp_records"
    # the notes def: the gate / cohort lane shape, the .md lane is the
    # type the engine import actually accepts (no engine constant)
    defs = {d["key"]: d for d in gui.PAGE_DEFS}
    notes = defs["notes"]
    assert notes["name_key"] == "notes_tab"
    assert notes["tip_key"] == "notes_tip"
    assert notes["folder_input"] is True
    assert notes["folder_delivers"] is True
    assert notes["file_exts"] == frozenset({".md"})
    assert notes["file_delivers"] is False
    assert defs["grp_notes"]["kind"] == "head"
    # the widget is registered under the key and is a NotesPage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")))
    try:
        page = win._page_widgets["notes"]
        assert page is win.notes_page
        assert isinstance(page, gui.NotesPage)
        assert "notes" in win._page_keys
        # the eight tabs, by key-suffixed i18n titles (no row numbers;
        # 2.12.0 adds the tasks tab, 2.45.0 adds the canvas tab,
        # 2.50.0 adds the calendar tab)
        tabs = page.notes_tabs
        assert tabs.count() == 8
        titles = [tabs.tabText(i) for i in range(tabs.count())]
        assert titles == [tr(win.lang, k) for k in
                          ("notes_overview_tab", "notes_findings_tab",
                           "notes_tasks_tab", "notes_graph_tab",
                           "notes_tags_tab", "notes_plan_tab",
                           "notes_canvas_tab", "notes_calendar_tab")]
        # the new rows' names are unique per language (the NV-T13
        # lesson, focused on the two new rows)
        for lang in ("en", "ja"):
            names = [tr(lang, d["name_key"]) for d in gui.PAGE_DEFS]
            assert len(names) == len(set(names)), (lang, names)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# NO-T02: the i18n wording - every notes key in BOTH languages, and the
# display keys cover exactly the engine's closed vocabularies.
# ---------------------------------------------------------------------------

def test_no_t02_i18n_parity_and_closed_words():
    from sieve_tray_i18n import STRINGS
    en = STRINGS["en"]
    ja = STRINGS["ja"]
    # key parity (the whole dicts - the flat-dict layer's invariant)
    assert set(en) == set(ja)
    # the new keys exist in both languages and differ between them
    new_keys = [k for k in en if k.startswith("notes_")
                or k.startswith("grp_notes")]
    assert len(new_keys) >= 60
    for k in new_keys:
        assert en[k] and ja[k], k
        assert en[k] != ja[k] or re.search(r"[A-Za-z]", ja[k]), k
    # the closed vocabularies: a display key per word, exactly
    vocab = (
        ("notes_kind_", sieve_notes.FINDING_KINDS),
        ("notes_link_state_", sieve_notes.LINK_STATES),
        ("notes_link_type_", sieve_notes.LINK_TYPES),
        ("notes_skip_", sieve_notes.SKIP_REASONS),
        ("notes_plan_state_", sieve_notes.PLAN_STATES),
    )
    for prefix, words in vocab:
        expected = {prefix + w for w in words}
        present = {k for k in en if k.startswith(prefix)}
        assert present == expected, (prefix, present ^ expected)
        for k in expected:
            # the display carries the original word (the 元の語 rule)
            assert "(%s)" % k[len(prefix):] in en[k], k
            assert "(%s)" % k[len(prefix):] in ja[k], k
    # the link states double as the plan's before/after row labels
    for w in sieve_notes.LINK_STATES:
        assert "notes_link_state_" + w in en


# ---------------------------------------------------------------------------
# NO-T03: the 概要 model - the totals rows and the per-note rows are
# the index return values, verbatim; explain=True's totals/notes equal
# the plain call's (the page reads one call).
# ---------------------------------------------------------------------------

def test_no_t03_overview_model(tmp_path):
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    idx = sieve_notes.index_vault(links)
    idx_x = sieve_notes.index_vault(links, explain=True)
    # one explain call serves the overview: same totals, same notes
    assert idx_x["totals"] == idx["totals"] == {
        **LINKS_TOTALS,
        "excluded_dirs": 0,
        "skipped": {"symlink_skipped": 0, "too_large": 0, "unreadable": 0,
                    "unsupported_encoding": 0, "file_limit": 0},
        "math_blocks": 0, "math_inline": 0}
    assert idx_x["notes"] == idx["notes"]
    # the totals rows: the engine's own layout, the words from the
    # engine constants
    rows = sieve_tray_notes.notes_overview_totals_rows(idx)
    assert rows == [
        ("notes_total", 6),
        ("notes_link_type_wikilink", 7),
        ("notes_link_type_embed", 0),
        ("notes_link_type_markdown_link", 1),
        ("notes_link_type_block_ref", 0),
        ("notes_link_state_resolved", 7),
        ("notes_link_state_broken", 1),
        ("notes_link_state_ambiguous", 0),
        ("notes_link_state_fragment_missing", 0),
        ("notes_orphan", 2),
        ("notes_excluded_dirs", 0),
        ("notes_skip_symlink_skipped", 0),
        ("notes_skip_too_large", 0),
        ("notes_skip_unreadable", 0),
        ("notes_skip_unsupported_encoding", 0),
        ("notes_skip_file_limit", 0),
    ]
    # the per-note rows: verbatim pieces, alpha.md's row pinned
    note_rows = sieve_tray_notes.notes_overview_note_rows(idx)
    assert len(note_rows) == 6
    alpha = [r for r in note_rows if r["path"] == "alpha.md"][0]
    assert alpha == {
        "path": "alpha.md",
        "state_resolved": 2, "state_broken": 0, "state_ambiguous": 0,
        "state_fragment_missing": 0,
        "type_wikilink": 2, "type_embed": 0, "type_markdown_link": 0,
        "type_block_ref": 0,
        "backlinks": 2, "collapsed_blocks": 0, "comments": 0,
        "math_blocks": 0, "math_inline": 0}
    # the health vault's totals (the 4-state shape)
    health = _write_vault(tmp_path / "health", HEALTH_FILES)
    hidx = sieve_notes.index_vault(health)
    assert hidx["totals"]["notes"] == HEALTH_TOTALS["notes"]
    assert hidx["totals"]["link_states"] == HEALTH_TOTALS["link_states"]
    assert hidx["totals"]["orphan_notes"] == HEALTH_TOTALS["orphan_notes"]
    hrows = sieve_tray_notes.notes_overview_totals_rows(hidx)
    assert ("notes_link_state_resolved", 0) in hrows
    assert ("notes_link_state_broken", 1) in hrows
    assert ("notes_link_state_ambiguous", 1) in hrows
    assert ("notes_link_state_fragment_missing", 1) in hrows


# ---------------------------------------------------------------------------
# NO-T04: the 所見 model - counts and rows verbatim from diagnose; the
# candidates column joined from index --explain on (note, line) with a
# several_* reason (the 2026-12-03 provisional ruling, report §1.3
# option 1); a finding without a matching row shows no candidates.
# ---------------------------------------------------------------------------

def test_no_t04_findings_model(tmp_path):
    health = _write_vault(tmp_path / "health", HEALTH_FILES)
    d = sieve_notes.diagnose_vault(health)
    idx_x = sieve_notes.index_vault(health, explain=True)
    model = sieve_tray_notes.notes_findings_model(d, idx_x)
    # the counts are diagnose's own dict, verbatim (0s included)
    assert model["counts"] == d["counts"] == HEALTH_COUNTS
    # the rows are diagnose's findings, verbatim, in order
    assert len(model["rows"]) == len(d["findings"]) == 12
    for row, finding in zip(model["rows"], d["findings"]):
        assert row["note"] == finding.get("note")
        assert row["line"] == finding.get("line")
        assert row["kind"] == finding.get("kind")
        assert row["name"] == finding.get("name")
        assert row["paths"] == finding.get("paths")
    # the candidates join: the ambiguous finding (d.md line 3, x)
    amb = [r for r in model["rows"] if r["kind"] == "ambiguous_link"]
    assert (amb[0]["note"], amb[0]["line"], amb[0]["name"]) == \
        ("d.md", 3, "x")
    assert amb[0]["candidates"] == HEALTH_CANDIDATES
    # a duplicate-name finding carries the engine's own paths, and no
    # candidates (its reason join is not a several_* link row)
    dup = [r for r in model["rows"] if r["kind"] == "duplicate_name"]
    assert dup[0]["paths"] == ["dup1/x.md", "dup2/x.md"]
    assert dup[0]["candidates"] is None
    # without the explain result the candidates column stays empty -
    # nothing is invented
    bare = sieve_tray_notes.notes_findings_model(d)
    assert all(r["candidates"] is None for r in bare["rows"])
    assert bare["counts"] == HEALTH_COUNTS


# ---------------------------------------------------------------------------
# NO-T05 (the model half): the graph output passes through verbatim -
# the output_text string, and the engine error dict as-is; the save
# writes the same bytes.
# ---------------------------------------------------------------------------

def test_no_t05_graph_model_passthrough(tmp_path):
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    g = sieve_notes.graph_vault(links, view="links", fmt="json")
    out = sieve_tray_notes.notes_graph_output(g)
    assert out["view"] == "links"
    assert out["output_text"] == g["output_text"]
    # the json output_text carries the graph totals (nodes 6, edges 6,
    # components 3, cycles 1, isolated 1 - the §4-style pin, measured)
    payload = json.loads(g["output_text"])
    assert payload["totals"]["nodes"] == 6
    assert payload["totals"]["edges"] == 6
    assert payload["totals"]["components"] == 3
    assert payload["totals"]["cycles"] == 1
    assert payload["totals"]["isolated"] == 1
    # the byte-for-byte save
    target = tmp_path / "graph.json"
    target.write_bytes(out["output_text"].encode("utf-8"))
    assert target.read_bytes() == g["output_text"].encode("utf-8")
    # a vault over the engine's default cap answers too_many_nodes -
    # Tray does not raise the cap (§3.2-3)
    big = tmp_path / "big"
    big.mkdir()
    for i in range(201):
        (big / ("n%03d.md" % i)).write_bytes(b"# N\n")
    gb = sieve_notes.graph_vault(str(big), view="links", fmt="json")
    outb = sieve_tray_notes.notes_graph_output(gb)
    assert outb["error"] == TOO_MANY_NODES
    # the svg output passes through the same way
    gs = sieve_notes.graph_vault(links, view="links", fmt="svg")
    outs = sieve_tray_notes.notes_graph_output(gs)
    assert outs["output_text"] == gs["output_text"]
    assert outs["output_text"].startswith("<?xml")


def test_no_t05_svg_renders_with_qtsvg(tmp_path, monkeypatch):
    """The SVG half: the engine's svg output is a valid QSvgRenderer
    payload (the renderer-structure pin of the pre-work report §2), the
    page loads it into a QSvgWidget, and the save button writes the
    same bytes the engine produced."""
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtCore import QByteArray
    from PySide6.QtSvg import QSvgRenderer
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    g = sieve_notes.graph_vault(links, view="links", fmt="svg")
    text = g["output_text"]
    renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
    assert renderer.isValid()
    page = gui.NotesPage("en")
    try:
        page.notes_input_edit.setText(links)
        page.notes_fmt_combo.setCurrentText("svg")
        page.run_graph()
        page._notes_thread.wait(15000)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        # the page holds the output string and the save writes it
        # verbatim
        assert page._notes_graph_output_text == text
        out_file = tmp_path / "saved.svg"
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out_file), "")))
        page.save_graph()
        assert out_file.read_bytes() == text.encode("utf-8")
        # the too_many_nodes error surfaces verbatim in the text area,
        # and nothing becomes saveable
        big = tmp_path / "big"
        big.mkdir()
        for i in range(201):
            (big / ("n%03d.md" % i)).write_bytes(b"# N\n")
        page.notes_input_edit.setText(str(big))
        page.notes_fmt_combo.setCurrentText("json")
        page.run_graph()
        page._notes_thread.wait(15000)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        shown = page.notes_graph_text.toPlainText()
        assert json.loads(shown) == TOO_MANY_NODES
        assert page._notes_graph_error == TOO_MANY_NODES
        assert not page.notes_graph_save_button.isEnabled()
    finally:
        page.shutdown_thread()


# ---------------------------------------------------------------------------
# NO-T06: the タグ model - the tag rows and the totals verbatim.
# ---------------------------------------------------------------------------

def test_no_t06_tags_model(tmp_path):
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    t = sieve_notes.tags_vault(links)
    model = sieve_tray_notes.notes_tag_model(t)
    assert model["rows"] == LINKS_TAGS_ROWS
    assert t["tags"] == LINKS_TAGS_ROWS
    # the totals rows: the engine's layout + the per-reason skips
    keys = [k for k, _v in model["totals"]]
    values = [v for _k, v in model["totals"]]
    assert keys == (
        ["notes_tags_total_notes", "notes_tags_with_notes",
         "notes_tags_distinct", "notes_tags_occurrences",
         "notes_tags_frontmatter_ignored", "notes_tags_excluded_dirs"]
        + ["notes_skip_" + w for w in sieve_notes.SKIP_REASONS])
    assert values[0:4] == [LINKS_TAGS_TOTALS["notes"],
                           LINKS_TAGS_TOTALS["notes_with_tags"],
                           LINKS_TAGS_TOTALS["tags_distinct"],
                           LINKS_TAGS_TOTALS["tag_occurrences"]]
    assert values[4] == 0  # frontmatter_ignored
    assert values[5] == 0  # excluded_dirs
    assert values[6:] == [0] * len(sieve_notes.SKIP_REASONS)
    # the model echoes the engine's totals verbatim
    assert model["totals"][0] == ("notes_tags_total_notes",
                                  t["totals"]["notes"])
    assert model["totals"][2] == ("notes_tags_distinct",
                                  t["totals"]["tags_distinct"])
    assert model["totals"][3] == ("notes_tags_occurrences",
                                  t["totals"]["tag_occurrences"])


# ---------------------------------------------------------------------------
# NO-T07: the 計画 model - the two engine modes keep their shapes; the
# error dict comes back verbatim.
# ---------------------------------------------------------------------------

def test_no_t07_plan_model(tmp_path):
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    rules = "tag:plan => tagged\norphan => lonely\n"
    p = sieve_notes.plan_vault(links, rules_text=rules)
    model = sieve_tray_notes.notes_plan_model(p)
    assert model["mode"] == "rules"
    assert model["totals"] == [
        ("notes_plan_total_notes", 6),
        ("notes_plan_state_move", 3),
        ("notes_plan_state_stay", 0),
        ("notes_plan_state_unmatched", 3),
        ("notes_plan_state_blocked_collision", 0),
    ]
    assert p["totals"] == LINKS_PLAN_TOTALS
    assert model["rows"] == LINKS_PLAN_ROWS
    assert model["transitions"] == {}
    assert model["links_before"]["resolved"] == 7
    assert model["links_before"]["broken"] == 1
    assert model["links_after"] == model["links_before"]
    # the transitions case: moving a folder-suffix-linked note really
    # moves a link from resolved to broken (measured)
    move = _write_vault(tmp_path / "move", MOVE_FILES)
    pm = sieve_notes.plan_vault(move, rules_text="name:plan => lonely\n")
    mm = sieve_tray_notes.notes_plan_model(pm)
    assert mm["mode"] == "rules"
    assert mm["totals"] == [
        ("notes_plan_total_notes", 2),
        ("notes_plan_state_move", 1),
        ("notes_plan_state_stay", 0),
        ("notes_plan_state_unmatched", 1),
        ("notes_plan_state_blocked_collision", 0),
    ]
    assert mm["rows"] == [{"path": "sub/plan.md", "state": "move",
                           "destination": "lonely", "rule": 1}]
    assert mm["transitions"] == MOVE_TRANSITIONS
    assert mm["changed_rows"] == MOVE_CHANGED
    assert mm["links_before"] == {"resolved": 1, "broken": 0,
                                  "ambiguous": 0, "fragment_missing": 0}
    assert mm["links_after"] == {"resolved": 0, "broken": 1,
                                 "ambiguous": 0, "fragment_missing": 0}
    # the order mode: a different shape - flat ranked rows, no totals
    po = sieve_notes.plan_vault(links, order="name")
    mo = sieve_tray_notes.notes_plan_model(po)
    assert mo["mode"] == "order"
    assert mo["key"] == "name"
    assert "totals" not in mo and "rows" in mo
    assert mo["rows"] == LINKS_ORDER_ROWS
    assert mo["unresolved_lines"] == 0
    # neither mode given: the engine's invalid_option, verbatim
    pn = sieve_notes.plan_vault(links)
    mn = sieve_tray_notes.notes_plan_model(pn)
    assert mn == {"mode": "error", "error": INVALID_OPTION}
    assert dict(pn) == INVALID_OPTION


# ---------------------------------------------------------------------------
# NO-T08: the observations leave the UI thread (the §3.9 pattern) - the
# worker captures its arguments at start and the page never blocks.
# ---------------------------------------------------------------------------

def test_no_t08_worker_runs_off_the_ui_thread(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtCore import QThread
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    seen = {}
    # the real engine is captured BEFORE the patch: the worker reads
    # the module attribute (sieve_notes.index_vault), so a fake that
    # calls the attribute again would recurse into itself, die of
    # RecursionError inside the worker and leave the totals empty
    real_index = sieve_notes.index_vault

    def fake_index(path, **kwargs):
        seen["thread"] = QThread.currentThread()
        seen["path"] = path
        seen["kwargs"] = kwargs
        return real_index(path, **kwargs)

    monkeypatch.setattr(sieve_notes, "index_vault", fake_index)
    page = gui.NotesPage("en")
    try:
        page.notes_input_edit.setText(links)
        main_thread = QThread.currentThread()
        page.run_observe()
        # the run button disabled while the observation runs
        assert not page.notes_run_button.isEnabled()
        assert page._notes_thread is not None
        assert page._notes_thread.isRunning()
        # wait for the worker thread to finish, then pump the queued
        # delivery (no clock reads - the bounded pump helper)
        page._notes_thread.wait(15000)
        assert _pump(lambda: seen.get("thread") is not None and
                     page.notes_run_button.isEnabled())
        # the engine ran on another thread, with the captured arguments
        assert seen["thread"] is not main_thread
        assert seen["path"] == Path(links)
        assert seen["kwargs"].get("explain") is True
        assert seen["kwargs"].get("include_hidden_dirs") is False
        # the totals table filled with the engine's own layout (16 rows)
        assert page.notes_totals_table.rowCount() == 16
        assert page.notes_totals_table.item(0, 0).text() == "Notes"
        assert page.notes_totals_table.item(0, 1).text() == "6"
        # the findings table carries the links vault's findings: the
        # two orphans and the one broken link
        assert page.notes_findings_table.rowCount() == 3
        broken = [(page.notes_findings_table.item(r, 0).text(),
                   page.notes_findings_table.item(r, 2).text(),
                   page.notes_findings_table.item(r, 3).text())
                  for r in range(page.notes_findings_table.rowCount())]
        assert ("index.md", "broken_link", "missing-one") in broken
        # the tags table: the five tags of the links vault
        assert page.notes_tags_table.rowCount() == 5
        assert page.notes_run_button.isEnabled()
    finally:
        page.shutdown_thread()


# ---------------------------------------------------------------------------
# NO-T09: the structure - the closed vocabularies are read from the
# engine module, never copied; the gui module imports the engine and
# the model layer; the .md lane is registered once.
# ---------------------------------------------------------------------------

def test_no_t09_no_copied_vocabularies():
    gui_text = (REPO_ROOT / "sieve_tray_gui.py").read_text(encoding="utf-8")
    model_text = (REPO_ROOT / "sieve_tray_notes.py").read_text(
        encoding="utf-8")
    i18n_text = (REPO_ROOT / "sieve_tray_i18n.py").read_text(
        encoding="utf-8")
    # the engine import chain
    assert "import sieve_notes" in gui_text
    assert "from sieve_tray_notes import" in gui_text
    assert "import sieve_notes" in model_text
    # the engine constants are referenced, not re-typed: every closed
    # word appears in the gui/module sources only through the engine
    # attribute - the word SETS never appear as data
    for word in (sieve_notes.FINDING_KINDS
                 + sieve_notes.LINK_STATES
                 + sieve_notes.LINK_TYPES
                 + sieve_notes.SKIP_REASONS
                 + sieve_notes.PLAN_STATES):
        assert '"%s"' % word not in gui_text, word
        assert '"%s"' % word not in model_text, word
    # the model layer reads the words from the engine module
    for attr in ("LINK_TYPES", "LINK_STATES", "SKIP_REASONS",
                 "PLAN_STATES"):
        assert "sieve_notes.%s" % attr in model_text, attr
    # the gui reads the finding kinds and the choices from the engine
    for attr in ("FINDING_KINDS", "GRAPH_VIEWS", "GRAPH_FORMATS",
                 "PLAN_ORDER_KEYS"):
        assert "sieve_notes.%s" % attr in gui_text, attr
    # the .md lane: registered once, in the notes def (no engine-side
    # constant exists - the table_diff ruling's shape)
    # 2.8.0: the editor page carries the same literal lane (the
    # engine has no extension constant; two occurrences total)
    # 2.11.0: the pack page joins with the same lane (three total)
    # 2.13.0: the export page joins with the same lane (four total)
    # 2.14.0: the attachments page joins with the same lane (five total)
    # 2.16.0: the slides page joins with the same lane (six total)
    assert gui_text.count('frozenset({".md"})') == 7
    # the i18n display strings are wording, not vocabulary data: the
    # words ride inside display keys (covered by NO-T02) and never as
    # a bare tuple literal
    for pair in ('"broken_link", "ambiguous_link"',
                 '"resolved", "broken"'):
        assert pair not in i18n_text


# ---------------------------------------------------------------------------
# NO-T10: the drop/navigation integration - a vault folder classifies
# to the notes page's input lane, the delivery fills the input, the
# はじめに card lists the page.
# ---------------------------------------------------------------------------

def test_no_t10_drop_and_navigation(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_i18n import tr
    from PySide6.QtWidgets import QGroupBox
    links = _write_vault(tmp_path / "links", LINKS_FILES)
    # the folder drop classifies to (notes, input, all)
    cands = [c for c in gui.drop_candidates([links]) if c[0] == "notes"]
    assert cands == [("notes", "input", "all")]
    # a .md file only opens the page (no delivery)
    cands_file = [c for c in gui.drop_candidates([Path(links) / "index.md"])
                  if c[0] == "notes"]
    assert cands_file == [("notes", "open", "all")]
    # the window delivers the folder into the page's input
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")))
    try:
        assert win._FOLDER_INPUT_FIELDS["notes"] == "notes_input_edit"
        win.open_drop_candidate("notes", "input", [links])
        assert win.pages.currentWidget() is win.notes_page
        # the input edits live on the PAGE widgets (the same resolution
        # open_drop_candidate itself uses - see its NV-T06 comment),
        # so the notes field is read through the registered page
        assert win.notes_page.notes_input_edit.text() == links
        # the open mode only opens (nothing is filled)
        win.notes_page.notes_input_edit.setText("")
        win.open_drop_candidate("notes", "open", [links])
        assert win.notes_page.notes_input_edit.text() == ""
        # the はじめに page: the notes card exists, its link targets
        # the page key (NV-T04's shape, five cards now)
        win._select_page("start")
        start = win.start_page
        cards = start.findChildren(QGroupBox)
        assert [c.title() for c in cards] == \
            [tr(win.lang, key) for key, _keys in gui.START_CARDS]
        notes_card = None
        for card, (title_key, keys_) in zip(cards, gui.START_CARDS):
            if title_key == "start_card_notes":
                notes_card = card
                assert keys_ == ("editor", "notes", "explore_notes",
                                 "pack", "reply_check", "export_site",
                                 "slides", "attachments", "scratch")
        assert notes_card is not None
        from PySide6.QtWidgets import QLabel
        texts = [r.text() for r in notes_card.findChildren(QLabel)]
        assert any('<a href="notes">' in t for t in texts), texts
    finally:
        win.close()


# ---------------------------------------------------------------------------
# NO-T11: the release pack - the floor line, the module list, the
# registry wording, the version surfaces.
# ---------------------------------------------------------------------------

def test_no_t11_release_pack():
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"sieve-notes>=0.49.0"' in pyproject
    assert '"sieve_tray_notes"' in pyproject
    assert '"sieve_tray_editor"' in pyproject
    assert '"sieve_tray_rename"' in pyproject
    # 2.13.0: the export and the conversion ride their own model
    # modules
    assert '"sieve_tray_convert"' in pyproject
    assert '"sieve_tray_export_site"' in pyproject
    # 2.16.0: the slides page rides its own model module
    assert '"sieve_tray_export_slides"' in pyproject
    # 2.14.0: the attachments page rides its own model module
    assert '"sieve_tray_attachments"' in pyproject
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "Sieve Tray 2.57.0" in registry
    assert "40 行（ページ 33 + 見出し 7）" in registry
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [2.10.0]" in changelog
    for name in ("README.md", "README.ja.md"):
        assert "# Sieve Tray v2.57.0" in \
            (REPO_ROOT / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# NO-T12: the request's T10 + T11, added by the 2026-12-03 correction
# after the first delivery missed them (the report's NO-T10/T11 carry
# other assignments and keep them): (a) the vault-immutability test -
# the whole observation pipeline leaves every vault file's hash
# unchanged; (b) the structural confirmation - the plan tab carries
# no execution operation: no menu anywhere on the page, exactly one
# button on the plan tab with the plan-view wording, and an engine
# surface of exactly the five observation functions, the editor's six
# (the 2.8.0 editor page) and the eight closed-constants (so no
# apply/execute call exists to reach).
# ---------------------------------------------------------------------------

PLAN_METHODS = ("_build_plan_tab", "run_plan", "_fill_plan")
ENGINE_CALLS = {"index_vault", "diagnose_vault", "graph_vault",
                "tags_vault", "plan_vault",
                # 2.56.0: the tasks tab's draw rides the lane's own
                # mermaid renderer (the schedule texts ride the engine's
                # own public functions, named beside the constants)
                "render_mermaid",
                # 2.8.0: the editor page touches the engine's own
                # editor surface from the same module (the pin missed
                # it; the 2.8.1 fix refreshes the set)
                "open_note", "save_note", "save_note_as",
                "create_note", "build_vault_index", "write_vault_files",
                # 2.11.0: the pack pages touch the pack lane from the
                # same module
                "pack_vault", "pack_verify", "paths_from_receipt",
                "reply_check", "list_templates", "load_template",
                # 2.12.0: the rename, the undo and the export ride the
                # editor page; the task counts join the observe lane
                # 2.13.0: the vault export and the conversion join the
                # editor page's surface (the export page rides the
                # same module too)
                "export_vault", "convert_text", "detect_dialect",
                "rename_vault", "undo_apply_log", "export_html",
                "tasks_vault",
                # 2.14.0: the attachments observation joins the
                # notes lane from the same module
                "attachments_vault",
                # 2.16.0: the slides page touches the slides lane from
                # the same module
                "export_slides",
                # 2.19.0: the export page's book lane touches the
                # engine's epub call from the same module
                "export_epub",
                # 2.50.0: the calendar tab hands the month call over
                # from the same module (the month choices scan rides
                # the pure layer's sieve_tray_calendar module)
                "calendar_month",
                # 2.52.0: the year display hands the engine's own year
                # call over from the same module
                "calendar_year"}
ENGINE_CONSTANTS = {"FINDING_KINDS", "LINK_STATES", "LINK_TYPES",
                    # 2.56.0: the tasks schedule's none words ride the
                    # two diagram families' own constants, and the
                    # schedule texts ride the engine's own public text
                    # functions (named on the module, called through
                    # the handler's own table)
                    "GANTT_ERROR_WORDS", "TIMELINE_ERROR_WORDS",
                    "tasks_gantt_text", "tasks_timeline_text",
                    "SKIP_REASONS", "PLAN_STATES", "PLAN_ORDER_KEYS",
                    "GRAPH_VIEWS", "GRAPH_FORMATS",
                    # 2.11.0: the pack pages read the pack choices
                    "PACK_DIRECTIONS", "PACK_GRANULARITIES",
                    # 2.12.0: the tasks table builds its columns from
                    # the engine's own kinds
                    "TASK_KINDS",
                    # 2.18.0: the diagnose checks ride one checkbox per
                    # engine word
                    "DIAGNOSE_CHECKS",
                    # 2.24.0: the save-encoding choice reads the
                    # engine's own words
                    "EDITOR_ENCODINGS",
                    # 2.47.0: the graph's narrowing items read the
                    # engine's own words (the color keys and the
                    # themes, the focus cap, the two error-word
                    # tables and the searches' words)
                    "GRAPH_COLOR_KEYS", "GRAPH_THEMES",
                    "GRAPH_FOCUS_DEPTH_MAX", "GRAPH_ERROR_WORDS",
                    "SEARCH_ERROR_WORDS",
                    # 2.50.0: the calendar tab builds its choices and
                    # its columns from the engine's own words (the
                    # week starts, the save formats, the error names)
                    "CALENDAR_WEEK_STARTS", "CALENDAR_FORMATS",
                    "CALENDAR_ERROR_WORDS",
                    # 2.52.0: the year display reads the year formats
                    # beside the month's
                    "CALENDAR_YEAR_FORMATS",
                    # 2.54.0: the tasks tab's kanban and flow texts
                    # read the text functions and name the engine's
                    # words through the two families' own tables
                    "tasks_kanban_text", "tasks_sankey_text",
                    "KANBAN_ERROR_WORDS", "SANKEY_ERROR_WORDS"}
MUTATORS = {"open", "remove", "unlink", "mkdir", "makedirs", "rmdir",
            "rmtree", "rename", "replace", "move", "copy", "copytree",
            "touch", "write_bytes", "write_text"}
MENU_NAMES = {"QMenu", "QMenuBar", "QAction", "QToolBar"}


def _vault_hashes(root: Path) -> dict:
    """The vault's fingerprint: sha256 per file, keyed by the
    vault-relative POSIX path."""
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = \
                hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _run_all_observations(vault: str) -> None:
    """The whole observation pipeline the page can run, against one
    vault: the worker's three jobs - observe (index + diagnose +
    tags), graph (every view x every format), plan (rules, order, and
    the engine's two error verdicts) - each with the hidden flag off
    and on, plus the explain join and the model-layer reshaping of
    every return value (the page's own steps).  Returns nothing: the
    caller compares the vault's hashes around this."""
    rules = "tag:plan => tagged\norphan => lonely\n"
    for flag in (False, True):
        index = sieve_notes.index_vault(vault, include_hidden_dirs=flag)
        diagnose = sieve_notes.diagnose_vault(vault,
                                              include_hidden_dirs=flag)
        tags = sieve_notes.tags_vault(vault, include_hidden_dirs=flag)
        explain = sieve_notes.index_vault(vault, explain=True,
                                          include_hidden_dirs=flag)
        sieve_tray_notes.notes_overview_totals_rows(index)
        sieve_tray_notes.notes_overview_note_rows(index)
        sieve_tray_notes.notes_findings_model(diagnose, explain)
        sieve_tray_notes.notes_tag_model(tags)
        for view in sieve_notes.GRAPH_VIEWS:
            for fmt in sieve_notes.GRAPH_FORMATS:
                graph = sieve_notes.graph_vault(vault, view=view,
                                                fmt=fmt,
                                                include_hidden_dirs=flag)
                sieve_tray_notes.notes_graph_output(graph)
        sieve_tray_notes.notes_plan_model(sieve_notes.plan_vault(
            vault, rules_text=rules, include_hidden_dirs=flag))
        sieve_tray_notes.notes_plan_model(sieve_notes.plan_vault(
            vault, order="name", include_hidden_dirs=flag))
        # both modes and neither mode: the engine's invalid_option,
        # reshaped by the model exactly as the page shows it
        sieve_tray_notes.notes_plan_model(sieve_notes.plan_vault(
            vault, rules_text=rules, order="name",
            include_hidden_dirs=flag))
        sieve_tray_notes.notes_plan_model(sieve_notes.plan_vault(
            vault, include_hidden_dirs=flag))


def test_no_t12_vault_hash_immutable_through_all_observations(tmp_path):
    """(a) the vault-immutability test: the hash of every file in the
    vault is the same before and after the whole observation pipeline,
    on both tray-local vaults; the graph save (the page's one disk
    write) writes outside the vault only."""
    for name, files in (("links", LINKS_FILES),
                        ("health", HEALTH_FILES)):
        root = tmp_path / name
        vault = _write_vault(root, files)
        before = _vault_hashes(root)
        assert len(before) == len(files), name
        _run_all_observations(vault)
        assert _vault_hashes(root) == before, name
        # the save writes the engine's output_text outside the vault
        graph = sieve_notes.graph_vault(vault, view="links", fmt="svg")
        out = sieve_tray_notes.notes_graph_output(graph)
        target = tmp_path / (name + ".svg")
        target.write_bytes(out["output_text"].encode("utf-8"))
        assert target.exists()
        assert _vault_hashes(root) == before, name


def test_no_t12_page_runs_leave_the_vault_unchanged(tmp_path, monkeypatch):
    """The same immutability through the real page: the observe, graph
    (+ the byte-for-byte save) and plan runs in both modes leave every
    vault byte identical."""
    _require_qt()
    import sieve_tray_gui as gui
    root = tmp_path / "links"
    links = _write_vault(root, LINKS_FILES)
    before = _vault_hashes(root)
    page = gui.NotesPage("en")
    try:
        page.notes_input_edit.setText(links)
        page.run_observe()
        # the pump is the one synchronization point (waiting on the
        # thread here would block the main loop and starve the queued
        # quit delivery, burning the whole timeout every run)
        assert _pump(lambda: page.notes_run_button.isEnabled())
        page.notes_view_combo.setCurrentText("links")
        page.notes_fmt_combo.setCurrentText("svg")
        page.run_graph()
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert page._notes_graph_output_text is not None
        out_file = tmp_path / "saved.svg"
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out_file), "")))
        page.save_graph()
        assert out_file.read_bytes() == \
            page._notes_graph_output_text.encode("utf-8")
        assert _vault_hashes(root) == before
        # the plan tab: an empty rules editor still goes to the engine
        # (its own verdict: a zero-rule plan, every note unmatched)
        page.notes_rules_edit.setPlainText("")
        page.run_plan()
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert page.notes_plan_totals_table.rowCount() == 5
        assert page.notes_plan_table.rowCount() == 0
        # the rules mode fills the four-state totals and the rows
        page.notes_rules_edit.setPlainText("tag:plan => tagged\n")
        page.run_plan()
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert page.notes_plan_totals_table.rowCount() == 5
        # one rule: only index.md carries the plan tag, so the engine's
        # plan is one row (the three rows belong to the two-rule helper
        # above, which adds orphan => lonely)
        assert page.notes_plan_table.rowCount() == 1
        # the order mode fills the ranked rows
        page.notes_order_radio.setChecked(True)
        page.run_plan()
        assert _pump(lambda: page.notes_run_button.isEnabled())
        assert page.notes_plan_order_table.rowCount() == 6
        # and the vault's hashes never moved
        assert _vault_hashes(root) == before
    finally:
        page.shutdown_thread()


def test_no_t12_plan_tab_has_no_execution_operations():
    """(b) the structural confirmation: the plan tab carries no
    execution operation.  No menu, action or toolbar anywhere on the
    Notes page; exactly one button on the plan tab, wired to the plan
    run, with the plan-view wording (no execution word); no
    filesystem-mutating call in the plan tab's methods; and the
    engine surface the tray touches is exactly the five observation
    functions plus the editor's six (the 2.8.0 editor page) and the
    eight closed-constants - there is no other engine call the page
    could reach (the hash test proves plan_vault itself writes
    nothing)."""
    import ast
    from sieve_tray_i18n import STRINGS
    gui_text = (REPO_ROOT / "sieve_tray_gui.py").read_text(encoding="utf-8")
    gui_tree = ast.parse(gui_text)
    model_tree = ast.parse((REPO_ROOT / "sieve_tray_notes.py")
                           .read_text(encoding="utf-8"))

    def sieve_refs(tree):
        calls, attrs = set(), set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and \
                    isinstance(node.value, ast.Name) and \
                    node.value.id == "sieve_notes":
                attrs.add(node.attr)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and \
                    isinstance(node.func, ast.Attribute) and \
                    isinstance(node.func.value, ast.Name) and \
                    node.func.value.id == "sieve_notes":
                calls.add(node.func.attr)
        return calls, attrs

    gui_calls, gui_attrs = sieve_refs(gui_tree)
    model_calls, model_attrs = sieve_refs(model_tree)
    # the engine calls: exactly the five observation functions
    assert gui_calls | model_calls == ENGINE_CALLS
    # everything the tray names on the engine module is one of those
    # five calls or the eight closed-constants - nothing else
    assert gui_attrs | model_attrs == ENGINE_CALLS | ENGINE_CONSTANTS

    # the NotesPage class: no menu, action or toolbar anywhere
    page_cls = next(n for n in gui_tree.body
                    if isinstance(n, ast.ClassDef)
                    and n.name == "NotesPage")
    names = {n.id for n in ast.walk(page_cls) if isinstance(n, ast.Name)}
    names |= {n.attr for n in ast.walk(page_cls)
              if isinstance(n, ast.Attribute)}
    assert not names & MENU_NAMES, names & MENU_NAMES

    # the plan tab's methods: no filesystem-mutating call at all
    methods = {n.name: n for n in page_cls.body
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name in PLAN_METHODS:
        called = set()
        for node in ast.walk(methods[name]):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
                elif isinstance(node.func, ast.Name):
                    called.add(node.func.id)
        assert not called & MUTATORS, (name, called & MUTATORS)

    # the plan tab's button inventory: exactly one button, wired to
    # the plan run, labelled with the plan-view wording (ja carries
    # no execution word; en is not Run/Execute)
    build_src = ast.get_source_segment(gui_text,
                                       methods["_build_plan_tab"])
    assert build_src.count("QPushButton(") == 1
    assert "self.notes_plan_run_button.clicked.connect(self.run_plan)" \
        in build_src
    ja = STRINGS["ja"]["notes_plan_run"]
    en = STRINGS["en"]["notes_plan_run"]
    assert ja == "計画を見る" and "実行" not in ja
    assert en == "Show plan" and en not in ("Run", "Execute")
    # the tab's placeholder carries no execution word either
    assert "実行" not in STRINGS["ja"]["notes_plan_empty"]
    assert "run" not in STRINGS["en"]["notes_plan_empty"].lower()
