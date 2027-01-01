"""The 2.49.0 journey and quadrant lanes: the words' names, the two
insert fences and the watch that keeps the vocabulary complete.

The tests ride the installed engine's own values (the published 0.39.0
wheel, measured): the six new error words carry their names in both
languages with the axis name reading the line's shape and not its
presence, the vocabulary constants the engine publishes are enumerated
off the engine itself and every word they carry answers a screen name
in both languages, the check falls when one name leaves or when a
family the table does not classify appears, the calendar tool words
the engine 0.40.0 adds carry their names when the installed engine
publishes them (the firing conditions measured on the tool itself),
the two insert fences
measure clean with the design counts in both languages, the insert
menu's uncovered lanes stay the two named exceptions, and the refused
mermaid type words keep refusing.  The wheel answers the same values
in a fresh folder against the pinned engine 0.39.0.  No test reads a
clock.
"""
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
import sieve_tray_diagrams as diagrams_model  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_i18n  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the words' names: the six words the 0.39.0 engine adds, both
# languages, with the meaning each name carries
# ---------------------------------------------------------------------------

def test_jq_t01_the_six_words_carry_their_names():
    names = {
        "journey_none": ("ジャーニーの課題が 1 つもありません",
                         "The journey carries no task"),
        "bad_score": ("課題の点数が正しくありません",
                      "A task's score is not right"),
        "chart_none": ("点が 1 つもありません",
                       "The chart carries no point"),
        # the axis name reads the line's shape, not the line's
        # presence (a later engine stops reading an omitted axis as an
        # error, so the name must not say the axis is missing)
        "bad_axis": ("軸の行の形が読めません",
                     "The axis line's shape does not read"),
        "bad_point": ("点の行の書き方が正しくありません",
                      "A point line's spelling is not right"),
        "point_out_of_range": ("点の位置が範囲の外です",
                               "A point is outside the chart's range"),
    }
    for word, (ja, en) in names.items():
        assert tr("ja", "diagram_error_" + word) == ja, word
        assert tr("en", "diagram_error_" + word) == en, word
        # the refused note line and the export's rows read the same
        # table
        assert diagrams_model.error_name("ja", word) == ja, word
        assert diagrams_model.error_name("en", word) == en, word
    # the shared notice word the two lanes ride keeps its name
    for lang in ("ja", "en"):
        name = diagrams_model.notice_name(lang, "unsupported_syntax")
        assert name and name != "diagram_notice_unsupported_syntax"
    # the engine's own tuples carry exactly the words named above (the
    # shared words ride the lanes they always rode)
    assert sieve_notes.JOURNEY_ERROR_WORDS == (
        "missing_header", "unsupported_diagram_type", "journey_none",
        "bad_task", "bad_score", "too_large")
    assert sieve_notes.QUADRANT_ERROR_WORDS == (
        "missing_header", "unsupported_diagram_type", "chart_none",
        "bad_axis", "bad_point", "point_out_of_range", "too_large")
    assert sieve_notes.JOURNEY_NOTICE_WORDS \
        == sieve_notes.QUADRANT_NOTICE_WORDS == ("unsupported_syntax",)


# ---------------------------------------------------------------------------
# the watch: the vocabulary constants enumerated off the engine alone,
# every word they carry named in both languages
# ---------------------------------------------------------------------------

