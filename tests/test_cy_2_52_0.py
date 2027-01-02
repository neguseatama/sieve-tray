"""The 2.52.0 year calendar, the kanban and sankey words, and the
insert fences: the request's design values, the byte-consistency and
the vocabulary.

The tests ride the installed engine's own values (the published 0.45.0
wheel, measured): the ten error words the engine 0.43.0-0.45.0 added
carry their names in both languages (empty nowhere, the word itself
nowhere), the 2.49.0 vocabulary watch enumerates the new families and
answers no missing word once the names ride, the two insert fences
draw clean in the engine (the measured viewboxes), the year box's
choices read the vault's own dated years (the newest year fills the
box, the vault without dates answers None - never the clock), the
year call's arguments stay the plain shape while the items rest at the
engine's own defaults, the year summary answers the design total and
month count, the year svg answers byte-identical to the engine's own
CLI answer, and the month screen's own bytes stay what the 2.51.0
screen drew (the pinned calendar, tasks-table and site-manifest
values, measured on the published 2.51.0 wheel against the same
engine).  The wheel answers the same values in a fresh folder against
the pinned engine 0.45.0, and the dependency floor answers the
install-order rule (2.52.0 refuses the older engine wheels).  No test
reads a clock.
"""
import hashlib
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
import sieve_tray  # noqa: E402
import sieve_tray_calendar as calendar_model  # noqa: E402
import sieve_tray_notes  # noqa: E402
import sieve_tray_i18n  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the shared vaults: the request's dp and tk3 shapes, built fresh
# ---------------------------------------------------------------------------

def _dp_vault(root: Path) -> Path:
    """The dp shape: a and b share 2026-12-03, c rides 2026-11-30, d
    carries no date (the total 3, the two months with notes)."""
    root.mkdir()
    (root / "a.md").write_text(
        "---\ndate: 2026-12-03\n---\n\n# A\n\n本文A\n",
        encoding="utf-8")
    (root / "b.md").write_text(
        "---\ndate: 2026-12-03\n---\n\n# B\n\n本文B\n",
        encoding="utf-8")
    (root / "c.md").write_text(
        "---\ndate: 2026-11-30\n---\n\n# C\n\n本文C\n",
        encoding="utf-8")
    (root / "d.md").write_text("# D\n\n日付なし\n", encoding="utf-8")
    return root


def _tk3_vault(root: Path) -> Path:
    """The tk3 shape: p.md (the seven task lines) and q.md (the
    frontmatter date)."""
    root.mkdir()
    (root / "p.md").write_text(
        "# P\n"
        "- [ ] 設計 #todo 📅 2026-12-30\n"
        "- [x] 実装 ✅ 2026-12-20\n"
        "- [ ] 検収 due:: 2026-12-31\n"
        "- [-] 中止\n- [/] 進行中\n"
        "- [x] 提出 📅 2026-12-30\n"
        "- [ ] 無効 📅 2026-02-30\n", encoding="utf-8")
    (root / "q.md").write_text(
        "---\ndate: 2026-12-30\n---\n\n# Q\n", encoding="utf-8")
    return root


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# the words: the ten names the request §2 names, both languages
# ---------------------------------------------------------------------------

TEN_WORDS = (
    "kanban_none", "bad_column", "bad_card", "bad_meta",
    "sankey_none", "bad_row", "self_link", "cycle", "duplicate_link",
    "bad_year",
)


def test_cy_t01_the_ten_words_carry_their_names():
    for word in TEN_WORDS:
        for lang in ("ja", "en"):
            key = ("calendar_error_%s" % word if word == "bad_year"
                   else "diagram_error_%s" % word)
            name = tr(lang, key)
            assert name and name != key, (word, lang)
            assert key not in (name, name.lower()), (word, lang)
    # the words the request §1 calls the existing ones still ride
    for word in ("bad_value", "duplicate_id", "too_large"):
        name = tr("ja", "diagram_error_" + word)
        assert name and name != "diagram_error_" + word, word
    assert tr("ja", "diagram_notice_unsupported_syntax")
    assert tr("en", "diagram_notice_unsupported_syntax")


def test_cy_t02_the_vocabulary_watch_answers_no_missing_word():
    from test_jq_2_49_0 import missing_word_names
    assert missing_word_names() == []


# ---------------------------------------------------------------------------
# the insert fences: the two new bodies draw clean in the engine
# ---------------------------------------------------------------------------

