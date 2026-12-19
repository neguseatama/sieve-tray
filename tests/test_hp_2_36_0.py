"""The 2.36.0 help page: the purpose cards, the pure question search,
the structural checks, the real clicks and the bundling lanes.

The pure layer (sieve_tray_help) is measured against the design
values: the ranked sections of the real bundled manual for the ja and
the en questions, the tie-break by the chapter's order and the
section's appearance order, the floor (the meaningless string finds
nothing), the empty input and the two languages' separation.  The
structural check ties the card registration to the page table, the
two languages' sentences and the chapters' coverage.  The GUI tests
click the real page: a card moves to its page, Enter builds the
answer cards, "Open this chapter" brings the manual's section up, and
the zero-hit screen keeps the cards.  The bundling lanes prove the
help module and the two help chapters travel in the wheel.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import venv
import zipfile
from fractions import Fraction
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _replace_text, _require_qt  # noqa: E402

import sieve_tray  # noqa: E402
import sieve_tray_gui as gui  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
import sieve_tray_editor as editor  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from sieve_tray_storage import Storage  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

JA_DIR = REPO_ROOT / "manual" / "ja"
EN_DIR = REPO_ROOT / "manual" / "en"

# the screen words the help feature carries, in both languages - the
# screen, the README lines and the help chapters never name the page
# a conversational agent (the closed wording the tests pin below)
_HELP_I18N_KEYS = (
    "help_tab", "help_tip", "help_intents_caption",
    "help_search_placeholder", "help_search_button",
    "help_results_caption", "help_not_found", "help_open_chapter",
    "help_open_page",
)
# the word-level patterns: the fullwidth pair rides the plain list,
# the Latin pair is word-bounded so ordinary words never trip it
_HELP_FORBIDDEN_WORDS = ("チャットボット", "chatbot", "Chatbot",
                         "ＡＩ", "bot")
_HELP_FORBIDDEN_PATTERN = re.compile(r"\bAI\b|\bAi\b|\bai\b")


def _load_chapters(directory):
    return {c["chapter_id"]: c for c in manual.load_chapters(directory)}


def _window(tmp_path: Path, lang="ja"):
    """The real main window with its own temp storage."""
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


def _write_chapter(directory: Path, name: str, title: str, page: str,
                   summary: str, order: int, body: str) -> None:
    front = ("---\n"
             "title: %s\n"
             "page: %s\n"
             "summary: %s\n"
             "order: %d\n"
             "---\n") % (title, page, summary, order)
    (directory / name).write_text(front + body, encoding="utf-8")


# ---------------------------------------------------------------------------
# HP-T01..T03: the pure layer
# ---------------------------------------------------------------------------

def test_hp_t01_chapter_sections_and_the_excerpt_cut(tmp_path):
    directory = tmp_path / "manual-fixture"
    directory.mkdir()
    _write_chapter(directory, "a.md", "Alpha", "x", "the alpha chapter",
                   1,
                   "## What it can do\n\n"
                   "The first sentence ends here. The second one ends "
                   "too. A third stays out of the excerpt.\n\n"
                   "## How to use it\n\n"
                   "1. The steps ride list lines. The cut takes the "
                   "first two sentence ends.\n"
                   "2. A deeper ### line stays inside the body.\n")
    chapters = manual.load_chapters(directory)
    sections = help_mod.chapter_sections(chapters[0])
    assert [s["heading"] for s in sections] == ["What it can do",
                                                "How to use it"]
    # the deeper heading level stays inside its section's body
    assert "### line" in sections[1]["body"]
    assert len(sections) == 2
    # the excerpt carries the body's own first sentences, nothing
    # reworded, and the third sentence stays out
    body = sections[0]["body"].strip()
    excerpt = help_mod.section_excerpt(body)
    assert excerpt in body
    assert excerpt.endswith("The second one ends too.")
    assert "A third stays out" not in excerpt
    # the constants keep their exact rational shape
    assert isinstance(help_mod.HELP_MATCH_MIN, Fraction)
    assert help_mod.HELP_HEAD_WEIGHT > help_mod.HELP_BODY_WEIGHT


def test_hp_t02_the_questions_rank_the_manuals_own_sections():
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    # the design values: the top answer's chapter, per question
    cases = (
        ("ja", ja, "マスキング", "mask"),
        ("ja", ja, "PDF 分割", "pdf"),
        ("ja", ja, "OCR", "ocr"),
        ("en", en, "split a pdf", "pdf"),
        ("en", en, "mask personal names", "mask"),
    )
    for lang, chapters, query, want in cases:
        answers = help_mod.help_answers(query, chapters, lang)
        assert answers, (lang, query)
        assert answers[0]["page"] == want, (lang, query, answers[0])
        assert len(answers) <= help_mod.HELP_ANSWER_LIMIT
        for answer in answers:
            assert isinstance(answer["score"], Fraction)
            assert answer["score"] >= help_mod.HELP_MATCH_MIN
    # the measured ranking: the personal-information question reads
    # the gate chapter first - the gate chapter's own sentences carry
    # the words, and the masking chapter's text talks about hiding
    # without the personal-information wording.  The purpose card
    # carries the intent itself; the answer cards stay the manual's
    # own words.
    answers = help_mod.help_answers("個人情報を隠したい", ja, "ja")
    assert answers[0]["page"] == "gate", answers[0]
    # the excerpt is the section body's own text (verbatim, in the
    # chapter the answer names)
    by_id = _load_chapters(JA_DIR)
    for answer in answers:
        chapter = by_id[answer["chapter_id"]]
        body = help_mod.chapter_sections(chapter)[
            answer["section_index"]]["body"]
        assert answer["excerpt"] in body
    # the same question builds the same answers
    again = help_mod.help_answers("個人情報を隠したい", ja, "ja")
    assert again == answers


def test_hp_t03_ranking_ties_floor_and_the_empty_input(tmp_path):
    directory = tmp_path / "manual-ties"
    directory.mkdir()
    # two chapters with the same section text: the tie-break reads the
    # chapter's own order; the late chapter repeats the section twice,
    # so the section's appearance order breaks that tie too
    _write_chapter(directory, "late.md", "Late", "later", "late chapter",
                   9,
                   "## Same heading\n\nshared words here\n\n"
                   "## Same heading\n\nshared words here\n")
    _write_chapter(directory, "early.md", "Early", "earlier",
                   "early chapter", 2,
                   "## Same heading\n\nshared words here\n")
    chapters = manual.load_chapters(directory)
    answers = help_mod.help_answers("shared words", chapters, "en")
    assert [(a["chapter_id"], a["section_index"]) for a in answers] == [
        ("early", 0), ("late", 0), ("late", 1)]
    # the answer list stays at the limit
    assert len(answers) == help_mod.HELP_ANSWER_LIMIT
    # a meaningless string finds nothing; the empty input searches
    # nothing either
    assert help_mod.help_answers("zzzzqqqq", chapters, "en") == ()
    assert help_mod.help_answers("", chapters, "en") == ()
    assert help_mod.help_answers("   ", manual.load_chapters(JA_DIR),
                                 "ja") == ()
    # one matched pair of letters is not an answer (the raw hit floor)
    directory2 = tmp_path / "manual-thin"
    directory2.mkdir()
    _write_chapter(directory2, "t.md", "Title", "tp", "the title chapter",
                   1, "## Head\n\nab cd ef gh\n")
    thin = manual.load_chapters(directory2)
    assert help_mod.help_answers("ab", thin, "en") == ()


def test_hp_t04_intent_registration_ties_to_the_pages():
    intents = help_mod.HELP_INTENTS
    assert 8 <= len(intents) <= 12
    ids = [i["id"] for i in intents]
    assert len(set(ids)) == len(ids)
    page_keys = [d["key"] for d in gui.PAGE_DEFS if d["kind"] == "page"]
    for intent in intents:
        assert intent["page"] in page_keys, intent["id"]
        for lang in ("ja", "en"):
            assert intent[lang].strip(), intent["id"]
        # the sentences are the cards' own words, never the key
        assert intent["ja"] != intent["id"] and intent["en"] != intent["id"]
        assert intent["ja"] != intent["en"]
    # every registered page is reachable: a card carries it, or its
    # chapter does
    chapters = manual.load_chapters(JA_DIR)
    card_pages = {i["page"] for i in intents}
    for key in page_keys:
        assert key in card_pages or \
            manual.chapter_for_page(chapters, key) is not None, key
    # the registration row: the help page closes the sidebar after
    # the manual page, reads only, carries no drop fields
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("sanitize_history") + 1] == "manual"
    assert keys[keys.index("manual") + 1] == "help"
    assert keys[-1] == "help"
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "help")
    assert d["name_key"] == "help_tab" and d["tip_key"] == "help_tip"
    assert d["icon"] == "search"
    assert "folder_input" not in d and "file_exts" not in d
    assert d["key"] not in gui._COUNTED_PAGES
    assert d["key"] not in [k for _title, card in gui.START_CARDS
                            for k in card]
    # the manual page's registration ties the chapter coverage to the
    # table (the self-check reads the same tuple)
    assert manual.PAGE_KEYS == tuple(page_keys)
    # the help page never joins the drop candidates
    import tempfile
    folder = Path(tempfile.mkdtemp()) / "drop-folder"
    folder.mkdir()
    assert all(candidate[0] != "help"
               for candidate in gui.drop_candidates([folder]))


def test_hp_t05_screen_words_complete_and_close():
    for lang in ("en", "ja"):
        for key in _HELP_I18N_KEYS:
            assert tr(lang, key) != key, (lang, key)
    # the help feature's own texts name no conversational agent: the
    # screen strings and the two help chapters stay inside the closed
    # wording
    texts = []
    for lang in ("en", "ja"):
        for key in _HELP_I18N_KEYS:
            texts.append(tr(lang, key))
        for directory in (JA_DIR, EN_DIR):
            chapter = directory / "help.md"
            assert chapter.is_file(), chapter
            texts.append(chapter.read_text(encoding="utf-8"))
    for text in texts:
        for word in _HELP_FORBIDDEN_WORDS:
            assert word not in text, word
        assert _HELP_FORBIDDEN_PATTERN.search(text) is None
    # the intent sentences stay inside the same wording
    for intent in help_mod.HELP_INTENTS:
        for lang in ("ja", "en"):
            for word in _HELP_FORBIDDEN_WORDS:
                assert word not in intent[lang], (intent["id"], word)
            assert _HELP_FORBIDDEN_PATTERN.search(intent[lang]) is None
    # the intent rows keep the registration order, per language
    rows = help_mod.intent_rows("ja")
    assert [r[0] for r in rows] == [i["id"] for i in help_mod.HELP_INTENTS]
    assert rows[0][1] == help_mod.HELP_INTENTS[0]["ja"]


def test_hp_t06_the_anchors_and_the_section_fragment():
    text = "# A heading\n\nbody\n\n## 結果の読み方\n\n- one\n- two\n\n" \
           "## ヒント\n\ntip body\n"
    out = editor.render_preview(text, {"broken_links": []})
    html = help_mod.inject_section_anchors(out["html"])
    # the heading tags carry the anchor ids, in the document order the
    # renderer's heading list carries
    assert html.count('id="sieve-sec-') == len(out["headings"])
    for index in range(1, len(out["headings"]) + 1):
        assert ('id="sieve-sec-%d"' % index) in html
    assert help_mod.section_fragment(out["headings"], "結果の読み方") \
        == "sieve-sec-2"
    assert help_mod.section_fragment(out["headings"], "no such") is None
    assert help_mod.section_fragment(out["headings"], "") is None
    # the real manual chapter: the fragment finds the section the help
    # answer names, and the injected html stays deterministic
    ja = manual.load_chapters(JA_DIR)
    by_id = _load_chapters(JA_DIR)
    mask = by_id["mask"]
    out2 = editor.render_preview(mask["body"], {"broken_links": []})
    html2 = help_mod.inject_section_anchors(out2["html"])
    assert html2 == help_mod.inject_section_anchors(out2["html"])
    answers = help_mod.help_answers("マスキング", ja, "ja")
    fragment = help_mod.section_fragment(out2["headings"],
                                         answers[0]["heading"])
    assert fragment is not None
    assert ("id=\"%s\"" % fragment) in html2


# ---------------------------------------------------------------------------
# HP-T07..T09: the real page, the real clicks
# ---------------------------------------------------------------------------

def test_hp_t07_gui_cards_question_and_the_zero_hit_screen(tmp_path):
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("help")
        page = win.help_page
        assert win.pages.currentWidget() is page
        assert len(page.help_intent_buttons) == \
            len(help_mod.HELP_INTENTS)
        assert page.help_intent_buttons["hide_personal"].text() == \
            "個人情報を隠したい"
        # the sidebar row carries the page name and the search icon
        row = win._sidebar_row_of("help")
        assert row >= 0 and not win.sidebar.item(row).icon().isNull()
        # a real click on the masking card moves to the masking page
        button = page.help_intent_buttons["hide_personal"]
        _click(QApplication.instance(), button)
        assert _pump(lambda: win.pages.currentWidget()
                     is win._page_widgets["mask"])
        # back to the help page: the question line answers with cards
        win._select_page("help")
        _replace_text(QApplication.instance(), page.help_search_edit,
                      "マスキング")
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: len(page.help_answer_cards)
                     == help_mod.HELP_ANSWER_LIMIT)
        first = page.help_answer_cards[0]
        assert first["chapter_id"] == "mask"
        assert page.help_not_found_label.isVisible() is False
        # the meaningless string shows the one-line notice and keeps
        # the purpose cards
        _replace_text(QApplication.instance(), page.help_search_edit,
                      "zzzzqqqq")
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: page.help_not_found_label.isVisible())
        assert page.help_not_found_label.text() == tr("ja",
                                                       "help_not_found")
        assert len(page.help_answer_cards) == 0
        for intent_id, button in page.help_intent_buttons.items():
            assert button.isVisibleTo(page), intent_id
        # a blank line searches nothing: neither answers nor notice
        # (the real keyboard path: select all, delete)
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_A,
                       Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Delete)
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: not page.help_not_found_label.isVisible())
        assert len(page.help_answer_cards) == 0
    finally:
        win.close()


def test_hp_t08_gui_open_chapter_and_page_buttons(tmp_path):
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("help")
        page = win.help_page
        _replace_text(QApplication.instance(), page.help_search_edit,
                      "PDF 分割")
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: len(page.help_answer_cards) > 0)
        first = page.help_answer_cards[0]
        assert first["chapter_id"] == "pdf"
        # the answer carries both buttons: the chapter opens at the
        # section, the page moves
        assert first["page_btn"] is not None
        _click(QApplication.instance(), first["open_btn"])
        assert _pump(lambda: win.pages.currentWidget()
                     is win.manual_page)
        listing = win.manual_page.manual_chapter_list
        assert win.manual_page._shown[listing.currentRow()][
            "chapter_id"] == "pdf"
        assert win.manual_page._last_section == first["heading"]
        pane = win.manual_page.manual_preview
        if pane._viewer is not None:
            # the offline viewer loaded the chapter with the section's
            # own fragment (the heading's anchor id)
            chapter = win.manual_page._shown[listing.currentRow()]
            out = editor.render_preview(
                chapter["body"], {"broken_links": []})
            want = help_mod.section_fragment(out["headings"],
                                             first["heading"])
            assert pane._viewer._named_fragment == want
        # the page button moves to the chapter's own screen
        win._select_page("help")
        _click(QApplication.instance(), first["page_btn"])
        assert _pump(lambda: win.pages.currentWidget()
                     is win._page_widgets["pdf"])
    finally:
        win.close()


def test_hp_t09_gui_english_screen_and_the_palette_candidate(tmp_path):
    _require_qt()
    win = _window(tmp_path, lang="en")
    try:
        win.show()
        win._select_page("help")
        page = win.help_page
        # the cards read the English sentences, in the registration
        # order
        rows = help_mod.intent_rows("en")
        assert page.help_intent_buttons[rows[0][0]].text() == rows[0][1]
        assert page.help_intent_buttons["split_merge_pdf"].text() == \
            "Split or merge PDF files"
        # the English question answers with the English chapter: the
        # top answer names the pdf chapter, and no Japanese character
        # rides any answer label
        _replace_text(QApplication.instance(), page.help_search_edit,
                      "split a pdf")
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: len(page.help_answer_cards) > 0)
        assert page.help_answer_cards[0]["chapter_id"] == "pdf"
        ja_char = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
        # the answer frames' own labels carry no Japanese characters
        for card in page.help_answer_cards:
            for label in card["frame"].findChildren(QLabel):
                assert ja_char.search(label.text()) is None, label.text()
        # the manual page of an English screen reads the English
        # chapters: the chapter the answer opens is the English one
        first = page.help_answer_cards[0]
        _click(QApplication.instance(), first["open_btn"])
        assert _pump(lambda: win.pages.currentWidget()
                     is win.manual_page)
        assert win.manual_page._manual_language == "en"
        assert not win.manual_page.manual_notice_label.isVisible()
        # the quick-jump palette lists the help page: typing its name
        # narrows to the page row
        palette = gui.QuickJumpPalette(win)
        try:
            palette.jump_edit.setText("help")
            palette._rebuild()
            rows = [palette.jump_list.item(i)
                    for i in range(palette.jump_list.count())]
            picked = [r for r in rows
                      if r.data(Qt.ItemDataRole.UserRole)
                      and r.data(Qt.ItemDataRole.UserRole)[0] == "page"
                      and r.data(Qt.ItemDataRole.UserRole)[1] == "help"]
            assert picked, "the help page is not a palette candidate"
        finally:
            palette.deleteLater()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# HP-T10..T12: the self-check, the wheel and the frozen lanes
# ---------------------------------------------------------------------------

def test_hp_t10_self_check_answers_ok_and_reports_the_breaks(
        tmp_path, monkeypatch):
    # the real tree answers with nothing missing
    assert sieve_tray.distribution_self_check() == []
    rc = sieve_tray._gate_main(["--self-check"])
    assert rc == 0
    # an intent whose page is not on the table prints its id
    broken = list(help_mod.HELP_INTENTS)
    broken[0] = dict(broken[0], page="no-such-page")
    monkeypatch.setattr(help_mod, "HELP_INTENTS", tuple(broken))
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    missing = help_mod.self_check_missing(ja, en)
    assert broken[0]["id"] in [name[len("help: "):] for name in missing
                               if name.startswith("help: ")], missing
    monkeypatch.undo()
    # a question lane that misses its chapter prints the lane's name
    broken_manual = list(manual.PAGE_KEYS)
    monkeypatch.setattr(manual, "PAGE_KEYS", tuple(broken_manual))
    ja_off = tuple(dict(c, page="nowhere") if c["chapter_id"] == "mask"
                   else c for c in ja)
    missing = help_mod.self_check_missing(ja_off, en)
    assert "help: answers ja" in missing, missing
    assert "help: answers en" not in missing, missing


_COPY_IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.egg-info", "dist", "build", ".venv",
    "_build")


@pytest.fixture(scope="module")
def hp_wheel_path(tmp_path_factory):
    """Build the wheel once for the bundling tests (the ME-T07 way)."""
    source = tmp_path_factory.mktemp("hp-tree")
    copy = source / "repo"
    shutil.copytree(REPO_ROOT, copy, ignore=_COPY_IGNORE)
    dist = tmp_path_factory.mktemp("hp-wheel-dist")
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


def test_hp_t11_wheel_bundles_the_help_module_and_chapters(hp_wheel_path):
    with zipfile.ZipFile(hp_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_help.py" in names
    ja = [n for n in names if n.startswith("manual/ja/")
          and n.endswith(".md")]
    en = [n for n in names if n.startswith("manual/en/")
          and n.endswith(".md")]
    assert len(ja) == 32 and "manual/ja/help.md" in ja
    assert len(en) == 32 and "manual/en/help.md" in en


_HP_WHEEL_SCRIPT = """\
import json
import sys

