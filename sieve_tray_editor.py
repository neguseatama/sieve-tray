"""
sieve_tray_editor.py - the pure decision layer of the 2.8.0 editor page.

The page writes notes only through the sieve_notes public save core
(``save_note`` / ``save_note_as`` / ``create_note``) and writes the
recovery drafts only through ``write_recovery`` (outside the vault).
This layer imports no Qt, so every decision below is testable without
a QApplication: the status-bar parts, the size units, the debounce
judgment, the recovery decision, the template fill and the highlight
spans.  Every value it returns is a verbatim piece of a sieve_notes
public return value or a mechanical reshape of one - it never
re-decides an engine verdict and never adds a word to the engine's
closed vocabularies (the editor ruling: a missing value is
reported as an engine gap, never filled here).
"""

from pathlib import Path
import os

import sieve_notes

# the color-coding cutoff (the color-coding cutoff): notes above this
# many characters keep the plain view, with the one-line notice.
EDITOR_HIGHLIGHT_LIMIT = 200_000

# the folder-entry cap for the file-open lanes (the 2.9.0 request): a
# folder that holds more entries than this asks once before it loads.
FOLDER_ENTRY_CAP = 20000

# the five block kinds the color coding covers - the
# word set rides the engine's BLOCK_TYPES, the page just picks these.
HIGHLIGHT_BLOCK_KINDS = ("heading", "code", "quote", "list_item",
                         "frontmatter")

# the recovery thresholds the page passes to the engine's pure
# function (the tray counts and hands the numbers over)
RECOVERY_CHANGE_LIMIT = 20
RECOVERY_IDLE_LIMIT = 5

# the status-bar refresh pauses this long after the last keystroke
# (200-300 ms after the typing stops)
STATUS_DEBOUNCE_MS = 250

# the recovery folder lives under the settings store directory,
# outside any vault
RECOVERY_DIR_NAME = "recovery"


def recovery_dir_for(settings_dir):
    """The recovery folder under the settings store directory."""
    return Path(settings_dir) / RECOVERY_DIR_NAME


def recovery_due(changes_since_last, idle_seconds,
                 change_limit=RECOVERY_CHANGE_LIMIT,
                 idle_limit=RECOVERY_IDLE_LIMIT):
    """The engine's own pure judgment, handed the tray's counters."""
    return sieve_notes.should_write_recovery(
        changes_since_last, idle_seconds,
        change_limit=change_limit, idle_limit=idle_limit)


def write_recovery(recovery_dir, vault, relpath, text, base_sha256):
    """The recovery write through the engine's public function."""
    return sieve_notes.write_recovery(
        recovery_dir, vault, relpath, text,
        base_sha256=base_sha256)


def list_recovery(recovery_dir, vault):
    """The engine's own list (relpath / base_sha256 / text / base_unchanged)."""
    return sieve_notes.list_recovery(recovery_dir, vault)


def discard_recovery(recovery_dir, vault, relpath):
    """Drop one note's recovery draft through the engine."""
    return sieve_notes.discard_recovery(recovery_dir, vault, relpath)


def status_parts(text, encoding, bom, newline):
    """The status-bar numbers, verbatim from ``sieve_notes.text_metrics``.

    ``encoding`` / ``bom`` / ``newline`` are the open_note values, so
    the byte count is the byte count the save would produce.  ``bytes``
    is ``None`` exactly when the note holds a character the encoding
    cannot save - the engine's own verdict."""
    return sieve_notes.text_metrics(text, encoding=encoding, bom=bom,
                                    newline=newline)


def selection_parts(text, encoding):
    """The selection's own numbers (no BOM, LF assumption is the
    buffer's own: the selected text carries the buffer's real
    characters, and the byte count uses the note's encoding)."""
    return sieve_notes.text_metrics(text, encoding=encoding)


def thousands(n):
    """The 1,240 form of the request's example."""
    return format(int(n), ",")


def size_label(n):
    """B under 1,024, KB from 1,024, MB from 1,048,576; one decimal
    place on KB and MB (the unit boundaries: 1,023 / 1,024 /
    1,048,575 / 1,048,576)."""
    n = int(n)
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def debounce_due(now_ms, last_ms, interval_ms=STATUS_DEBOUNCE_MS):
    """True when the pause since the last keystroke has lasted long
    enough for the status refresh (the pure judgment the tests pin)."""
    return now_ms - last_ms >= interval_ms


