"""sieve_tray_help.py - the help page's pure layer.

The help page finds a screen by what the reader wants to do: the
purpose cards (the registered intents below) move straight to their
page, and a typed question answers with sections of the bundled
manual itself - the answer's excerpt is the section body's own text,
nothing is generated and nothing outside the app is contacted.

Everything here is pure and mechanical, and it answers without Qt
(the distribution self-check reads this module headlessly):

- ``HELP_INTENTS`` is the one registration table of the purpose
  cards: the id, the Japanese and the English sentence, and the page
  the card moves to.  The order of the table is the order of the
  cards on the screen.  The cards join the question search: a
  question that meets a card's sentence answers with the card's
  page's chapter, at the chapter's first section.
- ``chapter_sections`` splits one chapter's body into its ``##``
  sections (the heading and the body under it, in appearance order).
- ``section_excerpt`` returns the section body's first sentences,
  the body's own text, cut after a fixed sentence count.
- ``help_answers`` scores the question against every section of the
  chapters the caller hands in, with exact rational numbers, and
  returns the ranked answers.  A Japanese (non-ASCII) question
  matches character pairs; an English question matches word units
  (a question word meets the manual words that start with it), so a
  random string's weak pair matches stay out of the English answers.
  The same input always builds the same answers; nothing here reads
  the clock, the network or a file.

The vocabulary of the answers is the manual's own words.  The
searched language is the chapters' language: the caller passes the
chapters of the screen's language (the same chapters the manual page
reads), so a Japanese screen never returns an English section and an
English screen never returns a Japanese one.  The ``locale`` argument
carries that screen language; it rides the signature so the call
states what it searched.
"""
from __future__ import annotations

import re
import unicodedata
from fractions import Fraction

import sieve_tray_manual as manual

# the scoring constants: a heading match weighs twice a body match,
# and the ratio of the weighted matched grams to the question's grams
# must reach the floor for an answer to come back at all.  The raw
# matched gram count also carries its own floor, so a short question
# cannot ride one stray pair of letters into an answer.  The floor is
# 1/2: a match that rides character pairs alone (the weak matches a
# random string picks up inside long text) stays below it, while the
# design questions clear it with room to spare.
HELP_HEAD_WEIGHT = 2
HELP_BODY_WEIGHT = 1
HELP_MATCH_MIN = Fraction(1, 2)
HELP_MIN_HITS = 2

# the English question lane: a folded question made of ASCII letters
# and digits answers on word units instead of character pairs - a
# question word hits a manual word that starts with it (the question
# stem "mask" meets the manual's "Masking" and "Masked"), the heading
# words weigh twice the body words, and the same two floors apply.
# Word-unit matching keeps the weak pair-only matches out of the
# English answers.
_HELP_EN_CHARS = re.compile(r"[a-z0-9]+")
HELP_EN_HEAD_WEIGHT = 2
HELP_EN_BODY_WEIGHT = 1
HELP_EN_MATCH_MIN = Fraction(1, 2)
HELP_EN_MIN_HITS = 2

# the answer cards: at most three, the excerpt cut after two
# sentence ends and never longer than the character cap (the cap is
# a prefix cut, the text itself stays the body's own)
HELP_ANSWER_LIMIT = 3
HELP_EXCERPT_SENTENCES = 2
HELP_EXCERPT_MAX_CHARS = 320

# the anchor prefix of the manual preview's headings: the help page's
# "open this chapter" loads the chapter with the section's own
# fragment, and the heading element carries the id
SECTION_ANCHOR_PREFIX = "sieve-sec-"

