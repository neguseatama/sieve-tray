"""The 2.35.0 English manual: the chapters that mirror the Japanese
ones, their structural parity, their screen words and their bundling.

The English chapters live next to the Japanese ones with the same
file names, the same ``page`` and ``order`` values, and one English
heading per Japanese heading - a Japanese-only update with a lagging
English chapter falls in the parity tests below.  The screen words
the chapters carry (page names, button labels, menu items) are never
copied into this file: the tests read them from the English i18n
strings and ask for their presence in the chapters.  The English
bodies carry no Japanese characters; a name quoted from a screen may
ride the declared exception list in the test.  The bundling lane
installs the wheel in a fresh venv and answers the self-check, which
inspects the English chapters since this version.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import sieve_tray  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

EN_DIR = REPO_ROOT / "manual" / "en"
JA_DIR = REPO_ROOT / "manual" / "ja"

# the English headings of the four standard sections every chapter
# carries, in the Japanese chapters' order (start adds Quick jump
# before Tips, mirroring the Japanese chapter)
EN_SECTIONS = ("What it can do", "How to use it", "Reading the results",
               "Tips")
EN_START_SECTION = "Quick jump"

# the screen names quoted inside the English chapters that themselves
# carry Japanese characters.  Empty today: every screen word the
# chapters quote reads in English.  A quoted screen name that carries
# Japanese belongs here, spelled exactly as the chapter carries it.
_QUOTED_SCREEN_NAMES = ()

# the buttons, menu items and field labels the chapters name, one
# tuple of i18n keys per chapter id - the tests read the English
# strings from these keys and ask for them in the chapters
SCREEN_WORDS = {
    "introduction": ("manual_tab",),
    "start": ("start_card_before_ai", "start_card_compare",
              "start_card_tidy", "start_card_notes", "start_card_records",
              "start_drop_all_label", "start_drop_some_label",
              "start_drop_hint", "palette_menu_action"),
    "gate": ("gate_run_button", "gate_verify_button", "gate_same_value",
             "gate_selfcheck_button"),
    "crowd": ("crowd_inspect_button", "crowd_config_label",
              "crowd_dry_run_button", "crowd_keygen_button",
              "crowd_verify_title",
              # 2.37.0: the external-table matching's own words
              "crowd_match_title", "crowd_match_run"),
    "mask": ("mask_folder_wide_run_button",
             # 2.37.0: the Word document masking's own words
             "mask_docx_run_button", "mask_keep_properties",
             "mask_keep_comments"),
    "doc": ("run_scan", "flagged_only",
            # 2.37.0: the office observation's own words
            "detail_office_section"),
    "cohort": ("cohort_base_label", "cohort_run_button",
               "cohort_verify_button"),
    "text": ("run_scan",),
    "code": ("run_scan",),
    "audit": ("run_scan",),
    "table_diff": ("table_diff_a_label", "table_diff_b_label"),
    "compare_versions": ("compare_versions_run", "compare_versions_export",
                         "compare_versions_load_review"),
    "rename": ("rename_run_button", "rename_apply_cb",
               "rename_no_paths_cb"),
    "normalize": ("normalize_check",),
    "pdf": ("pdf_input_pick", "pdf_op_split", "pdf_op_merge",
            "pdf_op_rotate"),
    "ocr": ("ocr_input_pick", "ocr_stop"),
    "editor": ("editor_menu_open_file", "editor_goto_link",
               "editor_preview_menu", "editor_rename_button",
               "editor_open_window_button", "editor_html_button",
               "editor_convert_button", "editor_html_browser_button"),
    "notes": ("notes_overview_tab", "notes_findings_tab",
              "notes_tasks_tab", "notes_graph_tab", "notes_tags_tab",
              "notes_plan_tab", "notes_check_markdown",
              "aliases_resolve_cb", "notes_check_attachments",
              "notes_check_duplicates"),
    "pack": ("pack_run_button", "pack_verify_button"),
    "reply_check": ("reply_run_button",),
    "export_site": ("export_site_confirm_button", "export_site_run_button",
                    "export_theme_default", "export_theme_dark",
                    "export_theme_print"),
    "slides": ("slides_browser_button", "slides_run_button",
               "slides_open_notes_button"),
    "attachments": ("editor_attachments_button", "notes_check_attachments"),
    "scratch": ("scratch_run", "scratch_stdin_label"),
    "manifest": ("manifest_run_button", "manifest_verify_page_cb"),
    "history": ("history_clear",),
    "sanitize_history": ("sanitize_history_clear",),
    "help": ("help_search_button", "help_open_chapter",
             "help_open_page"),
}

_JAPANESE = re.compile(
    r"[\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def _load_chapters(directory):
    return {c["chapter_id"]: c for c in manual.load_chapters(directory)}


def _page_name_keys():
    """{page key: i18n name key} read out of the GUI's registration
    table (the constant-valued fields of PAGE_DEFS, parsed from the
    source so this module stays free of the GUI extras)."""
    source = (REPO_ROOT / "sieve_tray_gui.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", None) == "PAGE_DEFS" for t in node.targets):
            defs = {}
            for entry in node.value.elts:
                if not isinstance(entry, ast.Dict):
                    continue
                fields = {}
                for key, value in zip(entry.keys, entry.values):
                    if (isinstance(key, ast.Constant)
                            and isinstance(value, ast.Constant)):
                        fields[key.value] = value.value
                if (fields.get("kind") == "page" and "key" in fields
                        and "name_key" in fields):
                    defs[fields["key"]] = fields["name_key"]
            return defs
    raise AssertionError("PAGE_DEFS not found in sieve_tray_gui.py")


def _english_page_name(name_key):
    """The English page name with the counted form's ``({n})`` tail
    taken off - the chapters name the page, never the count."""
    name = tr("en", name_key)
    return name[:-len(" ({n})")] if name.endswith(" ({n})") else name


def _wikilinks(body):
    out = []
    for line in body.split("\n"):
        out.extend(target for _s, _e, target in editor.line_wikilinks(line))
    return out


def _require_qt():
    """Skip (not error) where a usable Qt is missing."""
    try:
        import PySide6.QtWidgets  # noqa: F401
    except ImportError:
        pytest.skip("PySide6.QtWidgets unusable in this environment")


# ---------------------------------------------------------------------------
# ME-T01..T04: the structural parity of the two chapter sets
# ---------------------------------------------------------------------------

def test_me_t01_chapter_sets_and_frontmatter_parity():
    ja = _load_chapters(JA_DIR)
    en = _load_chapters(EN_DIR)
    assert set(ja) == set(en), sorted(set(ja) ^ set(en))
    assert len(en) == 36
    for cid, chapter in en.items():
        assert chapter["page"] == ja[cid]["page"], cid
        assert chapter["order"] == ja[cid]["order"], cid
        assert chapter["title"] and chapter["summary"], cid
    # every registered page keeps its English chapter, and the page
    # values stay inside the registration
    pages = {c["page"] for c in en.values()}
    for key in manual.PAGE_KEYS:
        assert key in pages, key
    for cid, chapter in en.items():
        assert chapter["page"] == "" or chapter["page"] in manual.PAGE_KEYS
    # the two standalone chapters stay standalone, in the reading
    # order's first two seats
    ordered = sorted(en.values(), key=lambda c: (c["order"], c["title"]))
    assert [c["chapter_id"] for c in ordered[:2]] == ["introduction",
                                                      "reading-results"]
    assert ordered[0]["page"] == "" and ordered[1]["page"] == ""
    # the reading order carries every order exactly once
    orders = [c["order"] for c in ordered]
    assert orders == list(range(1, 37))


def test_me_t02_heading_counts_match_the_japanese_chapters():
    ja = _load_chapters(JA_DIR)
    en = _load_chapters(EN_DIR)
    for cid, chapter in en.items():
        ja_heads = re.findall(r"^## (.+)$", ja[cid]["body"], re.M)
        en_heads = re.findall(r"^## (.+)$", chapter["body"], re.M)
        assert len(en_heads) == len(ja_heads), (cid, en_heads)
        for section in EN_SECTIONS:
            assert ("## " + section) in chapter["body"], (cid, section)
        if cid == "start":
            assert ("## " + EN_START_SECTION) in chapter["body"]
    # the wikilinks stay a one-to-one mirror: the same targets in the
    # same chapter, so a chapter link reads the same chapter in both
    # languages
    for cid, chapter in en.items():
        assert sorted(_wikilinks(chapter["body"])) == \
            sorted(_wikilinks(ja[cid]["body"])), cid
        for target in _wikilinks(chapter["body"]):
            assert target in en, (cid, target)


def test_me_t03_no_japanese_characters_in_the_english_chapters():
    """The English bodies carry no Japanese characters.  A screen
    name quoted from a screen may carry its own spelling - the
    exception list above declares them, and the check takes each
    declared name out before the scan."""
    en = _load_chapters(EN_DIR)
    for cid, chapter in en.items():
        text = "\n".join((chapter["title"], chapter["summary"],
                          chapter["body"]))
        for name in _QUOTED_SCREEN_NAMES:
            text = text.replace(name, "")
        hit = _JAPANESE.search(text)
        assert hit is None, (cid, hit.group(0) if hit else "")


def test_me_t04_screen_words_match_the_english_strings():
    """The screen words the chapters name read exactly as the English
    i18n strings: every page chapter carries its page's English name,
    the Probe chapter carries the English screen wording in its title,
    and every mapped button, menu item and field label appears in its
    chapter."""
    en = _load_chapters(EN_DIR)
    name_keys = _page_name_keys()
    assert set(name_keys) == set(manual.PAGE_KEYS)
    for cid, chapter in en.items():
        if not chapter["page"]:
            continue
        name = _english_page_name(name_keys[chapter["page"]])
        text = "\n".join((chapter["title"], chapter["summary"],
                          chapter["body"]))
        assert name in text, (cid, name)
    probe = en["probe"]
    assert probe["title"] == _english_page_name("probe_tab")
    for cid, keys in SCREEN_WORDS.items():
        chapter = en[cid]
        text = "\n".join((chapter["title"], chapter["summary"],
                          chapter["body"]))
        for key in keys:
            word = tr("en", key)
            assert word in text, (cid, key, word)


# ---------------------------------------------------------------------------
# ME-T05..T08: the resolution, the screen and the bundling
# ---------------------------------------------------------------------------

def test_me_t05_resolution_on_this_tree():
    """The real tree answers the resolution order with the English
    directory for the English and unknown locales, and with the
    Japanese one for the Japanese locale."""
    base = manual.manual_base()
    directory, language = manual.resolve_manual_dir("en", base)
    assert language == "en"
    assert directory == base / "en"
    directory, language = manual.resolve_manual_dir("fr", base)
    assert language == "en"
    directory, language = manual.resolve_manual_dir("ja", base)
    assert language == "ja"
    assert directory == base / "ja"


def test_me_t06_english_screen_reads_the_english_chapters(tmp_path):
    """The manual page of an English screen loads the English
    chapters of this tree and shows no language notice."""
    _require_qt()
    import sieve_tray_gui as gui
    page = gui.ManualPage("en")
    try:
        page.show()
        assert page._manual_language == "en"
        assert page.chapter_count() == 36
        assert not page.manual_notice_label.isVisible()
        assert page.manual_notice_label.text() == ""
    finally:
        page.deleteLater()


_COPY_IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.egg-info", "dist", "build", ".venv",
    "_build")


@pytest.fixture(scope="module")
def me_wheel_path(tmp_path_factory):
    """Build the wheel once from this tree, the way the release
    builds it."""
    source = tmp_path_factory.mktemp("me-tree")
    copy = source / "repo"
    shutil.copytree(REPO_ROOT, copy, ignore=_COPY_IGNORE)
    dist = tmp_path_factory.mktemp("me-wheel-dist")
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


_ME_WHEEL_SCRIPT = """\
import json
import sys