# the name prefixes the lanes read: the diagram renderer's families
# share the diagram_error_/diagram_notice_ table, the other lanes name
# their words through their own prefix (the pack lane's
# pack_error_no_sections, the view lane's view_error_bad_where and
# friends).  2.49.0: the calendar tool joins them - the engine 0.40.0
# adds the monthly calendar of the dated notes, the tray carries no
# calendar lane yet, and the family's words still carry their names
# through the tool lanes' own prefix
LANE_PREFIXES = {
    "MERMAID": "diagram", "GANTT": "diagram", "ER": "diagram",
    "CHART": "diagram", "SEQUENCE": "diagram", "MINDMAP": "diagram",
    "TIMELINE": "diagram", "CANVAS": "diagram", "CLASS": "diagram",
    "JOURNEY": "diagram", "QUADRANT": "diagram", "GIT": "diagram",
    "GRAPH": "notes_graph", "PACK": "pack", "RENAME": "rename",
    "SEARCH": "search", "VIEW": "view", "EXPORT_HTML": "export",
    "EXPORT_SITE": "export_site", "EXPORT_EPUB": "export_epub",
    "EXPORT_SLIDES": "slides",
    "CALENDAR": "calendar",
    # 2.52.0: the kanban and sankey families the engine 0.44.0 and
    # 0.45.0 draws join the diagram table (the 0.44.0 / 0.45.0 words
    # ride the diagram_error_ keys like the other subsets)
    "KANBAN": "diagram",
    "SANKEY": "diagram",
    # 2.54.0: the XY chart family the engine 0.46.0 draws joins the
    # diagram table (the four error words ride the diagram_error_
    # keys like the other subsets)
    "XYCHART": "diagram",
    # 2.55.0: the packet and the block families the engine 0.47.0
    # draws join the diagram table (the words ride the diagram_error_
    # and diagram_notice_ keys like the other subsets)
    "PACKET": "diagram",
    "BLOCK": "diagram",
    # 2.57.0: the radar family the engine 0.49.0 draws joins the
    # diagram table (the words ride the diagram_error_ and
    # diagram_notice_ keys like the other subsets)
    "RADAR": "diagram",
    # 2.57.0: the treemap family the engine 0.50.0 draws joins the
    # diagram table
    "TREEMAP": "diagram",
    # 2.58.0: the ishikawa and the tree view families the engines
    # 0.51.0 and 0.52.0 draw join the diagram table (the words ride
    # the diagram_error_ and diagram_notice_ keys like the other
    # subsets)
    "ISHIKAWA": "diagram",
    "TREEVIEW": "diagram",
}


def vocabulary_constants():
    """The installed engine's own vocabulary constants, enumerated off
    its public surface: every public name ending in the two suffixes,
    sorted.  A family the engine adds joins by itself - no list here
    names the families."""
    return sorted(
        name for name in dir(sieve_notes)
        if name.endswith(("_ERROR_WORDS", "_NOTICE_WORDS")))


def missing_word_names(strings=None, prefixes=None):
    """The ``(family, kind, word, language)`` tuples the screen cannot
    name.  A family outside the prefix table names none of its words
    (the check must fall until the family is classified - a new lane
    either joins the diagram table or names its own prefix), a word
    whose key either language carries no name answers once."""
    strings = strings if strings is not None \
        else sieve_tray_i18n.STRINGS
    prefixes = prefixes if prefixes is not None else LANE_PREFIXES
    missing = []
    for name in vocabulary_constants():
        kind = "error" if name.endswith("_ERROR_WORDS") else "notice"
        family = name[:name.rindex("_%s_WORDS"
                                   % kind.upper())]
        prefix = prefixes.get(family)
        for word in getattr(sieve_notes, name):
            key = None if prefix is None else \
                "%s_%s_%s" % (prefix, kind, word)
            for lang in ("ja", "en"):
                if key is None or not strings[lang].get(key):
                    missing.append((family, kind, word, lang))
    return missing


def test_jq_t02_every_published_word_carries_its_name():
    names = vocabulary_constants()
    assert "JOURNEY_ERROR_WORDS" in names
    assert "QUADRANT_ERROR_WORDS" in names
    assert len(names) >= 20, names
    assert missing_word_names() == []


