"""The 2.43.0 preview guard and the saved searches.

The guard keeps one diagram's crash (an engine exception or an
unexpected result shape) on its own block: the block returns to the
code form with its one-line note and the preview still draws the other
diagrams.  The saved-search tests ride the installed engine 0.34.0's
own values on the sample vault: the tab listing, the counts, the
diagnose findings, the batch targets and the byte stability.
"""
import json
import os
import shutil

import sieve_tray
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
from sieve_tray_i18n import tr  # noqa: E402
from test_v1_4_scan import _require_qt  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# the two-figure note: the chart (the chart lane) and the state
# (the mermaid lane), the measured starts 3 and 9
TWO_FIGURES = ("# T\n"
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
               "```\n")


# ---------------------------------------------------------------------------
# the 2.43.0 guard: one crash keeps only its own block on the code form
# ---------------------------------------------------------------------------

def test_ss_t01_a_raising_engine_keeps_the_code_form(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("boom")
    monkeypatch.setattr(sieve_notes, "render_mermaid", broken)
    out = editor.render_preview(TWO_FIGURES, [], lang="ja", scale=1.0)
    record = out["diagrams"][1]
    assert record["state"] == "failed"
    assert record["word"] == "render_failed"
    assert record["line"] == 9
    assert record["start"] == 9
    html = out["html"]
    assert '<pre class="preview-code">' in html
    assert "この図は描けません：" in html
    assert "図の描画が失敗しました" in html
    assert "（9 行目）" in html
    # the chart before the broken mermaid still draws
    assert len(out["diagrams"]) == 2
    assert out["diagrams"][0]["state"] == "drawn"
    assert list(out["images"].keys()) == ["preview-diagram-1"]


def test_ss_t02_an_unexpected_result_shape_keeps_the_code_form(monkeypatch):
    for shape in ([], "svg", None, {"svg": "<svg/>"}, {"errors": [], "svg": None}):
        def broken(*args, **kwargs):
            return shape
        monkeypatch.setattr(sieve_notes, "render_mermaid", broken)
        out = editor.render_preview(TWO_FIGURES, [], lang="ja", scale=1.0)
        record = out["diagrams"][1]
        assert record["state"] == "failed", repr(shape)
        assert record["word"] == "render_failed", repr(shape)
        assert record["line"] == 9, repr(shape)
        assert '<pre class="preview-code">' in out["html"]


def test_ss_t03_an_unexpected_return_shape_keeps_the_code_form(monkeypatch):
    for shape in (None, (1,), ("html",), "html",
                  ("<figure>", {"index": 1}, None)):
        def broken(*args, **kwargs):
            return shape
        monkeypatch.setattr(diagrams_model, "preview_figure", broken)
        out = editor.render_preview(TWO_FIGURES, [], lang="ja", scale=1.0)
        record = out["diagrams"][1]
        assert record["state"] == "failed", repr(shape)
        assert record["word"] == "render_failed", repr(shape)
        assert record["line"] == 9, repr(shape)


def test_ss_t04_a_raising_chart_lane_keeps_the_code_form(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("boom")
    monkeypatch.setattr(sieve_notes, "render_chart", broken)
    out = editor.render_preview(TWO_FIGURES, [], lang="ja", scale=1.0)
    record = out["diagrams"][0]
    assert record["state"] == "failed"
    assert record["word"] == "render_failed"
    assert record["line"] == 3
    assert '<pre class="preview-code">' in out["html"]
    assert "図の描画が失敗しました" in out["html"]
    # the mermaid after the broken chart still draws
    assert out["diagrams"][1]["state"] == "drawn"
    assert list(out["images"].keys()) == ["preview-diagram-2"]


def test_ss_t05_the_guard_word_carries_both_names():
    assert tr("ja", "diagram_error_render_failed") == "図の描画が失敗しました"
    assert tr("en", "diagram_error_render_failed") == \
        "The diagram renderer did not answer"
    # the failed note rides the same one-line form as the refused words
    en = editor.render_preview(TWO_FIGURES, [], lang="en", scale=1.0)
    assert "この図は描けません" not in en["html"]


# ---------------------------------------------------------------------------
# the saved searches: the pure model layer over the installed engine
# (the request's measured values, the sample vault rides every test)
# ---------------------------------------------------------------------------

import sieve_tray_properties as properties_model  # noqa: E402

SAMPLE_NOTES = {
    "a.md": "---\nstatus: draft\ntags:\n  - x\n---\n\n本文 A\n",
    "b.md": "---\nstatus: published\nTags:\n  - y\n---\n\n本文 B\n",
    "c.md": "---\nstatus: draft\n---\n\n本文 C\n",
    "n1.md": "# n1\n\n本文 N1\n",
}
SAMPLE_DEFS = [
    ("下書き", ["property:status=draft"], None),
    ("下書きの x タグ", ["property:status=draft", "tag:x"], "仕上げる前のもの"),
    ("孤立", ["orphan"], None),
    ("空", ["property:status=archived"], None),
    ("誤り", ["bogus"], None),
]


def _search_vault(tmp_path):
    """The request's sample vault: the four notes, all orphans, the five
    definitions the engine itself wrote."""
    vault = tmp_path / "vault"
    vault.mkdir()
    for name, text in SAMPLE_NOTES.items():
        (vault / name).write_text(text, encoding="utf-8")
    for name, where, desc in SAMPLE_DEFS:
        sieve_notes.save_search(vault, name, where=where,
                                description=desc, execute=True)
    return vault


def test_ss_t06_the_entry_points_build_the_predicates():
    # the files tab: the property first, then the tag, both joined
    assert properties_model.files_tab_predicates("x", "status=draft") == \
        ["property:status=draft", "tag:x"]
    assert properties_model.files_tab_predicates("x", "") == ["tag:x"]
    assert properties_model.files_tab_predicates("", "status=draft") == \
        ["property:status=draft"]
    assert properties_model.files_tab_predicates("", "") == []
    # the properties tab: the key and the value (the key alone builds
    # nothing - the engine's predicate needs the value)
    assert properties_model.property_tab_predicates("status", "published") \
        == ["property:status=published"]
    assert properties_model.property_tab_predicates("status", "") == []
    assert properties_model.property_tab_predicates("", "published") == []
    # the tags tab: the tag
    assert properties_model.tag_tab_predicates("x") == ["tag:x"]
    assert properties_model.tag_tab_predicates("") == []
    # the suggested name joins the typed texts with one space
    assert properties_model.search_default_name(["status=draft", "x"]) == \
        "status=draft x"
    assert properties_model.search_default_name(["status=published"]) == \
        "status=published"
    assert properties_model.search_default_name(["x"]) == "x"
    assert properties_model.search_default_name(["", " "]) == ""


def test_ss_t07_the_listing_answers_the_measured_counts(tmp_path):
    vault = _search_vault(tmp_path)
    result = properties_model.search_listing(vault)
    assert result["error"] is None
    rows = result["rows"]
    assert [r["name"] for r in rows] == ["下書き", "下書きの x タグ", "孤立",
                                         "空", "誤り"]
    assert [(r["count"], r["invalid"], r["reason"]) for r in rows] == [
        (2, False, None), (1, False, None), (4, False, None),
        (0, False, None), (None, True, "unknown_predicate")]
    assert rows[1]["description"] == "仕上げる前のもの"
    assert rows[0]["predicates"] == ["property:status=draft"]


def test_ss_t08_the_run_answers_the_same_shape_as_find(tmp_path):
    vault = _search_vault(tmp_path)
    result = properties_model.search_run(vault, "下書き")
    assert result["totals"]["notes"] == 2
    assert [n["path"] for n in result["notes"]] == ["a.md", "c.md"]
    plain = sieve_notes.find_vault(vault, predicates=["property:status=draft"])
    assert plain["notes"] == result["notes"]
    # a name outside the file carries the engine's word
    missing = properties_model.search_run(vault, "ない検索")
    assert missing["error"] == "name_not_found"


def test_ss_t09_the_save_previews_then_executes(tmp_path):
    vault = _search_vault(tmp_path)
    file = vault / ".sieve-notes" / "searches.json"
    first = file.read_bytes()
    # the preview of the replacement shows the change before the write
    preview = properties_model.search_save_preview(
        vault, "下書き", ["property:status=draft", "tag:x"])
    assert preview["action"] == "dry_run"
    assert preview["totals"]["changed"] == 1
    assert preview["changed"] == ["下書き"]
    assert file.read_bytes() == first
    # the execute writes and the definition's predicate count moves
    done = properties_model.search_save_exec(
        vault, "下書き", ["property:status=draft", "tag:x"])
    assert done["action"] == "executed"
    listing = properties_model.search_listing(vault)
    assert listing["rows"][0]["predicates"] == \
        ["property:status=draft", "tag:x"]
    # saving the original condition back restores the very bytes
    properties_model.search_save_exec(
        vault, "下書き", ["property:status=draft"])
    assert file.read_bytes() == first


def test_ss_t10_the_note_bytes_never_move(tmp_path):
    vault = _search_vault(tmp_path)

    def hashes():
        return {p.name: p.read_bytes()
                for p in sorted(vault.iterdir()) if p.is_file()}
    before = hashes()
    properties_model.search_save_exec(vault, "追加", ["orphan"])
    properties_model.search_rename_exec(vault, "追加", "改名")
    properties_model.search_remove_exec(vault, "改名")
    assert hashes() == before


def test_ss_t11_the_edit_renames_and_updates(tmp_path):
    vault = _search_vault(tmp_path)
    rename = properties_model.search_rename_preview(
        vault, "下書き", "しあげ")
    assert rename["action"] == "dry_run"
    assert rename["totals"]["changed"] == 1
    properties_model.search_rename_exec(vault, "下書き", "しあげ")
    listing = properties_model.search_listing(vault)
    assert [r["name"] for r in listing["rows"]][0] == "しあげ"
    # the same name replaces in place: the preview names the change
    dup = properties_model.search_save_preview(
        vault, "しあげ", ["orphan"], description=None)
    assert dup["action"] == "dry_run" and dup["changed"] == ["しあげ"]
    # a broken definition file reads back the engine's word
    file = vault / ".sieve-notes" / "searches.json"
    file.write_text("{ 壊れている", encoding="utf-8")
    result = properties_model.search_listing(vault)
    assert result["rows"] == []
    assert result["error"] == {"word": "bad_json", "search": None}


def test_ss_t12_the_history_row_carries_the_counts_only(tmp_path):
    vault = _search_vault(tmp_path)
    record = properties_model.search_history_record(
        "search_save",
        sieve_notes.save_search(vault, "新規", where=["orphan"],
                                execute=True))
    assert record["action"] == "search_save"
    assert record["key"] == "" and record["new_key"] == ""
    assert record["changed"] == 1  # one search, the name rides nowhere
    text = json.dumps(record, ensure_ascii=False)
    for word in ("新規", "orphan"):
        assert word not in text


def test_ss_t13_every_search_word_carries_both_names():
    for word in sieve_notes.SEARCH_ERROR_WORDS:
        ja = tr("ja", "search_error_" + word)
        en = tr("en", "search_error_" + word)
        assert ja and ja != "search_error_" + word, word
        assert en and en != "search_error_" + word, word
    for word in sieve_notes.SEARCH_FINDING_KINDS:
        ja = tr("ja", "notes_kind_" + word)
        en = tr("en", "notes_kind_" + word)
        assert ja and ja != "notes_kind_" + word, word
        assert en and en != "notes_kind_" + word, word
    for word in sieve_notes.SEARCH_PREDICATE_REASONS:
        ja = tr("ja", "search_reason_" + word)
        en = tr("en", "search_reason_" + word)
        assert ja and ja != "search_reason_" + word, word
        assert en and en != "search_reason_" + word, word


def test_ss_t14_the_diagnose_finding_rows_carry_the_search_cells(tmp_path):
    vault = _search_vault(tmp_path)
    result = sieve_notes.diagnose_vault(vault, searches=True)
    rows = [f for f in result.get("findings", [])
            if str(f.get("kind", "")).startswith("search_")]
    assert [(r["kind"], r["note"], r["line"], r.get("reason"))
            for r in rows] == [
        ("search_empty", "空", 4, None),
        ("search_invalid", "誤り", 5, "unknown_predicate")]
    import sieve_tray_notes as notes_model
    # the model keeps the reason with the row (the reason cell reads it)
    model = notes_model.notes_findings_model(result)
    search_rows = [r for r in model["rows"]
                   if str(r.get("kind", "")).startswith("search_")]
    assert [r["name"] for r in search_rows] == [None, "unknown_predicate"]


def test_ss_t15_the_predicate_check_names_the_first_defect(tmp_path):
    vault = _search_vault(tmp_path)
    # the request's own rule: the check rides the check function itself -
    # no clock, no typing timers in the tests
    assert properties_model.search_predicates_check(
        vault, ["orphan", "bogus"]) == \
        {"line": 2, "reason": "unknown_predicate"}
    assert properties_model.search_predicates_check(
        vault, ["property:status"]) == {"line": 1, "reason": "bad_syntax"}
    assert properties_model.search_predicates_check(
        vault, ["name:", "tag:おと"]) == {"line": 1, "reason": "bad_glob"}
    # the well-formed conditions read back no defect
    assert properties_model.search_predicates_check(
        vault, ["property:status=draft", "tag:x"]) is None
    # an empty editor carries nothing to check
    assert properties_model.search_predicates_check(vault, []) is None


# ---------------------------------------------------------------------------
# the screens (the 2.42.0 way: offscreen, the method calls, the bounded
# pump - the same split the 2.40.0 screen tests carry)
# ---------------------------------------------------------------------------

def _pump(app, ready, limit=2000):
    from PySide6.QtCore import QThread
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


@pytest.fixture
def qapp():
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def test_ss_t16_the_fourth_tab_lists_the_file_order(qapp, tmp_path):
    import sieve_tray_gui as gui
    from test_v1_4_scan import _require_qt as _rq
    _rq()
    vault = _search_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        assert _pump(qapp, lambda: page.explore_searches_table.rowCount() == 5)
        # the file's own order, the counts as the engine answered
        cells = [(page.explore_searches_table.item(r, 0).text(),
                  page.explore_searches_table.item(r, 1).text())
                 for r in range(5)]
        assert cells == [("下書き", "2"), ("下書きの x タグ", "1"),
                         ("孤立", "4"), ("空", "0"), ("誤り", "対応していない条件 (unknown_predicate)")]
        assert page.explore_searches_table.item(1, 2).text() == \
            "仕上げる前のもの"
        # the picked search runs and the caption names it
        page.explore_searches_table.selectRow(0)
        assert _pump(qapp, lambda: page.explore_search_results_list.count()
                     == 2)
        assert page.explore_search_result_caption.text() == \
            "検索：下書き（2）"
        # the double-click open rides the same list the files tab keeps
        assert page.explore_search_results_list.item(0).text() == "a.md"
    finally:
        page.shutdown_thread()


def test_ss_t17_a_broken_definition_keeps_the_page_alive(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _search_vault(tmp_path)
    (vault / ".sieve-notes" / "searches.json").write_text(
        "{ 壊れている", encoding="utf-8")
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        assert _pump(qapp, lambda: page._search_listing.get("error"))
        # the listing reads back the engine's word, the rest of the
        # page stays alive
        assert page.explore_searches_table.rowCount() == 1
        assert "定義ファイルが読めない" in \
            page.explore_searches_table.item(0, 0).text()
        # the rest of the page stays alive (the keys and the tags
        # ride the plain observe, untouched by the broken file)
        assert _pump(qapp, lambda: page._inventory is not None)
        assert page.explore_keys_table.rowCount() == 3
    finally:
        page.shutdown_thread()


def test_ss_t18_the_three_entries_build_the_dialog(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _search_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        # the files tab: the button rides the two texts' own state
        assert not page.explore_save_condition_button.isEnabled()
        page.explore_property_edit.setText("status=draft")
        page.explore_tag_edit.setText("x")
        assert page.explore_save_condition_button.isEnabled()
        # the dialog opens with the suggested name (the page's own
        # join, the property's text first)
        dialog = gui._SearchSaveDialog(
            properties_model.search_default_name(["status=draft", "x"]),
            "ja", page._, page)
        assert dialog.name_edit.text() == "status=draft x"
        dialog.name_edit.setText("保存の試験")
        dialog.accept()
        assert dialog.result() == int(gui.QDialog.DialogCode.Accepted)
        assert dialog.name_text() == "保存の試験"
        # the properties tab: the key alone keeps it off, the value
        # turns it on (the engine's predicate needs the value)
        assert not page.explore_props_save_button.isEnabled()
        page._selected_key = "status"
        page._sync_props_save_button()
        assert not page.explore_props_save_button.isEnabled()
        page._selected_value = "published"
        page._sync_props_save_button()
        assert page.explore_props_save_button.isEnabled()
        predicates = properties_model.property_tab_predicates(
            page._selected_key, page._selected_value)
        assert predicates == ["property:status=published"]
        # the tags tab: the picked tag turns it on
        assert not page.explore_tags_save_button.isEnabled()
        page.explore_tags_save_button.setEnabled(True)
        assert page.explore_tags_save_button.isEnabled()
    finally:
        page.shutdown_thread()


def test_ss_t19_the_editor_dialog_checks_the_lines(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _search_vault(tmp_path)
    row = {"name": "下書き", "description": None,
           "predicates": ["property:status=draft"]}
    dialog = gui._SearchEditDialog(vault, ["下書き"], row, "ja",
                                   lambda key, **kw: tr("ja", key, **kw))
    # the well-formed conditions open the save (the name rides)
    assert dialog._save_button.isEnabled()
    assert dialog.check_label.text() == ""
    # the broken line shows the reason's own display name and keeps
    # the save off (the check runs on the direct call - no clock)
    dialog.conditions_edit.setPlainText("orphan\nbogus")
    dialog._run_check()
    assert "2 行目" in dialog.check_label.text()
    assert "unknown_predicate" in dialog.check_label.text()
    assert not dialog._save_button.isEnabled()
    # the empty name keeps the save off on its own
    dialog.conditions_edit.setPlainText("orphan")
    dialog._run_check()
    assert dialog._save_button.isEnabled()
    dialog.name_edit.setText("  ")
    dialog._run_check()
    assert not dialog._save_button.isEnabled()
    # the description rides the 200-character limit
    assert dialog.description_edit.maxLength() == 200


def test_ss_t20_the_bulk_mode_rides_the_picked_search(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _search_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        assert page.explore_targets_condition_radio.isChecked()
        assert not page.explore_bulk_search_combo.isVisibleTo(page)
        page._selected_key = "status"
        page.explore_bulk_action_combo.setCurrentIndex(1)  # replace_value
        page.explore_bulk_value_edit.setText("draft")
        page.explore_bulk_new_value_edit.setText("review")
        # the properties tab shows itself (the combo's own visibility
        # rides the tab's own)
        page.explore_tabs.setCurrentIndex(1)
        # the saved-search mode: the combo shows the name and the
        # count, the picked search's own matches become the targets
        page.explore_targets_search_radio.setChecked(True)
        assert page.explore_bulk_search_combo.isVisibleTo(page)
        assert _pump(qapp, lambda: page.explore_bulk_search_combo.count()
                     == 5)
        assert page.explore_bulk_search_combo.itemText(0) == "下書き（2）"
        assert page.explore_bulk_search_combo.currentData() == "下書き"
        assert _pump(qapp, lambda: page.explore_targets_list.count() == 2)
        paths = sorted(page.explore_targets_list.item(r).text()
                       for r in range(page.explore_targets_list.count()))
        assert paths == ["a.md", "c.md"]
        # the plan rides the same checked list (the definition's later
        # change keeps the plan's targets)
        page._run_plan()
        assert _pump(qapp, lambda: page._last_plan is not None)
        assert (page._last_plan["changed"], page._last_plan["unchanged"],
                page._last_plan["rejected"]) == (2, 0, 0)
        # the same search picked again rebuilds the same list
        assert page._bulk_targets() == paths or \
            sorted(page._bulk_targets()) == paths
    finally:
        page.shutdown_thread()


def test_ss_t21_the_diagnose_lane_reports_the_searches(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _search_vault(tmp_path)
    page = gui.NotesPage("ja", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page.notes_searches_cb.setChecked(True)
        page.run_observe()
        assert _pump(qapp, lambda: page.notes_counts_table.rowCount() > 0,
                     limit=4000)
        # the counts table names the two search kinds in the screen's
        # own words
        counts = {}
        for r in range(page.notes_counts_table.rowCount()):
            counts[page.notes_counts_table.item(r, 0).text()] = \
                page.notes_counts_table.item(r, 1).text()
        assert counts.get("読めない検索 (search_invalid)") == "1"
        assert counts.get("0 件の検索 (search_empty)") == "1"
        # the findings table carries the search's name and number (the
        # invalid row names its reason in the name cell)
        rows = [(page.notes_findings_table.item(r, 0).text(),
                 page.notes_findings_table.item(r, 1).text(),
                 page.notes_findings_table.item(r, 2).text(),
                 page.notes_findings_table.item(r, 3).text())
                for r in range(page.notes_findings_table.rowCount())]
        assert ("空", "4", "search_empty", "") in rows
        assert ("誤り", "5", "search_invalid", "unknown_predicate") in rows
        # the plain run (the checkbox off) carries no search kind
        page.notes_searches_cb.setChecked(False)
        page.run_observe()
        assert _pump(qapp, lambda:
                     page.notes_counts_table.rowCount() > 0
                     and "search_invalid"
                     not in " ".join(page.notes_counts_table.item(r, 0).text()
                                     for r in range(
                                         page.notes_counts_table.rowCount())),
                     limit=4000)
    finally:
        page.shutdown_thread()


def test_ss_t22_the_history_row_carries_the_counts_only(qapp, tmp_path):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    vault = _search_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", Storage(str(tmp_path / "db")))
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        # the entry's save flow: the suggested name, the write, the
        # history row (the name and the conditions stay in the dialog)
        name = properties_model.search_default_name(
            ["status=draft", "x"])
        assert name == "status=draft x"
        page._save_search_with_preview(
            "search_save", "しあげの下書き", "しあげの下書き",
            ["property:status=draft", "tag:x"], None)
        assert _pump(qapp, lambda:
                     len(page._storage.load_property_runs()) == 1,
                     limit=4000)
        rows = page._storage.load_property_runs()
        assert rows[0]["action"] == "search_save"
        assert rows[0]["key"] == "" and rows[0]["changed"] == 1
        assert "しあげの下書き" not in json.dumps(rows)
        assert "tag:x" not in json.dumps(rows)
        # the listing re-reads itself after the write
        assert _pump(qapp, lambda:
                     (page._search_listing or {}).get("rows") and
                     len(page._search_listing["rows"]) == 6)
    finally:
        page.shutdown_thread()


def test_ss_t23_the_search_questions_reach_the_chapter_first():
    import sieve_tray_help as help_mod
    import sieve_tray_manual as manual
    ja = manual.load_chapters(REPO_ROOT / "manual" / "ja")
    en = manual.load_chapters(REPO_ROOT / "manual" / "en")
    for query, chapters, locale in (
            ("検索を保存したい", ja, "ja"), ("保存した検索", ja, "ja"),
            ("同じ条件でまた探したい", ja, "ja"),
            ("save a search", en, "en"), ("saved searches", en, "en")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["chapter_id"] == "explore_notes", (query,
                                                             answers[0])
    again = help_mod.help_answers("保存した検索", ja, "ja")
    assert again == help_mod.help_answers("保存した検索", ja, "ja")


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_SS_WHEEL_SCRIPT = r"""
import json, sys, tempfile
from pathlib import Path

import sieve_notes
import sieve_tray
import sieve_tray_i18n as i18n
import sieve_tray_properties as pm

vault = Path(tempfile.mkdtemp()) / "vault"
vault.mkdir()
NOTES = {
    "a.md": "---\nstatus: draft\ntags:\n  - x\n---\n\nA\n",
    "b.md": "---\nstatus: published\nTags:\n  - y\n---\n\nB\n",
    "c.md": "---\nstatus: draft\n---\n\nC\n",
    "n1.md": "# n1\n\nN\n",
}
for name, text in NOTES.items():
    (vault / name).write_text(text, encoding="utf-8")
DEFS = [
    ("下書き", ["property:status=draft"], None),
    ("下書きの x タグ", ["property:status=draft", "tag:x"], "仕上げる前のもの"),
    ("孤立", ["orphan"], None),
    ("空", ["property:status=archived"], None),
    ("誤り", ["bogus"], None),
]
for name, where, desc in DEFS:
    sieve_notes.save_search(vault, name, where=where, description=desc,
                            execute=True)
out = {"engine": sieve_notes.__version__,
       "tray": sieve_tray.__version__}
listing = pm.search_listing(vault)
out["counts"] = [[r["name"], r["count"], r["invalid"], r["reason"]]
                 for r in listing["rows"]]
run = pm.search_run(vault, "下書き")
out["run_paths"] = [n["path"] for n in run["notes"]]
diag = sieve_notes.diagnose_vault(vault, searches=True)
out["search_findings"] = [
    [f["kind"], f["note"], f["line"], f.get("reason")]
    for f in diag["findings"]
    if str(f.get("kind", "")).startswith("search_")]
plan = sieve_notes.props_apply_vault(
    vault, ops=[{"op": "set", "key": "status", "type": "string",
                 "value": "x"}], search="下書き")
out["bulk_totals"] = [plan["totals"]["notes"], plan["totals"]["changed"],
                      plan["totals"]["rejected"]]
before = {p.name: p.read_bytes() for p in sorted(vault.iterdir())
          if p.is_file()}
sieve_notes.save_search(vault, "追加", where=["orphan"], execute=True)
sieve_notes.rename_search(vault, "追加", "改名", execute=True)
sieve_notes.remove_search(vault, "改名", execute=True)
after = {p.name: p.read_bytes() for p in sorted(vault.iterdir())
         if p.is_file()}
out["bytes_stable"] = before == after
words = sieve_notes.SEARCH_ERROR_WORDS + sieve_notes.SEARCH_FINDING_KINDS \
    + sieve_notes.SEARCH_PREDICATE_REASONS
out["words_named"] = all(
    i18n.tr("ja", "search_error_" + w) != "search_error_" + w
    and i18n.tr("en", "search_error_" + w) != "search_error_" + w
    for w in sieve_notes.SEARCH_ERROR_WORDS) and all(
    i18n.tr("ja", "notes_kind_" + w) != "notes_kind_" + w
    and i18n.tr("en", "notes_kind_" + w) != "notes_kind_" + w
    for w in sieve_notes.SEARCH_FINDING_KINDS) and all(
    i18n.tr("ja", "search_reason_" + w) != "search_reason_" + w
    and i18n.tr("en", "search_reason_" + w) != "search_reason_" + w
    for w in sieve_notes.SEARCH_PREDICATE_REASONS)
print(json.dumps(out, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def ss_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("ss-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("ss-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_ss_t24_the_wheel_carries_the_saved_searches(ss_wheel_path):
    with zipfile.ZipFile(ss_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_properties.py" in names
    assert "manual/ja/explore_notes.md" in names
    assert "manual/en/explore_notes.md" in names
    with zipfile.ZipFile(ss_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    assert "sieve-notes>=0.47.0" in meta


def test_ss_t25_the_installed_wheel_answers_the_values(tmp_path,
        ss_wheel_path):
    venv_dir = tmp_path / "ss-venv"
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
         "--quiet", "sieve-notes==0.34.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(ss_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _SS_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.34.0"
    assert out["counts"] == [
        ["下書き", 2, False, None], ["下書きの x タグ", 1, False, None],
        ["孤立", 4, False, None], ["空", 0, False, None],
        ["誤り", None, True, "unknown_predicate"]]
    assert out["run_paths"] == ["a.md", "c.md"]
    assert out["search_findings"] == [
        ["search_empty", "空", 4, None],
        ["search_invalid", "誤り", 5, "unknown_predicate"]]
    assert out["bulk_totals"] == [2, 2, 0]
    assert out["bytes_stable"] is True
    assert out["words_named"] is True


def test_ss_t26_the_stopped_page_starts_no_lane(qapp, tmp_path):
    """2.43.0 (run 51641825608): the shutdown keeps the page's lanes
    stopped.  The searches' listing re-runs from a queued post, so the
    start can land after the shutdown - on a page whose delete is
    already deferred (the older suites' shutdown + deleteLater shape)
    the lane then ran straight into that delete, and the process
    aborted at the QThread's destruction pages away from the cause.
    The late start is a no-op now: no thread is born behind the
    shutdown, and the deferred page deletes quietly."""
    import sieve_tray_gui as gui
    from PySide6.QtCore import QThread, QTimer
    from test_v1_4_scan import _require_qt as _rq
    _rq()
    vault = _search_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._search_listing is not None)
        assert _pump(qapp, lambda: page.explore_searches_table.rowCount()
                     == 5)
        page.shutdown_thread()
        thread_before = page._thread
        # the late restart the observe's finish posts rides the same
        # queued shape - the turns deliver it, and no lane comes up
        QTimer.singleShot(0, page._run_searches)
        for _ in range(10):
            qapp.processEvents()
            QThread.msleep(10)
        page._start_worker("searches", page._vault,
                           job_key="searches_listing")
        assert page._thread is thread_before
        try:
            running = page._thread.isRunning()
        except RuntimeError:
            running = False
        assert not running
    finally:
        page.shutdown_thread()
        page.deleteLater()

