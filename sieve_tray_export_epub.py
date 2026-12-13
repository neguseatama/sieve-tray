"""
sieve_tray_export_epub.py - the pure model layer of the 2.19.0
electronic book (EPUB) choice on the export page
(sieve_notes.export_epub).

The same contract as sieve_tray_export_site.py and
sieve_tray_export_slides.py: every value the page shows is a verbatim
piece of a sieve_notes public return value - the functions below only
reshape the returned dicts into rows and i18n keys, they never compute
a new value, never add a word to the engine's closed vocabularies and
never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the error words, the link and embed states)
are read from the engine module at call time - Tray carries no copy of
them.
"""

import sieve_notes

from sieve_tray_export_html import (footnote_rows, footnotes_draw_word,
                                    math_rows)
from sieve_tray_selection import call_args as selection_call_args


def error_words():
    """The refusal words the guidance covers, the engine's own
    ``EXPORT_EPUB_ERROR_WORDS`` (input_not_found, not_a_directory,
    output_exists, output_inside_vault, output_collision,
    invalid_arguments, invalid_option)."""
    return tuple(sieve_notes.EXPORT_EPUB_ERROR_WORDS)


def error_key(word):
    """The refusal word's guidance key - the one mapping table the
    page shows the engine's refusals through (``export_epub_error_`` +
    word)."""
    return "export_epub_error_" + str(word)


def link_state_key(word):
    """The link state's display key (``export_epub_link_`` + word)."""
    return "export_epub_link_" + str(word)


def embed_state_key(word):
    """The embed state's display key (``export_epub_embed_`` + word)."""
    return "export_epub_embed_" + str(word)


def result_rows(result):
    """The result table rows: the chapter count, the attachments the
    book carries, the attachments left out, the link state counts, the
    embed state counts, the math counts, the footnote counts and the
    sha256 - all verbatim from the engine return.  The link and embed
    states ride the engine's own ``EXPORT_SITE_LINK_STATES`` and
    ``EXPORT_SITE_EMBED_STATES`` (the same counters the export site
    lane uses) in the engine's own order.  The math counts ride before
    the closing sha256 row when the return carries them (the same rows
    the editor's status shows; a math value with nothing rendered and
    nothing refused yields no rows).  The 2.23.0 footnote counts ride
    the same place - only the words the return carries (the engine's
    default, the raw call, answers without the ``footnotes`` key and
    the rows stay out)."""
    rows = [
        ("export_epub_chapters", result.get("chapters")),
        ("export_epub_attachments", result.get("attachments")),
        ("export_epub_attachments_skipped",
         result.get("attachments_skipped")),
    ]
    links = result.get("links") or {}
    for w in sieve_notes.EXPORT_SITE_LINK_STATES:
        rows.append((link_state_key(w), links.get(w)))
    embeds = result.get("embeds") or {}
    for w in sieve_notes.EXPORT_SITE_EMBED_STATES:
        rows.append((embed_state_key(w), embeds.get(w)))
    rows.extend(math_rows(result.get("math")))
    rows.extend(footnote_rows(result.get("footnotes")))
    rows.append(("export_epub_sha256", result.get("sha256")))
    return rows


def call_args(math_on, aliases_on, title="", *, footnotes=False,
              component=False, where_lines=(), exclude_lines=()):
    """The engine call arguments of the book's own choices: the math
    render flag, the alias resolution flag and the book title - every
    off or empty choice hands no argument at all (the engine's own
    defaults keep the plain call).  The site-only choices (the theme,
    the table of contents, the note-embed expansion, the tag and date
    pages, the attachment copy) never ride the book call - the engine's
    book lane takes none of them.  The 2.20.0 selection parts (the
    connected component, the where predicates and the exclude paths)
    ride the same rule through the shared selection layer - the book
    shares them with the site.  The 2.23.0 footnote draw choice rides
    the same rule - the saved value is shared with the site lane, and
    an off choice hands no argument at all."""
    extra = {}
    if math_on:
        extra["math"] = "mathml"
    if aliases_on:
        extra["aliases"] = True
    if title and str(title).strip():
        extra["title"] = str(title).strip()
    if footnotes:
        extra["footnotes"] = footnotes_draw_word()
    extra.update(selection_call_args(component, where_lines, exclude_lines))
    return extra


def sha_matches(preview_sha256, export_sha256):
    """Whether the written book's sha256 still matches the check's -
    the equal-value check only (the mismatch's guidance words live in
    the i18n layer)."""
    return (preview_sha256 is not None
            and preview_sha256 == export_sha256)