# the purpose cards (the one registration table): the id, the two
# languages' sentences and the page of the card, in the cards' own
# fixed order.  The pages are the GUI's registration-table keys; the
# structural test ties every page here to the table, and the
# self-check repeats the look on the distribution.
HELP_INTENTS = (
    {"id": "hand_off_check", "page": "gate",
     "ja": "人に渡す前に確認したい",
     "en": "Check a folder before handing it over"},
    {"id": "hide_personal", "page": "mask",
     "ja": "個人情報を隠したい",
     "en": "Hide personal information"},
    {"id": "hide_word_info", "page": "mask",
     "ja": "Word 文書のコメントや作成者の情報を消したい",
     "en": "Remove the comments and the author information of a "
           "Word document"},
    {"id": "anonymize_table", "page": "crowd",
     "ja": "表を匿名化したい",
     "en": "Anonymize a table"},
    {"id": "match_tables", "page": "crowd",
     "ja": "公開する表と手元の表を突き合わせたい",
     "en": "Match a published table against your own table"},
    {"id": "split_merge_pdf", "page": "pdf",
     "ja": "PDF を分けたい・つなげたい",
     "en": "Split or merge PDF files"},
    {"id": "scan_to_text", "page": "ocr",
     "ja": "スキャンした紙を文字にしたい",
     "en": "Turn scanned pages into text"},
    {"id": "export_note", "page": "export_site",
     "ja": "ノートを書き出したい",
     "en": "Export notes"},
    {"id": "run_code", "page": "scratch",
     "ja": "コードを試しに動かしたい",
     "en": "Run a code snippet"},
    {"id": "check_run_record", "page": "history",
     "ja": "処理の記録を確かめたい",
     "en": "Look up the record of a run"},
    {"id": "tidy_names", "page": "rename",
     "ja": "ファイルの名前をそろえたい",
     "en": "Tidy up file names"},
    {"id": "remove_metadata", "page": "clean",
     "ja": "ファイルの付随情報を消したい",
     "en": "Strip file metadata"},
    {"id": "write_note", "page": "editor",
     "ja": "ノートを書きたい",
     "en": "Write a note"},
    {"id": "read_notes", "page": "notes",
     "ja": "ノートを読みたい",
     "en": "Browse notes"},
    # 2.52.0 (the calendar tab's year display)
    {"id": "see_year_calendar", "page": "notes",
     "ja": "vault の年間カレンダーを見たい",
     "en": "See a vault's yearly calendar"},
    # 2.39.0 (the Compare Versions page)
    {"id": "compare_versions", "page": "compare_versions",
     "ja": "文書の新旧を比べたい",
     "en": "Compare two versions of a document"},
    # 2.40.0 (the property features)
    {"id": "edit_properties", "page": "editor",
     "ja": "ノートのプロパティを編集したい",
     "en": "Edit the properties of a note"},
    {"id": "find_property_variants", "page": "explore_notes",
     "ja": "プロパティの表記ゆれを探したい",
     "en": "Find the spelling variants of a property"},
    # 2.41.0 (the diagrams and the math in the write screen; the cards
    # point at the write screen - the fences and the formulas are the
    # note's own body, and the 図と数式 chapter answers the searches)
    {"id": "draw_diagram", "page": "editor",
     "ja": "図を描きたい",
     "en": "Draw a diagram"},
    {"id": "write_math", "page": "editor",
     "ja": "数式を書きたい",
     "en": "Write math"},
    # 2.43.0 (the saved searches; the cards point at the explore
    # screen - the tab and the three save entries answer the searches)
    {"id": "save_a_search", "page": "explore_notes",
     "ja": "検索を保存したい",
     "en": "save a search"},
    {"id": "rerun_a_search", "page": "explore_notes",
     "ja": "同じ条件でまた探したい",
     "en": "saved searches"},
    # 2.44.0 (the note tables; the cards point at the explore screen -
    # the fifth tab answers the searches)
    {"id": "make_note_table", "page": "explore_notes",
     "ja": "ノートを表にしたい",
     "en": "Make a table of the notes"},
    {"id": "list_note_properties", "page": "explore_notes",
     "ja": "プロパティを一覧にしたい",
     "en": "List the properties in one table"},
    {"id": "export_a_table", "page": "explore_notes",
     "ja": "CSVに書き出したい",
     "en": "Export notes to CSV"},
)

# the section head of the manual's chapters: the ``##`` lines carry
# the sections (a deeper level stays inside its section's body)
_SECTION_HEAD = re.compile(r"^## (.+)$")

# the sentence ends of the excerpt cut: the Japanese full stops end a
# sentence, and a Latin dot counts when blank or text end follows (a
# dot inside a name like `receipt.json` does not)
_SENTENCE_END = re.compile(r"[。．]|\.(?=\s|$)")

# the heading tags of the rendered preview (the renderer emits them
# bare, and every other ``<`` in the document is escaped)
_HEADING_TAG = re.compile(r"<h([1-6])>")


def intent_rows(locale) -> tuple:
    """The purpose cards for one screen language: ``(id, text, page)``
    in the registration order.  The locale reads as the screen's own
    word (``ja`` / ``en``); a word outside the table's languages is a
    broken registration and raises."""
    locale = str(locale)
    return tuple((intent["id"], intent[locale], intent["page"])
                 for intent in HELP_INTENTS)