import sieve_tray as tray
import sieve_tray_manual as manual

sys.stdout.reconfigure(encoding="utf-8")

directory, language = manual.resolve_manual_dir("en", manual.manual_base())
chapters = manual.load_chapters(directory)
missing = tray.distribution_self_check()
print("JSON" + json.dumps({
    "en_language": language,
    "en_count": len(chapters),
    "en_pages": sorted(c["page"] for c in chapters),
    "missing": missing,
}, ensure_ascii=False))
"""


def test_me_t07_wheel_bundles_the_english_chapters(me_wheel_path,
                                                   tmp_path):
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(me_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _ME_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["en_language"] == "en"
    assert out["en_count"] == 36
    # the four standalone chapters carry an empty page, the 32 page
    # chapters carry one registered page each
    assert out["en_pages"] == ["", "", "", ""] + sorted(manual.PAGE_KEYS)
    # the self-check inspects the English chapters: an installed wheel
    # answers with nothing missing
    assert out["missing"] == []


def test_me_t08_palette_rows_carry_the_english_chapters():
    """The quick-jump palette's pure rows serve the English chapters
    on an English screen: the chapter kind rides the English title and
    the not-found row reads the English label."""
    _require_qt()
    import sieve_tray_gui as gui
    pages = tuple(
        (d["key"],
         tr("en", d["name_key"], n=0) if d["key"] in gui._COUNTED_PAGES
         else tr("en", d["name_key"]),
         tr("en", d["tip_key"]))
        for d in gui.PAGE_DEFS if d.get("kind") == "page")
    chapters = tuple(manual.load_chapters(EN_DIR))
    rows = gui.palette_rows("distribution", pages, chapters, (), (),
                            tr("en", "palette_not_found"))
    kinds = [r[0] for r in rows]
    assert "chapter" in kinds
    first_page = rows[0]
    assert first_page[0] == "page" and first_page[1] == "probe"
    chapter_rows = [r for r in rows if r[0] == "chapter"]
    assert any(r[1] == "probe" and r[2] == "Measure response distribution"
               for r in chapter_rows)
    # an input that matches nothing answers the one English not-found
    # row, and it is not selectable
    rows = gui.palette_rows("zzz-no-such-word", pages, chapters, (), (),
                            tr("en", "palette_not_found"))
    assert rows == (("none", "", tr("en", "palette_not_found"), ""),)


# ---------------------------------------------------------------------------
# ME-T09: the public-text watch covers the English chapters
# ---------------------------------------------------------------------------

def test_me_t09_public_text_watch_over_the_english_chapters():
    spec = importlib.util.spec_from_file_location(
        "check_public_text", REPO_ROOT / "tools" / "check_public_text.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for path in sorted(EN_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        findings = module.scan_text(text, test_numbers=True, dates=True)
        assert findings == [], (path.name, findings)
