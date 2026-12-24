"""
sieve_tray_export_html.py - the pure model layer of the 2.15.0 math
rendering and the table of contents on the HTML export lanes, and the
2.16.0 note-embed expansion: the checkboxes' engine arguments, the
math and embed-expand count rows of the export returns, and the
editor's browser check folder.

The same contract as sieve_tray_export_site.py and sieve_tray_rename.py:
every value the page shows is a verbatim piece of a sieve_notes public
return value - the functions below only reshape the returned dicts into
rows and i18n keys, they never compute a new value, never add a word to
the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The reason words ride the engine's own
``MATHML_REASON_WORDS`` at call time - Tray carries no copy of them.
"""

import inspect
import shutil
from pathlib import Path
from urllib.parse import quote

import sieve_notes

from sieve_tray_selection import call_args as selection_call_args

# the browser check folder under the tray's own store (outside every
# vault): one fixed place per note, reused with overwrite, swept at
# startup
BROWSER_CHECK_DIR_NAME = "browser-check"


def math_reason_words():
    """The engine's own closed reason list (the display keys below are
    complete against it)."""
    return tuple(sieve_notes.MATHML_REASON_WORDS)


def math_reason_key(word):
    """The reason word's display key - the engine's word rides the key
    verbatim (``math_reason_`` + word)."""
    return "math_reason_" + str(word)


def math_rows(math):
    """The count rows of one export return's ``math`` value: the
    rendered and the not-rendered counts, then the reason words with a
    count above zero, in the engine's own order.  A missing value or an
    all-zero one yields no rows (a note without math shows no count
    lines)."""
    if not isinstance(math, dict):
        return []
    rendered = math.get("rendered") or 0
    not_rendered = math.get("not_rendered") or 0
    if not rendered and not not_rendered:
        return []
    rows = [("math_rendered", rendered),
            ("math_not_rendered", not_rendered)]
    if not_rendered:
        for word, count in (math.get("reasons") or {}).items():
            if count:
                rows.append((math_reason_key(word), count))
    return rows


def embed_expand_words():
    """The embed expansion states, the engine's own
    ``EXPORT_SITE_EMBED_EXPAND_STATES`` (expanded, cycle, depth_limit,
    fragment_missing) - the display keys below are complete against
    it."""
    return tuple(sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES)


def embed_expand_key(word):
    """The embed expansion state's display key (``embed_expand_`` +
    word).  The generic prefix rides both the export site lane (whose
    return carries the embeds value) and the editor's HTML export
    (whose return does not yet, so the rows stay empty until the engine
    adds them)."""
    return "embed_expand_" + str(word)


def embed_expand_rows(result):
    """The embed expansion count rows: the expanded, cycle, depth_limit
    and fragment_missing counts from the return's ``embeds`` value -
    only the words that exist (a return without the ``embeds`` key, or
    one whose ``embeds`` carries none of the expand states, yields no
    rows).  The function reads the return as-is, so a lane whose engine
    return gains the ``embeds`` value later shows the counts without a
    Tray change."""
    if not isinstance(result, dict):
        return []
    embeds = result.get("embeds")
    if not isinstance(embeds, dict):
        return []
    rows = []
    for word in sieve_notes.EXPORT_SITE_EMBED_EXPAND_STATES:
        if word in embeds:
            rows.append((embed_expand_key(word), embeds[word]))
    return rows


def theme_words():
    """The theme words the export lanes offer, the engine's own
    ``EXPORT_THEMES`` (default, dark, print) - the display keys below
    are complete against it."""
    return tuple(sieve_notes.EXPORT_THEMES)


def theme_default_word():
    """The theme word the engine itself starts on, read from the
    engine's own call signature at call time - Tray carries no copy of
    the word."""
    return inspect.signature(sieve_notes.export_html).parameters[
        "theme"].default


def theme_key(word):
    """The theme word's display key (``export_theme_`` + word) - one
    set of names serves every export lane that offers the theme."""
    return "export_theme_" + str(word)


def speaker_notes_words():
    """The speaker-notes words the slides lane offers, the engine's
    own ``EXPORT_SLIDES_SPEAKER_NOTES`` (keep, hide, split) - the
    display keys below are complete against it."""
    return tuple(sieve_notes.EXPORT_SLIDES_SPEAKER_NOTES)


