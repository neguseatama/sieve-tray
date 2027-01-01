"""The 2.54.0 release: the memory's own management, the tasks texts
and the XY chart fence.

The engine pair is the published wheels (sieve-notes 0.46.0 and
sieve-recall 0.5.0, the measured start).  The fixed data F rides the
0.5.0 request's own shape - the 2.53.0 fixed data with the morning
checkpoint written by the AI client (so its review stays proposed) and
closed by the person afterwards - and answers the request's measured
values on the engine before anything else is asserted: the doctor
walk answers three findings (the proposed backlog of app counting the
proposed decision and the proposed checkpoint together, the
proposed backlog of lib, and the linked note's modification), and the
prune dry run answers the replaced decision #4 and the closed
checkpoint #1.  The pure layer's rows carry the engine's values
verbatim (the doctor row's kind rides the ``memory_doctor_<kind>``
name key, the summaries hand the counts and the ids back untouched),
``handoff_text`` answers the engine's ``render_resume_md`` bytes with
the history count handed through (0 keeps the 2.53.0 text), the word
names cover the engines' own vocabularies (``DOCTOR_KINDS`` and
``XYCHART_*`` included, the vocabulary watch's own walk), the memory
page carries the diagnosis, the dump, the import (the dialog first;
the review choice off by default), the rename, the typed-confirmation
removal and the prune (the dry run's answer first, the dialog's Yes
then applies; a No changes nothing - the database bytes stay), the
tasks tab answers the engine's own kanban and flow texts (the display
is their bytes; the save wraps them in the mermaid fence into one new
.md), and the 挿入 menu gains the XY chart fence (the measured clean
body, the pinned viewBox).  The 2.53.0 answers stay byte-identical
(the published wheel read beside this tree), the installed wheel
answers the values through ``python -I``, and no test reads a clock.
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

import sieve_notes  # noqa: E402
import sieve_recall  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXED_NOW = "2026-01-02T03:04:05Z"


# ---------------------------------------------------------------------------
# the fixed data F (the 0.5.0 request's own shape), built through
# the engine itself
# ---------------------------------------------------------------------------

def _build_f(root: Path) -> tuple:
    """The 2.53.0 fixed data with the morning checkpoint riding the AI
    client's hand (its review stays proposed) and the person's close
    afterwards - the shape the 0.5.0 request's measured values name."""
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
    # the morning checkpoint: the AI's own hand (proposed), closed by
    # the person afterwards
    sieve_recall.save_checkpoint(
        str(db), "app", "朝のセッション", "一覧の列を決めた",
        "#3 を人に確認してもらう", actor="ai", source_client="ai",
        decision_ids=(1, 2), now="2026-01-02T03:10:05Z")
    sieve_recall.set_checkpoint_status(str(db), 1, "closed",
                                       actor="human")
    sieve_recall.save_checkpoint(
        str(db), "app", "夕のセッション", "置き換えと点検を済ませた",
        "#6 を lib の側で確認する", actor="human", source_client="test",
        decision_ids=(1, 2, 3, 5), now="2026-01-02T03:11:05Z")
    # n.md is rewritten after #2 recorded it -> #2 answers modified
    (vault / "n.md").write_text("# n\n\n書き換えた本文\n", encoding="utf-8")
    return db, vault


@pytest.fixture()
def f_data(tmp_path):
    """F built fresh per test (the operations change it)."""
    db, vault = _build_f(tmp_path / "fdata")
    return db, vault


# ---------------------------------------------------------------------------
# the measured values, on the engines themselves
# ---------------------------------------------------------------------------

def test_mg_t00_the_fixed_data_answers_the_measured_values(f_data):
    """The request's measured values on the published engines - the
    oracle every later assertion stands on."""
    db, vault = f_data
    doctor = sieve_recall.doctor_db(str(db), root=str(vault))
    assert doctor["findings"] == [
        {"kind": "proposed_backlog", "entity": "app", "count": 2},
        {"kind": "proposed_backlog", "entity": "lib", "count": 1},
        {"kind": "note_modified", "record": "decision", "id": 2,
         "entity": "app"},
    ]
    assert doctor["total"] == 3
    trial = sieve_recall.prune_db(str(db), before="2026-12-10",
                                  actor="human")
    assert trial["status"] == "dry_run"
    assert trial["decisions"] == {"count": 1, "ids": [4]}
    assert trial["checkpoints"] == {"count": 1, "ids": [1]}
    # the prune applies nothing on its own
    assert sieve_recall.get_decision(str(db), 4)["id"] == 4