def chapter_sections(chapter) -> tuple:
    """One chapter's sections: ``({"heading", "body"}, ...)`` in
    appearance order.  A section opens at a ``##`` heading line and
    carries the lines under it up to the next section (a deeper
    heading level stays in the body).  The heading is the line's own
    text with the marks shaved; the body keeps the chapter's own
    lines, and nothing here edits either."""
    sections = []
    heading = None
    body_lines = []
    for line in str(chapter["body"]).split("\n"):
        match = _SECTION_HEAD.match(line)
        if match is not None:
            if heading is not None:
                sections.append({"heading": heading,
                                 "body": "\n".join(body_lines)})
            heading = match.group(1).strip()
            body_lines = []
        elif heading is not None:
            body_lines.append(line)
    if heading is not None:
        sections.append({"heading": heading,
                         "body": "\n".join(body_lines)})
    return tuple(sections)


def section_excerpt(body, sentence_count=HELP_EXCERPT_SENTENCES,
                    max_chars=HELP_EXCERPT_MAX_CHARS) -> str:
    """The section body's first sentences, the body's own text: the
    leading blank lines stay out, the cut falls after the sentence
    ends (the Japanese full stops, and a Latin dot when blank or text
    end follows), and the character cap truncates the prefix when the
    sentences run past it.  Nothing is reworded."""
    lines = str(body).split("\n")
    start = 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    block = "\n".join(lines[start:])
    ends = 0
    cut = None
    for match in _SENTENCE_END.finditer(block):
        ends += 1
        if ends >= sentence_count:
            cut = match.end()
            break
    excerpt = block if cut is None else block[:cut]
    return excerpt.strip()[:max_chars].rstrip()


def _match_key(text) -> str:
    """The match key of one text: the palette fold (NFKC, then
    casefold), so the letter case and the full/half-width shapes fold
    away the same way on the question and on the sections."""
    return unicodedata.normalize("NFKC", str(text)).casefold()


def _char_grams(text) -> frozenset:
    """The character 2-gram set of the folded text with the blanks
    taken out.  The blanks sit differently in a typed question and in
    a manual sentence, so both sides drop them before the grams are
    cut - the same treatment on both sides keeps the sets
    comparable."""
    compact = "".join(_match_key(text).split())
    return frozenset(compact[i:i + 2]
                     for i in range(len(compact) - 1))


def _word_units(text) -> frozenset:
    """The word-unit set of the folded text: the runs of ASCII letters
    and digits.  The English lane matches on these instead of the
    character pairs."""
    return frozenset(_HELP_EN_CHARS.findall(_match_key(text)))


def _is_english_question(folded) -> bool:
    """True when the folded question is made of ASCII letters, digits
    and blanks only - the shape the word lane can answer."""
    return bool(folded.strip()) and all(
        ("a" <= ch <= "z") or ("0" <= ch <= "9") or ch.isspace()
        for ch in folded)


def _question_lane(question, locale) -> "_Lane":
    """The lane one question runs on.  The word lane serves the
    English screen's natural-language questions - a folded question of
    ASCII letters and digits that carries more than one word; every
    other question (the Japanese screen's questions, one-word lookups
    like an acronym, anything with non-ASCII letters) runs the
    character-pair lane.  A folded question of exactly one non-ASCII
    character runs the pair lane's own single-character form (2.41.0):
    the pairs cannot exist, so the one character matches by its own
    membership and the floor needs its one unit (a screen word like 図
    reaches the chapter that names it)."""
    english = (str(locale).strip().lower() == "en"
               and _is_english_question(question)
               and len(_word_units(question)) > 1)
    compact = "".join(question.split())
    single = (not english and len(compact) == 1)
    return _Lane(english, single=single)


