"""The 2.55.0 release: the memory's own diagrams and the two new
fences.

The engine pair is the published wheels (sieve-notes 0.47.0 and
sieve-recall 0.6.0, the measured start).  The fixed database rides the
recall 0.6.0 request's own shape - the four decisions of ``app`` (the
third replacing the second, the fourth proposed by the AI client), the
checkpoint that carries the third decision, and the one decision of
``lib`` - and answers the request's measured values on the engine
before anything else is asserted.  The new tab answers the engine's
own text byte for byte (``render_diagram_text`` through the pure
``diagram_args``), the counts ride ``diagram_summary``'s rows, the cut
names the truncated flag, a project without records names
``not_found`` and the database bytes stay, the draw rides the preview
pane the figures already render through, the copy and the save wrap
the text the way the tasks text saves it, and the 挿入 menu gains the
packet and the block fences (the measured clean bodies, the pinned
viewBoxes).  Every word the engines carry keeps its name in both
languages (the packet and the block families included, the vocabulary
watch's own walk), the 2.54.0 answers stay byte-identical, and no test
reads a clock.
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
import sieve_tray_editor as sieve_tray_editor  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_memory as memory_model  # noqa: E402
from sieve_tray_editor import DIAGRAM_INSERT_BODIES  # noqa: E402

REPO_ROOT = Path(sieve_tray.__file__).resolve().parent
REPO_DIST = REPO_ROOT / "dist"

# ---------------------------------------------------------------------------
# the fixed database (the recall 0.6.0 request's own shape)


def build_fixture(db):
    """The app records, the checkpoint and the one lib record."""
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
        db, "app", "m1", "状態", "次", actor="human", source_client="test",
        decision_ids=[3], now="2026-12-06T09:00:00Z")
    sieve_recall.remember_decision(
        db, "lib", "learning", "別の記録", "理由5", actor="human",
        source_client="test", now="2026-12-05T12:00:00Z")


@pytest.fixture(scope="module")
def f_data():
    with tempfile.TemporaryDirectory() as td:
        db = str(Path(td) / "memory.db")
        build_fixture(db)
        yield db, Path(td)


# ---------------------------------------------------------------------------
# the pure layer


def test_dg_t01_diagram_args_carries_the_call_keywords():
    """The house style: an argument at its default stays out, so the
    plain call carries the project and the kind only."""
    assert memory_model.diagram_args("app", "flow") == {
        "entity": "app", "kind": "flow"}
    assert memory_model.diagram_args("app", "timeline") == {
        "entity": "app", "kind": "timeline"}
    assert memory_model.diagram_args(
        "app", "flow", confirmed_only=True) == {
            "entity": "app", "kind": "flow", "confirmed_only": True}
    assert memory_model.diagram_args("app", "flow", limit=2) == {
        "entity": "app", "kind": "flow", "limit": 2}
    assert memory_model.diagram_args(
        "app", "timeline", confirmed_only=True, limit=100) == {
            "entity": "app", "kind": "timeline",
            "confirmed_only": True, "limit": 100}


def test_dg_t02_diagram_summary_carries_the_engine_counts(f_data):
    """The counts ride the engine's answer untouched: the decisions,
    the checkpoints, the edges of a flow or the dates of a timeline,
    and the truncated flag."""
    db, _td = f_data
    result = sieve_recall.render_diagram_text(
        db, **memory_model.diagram_args("app", "flow"))
    rows = memory_model.diagram_summary(result)
    assert rows == [
        ("memory_diagram_decisions", 4),
        ("memory_diagram_checkpoints", 1),
        ("memory_diagram_edges", 2),
        ("memory_diagram_truncated", False),
    ]
    result = sieve_recall.render_diagram_text(
        db, **memory_model.diagram_args("app", "timeline"))
    rows = memory_model.diagram_summary(result)
    assert rows == [
        ("memory_diagram_decisions", 4),
        ("memory_diagram_checkpoints", 1),
        ("memory_diagram_dates", 3),
        ("memory_diagram_truncated", False),
    ]


def test_dg_t03_the_fixed_data_answers_the_measured_values(f_data):
    """The engine answers the request's design values on the fixed
    database before anything else is asserted."""
    db, _td = f_data
    flow = sieve_recall.render_diagram_text(
        db, **memory_model.diagram_args("app", "flow"))
    assert flow["text"].startswith("flowchart TD\n")
    assert flow["decisions"] == 4 and flow["checkpoints"] == 1
    assert flow["edges"] == 2 and flow["truncated"] is False
    timeline = sieve_recall.render_diagram_text(
        db, **memory_model.diagram_args("app", "timeline"))
    assert timeline["dates"] == 3 and timeline["truncated"] is False
    cut = sieve_recall.render_diagram_text(
        db, **memory_model.diagram_args("app", "flow", limit=2))
    assert cut["truncated"] is True and cut["edges"] == 1
    with pytest.raises(sieve_recall.RecallError) as caught:
        sieve_recall.render_diagram_text(
            db, **memory_model.diagram_args("nosuch", "flow"))
    assert caught.value.word == "not_found"


# ---------------------------------------------------------------------------
# the word names


def _missing_word_names():
    """The (family, kind, word, language) tuples the tables cannot
    name - the notes families walk through the lanes' prefix table,
    the recall vocabularies ride the memory_* prefixes."""
    lanes = {
        "MERMAID": "diagram", "GANTT": "diagram", "ER": "diagram",
        "CHART": "diagram", "SEQUENCE": "diagram", "MINDMAP": "diagram",
        "TIMELINE": "diagram", "CANVAS": "diagram", "CLASS": "diagram",
        "JOURNEY": "diagram", "QUADRANT": "diagram", "GIT": "diagram",
        "KANBAN": "diagram", "SANKEY": "diagram", "XYCHART": "diagram",
        "PACKET": "diagram", "BLOCK": "diagram", "RADAR": "diagram",
            "TREEMAP": "diagram",
        # 2.58.0: the ishikawa and the tree view families the engines
        # 0.51.0 and 0.52.0 draw join the diagram table
        "ISHIKAWA": "diagram", "TREEVIEW": "diagram",
        "GRAPH": "notes_graph", "PACK": "pack", "RENAME": "rename",
        "SEARCH": "search", "VIEW": "view", "EXPORT_HTML": "export",
        "EXPORT_SITE": "export_site", "EXPORT_EPUB": "export_epub",
        "EXPORT_SLIDES": "slides", "CALENDAR": "calendar",
    }
    missing = []
    recall_prefixes = (
        ("ERROR_WORDS", "memory_error"),
        ("REVIEW_STATES", "memory_review"),
        ("DECISION_CATEGORIES", "memory_category"),
        ("DRIFT_STATES", "memory_drift"),
        ("CHECKPOINT_STATUSES", "memory_status"),
        ("DOCTOR_KINDS", "memory_doctor"),
    )
    for suffix, prefix in recall_prefixes:
        for word in getattr(sieve_recall, suffix):
            for lang in ("ja", "en"):
                name = sieve_tray_i18n.tr(lang, "%s_%s" % (prefix, word))
                if not name or name == word:
                    missing.append(("recall", suffix, word, lang))
    for name in sorted(dir(sieve_notes)):
        for kind_suffix, kind in (("_ERROR_WORDS", "error"),
                                  ("_NOTICE_WORDS", "notice")):
            if not name.endswith(kind_suffix):
                continue
            family = name[:name.rindex(kind_suffix)]
            prefix = lanes.get(family)
            assert prefix is not None, (family, kind)
            for word in getattr(sieve_notes, name):
                key = "%s_%s_%s" % (prefix, kind, word)
                for lang in ("ja", "en"):
                    named = sieve_tray_i18n.tr(lang, key)
                    if not named or named == word:
                        missing.append((family, kind, word, lang))
    return missing


def test_dg_t10_every_published_word_carries_its_name():
    missing = _missing_word_names()
    assert missing == [], missing
    # the packet and the block families ride the same diagram table
    for word in sieve_notes.PACKET_ERROR_WORDS:
        for lang in ("ja", "en"):
            named = sieve_tray_i18n.tr(lang, "diagram_error_" + word)
            assert named and named != word, (lang, word)
    for word in sieve_notes.BLOCK_ERROR_WORDS:
        for lang in ("ja", "en"):
            named = sieve_tray_i18n.tr(lang, "diagram_error_" + word)
            assert named and named != word, (lang, word)
    for word in sieve_notes.PACKET_NOTICE_WORDS:
        for lang in ("ja", "en"):
            named = sieve_tray_i18n.tr(lang, "diagram_notice_" + word)
            assert named and named != word, (lang, word)
    for word in sieve_notes.BLOCK_NOTICE_WORDS:
        for lang in ("ja", "en"):
            named = sieve_tray_i18n.tr(lang, "diagram_notice_" + word)
            assert named and named != word, (lang, word)
    # the shared words keep the names they already rode
    for lang in ("ja", "en"):
        assert sieve_tray_i18n.tr(lang, "diagram_error_too_large")
        assert sieve_tray_i18n.tr(lang, "diagram_notice_unsupported_syntax")


# ---------------------------------------------------------------------------
# the insert bodies


def _view_box(svg):
    import re
    match = re.search(r'viewBox="([^"]+)"', svg)
    return match.group(1)


@pytest.mark.parametrize("lang,key", (("ja", "packet"), ("en", "packet"),
                                      ("ja", "block"), ("en", "block")))
def test_dg_t11_the_new_fences_join_the_menu_clean(lang, key):
    body = DIAGRAM_INSERT_BODIES[key][lang]
    assert body.startswith("```mermaid\n") and body.endswith("```")
    code = body[len("```mermaid\n"):-len("```")]
    result = sieve_notes.render_mermaid(code)
    assert result["errors"] == [], (lang, key, result["errors"])
    assert result["notices"] == [], (lang, key)
    boxes = {("packet", "ja"): "0.0 0.0 572.0 120.0",
             ("packet", "en"): "0.0 0.0 572.0 120.0",
             ("block", "ja"): "0.0 0.0 244.0 136.0",
             ("block", "en"): "0.0 0.0 328.0 136.0"}
    assert _view_box(result["svg"]) == boxes[(key, lang)], (lang, key)


def test_dg_t12_the_menu_names_ride_both_languages():
    for lang, packet, block in (
            ("ja", "パケット図", "ブロック図"),
            ("en", "Packet diagram", "Block diagram")):
        assert sieve_tray_i18n.tr(
            lang, "editor_menu_insert_packet") == packet
        assert sieve_tray_i18n.tr(
            lang, "editor_menu_insert_block") == block


def test_dg_t13_the_body_order_keeps_the_xy_last_before_the_two():
    keys = list(DIAGRAM_INSERT_BODIES)
    assert keys[-3:] == ["treemap", "ishikawa", "treeview"]
    assert keys[-4] == "radar"
    assert keys[-7:-4] == ["sankey", "xychart", "packet", "block"][-3:]
    assert keys[-8] == "sankey"
    assert len(keys) == 20


# ---------------------------------------------------------------------------
# the diagram tab (the offscreen page)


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


def test_dg_t20_the_diagram_tab_answers_the_engine_bytes(f_data):
    """The 図 tab: the shown text is the engine's own answer byte for
    byte, the counts line carries the engine's values, and the two
    kinds switch."""
    db, _td = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="dg-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        assert page.tabs.tabText(4) in ("図",
                                            "Diagram")
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        assert combo.count() == 2  # app and lib, no empty choice
        combo.setCurrentIndex(combo.findData("app"))
        spin = page._diagram_limit_spin
        assert (spin.minimum(), spin.maximum()) == (1, 100)
        assert spin.value() == 40
        page._diagram_show_btn.click()
        want = sieve_recall.render_diagram_text(
            db, **memory_model.diagram_args("app", "flow"))["text"]
        assert page._diagram_view.toPlainText() == want
        counts = page._diagram_counts_label.text()
        assert "4" in counts and "1" in counts and "2" in counts
        assert page._status.text() == ""
        page._diagram_kind_combo.setCurrentIndex(
            page._diagram_kind_combo.findData("timeline"))
        page._diagram_show_btn.click()
        want = sieve_recall.render_diagram_text(
            db, **memory_model.diagram_args("app", "timeline"))["text"]
        assert page._diagram_view.toPlainText() == want
    finally:
        win.close()


def test_dg_t21_the_diagram_tab_rides_the_filters_and_the_cut(f_data):
    """The confirmed-only box and the cap ride the engine call; a cut
    names its own notice."""
    db, _td = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="dg-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("app"))
        page._diagram_confirmed_cb.setChecked(True)
        page._diagram_show_btn.click()
        want = sieve_recall.render_diagram_text(
            db, **memory_model.diagram_args(
                "app", "flow", confirmed_only=True))["text"]
        assert page._diagram_view.toPlainText() == want
        page._diagram_confirmed_cb.setChecked(False)
        page._diagram_limit_spin.setValue(2)
        page._diagram_show_btn.click()
        want = sieve_recall.render_diagram_text(
            db, **memory_model.diagram_args("app", "flow",
                                            limit=2))["text"]
        assert page._diagram_view.toPlainText() == want
        assert page._status.text() == page._("memory_diagram_truncated")
    finally:
        win.close()


def test_dg_t22_the_diagram_tab_names_the_missing_project(tmp_path):
    """A project whose filtered records are empty names the engine's
    own word through the screen, and the database bytes stay where
    they were (the engine's own refusal rides the pure call beside the
    screen's naming)."""
    db = str(tmp_path / "only-proposed.db")
    sieve_recall.remember_decision(
        db, "solo", "goal", "提案のみ", "理由", actor="ai",
        source_client="test", now="2026-12-03T09:00:00Z")
    win, app, gui = _make_window(tmp_path)
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("solo"))
        page._diagram_confirmed_cb.setChecked(True)
        before = Path(db).read_bytes()
        with pytest.raises(sieve_recall.RecallError) as caught:
            sieve_recall.render_diagram_text(
                db, **memory_model.diagram_args("nosuch", "flow"))
        assert caught.value.word == "not_found"
        named = page._error_name("not_found")
        assert named and named != "not_found"
        page._diagram_show_btn.click()
        assert page._status.text() == named
        assert page._diagram_view.toPlainText() == ""
        assert Path(db).read_bytes() == before
    finally:
        win.close()


