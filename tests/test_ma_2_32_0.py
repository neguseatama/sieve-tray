"""The 2.32.0 manual page: the bundled chapters, the pure helpers, the
page's real clicks and the bundling lanes.

The pure layer (sieve_tray_manual) is measured against the request's
design values: the reading order of the small three-chapter fixture,
the closed frontmatter shape (bad_chapter), the per-page lookup and
the word search.  The structural check reads the real chapter files
against the registration table: one chapter per page, valid page
values, resolvable chapter links and the fixed section shape.  The GUI
tests click the real page: the chapter rows, the search field, the
zero-hit notice, the per-page ? button, a real chapter link inside the
offline preview and the English screen's chapters (the 2.35.0 English
manual ships, so the English screen reads the English chapters and
shows no notice; the 2.33.1 fixture lanes keep the fallback's notice).
The bundling
lanes prove the chapters travel: the wheel's package data (plus the
Requires-Dist gate and the installed-wheel smoke) and the frozen
build's --add-data lane.
"""
import json
import os
import subprocess
import sys
import venv
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# the offscreen headless runs carry the Chromium flags the environment
# needs (the offline-viewer suite's own setup): the manual page renders
# its chapters through the same offline viewer
if (os.environ.get("QT_QPA_PLATFORM") == "offscreen"
        and "QTWEBENGINE_CHROMIUM_FLAGS" not in os.environ):
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
        "--no-sandbox --disable-gpu --disable-dev-shm-usage")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QTextCursor  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_offline_viewer import _first_text_point  # noqa: E402
from test_rn_2_12_0 import (_click, _commit_ime, _replace_text,  # noqa: E402
                            _require_qt)

import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_gui as gui  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from sieve_tray_storage import Storage  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

_MANUAL_KEYS = ("manual_tab", "manual_tip", "manual_search_placeholder",
                "manual_search_empty", "manual_lang_notice",
                "manual_jump_tip", "manual_load_failed")

_SECTIONS = ("何ができるか", "使い方", "結果の読み方")


def _write_chapter(directory: Path, name: str, title: str, page: str,
                   summary: str, order: int, body: str) -> None:
    """One closed-shape chapter file for the fixture directories."""
    front = ("---\n"
             "title: %s\n"
             "page: %s\n"
             "summary: %s\n"
             "order: %d\n"
             "---\n") % (title, page, summary, order)
    (directory / name).write_text(front + body, encoding="utf-8")


def _three_chapters(tmp_path: Path) -> Path:
    """The request's small fixture: a = order 2, b = order 1,
    c = order 1, the titles keep b before c."""
    directory = tmp_path / "manual-fixture"
    directory.mkdir()
    _write_chapter(directory, "a.md", "Alpha", "", "the ABC chapter",
                   2, "plain body")
    _write_chapter(directory, "b.md", "Bravo", "x", "bravo chapter",
                   1, "nothing special here")
    _write_chapter(directory, "c.md", "Charlie", "", "charlie chapter",
                   1, "the abc body")
    return directory


def _link_fixture(tmp_path: Path) -> Path:
    """Two chapters whose first body line is a chapter link, so the
    real click inside the preview lands on the link."""
    directory = tmp_path / "manual-links"
    directory.mkdir()
    _write_chapter(directory, "alpha.md", "Alpha", "start", "first",
                   1, "[[beta]] opens the next chapter.\n")
    _write_chapter(directory, "beta.md", "Beta", "gate", "second",
                   2, "the second chapter body\n")
    return directory


def _broken_dir(tmp_path: Path) -> Path:
    """A directory whose one chapter misses two closed keys."""
    directory = tmp_path / "manual-broken"
    directory.mkdir()
    (directory / "a.md").write_text(
        "---\ntitle: x\norder: 1\n---\nbody", encoding="utf-8")
    return directory


def _window(tmp_path: Path, lang="ja"):
    """The real main window with its own temp storage."""
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


