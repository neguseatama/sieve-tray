"""
sieve_tray_export_slides.py - the pure model layer of the 2.16.0 slides
page: the one-note-to-slide-deck lane (sieve_notes.export_slides).

The same contract as sieve_tray_export_site.py and sieve_tray_export_html.py:
every value the page shows is a verbatim piece of a sieve_notes public
return value - the functions below only reshape the returned dicts into
rows and i18n keys, they never compute a new value, never add a word to
the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the split words, the error words, the link and
embed states) are read from the engine module at call time - Tray carries
no copy of them.
"""

import shutil
from pathlib import Path
from urllib.parse import quote

import sieve_notes

from sieve_tray_export_html import footnote_rows, highlight_rows

# the browser check folder for slides under the tray's own store
# (outside every vault): one fixed place per note, reused with
# overwrite, swept at startup
BROWSER_CHECK_SLIDES_DIR_NAME = "browser-check-slides"


def split_words():
    """The split modes the page offers, the engine's own
    ``EXPORT_SLIDES_SPLIT`` (hr, h1, h2) - the display keys below are
    complete against it."""
    return tuple(sieve_notes.EXPORT_SLIDES_SPLIT)


def error_words():
    """The refusal words the guidance covers, the engine's own
    ``EXPORT_SLIDES_ERROR_WORDS`` (input_not_found, not_a_directory,
    output_inside_vault, output_exists, empty_note, invalid_option)."""
    return tuple(sieve_notes.EXPORT_SLIDES_ERROR_WORDS)


def error_key(word):
    """The refusal word's guidance key - the one mapping table the
    page shows the engine's refusals through (``slides_error_`` +
    word)."""
    return "slides_error_" + str(word)


def link_state_key(word):
    """The link state's display key (``slides_link_`` + word)."""
    return "slides_link_" + str(word)


def embed_state_key(word):
    """The embed state's display key (``slides_embed_`` + word)."""
    return "slides_embed_" + str(word)


def result_rows(result, tr_fn=None):
    """The result table rows: the slide count, the split mode, the
    attachments, the link state counts, the embed state counts, the
    written file name and the sha256 - all verbatim from the engine
    return.  The link and embed states ride the engine's own
    ``EXPORT_SITE_LINK_STATES`` and ``EXPORT_SITE_EMBED_STATES`` (the
    same counters the export site lane uses) in the engine's own
    order."""
    rows = [
        ("slides_count", result.get("slides")),
        ("slides_split", result.get("split")),
        ("slides_attachments", result.get("attachments")),
    ]
    links = result.get("links") or {}
    for w in sieve_notes.EXPORT_SITE_LINK_STATES:
        rows.append((link_state_key(w), links.get(w)))
    embeds = result.get("embeds") or {}
    for w in sieve_notes.EXPORT_SITE_EMBED_STATES:
        rows.append((embed_state_key(w), embeds.get(w)))
    rows.append(("slides_path", result.get("path")))
    rows.append(("slides_sha256", result.get("sha256")))
    # v2.18.0: the speaker-notes counts ride the end - only the values
    # the return carries (a keep call's return has none of them, a
    # hide call's return carries the counts without the file, a split
    # call's return carries both)
    notes = result.get("speaker_notes")
    if isinstance(notes, dict):
        if "slides_with_notes" in notes:
            rows.append(("slides_speaker_with_notes",
                         notes.get("slides_with_notes")))
        if "notes" in notes:
            rows.append(("slides_speaker_notes", notes.get("notes")))
    if result.get("notes_path") is not None:
        rows.append(("slides_notes_path", result.get("notes_path")))
    if result.get("notes_sha256") is not None:
        rows.append(("slides_notes_sha256", result.get("notes_sha256")))
    # v2.23.0: the footnote counts ride the end - only the words the
    # return carries (the engine's default, the raw call, answers
    # without the footnotes key and the rows stay out)
    rows.extend(footnote_rows(result.get("footnotes")))
    # v2.27.0: the color-coding counts ride after them - only the
    # values the return carries (the engine's default answers without
    # the highlight key and the rows stay out)
    rows.extend(highlight_rows(result.get("highlight"), tr_fn))
    return rows


def call_args(split, lang, copy_attachments, on_exists):
    """The engine call arguments of the slides page choices: the split
    mode, the language, the attachment copy flag and the on-exists
    policy - all four ride the user's explicit choice every time (no
    default-suppression: each is a named choice on the page, not an
    off-by-default option)."""
    return {
        "split": split,
        "lang": lang,
        "copy_attachments": copy_attachments,
        "on_exists": on_exists,
    }


def browser_check_dir(settings_dir):
    """The browser check folder for slides under the tray's own store
    - outside every vault."""
    return Path(settings_dir) / BROWSER_CHECK_SLIDES_DIR_NAME


def browser_check_note_dir(settings_dir, note):
    """The one fixed place of one note for the slides browser check:
    the note's relative path rides a percent-encoded folder name, so
    the same note always lands on the same folder and two different
    notes never share one.  The export reuses the place and overwrites
    the previous content."""
    return browser_check_dir(settings_dir) / quote(str(note), safe="")


def clear_browser_checks(settings_dir):
    """The startup sweep: what the last session left in the slides
    browser check folder goes - the tray starts with the folder
    empty."""
    shutil.rmtree(browser_check_dir(settings_dir), ignore_errors=True)