def speaker_notes_default_word():
    """The speaker-notes word the engine itself starts on, read from
    the engine's own call signature at call time - Tray carries no
    copy of the word."""
    return inspect.signature(sieve_notes.export_slides).parameters[
        "speaker_notes"].default


def speaker_notes_key(word):
    """The speaker-notes word's display key (``slides_speaker_`` +
    word)."""
    return "slides_speaker_" + str(word)


def footnotes_draw_word():
    """The word the draw choice hands the engine (``footnotes='render'``
    in the 0.19.1 contract), read from the engine's own call signature
    at call time - Tray carries no copy of the word.  The engine 0.25.0
    draws the footnotes on its own default, so the draw word is the
    signature default itself, checked against the engine's own closed
    ``EXPORT_FOOTNOTES`` list."""
    word = inspect.signature(sieve_notes.export_html).parameters[
        "footnotes"].default
    if word not in sieve_notes.EXPORT_FOOTNOTES:
        raise RuntimeError(
            "the engine's own footnotes default is not an "
            "EXPORT_FOOTNOTES word: " + repr(word))
    return word


def highlight_words():
    """The color-coding words the export lanes offer, the engine's own
    ``EXPORT_HIGHLIGHT`` (none, syntax) - the display keys below are
    complete against it."""
    return tuple(sieve_notes.EXPORT_HIGHLIGHT)


def highlight_default_word():
    """The color-coding word the engine itself starts on, read from
    the engine's own call signature at call time - Tray carries no
    copy of the word."""
    return inspect.signature(sieve_notes.export_html).parameters[
        "highlight"].default


def highlight_key(word):
    """The color-coding word's display key (``export_highlight_`` +
    word) - one set of names serves every export lane that offers the
    choice."""
    return "export_highlight_" + str(word)


def paper_words():
    """The paper sizes the HTML lanes offer, the engine's own
    ``EXPORT_PAPER`` (a4, a5, b5, letter) - the display keys below are
    complete against it."""
    return tuple(sieve_notes.EXPORT_PAPER)


def paper_key(word):
    """The paper word's display key (``export_paper_`` + word)."""
    return "export_paper_" + str(word)


def orientation_words():
    """The orientation words the HTML lanes offer, the engine's own
    ``EXPORT_ORIENTATION`` (portrait, landscape) - the display keys
    below are complete against it."""
    return tuple(sieve_notes.EXPORT_ORIENTATION)


def orientation_key(word):
    """The orientation word's display key (``export_orientation_`` +
    word)."""
    return "export_orientation_" + str(word)


def margin_words():
    """The margins the HTML lanes offer, the engine's own
    ``EXPORT_MARGIN`` (narrow, normal, wide) - the display keys below
    are complete against it."""
    return tuple(sieve_notes.EXPORT_MARGIN)


def margin_key(word):
    """The margin word's display key (``export_margin_`` + word)."""
    return "export_margin_" + str(word)


def highlight_blocks_value(highlight, tr_fn):
    """The blocks row's value text: the block count followed by the
    per-language counts in the return's own order.  The languages'
    words ride the return verbatim (the engine's own words), the
    numbers are the return's own values, and the wording rides the
    i18n layer through ``tr_fn``."""
    languages = highlight.get("languages") or {}
    parts = [str(word) + " " + str(count)
             for word, count in languages.items()]
    return tr_fn("highlight_blocks_value", n=highlight.get("blocks") or 0,
                 langs=", ".join(parts))


def highlight_rows(highlight, tr_fn=None):
    """The color-coding count rows of one export return's ``highlight``
    value - the footnote rows' shape: the rows ride only when the
    return carries the value (the engine's default, the raw call,
    answers without the ``highlight`` key and the rows stay out).  The
    blocks row's value is the block count with the per-language counts;
    with ``tr_fn`` the wording rides the i18n layer, without it the raw
    count rides.  The plain row joins when the plain count is above
    zero (the blocks the choice left uncolored)."""
    if not isinstance(highlight, dict) or not highlight:
        return []
    rows = []
    blocks = highlight.get("blocks")
    if blocks is not None:
        value = (highlight_blocks_value(highlight, tr_fn)
                 if tr_fn is not None else blocks)
        rows.append(("highlight_blocks", value))
    if highlight.get("plain"):
        rows.append(("highlight_plain", highlight.get("plain")))
    return rows


