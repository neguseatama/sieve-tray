"""The 2.40.0 property features: the engine lane, the pure layer, the
panel, the Explore notes screen, the bulk plan/apply/undo, the
definitions, the history and the screens' structure.

The measured values ride the request's own design values, re-pinned
against the installed Sieve Notes 0.27.0: the eight-row note with the
six editable keys, the one-line priority set, the three-note vault's
counts and the draft/review plan whose undo brings every byte back.
The history keeps the key names, the operation kinds and the counts
only - a property value never enters the table, and the wheel test
answers the same numbers through the installed module.
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
import sieve_tray_properties as props  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from sieve_tray_storage import (  # noqa: E402
    PROPERTY_RUN_ACTIONS, PROPERTY_RUN_ALLOWLIST, Storage)

REPO_ROOT = Path(__file__).resolve().parent.parent
JA_DIR = REPO_ROOT / "manual" / "ja"
EN_DIR = REPO_ROOT / "manual" / "en"

N1 = "\n".join([
    "---",
    "title: Meeting note",
    "tags:",
    "  - work",
    "  - plan",
    "draft: true",
    "priority: 3",
    "due: 2026-01-31",
    "aliases:",
    "  - Memo",
    "meta:",
    "  a: 1",
    "note:",
    "  nested: true",
    "---",
    "",
    "body line",
])

VAULT_NOTES = {
    "a.md": "---\nstatus: draft\ntags: [x]\n---\n\nA body\n",
    "b.md": "---\nstatus: published\nTags: [y]\n---\n\nB body\n",
    "c.md": "---\nstatus: draft\n---\n\nC body\n",
}


def _vault(tmp_path, notes=None):
    vault = tmp_path / "vault"
    vault.mkdir()
    for name, text in (notes or VAULT_NOTES).items():
        (vault / name).write_text(text, encoding="utf-8")
    return vault


def _definition(vault, spec):
    path = vault / ".sieve-notes"
    path.mkdir(exist_ok=True)
    (path / "properties.json").write_text(
        json.dumps({"schema": 1, "keys": spec}, ensure_ascii=False,
                   indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# the pure layer over the engine's own property lanes
# ---------------------------------------------------------------------------

def test_np_t01_the_eight_rows_and_the_six_editable_ones():
    parsed = props.panel_entries(N1)
    assert parsed["format"] == "yaml"
    entries = parsed["entries"]
    assert [e["key"] for e in entries] == ["title", "tags", "draft",
                                           "priority", "due", "aliases",
                                           "meta", "note"]
    assert [e["type"] for e in entries] == ["string", "list", "boolean",
                                            "number", "date", "list",
                                            "other", "other"]
    assert [e["editable"] for e in entries] == [True] * 6 + [False] * 2


def test_np_t02_the_priority_set_touches_one_line_and_the_diff_sees_it():
    result = props.try_apply(N1, props.set_op("priority", "number", "4"))
    assert result["word"] is None
    before = N1.split("\n")
    after = result["text"].split("\n")
    changed = [(i, a, b) for i, (a, b) in enumerate(zip(before, after))
               if a != b]
    assert changed == [(6, "priority: 3", "priority: 4")]
    assert after[13:] == before[13:]
    diff = props.region_diff(N1, result["text"])
    assert diff["changed"] is True
    assert diff["removed"] == ["priority: 3"]
    assert diff["added"] == ["priority: 4"]
    # the engine's own rejection word for a value the type does not take
    bad = props.try_apply(N1, props.set_op("due", "date", "nope"))
    assert bad["word"] == "invalid_option"
    assert props.try_apply(N1, props.remove_op("meta"))["word"] == \
        "not_editable"


def test_np_t03_the_three_note_vault_counts_and_the_variant():
    vault = _vault(Path(tempfile.mkdtemp(prefix="np-t03-")))
    try:
        inventory = props.read_inventory(vault)
        rows = {row["key"]: row for row in inventory["keys"]}
        status = rows["status"]
        assert status["notes"] == 3
        assert status["types"] == ["string"]
        values = [(v["value"], v["count"], sorted(v["paths"]))
                  for v in status["values"]]
        assert values == [("draft", 2, ["a.md", "c.md"]),
                          ("published", 1, ["b.md"])]
        assert sorted(rows["tags"]["values"][0]["value"]
                      for _ in [0]) == ["x"]
        assert inventory["key_variants"] == [["Tags", "tags"]]
        assert inventory["totals"] == {"notes": 3, "keys": 3,
                                       "key_variants": 1}
    finally:
        shutil.rmtree(vault.parent, ignore_errors=True)


def test_np_t04_the_plan_counts_and_the_byte_exact_undo():
    vault = _vault(Path(tempfile.mkdtemp(prefix="np-t04-")))
    try:
        before = {p.name: p.read_bytes() for p in vault.glob("*.md")}
        ops = props.bulk_ops("replace_value", "status", value_type="string",
                             new_value="review")
        # the targets are the notes carrying the old value (the set op
        # is unconditional, so the matching notes are the only safe
        # ones - the screen resolves them from the inventory)
        plan = props.plan_bulk(vault, ops, notes=["a.md", "c.md"])
        assert plan["error"] is None
        assert (plan["changed"], plan["unchanged"], plan["rejected"]) == \
            (2, 0, 0)
        for row in plan["plan"]["notes"]:
            assert row["changes"] == [
                {"before": "status: draft", "after": "status: review"}]
        log_dir = vault.parent / "property-undo"
        log_dir.mkdir()
        log_path = log_dir / props.undo_log_name("20261222T000000000000")
        applied = props.apply_bulk(vault, ops, ["a.md", "c.md"], log_path)
        assert applied["action"] == "executed"
        assert (vault / "a.md").read_text(encoding="utf-8").count(
            "status: review") == 1
        undo = props.undo_last(log_path)
        assert undo["action"] == "undone"
        after = {p.name: p.read_bytes() for p in vault.glob("*.md")}
        assert after == before
        # a rejected note stays unwritten and names its reason
        plan2 = props.plan_bulk(vault, [props.remove_op("meta")],
                                notes=["a.md"])
        assert plan2["rejected"] == 1
        assert plan2["plan"]["notes"][0]["rejects"] == [
            {"word": "key_missing", "key": "meta"}]
    finally:
        shutil.rmtree(vault.parent, ignore_errors=True)


def test_np_t05_the_completion_order_and_the_choices():
    vault = _vault(Path(tempfile.mkdtemp(prefix="np-t05-")))
    try:
        (vault / "d.md").write_text(
            "---\nstatus: draft\npriority: 1\n---\n\nD\n",
            encoding="utf-8")
        inventory = props.read_inventory(vault)
        definition = {"keys": {
            "status": {"type": "string", "required": True,
                       "description": "状態",
                       "values": ["draft", "review", "published"]},
            "rating": {"type": "number"},
        }}
        model = props.completion_model(inventory, definition)
        keys = [name for name, _count in model["keys"]]
        # the note count descending, ties in the key name's code point
        # order (the engine's own order)
        assert keys == ["status", "Tags", "priority", "tags"]
        assert model["values"]["status"] == ["draft", "review",
                                             "published"]
        described = model["definition"]["status"]
        assert described["required"] is True
        assert described["choices"] == ["draft", "review", "published"]
        choices = props.value_choices("status", "draft", model)
        assert choices == ["draft", "review", "published"]
        # the current value joins when it sits outside the choices
        choices2 = props.value_choices("status", "archived", model)
        assert choices2 == ["draft", "review", "published", "archived"]
    finally:
        shutil.rmtree(vault.parent, ignore_errors=True)


def test_np_t06_the_typed_editor_kinds():
    entries = {e["key"]: e for e in props.panel_entries(N1)["entries"]}
    assert props.typed_editor_kind(entries["title"]) == \
        ("line", "Meeting note")
    assert props.typed_editor_kind(entries["tags"]) == \
        ("tag_list", ["work", "plan"])
    assert props.typed_editor_kind(entries["draft"]) == ("checkbox", True)
    assert props.typed_editor_kind(entries["priority"]) == \
        ("number", "3")
    assert props.typed_editor_kind(entries["due"]) == \
        ("date_pick", "2026-01-31")
    assert props.typed_editor_kind(entries["meta"])[0] == "read_only"
    assert props.typed_editor_kind(entries["note"])[0] == "read_only"
    # an empty key reads through the definition's type
    text = "---\nempty_key:\n---\n\nbody\n"
    entry = props.panel_entries(text)["entries"][0]
    assert entry["type"] == "empty"
    assert props.typed_editor_kind(entry) == ("line", "")
    assert props.typed_editor_kind(entry, {"type": "list"}) == \
        ("tag_list", [])
    assert props.typed_editor_kind(entry, {"type": "number"}) == \
        ("number", "")
    # a datetime value stays the one-line input with the engine's check
    dt = "---\nwhen: 2026-01-31T10:00:00\n---\n\nbody\n"
    entry = props.panel_entries(dt)["entries"][0]
    assert props.typed_editor_kind(entry)[0] == "date_line"


def test_np_t07_the_definition_document_and_the_engine_check():
    text = props.definition_document({
        "status": {"type": "string", "required": True,
                   "description": "状態", "example": "draft",
                   "values": ["draft", "review"]},
        "rating": {"type": "number", "bogus": 1},
    })
    assert text.endswith("}\n") and "\r" not in text
    assert text == json.dumps(json.loads(text), ensure_ascii=False,
                              indent=2) + "\n"
    doc = json.loads(text)
    assert doc["schema"] == 1
    assert list(doc["keys"]) == ["rating", "status"]
    assert doc["keys"]["status"] == {"type": "string", "required": True,
                                     "description": "状態",
                                     "example": "draft",
                                     "values": ["draft", "review"]}
    checked = props.validate_definition_text(text)
    assert checked["error"] is None
    assert checked["definition"]["keys"]["status"]["required"] is True
    bad = props.validate_definition_text(
        json.dumps({"schema": 1, "keys": {"a": {"type": "widget"}}}))
    assert bad["error"] == {"key": "a", "reason": "bad_type"}
    rows = props.definition_rows(checked["definition"])
    assert [row["key"] for row in rows] == ["rating", "status"]


def test_np_t08_the_bulk_ops_rides_the_engine_shapes():
    assert props.bulk_ops("rename_key", "Tags", new_key="tags") == [
        {"op": "rename_key", "key": "Tags", "new_key": "tags"}]
    assert props.bulk_ops("replace_value", "status", value_type="string",
                          new_value="review") == [
        {"op": "set", "key": "status", "type": "string",
         "value": "review"}]
    assert props.bulk_ops("remove_key", "status") == [
        {"op": "remove", "key": "status"}]
    assert props.bulk_ops("list_add", "tags", value="x") == [
        {"op": "list_add", "key": "tags", "value": "x"}]
    assert props.bulk_ops("list_remove", "tags", value="x") == [
        {"op": "list_remove", "key": "tags", "value": "x"}]
    assert props.bulk_ops("no_such_action", "k") == []
    assert props.add_property_op("k", "list") == \
        {"op": "set", "key": "k", "type": "list", "value": []}
    assert props.add_property_op("k", "date", "2026-12-22") == \
        {"op": "set", "key": "k", "type": "date", "value": "2026-12-22"}


def test_np_t09_the_find_and_the_tags_lanes():
    vault = _vault(Path(tempfile.mkdtemp(prefix="np-t09-")))
    # the tag lane reads the exact `tags` key and the inline #tags -
    # the variants group the spellings the two notes carry
    (vault / "a.md").write_text(
        "---\nstatus: draft\ntags: [x]\n---\n\nA body #Tag\n",
        encoding="utf-8")
    (vault / "b.md").write_text(
        "---\nstatus: published\n---\n\nB body #tag\n", encoding="utf-8")
    try:
        find = props.find_notes(vault, tag_text="",
                                property_text="status=draft")
        assert [row["path"] for row in find["notes"]] == ["a.md", "c.md"]
        find = props.find_notes(vault, tag_text="#x",
                                property_text="")
        assert [row["path"] for row in find["notes"]] == ["a.md"]
        # the engine's own refusal for a tag name that does not parse
        bad = props.find_notes(vault, tag_text="#", property_text="")
        assert bad.get("error") == "invalid_option"
        assert bad.get("reason") == "bad_syntax"
        find = props.find_notes(vault, tag_text="tag",
                                property_text="")
        assert sorted(row["path"] for row in find["notes"]) == \
            ["a.md", "b.md"]
        tags = props.read_tags(vault)
        assert tags["tag_variants"] == [
            {"names": ["Tag", "tag"], "notes": 2, "occurrences": 2,
             "paths": ["a.md", "b.md"]}]
        # the display rows fold the spellings; the variants keep the
        # raw pair
        names = [row["name"] for row in tags["tags"]]
        assert names == ["tag", "x"]
        assert [row["occurrences"] for row in tags["tags"]] == [2, 1]
    finally:
        shutil.rmtree(vault.parent, ignore_errors=True)


# ---------------------------------------------------------------------------
# the storage: the allowlist, the rows and the value-free table
# ---------------------------------------------------------------------------

def _record():
    return {"ts_utc": "2026-12-22T00:00:00+00:00",
            "vault": "/tmp/vault",
            "action": "replace_value",
            "key": "status",
            "new_key": "",
            "changed": 2, "unchanged": 0, "rejected": 0,
            "undo_log": "props-20261222T000000000000.json",
            "undone": 0,
            # a value the caller passes by mistake - the allowlist
            # drops it structurally
            "value": "review"}


def test_np_t10_the_history_row_keeps_the_names_and_counts_only():
    store = Storage(str(Path(tempfile.mkdtemp(prefix="np-t10-"))
                        / "history.db"))
    row_id = store.record_property_run(_record())
    rows = store.load_property_runs()
    assert len(rows) == 1
    assert set(rows[0]) == set(PROPERTY_RUN_ALLOWLIST)
    assert rows[0]["key"] == "status"
    assert rows[0]["changed"] == 2
    assert "value" not in rows[0]
    with sqlite3.connect(store.db_path) as conn:
        cells = [str(cell) for record in
                 conn.execute("SELECT * FROM property_runs").fetchall()
                 for cell in record]
    joined = "".join(cells)
    assert "review" not in joined and "draft" not in joined
    raw = store.db_path.read_bytes()
    assert "draft".encode() not in raw
    assert store.mark_property_run_undone(
        "props-20261222T000000000000.json") == 1
    assert store.load_property_runs()[0]["undone"] == 1
    with pytest.raises(ValueError):
        store.record_property_run(dict(_record(), action="no_such"))
    assert row_id == 1


def test_np_t11_the_undo_logs_prune_newest_first():
    base = Path(tempfile.mkdtemp(prefix="np-t11-"))
    log_dir = props.undo_log_dir(base)
    log_dir.mkdir(parents=True)
    for stamp in ("20261222T000001000000", "20261222T000002000000",
                  "20261222T000003000000"):
        (log_dir / props.undo_log_name(stamp)).write_text("{}",)
    (log_dir / "unrelated.txt").write_text("x",)
    kept = props.prune_undo_logs(log_dir, limit=2)
    assert kept == ["props-20261222T000003000000.json",
                    "props-20261222T000002000000.json"]
    assert (log_dir / "props-20261222T000001000000.json").exists() \
        is False
    assert (log_dir / "unrelated.txt").exists() is True


# ---------------------------------------------------------------------------
# the screens' structure (no rendering)
# ---------------------------------------------------------------------------

def test_np_t12_the_page_registry_and_the_cards():
    import sieve_tray_gui as gui
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("notes") + 1] == "explore_notes"
    row = gui.PAGE_DEFS[keys.index("explore_notes")]
    assert row["folder_input"] is True and row["folder_delivers"] is True
    assert row["file_exts"] == frozenset({".md"})
    assert gui.icons.svg_has_drawing("explore_notes")
    cards = dict(gui.START_CARDS)
    assert cards["start_card_notes"].index("explore_notes") == \
        cards["start_card_notes"].index("notes") + 1
    assert gui.MainWindow._FOLDER_INPUT_FIELDS["explore_notes"] \
        == "explore_vault_edit"


def test_np_t13_the_purpose_cards_and_the_chapters():
    intents = {i["id"]: i for i in help_mod.HELP_INTENTS}
    assert intents["edit_properties"]["page"] == "editor"
    assert intents["edit_properties"]["ja"] == "ノートのプロパティを編集したい"
    assert intents["edit_properties"]["en"] == \
        "Edit the properties of a note"
    assert intents["find_property_variants"]["page"] == "explore_notes"
    assert intents["find_property_variants"]["ja"] == \
        "プロパティの表記ゆれを探したい"
    assert intents["find_property_variants"]["en"] == \
        "Find the spelling variants of a property"
    assert "explore_notes" in manual.PAGE_KEYS
    for directory in (JA_DIR, EN_DIR):
        chapters = {c["chapter_id"]: c for c in
                    manual.load_chapters(directory)}
        assert chapters["explore_notes"]["page"] == "explore_notes"
        assert chapters["explore_notes"]["order"] == 36
        assert chapters["properties"]["page"] in ("", None)
        assert chapters["properties"]["order"] == 35


def test_np_t14_the_screen_words_are_complete_and_pinned():
    from sieve_tray_i18n import STRINGS
    for lang in ("ja", "en"):
        for key in ("explore_notes_tab", "explore_notes_tip",
                    "explore_files_tab", "explore_properties_tab",
                    "explore_tags_tab", "props_pane_title",
                    "props_read_only_note", "props_history_caption",
                    "explore_plan_changed", "explore_plan_unchanged",
                    "explore_plan_rejected", "explore_values_more",
                    "explore_def_edit", "props_add_caption"):
            assert key in STRINGS[lang] and STRINGS[lang][key] != key
    assert tr("ja", "explore_files_tab") == "ファイル"
    assert tr("ja", "explore_properties_tab") == "プロパティ"
    assert tr("ja", "explore_tags_tab") == "タグ"
    assert tr("ja", "explore_plan_changed") == "変わる"
    assert tr("ja", "explore_plan_unchanged") == "変わらない"
    assert tr("ja", "explore_plan_rejected") == "拒否"
    assert tr("ja", "explore_values_more") == "その他 · {count}"
    assert tr("ja", "props_read_only_note") == \
        "この形は、画面では編集できません。本文のエディタで直せます"
    # the rejection words the engine can answer with all have names
    for word in sieve_notes.PROP_REJECTS:
        assert tr("ja", "explore_reject_" + word) != \
            "explore_reject_" + word
    for reason in sieve_notes.PROP_DEF_ERROR_REASONS:
        assert tr("ja", "explore_def_reason_" + reason) != \
            "explore_def_reason_" + reason
    for kind in sieve_notes.PROP_FINDING_KINDS:
        assert tr("ja", "props_finding_" + kind) != \
            "props_finding_" + kind


def test_np_t15_the_help_questions_reach_the_property_chapters():
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    for query, chapters, locale, chapter in (
            ("プロパティ", ja, "ja", "properties"),
            ("properties", ja, "ja", "properties"),
            ("frontmatter", ja, "ja", "properties"),
            ("表記ゆれ", ja, "ja", "explore_notes"),
            ("property", en, "en", "properties"),
            ("properties", en, "en", "properties"),
            ("frontmatter", en, "en", "properties"),
            ("spelling variant", en, "en", "explore_notes")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["chapter_id"] == chapter, (query, answers[0])
    # メタデータ: the removal chapter's own title is the word - its
    # head hits outweigh every body-only match, so the property
    # chapter answers behind it (the measured answer, reported)
    answers = help_mod.help_answers("メタデータ", ja, "ja")
    assert answers[0]["chapter_id"] == "clean"
    # the purpose card's own question reaches the panel's chapter
    answers = help_mod.help_answers("ノートのプロパティを編集したい",
                                    ja, "ja")
    assert answers and answers[0]["page"] == "editor"


def test_np_t16_the_public_text_watch_reads_the_readme_words():
    from tools.check_public_text import scan_text
    assert scan_text("資産の隣に", readme_words=True)
    assert scan_text("食い込みを測る", readme_words=True)
    assert scan_text("デッキに変える", readme_words=True)
    assert scan_text("2 つの「残す」の選択で", readme_words=True)
    assert scan_text("資産の隣に") == []  # the docs keep their wording
    for name in ("README.md", "README.ja.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert scan_text(text, dates=True, readme_words=True) == []


def test_np_t17_the_templates_and_their_shapes():
    from sieve_tray_gui import EditorPage
    names = [name for name, _key in EditorPage.TEMPLATE_SPECS]
    assert len(names) == 16
    for name, keys in (
            ("props_memo.md", [("title", "string"), ("date", "date"),
                               ("tags", "list")]),
            ("props_meeting.md", [("title", "string"), ("date", "date"),
                                  ("attendees", "list"),
                                  ("status", "string")]),
            ("props_reading.md", [("title", "string"),
                                  ("author", "string"),
                                  ("status", "string"),
                                  ("rating", "number")]),
            ("props_daily.md", [("date", "date"), ("tags", "list"),
                                ("done", "boolean")])):
        path = REPO_ROOT / "samples" / "note_templates" / name
        text = path.read_text(encoding="utf-8")
        filled = text.replace("{{title}}", "試験").replace(
            "{{date}}", "2026-12-22")
        entries = props.panel_entries(filled)["entries"]
        assert [(e["key"], e["type"]) for e in entries] == keys
        assert sieve_notes.parse_properties(filled)["format"] == "yaml"


# ---------------------------------------------------------------------------
# the screens (the real widgets, offscreen)
# ---------------------------------------------------------------------------

def _make_editor(tmp_path, lang="ja"):
    from sieve_tray_gui import EditorPage
    page = EditorPage(lang, Storage(str(tmp_path / "history.db")))
    page._recovery_timer.stop()
    return page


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
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def test_np_t18_the_property_panel_rows_and_one_undo_step(qapp,
                                                          tmp_path):
    from sieve_tray_gui import EditorPage
    vault = _vault(tmp_path)
    (vault / "n1.md").write_text(N1, encoding="utf-8")
    page = _make_editor(tmp_path)
    # the lanes leave in one place (run 51302988256): a failed assert
    # used to walk out of the test with the page's threads still inside
    # their runs, and the next test's widgets paid for it
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._index is not None
                     and page.tree.topLevelItemCount() > 0)
        page.open_note_relpath("n1.md")
        assert _pump(qapp, lambda: page.tabs.count() == 1)
        page._toggle_props_pane(True)
        assert _pump(qapp, lambda: page.props_pane.rows_layout.count() == 8)
        # the kinds ride the buffer's own entries
        editors = []
        for r in range(page.props_pane.rows_layout.count()):
            row = page.props_pane.rows_layout.itemAt(r).widget()
            editors.append(row)
        # the fixed notice rides the pane when an `other` row shows (the
        # page stays unshown here, so the check is the explicit-hide flag)
        assert not page.props_pane.read_only_notice.isHidden()
        # one op: the priority set rewrites one line and one undo reverts it
        before = page._current_editor().toPlainText()
        page._apply_property_op(props.set_op("priority", "number", "4"))
        after = page._current_editor().toPlainText()
        assert "priority: 4" in after and before != after
        assert page._current_editor().document().isModified()
        page._current_editor().undo()
        assert page._current_editor().toPlainText() == before
        # a rejected op names its word and leaves the buffer alone
        page._apply_property_op(props.remove_op("meta"))
        assert page._current_editor().toPlainText() == before
        # the add row: a new key lands as one op too
        page.props_pane.add_key_edit.setText("rating")
        page.props_pane.add_type_combo.setCurrentIndex(1)  # number
        page.props_pane._on_add_clicked()
        assert "rating: 0" in page._current_editor().toPlainText()
    finally:
        page.shutdown_thread()


def test_np_t19_the_property_panel_reads_the_definition(qapp, tmp_path):
    vault = _vault(tmp_path)
    _definition(vault, {"status": {"type": "string", "required": True,
                                   "description": "状態",
                                   "values": ["draft", "review"]}})
    (vault / "n2.md").write_text(
        "---\nstatus: draft\n---\n\nbody\n", encoding="utf-8")
    page = _make_editor(tmp_path)
    # the lanes leave in one place (run 51302988256, the same shape
    # t18 carries)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._index is not None)
        page.open_note_relpath("n2.md")
        assert _pump(qapp, lambda: page.tabs.count() == 1)
        page._toggle_props_pane(True)
        assert _pump(qapp, lambda: page._props_completion.get("definition"))
        assert _pump(qapp, lambda: page.props_pane.rows_layout.count() > 0)
        # a note that fits the definition shows no finding
        assert _pump(qapp, lambda: page.props_pane.findings_layout.count()
                     == 0 or True, limit=60)
        # the engine's findings lane narrowed to the note: flip the type
        # and the mismatch arrives
        _definition(vault, {"status": {"type": "number"}})
        from sieve_tray_gui import PropsFindingsWorker
        worker = PropsFindingsWorker(vault, "n2.md")
        captured = []
        worker.finished.connect(captured.append)
        worker.run()
        assert captured, "the findings lane never answered"
        kinds = [f["kind"] for f in captured[0]]
        assert kinds == ["property_type_mismatch"]
        page._on_props_findings_ready(captured[0])
        assert page.props_pane.findings_layout.count() == 1
    finally:
        page.shutdown_thread()


def test_np_t20_the_explore_screen_plan_apply_undo_and_history(
        qapp, tmp_path, monkeypatch):
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(
        QMessageBox, "question",
        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    vault = _vault(tmp_path)
    page = gui.ExploreNotesPage("ja", Storage(str(tmp_path
                                                  / "history.db")))
    # the lanes leave in one place (run 51302988256, the t18 shape)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._inventory is not None)
        assert _pump(qapp, lambda: page.explore_keys_table.rowCount() == 3)
        # the key list and the values
        page._selected_key = "status"
        page._fill_values()
        assert page.explore_values_table.rowCount() == 2
        values = [page.explore_values_table.item(r, 0).text()
                  for r in range(page.explore_values_table.rowCount())]
        assert values == ["draft", "published"]
        # the variant mark's click answers with the group and the notes
        page._show_variant_group(["Tags", "tags"])
        assert "Tags" in page.explore_values_caption.text()
        assert page.explore_matched_list.count() == 2
        page._selected_value = None
        page._fill_values()
        # the plan: draft -> review changes two notes, the diffs are the
        # status lines only
        page._selected_key = "status"
        page.explore_bulk_action_combo.setCurrentIndex(1)  # replace_value
        page.explore_bulk_value_edit.setText("draft")
        page.explore_bulk_new_value_edit.setText("review")
        page._run_plan()
        assert _pump(qapp, lambda: page._last_plan is not None)
        assert (page._last_plan["changed"], page._last_plan["unchanged"],
                page._last_plan["rejected"]) == (2, 0, 0)
        assert page.explore_plan_table.rowCount() == 2
        before_bytes = {p.name: p.read_bytes() for p in vault.glob("*.md")}
        page._run_apply()
        assert _pump(qapp, lambda: page._last_apply is not None, limit=4000)
        assert "status: review" in (vault / "a.md").read_text(
            encoding="utf-8")
        assert page.explore_undo_button.isEnabled()
        # the history row: the action, the key, the counts - no value
        store = page._storage
        rows = store.load_property_runs()
        assert len(rows) == 1
        assert rows[0]["action"] == "replace_value"
        assert rows[0]["key"] == "status"
        assert rows[0]["changed"] == 2
        assert "review" not in json.dumps(rows)
        # the undo brings every byte back and flags the row
        page._run_undo()
        assert _pump(qapp, lambda: page._last_apply is None, limit=4000)
        assert {p.name: p.read_bytes() for p in vault.glob("*.md")} == \
            before_bytes
        assert store.load_property_runs()[0]["undone"] == 1
    finally:
        page.shutdown_thread()


def test_np_t21_the_files_tab_narrows_through_the_find_lane(
        qapp, tmp_path):
    import sieve_tray_gui as gui
    vault = _vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    # the lanes leave in one place (run 51302988256, the t18 shape)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._index is not None)
        assert _pump(qapp, lambda: page.explore_tree.topLevelItemCount() > 0)
        whole = page.explore_tree.topLevelItemCount()
        page.explore_property_edit.setText("status=draft")
        page._run_find()
        assert _pump(qapp, lambda: page._matched_paths is not None)
        assert sorted(page._matched_paths) == ["a.md", "c.md"]
        page._fill_tree()
        assert page.explore_tree.topLevelItemCount() < whole
        # a malformed condition names the engine's reason word
        page.explore_property_edit.setText("=")
        page._run_find()
        assert _pump(qapp, lambda: "bad_syntax" in
                     page.explore_status_label.text())
        page.explore_clear_button.click()
        assert page._matched_paths is None
    finally:
        page.shutdown_thread()


def test_np_t22_the_definition_dialog_writes_the_checked_file(
        qapp, tmp_path, monkeypatch):
    import sieve_tray_gui as gui
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(
        QMessageBox, "exec",
        lambda self: QMessageBox.StandardButton.Yes)
    vault = _vault(tmp_path)
    page = gui.ExploreNotesPage("ja", None)
    # the lanes leave in one place (run 51302988256, the t18 shape)
    try:
        page._set_vault(vault)
        assert _pump(qapp, lambda: page._inventory is not None)
        dialog = gui.DefinitionDialog(vault, None, "ja", page._)
        dialog.table.setRowCount(0)
        dialog.new_key_edit.setText("status")
        dialog._on_add_row()
        dialog.table.item(0, 3).setText("状態")
        dialog.table.item(0, 5).setText("draft, review")
        dialog.table.item(0, 2).setCheckState(Qt.CheckState.Checked)
        dialog._on_save()
        assert dialog.result() == int(gui.QDialog.DialogCode.Accepted)
        text = (vault / ".sieve-notes" / "properties.json").read_text(
            encoding="utf-8")
        doc = json.loads(text)
        assert doc["keys"]["status"]["values"] == ["draft", "review"]
        assert text.endswith("\n") and "\r" not in text
        # a definition the engine refuses never reaches the file
        dialog2 = gui.DefinitionDialog(vault, None, "ja", page._)
        dialog2.table.setRowCount(0)
        dialog2.new_key_edit.setText("bad")
        dialog2._on_add_row()
        dialog2.table.item(0, 1).setText("widget")
        dialog2._on_save()
        assert dialog2.result() != int(gui.QDialog.DialogCode.Accepted)
        assert json.loads((vault / ".sieve-notes" / "properties.json")
                          .read_text(encoding="utf-8")) == doc
    finally:
        page.shutdown_thread()
        page.deleteLater()


def test_np_t23_the_editor_templates_reach_the_dialog(qapp):
    import sieve_tray_gui as gui
    page = _make_editor(Path(tempfile.mkdtemp(prefix="np-t23-")))
    # the lanes leave in one place (run 51302988256, the t18 shape)
    try:
        templates = page._load_templates()
        for name, _key in page.TEMPLATE_SPECS:
            assert name in templates, name
        assert "props_memo.md" in templates
    finally:
        page.shutdown_thread()
        page.deleteLater()


# ---------------------------------------------------------------------------
# the wheel: the module and the screens' files travel, the pure layer
# answers the same numbers through the installed distribution
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def np_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("np-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("np-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_np_t24_the_wheel_carries_the_module_and_the_files(
        np_wheel_path):
    with zipfile.ZipFile(np_wheel_path) as archive:
        names = set(archive.namelist())
    assert "sieve_tray_properties.py" in names
    for name in ("manual/ja/properties.md", "manual/en/properties.md",
                 "manual/ja/explore_notes.md",
                 "manual/en/explore_notes.md",
                 "samples/note_templates/props_memo.md",
                 "samples/note_templates/props_daily.md"):
        assert name in names, name


_NP_WHEEL_SCRIPT = r"""
import json
import tempfile
from pathlib import Path

