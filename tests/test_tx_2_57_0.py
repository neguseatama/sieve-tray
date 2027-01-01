"""The 2.57.0 release: the radar diagrams and the note-drift repairs.

The engine pair is the published wheels (sieve-notes 0.49.0 and
sieve-recall 0.9.0, the measured start).  The drift database rides the
0.9.0 design values' own shape - the four decisions of ``app`` linked
to a.md/b.md/c.md/d.md (the b note edited, the c note moved to
sub/c2.md with its bytes intact, the d note gone without a candidate),
the checkpoint carrying the c note's link, and one checkpoint without
a note link - so the rebind's dry run answers the measured one-move
one-unmatched shape and the acceptance's dry run answers the measured
counts.  The 2.56.0 byte manifest rides tests/fixtures/memory_257.json
(generated against the published 2.56.0 wheel; two rounds identical).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pytest

import sieve_notes  # noqa: E402
import sieve_recall  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_editor  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
from sieve_tray_editor import DIAGRAM_INSERT_BODIES  # noqa: E402

REPO_ROOT = Path(sieve_tray.__file__).resolve().parent
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "memory_257.json"

RADAR_JA = ("```mermaid\nradar-beta\n  title 能力\n"
            "  axis a[\"速さ\"], b[\"力\"], c[\"技\"]\n"
            "  curve x[\"A\"]{3, 4, 5}\n"
            "  curve y[\"B\"]{5, 3, 2}\n  max 5\n```")
RADAR_EN = ("```mermaid\nradar-beta\n  title Skills\n"
            "  axis a[\"Speed\"], b[\"Power\"], c[\"Skill\"]\n"
            "  curve x[\"A\"]{3, 4, 5}\n"
            "  curve y[\"B\"]{5, 3, 2}\n  max 5\n```")

NOTES = {
    "a.md": "# a\n\n方針は A で進める。\n",
    "b.md": "# b\n\n画面は案 1 で作る。\n",
    "c.md": "# c\n\n検収は 12 月に行う。\n",
    "d.md": "# d\n\n計測は既定のままでよい。\n",
}


def build_drift_fixture(db, root):
    """The drift shape: four decisions linked to the four notes, the
    checkpoint carrying the c note's link, one checkpoint without a
    link - then the notes drift (b edited, c moved to sub/c2.md with
    its bytes, d removed)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for name, body in NOTES.items():
        (root / name).write_bytes(body.encode("utf-8"))
    sieve_recall.remember_decision(
        db, "app", "goal", "方針を A に決めた", "理由1", actor="human",
        source_client="test", root=str(root), note_rel_path="a.md",
        now="2026-12-03T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "画面は案 1 で作る", "理由2",
        actor="human", source_client="test", root=str(root),
        note_rel_path="b.md", now="2026-12-03T10:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "context", "検収を 12 月に置く", "理由3", actor="human",
        source_client="test", root=str(root), note_rel_path="c.md",
        now="2026-12-05T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "計測は既定のまま", "理由4",
        actor="human", source_client="test", root=str(root),
        note_rel_path="d.md", now="2026-12-05T10:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s1", "設計が終わった", "実装を始める", actor="human",
        source_client="test", root=str(root), prompt_note_path="c.md",
        decision_ids=[3], now="2026-12-06T09:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s2", "実装が終わった", "検収を待つ", actor="human",
        source_client="test", decision_ids=[4], close_previous=True,
        now="2026-12-06T10:00:00Z")
    # the drift itself: the b note edited, the c note moved, the d
    # note gone
    (root / "b.md").write_bytes("# b\n\n画面は案 2 で作る。\n".encode("utf-8"))
    (root / "sub").mkdir(exist_ok=True)
    shutil.move(str(root / "c.md"), str(root / "sub" / "c2.md"))
    (root / "d.md").unlink()
    return str(db), str(root)