def _click_row(app, listing, row: int) -> None:
    """One real mouse click on a list row's visual rect."""
    item = listing.item(row)
    rect = listing.visualItemRect(item)
    QTest.mouseClick(listing.viewport(), Qt.MouseButton.LeftButton,
                     Qt.KeyboardModifier.NoModifier, rect.center())


# ---------------------------------------------------------------------------
# MA-T01..T04: the pure layer against the design values
# ---------------------------------------------------------------------------

def test_ma_t01_load_chapters_orders_and_ties(tmp_path):
    directory = _three_chapters(tmp_path)
    chapters = manual.load_chapters(directory)
    assert [c["chapter_id"] for c in chapters] == ["b", "c", "a"]
    by_id = {c["chapter_id"]: c for c in chapters}
    assert by_id["a"]["order"] == 2 and by_id["b"]["order"] == 1
    assert by_id["b"]["title"] == "Bravo" and by_id["c"]["title"] == "Charlie"
    assert by_id["a"]["page"] == "" and by_id["b"]["page"] == "x"
    assert by_id["a"]["summary"] == "the ABC chapter"
    assert by_id["c"]["body"].startswith("the abc body")
    # the closed key set rides every chapter, nothing more
    assert set(by_id["a"].keys()) == {
        "chapter_id", "title", "page", "summary", "order", "body"}


def test_ma_t02_bad_chapter_shapes_are_one_word(tmp_path):
    directory = tmp_path / "manual-bad"
    directory.mkdir()
    # a missing closed key
    (directory / "missing.md").write_text(
        "---\ntitle: t\npage: \nsummary: s\n---\nbody", encoding="utf-8")
    # a key outside the closed set
    (directory / "unknown.md").write_text(
        "---\ntitle: t\npage: \nsummary: s\norder: 1\nextra: e\n---\nbody",
        encoding="utf-8")
    # an order that is not an integer
    (directory / "notint.md").write_text(
        "---\ntitle: t\npage: \nsummary: s\norder: two\n---\nbody",
        encoding="utf-8")
    # a block that never closes
    (directory / "unclosed.md").write_text(
        "---\ntitle: t\npage: \nsummary: s\norder: 1\nbody", encoding="utf-8")
    # a line without a key
    (directory / "nokey.md").write_text(
        "---\ntitle: t\npage: \nsummary: s\norder: 1\njust text\n---\nbody",
        encoding="utf-8")
    # a key carried twice
    (directory / "twice.md").write_text(
        "---\ntitle: t\ntitle: u\npage: \nsummary: s\norder: 1\n---\nbody",
        encoding="utf-8")
    for name in ("missing.md", "unknown.md", "notint.md", "unclosed.md",
                 "nokey.md", "twice.md"):
        with pytest.raises(ValueError, match="bad_chapter"):
            manual.load_chapters(directory)
        (directory / name).unlink()
    assert manual.load_chapters(directory) == ()


def test_ma_t03_chapter_for_page_and_search_design_values(tmp_path):
    directory = _three_chapters(tmp_path)
    chapters = manual.load_chapters(directory)
    found = manual.chapter_for_page(chapters, "x")
    assert found["chapter_id"] == "b"
    assert manual.chapter_for_page(chapters, "no-such-page") is None
    # 'ABC' matches the summary of a and the body of c, in the given
    # order; b carries no abc anywhere
    hits = manual.search_chapters(chapters, "ABC")
    assert [c["chapter_id"] for c in hits] == ["c", "a"]
    # an empty and a blank-only query answer every chapter
    assert manual.search_chapters(chapters, "") == chapters
    assert manual.search_chapters(chapters, "   ") == chapters


def test_ma_t04_search_matches_title_summary_body(tmp_path):
    directory = tmp_path / "manual-fields"
    directory.mkdir()
    _write_chapter(directory, "t.md", "the Abc title", "", "summary one",
                   1, "body one")
    _write_chapter(directory, "s.md", "title two", "", "the ABC summary",
                   2, "body two")
    _write_chapter(directory, "b.md", "title three", "", "summary three",
                   3, "the abc body")
    _write_chapter(directory, "n.md", "title four", "", "summary four",
                   4, "no match word")
    chapters = manual.load_chapters(directory)
    hits = manual.search_chapters(chapters, "ABC")
    assert [c["chapter_id"] for c in hits] == ["t", "s", "b"]


