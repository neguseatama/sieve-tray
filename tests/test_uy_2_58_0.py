"""The 2.58.0 release: the three new diagram kinds.

The engine pair is the published wheels (sieve-notes 0.52.0 and
sieve-recall 0.9.0, the measured start).  The insert bodies ride the
0.51.0 design values' own shapes - the treemap of one budget, the
ishikawa of one slow page, the tree view of one project folder - so
every body renders with no error and no notice at the measured
viewBox.  The 2.57.0 byte manifest rides tests/fixtures/memory_258.json
(generated against the published 2.57.0 wheel; two rounds identical).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pytest

import sieve_notes  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_editor  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
from sieve_tray_editor import DIAGRAM_INSERT_BODIES  # noqa: E402

REPO_ROOT = Path(sieve_tray.__file__).resolve().parent
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "memory_258.json"

TREEMAP_JA = ("```mermaid\ntreemap-beta\n  title 予算\n"
              "\"開発\"\n  \"画面\": 6\n  \"API\": 4\n\"運用\": 5\n```")
TREEMAP_EN = ("```mermaid\ntreemap-beta\n  title Budget\n"
              "\"Dev\"\n  \"UI\": 6\n  \"API\": 4\n\"Ops\": 5\n```")
ISHIKAWA_JA = ("```mermaid\nishikawa-beta\n  遅い画面\n  通信\n"
               "    回線が細い\n    再送が多い\n  画面\n"
               "    画像が大きい\n      未圧縮\n  人\n```")
ISHIKAWA_EN = ("```mermaid\nishikawa-beta\n  Slow page\n  Network\n"
               "    Thin line\n    Many resends\n  Page\n"
               "    Large images\n      Uncompressed\n  People\n```")
TREEVIEW = ("```mermaid\ntreeView-beta\n  my-project/\n    src/\n"
            "      index.js\n    \"read me.md\"\n```")

MEASURED = {
    ("treemap", "ja"): ("0.0 0.0 512.0 380.0", TREEMAP_JA),
    ("treemap", "en"): ("0.0 0.0 512.0 380.0", TREEMAP_EN),
    ("ishikawa", "ja"): ("0.0 0.0 302.0 208.0", ISHIKAWA_JA),
    ("ishikawa", "en"): ("0.0 0.0 380.0 208.0", ISHIKAWA_EN),
    ("treeview", "ja"): ("0.0 0.0 164.0 112.0", TREEVIEW),
    ("treeview", "en"): ("0.0 0.0 164.0 112.0", TREEVIEW),
}


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True,
                      default=str)


def build_app_fixture(db):
    """The app database of the byte manifest (the same shape the
    fixture generator rides)."""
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
        "/nonexistent-memory-258.db")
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


import sieve_recall  # noqa: E402, F401 - the fixture builder rides it


# ---------------------------------------------------------------------------
# the words


def test_uy_t01_the_three_families_carry_their_names():
    # the engine's own tuples, read at run time - no copy here
    assert sieve_notes.ISHIKAWA_ERROR_WORDS == (
        "missing_event", "missing_cause", "bad_node", "bad_depth",
        "too_large")
    assert sieve_notes.ISHIKAWA_NOTICE_WORDS == ()
    assert sieve_notes.TREEMAP_ERROR_WORDS == (
        "missing_node", "bad_node", "bad_value", "bad_depth", "too_large")
    assert sieve_notes.TREEMAP_NOTICE_WORDS == ("label_hidden",
                                                "unsupported_syntax")
    assert sieve_notes.TREEVIEW_ERROR_WORDS == (
        "missing_node", "bad_node", "bad_depth", "too_large")
    assert sieve_notes.TREEVIEW_NOTICE_WORDS == ("unsupported_syntax",)
    missing = []
    for family in (sieve_notes.ISHIKAWA_ERROR_WORDS
                   + sieve_notes.TREEMAP_ERROR_WORDS
                   + sieve_notes.TREEVIEW_ERROR_WORDS):
        for lang in ("ja", "en"):
            name = sieve_tray_i18n.tr(lang, "diagram_error_" + family)
            if not name or name == family:
                missing.append(("error", family, lang))
    for family in (sieve_notes.TREEMAP_NOTICE_WORDS
                   + sieve_notes.TREEVIEW_NOTICE_WORDS):
        for lang in ("ja", "en"):
            name = sieve_tray_i18n.tr(lang, "diagram_notice_" + family)
            if not name or name == family:
                missing.append(("notice", family, lang))
    assert missing == [], missing
    # the two words this release names
    assert sieve_tray_i18n.tr(
        "ja", "diagram_error_missing_event") == "特性要因図の結果の行がありません"
    assert sieve_tray_i18n.tr(
        "en", "diagram_error_missing_event") == \
        "The ishikawa carries no effect line"
    assert sieve_tray_i18n.tr(
        "ja", "diagram_error_missing_cause") == "特性要因図の分類の行がありません"
    assert sieve_tray_i18n.tr(
        "en", "diagram_error_missing_cause") == \
        "The ishikawa carries no category line"
    # the two languages carry the same key set
    assert (set(sieve_tray_i18n.STRINGS["ja"])
            == set(sieve_tray_i18n.STRINGS["en"]))


def test_uy_t02_the_bodies_join_and_draw_at_the_measured_boxes():
    keys = list(DIAGRAM_INSERT_BODIES)
    assert len(keys) == 20
    assert keys[-3:] == ["treemap", "ishikawa", "treeview"]
    assert keys[-4] == "radar"
    assert DIAGRAM_INSERT_BODIES["treemap"] == {"ja": TREEMAP_JA,
                                                "en": TREEMAP_EN}
    assert DIAGRAM_INSERT_BODIES["ishikawa"] == {"ja": ISHIKAWA_JA,
                                                 "en": ISHIKAWA_EN}
    assert DIAGRAM_INSERT_BODIES["treeview"] == {"ja": TREEVIEW,
                                                 "en": TREEVIEW}
    for (key, lang), (box, body) in MEASURED.items():
        assert sieve_tray_editor.diagram_insert_body(key, lang) == body
        code = body[len("```mermaid\n"):-len("```")]
        result = sieve_notes.render_mermaid(code)
        assert result["errors"] == [], (key, lang, result["errors"])
        assert result["notices"] == [], (key, lang, result["notices"])
        head = result["svg"].split("\n")[0]
        view = head.split('viewBox="')[1].split('"')[0]
        assert view == box, (key, lang, view)


def test_uy_t03_the_ishikawa_words_name_themselves_in_the_preview():
    import sieve_tray_diagrams as diagrams
    no_effect = "```mermaid\nishikawa-beta\n```"
    blocks = diagrams.diagram_blocks(no_effect)
    assert len(blocks) == 1
    html, record, svg = diagrams.preview_figure(1, blocks[0], "ja")
    assert html is None and svg is None
    assert record["word"] == "missing_event"
    note = diagrams.failed_note_html("ja", record["word"], record["line"])
    assert "特性要因図の結果の行がありません" in note
    assert "missing_event" not in note
    # the code without the categories answers the other word
    result = sieve_notes.render_mermaid("ishikawa-beta\n  遅い画面\n")
    assert result["errors"] == [{"word": "missing_cause", "line": 2}]
    name = sieve_tray_i18n.tr("ja", "diagram_error_missing_cause")
    assert name == "特性要因図の分類の行がありません"


def test_uy_t04_the_three_menu_entries_insert_their_fences(tmp_path):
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
        assert page._act_insert_treemap.text() == "ツリーマップ"
        assert page._act_insert_ishikawa.text() == "特性要因図"
        assert page._act_insert_treeview.text() == "ツリー表示"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_treemap") == "Treemap"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_ishikawa") == "Ishikawa diagram"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_treeview") == "Tree view"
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
        page._act_insert_treemap.trigger()
        page._act_insert_ishikawa.trigger()
        page._act_insert_treeview.trigger()
        assert editor_widget.toPlainText() == (
            head
            + sieve_tray_editor.diagram_insert_body("treemap", "ja")
            + sieve_tray_editor.diagram_insert_body("ishikawa", "ja")
            + sieve_tray_editor.diagram_insert_body("treeview", "ja"))
        # one undo takes the last fence back out
        editor_widget.undo()
        assert editor_widget.toPlainText() == (
            head
            + sieve_tray_editor.diagram_insert_body("treemap", "ja")
            + sieve_tray_editor.diagram_insert_body("ishikawa", "ja"))
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the 2.57.0 byte manifest


def test_uy_t05_the_pure_layer_answers_the_2_57_0_bytes():
    manifest = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert manifest["version"] == "2.57.0"
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        db, root = build_app_fixture(base / "app.db")
        answers = run_manifest_calls(db, root)
    assert _canonical(answers) == _canonical(manifest["answers"])


# ---------------------------------------------------------------------------
# the installed wheel


@pytest.fixture(scope="module")
def uy_wheel_path(tmp_path_factory):
    work = tmp_path_factory.mktemp("uywheel")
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
def uy_wheel_venv(tmp_path_factory, uy_wheel_path):
    vd = tmp_path_factory.mktemp("uyvenv")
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
         "--no-index", str(uy_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the built wheel did not install")
    return py


UY_WHEEL_PROBE = r"""
import json
import sieve_notes
import sieve_recall
import sieve_tray
import sieve_tray_i18n
from sieve_tray_editor import DIAGRAM_INSERT_BODIES