import sieve_tray as tray
import sieve_tray_help as help_mod
import sieve_tray_manual as manual

sys.stdout.reconfigure(encoding="utf-8")

ja = manual.load_chapters(manual.default_manual_dir())
en_dir = manual.manual_base() / "en"
en = manual.load_chapters(en_dir)
ja_top = help_mod.help_answers("マスキング", ja, "ja")[0]
en_top = help_mod.help_answers("split a pdf", en, "en")[0]
missing = tray.distribution_self_check()
print("JSON" + json.dumps({
    "ja_page": ja_top["page"],
    "ja_excerpt": ja_top["excerpt"],
    "en_page": en_top["page"],
    "intents": len(help_mod.HELP_INTENTS),
    "missing": missing,
}, ensure_ascii=False))
"""


def test_hp_t12_installed_wheel_answers_the_questions(hp_wheel_path,
                                                      tmp_path):
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(hp_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _HP_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["ja_page"] == "mask"
    assert out["en_page"] == "pdf"
    assert out["intents"] == len(help_mod.HELP_INTENTS)
    assert out["missing"] == []
    # the installed console script answers the same check
    if sys.platform.startswith("win"):
        return  # the console-script lane rides the Windows CI runs
    exe = venv_dir / "bin" / "sieve-tray"
    proc = subprocess.run(
        [str(exe), "--self-check"], capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "self-check ok" in proc.stdout