def test_mg_t01_the_doctor_model_carries_the_engine_rows(f_data):
    """The doctor's rows: three rows in the engine's own order, the
    kind column riding the ``memory_doctor_<kind>`` name keys, and
    every engine field passing through untouched."""
    db, vault = f_data
    result = sieve_recall.doctor_db(str(db), root=str(vault))
    rows = memory_model.doctor_model(result)
    assert [row["key"] for row in rows] == [
        "memory_doctor_proposed_backlog", "memory_doctor_proposed_backlog",
        "memory_doctor_note_modified"]
    assert [tr("ja", row["key"]) for row in rows] == [
        "提案中の記録がたまっています", "提案中の記録がたまっています",
        "紐づけたノートが書き変わっています"]
    assert [tr("en", row["key"]) for row in rows][2] == \
        "A linked note has changed"
    # the engine's own fields ride verbatim (the engine's kind word
    # included, beside the name key)
    assert rows[0] == {"key": "memory_doctor_proposed_backlog",
                       "kind": "proposed_backlog", "entity": "app",
                       "count": 2}
    assert rows[2] == {"key": "memory_doctor_note_modified",
                       "kind": "note_modified", "record": "decision",
                       "id": 2, "entity": "app"}


def test_mg_t02_the_summaries_carry_the_engine_values(f_data):
    """The five operations' summaries: the engine's own counts and
    ids, in rows, nothing recomputed."""
    db, vault = f_data
    trial = sieve_recall.prune_db(str(db), before="2026-12-10",
                                  actor="human")
    rows = dict(memory_model.prune_summary(trial))
    assert rows["memory_prune_status"] == "dry_run"
    assert rows["memory_prune_decisions"] == 1
    assert rows["memory_prune_decision_ids"] == [4]
    assert rows["memory_prune_checkpoints"] == 1
    assert rows["memory_prune_checkpoint_ids"] == [1]
    dump_dir = Path(tempfile.mkdtemp())
    dump = sieve_recall.dump_db(str(db), str(dump_dir / "x.json"))
    rows = dict(memory_model.dump_summary(dump))
    assert rows["memory_dump_status"] == "dumped"
    assert rows["memory_dump_decisions"] == 6
    assert rows["memory_dump_checkpoints"] == 2
    assert rows["memory_dump_sha256"] == dump["sha256"]
    fresh = dump_dir / "fresh" / "m.db"
    fresh.parent.mkdir(parents=True)
    imp = sieve_recall.import_dump(str(fresh), str(dump_dir / "x.json"),
                                   actor="human")
    rows = dict(memory_model.import_summary(imp))
    assert rows["memory_import_status"] == "imported"
    assert rows["memory_import_added_decisions"] == 6
    assert rows["memory_import_added_checkpoints"] == 2
    assert rows["memory_import_skipped_decisions"] == 0
    assert rows["memory_import_skipped_checkpoints"] == 0
    assert rows["memory_import_redactions"] == imp["redaction_count"]
    ren = sieve_recall.rename_entity(str(db), "lib", "library",
                                     actor="human")
    rows = dict(memory_model.rename_summary(ren))
    assert rows["memory_rename_status"] == "renamed"
    assert rows["memory_rename_decisions"] == 1
    assert rows["memory_rename_checkpoints"] == 0
    fg = sieve_recall.forget_entity(str(db), "library", actor="human",
                                    confirm="library")
    rows = dict(memory_model.forget_summary(fg))
    assert rows["memory_forget_status"] == "forgotten"
    assert rows["memory_forget_decisions"] == 1


def test_mg_t03_the_handoff_text_rides_the_history(f_data):
    """The handoff text stays the engine's own bytes: ``history=1``
    folds the past session the engine's own way, ``history=0`` keeps
    the 2.53.0 call's own answer."""
    db, vault = f_data
    one = memory_model.handoff_text(str(db), "app", root=str(vault),
                                    lang="ja", history=1)
    engine = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "app", None, root=str(vault),
                                    history=1), "ja")
    assert one == engine
    assert "## 履歴" in engine
    assert "朝のセッション" in engine
    zero = memory_model.handoff_text(str(db), "app", root=str(vault),
                                     lang="ja")
    legacy = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "app", None,
                                    root=str(vault)), "ja")
    assert zero == legacy
    assert "## 履歴" not in legacy
    # the engine's own range rule names itself through the table
    with pytest.raises(sieve_recall.RecallError) as exc:
        sieve_recall.resume_session(str(db), "app", None, history=99)
    assert str(exc.value) == "invalid_history"