def build_app_fixture(db):
    """The app database of the 2.56.0 byte manifest (the same shape
    the fixture generator rides)."""
    root = Path(str(db) + ".notes")
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_bytes("# a\n\n方針は A で進める。\n".encode("utf-8"))
    (root / "b.md").write_bytes("# b\n\n画面は案 1 で作る。\n".encode("utf-8"))
    (root / "c.md").write_bytes("# c\n\n検収は 12 月に行う。\n".encode("utf-8"))
    sieve_recall.remember_decision(
        db, "app", "goal", "方針を A に決めた", "理由1", actor="human",
        source_client="fixture", root=str(root), note_rel_path="a.md",
        now="2026-12-03T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "背景を b.md に置く", "理由2",
        actor="human", source_client="fixture", root=str(root),
        note_rel_path="b.md", now="2026-12-03T10:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "context", "検収を 12 月に置く", "理由3", actor="human",
        source_client="fixture", root=str(root), note_rel_path="a.md",
        now="2026-12-05T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "caveat", '注意: "引用" [括弧]', "理由4", actor="ai",
        source_client="fixture", now="2026-12-05T11:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s1", "設計が終わった", "実装を始める", actor="human",
        source_client="fixture", root=str(root), prompt_note_path="b.md",
        decision_ids=[1], now="2026-12-06T09:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s2", "実装が終わった", "検収を待つ", actor="human",
        source_client="fixture", decision_ids=[3], close_previous=True,
        now="2026-12-06T10:00:00Z")
    sieve_recall.remember_decision(
        db, "lib", "context", "書庫の構成を決めた", "理由5", actor="human",
        source_client="fixture", root=str(root), note_rel_path="c.md",
        now="2026-12-05T12:00:00Z")
    return str(db), str(root)


def run_manifest_calls(db, root):
    """The byte manifest's own call walk (the generator's shape)."""
    out = {}
    out["memory_db_ready_missing"] = memory_model.memory_db_ready(
        "/nonexistent-memory-257.db")
    args = memory_model.decisions_args("app", review="confirmed",
                                       query="方針")
    out["decisions_args"] = args
    res = sieve_recall.list_decisions(db, **args)
    out["decisions_model"] = memory_model.decisions_model(res)
    res = sieve_recall.get_decision(db, 1)
    out["detail_model"] = memory_model.detail_model(res)
    res = sieve_recall.audit_drift(db, root=root)
    out["audit_model"] = memory_model.audit_model(res)
    res = sieve_recall.stats(db)
    out["stats_rows"] = memory_model.stats_rows(res)
    res = sieve_recall.doctor_db(db, root=root)
    out["doctor_model"] = memory_model.doctor_model(res)
    res = sieve_recall.prune_db(db, before="2020-01-01", actor="human")
    out["prune_summary"] = memory_model.prune_summary(res)
    res = sieve_recall.rename_entity(db, "lib", "lib2", actor="human")
    out["rename_summary"] = memory_model.rename_summary(res)
    sieve_recall.rename_entity(db, "lib2", "lib", actor="human")
    out["diagram_args"] = memory_model.diagram_args("app", "flow", True, 10)
    res = sieve_recall.render_diagram_text(db, "app", "flow",
                                           confirmed_only=True, limit=10)
    out["diagram_summary"] = memory_model.diagram_summary(res)
    out["handoff_plain"] = memory_model.handoff_text(
        db, "app", "s2", root=root, lang="ja", history=2)
    out["handoff_budget"] = memory_model.handoff_text(
        db, "app", "s2", root=root, lang="en", history=2, budget=400)
    res = sieve_recall.overview_db(db)
    out["overview_rows"] = memory_model.overview_rows(res)
    out["changes_args"] = memory_model.changes_args("app", "2026-01-01",
                                                    None, 50)
    res = sieve_recall.changes_since(db, entity="app",
                                     since_date="2026-01-01", limit=50)
    out["changes_summary"] = memory_model.changes_summary(res)
    out["changes_text"] = sieve_recall.render_changes_md(res, "ja")
    return out


@pytest.fixture(scope="module")
def f_drift():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_drift_fixture(base / "drift.db", base / "notes")
        yield db, root


@pytest.fixture(scope="module")
def f_data():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        app_db, _app_root = build_app_fixture(base / "app.db")
        yield app_db


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True,
                      default=str)


# ---------------------------------------------------------------------------
# the radar words