def test_dg_t23_the_draw_rides_the_preview_part(f_data):
    """「描いて見る」 renders the same text through the note figures'
    own preview part (the pane's records carry the drawn figure), the
    words riding the diagram table beside the cut's notice."""
    db, _td = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="dg-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("app"))
        page._diagram_show_btn.click()
        page._diagram_draw_btn.click()
        drawn = page._diagram_preview.diagram_svg(1)
        assert drawn.startswith("<svg")
        engine = sieve_notes.render_mermaid(
            page._diagram_view.toPlainText())
        assert sieve_notes.render_mermaid(
            page._diagram_view.toPlainText())["svg"] is not None
        assert page._diagram_stack.currentIndex() == 1
        assert page._status.text() == ""
        # a cut names the cut beside the render's own words
        page._diagram_limit_spin.setValue(2)
        page._diagram_show_btn.click()
        page._diagram_draw_btn.click()
        assert page._("memory_diagram_truncated") \
            in page._status.text()
        # the engine's own words name through the diagram table
        from sieve_tray_diagrams import error_name, notice_name
        for word in sieve_notes.PACKET_ERROR_WORDS:
            if word in ("too_large",):
                continue
            assert error_name("ja", word) != word, word
        assert notice_name("ja", "label_wide") != "label_wide"
    finally:
        win.close()