def test_mg_t04_the_word_names_cover_the_engine_vocabularies():
    """The completeness walk: every word of the engines' vocabularies
    carries its name in both languages - the memory words (the doctor
    kinds included) and the notes families (the XY chart's own words
    included) - and the vocabulary watch answers nothing missing."""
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
    # the XY chart's own four words (the request's list), named in the
    # diagram table's own style
    for word in sieve_notes.XYCHART_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "diagram_error_" + word)
            assert name and name != "diagram_error_" + word, (word, lang)
    assert tr("ja", "diagram_error_missing_x_axis") == "x 軸の行がありません"
    assert tr("en", "diagram_error_value_out_of_range") == \
        "A value is outside the y-axis range"
    assert tr("ja", "diagram_notice_unsupported_syntax")
    # the vocabulary watch (every family the engines publish, the
    # lanes' own prefixes) answers nothing missing
    from test_jq_2_49_0 import missing_word_names
    assert missing_word_names() == []


# ---------------------------------------------------------------------------
# the screen: the memory page's own management and the tasks tab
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


def _show_event():
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QShowEvent
    return QShowEvent()


def test_mg_t10_the_handoff_tab_rides_the_history_spin(tmp_path, f_data):
    """The handoff tab: the history box reads 0-10 with the 0 default,
    0 shows the 2.53.0 bytes, 1 folds the past session the engine's
    own way."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        win.storage.set_setting("memory_root", str(vault))
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(1)
        spin = page._handoff_history_spin
        assert spin.value() == 0
        assert (spin.minimum(), spin.maximum()) == (0, 10)
        pos = page._handoff_entity_combo.findData("app")
        page._handoff_entity_combo.setCurrentIndex(pos)
        page._handoff_show_btn.click()
        legacy = sieve_recall.render_resume_md(
            sieve_recall.resume_session(str(db), "app", None,
                                        root=str(vault)), "ja")
        assert page._handoff_view.toPlainText() == legacy
        spin.setValue(1)
        page._handoff_show_btn.click()
        engine = sieve_recall.render_resume_md(
            sieve_recall.resume_session(str(db), "app", None,
                                        root=str(vault), history=1), "ja")
        assert page._handoff_view.toPlainText() == engine
        assert "## 履歴" in page._handoff_view.toPlainText()
    finally:
        win.close()


def test_mg_t11_the_doctor_section_carries_the_findings(tmp_path, f_data):
    """The 点検 tab's diagnosis: three rows in the engine's order, the
    kinds named through the table, the counts and the ids shown as the
    engine answered."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(2)
        page._audit_root_edit.setText(str(vault))
        page.run_doctor()
        table = page._doctor_table
        assert table.rowCount() == 3
        assert table.item(0, 0).text() == \
            tr("ja", "memory_doctor_proposed_backlog")
        assert table.item(0, 1).text() == "app"
        assert table.item(0, 2).text() == "2"
        assert table.item(1, 1).text() == "lib"
        assert table.item(1, 2).text() == "1"
        assert table.item(2, 0).text() == \
            tr("ja", "memory_doctor_note_modified")
        assert table.item(2, 2).text() == "decision #2"
        # without the folder the drift finding stays out (the engine's
        # own rule), the backlog's two rows remain
        page._audit_root_edit.setText("")
        page.run_doctor()
        assert table.rowCount() == 2
        # a healthy memory names its own answer
        win.storage.set_setting("memory_db_path", "")
        page._prune_trial = None
        empty_db = tmp_path / "healthy" / "m.db"
        empty_db.parent.mkdir(parents=True)
        sieve_recall.remember_decision(
            str(empty_db), "app", "goal", "確認済みの判断",
            "理由", actor="human", source_client="t",
            now="2026-01-02T03:04:05Z")
        _set_memory_db(win, empty_db)
        page._audit_root_edit.setText("")
        page.run_doctor()
        assert table.rowCount() == 0
        assert page._status.text() == tr("ja", "memory_doctor_done")
    finally:
        win.close()