def test_tx_t01_the_radar_words_carry_their_names():
    # the engine's own tuples, read at run time - no copy here
    assert sieve_notes.RADAR_ERROR_WORDS == (
        "missing_axis", "bad_axis", "missing_curve", "bad_curve",
        "bad_range", "bad_option", "too_large")
    assert sieve_notes.RADAR_NOTICE_WORDS == ("value_clipped",
                                              "unsupported_syntax")
    for word in sieve_notes.RADAR_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = sieve_tray_i18n.tr(lang, "diagram_error_" + word)
            assert name and name != word, (lang, word)
    for word in sieve_notes.RADAR_NOTICE_WORDS:
        for lang in ("ja", "en"):
            name = sieve_tray_i18n.tr(lang, "diagram_notice_" + word)
            assert name and name != word, (lang, word)
    # the range wording serves the XY chart and the radar both
    assert sieve_tray_i18n.tr(
        "ja", "diagram_error_bad_range") == "範囲の指定が正しくありません"
    assert sieve_tray_i18n.tr(
        "en", "diagram_error_bad_range") == "The range is not right"


def test_tx_t02_the_radar_fence_joins_the_insert_bodies():
    keys = list(DIAGRAM_INSERT_BODIES)
    assert len(keys) == 20
    assert keys[-4] == "radar"
    assert keys[-7:-3] == ["xychart", "packet", "block", "radar"]
    assert DIAGRAM_INSERT_BODIES["radar"] == {"ja": RADAR_JA, "en": RADAR_EN}
    assert sieve_tray_editor.diagram_insert_body("radar", "ja") == RADAR_JA
    assert sieve_tray_editor.diagram_insert_body("radar", "en") == RADAR_EN
    # the bodies render clean in both languages
    for body in (RADAR_JA, RADAR_EN):
        code = body[len("```mermaid\n"):-len("```")]
        result = sieve_notes.render_mermaid(code)
        assert result["errors"] == [], result["errors"]
        assert result["notices"] == [], result["notices"]


def test_tx_t03_the_radar_words_name_themselves_in_the_preview():
    import sieve_tray_diagrams as diagrams
    bad = ("```mermaid\nradar-beta\n  title t\n  curve x[\"A\"]{1,2,3}\n"
           "  max 5\n```")
    blocks = diagrams.diagram_blocks(bad)
    assert len(blocks) == 1
    html, record, svg = diagrams.preview_figure(1, blocks[0], "ja")
    assert html is None and svg is None
    assert record["word"] == "missing_axis"
    note = diagrams.failed_note_html("ja", record["word"], record["line"])
    assert "レーダー図の軸の行がありません" in note
    assert "missing_axis" not in note
    note_en = diagrams.failed_note_html("en", record["word"],
                                        record["line"])
    assert "The radar carries no axis line" in note_en
    # the clipped value rides the notice table
    clipped = ("```mermaid\nradar-beta\n  title t\n"
               "  axis a[\"x\"], b[\"y\"], c[\"z\"]\n"
               "  curve x[\"A\"]{9,2,3}\n  max 5\n```")
    blocks = diagrams.diagram_blocks(clipped)
    result = sieve_notes.render_mermaid(blocks[0]["body"])
    assert result["errors"] == []
    assert result["notices"] == [{"kind": "value_clipped", "line": 4}]
    name = diagrams.notice_name("ja", "value_clipped")
    assert name == "範囲の外の値は、範囲の端に合わせて描かれます"


def test_tx_t04_the_radar_menu_entry_inserts_the_fence(tmp_path):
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
        assert page._act_insert_radar.text() == "レーダー図"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_radar") == "Radar chart"
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "n.md").write_bytes("# n\n\n".encode("utf-8"))
        page._set_vault(vault)
        page.open_note_relpath("n.md")
        editor_widget = page._current_editor()
        cursor = editor_widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor_widget.setTextCursor(cursor)
        head = "# n\n\n"
        page._act_insert_radar.trigger()
        assert editor_widget.toPlainText() == (
            head + sieve_tray_editor.diagram_insert_body("radar", "ja"))
        # one undo takes the fence back out
        editor_widget.undo()
        assert editor_widget.toPlainText() == head
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the repairs' pure layer


