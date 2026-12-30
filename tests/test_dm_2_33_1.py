"""The 2.33.1 distribution lanes: the manual's language resolution,
the distribution self-check, and the bundling that carries every
language subdirectory.

The pure layer is measured against the design values of the request:
the resolution order (the locale's language, then ``en``, then
``ja``), the returned language, the ``manual_missing`` refusal, and
the missing-name listing of the self-check (an empty chapter
directory prints every page id and exits 1).  Since 2.35.0 the
self-check also inspects the English chapters, so a fixture with no
English directory reports ``manual: en`` ahead of the missing page
ids.  The bundling lanes prove the chapters travel as the whole
directory: a wheel built from this tree still bundles every language
subdirectory, the installed wheel answers ``--self-check`` with
``self-check ok``, and a frozen replica built the way the release
builds the app passes the same check headlessly.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import json
import os
import shutil
import subprocess
import sys
import textwrap
import venv
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import sieve_tray  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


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


# ---------------------------------------------------------------------------
# the resolution design values
# ---------------------------------------------------------------------------

def test_dm_t01_only_ja_en_locale_reads_ja(tmp_path):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    directory, language = manual.resolve_manual_dir("en", base)
    assert directory == base / "ja"
    assert language == "ja"


def test_dm_t02_only_ja_ja_locale_reads_ja(tmp_path):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    directory, language = manual.resolve_manual_dir("ja", base)
    assert directory == base / "ja"
    assert language == "ja"


def test_dm_t03_ja_and_en_en_locale_reads_en(tmp_path):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    (base / "en").mkdir()
    directory, language = manual.resolve_manual_dir("en", base)
    assert directory == base / "en"
    assert language == "en"


def test_dm_t04_ja_and_en_fr_locale_reads_en(tmp_path):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    (base / "en").mkdir()
    directory, language = manual.resolve_manual_dir("fr", base)
    assert directory == base / "en"
    assert language == "en"


def test_dm_t05_no_language_directory_refuses(tmp_path):
    base = tmp_path / "manual"
    base.mkdir()
    with pytest.raises(ValueError) as excinfo:
        manual.resolve_manual_dir("en", base)
    assert "manual_missing" in str(excinfo.value)


def test_dm_t06_locale_reads_as_its_language_code(tmp_path):
    # ja-JP / ja_JP both read as ja; an empty locale falls to en then ja
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    directory, language = manual.resolve_manual_dir("ja_JP", base)
    assert language == "ja"
    directory, language = manual.resolve_manual_dir("ja-JP", base)
    assert language == "ja"
    directory, language = manual.resolve_manual_dir("", base)
    assert directory == base / "ja"
    assert language == "ja"


def test_dm_t07_page_keys_tie_to_the_registration_table():
    """The self-check's page coverage reads this module's PAGE_KEYS;
    the tuple stays tied to the GUI's registration table (one source
    of truth, pinned here - the structural check of 2.32.0 reads the
    same table)."""
    pytest.importorskip("PySide6")
    import sieve_tray_gui as gui
    page_keys = [d["key"] for d in gui.PAGE_DEFS if d["kind"] == "page"]
    assert manual.PAGE_KEYS == tuple(page_keys)


# ---------------------------------------------------------------------------
# the distribution self-check
# ---------------------------------------------------------------------------

def test_dm_t08_real_tree_answers_self_check_ok(capsys):
    missing = sieve_tray.distribution_self_check()
    assert missing == [], missing
    rc = sieve_tray._gate_main(["--self-check"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "self-check ok" in out


def test_dm_t09_empty_chapter_directory_prints_every_page_id(
        tmp_path, monkeypatch, capsys):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    # the bundle root carries everything else, so the chapter coverage
    # is the only lane that fires
    root = tmp_path / "bundle"
    (root / "assets").mkdir(parents=True)
    (root / "assets" / "icon.png").write_bytes(b"png")
    for name in ("gate", "cohort", "note_templates", "notes_sample"):
        (root / "samples" / name).mkdir(parents=True)
    monkeypatch.setattr(manual, "manual_base", lambda: base)
    monkeypatch.setattr(sieve_tray, "_distribution_root", lambda: root)
    missing = sieve_tray.distribution_self_check()
    # the English directory rides the same inspection since 2.35.0:
    # the Japanese lane reports first (every registered page id is a
    # missing name, one per line), then the English absence is one
    # missing name
    assert missing == list(manual.PAGE_KEYS) + ["manual: en"]
    rc = sieve_tray._gate_main(["--self-check"])
    assert rc == 1
    out = capsys.readouterr().out
    lines = [line for line in out.splitlines() if line.strip()]
    assert lines == list(manual.PAGE_KEYS) + ["manual: en"]
    assert "self-check ok" not in out


def test_dm_t10_missing_bundled_files_print_their_names(
        tmp_path, monkeypatch):
    base = tmp_path / "manual"
    (base / "ja").mkdir(parents=True)
    for key in manual.PAGE_KEYS:
        _write_chapter(base / "ja", key + ".md", key, key,
                       "the %s chapter" % key, 1, "body")
    # the assets folder is there but the icon did not travel, and the
    # sample directories are absent - the names print one per line
    root = tmp_path / "bundle"
    (root / "assets").mkdir(parents=True)
    monkeypatch.setattr(manual, "manual_base", lambda: base)
    monkeypatch.setattr(sieve_tray, "_distribution_root", lambda: root)
    missing = sieve_tray.distribution_self_check()
    # the English chapters joined the inspection (2.35.0), so their
    # absence is a missing name of its own, ahead of the other files
    assert missing == ["manual: en", "assets/icon.png", "samples/gate",
                       "samples/cohort", "samples/note_templates",
                       "samples/notes_sample"]


def test_dm_t11_unresolvable_manual_base_prints_manual(tmp_path,
                                                       monkeypatch):
    base = tmp_path / "manual"
    base.mkdir()
    root = tmp_path / "bundle"
    (root / "samples").mkdir(parents=True)
    (root / "assets").mkdir()
    (root / "assets" / "icon.png").write_bytes(b"png")
    for name in ("gate", "cohort", "note_templates", "notes_sample"):
        (root / "samples" / name).mkdir()
    monkeypatch.setattr(manual, "manual_base", lambda: base)
    monkeypatch.setattr(sieve_tray, "_distribution_root", lambda: root)
    missing = sieve_tray.distribution_self_check()
    assert missing == ["manual"]


# ---------------------------------------------------------------------------
# the bundling lanes
# ---------------------------------------------------------------------------

_COPY_IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.egg-info", "dist", "build", ".venv",
    "_build")


@pytest.fixture(scope="module")
def dm_wheel_path(tmp_path_factory):
    """Build the wheel once from this tree - the build runs the way
    the release builds the wheel.  Since 2.35.0 the tree itself
    carries the English chapters, so no fixture directory rides in."""
    source = tmp_path_factory.mktemp("dm-tree")
    copy = source / "repo"
    shutil.copytree(REPO_ROOT, copy, ignore=_COPY_IGNORE)
    dist = tmp_path_factory.mktemp("dm-wheel-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(copy)],
        capture_output=True, encoding="utf-8", cwd=str(copy),
        env=dict(os.environ, PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_dm_t12_wheel_bundles_every_language_subdirectory(dm_wheel_path):
    import zipfile
    with zipfile.ZipFile(dm_wheel_path) as z:
        names = z.namelist()
    ja = sorted(n for n in names if n.startswith("manual/ja/")
                and n.endswith(".md"))
    en = sorted(n for n in names if n.startswith("manual/en/")
                and n.endswith(".md"))
    # 2.53.0: the Session & Memory chapter joins (37 chapters)
    assert len(ja) == 37
    assert "manual/ja/introduction.md" in ja
    # every language subdirectory rides the same pattern, no
    # per-language list; the English chapters number 33 since 2.39.0
    assert len(en) == 37
    assert "manual/en/introduction.md" in en


_DM_WHEEL_SCRIPT = """\
import json
import sys