def test_jq_t03_the_check_falls_when_one_name_leaves():
    # the deliberately broken state: one name leaves the table's copy,
    # and the walk answers exactly that word (the real table still
    # answers)
    strings = {lang: dict(sieve_tray_i18n.STRINGS[lang])
               for lang in ("ja", "en")}
    del strings["ja"]["diagram_error_bad_axis"]
    missing = missing_word_names(strings)
    assert missing == [("QUADRANT", "error", "bad_axis", "ja"),
                       ("RADAR", "error", "bad_axis", "ja")]
    assert missing_word_names() == []
    # the unclassified family: a lane the prefix table does not carry
    # names none of its words, so a new vocabulary constant cannot slip
    # past unnamed - the walk answers the family's whole word list in
    # both languages
    prefixes = {family: prefix for family, prefix in LANE_PREFIXES.items()
                if family != "QUADRANT"}
    missing = missing_word_names(prefixes=prefixes)
    assert set(missing) == {
        ("QUADRANT", kind, word, lang)
        for words, kind in ((sieve_notes.QUADRANT_ERROR_WORDS, "error"),
                            (sieve_notes.QUADRANT_NOTICE_WORDS, "notice"))
        for word in words
        for lang in ("ja", "en")}


# ---------------------------------------------------------------------------
# the engine 0.40.0's calendar tool words: the family the engine adds
# after the floor, named through the tool lanes' own prefix (the watch
# above keeps the same answer on both sides of the floor)
# ---------------------------------------------------------------------------

def test_jq_t12_the_engine_0_40_0_calendar_words_carry_their_names(
        tmp_path):
    if not hasattr(sieve_notes, "CALENDAR_ERROR_WORDS"):
        pytest.skip("the installed engine publishes no calendar words")
    # 2.52.0: the engine 0.43.0 adds the yearly calendar's own word -
    # the name rides the same lane, so the set grows to six words
    names = {
        "bad_month": ("月の書き方が正しくありません。",
                      "The month's spelling is not right."),
        "bad_year": ("年の書き方が正しくありません。",
                     "The year's spelling is not right."),
        "input_not_found": ("入力のボールトがありません。",
                            "The input vault is not there."),
        "not_a_directory": ("入力のパスがフォルダではありません。",
                            "The input path is not a folder."),
        "output_exists": ("出力先のファイルがすでにあります。",
                          "The output file already exists."),
        "invalid_option": ("カレンダーの指定が正しくありません。",
                           "The calendar request is not valid."),
    }
    assert set(sieve_notes.CALENDAR_ERROR_WORDS) == set(names)
    for word, (ja, en) in names.items():
        assert tr("ja", "calendar_error_" + word) == ja, word
        assert tr("en", "calendar_error_" + word) == en, word
    # the words' firing conditions, measured on the engine's own tool
    # (the dated notes of one month; no clock anywhere)
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "a.md").write_text(
        "---\ndate: 2026-12-05\n---\n\n中身\n", encoding="utf-8")
    calendar = sieve_notes.calendar_month
    assert calendar(str(vault), "2026-13")["error"] == "bad_month"
    assert calendar(str(vault), "December")["error"] == "bad_month"
    assert calendar(str(tmp_path / "gone"),
                    "2026-12")["error"] == "input_not_found"
    assert calendar(str(vault / "a.md"),
                    "2026-12")["error"] == "not_a_directory"
    assert calendar(str(vault), "2026-12", fmt="json",
                    out_path=str(vault / "a.md"))[
        "error"] == "output_exists"
    for bad in ({"fmt": "csv"}, {"week_start": "tue"},
                {"lang": "fr"}):
        assert calendar(str(vault), "2026-12", **bad)[
            "error"] == "invalid_option"


# ---------------------------------------------------------------------------
# the insert fences: the bodies, the languages, the measured counts
# ---------------------------------------------------------------------------

