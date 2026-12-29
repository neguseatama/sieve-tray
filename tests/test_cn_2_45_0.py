"""The 2.45.0 new diagram words, the insert fences and the canvas.

The tests ride the installed engine's own values: the four diagram
families' closed words carry their names in both languages (the screen
falls behind the engine's next word - the completeness test answers
the raw key), the three new insert fences render clean on the engine
(the bodies' bytes pinned in both languages), the canvas lanes answer
the measured listing row, the SVG size and the notices on the sample
vault, and the preview draws a note's `![[x.canvas]]` embed the way
the engine's own `--diagrams` treatment draws it.  The screen tests
ride the same offscreen way the 2.42.0 diagram tests carry, and the
wheel answers the values in a fresh folder against the pinned engine
0.35.0.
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

import sieve_tray_canvases as canvases_model  # noqa: E402
import sieve_tray_diagrams as diagrams_model  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

# the sample vault the request's design values ride: the canvas with
# two file nodes (one answer, one missing), the answer's note and the
# note that embeds the canvas
CANVAS_JSON = json.dumps({
    "nodes": [
        {"id": "n1", "type": "text", "x": 0, "y": 0, "width": 260,
         "height": 120, "text": "題"},
        {"id": "n2", "type": "file", "x": 300, "y": 0, "width": 260,
         "height": 120, "file": "a.md"},
        {"id": "n3", "type": "file", "x": 300, "y": 140, "width": 260,
         "height": 120, "file": "b.md"},
    ],
    "edges": [
        {"id": "e1", "fromNode": "n1", "toNode": "n2",
         "fromSide": "right", "toSide": "left"},
    ],
}, ensure_ascii=False, indent=2)


def _canvas_vault(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "c.canvas").write_text(CANVAS_JSON, encoding="utf-8")
    (root / "a.md").write_text("# A\n\n本文 A\n", encoding="utf-8")
    (root / "host.md").write_text("# Host\n\n![[c.canvas]]\n",
                                  encoding="utf-8")
    return root


# ---------------------------------------------------------------------------
# the words' names: the engine's four families carry a name each, in
# both languages (a word the engine adds answers its own key - the
# test falls with the vocabulary)
# ---------------------------------------------------------------------------

def test_cn_t01_every_engine_word_carries_its_name():
    tuples = (sieve_notes.SEQUENCE_ERROR_WORDS,
              sieve_notes.MINDMAP_ERROR_WORDS,
              sieve_notes.TIMELINE_ERROR_WORDS,
              sieve_notes.CANVAS_ERROR_WORDS)
    for words in tuples:
        for word in words:
            for lang in ("ja", "en"):
                name = tr(lang, "diagram_error_" + word)
                assert name and name != "diagram_error_" + word, \
                    (word, lang)
    for words in (sieve_notes.SEQUENCE_NOTICE_WORDS,
                  sieve_notes.MINDMAP_NOTICE_WORDS,
                  sieve_notes.TIMELINE_NOTICE_WORDS,
                  sieve_notes.CANVAS_NOTICE_WORDS):
        for kind in words:
            for lang in ("ja", "en"):
                name = tr(lang, "diagram_notice_" + kind)
                assert name and name != "diagram_notice_" + kind, \
                    (kind, lang)
    # the names ride the same table the preview's quiet rows read
    assert diagrams_model.error_name(
        "ja", "bad_json") == "キャンバスのファイルが読めません"
    assert diagrams_model.notice_name(
        "ja", "file_missing") == "ノードが指すファイルがフォルダにありません"
    assert diagrams_model.error_name(
        "en", "bad_participant") == \
        "A participant line's spelling is not right"
    assert diagrams_model.notice_name(
        "en", "unsupported_arrow") == \
        "The arrows outside the four draw as solid arrows with the head"
    # ja and en carry the same key set (the flat-dict layer's invariant)
    from sieve_tray_i18n import STRINGS
    assert set(STRINGS["en"]) == set(STRINGS["ja"])


# ---------------------------------------------------------------------------
# the insert fences: the bodies, the languages, the cleanliness
# ---------------------------------------------------------------------------

def test_cn_t02_the_insert_bodies():
    assert editor.diagram_insert_body("sequence", "ja") == (
        "```mermaid\nsequenceDiagram\n  A->>B: こんにちは\n"
        "  B-->>A: どうも\n```")
    assert editor.diagram_insert_body("sequence", "en") == (
        "```mermaid\nsequenceDiagram\n  A->>B: Hello\n"
        "  B-->>A: Hi there\n```")
    assert editor.diagram_insert_body("mindmap", "ja") == (
        "```mermaid\nmindmap\nroot[題]\n  子1\n  子2\n```")
    assert editor.diagram_insert_body("mindmap", "en") == (
        "```mermaid\nmindmap\nroot[Topic]\n  One\n  Two\n```")
    assert editor.diagram_insert_body("timeline", "ja") == (
        "```mermaid\ntimeline\n  title 年表\n  2020 : 事A\n"
        "  2021 : 事B\n```")
    assert editor.diagram_insert_body("timeline", "en") == (
        "```mermaid\ntimeline\n  title Timeline\n  2020 : One\n"
        "  2021 : Two\n```")
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "ja")
    # the bodies draw clean (the engine's own verdict, both languages)
    for key, lang in (("sequence", "ja"), ("sequence", "en"),
                      ("mindmap", "ja"), ("mindmap", "en"),
                      ("timeline", "ja"), ("timeline", "en")):
        fenced = editor.diagram_insert_body(key, lang) \
            .split("\n", 1)[1].rsplit("\n```", 1)[0]
        result = sieve_notes.render_mermaid(fenced, lang)
        assert result["errors"] == [] and result["notices"] == [], \
            (key, lang)


# ---------------------------------------------------------------------------
# the canvas lanes: the listing, the statuses, the detail, the embeds
# ---------------------------------------------------------------------------

def test_cn_t03_the_listing_answers_the_measured_row(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    result = canvases_model.canvas_listing(vault)
    assert result["error"] is None
    assert result["totals"] == {"canvases": 1}
    assert result["rows"] == [{"path": "c.canvas", "nodes": 3,
                               "edges": 1, "files": 2, "missing": 1,
                               "status": "ok"}]
    # a canvas the engine refuses names its own word in the status
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "x.canvas").write_text("{", encoding="utf-8")
    result = canvases_model.canvas_listing(broken)
    assert result["rows"] == [{"path": "x.canvas", "nodes": 0,
                               "edges": 0, "files": 0, "missing": 0,
                               "status": "bad_json"}]
    # a folder that is not a vault answers the engine's own word
    result = canvases_model.canvas_listing(tmp_path / "nope")
    assert result["rows"] == [] and result["error"] == "input_not_found"


def test_cn_t04_the_status_words_name_the_engine_s_own_tables():
    # the error words ride the diagram words' table (誤りは名前で)
    assert canvases_model.canvas_status_key("bad_json") == \
        "diagram_error_bad_json"
    assert canvases_model.canvas_status_key("no_nodes") == \
        "diagram_error_no_nodes"
    # a read reason rides the skipped-file words' table
    assert canvases_model.canvas_status_key("unsupported_encoding") == \
        "notes_skip_unsupported_encoding"
    # ok and any word outside the two tables keep the engine's spelling
    assert canvases_model.canvas_status_key("ok") is None
    assert canvases_model.canvas_status_key("elseword") is None


def test_cn_t05_the_detail_answers_the_measured_values(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    detail = canvases_model.canvas_detail(vault, "c.canvas", lang="ja")
    assert detail["error"] is None
    assert (detail["width"], detail["height"]) == (576.0, 276.0)
    assert detail["errors"] == []
    assert detail["notices"] == [{"kind": "file_missing", "id": "n3",
                                  "file": "b.md"}]
    assert detail["svg"] is not None and "currentColor" in detail["svg"]
    # the rows name the word and carry the engine's own node piece
    assert canvases_model.canvas_detail_rows(detail, "ja") == [
        ("ノードが指すファイルがフォルダにありません", "node n3")]
    assert canvases_model.canvas_detail_rows(detail, "en") == [
        ("The file a node names is not in the folder", "node n3")]
    # a refused canvas draws no svg and the name still shows
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "x.canvas").write_text("{", encoding="utf-8")
    detail = canvases_model.canvas_detail(broken, "x.canvas")
    assert detail["error"] is None and detail["svg"] is None
    assert canvases_model.canvas_detail_rows(detail, "ja") == [
        ("キャンバスのファイルが読めません", "")]
    # a read the engine refuses names the engine's own word
    detail = canvases_model.canvas_detail(vault, "nope.canvas")
    assert detail["error"] == "input_not_found" and detail["svg"] is None


def test_cn_t06_the_embed_resolution_rides_the_index(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    index = sieve_notes.build_vault_index(str(vault))
    # the name-only form resolves
    assert canvases_model.resolve_canvas_rel("c.canvas", index) == \
        "c.canvas"
    # the alias and the fragment drop (the engine's own classify)
    assert canvases_model.resolve_canvas_rel("c.canvas|100", index) == \
        "c.canvas"
    assert canvases_model.resolve_canvas_rel("c.canvas#page", index) == \
        "c.canvas"
    # a name outside the vault, a non-canvas and a non-canvas suffix
    # keep the embed's file-name form
    assert canvases_model.resolve_canvas_rel("nope.canvas", index) is None
    assert canvases_model.resolve_canvas_rel("a.md", index) is None
    assert canvases_model.resolve_canvas_rel("c", index) is None
    # two same-named canvases keep the form (the engine's own verdict)
    twice = tmp_path / "twice"
    (twice / "one").mkdir(parents=True)
    (twice / "two").mkdir(parents=True)
    for folder in ("one", "two"):
        (twice / folder / "c.canvas").write_text(
            '{"nodes":[],"edges":[]}', encoding="utf-8")
    index = sieve_notes.build_vault_index(str(twice))
    assert canvases_model.resolve_canvas_rel("c.canvas", index) is None


def test_cn_t07_the_embed_figures_answer_the_measured_values(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    index = sieve_notes.build_vault_index(str(vault))
    figures = canvases_model.canvas_embed_figures(
        vault, index, ["c.canvas", "nope.canvas"], lang="ja", scale=1.0)
    assert list(figures) == ["c.canvas"]
    figure = figures["c.canvas"]
    assert (figure["width"], figure["height"]) == (576, 276)
    assert figure["alt"] == "キャンバス"
    assert figure["caption"] == "見つからないファイル 1 件"
    # the svg's own currentColor leaves (the color pass rode)
    assert "currentColor" not in figure["svg"]
    # a refused canvas keeps the embed's file-name form (the engine's
    # own --diagrams treatment)
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "x.canvas").write_text("{", encoding="utf-8")
    index = sieve_notes.build_vault_index(str(broken))
    assert canvases_model.canvas_embed_figures(
        broken, index, ["x.canvas"], lang="ja") == {}


def test_cn_t08_the_solo_embed_draws_and_the_mixed_keeps_the_form(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    index = sieve_notes.build_vault_index(str(vault))
    text = ("# Host\n\n```mermaid\nflowchart LR\n  A --> B\n```\n\n"
            "![[c.canvas]]\n\n前 ![[c.canvas]] 後\n")
    figures = canvases_model.canvas_embed_figures(
        vault, index, editor.embed_names(text), lang="ja")
    out = editor.render_preview(text, [], lang="ja", scale=1.0,
                                canvas_figures=figures)
    # the fence figure and the embed figure number in document order
    assert [(r["start"], r["name"], r["width"]) for r in out["diagrams"]] \
        == [(3, "preview-diagram-1", 168), (0, "preview-diagram-2", 576)]
    assert list(out["images"]) == ["preview-diagram-1",
                                   "preview-diagram-2"]
    assert '<img src="preview-diagram-2" width="576" height="276"' \
        in out["html"]
    assert "見つからないファイル 1 件" in out["html"]
    # the embed inside a longer paragraph keeps the file-name form
    assert '<span class="preview-embed">c.canvas</span>' in out["html"]
    # the same arguments produce the same bytes
    again = editor.render_preview(text, [], lang="ja", scale=1.0,
                                  canvas_figures=figures)
    assert again == out
    # the figures' lane stays out when the caller hands none (the
    # embeds keep the form, the fence figure stays)
    plain = editor.render_preview(text, [], lang="ja", scale=1.0)
    assert "preview-diagram-2" not in plain["html"]
    assert '<span class="preview-embed">c.canvas</span>' in plain["html"]
    assert len(plain["diagrams"]) == 1


def test_cn_t09_the_embed_names_read_off_the_buffer():
    text = ("![[c.canvas]]\n\n```mermaid\nflowchart LR\n  ![[x]]\n```\n\n"
            "前 ![[d.canvas|100]] 後\n![[c.canvas]]\n")
    # the names ride in document order, deduplicated - the superset the
    # figures pre-render from (the fence's ![[x]] never swaps: the
    # solo-paragraph rule keeps it out, the code form stays)
    assert editor.embed_names(text) == ["c.canvas", "x", "d.canvas|100"]


def test_cn_t10_the_insert_choices_carry_the_canvas_paths_only(tmp_path):
    vault = _canvas_vault(tmp_path / "vault")
    index = sieve_notes.build_vault_index(str(vault))
    assert canvases_model.canvas_insert_choices(index) == ("c.canvas",)
    # a vault without canvases answers none (the picker names it)
    empty = tmp_path / "empty"
    empty.mkdir()
    index = sieve_notes.build_vault_index(str(empty))
    assert canvases_model.canvas_insert_choices(index) == ()


# ---------------------------------------------------------------------------
# the screen: the canvas tab and the insert menu
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="ja"):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                          lang=lang)


def test_cn_t11_the_canvas_tab_answers_the_measured_values(tmp_path):
    pytest.importorskip("PySide6")
    _require_qt()
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    import sieve_tray_gui as gui
    win = _window(tmp_path, lang="ja")
    app = QApplication.instance()
    out = {}

    def check():
        try:
            page = win.notes_page
            # the canvas tab stays, by its own title (2.50.0: the
            # calendar tab joins after it, so the last tab is no
            # longer this one)
            tabs = page.notes_tabs
            titles = [tabs.tabText(i) for i in range(tabs.count())]
            out["tab"] = "キャンバス" if "キャンバス" in titles \
                else None
            table = page.notes_canvas_table
            out["columns"] = table.columnCount()
            out["row"] = [table.item(0, c).text()
                          for c in range(table.columnCount())]
            out["totals"] = page.notes_canvas_status.text()
            out["detail_item"] = page.notes_canvas_detail_label.text()
            out["detail_is_svg"] = \
                page.notes_canvas_stack.currentWidget() \
                is page.notes_canvas_svg
        finally:
            win.close()
        app.quit()

    win.show()
    page = win.notes_page
    page.notes_input_edit.setText(str(_canvas_vault(tmp_path / "vault")))
    page.run_canvases()
    # the listing lands, then the row's own preview (the double-click)
    def after_listing():
        table = page.notes_canvas_table
        page._on_canvas_open(table.item(0, 0))
        QTimer.singleShot(500, check)
    QTimer.singleShot(500, after_listing)
    QTimer.singleShot(15000, app.quit)
    app.exec()
    assert out["tab"] == "キャンバス"
    assert out["columns"] == 6
    assert out["row"] == ["c.canvas", "3", "1", "2", "1", "ok"]
    assert out["totals"] == "1 件のキャンバス"
    assert out["detail_item"] == \
        "ノードが指すファイルがフォルダにありません（node n3）"
    assert out["detail_is_svg"] is True


def test_cn_t12_the_insert_menu_places_the_fences_in_one_undo(tmp_path):
    pytest.importorskip("PySide6")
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
        page._act_insert_sequence.trigger()
        assert widget.toPlainText() == (
            "前\n```mermaid\nsequenceDiagram\n  A->>B: こんにちは\n"
            "  B-->>A: どうも\n```")
        widget.undo()
        assert widget.toPlainText() == "前\n"
        widget.undo()
        page._act_insert_mindmap.trigger()
        assert "mindmap" in widget.toPlainText()
        widget.undo()
        page._act_insert_timeline.trigger()
        assert "timeline" in widget.toPlainText()
        widget.undo()
        assert widget.toPlainText() == "前\n"
        # the embed picker's guards keep the buffer clean
        page._index = None
        page._insert_canvas_embed()
        assert page.status_label.text() != ""
        assert widget.toPlainText() == "前\n"
        empty = tmp_path / "empty"
        empty.mkdir()
        page._vault = str(empty)
        page._index = sieve_notes.build_vault_index(str(empty))
        page._insert_canvas_embed()
        assert page.status_label.text() != ""
        assert widget.toPlainText() == "前\n"
        # the real pick inserts the embed form in one undo step (the
        # picker rides the pure choices, the dialog stays out of the
        # pure layer)
        page._vault = str(tmp_path / "vault")
        page._index = sieve_notes.build_vault_index(page._vault)
        rel = canvases_model.canvas_insert_choices(page._index)[0]
        cursor = widget.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        widget.setTextCursor(cursor)
        cursor.beginEditBlock()
        cursor.insertText("![[%s]]" % rel)
        cursor.endEditBlock()
        assert widget.toPlainText() == (
            "前\n![[c.canvas]]")
        widget.undo()
        assert widget.toPlainText() == "前\n"
    finally:
        page.shutdown_thread()
        win.close()


def test_cn_t13_the_worker_lane_draws_the_embed_figure(tmp_path):
    """The preview worker's own lane: the vault and the index ride the
    constructor, the run carries the canvas figure through the same
    payload the pane reads (a worker without the vault keeps the
    embeds' file-name form)."""
    pytest.importorskip("PySide6")
    _require_qt()
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    import sieve_tray_gui as gui
    vault = _canvas_vault(tmp_path / "vault")
    index = sieve_notes.build_vault_index(str(vault))
    text = ("# Host\n\n```mermaid\nflowchart LR\n  A --> B\n```\n\n"
            "![[c.canvas]]\n")
    worker = gui.PreviewWorker("host.md", text, [], lang="ja",
                               scale=1.0, vault=str(vault), index=index)
    result = {}
    worker.finished.connect(
        lambda payload: result.update(out=payload[2]))
    worker.run()
    out = result["out"]
    assert [r["name"] for r in out["diagrams"]] == \
        ["preview-diagram-1", "preview-diagram-2"]
    assert out["images"]["preview-diagram-2"].startswith("<svg")
    assert "currentColor" not in out["images"]["preview-diagram-2"]
    assert '<img src="preview-diagram-2" width="576" height="276"' \
        in out["html"]
    # the same lane without the vault keeps the file-name form
    worker = gui.PreviewWorker("host.md", text, [], lang="ja",
                               scale=1.0)
    result = {}
    worker.finished.connect(
        lambda payload: result.update(out=payload[2]))
    worker.run()
    plain = result["out"]
    assert len(plain["diagrams"]) == 1
    assert '<span class="preview-embed">c.canvas</span>' \
        in plain["html"]


# ---------------------------------------------------------------------------
# the wheel: the module, the floor, the installed answers
# ---------------------------------------------------------------------------

_CN_WHEEL_SCRIPT = r"""
import json, sys
sys.path.insert(0, ".")
import sieve_notes
import sieve_tray_canvases as cm
import sieve_tray_editor as editor
out = {}
out["notes_version"] = sieve_notes.__version__
out["inserts"] = {k: editor.diagram_insert_body(k, "ja")
                  for k in ("sequence", "mindmap", "timeline")}
out["sequence_en_insert"] = editor.diagram_insert_body("sequence", "en")
# the listing, the detail and the figure ride the sample vault
import json as _json
from pathlib import Path
root = Path("vault"); root.mkdir()
(root / "c.canvas").write_text(_json.dumps({
    "nodes": [
        {"id": "n1", "type": "text", "x": 0, "y": 0, "width": 260,
         "height": 120, "text": "題"},
        {"id": "n2", "type": "file", "x": 300, "y": 0, "width": 260,
         "height": 120, "file": "a.md"},
        {"id": "n3", "type": "file", "x": 300, "y": 140, "width": 260,
         "height": 120, "file": "b.md"}],
    "edges": [{"id": "e1", "fromNode": "n1", "toNode": "n2",
               "fromSide": "right", "toSide": "left"}]}, ensure_ascii=False),
    encoding="utf-8")
(root / "a.md").write_text("# A\n", encoding="utf-8")
listing = cm.canvas_listing(root)
out["row"] = listing["rows"][0]
detail = cm.canvas_detail(root, "c.canvas", lang="ja")
out["size"] = [detail["width"], detail["height"]]
out["notices"] = [n["kind"] for n in detail["notices"]]
out["rows"] = cm.canvas_detail_rows(detail, "ja")
index = sieve_notes.build_vault_index(str(root))
figures = cm.canvas_embed_figures(root, index, ["c.canvas"], lang="ja")
out["figure"] = {k: figures["c.canvas"][k] for k in
                 ("width", "height", "alt", "caption")}
out["figure_has_color_word"] = "currentColor" in figures["c.canvas"]["svg"]
out = _json.dumps(out, ensure_ascii=False)
print(out)
"""


@pytest.fixture(scope="module")
def cn_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("cn-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("cn-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_cn_t14_the_wheel_carries_the_module_and_the_floor(cn_wheel_path):
    with zipfile.ZipFile(cn_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_canvases.py" in names
    assert "sieve_tray_editor.py" in names
    # the metadata carries the raised floor
    with zipfile.ZipFile(cn_wheel_path) as z:
        meta = next(n for n in z.namelist()
                    if n.endswith("METADATA"))
        text = z.read(meta).decode("utf-8")
    assert "sieve-notes>=0.45.0" in text


def test_cn_t15_the_installed_wheel_answers_the_values(tmp_path,
        cn_wheel_path):
    venv_dir = tmp_path / "cn-venv"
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
         "--quiet", "sieve-notes==0.35.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(cn_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _CN_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["notes_version"] == "0.35.0"
    assert out["inserts"]["sequence"] == (
        "```mermaid\nsequenceDiagram\n  A->>B: こんにちは\n"
        "  B-->>A: どうも\n```")
    assert out["inserts"]["mindmap"] == (
        "```mermaid\nmindmap\nroot[題]\n  子1\n  子2\n```")
    assert out["inserts"]["timeline"] == (
        "```mermaid\ntimeline\n  title 年表\n  2020 : 事A\n"
        "  2021 : 事B\n```")
    assert "Hello" in out["sequence_en_insert"]
    assert out["row"] == {"path": "c.canvas", "nodes": 3, "edges": 1,
                          "files": 2, "missing": 1, "status": "ok"}
    assert out["size"] == [576.0, 276.0]
    assert out["notices"] == ["file_missing"]
    assert out["rows"] == [
        ["ノードが指すファイルがフォルダにありません", "node n3"]]
    assert out["figure"] == {"width": 576, "height": 276,
                             "alt": "キャンバス",
                             "caption": "見つからないファイル 1 件"}
    assert out["figure_has_color_word"] is False
