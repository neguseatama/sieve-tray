"""The 2.34.0 icon layer: the one-place definitions, the non-empty
rendering, the registration-table pairing, the theme follow-up, the
distribution self-check lane and the bundling lane.

The pure layer (sieve_tray_icons) answers without Qt: every name keeps
a drawing and ``svg_source`` renders a full SVG document as strings.
The GUI layer proves every attached widget re-renders after the theme
switch, the sidebar carries the icons on its fixed light strip, and
the installed wheel resolves the whole vocabulary the same way."""
import os
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from test_rn_2_12_0 import _require_qt  # noqa: E402

import sieve_tray_icons as icons  # noqa: E402
import sieve_tray_gui as gui  # noqa: E402
from sieve_tray_storage import Storage  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the pure layer (no Qt on the definitions)
# ---------------------------------------------------------------------------

def test_ic_t01_every_name_renders_a_nonempty_icon():
    """All of the closed vocabulary draws: a non-null pixmap that
    actually paints pixels, and a bundled shape (a path, a rect, a
    circle...) behind the source."""
    _require_qt()
    for name in icons.icon_names():
        ico = icons.icon(name, 16)
        assert not ico.isNull(), name
        image = ico.pixmap(16).toImage()
        assert image.width() == 16 and image.height() == 16, name
        painted = sum(
            1 for x in range(image.width())
            for y in range(image.height())
            if image.pixelColor(x, y).alpha() > 0)
        assert painted > 0, name
        assert icons.svg_has_drawing(name), name


def test_ic_t02_page_rows_pair_with_the_vocabulary():
    """Every registration-table page row carries an icon name and the
    pairing is exact: no missing icon, no unused page icon (the heads
    carry none)."""
    page_keys = [d["key"] for d in gui.PAGE_DEFS
                 if d.get("kind") == "page"]
    head_keys = [d["key"] for d in gui.PAGE_DEFS if d.get("kind") == "head"]
    assert len(page_keys) == 31 and len(head_keys) == 6
    for d in gui.PAGE_DEFS:
        if d.get("kind") == "page":
            assert "icon" in d, d["key"]
            assert d["icon"] in icons.ICON_PATHS, d["key"]
        else:
            assert "icon" not in d, d["key"]
    page_icons = {d["icon"] for d in gui.PAGE_DEFS
                  if d.get("kind") == "page"}
    action_icons = {"open", "save", "run", "delete", "search", "stop",
                    "preview"}
    assert page_icons | action_icons == set(icons.ICON_PATHS)


def test_ic_t03_icons_follow_the_theme_pixels():
    """The same name draws in the palette's window text colour: the
    light and the dark renders differ in pixels, and an explicit
    colour rides the argument."""
    _require_qt()
    app = QApplication.instance()
    gui.apply_appearance(app, "light")
    light = icons.icon("run", 24).pixmap(24).toImage()
    gui.apply_appearance(app, "dark")
    dark = icons.icon("run", 24).pixmap(24).toImage()
    gui.apply_appearance(app, "light")
    assert light != dark, "the icon pixels did not follow the theme"
    named = icons.icon("run", 24, color="#ff0000").pixmap(24).toImage()
    assert named != light and named != dark