def test_jq_t04_the_two_insert_bodies():
    assert editor.diagram_insert_body("journey", "ja") == (
        "```mermaid\njourney\n  title 一日\n  section 朝\n"
        "  起きる: 3: 私\n  食べる: 5: 私, 猫\n```")
    assert editor.diagram_insert_body("journey", "en") == (
        "```mermaid\njourney\n  title A day\n  section Morning\n"
        "  Wake up: 3: me\n  Eat: 5: me, cat\n```")
    assert editor.diagram_insert_body("quadrant", "ja") == (
        "```mermaid\nquadrantChart\n  title 優先度\n"
        "  x-axis 低 --> 高\n  y-axis 低 --> 高\n"
        "  quadrant-1 拡大\n  quadrant-2 宣伝\n"
        "  quadrant-3 見直し\n  quadrant-4 改善\n"
        "  タスクA: [0.3, 0.6]\n  タスクB: [0.7, 0.4]\n```")
    assert editor.diagram_insert_body("quadrant", "en") == (
        "```mermaid\nquadrantChart\n  title Priority\n"
        "  x-axis Low --> High\n  y-axis Low --> High\n"
        "  quadrant-1 Grow\n  quadrant-2 Promote\n"
        "  quadrant-3 Revisit\n  quadrant-4 Improve\n"
        "  Task A: [0.3, 0.6]\n  Task B: [0.7, 0.4]\n```")
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "ja")
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "en")


def test_jq_t05_the_bodies_measure_clean_with_the_design_counts():
    for key, counts in (("journey", (("sections", 1), ("tasks", 2),
                                     ("actors", 2))),
                        ("quadrant", (("points", 2), ("quadrants", 4)))):
        for lang in ("ja", "en"):
            fenced = editor.diagram_insert_body(key, lang)
            body = fenced.split("\n", 1)[1].rsplit("\n```", 1)[0]
            result = sieve_notes.render_mermaid(body, lang)
            assert result["errors"] == [] and result["notices"] == [], \
                (key, lang, result["errors"], result["notices"])
            for field, want in counts:
                assert result[field] == want, (key, lang, field)