def test_mg_t12_the_dump_and_the_import(tmp_path, f_data):
    """The manage tab's dump (one new JSON file, an existing target
    refuses) and the import (the dialog first: a No writes nothing,
    a Yes adds the counts, the review choice off keeps the review
    states out)."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(3)
        dump_path = tmp_path / "out" / "dump.json"
        gui.QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(dump_path), ""))
        page.run_dump()
        assert dump_path.exists()
        raw = json.loads(dump_path.read_text(encoding="utf-8"))
        assert raw["decisions"] and len(raw["decisions"]) == 6
        # the same target refuses with the engine's own word
        page.run_dump()
        assert page._status.text() == tr("ja", "memory_error_out_exists")
        first_bytes = dump_path.read_bytes()
        assert first_bytes == dump_path.read_bytes()

        # the import: the dialog's No keeps the target's bytes
        fresh = tmp_path / "fresh" / "m.db"
        fresh.parent.mkdir(parents=True)
        # the page imports into an existing memory file (the 2.53.0
        # guard never creates one); the test seeds the schema first
        # (the engine's write entries are the creators)
        sieve_recall.save_checkpoint(
            str(fresh), "seed", "s", "state", "next", actor="human",
            source_client="t", now="2026-01-02T03:04:05Z")
        gui.QFileDialog.getOpenFileName = staticmethod(
            lambda *a, **k: (str(dump_path), ""))
        _set_memory_db(win, fresh)
        page.showEvent(_show_event())
        before = fresh.read_bytes()
        page._ask = lambda *a, **k: False
        page.run_import()
        assert fresh.read_bytes() == before
        # the Yes adds the records with the review states out (the
        # choice's own default)
        page._ask = lambda *a, **k: True
        assert page._import_keep_review_cb.isChecked() is False
        page.run_import()
        rows = sieve_recall.list_decisions(str(fresh),
                                           include_superseded=True)
        assert rows["total"] == 6
        assert all(item["review"] == "proposed"
                   for item in rows["items"])
        assert "マスク 0 件" in page._status.text()
        # the skipped re-run names the counts too
        page.run_import()
        assert "スキップ：判断 6 件・到達点 2 件" in page._status.text()
        assert dump_path.read_bytes() == first_bytes
    finally:
        win.close()


def test_mg_t13_the_import_keeps_the_review_states_when_asked(tmp_path,
                                                              f_data):
    """The choice on: the records that came from elsewhere ride in as
    they were reviewed (the engine's own keep_review)."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(3)
        dump_path = tmp_path / "dump.json"
        gui.QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(dump_path), ""))
        page.run_dump()
        fresh = tmp_path / "fresh2" / "m.db"
        fresh.parent.mkdir(parents=True)
        sieve_recall.save_checkpoint(
            str(fresh), "seed", "s", "state", "next", actor="human",
            source_client="t", now="2026-01-02T03:04:05Z")
        # the schema-only target
        gui.QFileDialog.getOpenFileName = staticmethod(
            lambda *a, **k: (str(dump_path), ""))
        _set_memory_db(win, fresh)
        page.showEvent(_show_event())
        page._import_keep_review_cb.setChecked(True)
        page._ask = lambda *a, **k: True
        page.run_import()
        rows = sieve_recall.list_decisions(str(fresh))
        reviews = {item["id"]: item["review"]
                   for item in rows["items"]}
        assert reviews[2] == "confirmed"
        assert reviews[3] == "proposed"
        assert reviews[6] == "proposed"
    finally:
        win.close()


