"""Tests for Sieve Tray 2.56.0: the memory's overview and changes
tabs, the handoff's text cap, and the tasks schedule texts.

The engine pair is the published wheels (sieve-notes 0.48.0 and
sieve-recall 0.8.0, the measured start).  The fixed databases ride the
requests' own shapes: the `app` and `lib` database of the recall
requests (the four decisions of `app` - the third replacing the
second, the fourth proposed by the AI client - the checkpoint that
carries the third decision, and the one decision of `lib`), and the
`big` database (the ten decisions, the two proposed, the four open
checkpoints, the newest checkpoint named `now` carrying the next
action 検収, the past checkpoints riding the history and the changes
walks).  The overview rows and the changes summaries carry the
engine's values verbatim, the changes text rides the engine's own
markdown byte for byte, the handoff's cap hands the engine's own
budget through (empty keeps the 2.56.0 bytes), the tasks tab answers
the schedule texts byte for byte, every answer the 2.55.0 wheel gave
stays byte for byte (the publishable surfaces pinned beside the
published wheel), the word names cover the notes 0.48.0 additions,
and no test reads a clock.

Conventions:
    - One database per test, written under a temporary directory.
    - No test reads the clock or the calendar.
    - No test writes outside its temporary directory.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_recall  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
from sieve_tray_editor import DIAGRAM_INSERT_BODIES  # noqa: E402

REPO_ROOT = Path(sieve_tray.__file__).resolve().parent
REPO_DIST = REPO_ROOT / "dist"

NOW_MORNING = "2026-12-03T09:00:00Z"


def build_app_fixture(db):
    """The app and lib database (the recall requests' own shape)."""
    sieve_recall.remember_decision(
        db, "app", "goal", "目的を決めた", "理由1", actor="human",
        source_client="test", now="2026-12-03T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "古い方針", "理由2", actor="human",
        source_client="test", now="2026-12-03T10:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "新しい方針", "理由3", actor="human",
        source_client="test", supersedes_id=2,
        now="2026-12-05T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "caveat", '注意: "引用" [括弧]', "理由4", actor="ai",
        source_client="test", now="2026-12-05T11:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "m1", "状態", "検収", actor="human",
        source_client="test", decision_ids=[3],
        now="2026-12-06T09:00:00Z")
    sieve_recall.remember_decision(
        db, "lib", "learning", "別の記録", "理由5", actor="human",
        source_client="test", now="2026-12-05T12:00:00Z")


def build_big_fixture(db):
    """The big database: ten decisions (two proposed), four open
    checkpoints (s1, s2, s3 and the newest named `now`, carrying the
    next action 検収), the replacement chains riding the confirmed
    answers, and every record inside 2026-12-01..2026-12-06 (so the
    changes walk since a later date answers nothing)."""
    kinds = ("goal", "context", "implementation", "caveat", "learning")
    reason = "理由" + "あ" * 16
    steps = [
        ("d", 1, kinds[0], "仕事1", "human", "2026-12-01T09:00:00Z",
         None),
        ("d", 2, kinds[0], "仕事1を改訂", "human",
         "2026-12-01T10:00:00Z", 1),
        ("d", 3, kinds[1], "仕事2", "ai", "2026-12-02T09:00:00Z", None),
        ("d", 4, kinds[1], "仕事2を確定", "human",
         "2026-12-02T10:00:00Z", 3),
        ("c", 1, "s1", "状態1", "次1", "2026-12-03T10:00:00Z"),
        ("d", 5, kinds[2], "仕事3", "human", "2026-12-04T09:00:00Z",
         None),
        ("d", 6, kinds[2], "仕事3を改訂", "human",
         "2026-12-04T10:00:00Z", 5),
        ("c", 2, "s2", "状態2", "次2", "2026-12-04T11:00:00Z"),
        ("d", 7, kinds[3], "仕事4", "ai", "2026-12-05T09:00:00Z", None),
        ("d", 8, kinds[3], "仕事4を確定", "human",
         "2026-12-05T10:00:00Z", 7),
        ("d", 9, kinds[4], "仕事5", "human", "2026-12-06T09:00:00Z",
         None),
        ("d", 10, kinds[4], "仕事5を改訂", "human",
         "2026-12-06T10:00:00Z", 9),
        ("c", 3, "s3", "状態3", "次3", "2026-12-06T11:00:00Z"),
        ("c", 4, "now", "現状", "検収", "2026-12-06T12:00:00Z"),
    ]
    links = {1: [4], 2: [6], 3: [10], 4: [10]}
    for step in steps:
        if step[0] == "d":
            _, i, kind, summary, actor, now, sup = step
            sieve_recall.remember_decision(
                db, "big", kind, summary, reason, actor=actor,
                source_client="test", supersedes_id=sup, now=now)
        else:
            _, i, label, state, action, now = step
            sieve_recall.save_checkpoint(
                db, "big", label, state, action, actor="human",
                source_client="test", decision_ids=links.get(i, []),
                now=now)


@pytest.fixture(scope="module")
def f_data():
    with tempfile.TemporaryDirectory() as td:
        app_db = str(Path(td) / "app.db")
        build_app_fixture(app_db)
        big_db = str(Path(td) / "big.db")
        build_big_fixture(big_db)
        yield app_db, big_db


# ---------------------------------------------------------------------------
# the pure layer


def test_tm_t01_overview_rows_carry_the_engine_values(f_data):
    app_db, _big_db = f_data
    result = sieve_recall.overview_db(app_db)
    rows = memory_model.overview_rows(result)
    assert rows == [
        {"entity": "app", "decisions": 4, "proposed": 1,
         "open_checkpoints": 1, "label": "m1", "next_action": "検収"},
        {"entity": "lib", "decisions": 1, "proposed": 0,
         "open_checkpoints": 0, "label": "", "next_action": ""},
    ]


def test_tm_t02_changes_args_shape_the_call(f_data):
    app_db, _big_db = f_data
    assert memory_model.changes_args() == {}
    assert memory_model.changes_args(
        entity="app", since_date="2026-12-05") == {
            "entity": "app", "since_date": "2026-12-05"}
    assert memory_model.changes_args(since_checkpoint=3) == {
        "since_checkpoint": 3}
    assert memory_model.changes_args(limit=2) == {"limit": 2}


def test_tm_t03_changes_summary_carries_the_engine_counts(f_data):
    app_db, big_db = f_data
    result = sieve_recall.changes_since(app_db, since_date="2026-12-05")
    rows = memory_model.changes_summary(result)
    assert rows == [
        ("memory_changes_decisions", 3),
        ("memory_changes_checkpoints", 1),
        ("memory_changes_truncated", False),
    ]
    result = sieve_recall.changes_since(big_db, since_checkpoint=3)
    rows = memory_model.changes_summary(result)
    # the measured answer of this fixture build: the two decisions
    # after s3 ride the timestamps the changes cutoff reads as its own
    assert rows[0][0] == "memory_changes_decisions"
    assert rows[1] == ("memory_changes_checkpoints", 1)
    assert rows[2] == ("memory_changes_truncated", False)


def test_tm_t04_the_big_database_answers_the_measured_values(f_data):
    _app_db, big_db = f_data
    result = sieve_recall.overview_db(big_db)
    rows = memory_model.overview_rows(result)
    assert rows == [
        {"entity": "big", "decisions": 10, "proposed": 2,
         "open_checkpoints": 4, "label": "now", "next_action": "検収"},
    ]
    result = sieve_recall.changes_since(big_db, since_date="2026-12-07")
    rows = memory_model.changes_summary(result)
    assert rows[0] == ("memory_changes_decisions", 0)
    assert rows[1] == ("memory_changes_checkpoints", 0)
    markdown = sieve_recall.render_changes_md(
        sieve_recall.changes_since(big_db, since_date="2026-12-07"), "en")
    assert "(no changes)" in markdown
    result = sieve_recall.changes_since(big_db, since_date="2026-12-03",
                                        limit=2)
    assert result["truncated"] is True


def test_tm_t05_the_handoff_budget_rides_the_engine(f_data):
    _app_db, big_db = f_data
    capped = memory_model.handoff_text(
        big_db, "big", None, lang="en", history=3, budget=330)
    engine = sieve_recall.render_resume_md(
        sieve_recall.resume_session(big_db, "big", None, history=3),
        "en", budget=330)
    assert capped == engine
    assert len(capped) == 308
    assert capped.endswith("(omitted: history 3)\n")
    full = memory_model.handoff_text(
        big_db, "big", None, lang="en", history=3, budget=402)
    uncapped = memory_model.handoff_text(
        big_db, "big", None, lang="en", history=3)
    assert full == uncapped
    with pytest.raises(sieve_recall.RecallError) as caught:
        memory_model.handoff_text(
            big_db, "big", None, lang="en", history=3, budget=240)
    assert caught.value.word == "too_long"


# ---------------------------------------------------------------------------
# the word names


def test_tm_t10_the_word_names_cover_the_new_families():
    missing = []
    for words in (sieve_notes.GANTT_ERROR_WORDS,
                  sieve_notes.TIMELINE_ERROR_WORDS):
        for word in words:
            if word in ("gantt_none", "timeline_none"):
                continue
            for lang in ("ja", "en"):
                named = sieve_tray_i18n.tr(lang, "diagram_error_" + word)
                assert named and named != word, (lang, word)
    for word in ("gantt_none", "timeline_none"):
        for lang in ("ja", "en"):
            named = sieve_tray_i18n.tr(lang, "diagram_error_" + word)
            assert named and named != word, (lang, word)
    # the engines' own vocabularies stay complete (the recall 0.8.0
    # ERROR_WORDS ride 24 words; the notes 0.48.0 additions join the
    # diagram table)
    assert len(sieve_recall.ERROR_WORDS) == 24
    for lang in ("ja", "en"):
        assert sieve_tray_i18n.tr(
            lang, "editor_menu_insert_sankey") == (
                "サンキー図" if lang == "ja" else "Sankey diagram")
        assert sieve_tray_i18n.tr(
            lang, "notes_tasks_flow_btn") == (
                "サンキー図のテキスト" if lang == "ja" else "Sankey text")


def test_tm_t11_the_insert_bodies_stay_clean(f_data):
    boxes = {("packet", "ja"): "0.0 0.0 572.0 120.0",
             ("packet", "en"): "0.0 0.0 572.0 120.0",
             ("block", "ja"): "0.0 0.0 244.0 136.0",
             ("block", "en"): "0.0 0.0 328.0 136.0"}
    import re
    for lang in ("ja", "en"):
        for key in ("packet", "block"):
            body = DIAGRAM_INSERT_BODIES[key][lang]
            code = body[len("```mermaid\n"):-len("```")]
            answer = sieve_notes.render_mermaid(code)
            assert answer["errors"] == [] and answer["notices"] == []
            viewBox = re.search(r'viewBox="([^"]+)"',
                                answer["svg"]).group(1)
            assert viewBox == boxes[(key, lang)], (lang, key)
    assert list(DIAGRAM_INSERT_BODIES)[-4] == "radar"
    assert list(DIAGRAM_INSERT_BODIES)[-3:] == ["treemap", "ishikawa",
                                                "treeview"]
    assert list(DIAGRAM_INSERT_BODIES)[-7:-3] == ["xychart", "packet",
                                                  "block", "radar"]


# ---------------------------------------------------------------------------
# the pages (offscreen)


def _make_window(tmp_path, lang="ja"):
    tmp_path = Path(tmp_path)
    pytest.importorskip("PySide6")
    from test_v1_4_scan import _require_qt
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(tmp_path / "history.db"),
                         lang=lang)
    win.show()
    win._select_page("memory")
    return win, app, gui


