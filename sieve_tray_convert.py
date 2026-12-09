"""
sieve_tray_convert.py - the pure model layer of the 2.13.0 editor-page
conversion: the note between the document and the outline shapes
(sieve_notes.convert_text).

The same contract as the other model layers: every value the panel
shows is a verbatim piece of a sieve_notes public return value - the
functions below only reshape the returned dicts into table rows and
i18n keys, they never compute a new value, never add a word to the
engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the dialects, the kept words, the shape
words, the round-trip verdicts) are read from the engine module at call
time - Tray carries no copy of them.

The round-trip check: convert_check walks a file, so it sees the saved
content only - the panel re-converts the editor's current text back and
compares (the equal-value verdict only), and the verdict keeps the
engine's own ROUND_TRIP_RESULTS words (measured on the published
0.11.0: ``same`` / ``differs``).
"""

from pathlib import Path

import sieve_notes


def dialect_words():
    """The shapes the conversion moves between, the engine's own
    ``DIALECTS`` (document, outline)."""
    return tuple(sieve_notes.DIALECTS)


def reverse_dialect(to):
    """The direction back: the engine's other dialect word."""
    words = [w for w in sieve_notes.DIALECTS if w != to]
    if len(words) != 1:
        raise ValueError(f"unknown dialect: {to}")
    return words[0]


def dialect_key(word):
    """The dialect's display key (``dialect_`` + word)."""
    return "dialect_" + str(word)


def kept_words():
    """The kept words, the engine's own ``KEPT_WORDS`` - the display
    keys below are complete against it."""
    return tuple(sieve_notes.KEPT_WORDS)


def shape_words():
    """The shape words, the engine's own ``SHAPE_WORDS``."""
    return tuple(sieve_notes.SHAPE_WORDS)


def kept_key(word):
    """The kept word's display key (``convert_kept_`` + word)."""
    return "convert_kept_" + str(word)


def shape_key(word):
    """The shape word's display key (``convert_shape_`` + word)."""
    return "convert_shape_" + str(word)


def round_trip_word(matches):
    """The engine's own round-trip verdict word for the equal-value
    comparison (``same`` when the re-conversion lands on the starting
    bytes, ``differs`` otherwise) - the word rides ROUND_TRIP_RESULTS,
    Tray adds none."""
    return sieve_notes.ROUND_TRIP_RESULTS[0 if matches else 1]


def round_trip_key(word):
    """The verdict's display key (``round_trip_`` + word)."""
    return "round_trip_" + str(word)


def error_words():
    """The conversion refusals the guidance covers, the engine's own
    ``ERROR_WORDS`` (input_not_found, not_a_directory, output_exists,
    dialect_mismatch, already_in_target, read_failed)."""
    return tuple(sieve_notes.ERROR_WORDS)


def error_key(word):
    """The refusal word's guidance key - the one mapping table the
    panel shows the engine's refusals through (``convert_error_`` +
    word)."""
    return "convert_error_" + str(word)


def convert_rows(result):
    """The result rows: the kept words and the shape words with the
    counts the engine names, each in the engine's own decision order
    (2.11.0: the counted display keeps the engine's order)."""
    kept = result.get("kept") or {}
    shape = result.get("shape_changes") or {}
    rows = []
    for w in sieve_notes.KEPT_WORDS:
        rows.append((kept_key(w), kept.get(w)))
    for w in sieve_notes.SHAPE_WORDS:
        rows.append((shape_key(w), shape.get(w)))
    return rows


def suggested_name(name, to):
    """The default save name: the ``.outline`` / ``.document`` marker
    before the original name's extension (the request's example: the
    ``使い方.md`` note saves as ``使い方.outline.md``).  A name without
    an extension gains ``.md`` too, so the save lands on a note the
    vault reads; the folder part of a relative path stays, always in
    the vault's own ``/`` notation - ``as_posix()``, never the OS
    separator (PR #21 CI: Windows rendered ``日記\\2026-12-05``)."""
    text = (name or "").strip()
    if not text:
        return text
    marker = "." + str(to)
    p = Path(text)
    stem, suffix = p.stem, p.suffix
    if suffix:
        return p.with_name(stem + marker + suffix).as_posix()
    return p.with_name(p.name + marker + ".md").as_posix()


def save_result_words():
    """The save-as-new verdicts the panel maps: the success word
    ``saved`` plus the engine's own ``CREATE_RESULTS`` (``exists``,
    ``invalid_name``; measured on the published 0.11.0 - the second
    save to the same name answers ``exists`` and writes nothing)."""
    return ("saved",) + tuple(sieve_notes.CREATE_RESULTS)


def save_result_key(word):
    """The verdict's guidance key - the one mapping table
    (``convert_save_`` + word)."""
    return "convert_save_" + str(word)


def save_status(result):
    """The save status: ``(i18n key, kwargs)`` - the saved verdict
    names the written path, the invalid-name refusal carries the
    engine's own reason word (measured on the published 0.11.0: the
    ``reserved_char`` names arrive in the ``reason`` field), the other
    refusals ride the mapping table's own sentences."""
    word = result.get("result")
    if word == "saved":
        return ("convert_save_saved",
                {"name": result.get("path")})
    if word == "invalid_name":
        return ("convert_save_invalid_name",
                {"reason_word": result.get("reason")})
    return (save_result_key(word), {})