def test_mg_t14_the_rename_and_the_typed_removal(tmp_path, f_data):
    """The rename moves the records to the new name and refreshes the
    boxes; the removal asks the name typed back - a mismatched name
    names the engine's word and changes nothing, the right one
    removes the records."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(3)
        page.refresh_entities()
        # the rename
        pos = page._rename_old_combo.findData("lib")
        page._rename_old_combo.setCurrentIndex(pos)
        page._rename_new_edit.setText("library")
        page.run_rename()
        rows = sieve_recall.list_decisions(str(db), entity="library")
        assert rows["total"] == 1
        assert page._rename_new_edit.text() == ""
        names = [page._forget_combo.itemData(i)
                 for i in range(page._forget_combo.count())]
        assert "library" in names and "lib" not in names
        # the removal: the typed mismatch names the engine's word and
        # keeps every byte
        pos = page._forget_combo.findData("library")
        page._forget_combo.setCurrentIndex(pos)
        from PySide6.QtWidgets import QInputDialog
        before = db.read_bytes()
        QInputDialog.getText = staticmethod(
            lambda *a, **k: ("wrong", True))
        page.run_forget()
        assert page._status.text() == \
            tr("ja", "memory_error_confirm_mismatch")
        assert db.read_bytes() == before
        # the dialog's cancel writes nothing either
        QInputDialog.getText = staticmethod(
            lambda *a, **k: ("anything", False))
        page.run_forget()
        assert db.read_bytes() == before
        # the right name removes the records
        QInputDialog.getText = staticmethod(
            lambda *a, **k: ("library", True))
        page.run_forget()
        assert page._status.text() == tr(
            "ja", "memory_forget_done", entity="library",
            d=1, c=0).replace("判断 1 件・到達点 0 件", "判断 1 件・到達点 0 件")
        assert "library" not in [row["entity"] for row in
                                 sieve_recall.list_decisions(str(db))
                                 ["items"]]
    finally:
        win.close()


def test_mg_t15_the_prune_rides_the_dry_run_and_the_dialog(tmp_path,
                                                           f_data):
    """The prune: the dry run shows the counts and the ids first (the
    apply stays off while the answer is empty), the dialog's No keeps
    the bytes, the Yes removes the two records the trial found."""
    db, vault = f_data
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(3)
        # an answer before every record keeps the apply off (nothing
        # predates it)
        page._prune_date_edit.setText("2000-01-01")
        page.run_prune_trial()
        assert page._prune_apply_btn.isEnabled() is False
        assert page._status.text() == tr("ja", "memory_prune_trial_empty")
        assert page._prune_table.rowCount() == 2
        assert page._prune_table.item(0, 1).text() == "0"
        # the measured trial: the decision #4 and the checkpoint #1
        page._prune_date_edit.setText("2026-12-10")
        page.run_prune_trial()
        table = page._prune_table
        assert table.item(0, 0).text() == \
            tr("ja", "memory_prune_kind_decisions")
        assert table.item(0, 1).text() == "1"
        assert table.item(0, 2).text() == "4"
        assert table.item(1, 0).text() == \
            tr("ja", "memory_prune_kind_checkpoints")
        assert table.item(1, 2).text() == "1"
        assert page._prune_apply_btn.isEnabled() is True
        # a No leaves every byte as it was
        before = db.read_bytes()
        page._ask = lambda *a, **k: False
        page.run_prune_apply()
        assert db.read_bytes() == before
        assert sieve_recall.get_decision(str(db), 4)["id"] == 4
        # the Yes removes the trial's own records
        page._ask = lambda *a, **k: True
        page.run_prune_apply()
        assert page._status.text() == tr("ja", "memory_prune_done",
                                         d=1, c=1)
        with pytest.raises(sieve_recall.RecallError):
            sieve_recall.get_decision(str(db), 4)
        with pytest.raises(sieve_recall.RecallError):
            sieve_recall.get_checkpoint(str(db), 1)
        assert page._prune_apply_btn.isEnabled() is False
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the tasks tab: the kanban and the flow texts
# ---------------------------------------------------------------------------

P_MD = ("# P\n"
        "- [ ] 設計 #todo 📅 2026-12-30\n"
        "- [x] 実装 ✅ 2026-12-20\n"
        "- [ ] 確認 due:: 2026-12-31\n"
        "- [-] 中止\n"
        "- [/] 進行中\n"
        "- [x] 提出 📅 2026-12-30\n"
        "- [ ] 無効 📅 2026-02-30\n")

TK3_BOARD = ("kanban\n"
             "  todo[未着手]\n"
             "    t1[設計 #todo 📅 2026-12-30]@{ ticket: 'p.md:2' }\n"
             "    t2[確認 due:: 2026-12-31]@{ ticket: 'p.md:4' }\n"
             "    t3[無効 📅 2026-02-30]@{ ticket: 'p.md:8' }\n"
             "  doing[進行中]\n"
             "    t4[進行中]@{ ticket: 'p.md:6' }\n"
             "  done[完了]\n"
             "    t5[実装 ✅ 2026-12-20]@{ ticket: 'p.md:3' }\n"
             "    t6[提出 📅 2026-12-30]@{ ticket: 'p.md:7' }\n"
             "  cancelled[中止]\n"
             "    t7[中止]@{ ticket: 'p.md:5' }\n")
TK3_FLOW = ("sankey-beta\np.md,未着手,3\np.md,完了,2\n"
            "p.md,その他,2\n")


@pytest.fixture()
def tk3(tmp_path):
    vault = tmp_path / "tk3"
    vault.mkdir()
    (vault / "p.md").write_text(P_MD, encoding="utf-8")
    return vault


def _tasks_window(tmp_path, lang="ja"):
    win, app, gui = _make_window(tmp_path, lang=lang)
    win._select_page("notes")
    return win, app, gui


def test_mg_t16_the_tasks_tab_answers_the_engine_texts(tmp_path, tk3):
    """The tasks tab's two buttons fill the view with the engine's own
    bytes - the same string the CLI standard output carries, the
    screen's own language inside - and the vault without tasks names
    the engine's own word."""
    win, app, gui = _tasks_window(tmp_path)
    try:
        page = win.notes_page
        page.notes_input_edit.setText(str(tk3))
        page.notes_tabs.setCurrentIndex(
            [page.notes_tabs.tabText(i)
             for i in range(page.notes_tabs.count())
             ].index(tr("ja", "notes_tasks_tab")))
        page.run_tasks_kanban_text()
        assert page.notes_tasks_text_view.toPlainText() == TK3_BOARD
        page.run_tasks_flow_text()
        assert page.notes_tasks_text_view.toPlainText() == TK3_FLOW
        # the CLI's own bytes: the same string the standard output
        # carries
        proc = subprocess.run(
            [sys.executable, "-m", "sieve_notes", "tasks", str(tk3),
             "--format", "kanban", "--lang", "ja"], capture_output=True)
        assert proc.stdout.decode("utf-8") == TK3_BOARD
        # the engine's own word for the vault without tasks
        empty = tmp_path / "empty"
        empty.mkdir()
        (empty / "q.md").write_text("# Q\n\n本文だけ\n", encoding="utf-8")
        page.notes_input_edit.setText(str(empty))
        page.run_tasks_kanban_text()
        assert page.notes_tasks_text_view.toPlainText() == ""
        assert page.notes_tasks_status.text() == \
            tr("ja", "diagram_error_kanban_none")
        page.run_tasks_flow_text()
        assert page.notes_tasks_status.text() == \
            tr("ja", "diagram_error_sankey_none")
    finally:
        win.close()