def test_cy_t03_the_insert_bodies_draw_clean():
    keys = list(editor.DIAGRAM_INSERT_BODIES.keys())
    # 2.55.0: the packet and the block fences join after the XY chart
    # fence, and 2.57.0 the radar joins last (17 bodies now; the XY
    # chart's own body rides test_mg_2_54_0, the packet and the block
    # ride test_dg_2_55_0, the radar rides test_tx_2_57_0)
    assert keys[-3:] == ["treemap", "ishikawa", "treeview"], keys
    assert keys[-4] == "radar", keys
    assert keys[-8] == "sankey", keys
    assert len(keys) == 20, keys
    for key, viewbox in (("kanban", "0 0 724 136"),
                         ("sankey", "0 0 480 164")):
        for lang in ("ja", "en"):
            fence = editor.diagram_insert_body(key, lang)
            assert fence.startswith("```mermaid\n"), (key, lang)
            body = fence[len("```mermaid\n"):-len("```")]
            result = sieve_notes.render_mermaid(body)
            assert result["errors"] == [], (key, lang)
            assert result["notices"] == [], (key, lang)
            head = result["svg"].split("\n")[0]
            head_view = head.split('viewBox="')[1].split('"')[0]
            assert head_view.replace(".0", "") == viewbox, (key, lang)
    # the two fences ride the same bytes in both languages (the
    # request's own words, the class fence's own practice)
    assert editor.diagram_insert_body("kanban", "ja") == \
        editor.diagram_insert_body("kanban", "en")
    assert editor.diagram_insert_body("sankey", "ja") == \
        editor.diagram_insert_body("sankey", "en")


def test_cy_t04_the_menu_names_ride_the_two_languages():
    assert tr("ja", "editor_menu_insert_kanban") == "かんばん"
    assert tr("ja", "editor_menu_insert_sankey") == "サンキー図"
    assert tr("en", "editor_menu_insert_kanban") == "Kanban"
    assert tr("en", "editor_menu_insert_sankey") == "Sankey diagram"


# ---------------------------------------------------------------------------
# the year: the choices, the arguments, the summary and the CLI bytes
# ---------------------------------------------------------------------------

def test_cy_t05_the_year_choices_read_the_vault(tmp_path):
    vault = _dp_vault(tmp_path / "dp")
    assert calendar_model.year_choices(str(vault)) == \
        {"years": ["2026"], "default": "2026"}
    # a vault with two dated years answers the newest first
    (vault / "e.md").write_text(
        "---\ndate: 2025-01-05\n---\n\n# E\n", encoding="utf-8")
    choices = calendar_model.year_choices(str(vault))
    assert choices["years"] == ["2026", "2025"]
    assert choices["default"] == "2026"
    # the vault without dates answers None (never the clock)
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "e.md").write_text("# E\n", encoding="utf-8")
    assert calendar_model.year_choices(str(plain)) == \
        {"years": [], "default": None}


def test_cy_t06_the_year_args_stay_plain_at_the_defaults():
    assert calendar_model.calendar_year_args(
        year=2026, week_start="mon", fmt="svg") == {"year": 2026}
    assert calendar_model.calendar_year_args(
        year=2026, week_start="sun", fmt="svg") == \
        {"year": 2026, "week_start": "sun"}
    assert calendar_model.calendar_year_args(
        year=2026, week_start="mon", fmt="md") == \
        {"year": 2026, "fmt": "md"}
    # the switches ride only when their boxes are on; the out_path
    # joins only on a save
    assert calendar_model.calendar_year_args(
        year=2026, week_start="mon", fmt="svg",
        include_hidden_dirs=True, aliases=True) == \
        {"year": 2026, "include_hidden_dirs": True, "aliases": True}
    assert calendar_model.calendar_year_args(
        year=2026, week_start="mon", fmt="svg",
        out_path="/tmp/x.svg") == \
        {"year": 2026, "out_path": "/tmp/x.svg"}
    # the defaults ride the engine at call time (the shape assertions
    # above prove the plain call stays plain)


def test_cy_t07_the_year_summary_answers_the_design_values(tmp_path):
    vault = _dp_vault(tmp_path / "dp")
    result = sieve_notes.calendar_year(str(vault), 2026, fmt="json")
    summary = calendar_model.calendar_year_summary(result)
    assert summary == {"total": 3, "months": 2}


