"""
sieve_tray_rename.py - the pure model layer of the 2.12.0 editor-page
features: the note rename (plan, execute, undo) and the HTML export.

The same contract as sieve_tray_pack.py and sieve_tray_notes.py: every
value the page shows is a verbatim piece of a sieve_notes public return
value - the functions below only reshape the returned dicts into table
rows and i18n keys, they never compute a new value, never add a word to
the engine's closed vocabularies and never fill a gap.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words (the error words, the invalid-name reasons)
are read from the engine module at call time - Tray carries no copy of
them.

The undo-log bookkeeping helpers at the bottom touch the tray's own
settings-store directory only (never the vault): the rename's undo log
lives outside the vault, the tray keeps the newest twenty and prunes
the rest.
"""

import re
from pathlib import Path

import sieve_notes

# the tray's own undo-log folder under the settings store (outside
# every vault)
RENAME_LOGS_DIR_NAME = "rename-logs"

# the undo log file name: one execution, one log, sortable by name
_LOG_STAMP = re.compile(r"rename-\d{4}\d{2}\d{2}T\d{6}\d+\.json\Z")
RENAME_LOG_LIMIT = 20


def with_md_extension(name):
    """The name the engine receives: the tray appends ``.md`` when the
    typed name carries no markdown extension of its own (the engine
    uses the name verbatim, so a bare ``手引き`` would rename to a
    file without the extension).  The check is case-insensitive, so a
    typed ``使い方.MD`` stays ``使い方.MD`` - the engine answers
    ``case_only`` itself."""
    text = (name or "").strip()
    if not text:
        return text
    if text.lower().endswith(".md"):
        return text
    return text + ".md"


def rename_plan_rows(plan_result):
    """The preview rows: the totals (the moves, the link rewrites, the
    ambiguous links kept) and the per-location rows verbatim (the
    moved paths and the ``path`` / ``line`` pairs of the rewrites).
    An engine error dict comes back verbatim under ``error``."""
    if plan_result.get("error") is not None:
        return {"error": dict(plan_result)}
    moves = [{"from": m["from"], "to": m["to"]}
             for m in plan_result.get("moves", [])]
    rewrites = [{"path": r["path"], "line": r["line"]}
                for r in plan_result.get("rewrites", [])]
    totals = [
        ("rename_plan_total_moves", len(moves)),
        ("rename_plan_total_rewrites", plan_result.get("rewrite_count")),
        ("rename_plan_total_ambiguous", plan_result.get("ambiguous_count")),
    ]
    return {"totals": totals, "moves": moves, "rewrites": rewrites}


def rewrite_locations(rewrites):
    """The rewrite places as the ``path:line`` strings the reply-check
    rows already show - the same verbatim pairing, one label."""
    return [f"{r['path']}:{r['line']}" for r in rewrites]


def rename_error_guidance_key(word):
    """The rejection word's guidance key - the one mapping table the
    page shows the engine's refusals through (``rename_error_`` +
    word)."""
    return "rename_error_" + str(word)


def rename_reason_key(word):
    """The invalid-name reason's display key (``rename_reason_`` +
    word).  The words ride the engine's own ``NAME_ERRORS`` constant."""
    return "rename_reason_" + str(word)


def rename_reason_words():
    """The engine's own closed reason list (the display keys above are
    complete against it)."""
    return tuple(sieve_notes.NAME_ERRORS)


def rename_error_words():
    """The refusal words the rename guidance covers: the engine's own
    ``RENAME_ERROR_WORDS`` plus the two generic words the rename flow
    can answer with (``invalid_name`` with its reason, and
    ``invalid_option``)."""
    return tuple(sieve_notes.RENAME_ERROR_WORDS) + \
        ("invalid_name", "invalid_option")


def html_export_error_words():
    """The export refusals, the engine's own
    ``EXPORT_HTML_ERROR_WORDS`` list."""
    return tuple(sieve_notes.EXPORT_HTML_ERROR_WORDS)


def undo_action_words():
    """The undo result words, the engine's own ``ACTION_WORDS`` (the
    undo shows ``undone`` / ``already_undone`` and can stop with
    ``blocked``)."""
    return tuple(sieve_notes.ACTION_WORDS)


def undo_result_rows(undo_result):
    """The undo rows: the action word's display key and the totals the
    engine names (the moves, the rewritten links, the rewritten notes)
    - verbatim values, plus the blocked count when the undo stopped."""
    action = undo_result.get("action")
    totals = undo_result.get("totals") or {}
    rows = [("rename_undo_word_" + str(action),
             undo_result.get("action"))]
    rows.append(("rename_undo_total_moves", totals.get("moves")))
    rows.append(("rename_undo_total_links",
                 totals.get("rewritten_links")))
    rows.append(("rename_undo_total_notes",
                 totals.get("rewritten_notes")))
    rows.append(("rename_undo_total_blocked",
                 len(undo_result.get("blocked") or [])))
    return rows


def undo_affected_paths(undo_result):
    """The paths the undo touched (the moved notes and the rewritten
    notes) - the open tabs the page reloads after the undo runs."""
    paths = set()
    for plan in undo_result.get("plans", []):
        for key in ("path", "new_path"):
            if plan.get(key):
                paths.add(plan[key])
    for rewrite in undo_result.get("rewrites", []):
        if rewrite.get("note"):
            paths.add(rewrite["note"])
    return sorted(paths)


def html_export_status(export_result):
    """The export status: ``(i18n key, kwargs)`` for the exported
    path, or the guidance key of the engine's refusal word.  The
    ``output_inside_vault`` / ``output_exists`` words are the engine's
    own - Tray adds none."""
    if export_result.get("error") is not None:
        return ("export_error_" + str(export_result["error"]), {})
    return ("editor_html_status_exported",
            {"name": export_result.get("path")})


# ---------------------------------------------------------------------
# the undo-log bookkeeping (the tray's settings store, never the vault)
# ---------------------------------------------------------------------

def rename_log_name(stamp):
    """One execution's log file name (sortable by name, unique per
    stamp)."""
    return f"rename-{stamp}.json"


def is_rename_log_name(name):
    """Whether a file name is one of the tray's own undo logs (the
    prune keeps only these)."""
    return bool(_LOG_STAMP.match(name))


def prune_rename_logs(log_dir, limit=RENAME_LOG_LIMIT):
    """Keep the newest ``limit`` logs, delete the rest (oldest first).
    Returns the kept names, newest first - the list the undo rides."""
    log_dir = Path(log_dir)
    if not log_dir.is_dir():
        return []
    names = sorted(p.name for p in log_dir.iterdir()
                   if p.is_file() and is_rename_log_name(p.name))
    for name in names[:max(0, len(names) - int(limit))]:
        try:
            (log_dir / name).unlink()
        except OSError:
            pass
    # newest first
    return sorted((p.name for p in log_dir.iterdir()
                   if p.is_file() and is_rename_log_name(p.name)),
                  reverse=True)


def newest_rename_log(log_dir):
    """The path of the newest kept log, or ``None`` when the store is
    empty (the undo says so itself)."""
    kept = prune_rename_logs(log_dir)
    if not kept:
        return None
    return Path(log_dir) / kept[0]


def rename_log_path(settings_dir, stamp):
    """The undo log's path: the tray's own store folder under the
    settings directory - outside every vault."""
    return Path(settings_dir) / RENAME_LOGS_DIR_NAME / \
        rename_log_name(stamp)