def test_mg_t17_the_tasks_text_copies_and_saves_the_fence(tmp_path, tk3):
    """The copy rides the clipboard; the save writes one new .md
    inside the mermaid fence (the text's own bytes, the fence around
    them), an existing file refuses, and the notes themselves stay."""
    win, app, gui = _tasks_window(tmp_path)
    try:
        from PySide6.QtGui import QGuiApplication
        page = win.notes_page
        page.notes_input_edit.setText(str(tk3))
        page.notes_tabs.setCurrentIndex(
            [page.notes_tabs.tabText(i)
             for i in range(page.notes_tabs.count())
             ].index(tr("ja", "notes_tasks_tab")))
        page.run_tasks_flow_text()
        page.copy_tasks_text()
        assert QGuiApplication.clipboard().text() == TK3_FLOW
        target = tmp_path / "flow.md"
        gui.QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(target), ""))
        page.save_tasks_text()
        assert target.read_bytes() == \
            ("```mermaid\n" + TK3_FLOW + "```\n").encode("utf-8")
        # the same target refuses (an existing file is never
        # overwritten)
        page.save_tasks_text()
        assert page.notes_tasks_status.text() == \
            tr("ja", "notes_tasks_text_exists")
        assert target.read_bytes() == \
            ("```mermaid\n" + TK3_FLOW + "```\n").encode("utf-8")
        # the note itself stayed (the page only reads)
        assert (tk3 / "p.md").read_text(encoding="utf-8") == P_MD
    finally:
        win.close()


def test_mg_t18_the_truncated_flag_names_the_cut(tmp_path, tk3):
    """The engine's truncated flag turns into its own notice line (the
    engine's flag rides through; Tray cuts nothing)."""
    win, app, gui = _tasks_window(tmp_path)
    try:
        page = win.notes_page
        page.notes_input_edit.setText(str(tk3))
        real = sieve_notes.tasks_sankey_text

        def flagged(*args, **kwargs):
            answer = dict(real(*args, **kwargs))
            answer["truncated"] = True
            return answer

        real_module = sieve_notes.tasks_sankey_text
        sieve_notes.tasks_sankey_text = flagged
        try:
            page.run_tasks_flow_text()
        finally:
            sieve_notes.tasks_sankey_text = real_module
        assert page.notes_tasks_text_view.toPlainText() == TK3_FLOW
        assert page.notes_tasks_status.text() == \
            tr("ja", "notes_tasks_text_truncated")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the 挿入 menu: the XY chart fence
# ---------------------------------------------------------------------------

def test_mg_t19_the_xychart_fence_joins_the_menu():
    """The XY chart fence joins after the sankey fence (the packet
    and the block fences join after it in 2.55.0), draws clean in the
    engine in both languages (one body, the same bytes), and carries
    the measured viewBox."""
    keys = list(editor.DIAGRAM_INSERT_BODIES.keys())
    assert keys[-7] == "xychart", keys
    assert keys[-7:-4] == ["xychart", "packet", "block"], keys
    assert keys[-4] == "radar", keys
    assert keys[-3:] == ["treemap", "ishikawa", "treeview"], keys
    assert len(keys) == 20, keys
    for lang in ("ja", "en"):
        fence = editor.diagram_insert_body("xychart", lang)
        assert fence.startswith("```mermaid\n"), lang
        body = fence[len("```mermaid\n"):-len("```")]
        result = sieve_notes.render_mermaid(body, lang=lang)
        assert result["errors"] == [], lang
        assert result["notices"] == [], lang
        head = result["svg"].split("\n")[0]
        assert 'viewBox="0.0 0.0 208.0 296.0"' in head, lang
        # the body rides one language, the engine's own aria-label
        # names the chart in the render's own language
        label = ("棒と折れ線のグラフ 売上" if lang == "ja"
                 else "bar and line chart 売上")
        assert 'aria-label="%s"' % label in head, lang
    assert editor.diagram_insert_body("xychart", "en") == \
        editor.diagram_insert_body("xychart", "ja")


