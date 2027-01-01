"""The 2.53.0 Session & Memory page: the request's pure layer, the
word names, the screen and the byte-consistency.

The engine is the published sieve-recall wheel (0.5.0 since the
2.54.0 floor - the measured start; the handoff bytes are the
engine's own render): the fixed data F (the request's measured data - app with five
# decisions, #4
superseded by #5, #2 carrying n.md, lib with the AI's #6, the two
checkpoints holding decisions 1, 2, 3, 5, and n.md rewritten) answers
the request's measured values on the engine before anything else is
asserted, the pure layer's decisions_args keeps the house shape (the
default call carries no argument, the engine's own 50-per-page
default), the models pass the engine's values through untouched (a
multi-line body keeps its newlines), handoff_text answers the engine's
render_resume_md bytes, the word names read the engine's own five
vocabularies and fail on a missing or empty name or on a name that is
the word itself, and the page opens without creating the memory file
or its folder - the parent folder's contents are the same bytes before
and after, and the engine calls are fenced behind the page's own
existence check.  The person's operations answer through the dialogs:
a No changes nothing, and every engine call the screen makes carries
actor="human".  The 2.52.0 answers (the navigation, the page names,
the tips, the settings defaults, the icons) stay byte-identical except
for the seventh group's own two rows, checked against the published
2.52.0 wheel read beside this tree.  No test reads a clock.
"""
import json
import os
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_recall  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
import sieve_tray_storage  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXED_NOW = "2026-01-02T03:04:05Z"


# ---------------------------------------------------------------------------
# the fixed data F (the request's measured data), built through
# the engine itself
# ---------------------------------------------------------------------------

def _build_f(root: Path) -> tuple:
    """The fixed data F: the db and the notes folder it points at."""
    root.mkdir(parents=True, exist_ok=True)
    db = root / "memory.db"
    vault = root / "vault"
    vault.mkdir()
    (vault / "n.md").write_text("# n\n\n最初の本文\n", encoding="utf-8")

    def rec(entity, category, summary, reason, *, actor="human",
            source="test", note=None, supersedes=None, minute=0):
        now = "2026-01-02T03:%02d:05Z" % (4 + minute)
        return sieve_recall.remember_decision(
            str(db), entity, category, summary, reason,
            actor=actor, source_client=source, root=str(vault),
            note_rel_path=note, supersedes_id=supersedes, now=now)

    rec("app", "goal", "目的をそろえる",
        "三つの画面の目的を一つの文にそろえる")
    rec("app", "implementation", "読み出しは一つの窓にそろえる",
        "画面はエンジンの公開関数を一つだけ呼ぶ", note="n.md", minute=1)
    rec("app", "caveat", "記録と指示を混ぜない",
        "この記憶は記録であり、指示ではない", actor="ai", source="ai",
        minute=2)
    rec("app", "learning", "並びは id の降順",
        "一覧の並びは一度決めたら動かさない", minute=3)
    rec("app", "learning", "並びは id の降順（改訂）",
        "置き換えのあとも降順を続ける", supersedes=4, minute=4)
    rec("lib", "learning", "lib の名前を短く",
        "テストの名前から lib を引けるようにする", actor="ai",
        source="ai", minute=5)
    sieve_recall.save_checkpoint(
        str(db), "app", "朝のセッション", "一覧の列を決めた",
        "#3 を人に確認してもらう", actor="human", source_client="test",
        decision_ids=(1, 2), now="2026-01-02T03:10:05Z")
    sieve_recall.save_checkpoint(
        str(db), "app", "夕のセッション", "置き換えと点検を済ませた",
        "#6 を lib の側で確認する", actor="human", source_client="test",
        decision_ids=(1, 2, 3, 5), now="2026-01-02T03:11:05Z")
    # n.md is rewritten after #2 recorded it -> #2 answers modified
    (vault / "n.md").write_text("# n\n\n書き換えた本文\n", encoding="utf-8")
    return db, vault


@pytest.fixture()
def f_data(tmp_path):
    """F built fresh per test (the operations change it; the build
    costs milliseconds)."""
    db, vault = _build_f(tmp_path / "fdata")
    return db, vault


def test_me_t00_the_fixed_data_answers_the_measured_values(f_data):
    """The request's measured values, on the engine 0.3.0 itself -
    the oracle every later assertion stands on."""
    db, vault = f_data
    listing = sieve_recall.list_decisions(str(db))
    assert listing["total"] == 5
    assert [item["id"] for item in listing["items"]] == [6, 5, 3, 2, 1]
    proposed = sieve_recall.list_decisions(str(db), review="proposed")
    assert [item["id"] for item in proposed["items"]] == [6, 3]
    audit = sieve_recall.audit_drift(str(db), root=str(vault))
    assert dict(audit["counts"]) == {
        "fresh": 0, "modified": 1, "missing": 0, "unlinked": 7,
        "unverified": 0}
    assert audit["records"] == 8
    assert [(it["kind"], it["id"], it["drift_status"])
            for it in audit["items"]] == [("decision", 2, "modified")]
    st = sieve_recall.stats(str(db))
    assert st["decisions"]["total"] == 6
    assert st["decisions"]["review"] == {"proposed": 2, "confirmed": 4}
    assert st["checkpoints"]["total"] == 2
    assert st["entities"] == 2
    assert sieve_recall.get_checkpoint(str(db), 2)["decision_ids"] == \
        [1, 2, 3, 5]
    assert sieve_recall.get_checkpoint(str(db), 1)["decision_ids"] == \
        [1, 2]