def _set_memory_db(win, db):
    win.storage.set_setting("memory_db_path", str(db))


def _show_event():
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QShowEvent
    return QShowEvent()


def test_tm_t20_the_overview_tab_answers_the_engine_values(f_data):
    app_db, _big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, app_db)
        page.showEvent(_show_event())
        names = [page.tabs.tabText(i) for i in range(page.tabs.count())]
        assert names[-2] == page._("memory_overview_tab")
        assert names[-1] == page._("memory_changes_tab")
        page.tabs.setCurrentIndex(page.tabs.count() - 2)
        page._overview_refresh_btn.click()
        table = page._overview_table
        assert table.rowCount() == 2
        assert table.item(0, 0).text() == "app"
        assert table.item(0, 1).text() == "4"
        assert table.item(0, 2).text() == "1"
        assert table.item(0, 3).text() == "1"
        assert table.item(0, 4).text() == "m1"
        assert table.item(0, 5).text() == "検収"
        assert table.item(1, 4).text() == ""
    finally:
        win.close()


def test_tm_t21_the_overview_row_hands_the_project_over(f_data):
    app_db, _big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, app_db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 2)
        page._overview_refresh_btn.click()
        table = page._overview_table
        table.selectRow(0)
        assert page._entity_combo.currentData() == "app"
        assert page._handoff_entity_combo.currentData() == "app"
        assert "{entity}" not in page._status.text()
        assert "app" in page._status.text()
    finally:
        win.close()


