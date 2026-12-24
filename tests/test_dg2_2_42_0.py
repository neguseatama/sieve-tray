"""The 2.42.0 diagrams: the chart fences and the mermaid shapes beyond
the flowcharts (the pie, the gantt, the ER and the state lanes) in the
preview, the export's chart-side counts, the four new insert fences
and the word coverage they need.

The measured values ride the engine 0.31.0's own functions on the
bundled shapes: the canvas sizes, the aria words the engine writes
into its own svg tag, the mixed note's one numbering across the kinds,
the export counts' word order and the insert bodies' cleanliness.  The
wheel test installs the built wheel into a fresh folder and answers
the same numbers through the installed modules.
"""
import base64
import json
import os
import re
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_tray_diagrams as diagrams_model  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_export_epub as epub_model  # noqa: E402
import sieve_tray_export_site as site_model  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
JA_DIR = REPO_ROOT / "manual" / "ja"
EN_DIR = REPO_ROOT / "manual" / "en"

# the request's own shapes (the engine 0.31.0's measured values ride
# each body; the sizes are the canvas the engine's own svg tag names)
BAR = "type: bar\nlabels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n"
LINE = "type: line\ntitle: 件数\nlabels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n"
CHART_PIE = "type: pie\nlabels: [a, b, c]\nvalues: [1, 2, 3]\n"
MERMAID_PIE = 'pie\n  title X\n  "a" : 1\n  "b" : 2\n  "c" : 3\n'
GANTT = ("gantt\n  title 計画\n  dateFormat YYYY-MM-DD\n"
         "  section 準備\n"
         "  Plan :a1, 2026-01-05, 5d\n"
         "  Code :after a1, 7d\n"
         "  Test :a2, 2026-01-12, 5d\n"
         "  Ship :after a2, 7d\n")
ER = ("erDiagram\n  CUSTOMER {\n    string display_name\n"
      "    string name\n  }\n  ORDER {\n    int order_number\n"
      "    date day\n  }\n  CUSTOMER ||--o{ ORDER : places\n")
STATE = ("stateDiagram-v2\n  [*] --> Running\n"
         "  Running --> Done : 完了\n"
         "  Done --> [*]\n")

# the mixed note: the chart, the state and the flowchart fences ride
# one numbering in the note's own order (the measured starts)
MIXED = ("# T\n"
         "\n"
         "```chart\n"
         "type: bar\n"
         "labels: [1月, 2月, 3月]\n"
         "values: [12, 18, 9]\n"
         "```\n"
         "\n"
         "```mermaid\n"
         "stateDiagram-v2\n"
         "  [*] --> Draft\n"
         "  Draft --> Done : 完了\n"
         "  Done --> [*]\n"
         "```\n"
         "\n"
         "```mermaid\n"
         "flowchart LR\n"
         "  A --> B\n"
         "```\n")

EXPECT = {
    "bar": ((208.0, 236.0), "棒グラフ"),
    "line": ((208.0, 256.0), "折れ線グラフ 件数"),
    "chart_pie": ((288.0, 176.0), "円グラフ"),
    "mermaid_pie": ((288.0, 196.0), "円グラフ X"),
    "gantt": ((368.0, 184.0), "ガントチャート 計画"),
    "er": ((456.0, 88.0), "ER図"),
    "state": ((104.0, 356.0), "ノード 4、線 3 の図"),
}


def _svg_attrs(svg):
    tag = re.search(r"<svg[^>]*>", svg).group(0)
    width = re.search(r'width="([0-9.]+)"', tag).group(1)
    height = re.search(r'height="([0-9.]+)"', tag).group(1)
    return float(width), float(height)


# ---------------------------------------------------------------------------
# the engine lane: the request's chapter 5 values on the real functions
# ---------------------------------------------------------------------------