# ---------------------------------------------------------------------------
# the pure layer: the call's arguments and the row builders
# ---------------------------------------------------------------------------

def test_me_t01_the_decision_args_keep_the_house_shape():
    # the default call carries no argument (the engine's own defaults
    # ride, the 50-per-page paging included), and only the filters the
    # screen narrows by enter the mapping
    assert memory_model.decisions_args() == {}
    assert memory_model.decisions_args(
        review="proposed", entity="lib") == \
        {"entity": "lib", "review": "proposed"}
    assert memory_model.decisions_args(
        entity="app", category="goal", query="降順",
        include_superseded=True) == {
            "entity": "app", "category": "goal", "query": "降順",
            "include_superseded": True}
    assert memory_model.decisions_args(offset=50) == {"offset": 50}
    # an empty query and a zero offset stay out like untouched filters
    assert memory_model.decisions_args(query="", offset=0) == {}


def test_me_t02_the_decision_rows_follow_the_engine_order(f_data):
    db, vault = f_data
    result = sieve_recall.list_decisions(str(db))
    rows = memory_model.decisions_model(result)
    # the engine's own order (the descending id), never re-sorted
    assert [row["id"] for row in rows] == [6, 5, 3, 2, 1]
    # the request's column order, on every row
    assert list(rows[0].keys()) == ["id", "entity", "category",
                                    "summary", "review", "drift_status",
                                    "source_client"]
    assert rows[-1]["category"] == "goal"
    assert rows[-1]["review"] == "confirmed"
    # the values are the engine's own, verbatim
    engine_item = result["items"][-1]
    for key, value in rows[-1].items():
        assert value == engine_item[key]


def test_me_t03_the_detail_pairs_carry_the_engine_values(f_data):
    db, vault = f_data
    result = sieve_recall.get_decision(str(db), 5)
    pairs = memory_model.detail_model(result)
    values = dict(pairs)
    assert values["memory_detail_id"] == 5
    assert values["memory_detail_supersedes"] == 4
    assert values["memory_detail_superseded_by"] is None
    assert values["memory_detail_chain"] == [4, 5]
    assert values["memory_detail_checkpoints"] == [2]
    assert values["memory_detail_entity"] == "app"
    # the pair keys are the screen's own i18n keys, in a fixed order
    assert [key for key, _value in pairs] == [
        key for key, _value in memory_model.detail_model({})]


def test_me_t04_the_audit_model_reads_the_engine_vocab_order(f_data):
    db, vault = f_data
    audit = sieve_recall.audit_drift(str(db), root=str(vault))
    model = memory_model.audit_model(audit)
    assert [key for key, _value in model["counts"]] == \
        [f"memory_drift_{state}" for state in sieve_recall.DRIFT_STATES]
    assert dict(model["counts"])["memory_drift_modified"] == 1
    assert model["records"] == 8
    assert model["items"] == [("decision", 2, "app", "modified")]


def test_me_t05_the_stats_rows_walk_the_engine_vocabularies(f_data):
    db, vault = f_data
    st = sieve_recall.stats(str(db))
    rows = memory_model.stats_rows(st)
    assert [key for key, _value in rows] == [
        "memory_stats_decisions_total",
        *[f"memory_review_{state}" for state in
          sieve_recall.REVIEW_STATES],
        *[f"memory_category_{name}" for name in
          sieve_recall.DECISION_CATEGORIES],
        "memory_stats_checkpoints_total",
        *[f"memory_status_{name}" for name in
          sieve_recall.CHECKPOINT_STATUSES],
        "memory_stats_entities",
    ]
    values = dict(rows)
    assert values["memory_stats_decisions_total"] == 6
    assert values["memory_review_proposed"] == 2
    assert values["memory_review_confirmed"] == 4
    assert values["memory_category_goal"] == 1
    assert values["memory_status_open"] == 2
    assert values["memory_stats_entities"] == 2


def test_me_t06_the_handoff_text_answers_the_engine_bytes(f_data):
    db, vault = f_data
    for lang in ("ja", "en"):
        text = memory_model.handoff_text(
            str(db), "app", None, root=str(vault), lang=lang)
        engine = sieve_recall.render_resume_md(
            sieve_recall.resume_session(str(db), "app", None,
                                        root=str(vault)), lang)
        assert text == engine
        assert text.endswith("\n") and "\r" not in text
    # a named session rides the engine's own label lane
    text = memory_model.handoff_text(
        str(db), "app", "朝のセッション", root=str(vault), lang="ja")
    engine = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "app", "朝のセッション",
                                    root=str(vault)), "ja")
    assert text == engine
    assert "一覧の列を決めた" in text


def test_me_t07_the_memory_db_path_rides_the_settings():
    # the empty setting answers the engine's own default place
    assert memory_model.memory_db_path(
        {"memory_db_path": ""}) == sieve_recall.DEFAULT_DB_PATH
    assert memory_model.memory_db_path({}) == sieve_recall.DEFAULT_DB_PATH
    assert str(sieve_recall.DEFAULT_DB_PATH).endswith(
        os.path.join(".sieve-tray", "memory.db"))
    # a non-empty setting answers that path, expanded
    want = Path("~/where/memory.db").expanduser()
    assert memory_model.memory_db_path(
        {"memory_db_path": "~/where/memory.db"}) == want
    # the storage shape (get_setting) reads the same way
    class _Store:
        def get_setting(self, key):
            return {"memory_db_path": "/x/y.db"}.get(key) or ""
    assert memory_model.memory_db_path(_Store()) == Path("/x/y.db")
    assert memory_model.memory_db_ready("/nonexistent/x.db") is False
    assert memory_model.memory_db_ready(sys.executable) is True