FOOTNOTE_COUNT_WORDS = ("rendered", "undefined", "unused")


def footnote_key(word):
    """The footnote count word's display key (``footnote_`` + word) -
    one set of names serves every export lane that carries the counts
    (the editor's status, the export page's table, the book and the
    slide decks)."""
    return "footnote_" + str(word)


def footnote_rows(footnotes):
    """The footnote count rows of one export return's ``footnotes``
    value - only the words the value carries (a return without the
    ``footnotes`` key, the engine's own default, yields no rows; a
    count of zero rides as a zero row).  The words ride the 0.19.1
    return shape the design measured (rendered, undefined, unused) and
    the tests re-pin them against the installed engine."""
    if not isinstance(footnotes, dict):
        return []
    return [(footnote_key(w), footnotes[w])
            for w in FOOTNOTE_COUNT_WORDS if w in footnotes]


def call_args(math_on, toc_on, embeds_expand=False, *, theme=None,
              aliases=False, tag_pages=False, date_pages=False,
              speaker_notes=None, footnotes=False, highlight=None,
              paper=None, orientation=None, margin=None, component=False,
              where_lines=(), exclude_lines=(), diagrams_on=False):
    """The engine call arguments of the checkboxes and the combos: all
    off and on the defaults hands no argument at all (the engine's own
    defaults decide the output), each on one carries its own value.
    The theme, speaker-notes and color-coding words are the engine's
    own; the word the engine itself starts on (its signature default,
    read at call time) rides no argument, so the pages can hand the
    combo's current word as it is.  The 2.20.0 selection parts (the
    connected component, the where predicates and the exclude paths)
    ride the same rule through the shared selection layer - every off
    or empty choice hands no argument at all.  The 2.23.0 footnote draw
    choice rides the same rule - off hands no argument at all, on
    carries the engine's own draw word (read from the engine at call
    time, Tray carries no copy).  The 2.27.0 color-coding choice rides
    the same rule - the engine's own default word hands no argument.
    The paper and the orientation choices ride the unspecified entry:
    the combos' first item carries no word (data None) and hands no
    argument, a chosen word carries its own value.  The margin choice
    rides the same unspecified-entry rule.  The 2.41.0 diagram choice
    inverts the rule once on purpose: the checkbox starts on (the
    request's own default), so an ON choice carries ``diagrams=True``
    and an OFF choice hands no argument at all - the engine's own
    default keeps the plain run's bytes."""
    kwargs = {}
    if math_on:
        kwargs["math"] = "mathml"
    if toc_on:
        kwargs["toc"] = True
    if embeds_expand:
        kwargs["embeds"] = "expand"
    if diagrams_on:
        kwargs["diagrams"] = True
    if theme is not None and theme != theme_default_word():
        kwargs["theme"] = theme
    if aliases:
        kwargs["aliases"] = True
    if tag_pages:
        kwargs["tag_pages"] = True
    if date_pages:
        kwargs["date_pages"] = True
    if speaker_notes is not None and \
            speaker_notes != speaker_notes_default_word():
        kwargs["speaker_notes"] = speaker_notes
    if footnotes:
        kwargs["footnotes"] = footnotes_draw_word()
    if highlight is not None and highlight != highlight_default_word():
        kwargs["highlight"] = highlight
    if paper is not None:
        kwargs["paper"] = paper
    if orientation is not None:
        kwargs["orientation"] = orientation
    if margin is not None:
        kwargs["margin"] = margin
    kwargs.update(selection_call_args(component, where_lines, exclude_lines))
    return kwargs


def browser_check_dir(settings_dir):
    """The browser check folder under the tray's own store - outside
    every vault."""
    return Path(settings_dir) / BROWSER_CHECK_DIR_NAME


def browser_check_note_dir(settings_dir, note):
    """The one fixed place of one note: the note's relative path rides
    a percent-encoded folder name, so the same note always lands on
    the same folder and two different notes never share one.  The
    export reuses the place and overwrites the previous content."""
    return browser_check_dir(settings_dir) / quote(str(note), safe="")


def clear_browser_checks(settings_dir):
    """The startup sweep: what the last session left in the browser
    check folder goes - the tray starts with the folder empty."""
    shutil.rmtree(browser_check_dir(settings_dir), ignore_errors=True)