def test_tx_t05_relink_summary_answers_the_design_values(f_drift):
    db, root = f_drift
    result = sieve_recall.relink_notes(db, root=root, actor="human",
                                       auto=True)
    summary = memory_model.relink_summary(result)
    assert summary["moves"] == [
        {"from": "c.md", "to": "sub/c2.md",
         "decisions": [3], "checkpoints": [1]}]
    assert summary["unresolved"] == [
        {"path": "d.md", "candidates": 0,
         "decisions": [4], "checkpoints": []}]
    assert summary["after"] == [
        ("memory_drift_fresh", 3),
        ("memory_drift_modified", 1),
        ("memory_drift_missing", 1),
        ("memory_drift_unlinked", 1),
        ("memory_drift_unverified", 0)]
    # the state order rides the engine's own DRIFT_STATES
    assert [key for key, _value in summary["after"]] == [
        f"memory_drift_{state}" for state in sieve_recall.DRIFT_STATES]


def test_tx_t06_refresh_summary_answers_the_design_values(f_drift):
    db, root = f_drift
    result = sieve_recall.refresh_note(db, root=root, actor="human",
                                       note="b.md")
    summary = memory_model.refresh_summary(result)
    assert summary == {
        "note": "b.md",
        "decisions": [2],
        "checkpoints": [],
        "after": [
            ("memory_drift_fresh", 2),
            ("memory_drift_modified", 0),
            ("memory_drift_missing", 3),
            ("memory_drift_unlinked", 1),
            ("memory_drift_unverified", 0)],
    }


def test_tx_t07_the_applied_rebind_leaves_the_two_findings(f_drift):
    db, root = f_drift
    result = sieve_recall.relink_notes(db, root=root, actor="human",
                                       auto=True, apply=True)
    assert result["mode"] == "applied"
    summary = memory_model.relink_summary(result)
    assert len(summary["moves"]) == 1
    # the doctor after the repair answers the design's two findings
    doc = sieve_recall.doctor_db(db, root=root)
    rows = memory_model.doctor_model(doc)
    kinds = [(row["kind"], row.get("record"), row.get("id"))
             for row in rows]
    assert ("note_modified", "decision", 2) in kinds
    assert ("note_missing", "decision", 4) in kinds
    assert doc["total"] == 2


def test_tx_t08_the_repairs_refusals_name_the_engine_words(f_drift):
    db, root = f_drift
    # the AI client may not repair (the person-only rule)
    with pytest.raises(sieve_recall.RecallError) as exc:
        sieve_recall.relink_notes(db, root=root, actor="ai", auto=True)
    assert str(exc.value) == "human_only"
    # a note outside the root answers the path word
    with pytest.raises(sieve_recall.RecallError) as exc:
        sieve_recall.refresh_note(db, root=root, actor="human",
                                  note="../outside.md")
    assert str(exc.value) == "path_not_allowed"
    assert sieve_tray_i18n.tr(
        "ja", "memory_error_path_not_allowed") == \
        "その場所は指定できません（記憶のファイル自身やその隣など）。"
    # a note file that is not there answers the target word
    with pytest.raises(sieve_recall.RecallError) as exc:
        sieve_recall.refresh_note(db, root=root, actor="human",
                                  note="gone.md")
    assert str(exc.value) == "target_not_found"
    # an empty root setting rides the same path word (the engine's
    # own answer; the screen names it, no raw word shows)
    with pytest.raises(sieve_recall.RecallError) as exc:
        sieve_recall.relink_notes(db, root=None, actor="human",
                                  auto=True)
    assert str(exc.value) == "path_not_allowed"
    # the option word carries its own sentence now
    assert sieve_tray_i18n.tr(
        "ja", "memory_error_invalid_option") == "指定が正しくありません。"
    assert sieve_tray_i18n.tr(
        "en", "memory_error_invalid_option") == "An option is not valid."


# ---------------------------------------------------------------------------
# the manage tab's two flows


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