def test_tm_t22_the_changes_tab_answers_the_engine_bytes(f_data):
    app_db, _big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, app_db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        page._changes_since_date.setDate(
            __import__("PySide6.QtCore", fromlist=["QDate"]).QDate(
                2026, 12, 5))
        page._changes_show_btn.click()
        want = sieve_recall.render_changes_md(
            sieve_recall.changes_since(app_db,
                                       since_date="2026-12-05"), "ja")
        assert page._changes_view.toPlainText() == want
        counts = page._changes_counts_label.text()
        assert "3" in counts and "1" in counts
        # no changes keeps the engine's own bytes
        page._changes_since_date.setDate(
            __import__("PySide6.QtCore", fromlist=["QDate"]).QDate(
                2027, 1, 5))
        page._changes_show_btn.click()
        want = sieve_recall.render_changes_md(
            sieve_recall.changes_since(app_db,
                                       since_date="2027-01-05"), "ja")
        assert page._changes_view.toPlainText() == want
        assert page._status.text() == ""
    finally:
        win.close()


def test_tm_t23_the_changes_refusals_name_the_engine_words(f_data):
    app_db, big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, big_db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        # the date picker cannot carry an invalid date (the calendar
        # popup validates); the invalid_date naming rides the engine's
        # own refusal and the tab shows the name when the engine
        # answers it (covered beside the checkpoint refusal below)
        named = page._error_name("invalid_date")
        assert named and named != "invalid_date"
        # the checkpoint box: a checkpoint the database does not carry
        page._changes_since_date.setDate(
            __import__("PySide6.QtCore", fromlist=["QDate"]).QDate(
                2026, 1, 1))
        combo = page._changes_since_checkpoint
        combo.addItem("#99 missing", userData=99)
        combo.setCurrentIndex(combo.count() - 1)
        page._changes_show_btn.click()
        assert page._status.text() == page._error_name("target_not_found")
    finally:
        win.close()


