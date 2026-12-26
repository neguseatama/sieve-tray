"""The 2.44.0 note tables.

The note-table tests ride the installed engine's own values on the
sample vault: the listing with the counts, the table a view builds
(the headings and the cells verbatim), the three sorts' row orders,
the CSV / Markdown / HTML exports with their byte counts and their
round trip, the save's dry runs and the byte stability, the words'
completeness over the engine's own closed tables and the history rows
(the counts only).  The screen tests ride the same offscreen way the
2.43.0 saved-search tests carry, and the wheel answers the values in a
fresh folder.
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
from sieve_tray_i18n import tr  # noqa: E402
from test_v1_4_scan import _require_qt  # noqa: E402

import sieve_tray_views as views_model  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

SAMPLE_NOTES = {
    "a.md": "---\nstatus: draft\ntags:\n  - x\n---\n\n本文 A\n",
    "b.md": "---\nstatus: published\nTags:\n  - y\n---\n\n本文 B\n",
    "c.md": "---\nstatus: draft\n---\n\n本文 C\n",
    "n1.md": "---\ntags:\n  - a\n  - b\naliases: alpha\ndraft: beta\n"
             "due: 2027-01-15\nmeta: true\nnote: メモ\npriority: 3\n"
             "title: 題名\n---\n\n# n1\n\n本文 N1\n",
}
SAMPLE_VIEWS = [
    ("一覧", {"columns": ["name", "property:status", "tags",
                          "property:priority"]}),
    ("下書き一覧", {"columns": ["name", "property:status"],
                    "search": "下書き",
                    "sort": {"column": "name", "order": "desc"}}),
    ("優先度", {"columns": ["name", "property:priority"],
                "sort": {"column": "property:priority", "order": "desc"}}),
    ("期限", {"columns": ["name", "property:due"],
              "sort": {"column": "property:due", "order": "asc"}}),
    ("リンク", {"columns": ["name", "links_out", "links_in"]}),
    ("その他", {"columns": ["name", "property:aliases", "property:draft",
                            "property:meta"]}),
    ("誤り", {"columns": ["name"], "search": "存在しない"}),
]


def _views_vault(tmp_path):
    """The request's sample vault: the four notes, the saved search and
    the seven views the engine itself wrote."""
    vault = tmp_path / "vault"
    vault.mkdir()
    for name, text in SAMPLE_NOTES.items():
        (vault / name).write_text(text, encoding="utf-8")
    sieve_notes.save_search(vault, "下書き",
                            where=["property:status=draft"], execute=True)
    for name, kwargs in SAMPLE_VIEWS:
        result = sieve_notes.save_view(vault, name, execute=True,
                                       **kwargs)
        assert result.get("error") is None, (name, result)
    return vault


# ---------------------------------------------------------------------------
# the pure model layer over the installed engine
# ---------------------------------------------------------------------------

def test_nt_t01_the_listing_answers_the_measured_counts(tmp_path):
    vault = _views_vault(tmp_path)
    result = views_model.views_listing(vault)
    assert result["error"] is None
    rows = result["rows"]
    assert [r["name"] for r in rows] == ["一覧", "下書き一覧", "優先度",
                                         "期限", "リンク", "その他", "誤り"]
    assert [(r["columns"], r["count"], r["invalid"], r["reason"])
            for r in rows] == [
        (4, 4, False, None), (2, 2, False, None), (2, 4, False, None),
        (2, 4, False, None), (3, 4, False, None), (4, 4, False, None),
        (1, None, True, "unknown_search")]
    assert rows[0]["view"] == 1 and rows[6]["view"] == 7
    assert rows[0]["description"] is None
    assert rows[1]["search"] == "下書き"
    assert rows[1]["sort"] == {"column": "name", "order": "desc"}


def test_nt_t02_the_run_answers_the_engine_s_own_table(tmp_path):
    vault = _views_vault(tmp_path)
    run = views_model.run_view_table(vault, "一覧", lang="ja")
    assert [c["label"] for c in run["columns"]] == \
        ["名前", "status", "タグ", "priority"]
    assert [c["key"] for c in run["columns"]] == \
        ["name", "property:status", "tags", "property:priority"]
    assert [r["cells"] for r in run["rows"]] == [
        ["a", "draft", "x", ""], ["b", "published", "", ""],
        ["c", "draft", "", ""], ["n1", "", "a, b", "3"]]
    assert run["totals"]["notes"] == 4
    assert "truncated" not in run["totals"]
    # the headings ride the screen's language
    en = views_model.run_view_table(vault, "一覧", lang="en")
    assert [c["label"] for c in en["columns"]] == \
        ["Name", "status", "Tags", "priority"]
    assert en["rows"] == run["rows"]
    # a name outside the file carries the engine's word
    missing = views_model.run_view_table(vault, "ない表")
    assert missing["error"] == "name_not_found"


def test_nt_t03_the_sorts_answer_the_measured_orders(tmp_path):
    vault = _views_vault(tmp_path)
    # the name column descending: c first, then a
    assert [r["cells"] for r in views_model.run_view_table(
        vault, "下書き一覧")["rows"]] == [["c", "draft"], ["a", "draft"]]
    # the priority descending: the one number first, the empty cells
    # last (the same order the ascending would carry)
    assert [r["cells"] for r in views_model.run_view_table(
        vault, "優先度")["rows"]] == [["n1", "3"], ["a", ""],
                                      ["b", ""], ["c", ""]]
    # the due date ascending: the one date first, the empty cells last
    assert [r["cells"] for r in views_model.run_view_table(
        vault, "期限")["rows"]] == [["n1", "2027-01-15"], ["a", ""],
                                    ["b", ""], ["c", ""]]


def test_nt_t04_the_link_and_property_columns_answer_the_cells(tmp_path):
    vault = _views_vault(tmp_path)
    # the links ride the index's counts (every sample note is an
    # orphan, so the counts read zero)
    assert [r["cells"] for r in views_model.run_view_table(
        vault, "リンク")["rows"]] == [["a", "0", "0"], ["b", "0", "0"],
                                      ["c", "0", "0"],
                                      ["n1", "0", "0"]]
    # the property cells keep the values as written, the booleans read
    # true, and a missing property reads the empty text
    assert [r["cells"] for r in views_model.run_view_table(
        vault, "その他")["rows"]] == [["a", "", "", ""],
                                      ["b", "", "", ""],
                                      ["c", "", "", ""],
                                      ["n1", "alpha", "beta", "true"]]


def test_nt_t05_a_refusing_view_answers_its_word(tmp_path):
    vault = _views_vault(tmp_path)
    run = views_model.run_view_table(vault, "誤り")
    assert run["error"] == "unknown_search"
    assert run["columns"] == [] and run["rows"] == []


def test_nt_t06_the_exports_answer_the_measured_bytes(tmp_path):
    vault = _views_vault(tmp_path)
    outside = tmp_path / "out"
    outside.mkdir()
    paths = {"csv": outside / "一覧.csv", "md": outside / "一覧.md",
             "html": outside / "一覧.html"}
    for fmt, path in paths.items():
        result = views_model.view_export_exec(vault, "一覧", fmt, path,
                                              lang="ja")
        assert result.get("error") is None, (fmt, result)
        assert result["totals"]["rows"] == 4
    csv_bytes = paths["csv"].read_bytes()
    assert len(csv_bytes) == 81
    assert csv_bytes[:3] == b"\xef\xbb\xbf"
    assert csv_bytes.decode("utf-8-sig").count("\n") == 5
    assert len(paths["md"].read_bytes()) == 152
    html_text = paths["html"].read_text(encoding="utf-8")
    assert len(paths["html"].read_bytes()) == 453
    assert html_text.count("<script") == 0
    assert html_text.count("<th>") == 4
    # the same input twice writes the same bytes
    again = outside / "again.csv"
    views_model.view_export_exec(vault, "一覧", "csv", again, lang="ja")
    twice = outside / "twice.csv"
    views_model.view_export_exec(vault, "一覧", "csv", twice, lang="ja")
    views_model.view_export_exec(vault, "一覧", "csv", twice, lang="ja")
    assert twice.read_bytes() == again.read_bytes()
    # the csv module reads the cells back
    import csv as csv_module
    with open(paths["csv"], newline="", encoding="utf-8-sig") as handle:
        rows = list(csv_module.reader(handle))
    run = views_model.run_view_table(vault, "一覧", lang="ja")
    assert rows[0] == ["名前", "status", "タグ", "priority"]
    assert rows[1:] == [r["cells"] for r in run["rows"]]
    # the refusals ride the engine's own words (nothing is overwritten)
    result = views_model.view_export_exec(vault, "一覧", "csv", again,
                                          lang="ja")
    assert result["error"] == "output_exists"
    assert again.read_bytes() == csv_bytes
    result = views_model.view_export_exec(vault, "一覧", "csv",
                                          vault / "一覧.csv", lang="ja")
    assert result["error"] == "output_inside_vault"
    assert not (vault / "一覧.csv").exists()


def test_nt_t07_the_suggested_names_and_the_entry_build(tmp_path):
    # the suggested export name replaces the reserved characters
    assert views_model.export_default_name("一覧", "csv") == "一覧.csv"
    assert views_model.export_default_name("一覧", "md") == "一覧.md"
    assert views_model.export_default_name("一覧", "html") == "一覧.html"
    assert views_model.export_default_name('a/b:c*d?e"f<g>h|i',
                                           "csv") == "a_b_c_d_e_f_g_h_i.csv"
    assert views_model.export_default_name("", "csv") == ""
    assert views_model.export_default_name("一覧", "pdf") == ""
    # the entry from a saved search suggests the screen's own template
    assert views_model.table_name_from_search(
        "下書き", "{name}の表") == "下書きの表"
    assert views_model.table_name_from_search(
        "下書き", "{name} table") == "下書き table"


def test_nt_t08_the_column_choices_answer_the_inventory_order(tmp_path):
    vault = _views_vault(tmp_path)
    inventory = sieve_notes.props_inventory_vault(vault)
    choices = views_model.column_choices(inventory)
    assert choices[:5] == ["name", "path", "tags", "links_out",
                           "links_in"]
    assert choices[5:] == ["property:" + key
                           for key in ("status", "tags", "Tags",
                                       "aliases", "draft", "due",
                                       "meta", "note", "priority",
                                       "title")]
    assert len(choices) == 15


def test_nt_t09_the_dialog_check_names_the_first_defect(tmp_path):
    vault = _views_vault(tmp_path)
    # the well-formed definition reads back the dry run's totals
    checked = views_model.dialog_check(vault, "新しい表", ["name"], None,
                                       [], None)
    assert checked["error"] is None
    assert checked["totals"] == {"views": 8, "added": 1, "changed": 0,
                                 "removed": 0}
    # the definition's shape: the columns and the sort
    checked = views_model.dialog_check(vault, "新しい表", [], None, [],
                                       None)
    assert checked == {"stage": "definition", "error": "bad_columns",
                       "reason": None, "predicate": None}
    checked = views_model.dialog_check(vault, "新しい表",
                                       ["name", "name"], None, [], None)
    assert checked["error"] == "bad_columns"
    checked = views_model.dialog_check(vault, "新しい表",
                                       ["name", "property:"], None, [],
                                       None)
    assert checked["error"] == "bad_column"
    checked = views_model.dialog_check(vault, "新しい表",
                                       ["name", "property:a=b"], None,
                                       [], None)
    assert checked["error"] == "bad_column"
    checked = views_model.dialog_check(vault, "新しい表", ["name"], None,
                                       [],
                                       {"column": "path", "order": "asc"})
    assert checked["error"] == "bad_sort"
    # the conditions' spelling: the first defect's line and reason
    checked = views_model.dialog_check(vault, "新しい表", ["name"], None,
                                       ["orphan", "bogus"], None)
    assert checked == {"stage": "condition", "error": "bad_predicate",
                       "reason": "unknown_predicate", "line": 2}
    checked = views_model.dialog_check(vault, "新しい表", ["name"], None,
                                       ["property:status"], None)
    assert checked["reason"] == "bad_syntax" and checked["line"] == 1
    # a source search rides the same checks (the views' own words)
    checked = views_model.dialog_check(vault, "新しい表", ["name"],
                                       "下書き", [], None)
    assert checked["error"] is None


def test_nt_t10_the_save_previews_then_executes(tmp_path):
    vault = _views_vault(tmp_path)
    file = vault / ".sieve-notes" / "views.json"
    first = file.read_bytes()
    # the preview of the replacement shows the change before the write
    preview = views_model.view_save_preview(
        vault, "一覧", ["name"])
    assert preview["action"] == "dry_run"
    assert preview["totals"]["changed"] == 1
    assert preview["changed"] == ["一覧"]
    assert file.read_bytes() == first
    # the execute writes and the definition's column count moves
    done = views_model.view_save_exec(vault, "一覧", ["name"])
    assert done["action"] == "executed"
    listing = views_model.views_listing(vault)
    assert listing["rows"][0]["columns"] == 1
    # saving the original definition back restores the very bytes
    views_model.view_save_exec(vault, "一覧",
                               ["name", "property:status", "tags",
                                "property:priority"])
    assert file.read_bytes() == first


def test_nt_t11_the_note_bytes_never_move_and_the_rename_rounds(tmp_path):
    vault = _views_vault(tmp_path)
    file = vault / ".sieve-notes" / "views.json"

    def hashes():
        return {p.name: p.read_bytes() for p in sorted(vault.iterdir())
                if p.is_file()}
    before = hashes()
    views_model.view_save_exec(vault, "追加", ["name"])
    views_model.view_rename_exec(vault, "追加", "改名")
    views_model.view_remove_exec(vault, "改名")
    assert hashes() == before
    # the rename's round trip restores the engine's own bytes
    first = file.read_bytes()
    views_model.view_rename_exec(vault, "一覧", "仮の表")
    assert file.read_bytes() != first
    views_model.view_rename_exec(vault, "仮の表", "一覧")
    assert file.read_bytes() == first


def test_nt_t12_a_vault_without_the_file_answers_an_empty_listing(
        tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "a.md").write_text("本文 A\n", encoding="utf-8")
    result = views_model.views_listing(vault)
    assert result == {"rows": [], "error": None}
    missing = views_model.run_view_table(vault, "一覧")
    assert missing["error"] == "name_not_found"
    # the choices still offer the closed five over the plain vault
    choices = views_model.column_choices(
        sieve_notes.props_inventory_vault(vault))
    assert choices[:5] == ["name", "path", "tags", "links_out",
                           "links_in"]


def test_nt_t13_a_broken_file_and_a_broken_view_read_the_words(tmp_path):
    vault = _views_vault(tmp_path)
    file = vault / ".sieve-notes" / "views.json"
    file.write_text("{ 壊れている", encoding="utf-8")
    result = views_model.views_listing(vault)
    assert result["rows"] == []
    assert result["error"] == {"word": "bad_json", "view": None}
    # one broken view refuses the listing with the view's own number
    file.write_text(json.dumps({
        "schema": 1,
        "views": [{"name": "壊れ", "columns": []}],
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    result = views_model.views_listing(vault)
    assert result["rows"] == []
    assert result["error"] == {"word": "bad_columns", "view": 1}


def test_nt_t14_every_engine_word_carries_both_names():
    for word in sieve_notes.VIEW_ERROR_WORDS:
        ja = tr("ja", "view_error_" + word)
        en = tr("en", "view_error_" + word)
        assert ja and ja != "view_error_" + word, word
        assert en and en != "view_error_" + word, word
    for word in sieve_notes.VIEW_FINDING_KINDS:
        ja = tr("ja", "notes_kind_" + word)
        en = tr("en", "notes_kind_" + word)
        assert ja and ja != "notes_kind_" + word, word
        assert en and en != "notes_kind_" + word, word
    for form in sieve_notes.VIEW_COLUMN_FORMS:
        if form.startswith("property:"):
            ja = tr("ja", "view_column_property", name="status")
            en = tr("en", "view_column_property", name="status")
            assert ja == "プロパティ：status"
            assert en == "Property: status"
        else:
            ja = tr("ja", "view_column_" + form)
            en = tr("en", "view_column_" + form)
            assert ja and ja != "view_column_" + form, form
            assert en and en != "view_column_" + form, form


def test_nt_t15_the_history_row_carries_the_counts_only(tmp_path):
    vault = _views_vault(tmp_path)
    record = views_model.view_history_record(
        "view_save",
        sieve_notes.save_view(vault, "新規の表", columns=["name"],
                              where=["orphan"], description="説明の語",
                              execute=True))
    assert record["action"] == "view_save"
    assert record["key"] == "" and record["new_key"] == ""
    assert record["changed"] == 1  # one table, nothing else rides
    text = json.dumps(record, ensure_ascii=False)
    for word in ("新規の表", "orphan", "説明の語", "name"):
        assert word not in text


def test_nt_t16_the_diagnose_finding_rows_carry_the_view_cells(tmp_path):
    vault = _views_vault(tmp_path)
    result = sieve_notes.diagnose_vault(vault, views=True)
    rows = [f for f in result.get("findings", [])
            if str(f.get("kind", "")).startswith("view_")]
    assert [(r["kind"], r["note"], r["line"], r.get("reason"))
            for r in rows] == [
        ("view_invalid", "誤り", 7, "unknown_search")]
    import sieve_tray_notes as notes_model
    model = notes_model.notes_findings_model(result)
    view_rows = [r for r in model["rows"]
                 if str(r.get("kind", "")).startswith("view_")]
    assert [r["name"] for r in view_rows] == ["unknown_search"]


# ---------------------------------------------------------------------------
# the screens (the 2.43.0 way: offscreen, the method calls, the bounded
# pump)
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


def test_nt_t17_the_fifth_tab_lists_and_runs_the_tables(qapp, tmp_path):
    import sieve_tray_gui as gui
    from test_v1_4_scan import _require_qt as _rq
    _rq()
    vault = _views_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        assert _pump(qapp, lambda: page.explore_tables_table.rowCount()
                     == 7)
        # the file's own order, the counts as the engine answered (the
        # refusing view names its reason's display name in the
        # row-count cell)
        cells = [(page.explore_tables_table.item(r, 0).text(),
                  page.explore_tables_table.item(r, 1).text())
                 for r in range(7)]
        assert cells == [("一覧", "4"), ("下書き一覧", "2"), ("優先度", "4"),
                         ("期限", "4"), ("リンク", "4"), ("その他", "4"),
                         ("誤り", "その名前の検索はない (unknown_search)")]
        assert page.explore_tables_table.item(0, 2).text() == "4"
        # the picked table runs and the caption names it (the engine's
        # own headings ride the result)
        page.explore_tabs.setCurrentIndex(4)
        page.explore_tables_table.selectRow(0)
        assert _pump(qapp, lambda: page.explore_table_result.rowCount()
                     == 4)
        assert page.explore_table_caption.text() == "表：一覧（4 行）"
        headers = [page.explore_table_result.horizontalHeaderItem(c).text()
                   for c in range(page.explore_table_result.columnCount())]
        assert headers == ["名前", "status", "タグ", "priority"]
        assert page.explore_table_result.item(3, 2).text() == "a, b"
        assert not page.explore_table_truncated_label.isVisibleTo(page)
        # the row carries the note's path (the double-click opens it)
        assert page.explore_table_result.item(0, 0).data(
            gui.Qt.ItemDataRole.UserRole) == "a.md"
        # the refusing view answers its word on the status line
        page.explore_tables_table.selectRow(6)
        assert _pump(qapp, lambda: "unknown_search"
                     in page.explore_status_label.text())
    finally:
        page.shutdown_thread()


def test_nt_t18_a_broken_file_and_an_empty_vault_keep_the_page_alive(
        qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _views_vault(tmp_path)
    (vault / ".sieve-notes" / "views.json").write_text(
        "{ 壊れている", encoding="utf-8")
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        assert _pump(qapp, lambda: page._tables_listing.get("error"))
        # the listing reads back the engine's word, the rest of the
        # page stays alive
        assert page.explore_tables_table.rowCount() == 1
        assert "定義ファイルが読めません" in \
            page.explore_tables_table.item(0, 0).text()
        assert _pump(qapp, lambda: page._inventory is not None)
        assert page.explore_keys_table.rowCount() > 0
        # the searches' tab stays alive the same way (its own file is
        # untouched here)
        assert _pump(qapp, lambda: page._search_listing is not None)
        assert page._search_listing["error"] is None
    finally:
        page.shutdown_thread()
    # a vault without the file lists nothing and answers no error
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "a.md").write_text("本文 A\n", encoding="utf-8")
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(plain)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        assert page._tables_listing == {"rows": [], "error": None}
        assert page.explore_tables_table.rowCount() == 0
    finally:
        page.shutdown_thread()


def test_nt_t19_the_editor_dialog_checks_the_input(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _views_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        assert _pump(qapp, lambda: page._search_listing is not None)
        choices = views_model.column_choices(page._inventory)
        # the empty dialog opens with the name column and no sort
        dialog = gui._ViewEditDialog(vault, page._valid_search_rows(),
                                     choices, None, "ja", page._, page)
        assert dialog.columns() == ["name"]
        assert dialog.sort() is None
        assert dialog.search() is None
        # the empty name keeps the save off on its own
        assert not dialog._save_button.isEnabled()
        dialog.name_edit.setText("新しい表")
        dialog._run_check()
        assert dialog._save_button.isEnabled()
        # the source combo offers all the notes and the searches that
        # run (the refusing search stays out)
        assert dialog.source_combo.count() == 2
        assert dialog.source_combo.currentData() is None
        dialog.source_combo.setCurrentIndex(1)
        assert dialog.search() == "下書き"
        # the choices carry the closed five and the vault's property
        # keys (the display names ride the screen's words)
        labels = [dialog.column_combo.itemText(i)
                  for i in range(dialog.column_combo.count())]
        assert "プロパティ：status" in labels
        assert "リンク（出）" in labels
        # a broken column shows the word's display name and keeps the
        # save off (the check runs on the direct call - no clock)
        dialog._append_column("property:")
        dialog.columns_list.setCurrentRow(1)
        dialog._run_check()
        assert "読めない列がある" in dialog.check_label.text()
        assert not dialog._save_button.isEnabled()
        dialog._take_column_out()
        dialog._run_check()
        assert dialog._save_button.isEnabled()
        # a broken condition line shows the line and the reason's own
        # display name
        dialog.conditions_edit.setPlainText("orphan\nbogus")
        dialog._run_check()
        assert "2 行目" in dialog.check_label.text()
        assert "unknown_predicate" in dialog.check_label.text()
        assert not dialog._save_button.isEnabled()
        dialog.conditions_edit.setPlainText("")
        dialog._run_check()
        assert dialog._save_button.isEnabled()
        # the add button appends the picked choice, the columns
        # reorder, and the sort rides the picked column
        dialog.column_combo.setCurrentIndex(
            dialog.column_combo.findData("property:status"))
        dialog._add_column()
        assert dialog.columns() == ["name", "property:status"]
        dialog.columns_list.setCurrentRow(1)
        dialog._move_column_up()
        assert dialog.columns() == ["property:status", "name"]
        dialog._move_column_down()
        assert dialog.columns() == ["name", "property:status"]
        dialog.sort_combo.setCurrentIndex(
            dialog.sort_combo.findData("property:status"))
        dialog.order_combo.setCurrentIndex(1)
        assert dialog.sort() == {"column": "property:status",
                                 "order": "desc"}
        assert dialog._save_button.isEnabled()
        # the out button removes the picked column and the sort's
        # column with it
        dialog.columns_list.setCurrentRow(1)
        dialog._take_column_out()
        assert dialog.sort() is None
        assert dialog._save_button.isEnabled()
        # the empty name keeps the save off on its own
        dialog.name_edit.setText("  ")
        dialog._run_check()
        assert not dialog._save_button.isEnabled()
        # the description rides the 200-character limit
        assert dialog.description_edit.maxLength() == 200
        # the entry from a saved search: the suggested name, the
        # source and the name column
        row = {"name": views_model.table_name_from_search(
                   "下書き", tr("ja", "explore_table_default_name")),
               "search": "下書き", "where": [], "columns": ["name"],
               "sort": None, "description": None}
        assert row["name"] == "下書きの表"
        dialog = gui._ViewEditDialog(vault, page._valid_search_rows(),
                                     choices, row, "ja", page._, page)
        assert dialog.name_edit.text() == "下書きの表"
        assert dialog.search() == "下書き"
        assert dialog.columns() == ["name"]
        assert dialog._save_button.isEnabled()
    finally:
        page.shutdown_thread()


def test_nt_t20_the_save_flow_records_the_counts_only(qapp, tmp_path):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    vault = _views_vault(tmp_path)
    page = gui.ExploreNotesPage("ja", Storage(str(tmp_path / "db")))
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        # the entry's save flow: the write, the history row (the name
        # and the columns stay in the dialog)
        page._save_table_with_preview(
            "view_save", "試験の表", "試験の表", ["name"], None, [],
            None, None)
        assert _pump(qapp, lambda:
                     len(page._storage.load_property_runs()) == 1,
                     limit=4000)
        rows = page._storage.load_property_runs()
        assert rows[0]["action"] == "view_save"
        assert rows[0]["key"] == "" and rows[0]["changed"] == 1
        assert "試験の表" not in json.dumps(rows)
        # the listing re-reads itself after the write
        assert _pump(qapp, lambda:
                     len((page._tables_listing or {}).get("rows") or [])
                     == 8)
    finally:
        page.shutdown_thread()


def test_nt_t21_the_export_flow_writes_and_refuses(qapp, tmp_path,
                                                   monkeypatch):
    import sieve_tray_gui as gui
    vault = _views_vault(tmp_path)
    outside = tmp_path / "out"
    outside.mkdir()
    page = gui.ExploreNotesPage("ja", None)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._tables_listing is not None)
        # the executed export: the file lands and the success line
        # counts the rows (the file name rides nowhere)
        target = outside / "一覧.csv"
        page._exporting_table_name = "一覧"
        page._start_worker("view_export", page._vault, name="一覧",
                           fmt="csv", out_path=str(target), lang="ja")
        assert _pump(qapp, lambda: "行を書き出しました"
                     in page.explore_status_label.text())
        assert page.explore_status_label.text() == "4 行を書き出しました。"
        expected = views_model.view_export_exec(
            vault, "一覧", "csv", outside / "expected.csv", lang="ja")
        assert expected.get("error") is None
        assert target.read_bytes() == (outside / "expected.csv") \
            .read_bytes()
        # the refused destination names the engine's word and brings
        # the dialog back (the test answers the dialog's exec with a
        # reject - nothing is overwritten)
        opened = []
        real_dialog = gui._ViewExportDialog

        class ReopeningDialog(real_dialog):
            def exec(self):
                opened.append(self.view_name)
                return gui.QDialog.DialogCode.Rejected

        monkeypatch.setattr(gui, "_ViewExportDialog", ReopeningDialog)
        page._start_worker("view_export", page._vault, name="一覧",
                           fmt="csv", out_path=str(target), lang="ja")
        assert _pump(qapp, lambda: "output_exists"
                     in page.explore_status_label.text())
        assert _pump(qapp, lambda: len(opened) == 1 and
                     opened[0] == "一覧")
        assert target.read_bytes() == (outside / "expected.csv") \
            .read_bytes()
    finally:
        page.shutdown_thread()
    # the dialog itself suggests the name and keeps the folder on the
    # format's switch
    from test_v1_4_scan import _require_qt as _rq
    _rq()
    dialog = gui._ViewExportDialog("一覧", "ja",
                                   lambda key, **kw: tr("ja", key, **kw))
    fmt, path = dialog.values()
    assert fmt == "csv"
    assert Path(path).name == "一覧.csv"
    dialog.format_combo.setCurrentIndex(1)
    fmt, path = dialog.values()
    assert fmt == "md"
    assert Path(path).name == "一覧.md"


def test_nt_t22_the_diagnose_lane_reports_the_tables(qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _views_vault(tmp_path)
    page = gui.NotesPage("ja", None)
    try:
        page.notes_input_edit.setText(str(vault))
        page.notes_views_cb.setChecked(True)
        page.run_observe()
        assert _pump(qapp, lambda: page.notes_counts_table.rowCount() > 0,
                     limit=4000)
        # the counts table names the two view kinds in the screen's
        # own words
        counts = {}
        for r in range(page.notes_counts_table.rowCount()):
            counts[page.notes_counts_table.item(r, 0).text()] = \
                page.notes_counts_table.item(r, 1).text()
        assert counts.get("読めない表 (view_invalid)") == "1"
        assert counts.get("0 件の表 (view_empty)") == "0"
        # the findings table carries the view's name and number (the
        # invalid row names its reason in the name cell)
        rows = [(page.notes_findings_table.item(r, 0).text(),
                 page.notes_findings_table.item(r, 1).text(),
                 page.notes_findings_table.item(r, 2).text(),
                 page.notes_findings_table.item(r, 3).text())
                for r in range(page.notes_findings_table.rowCount())]
        assert ("誤り", "7", "view_invalid", "unknown_search") in rows
        # the plain run (the checkbox off) carries no view kind
        page.notes_views_cb.setChecked(False)
        page.run_observe()
        assert _pump(qapp, lambda:
                     page.notes_counts_table.rowCount() > 0
                     and "view_invalid"
                     not in " ".join(page.notes_counts_table.item(r, 0)
                                     .text()
                                     for r in range(
                                         page.notes_counts_table
                                         .rowCount())),
                     limit=4000)
    finally:
        page.shutdown_thread()


def test_nt_t23_the_table_questions_reach_the_chapter_first():
    import sieve_tray_help as help_mod
    import sieve_tray_manual as manual
    ja = manual.load_chapters(REPO_ROOT / "manual" / "ja")
    en = manual.load_chapters(REPO_ROOT / "manual" / "en")
    for query, chapters, locale in (
            ("表にしたい", ja, "ja"), ("ノートの表", ja, "ja"),
            ("プロパティを一覧にしたい", ja, "ja"),
            ("CSVに書き出したい", ja, "ja"),
            ("table of notes", en, "en"),
            ("export notes to csv", en, "en")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["chapter_id"] == "explore_notes", (query,
                                                             answers[0])
    again = help_mod.help_answers("ノートの表", ja, "ja")
    assert again == help_mod.help_answers("ノートの表", ja, "ja")


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_NT_WHEEL_SCRIPT = r"""
import json, sys, tempfile
from pathlib import Path