def highlight_spans(text):
    """The highlight spans for the five kinds, from the engine's own
    block tree: ``[(start_line, end_line, kind)]`` with 1-based
    inclusive line numbers, in document order.  Only heading, code,
    quote, list_item and frontmatter join; the
    other kinds stay plain."""
    tree = sieve_notes.block_tree(text)
    spans = []
    for block in tree.get("blocks", []):
        kind = block.get("type")
        if kind in HIGHLIGHT_BLOCK_KINDS:
            # the engine's lines are 1-based inclusive already
            lines = block.get("lines") or [0, 0]
            spans.append((lines[0], lines[1], kind))
    return spans


def heading_rows(text):
    """The heading list rows: ``[(line, display_text)]`` - the line is
    the engine's heading line (1-based) and the display text is that
    line of the buffer with the leading ``#`` marks and blanks shaved
    (the buffer's own text, no new words)."""
    rows = []
    tree = sieve_notes.block_tree(text)
    lines = text.split("\n")
    for block in tree.get("blocks", []):
        if block.get("type") != "heading":
            continue
        no = block["lines"][0]  # the engine's line numbers are 1-based
        raw = lines[no - 1] if 0 <= no - 1 < len(lines) else ""
        rows.append((no, raw.lstrip("#").strip()))
    return rows


def outlink_model(buffer_text, index, relpath):
    """The outgoing-link model of one buffer, verbatim from the
    engine's ``resolve_note``: the state counts (resolved / broken /
    ambiguous / fragment_missing) and the unresolved rows (line, name,
    reason, candidates) - the same rows ``index --explain`` prints."""
    result = index.resolve_note(relpath, buffer_text)
    return {"counts": dict(result.get("links", {})),
            "rows": list(result.get("broken_links", [])),
            "verbatim": result}


def backlink_count(index, relpath):
    """The backlinks count of one saved note, verbatim.  (The list of
    the linking notes is NOT in the 0.7.1 public API - ``backlinks``
    reports the count only - so the page shows the count and the gap
    is reported, never filled.)"""
    return index.backlinks(relpath)


def read_only_reason_key(reason):
    """The i18n key of a read_only reason (the engine's six words)."""
    return "editor_read_only_reason_" + reason


def encoding_key(encoding):
    """The i18n key of an encoding word (utf-8 -> editor_enc_utf_8)."""
    return "editor_enc_" + str(encoding).replace("-", "_")


def newline_key(newline):
    """The i18n key of a newline word (the engine's four kinds)."""
    return "editor_newline_" + str(newline).replace("-", "_")


def outlink_state_key(word):
    """The i18n key of a link state (the engine's four states)."""
    return "editor_link_state_" + word


def outlink_reason_key(word):
    """The i18n key of a link reason (the engine's closed words)."""
    return "editor_reason_" + word


def template_asks(text):
    """The ``{{ask:...}}`` holes of one template, in file order:
    ``[(inner_text, placeholder)]``.  The placeholder keeps the exact
    ``{{ask:...}}`` spelling so one pass can fill it."""
    asks = []
    for token, inner in _iter_holes(text):
        if token == "ask" and inner is not None:
            asks.append((inner, "{{ask:" + inner + "}}"))
    return asks


def complete_note_suffix(name):
    """Append ``.md`` to a note name that carries no extension, so the
    new note joins the tree as a note: a suffix-less file is indexed as
    an attachment, and the tree never opens an attachment.  A name that
    already ends with a dot stays as it is - the engine names that
    verdict (`invalid_name` / `trailing_dot_or_space`) and the page
    never re-decides it.  A folder-prefixed name is judged by its last
    segment only."""
    base = name.rpartition("/")[2]
    if base.endswith("."):
        return name
    stem, dot, suffix = base.rpartition(".")
    if dot and stem and suffix:
        return name
    return name + ".md"