def test_tx_t09_the_rebind_flow_rides_the_trial_and_the_dialog(tmp_path):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_drift_fixture(base / "drift.db", base / "notes")
        win, _app, _gui = _make_window(tmp_path)
        try:
            page = win.memory_page
            _set_memory_db(win, db)
            win.storage.set_setting("memory_root", root)
            page.showEvent(_show_event())
            page.tabs.setCurrentIndex(3)
            page.run_relink_trial()
            # the trial shows the move and the unmatched link
            moves = page._relink_moves_table
            assert moves.rowCount() == 1
            assert moves.item(0, 0).text() == "c.md"
            assert moves.item(0, 1).text() == "sub/c2.md"
            assert moves.item(0, 2).text() == "3"
            assert moves.item(0, 3).text() == "1"
            unmatched = page._relink_unmatched_table
            assert unmatched.rowCount() == 1
            assert unmatched.item(0, 0).text() == "d.md"
            assert unmatched.item(0, 1).text() == "0"
            assert unmatched.item(0, 2).text() == "4"
            assert unmatched.item(0, 3).text() == ""
            after = page._relink_after_table
            assert after.rowCount() == 5
            assert after.item(0, 0).text() == \
                sieve_tray_i18n.tr("ja", "memory_drift_fresh")
            assert after.item(0, 1).text() == "3"
            assert after.item(1, 1).text() == "1"
            assert page._relink_apply_btn.isEnabled() is True
            # the dialog's No leaves every byte as it was
            before = Path(db).read_bytes()
            page._ask = lambda *a, **k: False
            page.run_relink_apply()
            assert Path(db).read_bytes() == before
            # the Yes applies the trial's own move
            page._ask = lambda *a, **k: True
            page.run_relink_apply()
            assert page._status.text() == \
                sieve_tray_i18n.tr("ja", "memory_relink_done").format(n=1)
            assert page._relink_apply_btn.isEnabled() is False
            # the memory moved: the c link answers fresh now
            doc = sieve_recall.doctor_db(db, root=root)
            assert doc["total"] == 2
        finally:
            win.close()


def test_tx_t10_the_acceptance_flow_rides_the_trial_and_the_dialog(
        tmp_path):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_drift_fixture(base / "drift.db", base / "notes")
        win, _app, _gui = _make_window(tmp_path)
        try:
            page = win.memory_page
            _set_memory_db(win, db)
            win.storage.set_setting("memory_root", root)
            page.showEvent(_show_event())
            page.tabs.setCurrentIndex(3)
            page._refresh_note_edit.setText("b.md")
            page.run_refresh_trial()
            table = page._refresh_table
            assert table.rowCount() == 1
            assert table.item(0, 0).text() == "b.md"
            assert table.item(0, 1).text() == "2"
            assert table.item(0, 2).text() == ""
            after = page._refresh_after_table
            assert after.rowCount() == 5
            assert after.item(0, 1).text() == "2"
            assert after.item(1, 1).text() == "0"
            assert after.item(2, 1).text() == "3"
            assert page._refresh_apply_btn.isEnabled() is True
            # the dialog's No leaves every byte as it was
            before = Path(db).read_bytes()
            page._ask = lambda *a, **k: False
            page.run_refresh_apply()
            assert Path(db).read_bytes() == before
            # the Yes takes the note's present content as the basis
            page._ask = lambda *a, **k: True
            page.run_refresh_apply()
            assert page._status.text() == \
                sieve_tray_i18n.tr("ja", "memory_refresh_done").format(
                    n="b.md")
            assert page._refresh_apply_btn.isEnabled() is False
            doc = sieve_recall.doctor_db(db, root=root)
            kinds = [(row["kind"], row.get("id")) for row in doc["findings"]]
            assert ("note_modified", 2) not in kinds
        finally:
            win.close()


def test_tx_t11_the_empty_trials_keep_the_apply_off(tmp_path):
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_drift_fixture(base / "drift.db", base / "notes")
        win, _app, _gui = _make_window(tmp_path)
        try:
            page = win.memory_page
            _set_memory_db(win, db)
            win.storage.set_setting("memory_root", root)
            page.showEvent(_show_event())
            page.tabs.setCurrentIndex(3)
            # the refresh's empty box answers nothing (the prune's own
            # shape) and a note without edits keeps the apply off
            page.run_refresh_trial()
            assert page._refresh_apply_btn.isEnabled() is False
            assert page._refresh_table.isVisible() is False
            page._refresh_note_edit.setText("a.md")
            page.run_refresh_trial()
            assert page._refresh_table.isVisible() is True
            assert page._refresh_table.item(0, 1).text() == ""
            assert page._refresh_apply_btn.isEnabled() is False
            assert page._status.text() == \
                sieve_tray_i18n.tr("ja", "memory_refresh_empty")
            # a note file that is not there names the engine's word
            page._refresh_note_edit.setText("gone.md")
            page.run_refresh_trial()
            assert page._status.text() == \
                sieve_tray_i18n.tr("ja", "memory_error_target_not_found")
        finally:
            win.close()