import sieve_notes
import sieve_tray
import sieve_tray_i18n as i18n
import sieve_tray_views as wm

vault = Path(tempfile.mkdtemp()) / "vault"
vault.mkdir()
NOTES = {
    "a.md": "---\nstatus: draft\ntags:\n  - x\n---\n\nA\n",
    "b.md": "---\nstatus: published\nTags:\n  - y\n---\n\nB\n",
    "c.md": "---\nstatus: draft\n---\n\nC\n",
    "n1.md": "---\ntags:\n  - a\n  - b\naliases: alpha\ndraft: beta\n"
             "due: 2027-01-15\nmeta: true\nnote: メモ\npriority: 3\n"
             "title: 題名\n---\n\n# n1\n\nN\n",
}
for name, text in NOTES.items():
    (vault / name).write_text(text, encoding="utf-8")
sieve_notes.save_search(vault, "下書き",
                        where=["property:status=draft"], execute=True)
VIEWS = [
    ("一覧", {"columns": ["name", "property:status", "tags",
                          "property:priority"]}),
    ("下書き一覧", {"columns": ["name", "property:status"],
                    "search": "下書き",
                    "sort": {"column": "name", "order": "desc"}}),
    ("優先度", {"columns": ["name", "property:priority"],
                "sort": {"column": "property:priority", "order": "desc"}}),
    ("期限", {"columns": ["name", "property:due"],
              "sort": {"column": "property:due", "order": "asc"}}),
    ("リンク", {"columns": ["name", "links_out", "links_in"]}),
    ("その他", {"columns": ["name", "property:aliases", "property:draft",
                            "property:meta"]}),
    ("誤り", {"columns": ["name"], "search": "存在しない"}),
]
for name, kwargs in VIEWS:
    r = sieve_notes.save_view(vault, name, execute=True, **kwargs)
    assert r.get("error") is None, (name, r)