# ---------------------------------------------------------------------------
# MA-T05..T08: the real chapters, the registration and the vocabulary
# ---------------------------------------------------------------------------

def test_ma_t05_real_chapters_match_the_page_table():
    chapters = manual.load_chapters(manual.default_manual_dir())
    page_keys = [d["key"] for d in gui.PAGE_DEFS if d["kind"] == "page"]
    assert len(chapters) == len(page_keys) + 4  # + the four standalone ones (the introduction, the reading guide, the properties chapter and the diagrams-and-math chapter)
    pages = [c["page"] for c in chapters]
    for key in page_keys:
        assert pages.count(key) == 1, key
    duplicated = sorted({p for p in pages if p and pages.count(p) > 1})
    assert duplicated == []
    for chapter in chapters:
        assert chapter["page"] == "" or chapter["page"] in page_keys
        assert chapter["title"] and chapter["summary"]
        body = chapter["body"]
        for section in _SECTIONS:
            assert ("## " + section) in body, (chapter["chapter_id"],
                                               section)
    ids = {c["chapter_id"] for c in chapters}
    broken = []
    for chapter in chapters:
        for line in chapter["body"].split("\n"):
            for _start, _end, target in editor.line_wikilinks(line):
                if target not in ids:
                    broken.append((chapter["chapter_id"], target))
    assert broken == []
    orders = [c["order"] for c in chapters]
    assert orders == sorted(orders)
    assert len(set(orders)) == len(orders)
    # the reading order opens with the two standalone chapters
    assert [c["chapter_id"] for c in chapters[:2]] == ["introduction",
                                                       "reading-results"]
    # the two standalone chapters carry an empty page
    assert chapters[0]["page"] == "" and chapters[1]["page"] == ""


def test_ma_t06_manual_never_joins_the_drop_candidates(tmp_path):
    folder = tmp_path / "drop-probe"
    folder.mkdir()
    (folder / "note.md").write_bytes(b"")
    import tempfile
    outer = Path(tempfile.mkdtemp()) / "drop-folder"
    outer.mkdir()
    for path in (folder, outer):
        for candidate in gui.drop_candidates([path]):
            assert candidate[0] != "manual"


def test_ma_t07_registration_and_docs():
    assert len(gui.PAGE_DEFS) == 40
    pages = [d for d in gui.PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in gui.PAGE_DEFS if d["kind"] == "head"]
    # 2.53.0: the seventh group's page (33 pages) and head (7 heads)
    assert len(pages) == 33 and len(heads) == 7
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("sanitize_history") + 1] == "manual"
    assert keys[-2] == "manual" and keys[-1] == "help"
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "manual")
    assert d["name_key"] == "manual_tab" and d["tip_key"] == "manual_tip"
    assert "folder_input" not in d and "file_exts" not in d
    assert d["key"] not in [k for _title, card in gui.START_CARDS
                            for k in card]
    # the counted pages are untouched and the new page carries no count
    assert d["key"] not in gui._COUNTED_PAGES
    # the page-registry wording stays in step with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "Sieve Tray 2.55.0" in registry
    assert "40 行（ページ 33 + 見出し 7）" in registry
    assert "2.32.0（マニュアルのページ）" in registry
    assert "`sanitize_history` の後に 1 行足る" in registry


def test_ma_t08_i18n_completeness():
    for lang in ("en", "ja"):
        for key in _MANUAL_KEYS:
            assert tr(lang, key) != key, (lang, key)


# ---------------------------------------------------------------------------
# MA-T09..T13: the real page, the real clicks
# ---------------------------------------------------------------------------