def test_me_t08_the_word_names_cover_the_engine_vocabularies():
    """The request's completeness check: every word of the engine's five
    vocabularies carries its name in both languages, the name is not
    empty and is not the word itself (the engine 0.3.0 wheel is the
    start; a later engine adds a word and this test names it)."""
    vocab = (
        ([f"memory_error_{word}" for word in sieve_recall.ERROR_WORDS],
         sieve_recall.ERROR_WORDS),
        ([f"memory_review_{word}" for word in sieve_recall.REVIEW_STATES],
         sieve_recall.REVIEW_STATES),
        ([f"memory_category_{word}" for word in
          sieve_recall.DECISION_CATEGORIES],
         sieve_recall.DECISION_CATEGORIES),
        ([f"memory_drift_{word}" for word in sieve_recall.DRIFT_STATES],
         sieve_recall.DRIFT_STATES),
        ([f"memory_status_{word}" for word in
          sieve_recall.CHECKPOINT_STATUSES],
         sieve_recall.CHECKPOINT_STATUSES),
        # 2.54.0: the doctor's own five kinds join the walk (the keys
        # spell the engine's DOCTOR_KINDS)
        ([f"memory_doctor_{kind}" for kind in sieve_recall.DOCTOR_KINDS],
         sieve_recall.DOCTOR_KINDS),
    )
    for keys, words in vocab:
        assert len(keys) == len(set(words))
        for key, word in zip(keys, words):
            for lang in ("ja", "en"):
                name = tr(lang, key)
                assert name, f"empty name: {lang} {key}"
                assert name != key, f"missing key: {lang} {key}"
                assert name != word, \
                    f"the word itself as the name: {lang} {key} {name!r}"
    # the guide sentences name the word's own case, word for word
    assert tr("en", "memory_error_human_only") == \
        "Only the person may do this; the AI client may not."
    assert tr("ja", "memory_error_out_exists") == \
        "保存先がすでにあるため、何も書きませんでした。"
    # the detail pane's own keys carry their names too (the labels are
    # the i18n keys the pure layer answers)
    for key, _value in memory_model.detail_model({}):
        for lang in ("ja", "en"):
            name = tr(lang, key)
            assert name and name != key, f"missing name: {lang} {key}"
    assert tr("ja", "memory_detail_superseded_by") == "置き換えられた判断"
    assert tr("en", "memory_detail_superseded_by") == "Superseded by"


def test_me_t09_the_bodies_pass_through_untouched(f_data):
    """A multi-line body keeps its newlines and its headings in the
    table cell and in the detail pairs; the handoff text is the
    engine's own bytes, which fold the body the engine's way - Tray
    adds and rewrites neither."""
    db, vault = f_data
    body = "a\n# 見出し\n- b"
    sieve_recall.remember_decision(
        str(db), "body-e2e", "goal", body, body,
        actor="human", source_client="test", now=FIXED_NOW)
    result = sieve_recall.list_decisions(str(db), entity="body-e2e")
    rows = memory_model.decisions_model(result)
    assert rows[0]["summary"] == body
    detail = dict(memory_model.detail_model(
        sieve_recall.get_decision(str(db), rows[0]["id"])))
    assert detail["memory_detail_summary"] == body
    assert detail["memory_detail_reason"] == body
    handoff = memory_model.handoff_text(
        str(db), "body-e2e", None, lang="ja")
    engine = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "body-e2e", None), "ja")
    assert handoff == engine
    assert "# 見出し" not in handoff  # the engine folds it, Tray does not


def test_me_t10_the_settings_carry_the_two_new_keys():
    with tempfile.TemporaryDirectory() as td:
        store = sieve_tray_storage.Storage(Path(td) / "history.db")
        # the defaults read the empty string (the engine's own default
        # place and no audit folder yet)
        assert store.get_setting("memory_db_path") == ""
        assert store.get_setting("memory_root") == ""
        # the four older keys keep their 2.52.0 values
        assert store.get_setting("export_dir") == str(Path.home())
        assert store.get_setting("history_retention") == "50"
        assert store.get_setting("language") == "en"
        assert store.get_setting("audit_modifier_vocab_path") == ""
        # the page's picks are remembered
        store.set_setting("memory_db_path", "/where/memory.db")
        store.set_setting("memory_root", "/where/vault")
        assert store.get_setting("memory_db_path") == "/where/memory.db"
        assert store.get_setting("memory_root") == "/where/vault"


# ---------------------------------------------------------------------------
# the screen: the four tabs offscreen (the existing capture style)
# ---------------------------------------------------------------------------

def _make_window(tmp_path, lang="ja"):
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


def _select_rows(table, rows):
    """Clear and select the given rows (one selection per call)."""
    from PySide6.QtCore import QItemSelectionModel
    model = table.selectionModel()
    first = True
    for row in rows:
        model.select(
            table.model().index(row, 0),
            (QItemSelectionModel.SelectionFlag.ClearAndSelect if first
             else QItemSelectionModel.SelectionFlag.Select)
            | QItemSelectionModel.SelectionFlag.Rows)
        first = False