# ---------------------------------------------------------------------------
# the every-key watch and the pairs tables


def _gui_key_rows():
    """The (key, is_prefix) rows the GUI source's self._("...") calls
    carry - the literal forms only, the dynamic parts left to the
    prefix check."""
    import re
    source = (REPO_ROOT / "sieve_tray_gui.py").read_text(encoding="utf-8")
    rows = []
    for match in re.finditer(r"self\._\(\s*(\"[^\"]*\"|\'[^\']*\')",
                             source):
        key = match.group(1)[1:-1]
        rows.append((key, key.endswith("_")))
    return rows


def test_tx_t12_every_gui_key_carries_its_name():
    missing = []
    for key, is_prefix in _gui_key_rows():
        for lang in ("ja", "en"):
            if is_prefix:
                if not any(existing.startswith(key)
                           for existing in sieve_tray_i18n.STRINGS[lang]):
                    missing.append((lang, "prefix", key))
            else:
                name = sieve_tray_i18n.tr(lang, key)
                if not name or name == key:
                    missing.append((lang, "key", key))
    assert missing == [], missing
    # the fixed defect: the note column's own word
    assert sieve_tray_i18n.tr("ja", "notes_col_note") == "ノート"
    assert sieve_tray_i18n.tr("en", "notes_col_note") == "Note"
    # the two languages carry the same key set
    assert (set(sieve_tray_i18n.STRINGS["ja"])
            == set(sieve_tray_i18n.STRINGS["en"]))


def test_tx_t13_the_pairs_tables_carry_their_headers(tmp_path):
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
        win._select_page("notes")
        page = win.notes_page
        totals = page.notes_totals_table
        assert totals.horizontalHeaderItem(0).text() == "項目"
        assert totals.horizontalHeaderItem(1).text() == "値"
        tasks = page.notes_tasks_totals_table
        assert tasks.horizontalHeaderItem(0).text() == "項目"
        assert tasks.horizontalHeaderItem(1).text() == "値"
        findings = page.notes_findings_table
        assert findings.horizontalHeaderItem(0).text() == "ノート"
        assert sieve_tray_i18n.tr("en", "notes_col_item") == "Item"
        assert sieve_tray_i18n.tr("en", "notes_col_value") == "Value"
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the 2.56.0 byte manifest


def test_tx_t14_the_pure_layer_answers_the_2_56_0_bytes():
    manifest = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert manifest["version"] == "2.56.0"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_app_fixture(base / "app.db")
        answers = run_manifest_calls(db, root)
    assert _canonical(answers) == _canonical(manifest["answers"])


# ---------------------------------------------------------------------------
# the installed wheel