def test_dg2_t01_the_engine_lanes_reproduce():
    state = sieve_notes.render_mermaid(
        "stateDiagram-v2\n  [*] --> Draft\n  Draft --> Done : 完了\n"
        "  Done --> [*]\n", "ja")
    assert state["errors"] == [] and state["notices"] == []
    assert state["nodes"] == 4 and state["edges"] == 3
    assert _svg_attrs(state["svg"]) == (88.0, 356.0)
    assert "ノード 4、線 3 の図" in state["svg"]

    gantt = sieve_notes.render_mermaid(
        "gantt\n  title 計画\n  dateFormat YYYY-MM-DD\n  section 準備\n"
        "  設計 :a1, 2026-01-05, 5d\n  実装 :after a1, 7d\n", "ja")
    assert gantt["errors"] == [] and gantt["notices"] == []
    assert gantt["tasks"] == 2 and gantt["sections"] == 1
    assert _svg_attrs(gantt["svg"]) == (252.0, 128.0)
    assert "ガントチャート 計画" in gantt["svg"]

    er = sieve_notes.render_mermaid(
        "erDiagram\n  CUSTOMER ||--o{ ORDER : places\n", "ja")
    assert er["errors"] == [] and er["notices"] == []
    assert er["entities"] == 2 and er["relations"] == 1
    assert _svg_attrs(er["svg"]) == (256.0, 48.0)
    assert "ER図" in er["svg"]

    pie = sieve_notes.render_mermaid(MERMAID_PIE, "ja")
    assert pie["errors"] == []
    assert pie["points"] == 3 and pie["series"] == 1
    assert "円グラフ X" in pie["svg"]

    chart = sieve_notes.render_chart(BAR, "ja")
    assert chart["errors"] == [] and chart["notices"] == []
    assert chart["points"] == 3 and chart["series"] == 1
    assert _svg_attrs(chart["svg"]) == (208.0, 236.0)
    assert "棒グラフ" in chart["svg"]

    # the notice and the error words of the new lanes
    keyed = sieve_notes.render_chart(
        "type: bar\nlabels: [a, b, c]\nvalues: [1, 2, 3]\n"
        "colour: red\n", "ja")
    assert keyed["svg"] is not None
    assert keyed["notices"] == [{"kind": "unsupported_key", "line": 4}]
    bad_chart = sieve_notes.render_chart(
        "type: bar\nlabels: [a, b]\nvalues: [1]\n", "ja")
    assert bad_chart["svg"] is None
    assert bad_chart["errors"] == [{"word": "length_mismatch", "line": 3}]
    bad_gantt = sieve_notes.render_mermaid(
        "gantt\n  dateFormat YYYY-MM-DD\n  設計 :a1, 2026-01-05, 5d\n"
        "  実装 :after a1, 99q\n", "ja")
    assert bad_gantt["svg"] is None
    assert bad_gantt["errors"][0]["word"] == "bad_duration"
    bad_er = sieve_notes.render_mermaid(
        "erDiagram\n  CUSTOMER ||--x ORDER : places\n", "ja")
    assert bad_er["svg"] is None
    assert bad_er["errors"][0]["word"] == "bad_relation"
    bad_state = sieve_notes.render_mermaid("stateDiagram-v2\n  [*] -->\n",
                                           "ja")
    assert bad_state["svg"] is None
    assert bad_state["errors"][0]["word"] == "bad_edge"


def test_dg2_t02_the_block_finders_share_one_numbering():
    blocks = diagrams_model.diagram_blocks(MIXED)
    assert [(b["kind"], b["start"], b["index"]) for b in blocks] == \
        [("chart", 3, 1), ("mermaid", 9, 2), ("mermaid", 16, 3)]
    # a note without chart fences keeps the mermaid numbering alone
    only = diagrams_model.diagram_blocks(
        "# T\n\n```mermaid\nflowchart LR\n  A --> B\n```\n")
    assert [(b["kind"], b["start"], b["index"]) for b in only] == \
        [("mermaid", 3, 1)]
    # the note without any fence carries none
    assert diagrams_model.diagram_blocks("# P\n\nただの段落。\n") == []


# ---------------------------------------------------------------------------
# the preview's pure layer: the sizes, the alts, the one numbering
# ---------------------------------------------------------------------------

