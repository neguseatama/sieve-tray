"""
sieve_tray_views.py - the pure decision layer of the 2.44.0
note tables.

The Explore notes screen's fifth tab reads and writes the note tables
(the saved views) only through the Sieve Notes 0.33.0 view lanes: the
listing with the counts, the table a view builds, the CSV / Markdown /
HTML export, and the save / rename / remove writes with their dry runs.
This module imports no Qt, so every decision below is testable without
a QApplication.

Every value it returns is a verbatim piece of a sieve_notes public
return value or a mechanical reshape of one - it never re-decides an
engine verdict and never adds a word to the engine's closed
vocabularies.  The definition file is written only by the engine's own
save / rename / remove lanes (dry run, then execute); this layer never
assembles definition bytes.  The table's cells stay on the screen and
in the exported file - they never reach the history.
"""

import sieve_notes
from sieve_notes import (
    VIEW_COLUMN_FORMS,
    VIEW_EXPORT_FORMATS,
    export_view,
    remove_view,
    rename_view,
    run_view,
    save_view,
    views_vault,
)
import sieve_tray_properties as properties_model

# the closed history actions the table dialogs record (the storage's
# own closed set carries the same words)
TABLE_HISTORY_ACTIONS = ("view_save", "view_edit", "view_remove",
                         "view_rename")

# the characters one suggested export file name replaces with `_` (the
# file-name characters the major desktop systems reserve)
EXPORT_NAME_FORBIDDEN = '\\/:*?"<>|'


def views_listing(vault, file=None):
    """The saved tables' listing rows (the engine's ``views`` lane with
    the counts): one row per view in the file's own order - the file
    position, the name, the column count, the row count and the
    description; a view whose conditions refuse carries the engine's
    reason word instead of a row count.  A broken definition file reads
    back the engine's error word (with the view's number when the
    engine carries one) - the screen keeps the rest of its tabs
    alive."""
    result = sieve_notes.views_vault(vault, file=file, counts=True)
    if result.get("error") is not None:
        return {"rows": [], "error": {"word": str(result.get("error")),
                                      "view": result.get("view")}}
    rows = []
    for view in result.get("views") or []:
        rows.append({
            "view": view.get("view"),
            "name": str(view.get("name") or ""),
            "columns": view.get("columns"),
            "count": view.get("rows"),
            "invalid": bool(view.get("invalid")),
            "reason": view.get("reason"),
            "search": view.get("search"),
            "where": list(view.get("where"))
            if view.get("where") is not None else None,
            "sort": dict(view.get("sort"))
            if view.get("sort") is not None else None,
            "description": view.get("description"),
        })
    return {"rows": rows, "error": None}


def run_view_table(vault, name, lang="ja"):
    """One saved table (the engine's ``view-run`` lane verbatim: the
    columns' keys and the headings in the requested language, the rows
    of ``{"path", "cells"}``, the totals with the uncapped count and
    the ``truncated`` flag).  An unknown name carries the engine's
    ``name_not_found``; a broken file or a refusing view the engine's
    own word."""
    result = run_view(vault, name, lang=lang)
    if result.get("error") is not None:
        return {"error": str(result.get("error")), "columns": [],
                "rows": [], "totals": {}}
    return result


def column_choices(inventory):
    """The column choices one dialog offers: the engine's five closed
    column forms first (the engine's own order), then one
    ``property:KEY`` per key of the vault's inventory (the inventory's
    own order - the note count desc, ties in the keys' own order)."""
    forms = list(VIEW_COLUMN_FORMS[:5])
    for row in (inventory or {}).get("keys") or []:
        forms.append("property:" + str(row["key"]))
    return forms


def dialog_check(vault, name, columns, search, where_texts, sort,
                 description=None, file=None):
    """The engine's own checks one dialog check rides (nothing is
    written): the save's dry run first (the definition's shape), then
    the conditions' spelling through the find lane (the saved searches'
    own check).  Everything reading answers ``{"error": None,
    "totals"}``; the first defect answers the word (the definition
    stage) or the ``bad_predicate`` pair with the 1-based line (the
    condition stage)."""
    dry = save_view(vault, name, columns=list(columns), search=search,
                    where=list(where_texts) if where_texts else None,
                    sort=sort, description=description, file=file,
                    execute=False)
    if dry.get("error") is not None:
        return {"stage": "definition", "error": str(dry.get("error")),
                "reason": str(dry.get("reason") or "") or None,
                "predicate": dry.get("predicate")}
    defect = properties_model.search_predicates_check(vault, where_texts)
    if defect is not None:
        return {"stage": "condition", "error": "bad_predicate",
                "reason": defect["reason"], "line": defect["line"]}
    return {"error": None, "totals": dry.get("totals") or {}}


def view_save_preview(vault, name, columns, search=None, where=None,
                      sort=None, description=None, file=None):
    """The dry run one save rides first: the ``added`` / ``changed`` /
    ``removed`` names the write would carry - nothing is written."""
    return save_view(vault, name, columns=list(columns), search=search,
                     where=list(where) if where else None, sort=sort,
                     description=description, file=file, execute=False)


def view_save_exec(vault, name, columns, search=None, where=None,
                   sort=None, description=None, file=None):
    """The executed save (the engine replaces the same name in
    place)."""
    return save_view(vault, name, columns=list(columns), search=search,
                     where=list(where) if where else None, sort=sort,
                     description=description, file=file, execute=True)


def view_rename_preview(vault, name, new_name, file=None):
    """The dry run one rename rides first."""
    return rename_view(vault, name, new_name, file=file, execute=False)


def view_rename_exec(vault, name, new_name, file=None):
    """The executed rename (the definition file only)."""
    return rename_view(vault, name, new_name, file=file, execute=True)


def view_remove_preview(vault, name, file=None):
    """The dry run one remove rides first."""
    return remove_view(vault, name, file=file, execute=False)


def view_remove_exec(vault, name, file=None):
    """The executed remove (the definition file only)."""
    return remove_view(vault, name, file=file, execute=True)


def view_export_exec(vault, name, fmt, out_path, lang="ja"):
    """The executed export (the engine's ``view-export`` lane: one new
    file, ``output_exists`` and ``output_inside_vault`` refuse before
    anything is written)."""
    return export_view(vault, name, fmt, out_path, lang=lang)


def export_default_name(view_name, fmt):
    """The suggested file name one export dialog opens with: the
    view's name with the reserved file-name characters replaced by
    ``_``, and the format's own extension appended.  A blank name
    suggests nothing."""
    fmt = str(fmt)
    if fmt not in VIEW_EXPORT_FORMATS:
        return ""
    safe = "".join("_" if ch in EXPORT_NAME_FORBIDDEN else ch
                   for ch in str(view_name or ""))
    if not safe:
        return ""
    return safe + "." + fmt


def table_name_from_search(search_name, template):
    """The default name one table from a saved search suggests: the
    screen's own template around the search's name (the search's name
    rides as written)."""
    return str(template).format(name=str(search_name or ""))


def view_history_record(action, result):
    """The allowlisted history row one table action builds: the action
    word and the counts only - the table's name, its columns, its
    conditions, its description and the cells never reach the row (the
    counts ride the write's totals)."""
    totals = (result or {}).get("totals") or {}
    count = int(totals.get("added") or 0) + int(totals.get("changed") or 0) \
        + int(totals.get("removed") or 0)
    return {
        "action": action,
        "key": "",
        "new_key": "",
        "changed": count,
        "unchanged": 0,
        "rejected": 0,
        "undo_log": "",
        "undone": 0,
    }