def test_me_t11_opening_without_the_file_creates_nothing(tmp_path):
    """The request's ruling: opening the page with the file away
    shows the guidance, and the parent folder's contents are the same
    before and after - no file, no folder, no engine call."""
    db, vault = _build_f(tmp_path / "unused")
    engine_calls = []
    real_list = sieve_recall.list_entities

    def spy(*args, **kwargs):
        engine_calls.append("list_entities")
        return real_list(*args, **kwargs)

    win, app, gui = _make_window(tmp_path)
    try:
        sieve_recall.list_entities = spy
        page = win.memory_page
        missing = tmp_path / "missing-dir" / "memory.db"
        _set_memory_db(win, missing)
        page.showEvent(_show_event())
        assert page._stack.currentIndex() == 0  # the guidance pane
        assert "記憶のファイルがまだありません" in page._guidance_title.text()
        assert str(missing) in page._guidance_place.text()
        assert engine_calls == []  # no engine entry happened
        # the parent folder was not created (the same contents as
        # before the open: nothing)
        assert not missing.parent.exists()
        assert not missing.exists()
        # the drop candidates never carry the page (the manual shape):
        # a folder drop fills the input pages, memory is not one of them
        assert "memory" not in [key for key, _mode, _accepted in
                                gui.drop_candidates([tmp_path])]
        assert not gui.PAGE_DEFS[
            [d["key"] for d in gui.PAGE_DEFS].index("memory")
        ].get("folder_input")
        assert gui.PAGE_DEFS[
            [d["key"] for d in gui.PAGE_DEFS].index("memory")
        ].get("file_exts") is None
    finally:
        win.close()


def _show_event():
    """A real QShowEvent for the showEvent call."""
    from PySide6.QtGui import QShowEvent
    return QShowEvent()