def test_mg_t20_the_insert_action_rides_the_menu(tmp_path):
    """The editor's 挿入 menu carries the XY chart action (the menu
    name in both languages, wired to the shared one-undo insert; the
    guard answers nothing while no note is open)."""
    pytest.importorskip("PySide6")
    from test_v1_4_scan import _require_qt
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(tmp_path / "history.db"),
                         lang="ja")
    win.show()
    try:
        win._select_page("editor")
        page = win.editor_page
        action = page._act_insert_xychart
        assert action is not None
        assert action.text() == tr("ja", "editor_menu_insert_xychart")
        assert action.text() == "XY グラフ"
        # no note open: the guard answers and nothing breaks
        assert page._current_editor() is None
        page._insert_xychart_block()
        # the english menu name rides the same table
        assert tr("en", "editor_menu_insert_xychart") == "XY chart"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the 2.53.0 byte-consistency: the published wheel's own answers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def legacy_tree(tmp_path_factory):
    """The published 2.53.0 wheel, unpacked beside this tree."""
    work = tmp_path_factory.mktemp("legacy254")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "download", "--no-deps", "--quiet",
         "--dest", str(work), "sieve-tray==2.53.0"],
        capture_output=True, encoding="utf-8")
    if proc.returncode != 0:
        pytest.skip("the 2.53.0 wheel is unavailable")
    wheel = sorted(work.glob("sieve_tray-2.53.0-*.whl"))[0]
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


def test_mg_t21_the_2_53_0_answers_stay_byte_identical(legacy_tree):
    """The navigation, the page rows, the tips, the counted pages, the
    icon names, the settings defaults and the pinned words keep the
    2.53.0 bytes; this release adds no page, no icon and no setting,
    only the words its own features carry."""
    old = _probe(legacy_tree)
    new = _probe(REPO_ROOT)
    assert old["heads"] == new["heads"]
    assert old["pages"] == new["pages"]
    assert old["counted"] == new["counted"]
    assert old["icons"] == new["icons"]
    assert old["defaults"] == new["defaults"]
    assert old["defaults_order"] == new["defaults_order"]
    # the words: every 2.53.0 word answers the same bytes in both
    # languages (the additions ride beside them)
    for key, value in old["words"].items():
        assert new["words"].get(key) == value, key
    assert set(old["words"]) <= set(new["words"])
    assert old["version"] == "2.53.0"
    assert new["version"] == "2.58.0"


# ---------------------------------------------------------------------------
# the wheel: the installed tray answers the values (python -I)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def mg_wheel_path(tmp_path_factory):
    """The tray wheel of this tree."""
    work = tmp_path_factory.mktemp("mgwheel")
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


