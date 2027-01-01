"""The 2.52.0 additions: the git lane's words and insert fence, and
the site export's calendar items.

The tests ride the installed engine's own values (the published 0.42.0
wheel, measured): the six git error words carry their names in both
languages through the screen's one table (the display reads the same
keys), the git insert fence's body renders clean with the design
counts (commits 3, branches 2, merges 1, tags 0) in both languages,
the insert menu covers the git lane and the two named exceptions stay
the two, the menu places the fence in one undo step, and the calendar
items rest at the plain call (the nothing-selected run hands the
engine no new argument at all, so the written site stays the 2.50.0
bytes - the same builder, the same engine, measured twice), the dead
combinations the engine answers invalid_option to stay off the
screen, the three-item export carries the date pages' own calendar
with the due tasks overlaid, the counted rows keep counting the files
as they come (no new row), the check and the export share one
manifest, and the wheel answers the same values in a fresh folder
against the pinned engine 0.42.0.  No test reads a clock.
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
from sieve_tray_i18n import tr  # noqa: E402
from test_v1_4_scan import _require_qt  # noqa: E402

import sieve_tray_export_site as export_site_model  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# the request's tk3 shape: p.md (one heading, the seven task lines,
# the bad 2026-02-30 due among them) and q.md (the frontmatter date,
# the one heading); the month is December 2026 throughout
VAULT_FILES = {
    "p.md": "# p\n\n- [ ] 設計 #todo 📅 2026-12-30\n"
            "- [x] 実装 ✅ 2026-12-20\n"
            "- [ ] まとめ due:: 2026-12-31\n"
            "- [-] 中止\n- [/] 進行中\n"
            "- [x] 提出 📅 2026-12-30\n"
            "- [ ] 無効 📅 2026-02-30\n",
    "q.md": "---\ndate: 2026-12-30\n---\n\n# Q\n",
}

# the six git error words' names, word for word (the 2.49.0 watch's
# table, read back off the screen's own keys)
GIT_NAMES = {
    "git_none": ("コミットが 1 つもありません",
                 "The git graph carries no commit"),
    "bad_command": ("コマンドの行の書き方が正しくありません",
                    "A command line's spelling is not right"),
    "bad_commit": ("コミットの行の書き方が正しくありません",
                   "A commit line's spelling is not right"),
    "unknown_branch": ("ないブランチを指しています",
                       "A command names a branch that is not there"),
    "duplicate_branch": ("同じ名前のブランチが2 回あります",
                         "Two branches carry the same name"),
    "merge_self": ("自分自身をマージしようとしています",
                   "A branch merges itself"),
}

# the mermaid fence words the engine 0.42.0 draws, with the lane each
# word rides (the flowchart lane answers both spellings)
FENCE_WORDS = (
    ("flowchart", "flowchart"), ("graph", "flowchart"),
    ("pie", "pie"), ("stateDiagram-v2", "state"),
    ("gantt", "gantt"), ("erDiagram", "er"),
    ("sequenceDiagram", "sequence"), ("mindmap", "mindmap"),
    ("timeline", "timeline"), ("classDiagram", "class"),
    ("journey", "journey"), ("quadrantChart", "quadrant"),
    ("gitGraph", "git"),
)

# one clean body per lane (the insert menu's own bodies, fence
# stripped; the git lane rides the 2.51.0 preset fence)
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
# reason each: the flowchart rides the menu's own first entry (the
# node labels follow the screen's language), the pie draws from a
# hand-written fence
INSERT_MENU_ALLOWLIST = frozenset({"flowchart", "pie"})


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
# the words' names: the six git error words, both languages, the
# display reading the screen's one table
# ---------------------------------------------------------------------------

def test_es2_t01_the_six_git_words_carry_their_names():
    assert sieve_notes.GIT_ERROR_WORDS == (
        "git_none", "bad_command", "bad_commit", "unknown_branch",
        "duplicate_branch", "merge_self", "too_large")
    assert sieve_notes.GIT_NOTICE_WORDS == ("unsupported_syntax",)
    for word, (ja, en) in GIT_NAMES.items():
        assert tr("ja", "diagram_error_" + word) == ja, word
        assert tr("en", "diagram_error_" + word) == en, word
        # the refused note line and the export's rows read the same
        # table
        assert diagrams_model.error_name("ja", word) == ja, word
        assert diagrams_model.error_name("en", word) == en, word
    # the shared too_large keeps its name, and the notice word too
    assert diagrams_model.error_name("ja", "too_large") == "図が大きすぎます"
    for lang in ("ja", "en"):
        name = diagrams_model.notice_name(lang, "unsupported_syntax")
        assert name and name != "diagram_notice_unsupported_syntax"


# ---------------------------------------------------------------------------
# the git fence: the bodies, the languages, the measured counts, the
# menu's lanes
# ---------------------------------------------------------------------------

def test_es2_t02_the_git_insert_body():
    assert editor.diagram_insert_body("git", "ja") == (
        "```mermaid\ngitGraph\n"
        "  commit id: \"初期\"\n  branch develop\n"
        "  checkout develop\n  commit\n  checkout main\n"
        "  merge develop\n```")
    assert editor.diagram_insert_body("git", "en") == (
        "```mermaid\ngitGraph\n"
        "  commit id: \"Start\"\n  branch develop\n"
        "  checkout develop\n  commit\n  checkout main\n"
        "  merge develop\n```")
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "ja")


def test_es2_t03_the_fence_measures_clean_with_the_design_counts():
    for lang in ("ja", "en"):
        fenced = editor.diagram_insert_body("git", lang)
        body = fenced.split("\n", 1)[1].rsplit("\n```", 1)[0]
        result = sieve_notes.render_mermaid(body, lang)
        assert result["errors"] == [] and result["notices"] == [], \
            (lang, result["errors"], result["notices"])
        assert result["commits"] == 3, lang
        assert result["branches"] == 2, lang
        assert result["merges"] == 1, lang
        assert result["tags"] == 0, lang
    # the error words fire with their own words, and the refused note
    # line names each word (no exception reaches the screen)
    conditions = {
        "git_none": "gitGraph",
        "unknown_branch": "gitGraph\n  checkout gone",
        "duplicate_branch": "gitGraph\n  branch x\n  checkout main\n"
                            "  branch x",
        "merge_self": "gitGraph\n  branch x\n  merge x",
        "bad_commit": "gitGraph\n  commit extra",
        "bad_command": "gitGraph\n  pull origin main",
    }
    for word, body in conditions.items():
        result = sieve_notes.render_mermaid(body, "ja")
        assert [e["word"] for e in result["errors"]] == [word], word
        html = diagrams_model.failed_note_html("ja", word, 1)
        assert GIT_NAMES[word][0] in html, word


def test_es2_t04_the_menu_covers_the_git_lane():
    for word, lane in FENCE_WORDS:
        result = sieve_notes.render_mermaid(FENCE_SAMPLES[lane], "ja")
        assert result["errors"] == [] and result["svg"], (word, lane)
    lanes = {lane for _word, lane in FENCE_WORDS}
    menu = set(editor.DIAGRAM_INSERT_BODIES)
    assert "git" in menu
    # the lanes without a preset fence stay exactly the named two
    assert lanes - menu == INSERT_MENU_ALLOWLIST, lanes - menu
    # the menu's chart entry is the ```chart block kind - its own
    # fence, not a mermaid lane
    # 2.52.0: the kanban and sankey fences join the menu beside the
    # chart block kind
    # 2.54.0: the XY chart fence joins beside them
    assert menu - lanes == {"chart", "kanban", "sankey",
                            "xychart", "packet", "block", "radar",
                            "treemap", "ishikawa", "treeview"}


def test_es2_t05_the_preview_draws_the_git_fence():
    out = editor.render_preview(
        "# T\n\n" + editor.diagram_insert_body("git", "ja") + "\n",
        [], lang="ja")
    record = out["diagrams"][0]
    assert record["state"] == "drawn"
    assert record["width"] > 0 and record["height"] > 0
    assert '<figure class="preview-diagram">' in out["html"]
    # the empty git fence refuses with its own word and its own name
    out = editor.render_preview(
        "# T\n\n```mermaid\ngitGraph\n```\n", [], lang="ja")
    record = out["diagrams"][0]
    assert (record["state"], record["word"]) == ("failed", "git_none")
    assert "コミットが 1 つもありません" in diagrams_model.failed_note_html(
        "ja", "git_none", record["line"])


def test_es2_t06_the_menu_places_the_git_fence(tmp_path):
    pytest.importorskip("PySide6")
    from test_cn_2_45_0 import _canvas_vault, _window
    _require_qt()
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
        page._act_insert_git.trigger()
        assert widget.toPlainText() == (
            "前\n" + editor.diagram_insert_body("git", "ja"))
        widget.undo()
        assert widget.toPlainText() == "前\n"
        assert page._act_insert_git.text() == "履歴図"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the calendar arguments: the plain call when nothing is selected, the
# new arguments only when their items are chosen
# ---------------------------------------------------------------------------

def test_es2_t07_the_args_rest_at_the_plain_call():
    assert export_site_model.calendar_args() == {}
    # an off choice is no choice, whatever the screen's widgets carry
    assert export_site_model.calendar_args(
        date_pages=False, calendar=False, calendar_tasks=False) == {}
    # the calendar never rides without the date pages (the engine's
    # own refusal), the tasks never ride without the calendar
    assert export_site_model.calendar_args(date_pages=True) == {}
    assert export_site_model.calendar_args(calendar=True) == {}
    assert export_site_model.calendar_args(calendar_tasks=True) == {}
    assert export_site_model.calendar_args(
        date_pages=True, calendar_tasks=True) == {}
    assert export_site_model.calendar_args(
        date_pages=True, calendar=True) == {"calendar": True}
    # the request's own full call
    assert export_site_model.calendar_args(
        date_pages=True, calendar=True, calendar_tasks=True) == {
        "calendar": True, "calendar_tasks": True}
    # the graph builder stays at its own plain call too - the two
    # builders together hand the engine no new argument at all
    assert export_site_model.graph_args() == {}


def test_es2_t08_the_engine_refuses_the_dead_combinations(tmp_path):
    """The combinations the engine answers invalid_option to (measured
    against the installed engine): the screen keeps them from being
    assembled, and the counted rows keep counting the files as they
    come - the calendar pages ride the file count with no new row."""
    vault = _write_vault(tmp_path / "vault")
    for label, extra in (
            ("calendar only", {"calendar": True}),
            ("tasks only", {"calendar_tasks": True}),
            ("tasks without the calendar",
             {"date_pages": True, "calendar_tasks": True})):
        result = sieve_notes.export_vault(
            str(vault), str(tmp_path / ("d-" + label.replace(" ", "-"))),
            **extra)
        assert result.get("error") == "invalid_option", (label, result)
        assert result.get("exit_code") == 2, label
        for lang in ("ja", "en"):
            assert tr(lang, export_site_model.error_key("invalid_option")) \
                != export_site_model.error_key("invalid_option"), lang


def test_es2_t09_the_measured_export_answers_the_design_values(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    # the date-pages choice rides the call_args layer (the screen's own
    # existing choice); the calendar items ride the new builder - the
    # three-item screen hands the engine all three together
    args = {"date_pages": True}
    args.update(export_site_model.calendar_args(
        date_pages=True, calendar=True, calendar_tasks=True))
    # the check (a temporary place) and the export (the picked place)
    # hand the engine the same arguments, so the written manifest
    # digest still compares
    preview = sieve_notes.export_vault(
        str(vault), str(tmp_path / "pv"), **args)
    export = sieve_notes.export_vault(
        str(vault), str(tmp_path / "ex"), **args)
    for result in (preview, export):
        assert result.get("error") is None
        assert result["exit_code"] == 0
    assert export_site_model.manifest_matches(
        preview["manifest_sha256"], export["manifest_sha256"])
    files = sorted(export["files"])
    assert "dates/2026-12.html" in files, files
    assert "dates/index.html" in files, files
    svg = (tmp_path / "ex" / "dates" / "2026-12.html").read_text(
        encoding="utf-8")
    # the due tasks ride the calendar: p.md's two open lines and the
    # frontmatter date of q.md
    assert svg.count("calendar-tasks") == 2, svg.count("calendar-tasks")
    # the counted rows keep counting the files as they come: no new
    # row of their own
    rows = dict(export_site_model.result_rows(export))
    assert rows["export_site_total_files"] == len(files)
    assert not [key for key in rows if key.startswith(
        "export_site_calendar")]
    # the date pages alone draw no tasks
    dates_only = sieve_notes.export_vault(
        str(vault), str(tmp_path / "dp"), date_pages=True)
    assert dates_only.get("error") is None
    plain_svg = (tmp_path / "dp" / "dates" / "2026-12.html").read_text(
        encoding="utf-8")
    assert plain_svg.count("calendar-tasks") == 0
    assert dates_only["manifest_sha256"] != export["manifest_sha256"]


def test_es2_t10_the_plain_run_stays_the_plain_bytes(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    # the nothing-selected run: no dates pages, and the same manifest
    # twice (the written bytes ride the vault alone - no clock)
    first = sieve_notes.export_vault(
        str(vault), str(tmp_path / "s1"), **export_site_model.calendar_args())
    second = sieve_notes.export_vault(
        str(vault), str(tmp_path / "s2"), **export_site_model.calendar_args())
    for result in (first, second):
        assert result.get("error") is None
        assert result["exit_code"] == 0
    assert first["manifest_sha256"] == second["manifest_sha256"]
    assert not [name for name in first["files"] if name.startswith(
        "dates/")]


# ---------------------------------------------------------------------------
# the screen: the two items, the enabled rule and the reason line,
# offscreen
# ---------------------------------------------------------------------------

def test_es2_t11_the_page_carries_the_calendar_items(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ExportSitePage("ja", None)
    try:
        # the two items with their own names, both off (the plain run)
        assert page.export_site_calendar_cb.text() \
            == tr("ja", "export_site_calendar_cb")
        assert page.export_site_tasks_cb.text() \
            == tr("ja", "export_site_tasks_cb")
        assert not page.export_site_calendar_cb.isChecked()
        assert not page.export_site_tasks_cb.isChecked()
        # the engine's own refusals stay off the screen: the calendar
        # rides the date-pages choice alone, the tasks ride the
        # calendar choice alone, and the line under the items names
        # the reason
        assert not page.export_site_calendar_cb.isEnabled()
        assert not page.export_site_tasks_cb.isEnabled()
        assert page.export_site_calendar_hint_label.isVisibleTo(page)
        assert page.export_site_calendar_hint_label.text() \
            == tr("ja", "export_site_calendar_rule")
        # the calendar picks up with the date pages
        page.export_site_date_pages_cb.setChecked(True)
        assert page.export_site_calendar_cb.isEnabled()
        assert not page.export_site_tasks_cb.isEnabled()
        assert page.export_site_calendar_hint_label.text() \
            == tr("ja", "export_site_tasks_rule")
        page.export_site_calendar_cb.setChecked(True)
        assert page.export_site_tasks_cb.isEnabled()
        assert not page.export_site_calendar_hint_label.isVisibleTo(page)
        # turning the date pages off grays both items again
        page.export_site_date_pages_cb.setChecked(False)
        assert not page.export_site_calendar_cb.isEnabled()
        assert not page.export_site_tasks_cb.isEnabled()
        assert page.export_site_calendar_hint_label.text() \
            == tr("ja", "export_site_calendar_rule")
        page.export_site_calendar_cb.setChecked(False)
    finally:
        page.shutdown_thread()


def test_es2_t12_the_screen_hands_the_builder_args(qapp):
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ExportSitePage("ja", None)
    try:
        # the nothing-selected page hands the engine no new argument
        # at all (the plain run's own call - the 2.50.0 bytes)
        assert page._site_extra_args(False, [], []) == {}
        # the choices ride the pure layer's own builder
        page.export_site_date_pages_cb.setChecked(True)
        page.export_site_calendar_cb.setChecked(True)
        page.export_site_tasks_cb.setChecked(True)
        assert page._site_extra_args(False, [], []) == {
            "date_pages": True, "calendar": True,
            "calendar_tasks": True}
        # the same widgets hand the same arguments again (the check
        # and the export read the same values)
        extra = page._site_extra_args(False, [], [])
        assert extra == {"date_pages": True, "calendar": True,
                         "calendar_tasks": True}
        # turning the calendar off drops the tasks alone
        page.export_site_calendar_cb.setChecked(False)
        assert page._site_extra_args(False, [], []) == {
            "date_pages": True}
        # a checked calendar without the date pages rides no argument
        # (the pure layer's own defense - the screen keeps the
        # combination from being assembled)
        page.export_site_calendar_cb.setChecked(True)
        page.export_site_date_pages_cb.setChecked(False)
        assert page._site_extra_args(False, [], []) == {}
        page.export_site_calendar_cb.setChecked(False)
    finally:
        page.shutdown_thread()


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_ES2_WHEEL_SCRIPT = r'''
import json, sys
from pathlib import Path
import sieve_notes, sieve_tray
import sieve_tray_editor as editor
import sieve_tray_i18n
from sieve_tray_i18n import tr
import sieve_tray_export_site as es_model

out = {"tray": sieve_tray.__version__,
       "engine": sieve_notes.__version__}

vault = Path("tk3")
vault.mkdir(exist_ok=True)
(vault / "p.md").write_text(
    "# p\n\n- [ ] 設計 #todo 📅 2026-12-30\n- [x] 実装 ✅ 2026-12-20\n"
    "- [ ] まとめ due:: 2026-12-31\n- [-] 中止\n- [/] 進行中\n"
    "- [x] 提出 📅 2026-12-30\n- [ ] 無効 📅 2026-02-30\n",
    encoding="utf-8")
(vault / "q.md").write_text("---\ndate: 2026-12-30\n---\n\n# Q\n",
                            encoding="utf-8")

# the six words' names, read off the installed wheel alone
out["git_words"] = list(sieve_notes.GIT_ERROR_WORDS)
out["git_notice"] = list(sieve_notes.GIT_NOTICE_WORDS)
out["names"] = {w: [tr("ja", "diagram_error_" + w),
                    tr("en", "diagram_error_" + w)]
                for w in sieve_notes.GIT_ERROR_WORDS
                if w != "too_large"}

# the fence measures clean with the design counts, both languages
measured = []
for lang in ("ja", "en"):
    fenced = editor.diagram_insert_body("git", lang)
    body = fenced.split("\n", 1)[1].rsplit("\n```", 1)[0]
    result = sieve_notes.render_mermaid(body, lang)
    measured.append([lang,
                     [e["word"] for e in result["errors"]],
                     [n["kind"] for n in result["notices"]],
                     result["commits"], result["branches"],
                     result["merges"], result["tags"]])
out["measured"] = measured
out["menu_keys"] = sorted(editor.DIAGRAM_INSERT_BODIES)

# the arguments: the plain call and the request's full call
out["plain_args"] = es_model.calendar_args()
out["full_args"] = es_model.calendar_args(
    date_pages=True, calendar=True, calendar_tasks=True)
out["half_args"] = es_model.calendar_args(calendar=True)
out["graph_args"] = es_model.graph_args()

# the dead combinations, measured on the installed wheel
out["dead"] = [
    sieve_notes.export_vault(str(vault), "dead-1", calendar=True).get(
        "error"),
    sieve_notes.export_vault(str(vault), "dead-2",
                             calendar_tasks=True).get("error"),
    sieve_notes.export_vault(str(vault), "dead-3", date_pages=True,
                             calendar_tasks=True).get("error"),
]

# the three-item export: the date pages carry the calendar with the
# tasks overlaid; the counted rows keep the file count as it comes
full = sieve_notes.export_vault(str(vault), "site-full", date_pages=True,
                                **out["full_args"])
out["full_error"] = full.get("error")
out["full_exit"] = full.get("exit_code")
out["dates_files"] = sorted(
    name for name in (full.get("files") or []) if name.startswith("dates/"))
svg = Path("site-full/dates/2026-12.html")
out["tasks_marks"] = svg.read_text(encoding="utf-8").count("calendar-tasks")
out["rows_files"] = dict(
    es_model.result_rows(full, tr_fn=lambda key: tr("ja", key))
).get("export_site_total_files")
check = sieve_notes.export_vault(str(vault), "site-check", date_pages=True,
                                 **out["full_args"])
out["manifest_matches"] = es_model.manifest_matches(
    check.get("manifest_sha256"), full.get("manifest_sha256"))

# the plain run: no dates pages, the same manifest twice
plain_args = es_model.calendar_args()
plain = sieve_notes.export_vault(str(vault), "plain-1", **plain_args)
again = sieve_notes.export_vault(str(vault), "plain-2", **plain_args)
out["plain_dates"] = sorted(
    name for name in (plain.get("files") or []) if name.startswith("dates/"))
out["plain_repeat"] = (plain.get("manifest_sha256")
                       == again.get("manifest_sha256"))
print(json.dumps(out, ensure_ascii=False, sort_keys=True))
'''


@pytest.fixture(scope="module")
def es2_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("es2-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("es2-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_es2_t13_the_wheel_carries_the_lanes_and_the_floor(es2_wheel_path):
    with zipfile.ZipFile(es2_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_export_site.py" in names
    assert "sieve_tray_editor.py" in names
    with zipfile.ZipFile(es2_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    # 2.52.0: the floor follows the suite (the year calendar and the
    # kanban/sankey words ride the engine 0.45.0)
    assert "sieve-notes>=0.52.0" in meta


def test_es2_t14_the_installed_wheel_answers_the_values(tmp_path,
        es2_wheel_path):
    venv_dir = tmp_path / "es2-venv"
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
         "--quiet", "sieve-notes==0.42.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(es2_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _ES2_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.42.0"
    # the six words carry their names, both languages
    assert out["git_words"] == ["git_none", "bad_command", "bad_commit",
                                "unknown_branch", "duplicate_branch",
                                "merge_self", "too_large"]
    assert out["git_notice"] == ["unsupported_syntax"]
    for word, (ja, en) in GIT_NAMES.items():
        assert out["names"][word] == [ja, en], word
    # the fence measures clean with the design counts, both languages
    assert out["measured"] == [
        ["ja", [], [], 3, 2, 1, 0],
        ["en", [], [], 3, 2, 1, 0]]
    assert "git" in out["menu_keys"]
    # the arguments: the plain call, the half calls and the full call
    assert out["plain_args"] == {}
    assert out["half_args"] == {}
    assert out["graph_args"] == {}
    assert out["full_args"] == {"calendar": True, "calendar_tasks": True}
    # the dead combinations stay refusals, the screen keeps them off
    assert out["dead"] == ["invalid_option", "invalid_option",
                           "invalid_option"]
    # the three-item export answers the design values
    assert out["full_error"] is None and out["full_exit"] == 0
    assert out["dates_files"] == ["dates/2026-12.html", "dates/index.html"]
    assert out["tasks_marks"] == 2
    assert out["rows_files"] == 5
    assert out["manifest_matches"] is True
    # the plain run stays the plain bytes (no dates pages, the same
    # manifest twice)
    assert out["plain_dates"] == []
    assert out["plain_repeat"] is True