def test_me_t12_the_tabs_follow_the_fixed_data(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        assert page._stack.currentIndex() == 1  # the work pane
        # 2.55.0: the diagram tab joins the four (the four ride their
        # own places, the new one rides last)
        assert [page.tabs.tabText(i) for i in range(page.tabs.count())] \
            == [tr("ja", "memory_list_tab"), tr("ja", "memory_handoff_tab"),
                tr("ja", "memory_audit_tab"), tr("ja", "memory_admin_tab"),
                tr("ja", "memory_diagram_tab"),
                tr("ja", "memory_overview_tab"),
                tr("ja", "memory_changes_tab")]
        table = page._decision_table
        assert table.rowCount() == 5
        assert [int(table.item(r, 0).text()) for r in range(5)] == \
            [6, 5, 3, 2, 1]
        assert [table.horizontalHeaderItem(c).text()
                for c in range(table.columnCount())] == [
            tr("ja", "memory_col_id"), tr("ja", "memory_col_entity"),
            tr("ja", "memory_col_category"), tr("ja", "memory_col_summary"),
            tr("ja", "memory_col_review"), tr("ja", "memory_col_drift"),
            tr("ja", "memory_col_source")]
        assert table.item(0, 1).text() == "lib"
        assert table.item(1, 4).text() == "confirmed"
        # the drift column reads the notes through the remembered audit
        # root: with it, #2 answers modified (the engine's own words)
        win.storage.set_setting("memory_root", str(vault))
        page.refresh_decisions()
        # the row order rides the descending id: 6, 5, 3, 2, 1 - the
        # linked note sits on the id 2 row
        assert table.item(3, 5).text() == "modified"
        win.storage.set_setting("memory_root", "")
        page.refresh_decisions()
        assert table.item(3, 5).text() == "unverified"
        # the checkpoints ride below: two rows, the engine's own values
        cp = page._checkpoint_table
        assert cp.rowCount() == 2
        assert cp.item(0, 3).text() == "open"
        # the manage tab's counts: the engine's own numbers
        page.tabs.setCurrentIndex(3)
        stats = page._stats_table
        assert stats.rowCount() == len(memory_model.stats_rows(
            sieve_recall.stats(str(db))))
        page._check_run_btn.click()
        check = page._check_table
        assert check.item(0, 0).text() == "ok"
        assert check.item(0, 1).text() == "1"
        assert check.item(0, 2).text() == "6"
        assert check.item(0, 3).text() == "2"
        # the nav carries the seventh group with its own name
        assert win._("grp_memory_tab") == "AI の記憶"
        assert win._("memory_tab") == "セッションと記憶"
    finally:
        win.close()


def test_me_t13_the_detail_pane_carries_the_body_verbatim(tmp_path,
                                                          f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        table = page._decision_table
        # the lib row (id 6, the AI's own words) carries its reason
        _select_rows(table, [0])
        assert page._detail_box.title() == "判断 #6"
        detail = sieve_recall.get_decision(str(db), 6)
        assert page._detail_labels["memory_detail_reason"].text() == \
            detail["reason"]
        assert page._detail_labels["memory_detail_summary"].text() == \
            detail["summary"]
        # the superseded row's chain rides the engine's own answer
        _select_rows(table, [1])  # id 5 (show superseded off: id 5
        # is not superseded - #4 is; #5 stays in the default list)
        assert page._detail_labels["memory_detail_chain"].text() == \
            str(sieve_recall.get_decision(str(db), 5)["chain"])
    finally:
        win.close()


def test_me_t14_the_filters_and_the_confirm_all_gate(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        assert page._confirm_all_btn.isEnabled() is False
        pos = page._entity_combo.findData("app")
        page._entity_combo.setCurrentIndex(pos)
        page.refresh_decisions()
        assert page._confirm_all_btn.isEnabled() is True
        table = page._decision_table
        # app shows 1, 2, 3, 5 - #4 is superseded, the engine hides it
        # behind its own default
        assert table.rowCount() == 4
        assert [int(table.item(r, 0).text()) for r in
                range(table.rowCount())] == [5, 3, 2, 1]
        review_pos = page._review_combo.findData("proposed")
        page._review_combo.setCurrentIndex(review_pos)
        page.refresh_decisions()
        assert table.rowCount() == 1
        assert table.item(0, 0).text() == "3"
        # the category and the query narrow through the pure layer
        cat_pos = page._category_combo.findData("learning")
        page._category_combo.setCurrentIndex(cat_pos)
        page.refresh_decisions()
        assert table.rowCount() == 0  # app's learning rows are #4/#5;
        # #5 is confirmed and #4 superseded, so the proposed lens is
        # empty - the engine's own answer
    finally:
        win.close()


def test_me_t15_the_dialog_no_changes_nothing(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        table = page._decision_table
        _select_rows(table, [2])  # id 3, proposed
        page._ask = lambda *a, **k: False  # the dialog answers No
        page.confirm_selected()
        page.delete_selected()
        assert sieve_recall.get_decision(str(db), 3)["review"] == \
            "proposed"
        # the same selection with Yes confirms (actor="human")
        page._ask = lambda *a, **k: True
        page.confirm_selected()
        assert sieve_recall.get_decision(str(db), 3)["review"] == \
            "confirmed"
        # the confirm-all rides the entity filter and its own dialog
        page._entity_combo.setCurrentIndex(
            page._entity_combo.findData("app"))
        page.refresh_decisions()
        page._ask = lambda *a, **k: False
        page.confirm_all_proposed()
        rows = sieve_recall.list_decisions(str(db), review="proposed")
        assert [it["id"] for it in rows["items"]] == [6]
        page._ask = lambda *a, **k: True
        page.confirm_all_proposed()
        rows = sieve_recall.list_decisions(str(db), review="proposed")
        assert [it["id"] for it in rows["items"]] == [6]  # lib stays
    finally:
        win.close()


def test_me_t16_the_checkpoint_operations(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(0)
        cp = page._checkpoint_table
        assert cp.rowCount() == 2
        _select_rows(cp, [0])  # id 2 (the newest first)
        page._cp_close_btn.click()
        assert sieve_recall.get_checkpoint(str(db), 2)["status"] == \
            "closed"
        page._cp_open_btn.click()
        assert sieve_recall.get_checkpoint(str(db), 2)["status"] == "open"
        page._cp_confirm_btn.click()
        assert sieve_recall.get_checkpoint(str(db), 2)["review"] == \
            "confirmed"
        # the delete carries the same dialog; No keeps the record
        page._ask = lambda *a, **k: False
        page._cp_delete_btn.click()
        assert sieve_recall.get_checkpoint(str(db), 2)["status"] == "open"
        page._ask = lambda *a, **k: True
        page._cp_delete_btn.click()
        with pytest.raises(sieve_recall.RecallError):
            sieve_recall.get_checkpoint(str(db), 2)
        page.refresh_checkpoints()
        assert cp.rowCount() == 1
        assert cp.item(0, 0).text() == "1"
    finally:
        win.close()


def test_me_t17_the_handoff_tab_answers_the_engine_bytes(tmp_path,
                                                         f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        win.storage.set_setting("memory_root", str(vault))
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(1)
        pos = page._handoff_entity_combo.findData("app")
        page._handoff_entity_combo.setCurrentIndex(pos)
        labels = [page._handoff_session_combo.itemData(i) for i in
                  range(page._handoff_session_combo.count())]
        assert labels == ["", "夕のセッション", "朝のセッション"]
        page._handoff_show_btn.click()
        engine = sieve_recall.render_resume_md(
            sieve_recall.resume_session(str(db), "app", None,
                                        root=str(vault)), "ja")
        assert page._handoff_view.toPlainText() == engine
        # the named session rides the engine's own lane
        pos = page._handoff_session_combo.findData("朝のセッション")
        page._handoff_session_combo.setCurrentIndex(pos)
        page._handoff_show_btn.click()
        engine = sieve_recall.render_resume_md(
            sieve_recall.resume_session(str(db), "app", "朝のセッション",
                                        root=str(vault)), "ja")
        assert page._handoff_view.toPlainText() == engine
        # the save writes the same bytes into a new .md
        target = tmp_path / "handoff.md"
        import sieve_tray_gui
        sieve_tray_gui.QFileDialog.getSaveFileName = \
            staticmethod(lambda *a, **k: (str(target), ""))
        page.save_handoff()
        assert target.read_bytes() == engine.encode("utf-8")
        # the same name refuses (an existing file is never overwritten)
        page.save_handoff()
        assert page._status.text() == tr("ja", "memory_handoff_exists")
        assert target.read_bytes() == engine.encode("utf-8")
    finally:
        win.close()


def test_me_t18_the_audit_tab_counts(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(2)
        page._audit_root_edit.setText(str(vault))
        page.run_audit()
        counts = page._audit_counts_table
        assert counts.rowCount() == len(sieve_recall.DRIFT_STATES)
        states = [counts.item(r, 0).text() for r in range(counts.rowCount())]
        assert states == [tr("ja", f"memory_drift_{state}") for state
                          in sieve_recall.DRIFT_STATES]
        values = {counts.item(r, 0).text(): counts.item(r, 1).text()
                  for r in range(counts.rowCount())}
        assert values[tr("ja", "memory_drift_modified")] == "1"
        records = page._audit_records_table
        assert records.rowCount() == 1
        assert records.item(0, 0).text() == "decision"
        assert records.item(0, 1).text() == "2"
        assert records.item(0, 2).text() == "app"
        assert records.item(0, 3).text() == "modified"
        # the pick remembers the folder in the settings
        import sieve_tray_gui
        sieve_tray_gui.QFileDialog.getExistingDirectory = \
            staticmethod(lambda *a, **k: str(vault))
        page.pick_audit_root()
        assert win.storage.get_setting("memory_root") == str(vault)
    finally:
        win.close()


def test_me_t19_the_manage_tab_backup_and_export(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(3)
        # the pick remembers the file's place
        import sieve_tray_gui
        sieve_tray_gui.QFileDialog.getOpenFileName = \
            staticmethod(lambda *a, **k: (str(db), ""))
        page.pick_db()
        assert win.storage.get_setting("memory_db_path") == str(db)
        # the backup lands in one new file; the same name refuses
        backup = tmp_path / "backup.db"
        sieve_tray_gui.QFileDialog.getSaveFileName = \
            staticmethod(lambda *a, **k: (str(backup), ""))
        page.run_backup()
        assert backup.exists()
        assert page._status.text() == tr(
            "ja", "memory_backup_done", integrity="ok", d=6, c=2)
        page.run_backup()
        assert page._status.text() == tr(
            "ja", "memory_error_out_exists")
        # the markdown export writes a new folder; the proposed lens
        # rides the checkbox
        out = tmp_path / "export-md"
        out.mkdir()
        sieve_tray_gui.QFileDialog.getExistingDirectory = \
            staticmethod(lambda *a, **k: str(out))
        page.run_export()
        assert page._status.text() == tr(
            "ja", "memory_export_done", d=4, c=2, n=4)
        assert (out / "index.md").exists()
        assert (out / "decisions" / "app.md").exists()
        page._export_proposed_cb.setChecked(True)
        out2 = tmp_path / "export-md2"
        out2.mkdir()
        sieve_tray_gui.QFileDialog.getExistingDirectory = \
            staticmethod(lambda *a, **k: str(out2))
        page.run_export()
        assert page._status.text() == tr(
            "ja", "memory_export_done", d=6, c=2, n=4)
    finally:
        win.close()


def test_me_t20_the_human_operations_carry_actor_human(tmp_path, f_data):
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        seen = []
        real_confirm = sieve_recall.confirm_decision
        real_status = sieve_recall.set_checkpoint_status
        sieve_recall.confirm_decision = \
            lambda *a, **k: seen.append(("confirm", k.get("actor"))) or \
            real_confirm(*a, **k)
        sieve_recall.set_checkpoint_status = \
            lambda *a, **k: seen.append(("status", k.get("actor"))) or \
            real_status(*a, **k)
        try:
            page._ask = lambda *a, **k: True
            _select_rows(page._decision_table, [2])
            page.confirm_selected()
            _select_rows(page._checkpoint_table, [0])
            page._cp_close_btn.click()
        finally:
            sieve_recall.confirm_decision = real_confirm
            sieve_recall.set_checkpoint_status = real_status
        assert ("confirm", "human") in seen
        assert ("status", "human") in seen
        assert all(actor == "human" for _op, actor in seen)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the 2.52.0 byte-consistency: the published wheel's own answers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def legacy_tree(tmp_path_factory):
    """The published 2.52.0 wheel, unpacked beside this tree."""
    work = tmp_path_factory.mktemp("legacy")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "download", "--no-deps", "--quiet",
         "--dest", str(work), "sieve-tray==2.52.0"],
        capture_output=True, encoding="utf-8")
    if proc.returncode != 0:
        pytest.skip("the 2.52.0 wheel is unavailable")
    wheel = sorted(work.glob("sieve_tray-2.52.0-*.whl"))[0]
    tree = work / "tree"
    with zipfile.ZipFile(wheel) as z:
        z.extractall(tree)
    return tree


def _probe(tree):
    env = dict(os.environ)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent
                             / "_me_probe.py"), str(tree)],
        capture_output=True, encoding="utf-8", env=env,
        cwd=str(tree.parent))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    return json.loads(proc.stdout.strip())


NEW_PAGE_KEYS = {"memory", "grp_memory"}
NEW_ICON = "memory"
NEW_SETTING_KEYS = {"memory_db_path", "memory_root"}


def test_me_t21_the_2_52_0_answers_stay_byte_identical(legacy_tree):
    """The navigation, the page rows, the tips, the counted pages, the
    icon names, the settings defaults and the pinned words keep the
    2.52.0 bytes; the seventh group's own two rows, its one icon and
    its two settings are the only additions."""
    old = _probe(legacy_tree)
    new = _probe(REPO_ROOT)
    # the navigation rows: the same heads and pages in the same order,
    # with the seventh group's own two keys added between the records
    # group and the history group
    pos = old["heads"].index("grp_records") + 1
    assert (old["heads"][:pos] + ["grp_memory"]
            + old["heads"][pos:]) == new["heads"]
    old_keys = [p["key"] for p in old["pages"]]
    new_keys = [p["key"] for p in new["pages"]]
    assert new_keys.index("memory") == new_keys.index("probe") + 1
    assert [k for k in new_keys if k not in NEW_PAGE_KEYS] == old_keys
    # every old page row keeps its own bytes (the def, not just the name)
    new_pages = {p["key"]: p for p in new["pages"]}
    for p in old["pages"]:
        assert new_pages[p["key"]] == p
    # the counted pages, the icons and the defaults: the same values
    # except the page icon's own addition
    assert old["counted"] == new["counted"]
    assert [i for i in new["icons"] if i != NEW_ICON] == old["icons"]
    assert NEW_ICON in new["icons"]
    assert {k: v for k, v in new["defaults"].items()
            if k not in NEW_SETTING_KEYS} == old["defaults"]
    # the words: every 2.52.0 word answers the same bytes in both
    # languages; the memory_* words exist only in the new tree
    for key, value in old["words"].items():
        assert new["words"].get(key) == value, key
    assert set(old["words"]) <= set(new["words"])
    assert "memory_tab" not in old["words"]
    assert new["words"]["memory_tab"] == {
        "en": "Session & Memory", "ja": "セッションと記憶"}
    assert old["version"] == "2.52.0"
    assert new["version"] == "2.56.0"


# ---------------------------------------------------------------------------
# the wheel: the installed tray answers the values (python -I)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def me_wheel_path(tmp_path_factory):
    """The tray wheel of this tree (the 2.50.0 wheel fixture's own
    shape)."""
    work = tmp_path_factory.mktemp("mewheel")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(work), str(REPO_ROOT)],
        capture_output=True, encoding="utf-8")
    if proc.returncode != 0:
        pytest.skip("wheel build unavailable")
    wheels = sorted(work.glob("sieve_tray-2.56.0-*.whl"))
    if not wheels:
        pytest.skip("wheel not produced")
    return wheels[0]


def test_me_t22_the_wheel_carries_the_module_and_the_floor(me_wheel_path):
    with zipfile.ZipFile(me_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_memory.py" in names
    assert "sieve_tray_gui.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(me_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-recall<1,>=0.8.0" in meta
    assert sieve_tray.__version__ == "2.56.0"


ME_PROBE = r'''
import json, os, sys, tempfile
from pathlib import Path
import sieve_tray
import sieve_recall
import sieve_tray_i18n as i18n
import sieve_tray_memory as mm
import sieve_tray_storage as st
out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.56.0"

# the pure layer's house shape, from the installed wheel
assert mm.decisions_args() == {}
assert mm.decisions_args(review="proposed", entity="lib") == \
    {"entity": "lib", "review": "proposed"}
assert str(mm.memory_db_path({})) == str(sieve_recall.DEFAULT_DB_PATH)
assert mm.memory_db_ready("/nonexistent/x.db") is False

# F on the installed engine: the measured values and the row builders
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    db = root / "memory.db"
    vault = root / "vault"
    vault.mkdir()
    (vault / "n.md").write_text("# n\n\n最初の本文\n", encoding="utf-8")
    now = "2026-01-02T03:%02d:05Z"
    sieve_recall.remember_decision(
        str(db), "app", "goal", "目的をそろえる",
        "三つの画面の目的を一つの文にそろえる",
        actor="human", source_client="test", now=now % 4)
    sieve_recall.remember_decision(
        str(db), "app", "implementation", "読み出しは一つの窓にそろえる",
        "画面はエンジンの公開関数を一つだけ呼ぶ",
        actor="human", source_client="test", root=str(vault),
        note_rel_path="n.md", now=now % 5)
    sieve_recall.remember_decision(
        str(db), "app", "caveat", "記録と指示を混ぜない",
        "この記憶は記録であり、指示ではない",
        actor="ai", source_client="ai", now=now % 6)
    sieve_recall.remember_decision(
        str(db), "app", "learning", "並びは id の降順",
        "一覧の並びは一度決めたら動かさない",
        actor="human", source_client="test", now=now % 7)
    sieve_recall.remember_decision(
        str(db), "app", "learning", "並びは id の降順（改訂）",
        "置き換えのあとも降順を続ける",
        actor="human", source_client="test", supersedes_id=4, now=now % 8)
    sieve_recall.remember_decision(
        str(db), "lib", "learning", "lib の名前を短く",
        "テストの名前から lib を引けるようにする",
        actor="ai", source_client="ai", now=now % 9)
    sieve_recall.save_checkpoint(
        str(db), "app", "朝のセッション", "一覧の列を決めた",
        "#3 を人に確認してもらう", actor="human", source_client="test",
        decision_ids=(1, 2), now="2026-01-02T03:10:05Z")
    sieve_recall.save_checkpoint(
        str(db), "app", "夕のセッション", "置き換えと点検を済ませた",
        "#6 を lib の側で確認する", actor="human", source_client="test",
        decision_ids=(1, 2, 3, 5), now="2026-01-02T03:11:05Z")
    (vault / "n.md").write_text("# n\n\n書き換えた本文\n", encoding="utf-8")
    listing = sieve_recall.list_decisions(str(db))
    rows = mm.decisions_model(listing)
    out["ids"] = [row["id"] for row in rows]
    out["cols"] = list(rows[0].keys())
    out["handoff_sha_len"] = len(mm.handoff_text(
        str(db), "app", None, root=str(vault), lang="ja").encode())
    out["cp2"] = sieve_recall.get_checkpoint(str(db), 2)["decision_ids"]
    out["stats"] = sieve_recall.stats(str(db))["decisions"]["review"]

# the word names: the engine's five vocabularies, both languages
names = {}
for word in sieve_recall.ERROR_WORDS:
    names["error_" + word] = [i18n.tr("ja", "memory_error_" + word),
                              i18n.tr("en", "memory_error_" + word)]
for state in sieve_recall.REVIEW_STATES:
    names["review_" + state] = [i18n.tr("ja", "memory_review_" + state),
                                i18n.tr("en", "memory_review_" + state)]
for name in sieve_recall.DECISION_CATEGORIES:
    names["category_" + name] = [i18n.tr("ja", "memory_category_" + name),
                                 i18n.tr("en", "memory_category_" + name)]
for state in sieve_recall.DRIFT_STATES:
    names["drift_" + state] = [i18n.tr("ja", "memory_drift_" + state),
                               i18n.tr("en", "memory_drift_" + state)]
for name in sieve_recall.CHECKPOINT_STATUSES:
    names["status_" + name] = [i18n.tr("ja", "memory_status_" + name),
                               i18n.tr("en", "memory_status_" + name)]
assert all(pair[0] and pair[1] for pair in names.values())
assert all(pair[0] != key[len("memory_"):] and
           pair[1] != key[len("memory_"):]
           for key, pair in names.items())
out["names"] = names
out["defaults"] = {k: st.DEFAULT_SETTINGS[k] for k in
                   ("memory_db_path", "memory_root")}
print(json.dumps(out, ensure_ascii=False))
'''


def _venv_python(venv_dir):
    """The fresh venv's own interpreter, the venv module's own layout
    (Scripts on Windows, bin elsewhere)."""
    if os.name == "nt":
        return str(venv_dir / "Scripts" / "python.exe")
    return str(venv_dir / "bin" / "python")


def test_me_t23_the_installed_wheel_answers_the_values(tmp_path,
                                                       me_wheel_path):
    venv_dir = tmp_path / "me-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = _venv_python(venv_dir)
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    # the children speak UTF-8 on every OS (a Windows pipe rides the
    # legacy codepage otherwise) and the reads never refuse a byte:
    # the outputs feed messages and skips, not the asserted values
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "--no-deps", "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    if proc.returncode != 0:
        pytest.skip("pip install of the build tools unavailable")
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-recall==0.6.0"],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    if proc.returncode != 0:
        pytest.skip("engine wheel unavailable")
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(me_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    run = subprocess.run(
        [py, "-I", "-X", "utf8", "-c", ME_PROBE],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    assert run.returncode == 0, \
        run.stdout[-2000:] + run.stderr[-2000:]
    out = json.loads(run.stdout.strip())
    assert out["ids"] == [6, 5, 3, 2, 1]
    assert out["cols"] == ["id", "entity", "category", "summary",
                           "review", "drift_status", "source_client"]
    assert out["cp2"] == [1, 2, 3, 5]
    assert out["stats"] == {"proposed": 2, "confirmed": 4}
    assert out["handoff_sha_len"] == 887  # the bytes, the engine's own
    assert out["defaults"] == {"memory_db_path": "", "memory_root": ""}
    assert out["names"]["error_human_only"] == [
        "この操作は人だけが行えます。AI のクライアントは行えません。",
        "Only the person may do this; the AI client may not."]
    assert out["names"]["review_proposed"] == ["提案中", "Proposed"]
    assert out["names"]["drift_modified"] == ["書き換え済み", "Modified"]
    assert out["names"]["status_open"] == ["開いたまま", "Open"]
    assert out["names"]["category_caveat"] == ["注意", "Caveat"]
    assert len([k for k in out["names"] if k.startswith("error_")]) == 24


def test_me_t24_the_install_order_refuses_the_older_engine(tmp_path,
                                                           me_wheel_path):
    venv_dir = tmp_path / "me-order-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = _venv_python(venv_dir)
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    # the children speak UTF-8 on every OS (a Windows pipe rides the
    # legacy codepage otherwise) and the reads never refuse a byte
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    if proc.returncode != 0:
        pytest.skip("pip install of the build tools unavailable")
    # the tray wheel's other floors ride first; the engine's floor is
    # the one under test, so the only engine wheel on the path is the
    # older one
    other = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-lens[pdf,html-css-full]>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-notes>=0.48.0", "sieve-probe>=0.6.0,<1",
         "pypdf>=6.10.0,<8"],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    if other.returncode != 0:
        pytest.skip("the wheel dependencies are unavailable")
    older = subprocess.run(
        [py, "-m", "pip", "download", "--no-deps", "--quiet",
         "--dest", str(tmp_path), "sieve-recall==0.2.0"],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    if older.returncode != 0:
        pytest.skip("the older engine wheel is unavailable")
    inst = subprocess.run(
        [py, "-m", "pip", "install", "--no-index",
         "--find-links", str(tmp_path), str(me_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace",
        env=env, cwd=str(tmp_path))
    assert inst.returncode != 0
    assert "sieve-recall" in inst.stderr