def test_dg2_t03_the_preview_draws_the_new_shapes():
    for name, body, kind in (("bar", BAR, "chart"), ("line", LINE, "chart"),
                             ("chart_pie", CHART_PIE, "chart"),
                             ("mermaid_pie", MERMAID_PIE, "mermaid"),
                             ("gantt", GANTT, "mermaid"),
                             ("er", ER, "mermaid"),
                             ("state", STATE, "mermaid")):
        block = {"start": 3, "body": body, "kind": kind}
        html, record, svg = diagrams_model.preview_figure(1, block, "ja")
        expect_size, expect_alt = EXPECT[name]
        assert (record["width"], record["height"]) == expect_size, name
        assert re.search(r'alt="([^"]*)"', html).group(1) == expect_alt, \
            name
        assert record["state"] == "drawn"
        assert svg and "currentColor" not in svg


def test_dg2_t04_the_crash_shapes_ride_the_figure():
    # the 2.41.0 regression: the gantt, the ER and the pie results carry
    # no nodes/edges pair - the figure reads the engine's own aria word
    # off the svg instead of the flowchart-only fields
    for name, body in (("gantt", GANTT), ("er", ER),
                       ("mermaid_pie", MERMAID_PIE)):
        block = {"start": 1, "body": body, "kind": "mermaid"}
        html, record, svg = diagrams_model.preview_figure(1, block, "ja")
        assert record["state"] == "drawn", name
        assert record["name"] == "preview-diagram-1"
        assert html and svg


def test_dg2_t05_the_mixed_note_numbers_the_kinds_together():
    out = editor.render_preview(MIXED, [], lang="ja", scale=1.0)
    records = out["diagrams"]
    assert [(r["index"], r["start"], r["name"], r["state"])
            for r in records] == [
        (1, 3, "preview-diagram-1", "drawn"),
        (2, 9, "preview-diagram-2", "drawn"),
        (3, 16, "preview-diagram-3", "drawn")]
    html = out["html"]
    for n in (1, 2, 3):
        assert 'src="preview-diagram-%d"' % n in html
    # the engine's own aria words ride the alts (the chart's kind word,
    # the state's node count word, the flowchart's own word)
    assert 'alt="棒グラフ"' in html
    assert 'alt="ノード 4、線 3 の図"' in html
    assert 'alt="ノード 2、線 1 の図"' in html
    # the save lines ride every figure
    assert html.count("preview-list/save?index=") == 3
    # the same arguments produce the same bytes
    again = editor.render_preview(MIXED, [], lang="ja", scale=1.0)
    assert again["html"] == out["html"]
    # a note without chart fences keeps the 2.41.0 numbering
    only_mermaid = ("# T\n\n```mermaid\nflowchart LR\n  A --> B\n```\n\n"
                    "```mermaid\nflowchart LR\n  C --> D\n```\n")
    out2 = editor.render_preview(only_mermaid, [], lang="ja")
    assert [(r["index"], r["start"]) for r in out2["diagrams"]] == \
        [(1, 3), (2, 8)]


