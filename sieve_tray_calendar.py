"""
sieve_tray_calendar.py - the pure part of the 2.50.0 calendar tab.

The tab shows the engine's own monthly calendar: ``calendar_month``
draws the grid and counts the dated notes and the due tasks, and this
module only reshapes the engine's return into the screen's parts - the
month choices the box offers, the call's arguments, the day-count rows
and the save text.  It computes no count of its own, adds no word to
the engine's closed vocabularies and carries no figure or table of its
own (the 2.50.0 request §0: Tray hands the arguments to the engine's
``calendar_month`` / ``tasks_vault`` and shows the returns).

One piece reads the vault itself: the month box's default.  The
request §2-1 pins the default to the newest month of the vault's dated
notes - the newest month the engine's own date rule finds - and the
engine 0.41.0 publishes no lane that lists the dated months, so the
choices scan reads the vault's notes and applies the rule the engine
documents on ``calendar_month`` (the frontmatter ``date`` first, else
a ``YYYY-MM-DD`` file stem; a date that is not a real calendar day is
no date).  The scan borrows the engine's own walk (``build_vault_index``:
the inclusion set, the hidden-folder rule, the size caps, the skipped
files) and mirrors only the documented date rule, whose decode policy
and frontmatter shape follow the engine's own reading entry.  The
tests pin the answer to the engine's own ``calendar_month`` counts on
the same vaults (the engine is the oracle; if a later engine changes
the rule, the cross-check falls and says so).

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words ride the i18n layer (the week-start names and
the error names are the engine's own words + the i18n keys); the
vocabulary itself stays with the engine.
"""

import inspect
import re
import unicodedata
from pathlib import Path

import sieve_notes


# ---------------------------------------------------------------------
# the vault's own months: the month box's choices and the default
# ---------------------------------------------------------------------

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
# the engine's own month lengths (leap February handled beside it)
_DAYS_IN_MONTH = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _fold(text: str) -> str:
    """The engine's own common key for name matching (NFC, then
    case-insensitive) - the frontmatter key and the date value read
    through it, exactly as the engine's frontmatter values do."""
    return unicodedata.normalize("NFC", text).casefold()


def _valid_calendar_date(text: str) -> bool:
    """Whether ``YYYY-MM-DD`` names a real calendar day (leap years
    included) - the engine's own verdict, word for word."""
    y, m, d = int(text[0:4]), int(text[5:7]), int(text[8:10])
    if m < 1 or m > 12 or d < 1:
        return False
    limit = _DAYS_IN_MONTH[m - 1]
    if m == 2 and y % 4 == 0 and (y % 100 != 0 or y % 400 == 0):
        limit = 29
    return d <= limit