def test_ma_t09_gui_chapter_rows_search_and_zero_hits(tmp_path):
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("manual")
        page = win.manual_page
        assert page.chapter_count() == 37
        listing = page.manual_chapter_list
        assert listing.count() == 37
        # one real click on the third chapter row selects it and
        # renders the body (the preview's title carries the chapter)
        _click_row(QApplication.instance(), listing, 2)
        assert _pump(lambda: listing.currentRow() == 2)
        chapter = page._shown[2]
        assert page.manual_preview.title_label.text() == chapter["title"]
        # the preview surface built on the first render (the offline
        # viewer here, the QTextBrowser where WebEngine is missing)
        assert page.manual_preview._surface is not None
        assert (page.manual_preview._viewer is not None) != \
            (page.manual_preview.browser is not None)
        # the search: real keystrokes (ASCII) filter the list and the
        # order holds; the Japanese word rides the real IME commit path
        QTest.keyClicks(page.manual_search_edit, "gate")
        assert _pump(lambda: listing.count() < 31)
        shown = [c["chapter_id"] for c in page._shown]
        assert shown and "gate" in shown
        original = [c["chapter_id"] for c in page._chapters]
        ranks = [original.index(s) for s in shown]
        assert ranks == sorted(ranks)
        _replace_text(QApplication.instance(), page.manual_search_edit,
                      "チェックサム")
        assert _pump(lambda: "reading-results"
                     in [c["chapter_id"] for c in page._shown])
        # zero hits: the empty list and the one-line explanation
        page.manual_search_edit.clear()
        QTest.keyClicks(page.manual_search_edit, "zzzz")
        assert _pump(lambda: listing.count() == 0)
        assert page.manual_empty_label.isVisible()
        assert page.manual_empty_label.text() == tr("ja",
                                                    "manual_search_empty")
        # clearing the search brings every chapter back
        page.manual_search_edit.clear()
        assert _pump(lambda: listing.count() == 37)
    finally:
        win.close()


def test_ma_t10_gui_help_button_opens_the_page_chapter(tmp_path):
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        # from the gate page: the ? button opens the manual page with
        # the gate chapter selected
        win._select_page("gate")
        _click(QApplication.instance(), win.page_help_btn)
        assert _pump(lambda: win.pages.currentWidget()
                     is win.manual_page)
        assert _pump(lambda: win.manual_page._shown[
            win.manual_page.manual_chapter_list.currentRow()]
            ["chapter_id"] == "gate")
        # from the start page: the start chapter
        win._select_page("start")
        _click(QApplication.instance(), win.page_help_btn)
        assert _pump(lambda: win.manual_page._shown[
            win.manual_page.manual_chapter_list.currentRow()]
            ["chapter_id"] == "start")
        # the button's tooltip is the manual link's own sentence
        assert win.page_help_btn.toolTip() == tr("ja", "manual_jump_tip")
    finally:
        win.close()


def test_ma_t11_gui_chapter_link_click(tmp_path):
    _require_qt()
    directory = _link_fixture(tmp_path)
    page = gui.ManualPage("ja", manual_dir=directory)
    try:
        page.show()
        listing = page.manual_chapter_list
        assert listing.count() == 2
        assert page._shown[0]["chapter_id"] == "alpha"
        pane = page.manual_preview
        assert _pump(lambda: pane._links), "the preview rendered no links"
        assert pane._links[0]["target"] == "beta"
        if pane._viewer is not None:
            # the offline viewer: a real click on the link's own text
            view = pane._viewer._view
            point = _first_text_point(view)
            QTest.mouseClick(view.focusProxy() or view,
                             Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier, point)
        else:
            # the QTextBrowser fallback: the same real click on the
            # rendered anchor's rect
            browser = pane.browser
            text = browser.toPlainText()
            pos = text.find("beta")
            assert pos >= 0, text
            cursor = QTextCursor(browser.document())
            cursor.setPosition(pos)
            cursor.setPosition(pos + len("beta"), QTextCursor.KeepAnchor)
            rect = browser.cursorRect(cursor)
            QTest.mouseClick(browser.viewport(),
                             Qt.MouseButton.LeftButton,
                             Qt.KeyboardModifier.NoModifier,
                             rect.center())
        assert _pump(lambda: listing.currentRow() == 1), "no link jump"
        assert page._shown[1]["chapter_id"] == "beta"
        # a link the search hides comes back by clearing the search
        QTest.keyClicks(page.manual_search_edit, "second")
        assert _pump(lambda: listing.count() == 1)
        page.select_chapter("alpha")
        assert page._shown[listing.currentRow()]["chapter_id"] == "alpha"
    finally:
        page.deleteLater()