import sieve_tray as tray
import sieve_tray_manual as manual

# the result line rides stdout as UTF-8: the Windows pipes answer
# with the legacy codepage unless the child pins the encoding
sys.stdout.reconfigure(encoding="utf-8")

directory, language = manual.resolve_manual_dir("en", manual.manual_base())
missing = tray.distribution_self_check()
print("JSON" + json.dumps({
    "en_language": language,
    "en_count": len(manual.load_chapters(directory)),
    "missing": missing,
}, ensure_ascii=False))
"""


def test_dm_t13_installed_wheel_answers_self_check_ok(dm_wheel_path,
                                                      tmp_path):
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(dm_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the scripts run with the venv folder as their working directory,
    # so an empty sys.path entry resolves to site-packages only (the
    # repository tree must not shadow the installed module)
    proc = subprocess.run(
        [str(py), "-c", _DM_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["en_language"] == "en"
    assert out["en_count"] == 37
    assert out["missing"] == []
    # the installed console script answers the same check (the
    # sieve-tray entry point rides main's dispatch lane)
    if sys.platform.startswith("win"):
        return  # the console-script lane rides the Windows CI runs
    exe = venv_dir / "bin" / "sieve-tray"
    proc = subprocess.run(
        [str(exe), "--self-check"], capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "self-check ok" in proc.stdout


_DM_FROZEN_ENTRY = """\
import sys
from sieve_tray import _gate_main
sys.exit(_gate_main(["--self-check"]))
"""


def _pyinstaller_available():
    import importlib.util
    return importlib.util.find_spec("PyInstaller") is not None


def _windows():
    return sys.platform.startswith("win")


@pytest.mark.skipif(not _pyinstaller_available(),
                    reason="PyInstaller is not installed here")
def test_dm_t14_frozen_replica_answers_self_check_ok(tmp_path):
    """A small replica entry built the way the release builds the app
    (the whole manual directory, the icon, the sample directories)
    answers the distribution self-check headlessly with
    ``self-check ok``."""
    dist = tmp_path / "dist"
    work = tmp_path / "build"
    entry = tmp_path / "dist_replica.py"
    entry.write_text(_DM_FROZEN_ENTRY, encoding="utf-8")
    separator = ";" if _windows() else ":"
    add_data = [
        str(REPO_ROOT / "manual") + separator + "manual",
        str(REPO_ROOT / "assets" / "icon.png") + separator + "assets",
    ]
    for name in ("gate", "cohort", "note_templates", "notes_sample"):
        add_data.append(str(REPO_ROOT / "samples" / name)
                        + separator + "samples/" + name)
    argv = [sys.executable, "-m", "PyInstaller", "--noconfirm",
            "--onefile", "--distpath", str(dist),
            "--workpath", str(work), "--specpath", str(tmp_path),
            "--paths", str(REPO_ROOT)]
    for lane in add_data:
        argv += ["--add-data", lane]
    argv += ["--name", "dist-replica", str(entry)]
    build = subprocess.run(argv, capture_output=True, encoding="utf-8",
                           cwd=str(REPO_ROOT),
                           env=dict(os.environ, PYTHONIOENCODING="utf-8",
                                    PYTHONUTF8="1"))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    app = dist / ("dist-replica.exe" if _windows() else "dist-replica")
    assert app.is_file(), str(list(dist.iterdir()))
    proc = subprocess.run(
        [str(app)], capture_output=True, encoding="utf-8", timeout=300,
        cwd=str(tmp_path),
        env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "self-check ok" in proc.stdout


def _require_qt():
    """Skip (not error) where a usable Qt is missing."""
    try:
        import PySide6.QtWidgets  # noqa: F401
    except ImportError:
        pytest.skip("PySide6.QtWidgets unusable in this environment")


def test_dm_t15_english_chapters_show_no_notice(tmp_path, monkeypatch):
    """The design value's quiet branch: an English screen reading the
    English chapters shows the page without the one-line notice."""
    _require_qt()
    import sieve_tray_gui as gui
    base = tmp_path / "manual"
    (base / "en").mkdir(parents=True)
    _write_chapter(base / "en", "introduction.md", "Introduction", "",
                   "The English fixture chapter.", 1, "body")
    monkeypatch.setattr(manual, "manual_base", lambda: base)
    page = gui.ManualPage("en")
    try:
        page.show()
        assert page._manual_language == "en"
        assert page.chapter_count() == 1
        assert not page.manual_notice_label.isVisible()
        assert page.manual_notice_label.text() == ""
    finally:
        page.deleteLater()
