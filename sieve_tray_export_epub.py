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

from pathlib import Path

import sieve_notes

# 2.41.0: the failed-diagram rows (the same shaping layer the site lane
# rides)
import sieve_tray_diagrams as diagrams_model

from sieve_tray_export_html import (footnote_rows, footnotes_draw_word,
                                    highlight_default_word, highlight_rows,
                                    math_rows)
from sieve_tray_selection import call_args as selection_call_args

# the cover extensions the book lane takes, measured on the published
# wheel: a different extension (or a path that is not a file inside the
# vault) is invalid_arguments.  The engine carries no public constant
# for them, so the extensions ride the pin the tests keep aligned with
# the engine's own returns (the attachments page's way).
COVER_IMAGE_EXTS = ("png", "jpg", "jpeg", "gif")


def cover_choices(vault):
    """The cover choices the page offers: the vault's own image files
    with the extensions the book lane takes, as the vault-relative
    paths in the ascending order of the walk.  Hidden folders stay out
    (the engine's own walk skips them); the listing is read-only, and
    a path outside the vault can never appear in it, so the page's
    choice can never leave the vault."""
    root = Path(vault)
    choices = []
    if root.is_dir():
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root)
            if any(part.startswith(".") for part in rel.parts):
                continue
            if path.is_file() and \
                    path.suffix.lower()[1:] in COVER_IMAGE_EXTS:
                choices.append(rel.as_posix())
    return choices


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


def result_rows(result, tr_fn=None):
    """The result table rows: the chapter count, the attachments the
    book carries, the attachments left out, the link state counts, the
    embed state counts, the math counts, the footnote counts, the
    color-coding counts, the cover value and the sha256 - all verbatim
    from the engine return.  The link and embed states ride the
    engine's own ``EXPORT_SITE_LINK_STATES`` and
    ``EXPORT_SITE_EMBED_STATES`` (the same counters the export site
    lane uses) in the engine's own order.  The math counts ride before
    the closing sha256 row when the return carries them (the same rows
    the editor's status shows; a math value with nothing rendered and
    nothing refused yields no rows).  The 2.23.0 footnote counts ride
    the same place - only the words the return carries (the engine's
    default, the raw call, answers without the ``footnotes`` key and
    the rows stay out).  The 2.27.0 color-coding counts ride after the
    footnote counts - the same rows the site and the slides show.  The
    cover row rides when the return carries the value (the path and
    the bytes of the book's cover image; the return's own ``page`` flag
    rides the cover-page wording, a return without the key keeps the
    plain value; with ``tr_fn`` the wording rides the i18n layer,
    without it the raw path rides)."""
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
    # v2.41.0: the failed-diagram counts ride the same place - the
    # engine's own error words with the counts the book's chapters
    # carry (an all-clear book or a call without the diagrams choice
    # adds no row)
    rows.extend(diagrams_model.diagram_rows(result.get("diagram_counts")))
    rows.extend(footnote_rows(result.get("footnotes")))
    rows.extend(highlight_rows(result.get("highlight"), tr_fn))
    cover = result.get("cover")
    if isinstance(cover, dict) and cover:
        if tr_fn is not None:
            # the cover-page word rides the return's own page flag: a
            # return without the key (the previous engine's shape)
            # keeps the plain value
            key = ("epub_cover_page_value" if cover.get("page")
                   else "epub_cover_value")
            value = tr_fn(key, path=str(cover.get("path")),
                          n=cover.get("bytes") or 0)
        else:
            value = str(cover.get("path"))
        rows.append(("epub_cover", value))
    rows.append(("export_epub_sha256", result.get("sha256")))
    return rows


def call_args(math_on, aliases_on, title="", *, footnotes=False,
              highlight=None, author="", description="", cover="",
              publisher="", rights="", component=False, where_lines=(),
              exclude_lines=(), diagrams_on=False):
    """The engine call arguments of the book's own choices: the math
    render flag, the alias resolution flag and the book title - every
    off or empty choice hands no argument at all (the engine's own
    defaults keep the plain call).  The site-only choices (the theme,
    the table of contents, the note-embed expansion, the tag and date
    pages, the attachment copy, the paper and the orientation) never
    ride the book call - the engine's book lane takes none of them.
    The 2.20.0 selection parts (the connected component, the where
    predicates and the exclude paths) ride the same rule through the
    shared selection layer - the book shares them with the site.  The
    2.23.0 footnote draw choice rides the same rule - the saved value
    is shared with the site lane, and an off choice hands no argument
    at all.  The 2.27.0 choices ride the same rules: the color-coding
    word is the engine's own and its default hands no argument; an
    empty or blank author or description hands no argument; a cover
    choice of none (the empty data) hands no argument, a chosen image
    carries its vault-relative path.  The publisher and the rights
    fields ride the same empty-field rule - an empty or blank field
    hands the engine no value at all."""
    extra = {}
    if math_on:
        extra["math"] = "mathml"
    if aliases_on:
        extra["aliases"] = True
    if diagrams_on:
        extra["diagrams"] = True
    if title and str(title).strip():
        extra["title"] = str(title).strip()
    if footnotes:
        extra["footnotes"] = footnotes_draw_word()
    if highlight is not None and \
            highlight != highlight_default_word():
        extra["highlight"] = highlight
    if author and str(author).strip():
        extra["author"] = str(author).strip()
    if description and str(description).strip():
        extra["description"] = str(description).strip()
    if cover:
        extra["cover"] = str(cover)
    if publisher and str(publisher).strip():
        extra["publisher"] = str(publisher).strip()
    if rights and str(rights).strip():
        extra["rights"] = str(rights).strip()
    extra.update(selection_call_args(component, where_lines, exclude_lines))
    return extra


def sha_matches(preview_sha256, export_sha256):
    """Whether the written book's sha256 still matches the check's -
    the equal-value check only (the mismatch's guidance words live in
    the i18n layer)."""
    return (preview_sha256 is not None
            and preview_sha256 == export_sha256)