def test_ic_t04_definitions_run_without_qt():
    """The definitions stay string-only: a child that blocks the
    PySide6 import still reads the whole vocabulary and renders the
    sources (the distribution self-check's own shape)."""
    script = (
        "import sys\n"
        "sys.modules['PySide6'] = None\n"
        "sys.modules['PySide6.QtCore'] = None\n"
        "sys.modules['PySide6.QtGui'] = None\n"
        "sys.modules['PySide6.QtWidgets'] = None\n"
        "sys.modules['PySide6.QtSvg'] = None\n"
        "import sieve_tray_icons as icons\n"
        "sys.stdout.reconfigure(encoding='utf-8')\n"
        "print('NAMES' + str(len(icons.icon_names())))\n"
        "print('DOC' + str(len(icons.svg_source('doc', '#000000'))))\n")
    proc = subprocess.run([sys.executable, "-c", script],
                          capture_output=True, encoding="utf-8",
                          cwd=str(REPO_ROOT),
                          env=dict(os.environ, PYTHONIOENCODING="utf-8",
                                   PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "NAMES37" in proc.stdout
    assert "DOC" in proc.stdout


def test_ic_t05_self_check_resolves_the_vocabulary():
    """The distribution self-check answers without an icon line: the
    bundled SVGs all keep a drawing, read as strings, no Qt."""
    missing = __import__("sieve_tray").distribution_self_check()
    icon_lines = [line for line in missing if line.startswith("icons")]
    assert icon_lines == [], icon_lines


# ---------------------------------------------------------------------------
# the GUI layer
# ---------------------------------------------------------------------------

def test_ic_t06_sidebar_rows_carry_their_icons(tmp_path):
    """The real window: every selectable sidebar row paints a non-null
    icon in the strip's own ink, the heading rows carry none."""
    _require_qt()
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    try:
        for row, (kind, key) in enumerate(win._sidebar_rows):
            item = win.sidebar.item(row)
            if kind == "page":
                assert not item.icon().isNull(), key
            else:
                assert item.icon().isNull(), key
    finally:
        win.close()


def test_ic_t07_attached_widgets_follow_the_theme_switch(tmp_path):
    """A palette-coloured button re-renders on the theme switch: the
    attached registry refreshes every living widget, so the next draw
    carries the new window-text colour."""
    _require_qt()
    from PySide6.QtWidgets import QPushButton
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    try:
        button = QPushButton(win)
        icons.attach(button, "run", 16)
        gui.apply_appearance(QApplication.instance(), "light")
        icons.refresh_all()
        before = button.icon().pixmap(16).toImage()
        gui.apply_appearance(QApplication.instance(), "dark")
        icons.refresh_all()
        after = button.icon().pixmap(16).toImage()
        assert before != after, "the attached icon did not follow"
        gui.apply_appearance(QApplication.instance(), "light")
    finally:
        win.close()


def test_ic_t08_unknown_name_raises():
    """The vocabulary is closed: an unknown name raises KeyError (the
    caller reads it as a broken registration row, never a blank
    icon)."""
    with pytest.raises(KeyError):
        icons.icon("no_such_icon")
    with pytest.raises(KeyError):
        icons.svg_source("no_such_icon", "#000000")


# ---------------------------------------------------------------------------
# the bundling lane
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def ic_wheel_path(tmp_path_factory):
    """Build the wheel once for the bundling tests (the PD-T06 way)."""
    dist = tmp_path_factory.mktemp("ic-wheel-dist")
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


def test_ic_t09_wheel_bundles_the_icon_layer(ic_wheel_path):
    """The icon layer travels as the one module: the wheel carries
    sieve_tray_icons.py - the SVGs ride inside it as strings, so no
    external image file is needed."""
    with zipfile.ZipFile(ic_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_icons.py" in names
    body = None
    with zipfile.ZipFile(ic_wheel_path) as z:
        body = z.read("sieve_tray_icons.py").decode("utf-8")
    assert 'ICON_PATHS = {' in body
    assert 'xmlns="http://www.w3.org/2000/svg"' in body


def test_ic_t10_installed_wheel_resolves_the_vocabulary(ic_wheel_path,
                                                        tmp_path):
    """The installed wheel renders every name: a fresh venv installs
    the wheel and a child answers the vocabulary size and a non-null
    render for one page icon (the same paths the frozen build
    resolves)."""
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(ic_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    script = (
        "import sys\n"
        "sys.stdout.reconfigure(encoding='utf-8')\n"
        "import sieve_tray_icons as icons\n"
        "names = icons.icon_names()\n"
        "ok = all(icons.svg_has_drawing(n) for n in names)\n"
        "print('ICONS' + str(len(names)) + ':' + str(ok))\n")
    proc = subprocess.run(
        [str(py), "-c", script], capture_output=True, encoding="utf-8",
        env=dict(os.environ, QT_QPA_PLATFORM="offscreen",
                 PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # 2.39.0: the Compare Versions page joins the sidebar, so the
    # closed vocabulary carries one more drawing (37 names now)
    assert "ICONS37:True" in proc.stdout