def test_cy_t08_the_year_svg_matches_the_cli_bytes(tmp_path):
    vault = _dp_vault(tmp_path / "dp")
    result = sieve_notes.calendar_year(str(vault), 2026)
    cli = subprocess.run(
        [sys.executable, "-m", "sieve_notes", "calendar", str(vault),
         "--year", "2026"], capture_output=True)
    assert cli.returncode == 0, cli.stderr
    assert result["output_text"] == cli.stdout.decode("utf-8")
    assert result["format"] == "svg"
    # the md and json formats match the CLI too
    for fmt in ("md", "json"):
        r2 = sieve_notes.calendar_year(str(vault), 2026, fmt=fmt)
        cli2 = subprocess.run(
            [sys.executable, "-m", "sieve_notes", "calendar",
             str(vault), "--year", "2026", "--format", fmt],
            capture_output=True)
        assert cli2.returncode == 0, cli2.stderr
        assert r2["output_text"] == cli2.stdout.decode("utf-8")


def test_cy_t09_bad_year_names_its_word(tmp_path):
    vault = _dp_vault(tmp_path / "dp")
    for year in (1899, 3000):
        result = sieve_notes.calendar_year(str(vault), year)
        assert result.get("error") == "bad_year"
        assert tr("ja", "calendar_error_bad_year") == \
            "年の書き方が正しくありません。"
        assert tr("en", "calendar_error_bad_year") == \
            "The year's spelling is not right."


# ---------------------------------------------------------------------------
# the month screen's own bytes stay what the 2.51.0 screen drew
# (the pinned values, measured on the published 2.51.0 wheel against
# the same engine)
# ---------------------------------------------------------------------------

PINNED_CAL_MONTH_PLAIN = (
    "ba56c2843c4905646cac13ae4fcc110ac445ad834314b43d6745c7206c178523")
PINNED_CAL_MONTH_TASKS = (
    "ba56c2843c4905646cac13ae4fcc110ac445ad834314b43d6745c7206c178523")
PINNED_CAL_MONTH_LANG_EN = (
    "bf200608b6c2c5b5b4b24f3205fe867c404de3a1178197a408668ffa94c53e53")
PINNED_TASKS_MODEL_PLAIN = (
    "721b8f96422c4b8d52a40c528030b2d4121efb8d2be0b0778aa71d58e2dce3b2")
PINNED_TASKS_MODEL_DUE = (
    "d04b8a637adcc7a7356f648593f99c536fbf3e96f7f8ffc52225dc144a6ab026")
PINNED_SITE_MANIFEST = (
    "9e7b76d733d6f13a4c4f1e2c969b0d68edf78a4df77b95a9309a256f53ca20d7")


def test_cy_t10_the_month_screen_keeps_the_bytes(tmp_path):
    dp = _dp_vault(tmp_path / "dp")
    for name, kw, pinned in (
            ("plain", {}, PINNED_CAL_MONTH_PLAIN),
            ("tasks", {"tasks": True}, PINNED_CAL_MONTH_TASKS),
            ("lang_en", {"lang": "en"}, PINNED_CAL_MONTH_LANG_EN)):
        result = sieve_notes.calendar_month(str(dp), "2026-12", **kw)
        assert _sha(result["output_text"]) == pinned, name
    # the tasks table's model json keeps the 2.51.0 bytes
    tk3 = _tk3_vault(tmp_path / "tk3")
    model = sieve_tray_notes.notes_tasks_model(
        sieve_notes.tasks_vault(str(tk3)))
    assert _sha(json.dumps(model, ensure_ascii=False,
                           sort_keys=True)) == PINNED_TASKS_MODEL_PLAIN
    due = sieve_tray_notes.notes_tasks_model(
        sieve_notes.tasks_vault(str(tk3), due_month="2026-12"))
    assert _sha(json.dumps(due, ensure_ascii=False,
                           sort_keys=True)) == PINNED_TASKS_MODEL_DUE
    # the site export answers the pinned manifest (the request §0's
    # own value)
    with tempfile.TemporaryDirectory() as td:
        result = sieve_notes.export_vault(str(tk3), td)
        assert result["manifest_sha256"] == PINNED_SITE_MANIFEST


def test_cy_t11_the_month_args_keep_the_plain_shape():
    # the month call's arguments stay the 2.51.0 shape while every
    # item rests at its default (the plain screen's own bytes)
    assert calendar_model.calendar_args(
        month="2026-12",
        week_start=calendar_model.calendar_default_week_start(),
        fmt="svg", tasks=False) == {"month": "2026-12"}
    assert calendar_model.calendar_args(
        month="2026-12",
        week_start="sun", fmt="md", tasks=True) == \
        {"month": "2026-12", "week_start": "sun", "fmt": "md",
         "tasks": True}