def test_jq_t06_the_preview_draws_the_two_fences():
    out = editor.render_preview(
        "# T\n\n```mermaid\njourney\n  title 一日\n  section 朝\n"
        "  起きる: 3: 私\n  食べる: 5: 私, 猫\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "drawn"
    assert record["width"] > 0 and record["height"] > 0
    assert '<figure class="preview-diagram">' in out["html"]
    out = editor.render_preview(
        "# T\n\n```mermaid\nquadrantChart\n  title 優先度\n"
        "  x-axis 低 --> 高\n  y-axis 低 --> 高\n"
        "  quadrant-1 拡大\n  quadrant-2 宣伝\n  quadrant-3 見直し\n"
        "  quadrant-4 改善\n  タスクA: [0.3, 0.6]\n"
        "  タスクB: [0.7, 0.4]\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "drawn"
    # the refused fences keep their code form and name the word
    out = editor.render_preview(
        "# T\n\n```mermaid\njourney\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert (record["state"], record["word"]) == ("failed", "journey_none")
    out = editor.render_preview(
        "# T\n\n```mermaid\nquadrantChart\nx-axis\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert (record["state"], record["word"]) == ("failed", "bad_axis")
    assert "軸の行の形が読めません" in diagrams_model.failed_note_html(
        "ja", "bad_axis", record["line"])


# ---------------------------------------------------------------------------
# the insert menu's lanes: the engine's fence words, the menu keys and
# the two named exceptions
# ---------------------------------------------------------------------------

# the mermaid fence words the engine draws, with the lane each word
# rides (the flowchart lane answers both spellings; the sample body of
# the lane draws clean, so the probe reads the engine's own verdict)
FENCE_WORDS = (
    ("flowchart", "flowchart"), ("graph", "flowchart"),
    ("pie", "pie"), ("stateDiagram", "state"),
    ("stateDiagram-v2", "state"), ("gantt", "gantt"),
    ("erDiagram", "er"), ("sequenceDiagram", "sequence"),
    ("mindmap", "mindmap"), ("timeline", "timeline"),
    ("classDiagram", "class"), ("journey", "journey"),
    ("quadrantChart", "quadrant"), ("gitGraph", "git"),
)

# one clean body per lane (the insert menu's own bodies, fence
# stripped)
FENCE_SAMPLES = {
    "flowchart": "flowchart TD\n  A --> B",
    "pie": 'pie\n  "a": 1',
    "state": "stateDiagram-v2\n  [*] --> Draft\n  Draft --> Done : 完了\n"
             "  Done --> [*]",
    "gantt": "gantt\n  title 計画\n  dateFormat YYYY-MM-DD\n"
             "  section 準備\n  設計 :a1, 2026-01-05, 5d\n"
             "  実装 :after a1, 7d",
    "er": "erDiagram\n  CUSTOMER ||--o{ ORDER : places",
    "sequence": "sequenceDiagram\n  A->>B: こんにちは\n  B-->>A: どうも",
    "mindmap": "mindmap\nroot[題]\n  子1\n  子2",
    "timeline": "timeline\n  title 年表\n  2020 : 事A\n  2021 : 事B",
    "class": "classDiagram\nclass Animal {\n  +name\n  +speak()\n}\n"
             "class Dog\nAnimal <|-- Dog",
    "journey": "journey\n  title 一日\n  section 朝\n  起きる: 3: 私\n"
               "  食べる: 5: 私, 猫",
    "quadrant": "quadrantChart\n  title 優先度\n  x-axis 低 --> 高\n"
                "  y-axis 低 --> 高\n  quadrant-1 拡大\n"
                "  quadrant-2 宣伝\n  quadrant-3 見直し\n"
                "  quadrant-4 改善\n  タスクA: [0.3, 0.6]\n"
                "  タスクB: [0.7, 0.4]",
    "git": "gitGraph\n  commit id: \"初期\"\n  branch develop\n"
           "  checkout develop\n  commit\n  checkout main\n"
           "  merge develop",
}

# the lanes the insert menu carries no preset fence for, one line of
# reason each:
# - flowchart: the menu's own first entry (Diagram (flowchart)) inserts
#   the flowchart fence through diagram_insert_text, whose two node
#   labels ride the screen's language - the preset body table is not
#   its place
# - pie: the pie draws from a hand-written mermaid fence; the menu's
#   chart entry carries the bar fence (the ```chart block kind), and
#   the pie keeps no insert entry of its own
INSERT_MENU_ALLOWLIST = frozenset({"flowchart", "pie"})


def test_jq_t07_the_insert_menu_covers_its_lanes():
    for word, lane in FENCE_WORDS:
        result = sieve_notes.render_mermaid(FENCE_SAMPLES[lane], "ja")
        assert result["errors"] == [] and result["svg"], (word, lane)
    lanes = {lane for _word, lane in FENCE_WORDS}
    menu = set(editor.DIAGRAM_INSERT_BODIES)
    # the two new lanes join the menu
    assert {"journey", "quadrant"} <= menu
    # the lanes without a preset fence stay exactly the named two
    assert lanes - menu == INSERT_MENU_ALLOWLIST, lanes - menu
    # the menu's chart entry is the ```chart block kind - its own
    # fence, not a mermaid lane (the engine reads it through the chart
    # block parser).  2.52.0: the kanban and sankey fences the engine
    # 0.44.0 and 0.45.0 draws join the menu beside it
    # 2.54.0: the XY chart fence joins beside them
    assert menu - lanes == {"chart", "kanban", "sankey",
                            "xychart", "packet", "block", "radar",
                            "treemap", "ishikawa", "treeview"}


def test_jq_t08_the_known_unsupported_words_stay_refused():
    # the engine's own word list of the mermaid types it knows but
    # does not draw: each refuses with its own word.  When a later
    # engine starts drawing one of these, this check falls - the lane
    # then either joins the insert menu or the allowlist above, and
    # the choice is made here (a brand-new lane answers the same door
    # through the vocabulary watch above)
    for word in sieve_notes.MERMAID_DIAGRAM_TYPE_WORDS:
        result = sieve_notes.render_mermaid(word + "\n", "ja")
        words = [e["word"] for e in result["errors"]]
        assert words == ["unsupported_diagram_type"], (word, words)


# ---------------------------------------------------------------------------
# the menu wiring: the two actions place their fences in one undo step
# (the GUI runs where a usable Qt is; the pure layers above carry the
# rest)
# ---------------------------------------------------------------------------

def test_jq_t09_the_menu_places_the_two_fences(tmp_path):
    pytest.importorskip("PySide6")
    from test_v1_4_scan import _require_qt
    _require_qt()
    from test_cn_2_45_0 import _canvas_vault, _window
    win = _window(tmp_path, lang="ja")
    try:
        win.show()
        win._select_page("editor")
        page = win.editor_page
        page._set_vault(_canvas_vault(tmp_path / "vault"))
        page.open_note_relpath("host.md")
        widget = page._current_editor()
        widget.setPlainText("前\n")
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        page._act_insert_journey.trigger()
        assert widget.toPlainText() == (
            "前\n" + editor.diagram_insert_body("journey", "ja"))
        widget.undo()
        assert widget.toPlainText() == "前\n"
        page._act_insert_quadrant.trigger()
        assert widget.toPlainText() == (
            "前\n" + editor.diagram_insert_body("quadrant", "ja"))
        widget.undo()
        assert widget.toPlainText() == "前\n"
        # the actions carry their names in both languages
        assert page._act_insert_journey.text() == "ジャーニー図"
        assert page._act_insert_quadrant.text() == "4象限図"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_JQ_WHEEL_SCRIPT = r'''
import json, sys
import sieve_notes, sieve_tray
import sieve_tray_editor as editor
import sieve_tray_i18n
from sieve_tray_i18n import tr

out = {"tray": sieve_tray.__version__,
       "engine": sieve_notes.__version__}

# the vocabulary walk: the same enumeration the pure tests run, read
# off the installed wheel alone
PREFIXES = {
    "MERMAID": "diagram", "GANTT": "diagram", "ER": "diagram",
    "CHART": "diagram", "SEQUENCE": "diagram", "MINDMAP": "diagram",
    "TIMELINE": "diagram", "CANVAS": "diagram", "CLASS": "diagram",
    "JOURNEY": "diagram", "QUADRANT": "diagram", "GIT": "diagram",
    "GRAPH": "notes_graph", "PACK": "pack", "RENAME": "rename",
    "SEARCH": "search", "VIEW": "view", "EXPORT_HTML": "export",
    "EXPORT_SITE": "export_site", "EXPORT_EPUB": "export_epub",
    "EXPORT_SLIDES": "slides",
    "CALENDAR": "calendar",
}
constants = sorted(
    name for name in dir(sieve_notes)
    if name.endswith(("_ERROR_WORDS", "_NOTICE_WORDS")))
missing = []
for name in constants:
    kind = "error" if name.endswith("_ERROR_WORDS") else "notice"
    family = name[:name.rindex("_%s_WORDS" % kind.upper())]
    prefix = PREFIXES.get(family)
    for word in getattr(sieve_notes, name):
        key = None if prefix is None else "%s_%s_%s" % (prefix, kind,
                                                        word)
        for lang in ("ja", "en"):
            if key is None or not sieve_tray_i18n.STRINGS[lang].get(key):
                missing.append([family, kind, word, lang])
out["constants"] = constants
out["missing"] = missing
out["journey_words"] = list(sieve_notes.JOURNEY_ERROR_WORDS)
out["quadrant_words"] = list(sieve_notes.QUADRANT_ERROR_WORDS)
out["six_names"] = {w: [tr("ja", "diagram_error_" + w),
                        tr("en", "diagram_error_" + w)]
                    for w in ("journey_none", "bad_score", "chart_none",
                              "bad_axis", "bad_point",
                              "point_out_of_range")}

# the fences measure clean with the design counts, both languages
measured = []
for key, fields in (("journey", ["sections", "tasks", "actors"]),
                    ("quadrant", ["points", "quadrants"])):
    for lang in ("ja", "en"):
        fenced = editor.diagram_insert_body(key, lang)
        body = fenced.split("\n", 1)[1].rsplit("\n```", 1)[0]
        result = sieve_notes.render_mermaid(body, lang)
        measured.append([key, lang,
                         [e["word"] for e in result["errors"]],
                         [n["kind"] for n in result["notices"]],
                         {f: result[f] for f in fields}])
out["measured"] = measured
out["menu_keys"] = sorted(editor.DIAGRAM_INSERT_BODIES)
out["type_words"] = list(sieve_notes.MERMAID_DIAGRAM_TYPE_WORDS)
out["refused"] = [[w, [e["word"] for e in sieve_notes.render_mermaid(
    w + "\n", "ja")["errors"]]]
    for w in sieve_notes.MERMAID_DIAGRAM_TYPE_WORDS]
print(json.dumps(out, ensure_ascii=False, sort_keys=True))
'''


@pytest.fixture(scope="module")
def jq_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("jq-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("jq-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_jq_t10_the_wheel_carries_the_two_lanes(jq_wheel_path):
    with zipfile.ZipFile(jq_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_editor.py" in names
    assert "sieve_tray_i18n.py" in names
    with zipfile.ZipFile(jq_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    # 2.52.0: the floor follows the suite (the year calendar and the
    # kanban/sankey words ride the engine 0.45.0)
    assert "sieve-notes>=0.52.0" in meta


def test_jq_t11_the_installed_wheel_answers_the_values(tmp_path,
        jq_wheel_path):
    venv_dir = tmp_path / "jq-venv"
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
         "--quiet", "sieve-notes==0.39.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(jq_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _JQ_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.39.0"
    # the walk: the engine's own constants, every word named
    assert "JOURNEY_ERROR_WORDS" in out["constants"]
    assert "QUADRANT_ERROR_WORDS" in out["constants"]
    assert out["missing"] == []
    assert out["journey_words"] == ["missing_header",
                                    "unsupported_diagram_type",
                                    "journey_none", "bad_task",
                                    "bad_score", "too_large"]
    assert out["quadrant_words"] == ["missing_header",
                                     "unsupported_diagram_type",
                                     "chart_none", "bad_axis",
                                     "bad_point", "point_out_of_range",
                                     "too_large"]
    assert out["six_names"]["bad_axis"] == [
        "軸の行の形が読めません", "The axis line's shape does not read"]
    # the fences: clean, both languages, the design counts
    assert out["measured"] == [
        ["journey", "ja", [], [],
         {"sections": 1, "tasks": 2, "actors": 2}],
        ["journey", "en", [], [],
         {"sections": 1, "tasks": 2, "actors": 2}],
        ["quadrant", "ja", [], [],
         {"points": 2, "quadrants": 4}],
        ["quadrant", "en", [], [],
         {"points": 2, "quadrants": 4}]]
    assert {"journey", "quadrant"} <= set(out["menu_keys"])
    # the refused mermaid types, on the pinned engine's own list (the
    # 0.39.0 list, read off the fresh folder - the host's engine moves
    # on, the wheel answers the engine it pins)
    assert out["type_words"] == [
        "zenuml", "sankey", "xychart", "requirementDiagram",
        "gitGraph", "block-beta", "flowchart-v2", "C4Context",
        "C4Container"]
    assert out["refused"] == [
        [w, ["unsupported_diagram_type"]]
        for w in out["type_words"]]