out = {"engine": sieve_notes.__version__,
       "tray": sieve_tray.__version__}
listing = wm.views_listing(vault)
out["listing"] = [[r["name"], r["columns"], r["count"], r["invalid"],
                   r["reason"]] for r in listing["rows"]]
run = wm.run_view_table(vault, "一覧", lang="ja")
out["headings"] = [c["label"] for c in run["columns"]]
out["cells"] = [r["cells"] for r in run["rows"]]
out["orders"] = [[r["cells"][0] for r in wm.run_view_table(
    vault, name)["rows"]] for name in ("下書き一覧", "優先度", "期限")]
outside = Path(tempfile.mkdtemp())
sizes = []
for fmt in ("csv", "md", "html"):
    p = outside / ("一覧." + fmt)
    r = wm.view_export_exec(vault, "一覧", fmt, p, lang="ja")
    assert r.get("error") is None, (fmt, r)
    sizes.append(len(p.read_bytes()))
out["bytes"] = sizes
csv_bytes = (outside / "一覧.csv").read_bytes()
out["csv_bom"] = csv_bytes[:3] == b"\xef\xbb\xbf"
out["csv_lines"] = csv_bytes.decode("utf-8-sig").count("\n")
html_text = (outside / "一覧.html").read_text(encoding="utf-8")
out["html_script"] = html_text.count("<script")
out["html_th"] = html_text.count("<th>")
diag = sieve_notes.diagnose_vault(vault, views=True)
out["view_findings"] = [
    [f["kind"], f["note"], f["line"], f.get("reason")]
    for f in diag["findings"]
    if str(f.get("kind", "")).startswith("view_")]