def test_ma_t12_gui_english_screen_notice(tmp_path):
    _require_qt()
    win = _window(tmp_path, lang="en")
    try:
        win.show()
        win._select_page("manual")
        page = win.manual_page
        # 2.35.0: the English chapters ship with the app, so the
        # English screen reads them and the Japanese notice (the
        # 2.32.0 wording) stays hidden
        assert not page.manual_notice_label.isVisible()
        assert page.manual_notice_label.text() == ""
        # the chapters are the English ones now; the count is untouched
        assert page.chapter_count() == 37
        assert page._shown[0]["title"] == "Introduction"
        assert page._shown[1]["title"] == "Reading the results"
        # the English screen's own names are the English ones
        assert tr("en", "manual_tab") == "Manual"
    finally:
        win.close()


def test_ma_t13_gui_broken_chapter_shows_the_notice(tmp_path):
    _require_qt()
    page = gui.ManualPage("ja", manual_dir=_broken_dir(tmp_path))
    try:
        page.show()
        assert page.chapter_count() == 0
        assert page.manual_chapter_list.count() == 0
        assert page.manual_empty_label.isVisible()
        assert page.manual_empty_label.text() == tr(
            "ja", "manual_load_failed")
        assert page.manual_preview.title_label.text() == ""
    finally:
        page.deleteLater()