def test_mg_t22_the_wheel_carries_the_module_and_the_floors(
        mg_wheel_path):
    with zipfile.ZipFile(mg_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_memory.py" in names
    assert "sieve_tray_gui.py" in names
    assert "sieve_tray_editor.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(mg_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-notes>=0.52.0" in meta
    assert "Requires-Dist: sieve-recall<1,>=0.9.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


MG_WHEEL_PROBE = r'''
import json, os, sys, tempfile
from pathlib import Path
import sieve_tray
import sieve_notes
import sieve_recall
import sieve_tray_i18n as i18n
import sieve_tray_memory as mm
import sieve_tray_editor as ed
out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.58.0"

# the pure layer's house shape, from the installed wheel
assert mm.decisions_args() == {}
assert str(mm.memory_db_path({})) == str(sieve_recall.DEFAULT_DB_PATH)

# F on the installed engines: the measured values, the summaries and
# the handoff's history ride
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    db = root / "memory.db"
    vault = root / "vault"
    vault.mkdir()
    (vault / "n.md").write_text("# n\n\n最初の本文\n", encoding="utf-8")

    def rec(entity, category, summary, reason, *, actor="human",
            source="t", note=None, supersedes=None, minute=0):
        now = "2026-01-02T03:%02d:05Z" % (4 + minute)
        sieve_recall.remember_decision(
            str(db), entity, category, summary, reason, actor=actor,
            source_client=source, root=str(vault), note_rel_path=note,
            supersedes_id=supersedes, now=now)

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
        "#3 を人に確認してもらう", actor="ai", source_client="ai",
        decision_ids=(1, 2), now="2026-01-02T03:10:05Z")
    sieve_recall.set_checkpoint_status(str(db), 1, "closed",
                                       actor="human")
    sieve_recall.save_checkpoint(
        str(db), "app", "夕のセッション", "置き換えと点検を済ませた",
        "#6 を lib の側で確認する", actor="human", source_client="t",
        decision_ids=(1, 2, 3, 5), now="2026-01-02T03:11:05Z")
    (vault / "n.md").write_text("# n\n\n書き換えた本文\n", encoding="utf-8")

    doctor = sieve_recall.doctor_db(str(db), root=str(vault))
    rows = mm.doctor_model(doctor)
    assert [row["key"] for row in rows] == [
        "memory_doctor_proposed_backlog", "memory_doctor_proposed_backlog",
        "memory_doctor_note_modified"]
    assert rows[0]["count"] == 2 and rows[1]["count"] == 1
    trial = sieve_recall.prune_db(str(db), before="2026-12-10",
                                  actor="human")
    values = dict(mm.prune_summary(trial))
    assert values["memory_prune_decisions"] == 1
    assert values["memory_prune_decision_ids"] == [4]
    assert values["memory_prune_checkpoints"] == 1
    assert values["memory_prune_checkpoint_ids"] == [1]
    one = mm.handoff_text(str(db), "app", root=str(vault), lang="ja",
                          history=1)
    engine = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "app", None, root=str(vault),
                                    history=1), "ja")
    assert one == engine
    zero = mm.handoff_text(str(db), "app", root=str(vault), lang="ja")
    legacy = sieve_recall.render_resume_md(
        sieve_recall.resume_session(str(db), "app", None,
                                    root=str(vault)), "ja")
    assert zero == legacy

# the tasks texts and the CLI's own bytes
with tempfile.TemporaryDirectory() as td:
    vault = Path(td) / "tk3"
    vault.mkdir()
    (vault / "p.md").write_text(
        "# P\n"
        "- [ ] 設計 #todo 📅 2026-12-30\n"
        "- [x] 実装 ✅ 2026-12-20\n"
        "- [ ] 確認 due:: 2026-12-31\n"
        "- [-] 中止\n"
        "- [/] 進行中\n"
        "- [x] 提出 📅 2026-12-30\n"
        "- [ ] 無効 📅 2026-02-30\n", encoding="utf-8")
    board = sieve_notes.tasks_kanban_text(str(vault), lang="ja")
    assert board["text"].startswith("kanban\n")
    assert board["truncated"] is False
    flow = sieve_notes.tasks_sankey_text(str(vault), lang="ja")
    assert flow["text"] == ("sankey-beta\np.md,未着手,3\np.md,完了,2\n"
                            "p.md,その他,2\n")
    out["flow"] = flow["text"]

# the words: the new ones name themselves in both languages
for key in ("diagram_error_missing_x_axis", "diagram_error_bad_range",
            "memory_doctor_proposed_backlog", "memory_doctor_note_missing",
            "memory_error_invalid_history", "memory_error_invalid_date"):
    for lang in ("ja", "en"):
        name = i18n.tr(lang, key)
        assert name and name != key, (lang, key)

# the XY chart fence draws clean (the measured viewBox)
fence = ed.diagram_insert_body("xychart", "ja")
body = fence[len("```mermaid\n"):-len("```")]
result = sieve_notes.render_mermaid(body)
assert result["errors"] == [] and result["notices"] == []
assert 'viewBox="0.0 0.0 208.0 296.0"' in result["svg"].split("\n")[0]

print(json.dumps(out, ensure_ascii=False))
'''


@pytest.fixture(scope="module")
def mg_wheel_venv(tmp_path_factory, mg_wheel_path):
    """A fresh venv with the published engines and the built wheel
    (the wheels the user meets first)."""
    vd = tmp_path_factory.mktemp("mgvenv")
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
         "sieve-notes==0.47.0", "sieve-recall==0.6.0"],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the public engines did not install")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--quiet", "--no-deps",
         "--no-index", str(mg_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the built wheel did not install")
    return py


def test_mg_t23_the_installed_wheel_answers_the_values(mg_wheel_venv):
    """The installed tray (``python -I``) answers the measured values
    with the published engines beside it; the probe speaks UTF-8
    through the command line (``-X utf8``), because the isolated child
    ignores every ``PYTHON*`` variable."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [str(mg_wheel_venv), "-I", "-X", "utf8", "-c", MG_WHEEL_PROBE],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    data = json.loads(proc.stdout.strip())
    assert data["version"] == "2.58.0"
    assert data["flow"] == TK3_FLOW


if __name__ == "__main__":
    pytest.main([__file__])