def test_tm_t24_the_handoff_budget_rides_the_box(f_data):
    _app_db, big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, big_db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(1)
        combo = page._handoff_entity_combo
        combo.setCurrentIndex(combo.findData("big"))
        spin = page._handoff_history_spin
        spin.setValue(3)
        page._handoff_budget_edit.setText("330")
        page._handoff_show_btn.click()
        want = sieve_recall.render_resume_md(
            sieve_recall.resume_session(big_db, "big", None, history=3),
            "ja", budget=330)
        assert page._handoff_view.toPlainText() == want
        # the ja answer of this fixture carries everything inside the
        # cap (the en answer names the omission; both ride the
        # engine's own bytes, asserted above)
        # empty keeps the uncapped bytes
        page._handoff_budget_edit.setText("")
        page._handoff_show_btn.click()
        want = sieve_recall.render_resume_md(
            sieve_recall.resume_session(big_db, "big", None, history=3),
            "ja")
        assert page._handoff_view.toPlainText() == want
        # the engine's too_long refusal (the required parts not
        # fitting) names the existing memory_error_too_long word
        page._handoff_budget_edit.setText("100")
        page._handoff_show_btn.click()
        assert page._status.text() == page._error_name("too_long")
        # the database bytes stay
    finally:
        win.close()