# ---------------------------------------------------------------------------
# MA-T14..T17: the bundling lanes
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def ma_wheel_path(tmp_path_factory):
    """Build the wheel once for the bundling tests (the PD-T06 way)."""
    dist = tmp_path_factory.mktemp("ma-wheel-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, encoding="utf-8", cwd=str(REPO_ROOT),
        env=dict(os.environ, PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_ma_t14_wheel_bundles_the_chapters(ma_wheel_path):
    import zipfile
    with zipfile.ZipFile(ma_wheel_path) as z:
        names = z.namelist()
    assert "manual/__init__.py" in names
    assert "sieve_tray_manual.py" in names
    chapters = sorted(n for n in names if n.startswith("manual/ja/")
                      and n.endswith(".md"))
    assert len(chapters) == 37
    assert "manual/ja/introduction.md" in chapters
    assert "manual/ja/reading-results.md" in chapters
    assert "manual/ja/manual.md" in chapters


def test_ma_t15_wheel_requires_dist_gate(ma_wheel_path):
    """The release gate: every Requires-Dist line of the built wheel's
    METADATA parses with packaging.Requirement and carries exactly the
    dependencies pyproject declares - one broken or drifted line stops
    the release here, before anything ships."""
    reqs_mod = pytest.importorskip("packaging.requirements")
    import ast
    import re
    import zipfile
    with zipfile.ZipFile(ma_wheel_path) as z:
        meta_name = next(n for n in z.namelist()
                         if n.endswith(".dist-info/METADATA"))
        meta = z.read(meta_name).decode("utf-8")
    wheel_lines = [line.split(":", 1)[1].strip() for line
                   in meta.splitlines() if line.startswith("Requires-Dist:")]
    assert wheel_lines, "the wheel METADATA carries no Requires-Dist"
    for line in wheel_lines:
        reqs_mod.Requirement(line)
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^dependencies = (\[.*\])$', pyproject, re.M)
    assert match is not None, "pyproject carries no dependencies line"
    declared = ast.literal_eval(match.group(1))
    normalized = {str(reqs_mod.Requirement(dep)) for dep in declared}
    # the wheel's base dependencies are the marker-less lines (the gui
    # extra's lines carry the extra marker and stay out of the compare)
    base = {str(reqs_mod.Requirement(line)) for line in wheel_lines
            if reqs_mod.Requirement(line).marker is None}
    assert base == normalized
    # the floor trail: sieve-notes rose to 0.24.1 (2.32.0) and then to
    # 0.25.0 (2.35.0, the engine's own drawn defaults) and then to
    # 0.26.0 (2.36.0, the engine's shortest-path link) and the lens
    # floor moved to 0.25.0 (2.33.0); the other floors stay
    assert str(reqs_mod.Requirement("sieve-notes>=0.47.0")) in normalized
    for floor in ("sieve-lens[pdf,html-css-full]>=0.26.0",
                  "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
                  "sieve-probe>=0.6.0,<1", "pypdf>=6.10.0,<8"):
        assert str(reqs_mod.Requirement(floor)) in normalized, floor


_WHEEL_SMOKE_SCRIPT = """\
import json
import sys

import sieve_tray_manual as manual

# the result line rides stdout as UTF-8: the Windows pipes answer
# with the legacy codepage unless the child pins the encoding
sys.stdout.reconfigure(encoding="utf-8")

chapters = manual.load_chapters(manual.default_manual_dir())
hits = manual.search_chapters(chapters, "チェックサム")
page_found = manual.chapter_for_page(chapters, "gate")
out = {
    "count": len(chapters),
    "first_two": [c["chapter_id"] for c in chapters[:2]],
    "search_hits": len(hits),
    "gate_page": page_found["chapter_id"] if page_found else None,
}
print("JSON" + json.dumps(out, ensure_ascii=False))
"""


def test_ma_t16_installed_wheel_serves_the_chapters(ma_wheel_path,
                                                    tmp_path):
    """The installed wheel's own package data: the manual page's loader
    reads the chapters from the install, not from the repo tree."""
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(ma_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _WHEEL_SMOKE_SCRIPT],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["count"] == 37
    assert out["first_two"] == ["introduction", "reading-results"]
    assert out["search_hits"] >= 1
    assert out["gate_page"] == "gate"


_FROZEN_ENTRY = """\
import json, sys
import sieve_tray_manual as manual

directory = manual.default_manual_dir()
names = sorted(p.name for p in directory.glob("*.md"))
print("JSON" + json.dumps({"count": len(names), "names": names},
                          ensure_ascii=False))
"""


def _pyinstaller_available():
    import importlib.util
    return importlib.util.find_spec("PyInstaller") is not None


def _windows():
    return sys.platform.startswith("win")


@pytest.mark.skipif(not _pyinstaller_available(),
                    reason="PyInstaller is not installed here")
def test_ma_t17_frozen_build_carries_the_chapters(tmp_path):
    """The frozen build's --add-data lane: a small replica entry built
    the way the release builds the app answers with the bundled
    chapter files under sys._MEIPASS/manual (the whole directory, the
    language subdirectories included)."""
    dist = tmp_path / "dist"
    work = tmp_path / "build"
    entry = tmp_path / "manual_replica.py"
    entry.write_text(_FROZEN_ENTRY, encoding="utf-8")
    separator = ";" if _windows() else ":"
    build = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm",
         "--onefile", "--distpath", str(dist),
         "--workpath", str(work), "--specpath", str(tmp_path),
         "--paths", str(REPO_ROOT),
         # the source side stays absolute (PyInstaller resolves the
         # relative --add-data source against the spec path, not cwd)
         "--add-data",
         str(REPO_ROOT / "manual") + separator + "manual",
         "--name", "manual-replica",
         str(entry)],
        capture_output=True, encoding="utf-8", cwd=str(REPO_ROOT),
        env=dict(os.environ, PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    app = dist / ("manual-replica.exe" if _windows() else "manual-replica")
    assert app.is_file(), str(list(dist.iterdir()))
    proc = subprocess.run(
        [str(app)], capture_output=True, encoding="utf-8", timeout=300,
        cwd=str(tmp_path),
        env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["count"] == 37
    assert "introduction.md" in out["names"]
    assert "manual.md" in out["names"]