def test_dg_t24_the_diagram_text_copies_and_saves_the_fence(f_data):
    """The copy rides the clipboard; the save wraps the text in the
    mermaid fence into one new .md and never overwrites."""
    db, _td = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="dg-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("app"))
        page._diagram_show_btn.click()
        text = page._diagram_view.toPlainText()
        from PySide6.QtGui import QGuiApplication
        page._diagram_copy_btn.click()
        assert QGuiApplication.clipboard().text() == text
        out_dir = Path(tempfile.mkdtemp(prefix="dg-save-"))
        target = out_dir / "app.md"
        gui.QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(target), ""))
        page.save_diagram()
        assert target.read_bytes() == \
            ("```mermaid\n" + text + "```" + "\n").encode("utf-8")
        assert page._status.text() == page._(
            "memory_diagram_saved", path=str(target))
        # the same target refuses (an existing file is never
        # overwritten)
        page.save_diagram()
        assert page._status.text() == page._("memory_diagram_exists")
        assert target.read_bytes() == \
            ("```mermaid\n" + text + "```" + "\n").encode("utf-8")
        # the saved fence draws clean (the engine reads the file back)
        saved = target.read_text(encoding="utf-8")
        body = saved[len("```mermaid\n"):-len("```\n")]
        assert sieve_notes.render_mermaid(body)["errors"] == []
    finally:
        win.close()