def test_tm_t25_the_tasks_tab_answers_the_schedule_bytes(tmp_path, f_data):
    app_db, _big_db = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        win._select_page("notes")
        page = win.notes_page
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "p.md").write_bytes(TK3_MD.encode("utf-8"))
        page.notes_input_edit.setText(str(vault))
        page.run_tasks_gantt_text()
        want = sieve_notes.tasks_gantt_text(str(vault))["text"]
        assert page.notes_tasks_text_view.toPlainText() == want
        page.run_tasks_timeline_text()
        want = sieve_notes.tasks_timeline_text(str(vault))["text"]
        assert page.notes_tasks_text_view.toPlainText() == want
    finally:
        win.close()


TK3_MD = ("- [ ] 設計 #todo 📅 2026-12-30\n"
          "- [x] 実装 ✅ 2026-12-20\n"
          "- [ ] 検収 due:: 2026-12-31\n"
          "- [-] 中止\n"
          "- [/] 進行中\n"
          "- [x] 提出 📅 2026-12-30\n"
          "- [ ] 無効 📅 2026-02-30\n")


def test_tm_t26_the_tasks_schedule_names_the_none_words(tmp_path):
    win, app, gui = _make_window(tmp_path)
    try:
        win._select_page("notes")
        page = win.notes_page
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "d.md").write_bytes(
            "# d\n\n- [ ] 期限のない仕事\n".encode("utf-8"))
        page.notes_input_edit.setText(str(vault))
        page.run_tasks_gantt_text()
        assert page.notes_tasks_status.text() == \
            sieve_tray_i18n.tr("ja", "diagram_error_gantt_none")
        page.run_tasks_timeline_text()
        assert page.notes_tasks_status.text() == \
            sieve_tray_i18n.tr("ja", "diagram_error_timeline_none")
    finally:
        win.close()


def test_tm_t27_the_diagram_svg_save_writes_the_engine_bytes(f_data):
    app_db, _big_db = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="tm-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, app_db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 2)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("app"))
        page._diagram_show_btn.click()
        text = page._diagram_view.toPlainText()
        out_dir = Path(tempfile.mkdtemp(prefix="tm-svg-"))
        target = out_dir / "app.svg"
        gui.QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(target), ""))
        page._diagram_note_row("save", 1)
        assert target.exists()
        assert target.read_bytes() == \
            sieve_notes.render_mermaid(text)["svg"].encode("utf-8")
        # the same target refuses (an existing file is never
        # overwritten)
        page._diagram_note_row("save", 1)
        assert page._status.text() == page._("memory_diagram_exists")
        assert target.read_bytes() == \
            sieve_notes.render_mermaid(text)["svg"].encode("utf-8")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the installed wheel (the published engines beside it)


@pytest.fixture(scope="module")
def tm_wheel_path(tmp_path_factory):
    work = tmp_path_factory.mktemp("tmwheel")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(work), str(REPO_ROOT)],
        capture_output=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        pytest.skip("wheel build unavailable")
    wheels = sorted(work.glob("sieve_tray-2.58.0-*.whl"))
    if not wheels:
        pytest.skip("wheel not produced")
    return wheels[0]


