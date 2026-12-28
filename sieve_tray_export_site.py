"""
sieve_tray_export_site.py - the pure model layer of the 2.13.0 export
page: the vault-to-static-HTML lane (sieve_notes.export_vault).

The same contract as sieve_tray_pack.py and sieve_tray_rename.py: every
value the page shows is a verbatim piece of a sieve_notes public return
value - the functions below only reshape the returned dicts into table
rows and i18n keys, they never compute a new value, never add a word to
the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the error words, the link and embed states,
the notices and the color keys) are read from the engine module at
call time - Tray carries no copy of them.
"""

import inspect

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


# v2.48.0: the graph items' words ride the engine at call time (the
# module's own rule); the no-color word reads off the graph call's own
# default, so Tray carries no copy of the word itself


def notice_words():
    """The export's own notices, the engine's own
    ``EXPORT_SITE_NOTICE_WORDS`` (``graph_empty``, the vault without
    notes writes no ``graph.html``) - the display keys below are
    complete against it."""
    return tuple(sieve_notes.EXPORT_SITE_NOTICE_WORDS)


def notice_key(word):
    """The notice's display key (``export_site_notice_`` + word) - the
    one name table the page shows the engine's notices through."""
    return "export_site_notice_" + str(word)


def notice_rows(result):
    """The result's own notices as the display keys the page shows
    above the result (the words the return carries, in the engine's
    own order)."""
    return [notice_key(str(word)) for word in (result.get("notices") or [])]


def graph_color_default():
    """The engine's own no-color word (the color argument's default on
    the graph call - the word list the site's color choice rides is the
    engine's own ``GRAPH_COLOR_KEYS``, Tray carries no copy)."""
    return inspect.signature(
        sieve_notes.graph_vault).parameters["color_by"].default


def graph_color_words():
    """The color words in the screen's own order: the engine's own
    no-color word first, then the rest in the engine's own order (the
    words ride the engine's ``GRAPH_COLOR_KEYS`` - Tray carries no
    copy)."""
    none_word = graph_color_default()
    return [none_word] + [word for word in sieve_notes.GRAPH_COLOR_KEYS
                          if word != none_word]


def graph_args(*, backlinks=False, local_graph=False, local_depth=None,
               graph_page=False, graph_color=None):
    """The site export call's graph arguments, the engine's own names.

    The nothing-selected run hands no argument at all - the same call
    the 2.47.0 screen handed the engine, so the written bytes stay the
    same.  An argument joins only when its item is chosen: the depth
    rides the local-graph choice alone (the engine answers
    ``invalid_option`` for a depth without one), and the color joins
    when a graph lane is on and the choice is not the engine's own
    no-color word (the engine answers ``invalid_option`` for a color
    without a graph lane) - the screen keeps both combinations from
    being assembled.  The words ride the callers - Tray adds none."""
    args = {}
    if backlinks:
        args["backlinks"] = True
    if local_graph:
        args["local_graph"] = True
        if local_depth is not None:
            args["local_depth"] = local_depth
    if graph_page:
        args["graph_page"] = True
    if graph_color and graph_color != graph_color_default() \
            and (local_graph or graph_page):
        args["graph_color"] = graph_color
    return args


def calendar_args(*, date_pages=False, calendar=False, calendar_tasks=False):
    """The site export call's calendar arguments, the engine's own
    names (the Sieve Notes 0.41.0 additions the 2.51.0 screen hands
    over).

    The nothing-selected run hands no argument at all - the same call
    the 2.50.0 screen handed the engine, so the written bytes stay the
    same.  The monthly calendar joins the date-pages choice alone (the
    engine answers ``invalid_option`` for a calendar without one), and
    the due-task overlay joins the calendar choice alone (the engine
    answers ``invalid_option`` for the tasks without the calendar) -
    the screen keeps both combinations from being assembled.  The words
    ride the callers - Tray adds none."""
    args = {}
    if date_pages and calendar:
        args["calendar"] = True
        if calendar_tasks:
            args["calendar_tasks"] = True
    return args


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