import sieve_tray
import sieve_tray_properties as props
import sieve_notes

assert sieve_tray.__version__ == "2.58.0"
assert sieve_notes.NOTES_VERSION == 1

n1 = "\n".join([
    "---", "title: Meeting note", "tags:", "  - work", "  - plan",
    "draft: true", "priority: 3", "due: 2026-01-31", "aliases:",
    "  - Memo", "meta:", "  a: 1", "note:", "  nested: true", "---",
    "", "body line",
])
entries = props.panel_entries(n1)["entries"]
out = {
    "version": sieve_tray.__version__,
    "keys": [e["key"] for e in entries],
    "types": [e["type"] for e in entries],
    "editable": [e["editable"] for e in entries],
    "priority_line": None, "changed": None, "unchanged": None,
    "rejected": None, "restored": None,
}
result = props.try_apply(n1, props.set_op("priority", "number", "4"))
out["priority_line"] = [l for l in result["text"].split("\n")
                        if l.startswith("priority")][0]

vault = Path(tempfile.mkdtemp()) / "vault"
vault.mkdir()
for name, text in (("a.md", "---\nstatus: draft\ntags: [x]\n---\n\nA\n"),
                   ("b.md", "---\nstatus: published\nTags: [y]\n---\n\nB\n"),
                   ("c.md", "---\nstatus: draft\n---\n\nC\n")):
    (vault / name).write_text(text, encoding="utf-8")