class _Lane:
    """One question's match lane: the question's match set, the set
    builder for the section texts, and the two weights.  The gram lane
    (the default, and every question with non-ASCII letters) cuts
    character pairs; the word lane (a folded question of ASCII letters
    and digits) matches question words against the manual words that
    start with them; the single-character form matches the one
    character by its own membership."""

    def __init__(self, english, single=False):
        self.english = bool(english)
        self.single = bool(single)

    def question_set(self, question) -> frozenset:
        if self.english:
            return _word_units(question)
        if self.single:
            compact = "".join(question.split())
            return frozenset(compact)
        return _char_grams(question)

    def text_set(self, text) -> frozenset:
        if self.english:
            return _word_units(text)
        return _char_grams(text)

    def hits(self, qset, text) -> int:
        """The matched units of one text.  On the word lane a question
        word hits when a manual word starts with it (the stem
        "mask" meets "Masking"), so the pair direction flips: the
        manual words are matched against each question word."""
        if self.english:
            units = _HELP_EN_CHARS.findall(_match_key(text))
            return sum(1 for unit in set(qset)
                       if any(u.startswith(unit) for u in units))
        if self.single:
            compact = "".join(_match_key(text).split())
            char = next(iter(set(qset)))
            return 1 if char in compact else 0
        return len(qset & self.text_set(text))

    @property
    def head_weight(self) -> int:
        return HELP_EN_HEAD_WEIGHT if self.english else HELP_HEAD_WEIGHT

    @property
    def body_weight(self) -> int:
        return HELP_EN_BODY_WEIGHT if self.english else HELP_BODY_WEIGHT

    @property
    def match_min(self) -> Fraction:
        return HELP_EN_MATCH_MIN if self.english else HELP_MATCH_MIN

    @property
    def min_hits(self) -> int:
        if self.single:
            # the one character is the whole question - its own match
            # is the floor (the pair lane's two units cannot exist)
            return 1
        return HELP_EN_MIN_HITS if self.english else HELP_MIN_HITS


def help_answers(query, chapters, locale) -> tuple:
    """The answers for one typed question, ranked.

    ``chapters`` carries the manual's chapters of the screen's
    language (the loader's dicts, the same tuples the manual page and
    the quick-jump palette read).  ``locale`` is the screen language
    the question was typed in; the answers come back in the chapters'
    language, so the caller's choice of chapters is what keeps a
    Japanese screen free of English sections.

    Every section of every chapter scores once: the question's match
    units (the character 2-grams of the fold above, or the word units
    of the English lane) meet the section's heading units and body
    units, the heading matches count the heading weight and the body
    matches the body weight, and the score is the weighted matched
    units divided by the question's unit count - an exact
    ``Fraction``, no floating point anywhere.  A section answers only
    when its raw matched unit count reaches ``HELP_MIN_HITS`` and its
    score reaches ``HELP_MATCH_MIN`` (the English lane's own floors).

    The purpose cards join the search: each card's sentence in the
    screen language scores like a heading, and a card that clears the
    floors answers with its destination page's chapter - the answer
    opens the chapter's first section, the manual's own words.  A
    card's answer and the chapter's own first-section answer are one
    answer (the higher score stays).

    Sections of one chapter that match at the same strength stand in
    the chapter's reading order, and the chapter's first section - the
    one that names what the chapter can do - carries the chapter's
    best score, so the similar-strength matches meet the chapter at
    its first section first.

    The ranking is the score descending, ties by the chapter's own
    ``order`` ascending, then by the section's appearance order; at
    most ``HELP_ANSWER_LIMIT`` answers come back, each one
    ``{"chapter_id", "page", "chapter_title", "chapter_order",
    "section_index", "heading", "excerpt", "score"}`` - the excerpt
    is ``section_excerpt`` of the section body, the score the
    section's own ``Fraction``.  An empty or blank-only question
    answers with nothing (the screen keeps the purpose cards).  The
    same inputs always build the same answers.
    """
    question = _match_key(query).strip()
    if not question:
        return ()
    lane = _question_lane(question, locale)
    q_units = lane.question_set(question)
    total = len(q_units)
    if total == 0:
        return ()
    answers = []
    for chapter in chapters or ():
        title = str(chapter["title"])
        order = int(chapter["order"])
        for index, section in enumerate(chapter_sections(chapter)):
            heading = str(section["heading"])
            head_hits = lane.hits(q_units, title + " " + heading)
            body_hits = lane.hits(q_units, section["body"])
            hits = head_hits + body_hits
            if hits < lane.min_hits:
                continue
            score = Fraction(lane.body_weight * body_hits
                             + lane.head_weight * head_hits, total)
            if score < lane.match_min:
                continue
            answers.append({
                "chapter_id": chapter["chapter_id"],
                "page": chapter["page"],
                "chapter_title": title,
                "chapter_order": order,
                "section_index": index,
                "heading": heading,
                "excerpt": section_excerpt(section["body"]),
                "score": score,
            })
    # the purpose cards: one registration row per card, scored like a
    # heading on the same lane; a passing card answers with its page's
    # chapter's first section
    page_chapters = {}
    for chapter in chapters or ():
        if chapter.get("page"):
            page_chapters.setdefault(str(chapter["page"]), chapter)
    for intent in HELP_INTENTS:
        sentence = str(intent.get(str(locale)) or "")
        card_hits = lane.hits(q_units, sentence)
        if card_hits < lane.min_hits:
            continue
        card_score = Fraction(lane.head_weight * card_hits, total)
        if card_score < lane.match_min:
            continue
        chapter = page_chapters.get(str(intent["page"]))
        if chapter is None:
            continue
        sections = chapter_sections(chapter)
        if not sections:
            continue
        first = sections[0]
        answers.append({
            "chapter_id": chapter["chapter_id"],
            "page": chapter["page"],
            "chapter_title": str(chapter["title"]),
            "chapter_order": int(chapter["order"]),
            "section_index": 0,
            "heading": str(first["heading"]),
            "excerpt": section_excerpt(first["body"]),
            "score": card_score,
        })
    # one answer per chapter and section (a card's answer merges into
    # the chapter's own first-section answer when both cleared the
    # floors - the higher score stays)
    merged = {}
    for answer in answers:
        key = (answer["chapter_id"], answer["section_index"])
        kept = merged.get(key)
        if kept is None or answer["score"] > kept["score"]:
            merged[key] = answer
    answers = list(merged.values())
    # the chapter's first section carries the chapter's best score, so
    # the similar-strength matches of one chapter meet the chapter at
    # its first section first
    by_chapter = {}
    for answer in answers:
        by_chapter.setdefault(answer["chapter_id"], []).append(answer)
    for group in by_chapter.values():
        best = max(answer["score"] for answer in group)
        for answer in group:
            if answer["section_index"] == 0:
                answer["score"] = best
    answers.sort(key=lambda a: (-a["score"], a["chapter_order"],
                                a["section_index"]))
    return tuple(answers[:HELP_ANSWER_LIMIT])