# ---------------------------------------------------------------------------
# the screen: the period switch and the year draw offscreen (the
# environment without a Qt import skips the class)
# ---------------------------------------------------------------------------

def _make_window(tmp_path):
    pytest.importorskip("PySide6")
    from test_v1_4_scan import _require_qt
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QThread
    app = QApplication.instance() or QApplication([])
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(tmp_path / "history.db"),
                         lang="ja")
    win.show()
    win._select_page("notes")
    return win, app, QThread


def test_cy_t12_the_screen_carries_the_period_switch(tmp_path):
    win, app, QThread = _make_window(tmp_path)
    try:
        page = win.notes_page
        tabs = page.notes_tabs
        index = list(range(tabs.count()))
        cal = [i for i in index if tabs.widget(i) is
               getattr(page, "_calendar_tab_widget", None)][0]
        vault = _dp_vault(tmp_path / "dp")
        page.notes_input_edit.setText(str(vault))

        def pump(cond, limit=400):
            for _ in range(limit):
                app.processEvents()
                if cond():
                    return True
                QThread.msleep(20)
            return False

        tabs.setCurrentIndex(cal)
        assert pump(lambda: page.notes_calendar_month_combo
                    .currentText() == "2026-12")
        # the period keeps the month by default (the 2.51.0 screen)
        assert page.notes_calendar_period_combo.currentData() == "month"
        assert page.notes_calendar_year_combo.isEnabled() is False
        # the year box rides the same scan
        assert page.notes_calendar_year_combo.currentText() == "2026"
        # the switch turns the year draw on (the month box off)
        year_pos = page.notes_calendar_period_combo.findData("year")
        page.notes_calendar_period_combo.setCurrentIndex(year_pos)
        assert page.notes_calendar_month_combo.isEnabled() is False
        assert page.notes_calendar_year_combo.isEnabled() is True
        assert page.notes_calendar_tasks_cb.isEnabled() is False
        # the save's formats swap to the year's own three
        formats = [page.notes_calendar_format_combo.itemText(i)
                   for i in range(page.notes_calendar_format_combo
                                  .count())]
        assert formats == list(sieve_notes.CALENDAR_YEAR_FORMATS)
        # the year draw fills the svg and the summary; the save wakes
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_summary.isVisible())
        assert page.notes_calendar_save_button.isEnabled()
        assert page.notes_calendar_days_table.rowCount() == 0
        # a typed bad year names its word and keeps the parts up
        page.notes_calendar_year_combo.setCurrentText("1899")
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_status.isVisible())
        assert page.notes_calendar_status.text() == \
            tr("ja", "calendar_error_bad_year")
        assert not page.notes_calendar_save_button.isEnabled()
        # back to the month: the 2.51.0 widgets come back
        month_pos = page.notes_calendar_period_combo.findData("month")
        page.notes_calendar_period_combo.setCurrentIndex(month_pos)
        assert page.notes_calendar_month_combo.isEnabled() is True
        assert page.notes_calendar_tasks_cb.isEnabled() is True
        assert page.notes_calendar_year_combo.isEnabled() is False
        formats = [page.notes_calendar_format_combo.itemText(i)
                   for i in range(page.notes_calendar_format_combo
                                  .count())]
        assert formats == list(sieve_notes.CALENDAR_FORMATS)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the installed tray answers the values (python -I) and
# the dependency floor refuses the older engine wheels
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cy_wheel_path(tmp_path_factory):
    """The tray wheel of this tree (the 2.50.0 wheel fixture's own
    shape)."""
    work = tmp_path_factory.mktemp("cywheel")
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(work), str(REPO_ROOT)],
        capture_output=True, encoding="utf-8")
    if proc.returncode != 0:
        pytest.skip("wheel build unavailable")
    wheels = sorted(work.glob("sieve_tray-*.whl"))
    if not wheels:
        pytest.skip("wheel not produced")
    return wheels[0]