def test_dg_t25_the_memory_stays_read_only_and_the_bodies_stay_out(
        f_data):
    """The diagram tab writes nothing anywhere: the database bytes
    stay, the history database carries no record body, and the status
    line carries no record body either."""
    db, _td = f_data
    win, app, gui = _make_window(tempfile.mkdtemp(prefix="dg-win-"))
    try:
        page = win.memory_page
        _set_memory_db(win, db)
        page.showEvent(_show_event())
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        combo = page._diagram_entity_combo
        combo.setCurrentIndex(combo.findData("app"))
        page._diagram_show_btn.click()
        page._diagram_draw_btn.click()
        page._diagram_copy_btn.click()
        before = Path(db).read_bytes()
        page._diagram_show_btn.click()
        assert Path(db).read_bytes() == before
        text = page._diagram_view.toPlainText()
        status = page._status.text()
        counts = page._diagram_counts_label.text()
        for body in ("目的を決めた", "古い方針", "新しい方針", "注意"):
            assert body not in status, body
            assert body not in counts, body
        history = win.storage.db_path
        if Path(history).exists():
            history_bytes = Path(history).read_bytes()
            for body in ("目的を決めた", "新しい方針"):
                assert body.encode("utf-8") not in history_bytes, body
        assert text  # the text itself rides its own view only
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the installed wheel (the published engines beside it)