inventory = sieve_notes.props_inventory_vault(vault)
out["choices"] = wm.column_choices(inventory)
before = {p.name: p.read_bytes() for p in sorted(vault.iterdir())
          if p.is_file()}
sieve_notes.save_view(vault, "追加", columns=["name"], execute=True)
sieve_notes.rename_view(vault, "追加", "改名", execute=True)
sieve_notes.remove_view(vault, "改名", execute=True)
after = {p.name: p.read_bytes() for p in sorted(vault.iterdir())
         if p.is_file()}
out["bytes_stable"] = before == after
first = (vault / ".sieve-notes" / "views.json").read_bytes()
sieve_notes.rename_view(vault, "一覧", "仮の表", execute=True)
sieve_notes.rename_view(vault, "仮の表", "一覧", execute=True)
out["rename_roundtrip"] = \
    (vault / ".sieve-notes" / "views.json").read_bytes() == first
forms = sieve_notes.VIEW_COLUMN_FORMS
out["words_named"] = all(
    i18n.tr("ja", "view_error_" + w) != "view_error_" + w
    and i18n.tr("en", "view_error_" + w) != "view_error_" + w
    for w in sieve_notes.VIEW_ERROR_WORDS) and all(
    i18n.tr("ja", "notes_kind_" + w) != "notes_kind_" + w
    and i18n.tr("en", "notes_kind_" + w) != "notes_kind_" + w
    for w in sieve_notes.VIEW_FINDING_KINDS) and all(
    i18n.tr("ja", "view_column_" + f) != "view_column_" + f
    and i18n.tr("en", "view_column_" + f) != "view_column_" + f
    for f in forms if not f.startswith("property:")) and (
    i18n.tr("ja", "view_column_property", name="s")
    == "プロパティ：s"
    and i18n.tr("en", "view_column_property", name="s")
    == "Property: s")