def fill_template(text, *, title, date, ask=None):
    """One pass of plain string replacement: ``{{title}}`` gets the
    note title, ``{{date}}`` gets today's YYYY-MM-DD (handed in by the
    caller), every ``{{ask:...}}`` hole gets its answer (an empty
    answer is allowed - the hole then just disappears).  The result is
    NOT re-expanded: a filled value that itself contains ``{{...}}``
    stays literal."""
    out = text
    out = out.replace("{{title}}", title or "")
    out = out.replace("{{date}}", date or "")
    for inner, placeholder in template_asks(text):
        answer = (ask or {}).get(inner, "")
        out = out.replace(placeholder, answer)
    return out


def _iter_holes(text):
    """The ``{{name}}`` / ``{{name:value}}`` holes of a template, in
    file order: ``[(name, value_or_None)]``."""
    holes = []
    i = 0
    while True:
        i = text.find("{{", i)
        if i < 0:
            return holes
        j = text.find("}}", i + 2)
        if j < 0:
            return holes
        inner = text[i + 2:j]
        name, sep, value = inner.partition(":")
        holes.append((name.strip(), value if sep else None))
        i = j + 2


# ---------------------------------------------------------------------------
# 2.9.0: the file-open lanes (the editor's ファイルを開く and the notes
# page's ファイルを選ぶ).  Two pure pieces, no Qt: the capped entry count
# that asks once before a large folder loads, and the window registry
# that keeps one note in one window.
# ---------------------------------------------------------------------------

def count_entries_capped(root, cap=FOLDER_ENTRY_CAP):
    """``(counted, exceeded)`` for the folder ``root`` - files and
    folders counted together, the walk stops as soon as the count
    passes ``cap`` (``counted`` then reads exactly ``cap`` and
    ``exceeded`` is True).  A folder that cannot be entered counts as
    one entry and adds nothing; the walk never raises for an
    unreadable entry."""
    root = Path(root)
    counted = 0
    try:
        top = list(os.scandir(root))
    except OSError:
        return (0, False)
    stack = [iter(top)]
    while stack:
        try:
            entry = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        counted += 1
        if counted >= cap:
            # the cap is met - one more possible entry means exceeded
            try:
                next(stack[-1])
                return (cap, True)
            except StopIteration:
                pass
            # the last entry of this level: the walk may still continue
            # one level down from an earlier directory entry
            exceeded = _has_more_below(stack)
            return (cap, exceeded) if exceeded else (counted, False)
        try:
            if entry.is_dir(follow_symlinks=False):
                stack.append(iter(os.scandir(entry.path)))
        except OSError:
            pass
    return (counted, False)


def _has_more_below(stack):
    """True when any pending iterator on the stack can still yield
    (one yield is enough - the caller stops the walk anyway)."""
    for it in stack:
        try:
            next(it)
        except StopIteration:
            continue
        return True
    return False


class NoteWindowRegistry:
    """Which window holds which note (the 2.9.0 editor windows).

    Pure Python, no Qt: the keys are the note files' absolute paths as
    the caller normalizes them (``os.path.normcase(os.path.realpath(
    ...))``), the owners are the windows' own identifiers.  One note
    lives in one window: ``claim`` grants a free key and names the
    holder of a taken one, ``release`` frees a key only for its
    holder, and ``release_owner`` frees everything a closing window
    held."""

    def __init__(self):
        self._holders = {}

    @staticmethod
    def key_for(path):
        """The registry key of one note path (absolute, case-folded
        where the OS folds case, symlinks resolved)."""
        return os.path.normcase(os.path.realpath(str(path)))

    def owner_of(self, key):
        """The owner holding ``key``, or ``None``."""
        return self._holders.get(key)

    def claim(self, key, owner):
        """``("granted", owner)`` for a free key, ``("held", holder)``
        when another owner already holds it.  Re-claiming a key the
        same owner already holds grants again (idempotent)."""
        holder = self._holders.get(key)
        if holder is None:
            self._holders[key] = owner
            return ("granted", owner)
        if holder == owner:
            return ("granted", owner)
        return ("held", holder)

    def release(self, key, owner):
        """Free ``key`` only when ``owner`` is its holder; ``False``
        leaves the registry unchanged."""
        if self._holders.get(key) == owner:
            del self._holders[key]
            return True
        return False

    def release_owner(self, owner):
        """Free every key ``owner`` holds; returns the freed keys."""
        freed = [key for key, holder in self._holders.items()
                 if holder == owner]
        for key in freed:
            del self._holders[key]
        return freed