@pytest.fixture(scope="module")
def dg_wheel_path(tmp_path_factory):
    """The tray wheel of this tree."""
    work = tmp_path_factory.mktemp("dgwheel")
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
def dg_wheel_venv(tmp_path_factory, dg_wheel_path):
    """A fresh venv with the published engines and the built wheel
    (the wheels the user meets first)."""
    vd = tmp_path_factory.mktemp("dgvenv")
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
         "--no-index", str(dg_wheel_path)],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    if proc.returncode != 0:
        pytest.skip("the built wheel did not install")
    return py


DG_WHEEL_PROBE = r'''
import json, tempfile
from pathlib import Path
import sieve_notes
import sieve_recall
import sieve_tray
import sieve_tray_editor as ed
import sieve_tray_i18n as i18n
import sieve_tray_memory as mm

out = {"version": sieve_tray.__version__}
assert sieve_tray.__version__ == "2.58.0"

# the two fences ride the menu with their measured bodies (the
# radar joins last in 2.57.0)
assert list(ed.DIAGRAM_INSERT_BODIES)[-4] == "radar"
assert list(ed.DIAGRAM_INSERT_BODIES)[-3:] == ["treemap", "ishikawa",
                                               "treeview"]
assert list(ed.DIAGRAM_INSERT_BODIES)[-7:-3] == ["xychart", "packet",
                                                 "block", "radar"]
boxes = {("packet", "ja"): "0.0 0.0 572.0 120.0",
         ("packet", "en"): "0.0 0.0 572.0 120.0",
         ("block", "ja"): "0.0 0.0 244.0 136.0",
         ("block", "en"): "0.0 0.0 328.0 136.0"}
import re
for lang in ("ja", "en"):
    for key in ("packet", "block"):
        body = ed.diagram_insert_body(key, lang)
        code = body[len("```mermaid\n"):-len("```")]
        answer = sieve_notes.render_mermaid(code)
        assert answer["errors"] == [] and answer["notices"] == []
        viewBox = re.search(r'viewBox="([^"]+)"',
                            answer["svg"]).group(1)
        assert viewBox == boxes[(key, lang)], (lang, key)

# the new families carry their names in both languages
for words, kind in ((sieve_notes.PACKET_ERROR_WORDS, "error"),
                    (sieve_notes.PACKET_NOTICE_WORDS, "notice"),
                    (sieve_notes.BLOCK_ERROR_WORDS, "error"),
                    (sieve_notes.BLOCK_NOTICE_WORDS, "notice")):
    for word in words:
        key = "diagram_%s_%s" % (kind, word)
        for lang in ("ja", "en"):
            name = i18n.tr(lang, key)
            assert name and name != key and name != word, (lang, key)

# the diagram tab's pure layer answers the design values on the
# request's own database, through the installed wheel
with tempfile.TemporaryDirectory() as td:
    db = str(Path(td) / "memory.db")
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
        db, "app", "m1", "状態", "次", actor="human",
        source_client="test", decision_ids=[3],
        now="2026-12-06T09:00:00Z")
    sieve_recall.remember_decision(
        db, "lib", "learning", "別の記録", "理由5", actor="human",
        source_client="test", now="2026-12-05T12:00:00Z")
    result = sieve_recall.render_diagram_text(
        db, **mm.diagram_args("app", "flow"))
    out["flow_text"] = result["text"]
    out["flow_summary"] = mm.diagram_summary(result)
    result = sieve_recall.render_diagram_text(
        db, **mm.diagram_args("app", "timeline"))
    out["timeline_dates"] = result["dates"]
    out["timeline_summary"] = mm.diagram_summary(result)
print(json.dumps(out, ensure_ascii=False))
'''


