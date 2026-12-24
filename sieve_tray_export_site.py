"""
sieve_tray_export_site.py - the pure model layer of the 2.13.0 export
page: the vault-to-static-HTML lane (sieve_notes.export_vault).

The same contract as sieve_tray_pack.py and sieve_tray_rename.py: every
value the page shows is a verbatim piece of a sieve_notes public return
value - the functions below only reshape the returned dicts into table
rows and i18n keys, they never compute a new value, never add a word to
the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the error words, the link and embed states)
are read from the engine module at call time - Tray carries no copy of
them.
"""

import sieve_notes

# 2.41.0: the failed-diagram rows (the engine's own error words with
# the counts the covered notes carry) - the pure shaping layer, the
# same contract as this one.
import sieve_tray_diagrams as diagrams_model

from sieve_tray_export_html import math_rows, embed_expand_rows, \
    footnote_rows, highlight_rows


def link_state_words():
    """The link states the page counts, the engine's own
    ``EXPORT_SITE_LINK_STATES`` (resolved, outside, broken, ambiguous,
    fragment_missing) - the display keys above are complete against
    it."""
    return tuple(sieve_notes.EXPORT_SITE_LINK_STATES)


def embed_state_words():
    """The embed states, the engine's own ``EXPORT_SITE_EMBED_STATES``
    (attached, unresolved)."""
    return tuple(sieve_notes.EXPORT_SITE_EMBED_STATES)


def error_words():
    """The refusal words the guidance covers, the engine's own
    ``EXPORT_SITE_ERROR_WORDS`` (input_not_found, not_a_directory,
    output_exists, output_inside_vault, output_collision,
    invalid_arguments, invalid_option)."""
    return tuple(sieve_notes.EXPORT_SITE_ERROR_WORDS)


def link_state_key(word):
    """The link state's display key (``export_site_link_`` + word)."""
    return "export_site_link_" + str(word)


def embed_state_key(word):
    """The embed state's display key (``export_site_embed_`` + word)."""
    return "export_site_embed_" + str(word)


def error_key(word):
    """The refusal word's guidance key - the one mapping table the
    page shows the engine's refusals through (``export_site_error_`` +
    word)."""
    return "export_site_error_" + str(word)


def result_rows(result, tr_fn=None):
    """The preview/summary rows: the totals (the pages, the
    attachments, the file count) and the manifest digest verbatim, then
    the link states and the embed states in the engine's own decision
    order - the counted display keeps the engine's order (2.11.0: the
    reported kinds keep their order).  The math counts ride the end
    when the return carries the value (the checkbox choice's counts,
    the same rows the editor's status shows)."""
    rows = [
        ("export_site_total_pages", result.get("pages")),
        ("export_site_total_attachments", result.get("attachments")),
        ("export_site_total_files", len(result.get("files") or [])),
        ("export_site_manifest", result.get("manifest_sha256")),
    ]
    links = result.get("links") or {}
    for w in sieve_notes.EXPORT_SITE_LINK_STATES:
        rows.append((link_state_key(w), links.get(w)))
    embeds = result.get("embeds") or {}
    for w in sieve_notes.EXPORT_SITE_EMBED_STATES:
        rows.append((embed_state_key(w), embeds.get(w)))
    # v2.16.0: the embed expansion counts ride the end of the embed
    # block - only the words the return carries (a keep call's return
    # has none of them, an expand call's return carries all four)
    rows.extend(embed_expand_rows(result))
    # v2.18.0: the tag-page and date-page counts ride after the embeds
    # block - only the values the return carries (a call without the
    # page kinds adds no row)
    if result.get("tag_pages") is not None:
        rows.append(("export_site_tag_pages", result.get("tag_pages")))
    if result.get("date_pages") is not None:
        rows.append(("export_site_date_pages", result.get("date_pages")))
    rows.extend(math_rows(result.get("math")))
    # v2.41.0: the failed-diagram counts ride the end of the math block
    # - the engine's own error words with the counts the covered notes
    # carry (an all-clear export or a call without the diagrams choice
    # adds no row)
    rows.extend(diagrams_model.diagram_rows(result.get("diagram_counts")))
    # v2.23.0: the footnote counts ride the end - only the words the
    # return carries (the engine 0.25.0 draws the footnotes on its own
    # default, so its own answer carries the counts)
    rows.extend(footnote_rows(result.get("footnotes")))
    # v2.27.0: the color-coding counts ride after them - only the
    # values the return carries (the engine's default answers without
    # the highlight key and the rows stay out)
    rows.extend(highlight_rows(result.get("highlight"), tr_fn))
    return rows


def manifest_matches(preview_sha256, export_sha256):
    """Whether the written site's manifest digest still matches the
    preview's - the equal-value check only (the mismatch's guidance
    words live in the i18n layer)."""
    return (preview_sha256 is not None
            and preview_sha256 == export_sha256)