def test_cy_t13_the_wheel_carries_the_module_and_the_floor(
        cy_wheel_path):
    with zipfile.ZipFile(cy_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_calendar.py" in names
    assert "sieve_tray_notes.py" in names
    meta_name = [n for n in names
                 if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(cy_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    assert "sieve-notes>=0.52.0" in meta
    assert sieve_tray.__version__ == "2.58.0"


def test_cy_t14_the_installed_wheel_answers_the_values(tmp_path,
        cy_wheel_path):
    venv_dir = tmp_path / "cy-venv"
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
    if proc.returncode != 0:
        pytest.skip("pip install of the build tools unavailable")
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-notes==0.47.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-recall==0.6.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    if proc.returncode != 0:
        pytest.skip("engine wheel unavailable")
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(cy_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    vault = _dp_vault(tmp_path / "dp")
    # the isolated interpreter (-I) ignores PYTHONIOENCODING, so the
    # probe reconfigures its own streams to utf-8 first - the Windows
    # console's default codec (cp1252) cannot carry the Japanese names
    probe = (
        "import sys\n"
        "sys.stdout.reconfigure(encoding='utf-8')\n"
        "sys.stderr.reconfigure(encoding='utf-8')\n"
        "import sieve_notes as sn\n"
        "import sieve_tray_calendar as cm\n"
        "import sieve_tray_editor as ed\n"
        "import sieve_tray_i18n as i18n\n"
        "print(cm.year_choices(%s)['default'])\n"
        "print(cm.calendar_year_args(year=2026, week_start='mon', "
        "fmt='svg'))\n"
        "body = ed.DIAGRAM_INSERT_BODIES['kanban']['ja']\n"
        "r = sn.render_mermaid(body[len('```mermaid\\n'):-len('```')])\n"
        "print(r['errors'], r['notices'])\n"
        "print(i18n.tr('ja', 'diagram_error_kanban_none'))\n"
        "print(i18n.tr('en', 'diagram_error_sankey_none'))\n"
        "print(i18n.tr('ja', 'editor_menu_insert_sankey'))\n"
        % repr(str(vault)))
    run = subprocess.run(
        [py, "-I", "-c", probe],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert run.returncode == 0, run.stdout[-1000:] + run.stderr[-1000:]
    lines = run.stdout.strip().split("\n")
    assert lines[0] == "2026"
    assert lines[1] == "{'year': 2026}"
    assert lines[2] == "[] []"
    assert lines[3] == "列が 1 つもありません"
    assert lines[4] == "The sankey diagram carries no flow"
    assert lines[5] == "サンキー図"


def test_cy_t15_the_install_order_refuses_the_older_engine(tmp_path,
        cy_wheel_path):
    venv_dir = tmp_path / "cy-order-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = str(venv_dir / ("Scripts" if os.name == "nt" else "bin")
             / ("python.exe" if os.name == "nt" else "python"))
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    if proc.returncode != 0:
        pytest.skip("pip install of the build tools unavailable")
    # the tray wheel's own dependencies (the other floors) ride first
    # (network wheels); the engine's floor is the one under test, so
    # the only engine wheel on the find-links path is the older one
    other = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-lens[pdf,html-css-full]>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-probe>=0.6.0,<1", "pypdf>=6.10.0,<8"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    if other.returncode != 0:
        pytest.skip("the wheel dependencies are unavailable")
    older = subprocess.run(
        [py, "-m", "pip", "download", "--no-deps", "--quiet",
         "--dest", str(tmp_path), "sieve-notes==0.44.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    if older.returncode != 0:
        pytest.skip("the older engine wheel is unavailable")
    # the install without --no-deps: pip must refuse the tray wheel
    # while the only engine wheel on the find-links path is the older
    # one (the floor follows the suite)
    inst = subprocess.run(
        [py, "-m", "pip", "install", "--no-index",
         "--find-links", str(tmp_path), str(cy_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert inst.returncode != 0
    assert "sieve-notes" in inst.stderr


# the manual: the year calendar and the two fences ride the pages
# ---------------------------------------------------------------------------

def test_cy_t15_the_manual_carries_the_new_parts():
    for lang, folder in (("ja", "ja"), ("en", "en")):
        notes = (REPO_ROOT / "manual" / folder / "notes.md").read_text(
            encoding="utf-8")
        assert "年間カレンダー" in notes or             "yearly calendar" in notes
        diagrams = (REPO_ROOT / "manual" / folder / "diagrams_math.md") \
            .read_text(encoding="utf-8")
        assert ("かんばん" in diagrams) or ("Kanban" in diagrams)
        assert ("流れ図" in diagrams) or ("Sankey" in diagrams)


if __name__ == "__main__":
    pytest.main([__file__])