def test_dg_t26_the_wheel_carries_the_module_and_the_floors(
        dg_wheel_path):
    with zipfile.ZipFile(dg_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_memory.py" in names
    assert "sieve_tray_gui.py" in names
    assert "sieve_tray_editor.py" in names
    meta_name = [n for n in names if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(dg_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "Requires-Dist: sieve-notes>=0.52.0" in meta
    assert "Requires-Dist: sieve-recall<1,>=0.9.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


def test_dg_t27_the_installed_wheel_answers_the_values(dg_wheel_venv):
    """The installed tray (``python -I``) answers the measured values
    with the published engines beside it; the probe speaks UTF-8
    through the command line (``-X utf8``)."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [str(dg_wheel_venv), "-I", "-X", "utf8", "-c", DG_WHEEL_PROBE],
        capture_output=True, encoding="utf-8", errors="replace", env=env)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    data = json.loads(proc.stdout.strip())
    assert data["version"] == "2.58.0"
    assert data["flow_text"].startswith("flowchart TD\n")
    # the JSON ride turns the tuples into lists
    assert data["flow_summary"] == [
        ["memory_diagram_decisions", 4],
        ["memory_diagram_checkpoints", 1],
        ["memory_diagram_edges", 2],
        ["memory_diagram_truncated", False],
    ]
    assert data["timeline_dates"] == 3
    assert data["timeline_summary"][2] == ["memory_diagram_dates", 3]


if __name__ == "__main__":
    pytest.main([__file__])


def test_dg_t28_the_insert_actions_ride_the_menu(tmp_path):
    """The editor's 挿入 menu carries the packet and the block actions
    (the menu names in both languages, wired to the shared one-undo
    insert; the fence lands in the open note)."""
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
        assert page._act_insert_packet.text() == "パケット図"
        assert page._act_insert_block.text() == "ブロック図"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_packet") == "Packet diagram"
        assert sieve_tray_i18n.tr(
            "en", "editor_menu_insert_block") == "Block diagram"
        # an open note carries the fences (the shared one-undo
        # insert; the note lives inside the picked vault)
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "n.md").write_bytes("# n\n\n".encode("utf-8"))
        page._set_vault(vault)
        page.open_note_relpath("n.md")
        editor_widget = page._current_editor()
        assert editor_widget is not None
        cursor = editor_widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        editor_widget.setTextCursor(cursor)
        head = "# n\n\n"
        page._act_insert_packet.trigger()
        assert editor_widget.toPlainText() == (
            head + sieve_tray_editor.diagram_insert_body("packet", "ja"))
        page._act_insert_block.trigger()
        body = editor_widget.toPlainText()
        assert body == (head
                        + sieve_tray_editor.diagram_insert_body(
                            "packet", "ja")
                        + sieve_tray_editor.diagram_insert_body(
                            "block", "ja"))
        assert "packet-beta" in body and "block-beta" in body
        # the undo takes one fence back out in one step
        editor_widget.undo()
        assert editor_widget.toPlainText() == (
            head + sieve_tray_editor.diagram_insert_body("packet", "ja"))
    finally:
        win.close()
