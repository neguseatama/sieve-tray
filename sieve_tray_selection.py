"""
sieve_tray_selection.py - the pure model layer of the 2.20.0 selection
parts (the connected component, the where predicates and the exclude
paths) shared by the export site lane, the export epub lane and the
pack lane.

The same contract as the other pure layers (sieve_tray_export_html,
sieve_tray_export_epub, sieve_tray_export_site, sieve_tray_pack):
every value the page hands the engine is a verbatim piece of the
user's input - the functions below only reshape the input text into
the engine's list arguments, they never compute a new value, never add
a word to the engine's predicate vocabulary and never fill a gap.

The layer imports no Qt, so the parsers are testable without a
QApplication.  The predicate words are read from the engine module at
call time (``PLAN_PREDICATES``) - Tray carries no copy of them.
"""

import sieve_notes


def predicate_words():
    """The engine's own closed predicate list (``PLAN_PREDICATES``) -
    the words the where input accepts, in the engine's own order."""
    return tuple(sieve_notes.PLAN_PREDICATES)


def lines_to_list(text):
    """The non-empty stripped lines of a multi-line input - the shape
    the where and exclude inputs hand the engine.  Empty lines and
    leading or trailing whitespace on each line are ignored; an all-
    empty input yields an empty list (the page hands the engine no
    argument at all, and the engine's own default keeps the plain
    call)."""
    return [line.strip() for line in (text or "").splitlines()
            if line.strip()]


def call_args(component, where_lines, exclude_lines):
    """The engine call arguments of the three selection parts: the
    connected-component flag, the where predicates and the exclude
    paths.  Every off or empty choice hands no argument at all (the
    engine's own defaults keep the output byte-identical to the
    previous version), each on one carries its own value.  The where
    and exclude lists ride the engine's own list shape (the AND join
    and the path semantics stay the engine's)."""
    kwargs = {}
    if component:
        kwargs["component"] = True
    if where_lines:
        kwargs["where"] = list(where_lines)
    if exclude_lines:
        kwargs["exclude"] = list(exclude_lines)
    return kwargs