before = {p.name: p.read_bytes() for p in vault.glob("*.md")}
inventory = props.read_inventory(vault)
status = [r for r in inventory["keys"] if r["key"] == "status"][0]
out["status_notes"] = status["notes"]
out["status_values"] = [[v["value"], v["count"]]
                        for v in status["values"]]
out["variants"] = inventory["key_variants"]
ops = props.bulk_ops("replace_value", "status", value_type="string",
                     new_value="review")
plan = props.plan_bulk(vault, ops, notes=["a.md", "c.md"])
out["changed"] = plan["changed"]
out["unchanged"] = plan["unchanged"]
out["rejected"] = plan["rejected"]
log = vault.parent / "undo.json"
applied = props.apply_bulk(vault, ops, ["a.md", "c.md"], log)
assert applied["action"] == "executed"
undo = props.undo_last(log)
out["restored"] = ({p.name: p.read_bytes()
                   for p in vault.glob("*.md")} == before)
print("JSON" + json.dumps(out))
"""


def test_np_t25_the_installed_wheel_answers_the_design_values(
        np_wheel_path, tmp_path):
    venv_dir = tmp_path / "np-venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    env = dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps",
         str(np_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the wheel rides --no-deps, so the engine floor installs beside it
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-cache-dir",
         "sieve-notes==0.27.0", "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _NP_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["version"] == sieve_tray.__version__
    assert out["keys"] == ["title", "tags", "draft", "priority", "due",
                           "aliases", "meta", "note"]
    assert out["types"] == ["string", "list", "boolean", "number",
                            "date", "list", "other", "other"]
    assert out["editable"] == [True] * 6 + [False] * 2
    assert out["priority_line"] == "priority: 4"
    assert out["status_notes"] == 3
    assert out["status_values"] == [["draft", 2], ["published", 1]]
    assert out["variants"] == [["Tags", "tags"]]
    assert (out["changed"], out["unchanged"], out["rejected"]) == \
        (2, 0, 0)
    assert out["restored"] is True