def inject_section_anchors(html) -> str:
    """The rendered chapter with one anchor id on every heading: the
    Nth heading tag of the document carries ``sieve-sec-N`` (the same
    order the renderer's heading list carries), so a fragment can
    bring one section up.  The tags themselves stay as they are."""
    counter = 0

    def _add(match):
        nonlocal counter
        counter += 1
        return '<h%s id="%s%d">' % (match.group(1),
                                    SECTION_ANCHOR_PREFIX, counter)

    return _HEADING_TAG.sub(_add, html)


def section_fragment(headings, heading_text):
    """The fragment id of the section whose heading reads
    ``heading_text``, or ``None`` when the chapter carries no such
    heading.  ``headings`` is the renderer's own ``[(level, title)]``
    in document order - the same order the anchors are injected in."""
    target = str(heading_text or "").strip()
    if not target:
        return None
    for index, (_level, title) in enumerate(headings, start=1):
        if str(title).strip() == target:
            return "%s%d" % (SECTION_ANCHOR_PREFIX, index)
    return None


def self_check_missing(ja_chapters, en_chapters) -> list:
    """The help lane of the distribution self-check: the missing
    names, one per line, names only (no body text, no user paths).

    Every intent's page resolves in the registration the manual
    covers, both languages carry every intent's sentence, and the
    representative questions reach their chapters (the Japanese one
    to the masking chapter, the English one to the PDF chapter).  The
    question lanes run only when the caller's chapter tuples carry
    chapters - a distribution whose manual is already reported
    missing is not reported twice."""
    missing = []
    page_keys = set(manual.PAGE_KEYS)
    seen = set()
    for intent in HELP_INTENTS:
        iid = str(intent["id"])
        if iid in seen:
            missing.append("help: %s" % iid)
        seen.add(iid)
        if intent["page"] not in page_keys:
            missing.append("help: %s" % iid)
        for lang in ("ja", "en"):
            if not str(intent.get(lang) or "").strip():
                missing.append("help: %s" % iid)
    if ja_chapters:
        answers = help_answers("マスキング", ja_chapters, "ja")
        if not answers or answers[0]["page"] != "mask":
            missing.append("help: answers ja")
    if en_chapters:
        answers = help_answers("split a pdf", en_chapters, "en")
        if not answers or answers[0]["page"] != "pdf":
            missing.append("help: answers en")
    return missing
