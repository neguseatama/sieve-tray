"""sieve_tray_manual.py - the bundled manual's loader and pure helpers.

The manual page reads the Markdown chapter files that travel inside
the package (``manual/<language>/*.md`` - every language subdirectory
under ``manual/`` rides the wheel and the frozen app).  This module
keeps every decision pure and mechanical: resolve the language
directory, read a directory, parse the closed frontmatter shape,
sort, filter.  Nothing here writes, and nothing here reaches the
network.

Chapter shape (the closed frontmatter keys):

    ---
    title: the chapter title
    page:  the page id the chapter documents (empty for the two
           standalone chapters)
    summary: one line about the chapter
    order: the chapter's position (an integer)
    ---

    the body, Markdown

A chapter file that misses a key, carries a key outside the closed
set, or whose ``order`` does not read as an integer raises
``ValueError`` with the word ``bad_chapter`` - the vocabulary the
tests and the page's notice share.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# the closed frontmatter key set, in the order the files carry them
CHAPTER_KEYS = ("title", "page", "summary", "order")

# the registered page keys the manual covers, in the sidebar order the
# GUI's registration table carries them (the two standalone chapters
# - the introduction and the reading guide - sit outside this tuple).
# The GUI's table stays the richer source; the structural test ties
# the two lists together, so a page key can only appear here together
# with its registration.
PAGE_KEYS = (
    "start", "gate", "crowd", "mask", "doc", "cohort", "text",
    "code", "audit", "table_diff", "compare_versions", "rename",
    "clean", "normalize", "pdf", "ocr", "editor", "notes",
    "explore_notes", "pack",
    "reply_check", "export_site", "slides", "attachments", "scratch",
    "manifest", "draw", "probe",
    # 2.53.0: the Session & Memory page rides between the records
    # group's last page and the history group
    "memory", "history", "sanitize_history",
    "manual", "help",
)


def manual_base() -> Path:
    """The bundled ``manual`` directory (the language subdirectories'
    parent) in the three layouts: next to this module in the source
    tree and in an installed wheel, and ``sys._MEIPASS/manual`` in the
    frozen app (the whole directory arrives through the
    ``--add-data`` lane)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "manual"
    return Path(__file__).resolve().parent / "manual"


def default_manual_dir() -> Path:
    """The Japanese manual directory - the app's home language and
    the fallback the resolution order ends at."""
    return manual_base() / "ja"


def resolve_manual_dir(locale, base) -> tuple:
    """The manual directory a UI locale reads, with the fallback
    order: the locale's language first, then ``en``, then ``ja`` - the
    first directory that exists wins.  The locale reads as its
    language code (``ja-JP`` and ``ja_JP`` both read as ``ja``; an
    empty or unknown locale falls straight to ``en`` then ``ja``).

    Returns ``(path, language)`` - the language is the directory name
    that answered, so the page can show its one-line notice when a
    non-Japanese screen ends up reading the Japanese chapters.  A
    ``base`` that carries no language directory at all raises
    ``ValueError`` with the word ``manual_missing``."""
    base = Path(base)
    language = str(locale or "").strip().lower().replace("_", "-").split("-")[0]
    for candidate in ([language] if language else []) + ["en", "ja"]:
        directory = base / candidate
        if directory.is_dir():
            return directory, candidate
    raise ValueError(
        "manual_missing: %s carries no language directory" % base)


def _parse_chapter(text: str, filename: str) -> dict:
    """One chapter file's frontmatter fields and body.

    The shape is strict and closed: the file opens with ``---``, the
    key lines carry exactly the keys of ``CHAPTER_KEYS`` (no key twice,
    none missing), ``order`` reads as an integer, and a closing ``---``
    ends the block.  Anything else raises ``ValueError`` carrying the
    word ``bad_chapter``."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(
            "bad_chapter: %s: the frontmatter block does not open with "
            "---" % filename)
    fields = {}
    body_start = None
    for index in range(1, len(lines)):
        stripped = lines[index].strip()
        if stripped == "---":
            body_start = index + 1
            break
        if not stripped:
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            raise ValueError(
                "bad_chapter: %s: the line %r carries no key" % (filename,
                                                                 stripped))
        key = key.strip()
        if key not in CHAPTER_KEYS:
            raise ValueError(
                "bad_chapter: %s: the key %r is outside the closed set"
                % (filename, key))
        if key in fields:
            raise ValueError(
                "bad_chapter: %s: the key %r appears twice" % (filename,
                                                               key))
        fields[key] = value.strip()
    if body_start is None:
        raise ValueError(
            "bad_chapter: %s: the frontmatter block does not close with "
            "---" % filename)
    missing = [key for key in CHAPTER_KEYS if key not in fields]
    if missing:
        raise ValueError(
            "bad_chapter: %s: the key %r is missing"
            % (filename, missing[0]))
    try:
        order = int(fields["order"])
    except ValueError:
        raise ValueError(
            "bad_chapter: %s: the order %r is not an integer"
            % (filename, fields["order"]))
    return {
        "title": fields["title"],
        "page": fields["page"],
        "summary": fields["summary"],
        "order": order,
        "body": "\n".join(lines[body_start:]),
    }


def load_chapters(manual_dir) -> tuple:
    """The chapters of the manual directory, in reading order.

    The order is ``order`` ascending, ties broken by ``title``.  Each
    chapter is a dict with ``chapter_id`` (the file name without the
    extension), ``title``, ``page``, ``summary``, ``order`` and
    ``body``.  The directory listing decides which files belong (the
    exact spellings, so a case-insensitive file system cannot inject a
    near-miss name), and a chapter file that breaks the closed shape
    raises ``ValueError`` with the word ``bad_chapter``."""
    directory = Path(manual_dir)
    names = sorted(name for name in os.listdir(directory)
                   if name.endswith(".md"))
    chapters = []
    for name in names:
        text = (directory / name).read_text(encoding="utf-8")
        chapter = _parse_chapter(text, name)
        chapter = dict(chapter, chapter_id=name[:-len(".md")])
        chapters.append(chapter)
    chapters.sort(key=lambda c: (c["order"], c["title"]))
    return tuple(chapters)


def chapter_for_page(chapters, page_id):
    """The chapter whose ``page`` is ``page_id``, or ``None``."""
    for chapter in chapters:
        if chapter["page"] == page_id:
            return chapter
    return None


def search_chapters(chapters, query) -> tuple:
    """The chapters whose title, summary or body carries the query.

    The match is a substring and the case does not matter; an empty or
    blank-only query answers every chapter.  The chapters come back in
    the order the argument carries them."""
    needle = (query or "").casefold().strip()
    if not needle:
        return tuple(chapters)
    picked = []
    for chapter in chapters:
        haystack = "\n".join((chapter["title"], chapter["summary"],
                              chapter["body"])).casefold()
        if needle in haystack:
            picked.append(chapter)
    return tuple(picked)