@pytest.fixture(scope="module")
def tx_wheel_path(tmp_path_factory):
    work = tmp_path_factory.mktemp("txwheel")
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
def tx_wheel_venv(tmp_path_factory, tx_wheel_path):
    vd = tmp_path_factory.mktemp("txvenv")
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
         "--no-index", str(tx_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the built wheel did not install")
    return py


TX_WHEEL_PROBE = r"""
import json, shutil, tempfile, zipfile
from pathlib import Path
import sieve_notes
import sieve_recall
import sieve_tray
import sieve_tray_i18n
import sieve_tray_memory as mm
from sieve_tray_editor import DIAGRAM_INSERT_BODIES

out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.58.0"

# the radar fence and its words ride the wheel
keys = list(DIAGRAM_INSERT_BODIES)
assert keys[-4] == "radar" and len(keys) == 20
assert sieve_tray_i18n.tr("ja", "editor_menu_insert_radar") == "レーダー図"
assert sieve_tray_i18n.tr("en", "editor_menu_insert_radar") == "Radar chart"
assert sieve_tray_i18n.tr("ja", "diagram_error_bad_range") == \
    "範囲の指定が正しくありません"
assert sieve_tray_i18n.tr("en", "diagram_error_bad_range") == \
    "The range is not right"
for word in sieve_notes.RADAR_ERROR_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_error_" + word) != word
for word in sieve_notes.RADAR_NOTICE_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_notice_" + word) != word
assert sieve_tray_i18n.tr("ja", "notes_col_note") == "ノート"
assert sieve_tray_i18n.tr("ja", "memory_error_invalid_option") == \
    "指定が正しくありません。"
assert set(sieve_tray_i18n.STRINGS["ja"]) == \
    set(sieve_tray_i18n.STRINGS["en"])

# the repairs' pure layer answers the design values on the drift shape
NOTES = {
    "a.md": "# a\n\n方針は A で進める。\n",
    "b.md": "# b\n\n画面は案 1 で作る。\n",
    "c.md": "# c\n\n検収は 12 月に行う。\n",
    "d.md": "# d\n\n計測は既定のままでよい。\n",
}
with tempfile.TemporaryDirectory() as td:
    base = Path(td)
    root = base / "notes"
    root.mkdir()
    for name, body in NOTES.items():
        (root / name).write_bytes(body.encode("utf-8"))
    db = str(base / "drift.db")
    sieve_recall.remember_decision(
        db, "app", "goal", "方針を A に決めた", "理由1", actor="human",
        source_client="probe", root=str(root), note_rel_path="a.md",
        now="2026-12-03T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "画面は案 1 で作る", "理由2",
        actor="human", source_client="probe", root=str(root),
        note_rel_path="b.md", now="2026-12-03T10:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "context", "検収を 12 月に置く", "理由3", actor="human",
        source_client="probe", root=str(root), note_rel_path="c.md",
        now="2026-12-05T09:00:00Z")
    sieve_recall.remember_decision(
        db, "app", "implementation", "計測は既定のまま", "理由4",
        actor="human", source_client="probe", root=str(root),
        note_rel_path="d.md", now="2026-12-05T10:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s1", "設計が終わった", "実装を始める", actor="human",
        source_client="probe", root=str(root), prompt_note_path="c.md",
        decision_ids=[3], now="2026-12-06T09:00:00Z")
    sieve_recall.save_checkpoint(
        db, "app", "s2", "実装が終わった", "検収を待つ", actor="human",
        source_client="probe", decision_ids=[4], close_previous=True,
        now="2026-12-06T10:00:00Z")
    (root / "b.md").write_bytes("# b\n\n画面は案 2 で作る。\n".encode("utf-8"))
    (root / "sub").mkdir()
    shutil.move(str(root / "c.md"), str(root / "sub" / "c2.md"))
    (root / "d.md").unlink()
    relink = mm.relink_summary(sieve_recall.relink_notes(
        db, root=str(root), actor="human", auto=True))
    assert relink["moves"] == [
        {"from": "c.md", "to": "sub/c2.md",
         "decisions": [3], "checkpoints": [1]}]
    assert relink["unresolved"] == [
        {"path": "d.md", "candidates": 0,
         "decisions": [4], "checkpoints": []}]
    assert relink["after"][0] == ("memory_drift_fresh", 3)
    refresh = mm.refresh_summary(sieve_recall.refresh_note(
        db, root=str(root), actor="human", note="b.md"))
    assert refresh["note"] == "b.md" and refresh["decisions"] == [2]
    assert refresh["after"][0] == ("memory_drift_fresh", 2)

print(json.dumps(out, ensure_ascii=False))
"""


def test_tx_t15_the_wheel_carries_the_release(tx_wheel_path):
    with zipfile.ZipFile(tx_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_memory.py" in names
    assert "sieve_tray_gui.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(tx_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-notes>=0.52.0" in meta
    assert "Requires-Dist: sieve-recall<1,>=0.9.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


def test_tx_t16_the_installed_wheel_answers_the_values(tx_wheel_venv):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [str(tx_wheel_venv), "-I", "-X", "utf8", "-c", TX_WHEEL_PROBE],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    data = json.loads(proc.stdout.strip())
    assert data["version"] == "2.58.0"
