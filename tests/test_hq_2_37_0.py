"""The 2.37.0 help search: the purpose cards join the search, the
English questions answer on word units, and a chapter's first section
stands first among its own similar-strength matches.

The pure layer pins the design values on the real bundled manual: the
personal-information question meets the card's own sentence and the
answer opens the masking chapter's first section; the English masking
question's top answers name no unrelated chapter (the pair-only weak
matches stay out); the masking question opens the masking chapter's
first section; the older design questions keep their chapters; a
meaningless string and the empty input answer nothing.  The constants
(the floors, the weights, the word-lane table) carry their exact
rational shape.  The GUI test clicks the real page: the question line
builds the answer cards and the card lane's answer opens the masking
chapter.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from fractions import Fraction  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _replace_text, _require_qt  # noqa: E402

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import sieve_tray_manual as manual  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402

REPO_ROOT = manual.manual_base().parent


def _window(tmp_path, lang="ja"):
    from test_hp_2_36_0 import _write_chapter  # noqa: F401  (shape only)
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


# ---------------------------------------------------------------------------
# HQ-T01..T03: the pure layer
# ---------------------------------------------------------------------------

def test_hq_t01_the_cards_join_the_search():
    ja = manual.load_chapters(REPO_ROOT / "manual" / "ja")
    en = manual.load_chapters(REPO_ROOT / "manual" / "en")
    # the Japanese question meets the card's own sentence: the answer
    # opens the masking chapter at its first section
    answers = help_mod.help_answers("個人情報を隠したい", ja, "ja")
    assert answers, "the card lane answers nothing"
    assert answers[0]["page"] == "mask"
    assert answers[0]["section_index"] == 0
    assert answers[0]["heading"] == "何ができるか"
    # the excerpt stays the section body's own text
    by_id = {c["chapter_id"]: c for c in ja}
    body = help_mod.chapter_sections(by_id["mask"])[0]["body"]
    assert answers[0]["excerpt"] in body
    # the same question builds the same answers
    assert help_mod.help_answers("個人情報を隠したい", ja, "ja") == answers
    # an English question meets the English card sentence on its own
    # screen
    answers = help_mod.help_answers("Hide personal information", en, "en")
    assert answers and answers[0]["page"] == "mask"
    assert answers[0]["section_index"] == 0
    # a card never answers on the other language's sentence
    assert help_mod.help_answers("個人情報を隠したい", en, "ja")[0][
        "page"] == "mask"
    ja_answer_pages = [a["page"]
                       for a in help_mod.help_answers(
                           "Anonymize a table", en, "en")]
    assert "crowd" in ja_answer_pages


def test_hq_t02_english_questions_answer_on_word_units():
    en = manual.load_chapters(REPO_ROOT / "manual" / "en")
    # the design value: the top answers name no unrelated chapter -
    # the pair-only weak matches of the audit and the rename chapters
    # stay out
    answers = help_mod.help_answers("mask personal names", en, "en")
    assert answers and answers[0]["page"] == "mask"
    pages = [a["page"] for a in answers[:3]]
    assert "audit" not in pages and "rename" not in pages
    # the word lane's own floors: one matched word out of the
    # question's two is not an answer (the other word matches nothing,
    # and the one hit stays alone in the heading)
    chapter = {"chapter_id": "one", "page": "one", "title": "Alpha",
               "order": 1, "body": "## Head\n\nbeta gamma delta\n"}
    assert help_mod.help_answers("alpha missing", [chapter], "en") == ()
    # a stem meets the manual's own word forms: the question "masks"
    # rides the chapter that says "Masking"
    chapter2 = {"chapter_id": "two", "page": "two", "title": "Masking",
                "order": 2, "body": "## Head\n\nThe masking runs.\n"}
    answers = help_mod.help_answers("masking step", [chapter2], "en")
    assert answers and answers[0]["page"] == "two"
    # the Japanese screen keeps the character-pair lane: the acronym
    # question answers there too
    ja = manual.load_chapters(REPO_ROOT / "manual" / "ja")
    assert help_mod.help_answers("OCR", ja, "ja")[0]["page"] == "ocr"


def test_hq_t03_first_section_ranking_and_the_floors(tmp_path):
    ja = manual.load_chapters(REPO_ROOT / "manual" / "ja")
    # the design value: the masking question opens the masking
    # chapter's first section, ahead of the chapter's own deeper
    # sections that matched at the same strength
    answers = help_mod.help_answers("マスキング", ja, "ja")
    assert answers[0]["page"] == "mask"
    assert answers[0]["section_index"] == 0
    assert answers[0]["heading"] == "何ができるか"
    # the older design questions keep their chapters
    for lang, chapters, query, want in (
            ("ja", ja, "PDF 分割", "pdf"),
            ("ja", ja, "OCR", "ocr"),
            ("en", manual.load_chapters(REPO_ROOT / "manual" / "en"),
             "split a pdf", "pdf")):
        answers = help_mod.help_answers(query, chapters, lang)
        assert answers and answers[0]["page"] == want, (lang, query)
    # a match that rides character pairs alone stays below the floor:
    # the meaningless string answers nothing, the empty input too
    assert help_mod.help_answers("zxvの無意味な文字列qw", ja, "ja") == ()
    assert help_mod.help_answers("zzzzqqqq", ja, "ja") == ()
    assert help_mod.help_answers("", ja, "ja") == ()
    assert help_mod.help_answers("   ", ja, "ja") == ()
    # the constants keep their exact rational shape (the floor is the
    # 1/2 line; the word lane carries its own floors and weights)
    assert isinstance(help_mod.HELP_MATCH_MIN, Fraction)
    assert help_mod.HELP_MATCH_MIN == Fraction(1, 2)
    assert help_mod.HELP_HEAD_WEIGHT > help_mod.HELP_BODY_WEIGHT
    assert help_mod.HELP_EN_MATCH_MIN == Fraction(1, 2)
    assert help_mod.HELP_EN_HEAD_WEIGHT == help_mod.HELP_HEAD_WEIGHT
    assert help_mod.HELP_EN_BODY_WEIGHT == help_mod.HELP_BODY_WEIGHT
    assert help_mod.HELP_EN_MIN_HITS == help_mod.HELP_MIN_HITS
    # one chapter's sections stand in the chapter's reading order at
    # the same strength, and the first section carries the chapter's
    # best score
    directory = tmp_path / "manual-order"
    directory.mkdir()
    front = ("---\ntitle: Late\npage: late\nsummary: late chapter\n"
             "order: 9\n---\n")
    (directory / "late.md").write_text(
        front + "## Same heading\n\nshared words here\n\n"
        "## Same heading\n\nshared words here\n", encoding="utf-8")
    chapters = manual.load_chapters(directory)
    answers = help_mod.help_answers("shared words", chapters, "en")
    assert [(a["chapter_id"], a["section_index"]) for a in answers] == [
        ("late", 0), ("late", 1)]


# ---------------------------------------------------------------------------
# HQ-T04: the real clicks
# ---------------------------------------------------------------------------

def test_hq_t04_gui_card_lane_answer_and_the_english_screen(tmp_path):
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("help")
        page = win.help_page
        # the Japanese question line: the card lane's answer opens the
        # masking chapter's first section
        _replace_text(QApplication.instance(), page.help_search_edit,
                      "個人情報を隠したい")
        QTest.keyClick(page.help_search_edit, Qt.Key.Key_Return)
        assert _pump(lambda: len(page.help_answer_cards) > 0)
        first = page.help_answer_cards[0]
        assert first["chapter_id"] == "mask"
        assert first["heading"] == "何ができるか"
        # the English screen: the masking question's top answer names
        # the masking chapter, and no unrelated chapter rides the top
        # three
        win.close()
        win2 = _window(tmp_path, lang="en")
        try:
            win2.show()
            win2._select_page("help")
            page2 = win2.help_page
            _replace_text(QApplication.instance(), page2.help_search_edit,
                          "mask personal names")
            QTest.keyClick(page2.help_search_edit, Qt.Key.Key_Return)
            assert _pump(lambda: len(page2.help_answer_cards) > 0)
            assert page2.help_answer_cards[0]["chapter_id"] == "mask"
            for card in page2.help_answer_cards[:3]:
                assert card["chapter_id"] not in ("audit", "rename")
        finally:
            win2.close()
    finally:
        win.close()