def _decode_note_text(data: bytes):
    """The engine's own decoding policy (the reading entry's documented
    order: UTF-8 with BOM, then strict UTF-8, then strict CP932; a
    UTF-16/32 BOM is rejected).  ``(text, None)`` or ``(None, reason)``."""
    if data[:4] in (b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff") or \
            data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return None, "unsupported_encoding"
    for encoding in ("utf-8-sig", "utf-8", "cp932"):
        try:
            return data.decode(encoding), None
        except UnicodeDecodeError:
            continue
    return None, "unsupported_encoding"


def _frontmatter_date_value(lines):
    """The folded ``date`` value of the leading ``---`` block, with the
    engine's own three-way verdict: the string when a usable scalar
    rides the key, ``None`` when the key is absent (the stem may then
    answer), ``""`` when a present scalar is not a usable date (no
    fallback).  The shape follows the engine's own frontmatter values:
    the ``KEY: VALUE`` pairs up to the blank line or the closing
    ``---``, whitespace and one pair of surrounding quotes stripped,
    lists and flow collections and empty values counting as no value,
    the first occurrence of the key kept."""
    if not lines or lines[0] != "---":
        return None
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "":
            break
        if lines[i] == "---":
            end = i
            break
    if end is None:
        return None
    value = None
    for line in lines[1:end]:
        key, sep, rest = line.partition(":")
        if not sep:
            continue
        if _fold(key.strip()) != "date":
            continue
        rest = rest.strip()
        if not rest or rest[0] in "[{":
            continue          # no value here - the key stays absent
        if len(rest) >= 2 and rest[0] == rest[-1] and rest[0] in "\"'":
            rest = rest[1:-1].strip()
            if not rest:
                continue      # an empty quoted pair - the key stays absent
        value = _fold(rest)   # the first occurrence wins (setdefault)
        break
    return value


def _date_of_text(rel, text):
    """The ``(year, month)`` of one note's text (the frontmatter date
    first, else the ``YYYY-MM-DD`` file stem), or ``None``.  A present
    but unusable frontmatter value means no date, without falling back
    - the engine's own rule, followed word for word."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    front_value = _frontmatter_date_value(text.split("\n"))
    if front_value is not None:
        candidate = front_value.split(" ")[0]
        if "t" in candidate:
            candidate = candidate.split("t")[0]
        if _DATE_RE.fullmatch(candidate) and \
                _valid_calendar_date(candidate):
            return (int(candidate[0:4]), int(candidate[5:7]))
        return None
    stem = rel.rsplit("/", 1)[-1]
    if stem.lower().endswith(".md"):
        stem = stem[:-3]
    if _DATE_RE.fullmatch(stem) and _valid_calendar_date(stem):
        return (int(stem[0:4]), int(stem[5:7]))
    return None


def _note_month(root: Path, rel: str):
    """The ``(year, month)`` one note carries, read the engine's own
    way: up to one extra byte past the cap, the documented decode
    order, the CRLF-to-LF normalization.  The byte cap rides the
    engine's own default constant - Tray carries no copy."""
    cap = sieve_notes.DEFAULT_MAX_FILE_BYTES
    path = root.joinpath(*rel.split("/"))
    try:
        with open(path, "rb") as fh:
            data = fh.read(cap + 1)
    except OSError:
        return None
    if len(data) > cap:
        return None            # too_large - the engine skips it too
    text, _reason = _decode_note_text(data)
    if text is None:
        return None
    return _date_of_text(rel, text)


def month_choices(vault, *, include_hidden_dirs=False):
    """The month box's choices: the vault's own months, newest first,
    and the default - the newest month of the vault's dated notes, or
    ``None`` when no note carries a date (the screen then shows
    「月を選んでください」).  The walk is the engine's own
    (``build_vault_index``: the inclusion set, the caps, the skipped
    files); the date rule is the engine's documented one, and the
    tests cross-check the answer against the engine's own
    ``calendar_month`` counts."""
    index = sieve_notes.build_vault_index(
        vault, include_hidden_dirs=include_hidden_dirs)
    root = Path(vault)
    months = set()
    for rel in index.note_paths():
        found = _note_month(root, rel)
        if found is not None:
            months.add("%04d-%02d" % found)
    ordered = sorted(months, reverse=True)
    return {"months": ordered,
            "default": ordered[0] if ordered else None}


# ---------------------------------------------------------------------
# the call's arguments: the engine's own names, the plain call plain
# ---------------------------------------------------------------------

def calendar_default_week_start():
    """The engine's own week-start default (the ``calendar_month``
    call's own default - Tray carries no copy)."""
    return inspect.signature(
        sieve_notes.calendar_month).parameters["week_start"].default


def calendar_default_fmt():
    """The engine's own format default (the ``calendar_month`` call's
    own default - Tray carries no copy)."""
    return inspect.signature(
        sieve_notes.calendar_month).parameters["fmt"].default


def calendar_args(*, month, week_start, fmt, tasks,
                  include_hidden_dirs=False, aliases=False,
                  out_path=None):
    """The ``calendar_month`` call's arguments, the engine's own names.

    The plain call stays the plain call: the week start and the format
    ride only when they leave the engine's own defaults (read off the
    engine at call time), the tasks overlay only when chosen, and the
    hidden-folder and alias switches only when their boxes are on - an
    off box hands no argument at all, so the drawn bytes stay the
    engine's own plain answer.  ``out_path`` joins only on a save (the
    engine writes its own output there; an existing file is never
    overwritten).  The words ride the callers - Tray adds none."""
    args = {"month": month}
    if week_start != calendar_default_week_start():
        args["week_start"] = week_start
    if fmt != calendar_default_fmt():
        args["fmt"] = fmt
    if tasks:
        args["tasks"] = True
    if include_hidden_dirs:
        args["include_hidden_dirs"] = True
    if aliases:
        args["aliases"] = True
    if out_path is not None:
        args["out_path"] = out_path
    return args


# ---------------------------------------------------------------------
# 2.52.0: the vault's own years - the year box's choices and the
# default (the same walk the month scan runs, mapped to the years)
# ---------------------------------------------------------------------

def year_choices(vault, *, include_hidden_dirs=False):
    """The year box's choices: the vault's own dated years, newest
    first, and the default - the newest year of the vault's dated
    notes, or ``None`` when no note carries a date.  The walk is the
    month scan's own (the same ``build_vault_index`` walk and the
    same date rule), mapped to the years - one pass serves both
    boxes."""
    months = month_choices(vault,
                           include_hidden_dirs=include_hidden_dirs)
    years = sorted({m[:4] for m in months["months"]}, reverse=True)
    return {"years": years,
            "default": years[0] if years else None}


# ---------------------------------------------------------------------
# 2.52.0: the year call's arguments and the year's summary
# ---------------------------------------------------------------------

def calendar_year_default_week_start():
    """The engine's own week-start default on the ``calendar_year``
    call - Tray carries no copy."""
    return inspect.signature(
        sieve_notes.calendar_year).parameters["week_start"].default


def calendar_year_default_fmt():
    """The engine's own format default on the ``calendar_year`` call -
    Tray carries no copy."""
    return inspect.signature(
        sieve_notes.calendar_year).parameters["fmt"].default


def calendar_year_args(*, year, week_start, fmt,
                       include_hidden_dirs=False, aliases=False,
                       out_path=None):
    """The ``calendar_year`` call's arguments, the engine's own names.

    The plain call stays the plain call: the week start and the format
    ride only when they leave the engine's own defaults (read off the
    engine at call time), and the hidden-folder and alias switches
    only when their boxes are on - an off box hands no argument at
    all, so the drawn bytes stay the engine's own plain answer.
    ``out_path`` joins only on a save (the engine writes its own
    output there; an existing file is never overwritten).  The year
    rides always - the engine carries no default for it.  The words
    ride the callers - Tray adds none."""
    args = {"year": year}
    if week_start != calendar_year_default_week_start():
        args["week_start"] = week_start
    if fmt != calendar_year_default_fmt():
        args["fmt"] = fmt
    if include_hidden_dirs:
        args["include_hidden_dirs"] = True
    if aliases:
        args["aliases"] = True
    if out_path is not None:
        args["out_path"] = out_path
    return args


def calendar_year_summary(result):
    """The year's summary line's numbers, verbatim: the engine's
    ``total`` and the count of the months that carry a dated note
    (the engine's own ``months`` rows, each with its ``total``)."""
    return {"total": result.get("total"),
            "months": sum(1 for month in result.get("months") or []
                          if month.get("total"))}


# ---------------------------------------------------------------------
# the day-count rows and the save text: the engine's return reshaped
# ---------------------------------------------------------------------

def calendar_day_rows(days, *, overlay):
    """The day-count table's rows, straight from the engine's ``days``:
    one row per day the engine answers, the day number and the dated
    note count verbatim (a day the engine keeps out stays out - the
    engine answers the zero days as nothing), and the due-task counts
    only when the run carried the overlay.  A count the engine leaves
    out reads as nothing on the screen's side (``None``); the screen
    shows the empty value, the number itself is the engine's own."""
    rows = []
    for entry in days or []:
        row = {"day": entry.get("day"), "count": entry.get("count")}
        if overlay:
            row["tasks"] = entry.get("tasks")
            row["tasks_open"] = entry.get("tasks_open")
            row["tasks_done"] = entry.get("tasks_done")
            row["tasks_other"] = entry.get("tasks_other")
        rows.append(row)
    return rows


def calendar_summary(result):
    """The summary line's numbers, verbatim: the engine's ``total`` and
    - when the run carried the overlay - its ``tasks_total``."""
    summary = {"total": result.get("total")}
    if "tasks_total" in result:
        summary["tasks_total"] = result["tasks_total"]
    return summary


def calendar_save_text(result):
    """The save's bytes source: the engine's own ``output_text`` string
    as-is (the request §2-5: the save writes the engine's output, byte
    for byte).  An engine error dict answers ``None``."""
    if result.get("error") is not None:
        return None
    return result.get("output_text")