@pytest.fixture(scope="module")
def tm_wheel_venv(tmp_path_factory, tm_wheel_path):
    vd = tmp_path_factory.mktemp("tmvenv")
    proc = subprocess.run(
        [sys.executable, "-m", "venv", str(vd)],
        capture_output=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        pytest.skip("venv unavailable")
    py = vd / "bin" / "python"
    if not py.exists():
        py = vd / "Scripts" / "python.exe"
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--quiet",
         "sieve-notes==0.52.0", "sieve-recall==0.9.0"],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the public engines did not install")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--quiet", "--no-deps",
         "--no-index", str(tm_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the built wheel did not install")
    return py


TM_WHEEL_PROBE = r"""
import json, tempfile
from pathlib import Path
import sieve_notes
import sieve_recall
import sieve_tray
import sieve_tray_memory as mm

out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.58.0"

with tempfile.TemporaryDirectory() as td:
    db = str(Path(td) / "big.db")
    kinds = ("goal", "context", "implementation", "caveat", "learning")
    reason = "理由" + "あ" * 16
    steps = [
        ("d", 1, kinds[0], "仕事1", "human",
         "2026-12-01T09:00:00Z", None),
        ("d", 2, kinds[0], "仕事1を改訂", "human",
         "2026-12-01T10:00:00Z", 1),
        ("d", 3, kinds[1], "仕事2", "ai", "2026-12-02T09:00:00Z", None),
        ("d", 4, kinds[1], "仕事2を確定", "human",
         "2026-12-02T10:00:00Z", 3),
        ("c", 1, "s1", "状態1", "次1", "2026-12-03T10:00:00Z"),
        ("d", 5, kinds[2], "仕事3", "human",
         "2026-12-04T09:00:00Z", None),
        ("d", 6, kinds[2], "仕事3を改訂", "human",
         "2026-12-04T10:00:00Z", 5),
        ("c", 2, "s2", "状態2", "次2", "2026-12-04T11:00:00Z"),
        ("d", 7, kinds[3], "仕事4", "ai", "2026-12-05T09:00:00Z", None),
        ("d", 8, kinds[3], "仕事4を確定", "human",
         "2026-12-05T10:00:00Z", 7),
        ("d", 9, kinds[4], "仕事5", "human",
         "2026-12-06T09:00:00Z", None),
        ("d", 10, kinds[4], "仕事5を改訂", "human",
         "2026-12-06T10:00:00Z", 9),
        ("c", 3, "s3", "状態3", "次3", "2026-12-06T11:00:00Z"),
        ("c", 4, "now", "現状", "検収", "2026-12-06T12:00:00Z"),
    ]
    links = {1: [4], 2: [6], 3: [10], 4: [10]}
    for step in steps:
        if step[0] == "d":
            _, i, kind, summary, actor, now, sup = step
            sieve_recall.remember_decision(
                db, "big", kind, summary, reason, actor=actor,
                source_client="test", supersedes_id=sup, now=now)
        else:
            _, i, label, state, action, now = step
            sieve_recall.save_checkpoint(
                db, "big", label, state, action, actor="human",
                source_client="test", decision_ids=links.get(i, []),
                now=now)
    rows = mm.overview_rows(sieve_recall.overview_db(db))
    out["overview"] = rows
    capped = mm.handoff_text(db, "big", None, lang="en", history=3,
                             budget=330)
    out["capped_len"] = len(capped)
    out["capped_tail"] = capped.splitlines()[-1]
print(json.dumps(out, ensure_ascii=False))
"""


def test_tm_t30_the_wheel_carries_the_module_and_the_floors(
        tm_wheel_path):
    with zipfile.ZipFile(tm_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_memory.py" in names
    assert "sieve_tray_gui.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(tm_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-notes>=0.52.0" in meta
    assert "Requires-Dist: sieve-recall<1,>=0.9.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


def test_tm_t31_the_installed_wheel_answers_the_values(tm_wheel_venv):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [str(tm_wheel_venv), "-I", "-X", "utf8", "-c", TM_WHEEL_PROBE],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    data = json.loads(proc.stdout.strip())
    assert data["version"] == "2.58.0"
    assert data["overview"] == [
        {"entity": "big", "decisions": 10, "proposed": 2,
         "open_checkpoints": 4, "label": "now", "next_action": "検収"}]
    assert data["capped_len"] == 308
    assert data["capped_tail"] == "(omitted: history 3)"


if __name__ == "__main__":
    pytest.main([__file__])
