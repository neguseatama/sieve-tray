"""
sieve_tray_attachments.py - the pure model layer of the 2.14.0
attachments page: the read-only observation of a vault's attachments
(sieve_notes.attachments_vault).

The same contract as sieve_tray_notes.py and sieve_tray_export_site.py:
every value the page shows is a verbatim piece of a sieve_notes public
return value - the functions below only reshape the returned dicts into
table rows and i18n keys, they never compute a new value, never add a
word to the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The state words (referenced, unreferenced) ride the
engine's own return values - Tray carries no copy of them and adds no
word; the display-only filter treats them as the engine words they are.
The guidance covers the refusals the observation answers with (measured
on the published 0.12.0: input_not_found, not_a_directory) - the one
mapping table lives in the i18n layer.
"""

import json

import sieve_notes


def error_words():
    """The refusal words the guidance covers - the words
    ``attachments_vault`` answers a broken input with, measured on the
    published 0.12.0 (input_not_found for a missing folder,
    not_a_directory for a file).  The engine carries no constant for
    this lane, so the words ride the pin the tests keep aligned with
    the engine's own returns."""
    return ("input_not_found", "not_a_directory")


def error_key(word):
    """The refusal word's guidance key - the one mapping table the
    page shows the engine's refusals through (``attachments_error_`` +
    word)."""
    return "attachments_error_" + str(word)


def summary_rows(result):
    """The summary rows: the engine's own ``totals`` verbatim, in the
    engine's own layout order (the attachment count, the referenced and
    unreferenced counts, the total bytes, the duplicate groups and
    files)."""
    totals = result.get("totals") or {}
    return [
        ("attachments_total", totals.get("attachments")),
        ("attachments_used", totals.get("referenced")),
        ("attachments_unused", totals.get("unreferenced")),
        ("attachments_bytes", totals.get("bytes")),
        ("attachments_dup_groups", totals.get("duplicate_groups")),
        ("attachments_dup_files", totals.get("duplicate_files")),
    ]


def attachment_rows(result):
    """The list rows in the engine's own order (the engine sorts by
    path): each row is the engine's own dict verbatim - the path, the
    bytes, the ``referenced_by`` count, the state word and the full
    sha256."""
    return list(result.get("attachments") or [])


def row_state(row):
    """The row's own state word (the engine's verbatim piece)."""
    return row.get("state")


def filter_rows(rows, choice, duplicates=()):
    """The visible rows: a display-only filter - the engine never runs
    again.  ``choice`` is ``all``, ``duplicates``, or one of the
    engine's own state words (referenced, unreferenced); Tray adds no
    word.  The duplicates choice keeps the rows whose path sits in the
    engine's own duplicate groups."""
    if choice == "all":
        return list(rows)
    if choice == "duplicates":
        dup = {p for group in (duplicates or ()) for p in group}
        return [r for r in rows if r.get("path") in dup]
    return [r for r in rows if r.get("state") == choice]


def duplicate_group(result, path):
    """The group of the same-bytes paths the selected row belongs to -
    the engine's own ``duplicates`` entry verbatim; ``None`` when the
    row is not in a duplicate group."""
    for group in (result.get("duplicates") or ()):
        if path in group:
            return list(group)
    return None


def result_to_bytes(result):
    """The save bytes: the engine's own return value as one JSON text
    (``ensure_ascii=False``, indent 2, LF only).  The return carries
    the paths, the counts and the hashes - no note body rides it, so
    the saved file carries none either."""
    return json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")
