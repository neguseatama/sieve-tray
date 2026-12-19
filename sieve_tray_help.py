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
  cards on the screen.
- ``chapter_sections`` splits one chapter's body into its ``##``
  sections (the heading and the body under it, in appearance order).
- ``section_excerpt`` returns the section body's first sentences,
  the body's own text, cut after a fixed sentence count.
- ``help_answers`` scores the question against every section of the
  chapters the caller hands in, with exact rational numbers, and
  returns the ranked answers.  The same input always builds the same
  answers; nothing here reads the clock, the network or a file.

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
# cannot ride one stray pair of letters into an answer.
HELP_HEAD_WEIGHT = 2
HELP_BODY_WEIGHT = 1
HELP_MATCH_MIN = Fraction(1, 4)
HELP_MIN_HITS = 2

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
    {"id": "anonymize_table", "page": "crowd",
     "ja": "表を匿名化したい",
     "en": "Anonymize a table"},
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


def help_answers(query, chapters, locale) -> tuple:
    """The answers for one typed question, ranked.

    ``chapters`` carries the manual's chapters of the screen's
    language (the loader's dicts, the same tuples the manual page and
    the quick-jump palette read).  ``locale`` is the screen language
    the question was typed in; the answers come back in the chapters'
    language, so the caller's choice of chapters is what keeps a
    Japanese screen free of English sections.

    Every section of every chapter scores once: the question's
    character 2-grams (after the fold above) match the section's
    heading grams and body grams, the heading matches count the
    heading weight and the body matches the body weight, and the
    score is the weighted matched grams divided by the question's
    gram count - an exact ``Fraction``, no floating point anywhere.
    A section answers only when its raw matched gram count reaches
    ``HELP_MIN_HITS`` and its score reaches ``HELP_MATCH_MIN``.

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
    q_grams = _char_grams(question)
    total = len(q_grams)
    if total == 0:
        return ()
    answers = []
    for chapter in chapters or ():
        title = str(chapter["title"])
        order = int(chapter["order"])
        for index, section in enumerate(chapter_sections(chapter)):
            heading = str(section["heading"])
            head_grams = _char_grams(title + " " + heading)
            body_grams = _char_grams(section["body"])
            head_hits = len(q_grams & head_grams)
            body_hits = len(q_grams & body_grams)
            hits = head_hits + body_hits
            if hits < HELP_MIN_HITS:
                continue
            score = Fraction(HELP_BODY_WEIGHT * body_hits
                             + HELP_HEAD_WEIGHT * head_hits, total)
            if score < HELP_MATCH_MIN:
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