def test_dg2_t06_the_refused_chart_keeps_the_code_form():
    out = editor.render_preview(
        "# B\n\n```chart\ntype: bar\nlabels: [a, b]\nvalues: [1]\n```\n",
        [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "failed"
    assert record["word"] == "length_mismatch" and record["line"] == 6
    html = out["html"]
    assert '<pre class="preview-code">' in html
    assert "この図は描けません：" in html
    assert "ラベルと値の数が合っていません" in html
    assert "（6 行目）" in html
    assert out["images"] == {}


def test_dg2_t07_the_chart_notice_rides_the_quiet_row():
    out = editor.render_preview(
        "# N\n\n```chart\ntype: bar\nlabels: [a, b, c]\n"
        "values: [1, 2, 3]\ncolour: red\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "drawn"
    assert record["notices"] == [{"kind": "unsupported_key", "line": 7}]
    html = out["html"]
    # the engine's own quiet word, the distinct lines' count
    assert "1 行は描いていません" in html
    assert 'href="sieve-viewer://note-view/preview-list/diagrams?index=1"' \
        in html
    rows = diagrams_model.note_rows(record, "ja")
    assert rows == [("対応していないキーは使っていません", 7)]


def test_dg2_t08_the_dark_theme_passes_the_color_through():
    dark = editor.render_preview(MIXED, [], lang="en",
                                 theme=sieve_notes.EXPORT_THEMES[1])
    for record in dark["diagrams"]:
        svg = dark["images"][record["name"]]
        assert editor.PREVIEW_TEXT_COLORS["dark"] in svg
        assert "currentColor" not in svg
    # the english screen carries the english words
    en = editor.render_preview(
        "# T\n\n```chart\ntype: bar\nlabels: [a, b, c]\n"
        "values: [1, 2, 3]\n```\n\n```mermaid\nstateDiagram-v2\n"
        "  [*] --> Draft\n  Draft --> Done : finish\n"
        "  Done --> [*]\n```\n", [], lang="en")
    assert 'alt="bar chart"' in en["html"]
    assert 'alt="diagram with 4 nodes and 3 edges"' in en["html"]


def test_dg2_t09_the_scale_rides_the_canvas():
    out = editor.render_preview(
        "# T\n\n```chart\ntype: bar\nlabels: [1月, 2月, 3月]\n"
        "values: [12, 18, 9]\n```\n", [], lang="ja", scale=2.0)
    assert (out["diagrams"][0]["width"],
            out["diagrams"][0]["height"]) == (416, 472)


# ---------------------------------------------------------------------------
# the naming tables: every word the four error tuples and the four
# notice tuples carry names itself, both languages
# ---------------------------------------------------------------------------

def test_dg2_t10_every_engine_word_carries_its_name():
    tuples = (sieve_notes.MERMAID_ERROR_WORDS,
              sieve_notes.GANTT_ERROR_WORDS,
              sieve_notes.ER_ERROR_WORDS,
              sieve_notes.CHART_ERROR_WORDS)
    for words in tuples:
        for word in words:
            for lang in ("ja", "en"):
                name = tr(lang, "diagram_error_" + word)
                assert name and name != "diagram_error_" + word, \
                    (word, lang)
    for words in (sieve_notes.MERMAID_NOTICE_WORDS,
                  sieve_notes.GANTT_NOTICE_WORDS,
                  sieve_notes.ER_NOTICE_WORDS,
                  sieve_notes.CHART_NOTICE_WORDS):
        for kind in words:
            for lang in ("ja", "en"):
                name = tr(lang, "diagram_notice_" + kind)
                assert name and name != "diagram_notice_" + kind, \
                    (kind, lang)
    # the refused note line names the word through the same table
    name = diagrams_model.error_name("ja", "length_mismatch")
    assert name == "ラベルと値の数が合っていません"
    name = diagrams_model.notice_name("ja", "unsupported_key")
    assert name == "対応していないキーは使っていません"


# ---------------------------------------------------------------------------
# the export's counts: the chart lane joins the mermaid lane
# ---------------------------------------------------------------------------

def _tmp():
    import tempfile
    return Path(tempfile.mkdtemp())


def _diagram_vault(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_bytes(
        ("# A\n\n```mermaid\nflowchart TD\nA -->\n```\n\n"
         "[[b]] へのリンク。\n").encode("utf-8"))
    (root / "b.md").write_bytes(
        ("# B\n\n```chart\ntype: bar\nlabels: [1月, 2月, 3月]\n"
         "values: [12, 18, 9]\n```\n\n"
         "本文です。\n").encode("utf-8"))
    (root / "c.md").write_bytes(
        ("# C\n\n```mermaid\ngantt\n  設計 :a1, 2026-01-05, 5d\n"
         "  実装 :after a1, 99q\n```\n\n本文です。\n").encode("utf-8"))
    return root


def test_dg2_t11_the_counts_carry_both_lanes():
    vault = _diagram_vault(_tmp())
    out = _tmp()
    result = sieve_notes.export_vault(str(vault), str(out), diagrams=True)
    covered = diagrams_model.covered_note_rels(str(vault), result)
    assert covered == {"a.md", "b.md", "c.md"}
    counts = diagrams_model.diagram_export_counts(str(vault), covered)
    assert counts == {"bad_edge": 1, "bad_duration": 1}
    # the rows read the mermaid words first, then the gantt, the ER
    # and the chart words - the same word never lists twice
    rows = diagrams_model.diagram_rows(counts)
    assert rows == [
        ("diagram_failed", 2),
        ("diagram_error_bad_edge", 1),
        ("diagram_error_bad_duration", 1)]
    # the chart word rides the same table when the vault carries one
    counts = diagrams_model.diagram_export_counts(
        str(_chart_vault(_tmp())), {"b.md"})
    assert counts == {}
    rows = diagrams_model.diagram_rows({"length_mismatch": 1,
                                        "bad_edge": 1})
    assert rows == [
        ("diagram_failed", 2),
        ("diagram_error_bad_edge", 1),
        ("diagram_error_length_mismatch", 1)]
    # a word two tuples carry names once
    rows = diagrams_model.diagram_rows({"missing_header": 2})
    assert rows == [("diagram_failed", 2),
                    ("diagram_error_missing_header", 2)]
    # the site and the book models append the rows when the return
    # carries them
    site = site_model.result_rows({"pages": 1, "files": [],
                                   "diagram_counts":
                                       {"length_mismatch": 1}})
    assert ("diagram_error_length_mismatch", 1) in site
    book = epub_model.result_rows({"chapters": 1,
                                   "diagram_counts":
                                       {"bad_duration": 2}})
    assert ("diagram_error_bad_duration", 2) in book


def test_dg2_t12_the_off_choice_keeps_the_previous_bytes():
    vault = _diagram_vault(_tmp())
    plain_out = _tmp()
    plain = sieve_notes.export_vault(str(vault), str(plain_out))
    off_out = _tmp()
    off = sieve_notes.export_vault(str(vault), str(off_out), diagrams=False)
    assert plain["manifest_sha256"] == off["manifest_sha256"]
    on_out = _tmp()
    on = sieve_notes.export_vault(str(vault), str(on_out), diagrams=True)
    assert on["manifest_sha256"] != plain["manifest_sha256"]
    page = (on_out / "b.html").read_text(encoding="utf-8")
    assert '<figure class="diagram">' in page
    assert "棒グラフ" in page
    # the failed fences keep the code form (the a and the c notes)
    page_a = (on_out / "a.html").read_text(encoding="utf-8")
    assert '<figure class="diagram">' not in page_a
    plain_page = (plain_out / "b.html").read_text(encoding="utf-8")
    assert '<figure class="diagram">' not in plain_page
    # the same input builds the same bytes
    on_out2 = _tmp()
    on2 = sieve_notes.export_vault(str(vault), str(on_out2), diagrams=True)
    assert on2["manifest_sha256"] == on["manifest_sha256"]


# ---------------------------------------------------------------------------
# the insert templates: the bodies, the languages, the cleanliness
# ---------------------------------------------------------------------------

def test_dg2_t13_the_insert_bodies():
    assert editor.diagram_insert_body("state", "ja") == (
        "```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
        "  Draft --> Done : 完了\n  Done --> [*]\n```")
    assert editor.diagram_insert_body("state", "en") == (
        "```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
        "  Draft --> Done : finish\n  Done --> [*]\n```")
    assert editor.diagram_insert_body("chart", "ja") == (
        "```chart\ntype: bar\ntitle: 件数\n"
        "labels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n```")
    assert editor.diagram_insert_body("chart", "en") == (
        "```chart\ntype: bar\ntitle: Count\n"
        "labels: [Jan, Feb, Mar]\nvalues: [12, 18, 9]\n```")
    assert editor.diagram_insert_body("gantt", "ja") == (
        "```mermaid\ngantt\n  title 計画\n  dateFormat YYYY-MM-DD\n"
        "  section 準備\n  設計 :a1, 2026-01-05, 5d\n"
        "  実装 :after a1, 7d\n```")
    assert editor.diagram_insert_body("gantt", "en") == (
        "```mermaid\ngantt\n  title Plan\n  dateFormat YYYY-MM-DD\n"
        "  section Prepare\n  Design :a1, 2026-01-05, 5d\n"
        "  Build :after a1, 7d\n```")
    assert editor.diagram_insert_body("er", "ja") == \
        editor.diagram_insert_body("er", "en") == (
            "```mermaid\nerDiagram\n"
            "  CUSTOMER ||--o{ ORDER : places\n```")
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "ja")
    # the bodies draw clean (the engine's own verdict, both languages)
    for key, body in (("state", editor.diagram_insert_body("state", "ja")),
                      ("chart", editor.diagram_insert_body("chart", "en")),
                      ("gantt", editor.diagram_insert_body("gantt", "en")),
                      ("er", editor.diagram_insert_body("er", "ja"))):
        fenced = body.split("\n", 1)[1].rsplit("\n```", 1)[0]
        render = sieve_notes.render_chart if key == "chart" \
            else sieve_notes.render_mermaid
        result = render(fenced, "en" if key != "er" else "ja")
        assert result["errors"] == [] and result["notices"] == [], key
    # the flowchart fence keeps the 2.41.0 shape
    assert editor.diagram_insert_text("開始", "終了") == (
        "```mermaid\nflowchart LR\n  開始 --> 終了\n```")


# ---------------------------------------------------------------------------
# the registration: the chapter, the cards, the questions
# ---------------------------------------------------------------------------

def test_dg2_t14_the_chapter_carries_the_new_kinds():
    ja = {c["chapter_id"]: c for c in manual.load_chapters(JA_DIR)}
    en = {c["chapter_id"]: c for c in manual.load_chapters(EN_DIR)}
    for chapters in (ja, en):
        chapter = chapters["diagrams_math"]
        assert chapter["page"] == ""
        assert chapter["order"] == 36
    assert ja["diagrams_math"]["title"] == "図と数式"
    assert en["diagrams_math"]["title"] == "Diagrams and math"
    # the chapter names the new kinds (the questions reach it)
    ja_text = (JA_DIR / "diagrams_math.md").read_text(encoding="utf-8")
    en_text = (EN_DIR / "diagrams_math.md").read_text(encoding="utf-8")
    for word in ("グラフ", "ガントチャート", "ER図", "状態遷移図"):
        assert word in ja_text, word
    for word in ("chart", "Gantt", "ER", "state"):
        assert word in en_text, word
    intents = {i["id"]: i for i in help_mod.HELP_INTENTS}
    assert intents["draw_diagram"]["page"] == "editor"
    assert intents["draw_diagram"]["ja"] == "図を描きたい"
    assert intents["draw_diagram"]["en"] == "Draw a diagram"
    assert "diagrams_math" not in manual.PAGE_KEYS


def test_dg2_t15_the_questions_reach_the_chapter_first():
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    for query, chapters, locale in (
            ("グラフ", ja, "ja"), ("ガントチャート", ja, "ja"),
            ("ER図", ja, "ja"), ("状態遷移図", ja, "ja"),
            ("Gantt chart", en, "en"), ("ER diagram", en, "en"),
            ("state diagram", en, "en"), ("bar chart", en, "en")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["chapter_id"] == "diagrams_math", (query,
                                                             answers[0])
    again = help_mod.help_answers("ガントチャート", ja, "ja")
    assert again == help_mod.help_answers("ガントチャート", ja, "ja")


# ---------------------------------------------------------------------------
# the screen: the insert menu's four fences, the chart figure's pane
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="ja"):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                          lang=lang)


def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance()


def _chart_vault(root):
    root.mkdir(parents=True, exist_ok=True)
    (root / "b.md").write_bytes(
        ("# B\n\n```chart\ntype: bar\nlabels: [1月, 2月, 3月]\n"
         "values: [12, 18, 9]\n```\n\n本文です。\n").encode("utf-8"))
    return root


def test_dg2_t16_the_insert_menu_places_the_fences_in_one_undo(tmp_path):
    pytest.importorskip("PySide6")
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    win = _window(tmp_path, lang="ja")
    try:
        win.show()
        win._select_page("editor")
        page = win.editor_page
        page._set_vault(_chart_vault(tmp_path / "vault"))
        page.open_note_relpath("b.md")
        widget = page._current_editor()
        widget.setPlainText("前\n")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        page._act_insert_state.trigger()
        assert widget.toPlainText() == (
            "前\n```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
            "  Draft --> Done : 完了\n  Done --> [*]\n```")
        widget.undo()
        assert widget.toPlainText() == "前\n"
        widget.redo()
        assert "stateDiagram-v2" in widget.toPlainText()
        widget.undo()
        page._act_insert_chart.trigger()
        assert widget.toPlainText() == (
            "前\n```chart\ntype: bar\ntitle: 件数\n"
            "labels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n```")
        widget.undo()
        page._act_insert_gantt.trigger()
        assert "gantt" in widget.toPlainText() \
            and "ガントチャート" not in widget.toPlainText()
        widget.undo()
        page._act_insert_er.trigger()
        assert widget.toPlainText() == (
            "前\n```mermaid\nerDiagram\n"
            "  CUSTOMER ||--o{ ORDER : places\n```")
        widget.undo()
    finally:
        page.shutdown_thread()
        win.close()
    # the english screen carries its own bodies
    win2 = _window(tmp_path, lang="en")
    try:
        win2.show()
        win2._select_page("editor")
        page2 = win2.editor_page
        page2._set_vault(_chart_vault(tmp_path / "vault"))
        page2.open_note_relpath("b.md")
        widget2 = page2._current_editor()
        widget2.clear()
        page2._act_insert_chart.trigger()
        assert widget2.toPlainText() == (
            "```chart\ntype: bar\ntitle: Count\n"
            "labels: [Jan, Feb, Mar]\nvalues: [12, 18, 9]\n```")
        widget2.undo()
        assert widget2.toPlainText() == ""
    finally:
        page2.shutdown_thread()
        win2.close()


def test_dg2_t17_the_chart_figure_rides_the_pane(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("editor")
        page = win.editor_page
        page._set_vault(_chart_vault(tmp_path / "vault"))
        page.open_note_relpath("b.md")
        assert _pump(lambda: page._index is not None, limit=2000)
        page._act_preview_side.trigger()
        assert _pump(lambda: len(page.preview_pane._diagrams) == 1,
                     limit=12000), \
            "the first preview render never landed: diagrams=%r" \
            % (page.preview_pane._diagrams,)
        record = page.preview_pane._diagrams[0]
        assert record["state"] == "drawn"
        # the save writes the chart's svg outside every vault
        svg = page.preview_pane.diagram_svg(1)
        import sieve_tray_gui as gui
        place = tmp_path / "figure.svg"
        assert gui._write_svg_file(str(place), svg)
        assert place.read_text(encoding="utf-8") == svg
    finally:
        page.shutdown_thread()
        win.close()


def test_dg2_t18_the_notes_page_runs_the_chart_check(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click, _require_qt
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("notes")
        page = win.notes_page
        assert "chart" in sieve_notes.DIAGNOSE_CHECKS
        assert set(page._notes_check_cbs) == set(sieve_notes.DIAGNOSE_CHECKS)
        page._notes_check_cbs["chart"].setChecked(True)
        page._notes_check_cbs["mermaid"].setChecked(True)
        vault = _diagram_vault(tmp_path / "vault")
        (vault / "d.md").write_bytes(
            ("# D\n\n```chart\ntype: bar\nlabels: [a, b]\n"
             "values: [1]\n```\n\n本文です。\n").encode("utf-8"))
        page.notes_input_edit.setText(str(vault))
        _click(QApplication_instance(), page.notes_run_button)
        assert _pump(lambda: page.notes_findings_table.rowCount() > 0)
        counts = {}
        table = page.notes_counts_table
        for r in range(table.rowCount()):
            counts[table.item(r, 0).text()] = table.item(r, 1).text()
        assert counts[tr("ja", "notes_kind_chart_syntax_error")] == "1"
        assert counts[tr("ja", "notes_kind_mermaid_syntax_error")] == "2"
        # the findings rows carry the note, the line and the kind word
        # only - no chart body and no diagram code
        raw = "\n".join(
            page.notes_findings_table.item(r, c).text() or ""
            for r in range(page.notes_findings_table.rowCount())
            for c in range(page.notes_findings_table.columnCount()))
        assert "labels: [a, b]" not in raw
        assert "99q" not in raw
        assert "length_mismatch" in raw
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the module, the chapters, the installed answers
# ---------------------------------------------------------------------------

_DG2_WHEEL_SCRIPT = r"""
import json, re, sys
sys.path.insert(0, ".")
import sieve_notes
import sieve_tray_editor as editor
out = {}
out["notes_version"] = sieve_notes.__version__
preview = editor.render_preview(
    "# T\n\n```chart\ntype: bar\nlabels: [1月, 2月, 3月]\n"
    "values: [12, 18, 9]\n```\n\n```mermaid\nstateDiagram-v2\n"
    "  [*] --> Draft\n  Draft --> Done : 完了\n  Done --> [*]\n```\n",
    [], lang="ja", scale=1.0)
out["records"] = [(r["start"], r["state"]) for r in preview["diagrams"]]
out["bar_alt"] = 'alt="棒グラフ"' in preview["html"]
out["state_alt"] = 'alt="ノード 4、線 3 の図"' in preview["html"]
out["inserts"] = {k: editor.diagram_insert_body(k, "ja")
                  for k in ("state", "chart", "gantt", "er")}
out["chart_en_insert"] = editor.diagram_insert_body("chart", "en")
out["gantt_aria"] = "ガントチャート 計画" in sieve_notes.render_mermaid(
    "gantt\n  title 計画\n  dateFormat YYYY-MM-DD\n  section 準備\n"
    "  設計 :a1, 2026-01-05, 5d\n  実装 :after a1, 7d\n", "ja")["svg"]
print(json.dumps(out, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def dg2_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("dg2-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("dg2-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_dg2_t19_the_wheel_carries_the_module_and_the_floor(dg2_wheel_path):
    with zipfile.ZipFile(dg2_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_diagrams.py" in names
    assert "sieve_tray_editor.py" in names
    assert "manual/ja/diagrams_math.md" in names
    assert "manual/en/diagrams_math.md" in names
    # the metadata carries the raised floor
    with zipfile.ZipFile(dg2_wheel_path) as z:
        meta = next(n for n in z.namelist()
                    if n.endswith("METADATA"))
        text = z.read(meta).decode("utf-8")
    assert "sieve-notes>=0.33.0" in text


def test_dg2_t20_the_installed_wheel_answers_the_values(tmp_path,
        dg2_wheel_path):
    venv_dir = tmp_path / "dg2-venv"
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
         "--quiet", "sieve-notes==0.33.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.7.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(dg2_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _DG2_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["notes_version"] == "0.33.0"
    assert out["records"] == [[3, "drawn"], [9, "drawn"]]
    assert out["bar_alt"] is True
    assert out["state_alt"] is True
    assert out["inserts"]["state"] == (
        "```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
        "  Draft --> Done : 完了\n  Done --> [*]\n```")
    assert out["inserts"]["chart"] == (
        "```chart\ntype: bar\ntitle: 件数\n"
        "labels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n```")
    assert "CUSTOMER ||--o{ ORDER" in out["inserts"]["er"]
    assert "Jan, Feb, Mar" in out["chart_en_insert"]
    assert out["gantt_aria"] is True