print(json.dumps(out, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def nt_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("nt-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("nt-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_nt_t24_the_wheel_carries_the_note_tables(nt_wheel_path):
    with zipfile.ZipFile(nt_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_views.py" in names
    assert "manual/ja/explore_notes.md" in names
    assert "manual/en/explore_notes.md" in names
    with zipfile.ZipFile(nt_wheel_path) as z:
        meta_name = [n for n in names
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    assert "sieve-notes>=0.36.0" in meta


def test_nt_t25_the_installed_wheel_answers_the_values(tmp_path,
        nt_wheel_path):
    venv_dir = tmp_path / "nt-venv"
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
         "--quiet", str(nt_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _NT_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.34.0"
    assert out["listing"] == [
        ["一覧", 4, 4, False, None], ["下書き一覧", 2, 2, False, None],
        ["優先度", 2, 4, False, None], ["期限", 2, 4, False, None],
        ["リンク", 3, 4, False, None], ["その他", 4, 4, False, None],
        ["誤り", 1, None, True, "unknown_search"]]
    assert out["headings"] == ["名前", "status", "タグ", "priority"]
    assert out["cells"] == [
        ["a", "draft", "x", ""], ["b", "published", "", ""],
        ["c", "draft", "", ""], ["n1", "", "a, b", "3"]]
    assert out["orders"] == [["c", "a"], ["n1", "a", "b", "c"],
                             ["n1", "a", "b", "c"]]
    assert out["bytes"] == [81, 152, 453]
    assert out["csv_bom"] is True and out["csv_lines"] == 5
    assert out["html_script"] == 0 and out["html_th"] == 4
    assert out["view_findings"] == [
        ["view_invalid", "誤り", 7, "unknown_search"]]
    assert out["choices"] == [
        "name", "path", "tags", "links_out", "links_in",
        "property:status", "property:tags", "property:Tags",
        "property:aliases", "property:draft", "property:due",
        "property:meta", "property:note", "property:priority",
        "property:title"]
    assert out["bytes_stable"] is True
    assert out["rename_roundtrip"] is True
    assert out["words_named"] is True
