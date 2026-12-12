"""
sieve_tray_pack.py - the pure model layer of the 2.11.0 pack pages
(the materials page and the reply-check page).

Both pages show verbatim pieces of sieve_notes public return values.
The functions below only reshape the returned dicts into table rows and
label keys - they never compute a new engine value, never add a word to
the engine's closed vocabularies and never fill a gap: an engine error
dict is displayed through the one guidance mapping (``pack_error_`` +
the word, the strings live in sieve_tray_i18n) and nothing else.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The closed words (the inspection words, the verify
causes, the reply levels and states) are read from the engine module at
call time or carried verbatim from the return values - Tray carries no
copy of them.

Two measured shapes this layer is pinned to (the published 0.9.0
wheel): ``load_template`` returns the template body string and the
``values`` keys are the ``{{ask:...}}`` labels alone (the ``ask:``
prefix never rides a key), and the quote rows and the math rows of
``reply_check`` share one shape (start_line / end_line / chars /
sha256 / level / matches), so one row builder serves both.
"""

import json
import re

import sieve_notes

from sieve_tray_selection import call_args as selection_call_args

# The template blank labels ride the engine's own {{ask:...}} field
# format.  Tray reads the labels out of the body only to build the
# input fields and to name the empty ones on the screen; the format
# itself stays the engine's.
_ASK_RE = re.compile(r"\{\{ask:([^{}]+)\}\}")

# The receipt file a save writes next to the materials text: the
# engine's receipt dict in a byte-stable canonical JSON form (sorted
# keys, one-space indent, one trailing newline - the same bytes on
# every OS, and pack_verify accepts the parsed dict unchanged).
RECEIPT_SUFFIX = ".receipt.json"


def receipt_to_bytes(receipt) -> bytes:
    """The canonical receipt bytes a save writes (UTF-8, sorted keys,
    one-space indent, one trailing newline)."""
    return (json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                       indent=1) + "\n").encode("utf-8")


def pack_ask_labels(template_body: str):
    """The ``{{ask:...}}`` labels of one template body, in
    first-appearance order (the labels are the input fields' names and
    the ``values`` keys)."""
    labels = []
    for match in _ASK_RE.finditer(template_body or ""):
        label = match.group(1)
        if label not in labels:
            labels.append(label)
    return labels


def pack_totals_rows(pack_result):
    """Rows for the totals table in the engine's own layout (the note
    count, then chars, lines, bytes, tokens)."""
    totals = pack_result["totals"]
    return [("pack_total_" + key, totals[key])
            for key in ("notes", "chars", "lines", "bytes", "tokens")]


def pack_note_rows(pack_result):
    """Rows for the per-note table: path, granularity and tokens, all
    verbatim from the engine's ``notes[]``."""
    return [{"path": note["path"],
             "granularity": note["granularity"],
             "tokens": note["tokens"]}
            for note in pack_result["notes"]]


def pack_inspection_rows(inspection):
    """Rows for the inspection area: one row per engine word, in the
    engine's own constant order.  Each row carries the i18n label key
    (``pack_inspection_`` + word), the verbatim count and the verbatim
    detail (the paths, the labels or the indices the engine named)."""
    rows = []
    for word in sieve_notes.PACK_INSPECTION_WORDS:
        cell = inspection.get(word) or {}
        if word == "placeholder_unfilled":
            detail = list(cell.get("labels") or [])
        elif word == "over_budget":
            detail = list(cell.get("indices") or [])
        else:
            detail = list(cell.get("paths") or [])
        rows.append(("pack_inspection_" + word, cell.get("count", 0),
                     detail))
    return rows


def pack_error_guidance_key(word: str) -> str:
    """The one mapping from the engine's error word to the guidance
    string key: the wording itself lives in sieve_tray_i18n."""
    return "pack_error_" + word


def call_args(component, where_lines, exclude_lines):
    """The engine call arguments of the 2.20.0 selection parts on the
    pack lane: the connected component, the where predicates and the
    exclude paths - the same shared parts the export site and epub
    lanes use.  Every off or empty choice hands no argument at all
    (the engine's own defaults keep the materials byte-identical to
    the previous version).  The pack lane's own choices (the template,
    the goal, the budget and so on) stay where they were - this layer
    carries the three selection parts only."""
    return selection_call_args(component, where_lines, exclude_lines)


def pack_verify_rows(verify_result):
    """Rows for the reproduce-check result: the result word (verbatim)
    and one presence row per cause word, in the engine's own constant
    order (PACK_VERIFY_CAUSES)."""
    causes = list(verify_result.get("causes") or [])
    rows = [("pack_verify_result", verify_result.get("result"))]
    for word in sieve_notes.PACK_VERIFY_CAUSES:
        rows.append(("pack_verify_cause_" + word,
                     causes.count(word)))
    return rows


def reply_quote_rows(reply_result):
    """Rows for the quotes table and the math table (one shared shape,
    measured on the published 0.9.0 wheel): the reply line range, the
    character count, the level word and its i18n key, and the match
    list rendered as ``path:line`` pieces (the engine's own path and
    1-based line, joined with ", ")."""
    return [_reply_block_row(block) for block in
            reply_result.get("quotes", [])]


def reply_math_rows(reply_result):
    """Rows for the math table - the same shape as the quotes."""
    return [_reply_block_row(block) for block in
            reply_result.get("math", [])]


def _reply_block_row(block):
    matches = ", ".join(
        "%s:%s" % (m.get("path"), m.get("line"))
        for m in (block.get("matches") or []))
    return {"lines": _line_range(block.get("start_line"),
                                 block.get("end_line")),
            "chars": block.get("chars"),
            "level": block.get("level"),
            "level_key": "pack_level_" + str(block.get("level")),
            "matches": matches or None}


def _line_range(start, end) -> str:
    if start == end or end is None:
        return str(start)
    return "%s-%s" % (start, end)


def reply_link_rows(reply_result):
    """Rows for the links table: the reply line range, the target, the
    state word and its i18n key, the reason word (verbatim, absent for
    a resolved link) and the in-scope verdict."""
    rows = []
    for link in reply_result.get("links", []):
        state = link.get("state")
        rows.append({"lines": _line_range(link.get("start_line"),
                                          link.get("end_line")),
                     "target": link.get("target"),
                     "state": state,
                     "state_key": "pack_link_state_" + str(state),
                     "reason": link.get("reason"),
                     "in_scope": bool(link.get("in_scope"))})
    return rows


def reply_totals_rows(reply_result):
    """Rows for the totals table in the engine's own layout: the quote
    count, the per-level counts, the math count, the per-level counts,
    the link count, the per-state counts and the in-scope count.  The
    level and state words ride the engine's own sub-dicts in their own
    order (no copy of the vocabulary here)."""
    totals = reply_result["totals"]
    rows = [("pack_totals_quotes", totals["quotes"])]
    for word, count in totals["quotes_by_level"].items():
        rows.append(("pack_level_" + word, count))
    rows.append(("pack_totals_math", totals["math"]))
    for word, count in totals["math_by_level"].items():
        rows.append(("pack_level_" + word, count))
    rows.append(("pack_totals_links", totals["links"]))
    for word, count in totals["links_by_state"].items():
        rows.append(("pack_links_state_" + word, count))
    rows.append(("pack_totals_links_in_scope", totals["links_in_scope"]))
    return rows


def reply_scope_key(in_scope: bool) -> str:
    """The i18n key of the in-scope display word."""
    return "reply_scope_yes" if in_scope else "reply_scope_no"