out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.58.0"

keys = list(DIAGRAM_INSERT_BODIES)
assert keys[-3:] == ["treemap", "ishikawa", "treeview"] and len(keys) == 20
assert sieve_tray_i18n.tr("ja", "editor_menu_insert_treemap") == "ツリーマップ"
assert sieve_tray_i18n.tr("ja", "editor_menu_insert_ishikawa") == "特性要因図"
assert sieve_tray_i18n.tr("ja", "editor_menu_insert_treeview") == "ツリー表示"
assert sieve_tray_i18n.tr("en", "editor_menu_insert_ishikawa") == \
    "Ishikawa diagram"
for word in sieve_notes.ISHIKAWA_ERROR_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_error_" + word) != word
for word in sieve_notes.TREEVIEW_ERROR_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_error_" + word) != word
for word in sieve_notes.TREEMAP_ERROR_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_error_" + word) != word
for word in sieve_notes.TREEMAP_NOTICE_WORDS:
    assert sieve_tray_i18n.tr("ja", "diagram_notice_" + word) != word
assert set(sieve_tray_i18n.STRINGS["ja"]) == \
    set(sieve_tray_i18n.STRINGS["en"])
print(json.dumps(out, ensure_ascii=False))
"""


def test_uy_t06_the_wheel_carries_the_release(uy_wheel_path):
    with zipfile.ZipFile(uy_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_editor.py" in names
    assert "sieve_tray_gui.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(uy_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-notes>=0.52.0" in meta
    assert "Requires-Dist: sieve-recall<1,>=0.9.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


def test_uy_t07_the_installed_wheel_answers_the_values(uy_wheel_venv):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [str(uy_wheel_venv), "-I", "-X", "utf8", "-c", UY_WHEEL_PROBE],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    data = json.loads(proc.stdout.strip())
    assert data["version"] == "2.58.0"
