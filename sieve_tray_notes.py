"""
sieve_tray_notes.py - the pure observation-model layer of the 2.7.0
Notes page.

The page shows a read-only observation of a Sieve Notes vault.  Every
value it displays is a verbatim piece of a sieve_notes public return
value: the functions below only reshape the returned dicts into table
rows - they never compute a new value, never add a word to the engine's
closed vocabularies and never fill a gap (the 2.7.0 request §0-3 / §8-1:
if the API does not deliver a value the page reports that and stops;
Tray does not make it up).

The layer imports no Qt, so the row builders are testable without a
QApplication.  The words themselves (the link states, the finding
kinds, the skip reasons, the plan states and order keys) are read from
the engine module at call time - Tray carries no copy of them (NO-T09).

Display wording rides the i18n layer: each row carries the i18n key of
its label, built from the engine word (``notes_link_state_`` + word
and so on).  sieve_tray_i18n carries the per-word display strings for
both languages; the closed vocabulary itself stays here.
"""

import inspect

import sieve_notes


def notes_overview_totals_rows(index_result):
    """Rows for the 概要 totals table: ``(i18n key, verbatim value)``.

    The order is the engine's own totals layout: the note count, the
    link counts by type (the LINK_TYPES words), the link counts by
    state (the LINK_STATES words), the orphan count, the excluded
    folder count, then the skipped-file counts by reason (the
    SKIP_REASONS words).  ``index_result`` is the return value of
    sieve_notes.index_vault (explain=True's return has the same totals
    - measured on the published 0.5.0 wheel - so one call can serve
    the overview and the candidates join).
    """
    totals = index_result["totals"]
    rows = [("notes_total", totals["notes"])]
    for word in sieve_notes.LINK_TYPES:
        rows.append(("notes_link_type_" + word, totals["links"][word]))
    for word in sieve_notes.LINK_STATES:
        rows.append(
            ("notes_link_state_" + word, totals["link_states"][word]))
    # v2.18.0: the alias-resolved count rides after the link states -
    # only when the return carries it (a call without the aliases
    # argument adds no row)
    if "alias_resolved" in totals:
        rows.append(("notes_alias_resolved", totals["alias_resolved"]))
    rows.append(("notes_orphan", totals["orphan_notes"]))
    rows.append(("notes_excluded_dirs", totals["excluded_dirs"]))
    for word in sieve_notes.SKIP_REASONS:
        rows.append(("notes_skip_" + word, totals["skipped"][word]))
    return rows


def notes_overview_note_rows(index_result):
    """Rows for the 概要 per-note table: one dict per engine ``notes[]``
    row, every field verbatim (the path, the per-state link counts, the
    per-type link counts, the backlinks, the collapsed blocks, the
    comments and the math counts)."""
    rows = []
    for note in index_result["notes"]:
        row = {"path": note["path"]}
        for word in sieve_notes.LINK_STATES:
            row["state_" + word] = note["links"][word]
        for word in sieve_notes.LINK_TYPES:
            row["type_" + word] = note["links_by_type"][word]
        row["backlinks"] = note["backlinks"]
        row["collapsed_blocks"] = note["collapsed_blocks"]
        row["comments"] = note["comments"]
        row["math_blocks"] = note["math_blocks"]
        row["math_inline"] = note["math_inline"]
        rows.append(row)
    return rows


def notes_findings_model(diagnose_result, index_explain_result=None):
    """The 所見 model: the counts and the finding rows verbatim, plus a
    candidates column joined from index_vault(explain=True).

    The candidates are NOT a diagnose field (measured on 0.5.0: the
    findings carry note / line / kind and, where they apply, name /
    paths).  The join is the 2026-12-03 provisional ruling (the
    pre-work report §1.3, option 1): for each finding row, the
    broken-links row of the same (note, line) supplies its candidates
    when that row's reason is a ``several_*`` word - both lists come
    out of the engine return values unchanged.  A finding with no
    matching row shows an empty candidates cell.
    """
    counts = dict(diagnose_result["counts"])
    lookup = {}
    if index_explain_result is not None:
        for row in index_explain_result.get("broken_links", []):
            lookup.setdefault((row.get("note"), row.get("line")), row)
    rows = []
    for finding in diagnose_result.get("findings", []):
        row = {"note": finding.get("note"), "line": finding.get("line"),
               "kind": finding.get("kind"), "name": finding.get("name"),
               "paths": finding.get("paths"), "candidates": None}
        hit = lookup.get((row["note"], row["line"]))
        if hit is not None and \
                str(hit.get("reason", "")).startswith("several"):
            row["candidates"] = list(hit.get("candidates") or [])
        # 2.43.0: a search finding rides its reason in the name cell -
        # the engine's own reason word (`unknown_predicate`), verbatim
        # when the engine carries one and the finding's own name cell
        # is empty (the counts table and the kind column name the kind)
        if row["name"] is None and finding.get("reason") is not None:
            row["name"] = str(finding.get("reason"))
        rows.append(row)
    return {"counts": counts, "rows": rows}


def notes_check_words(check_states):
    """The diagnose check words one run carries, the engine's own order
    (``DIAGNOSE_CHECKS``).  The states dict the page builds carries one
    boolean per word it read off the same engine list, so a replaced
    or widened engine list flows through unchanged - Tray carries no
    copy of the words."""
    return tuple(w for w in sieve_notes.DIAGNOSE_CHECKS
                 if check_states.get(w))


def notes_finding_name_cell(row):
    """The findings table's name cell: the finding's own ``name``; a
    duplicate-content group shows the group's paths beside the
    checksum (the same column the duplicate-name kind uses).  Both
    pieces ride the engine's return verbatim - the cell only joins
    them."""
    paths = row.get("paths")
    if paths:
        return ", ".join(paths) + " / " + str(row.get("name"))
    return row.get("name")


def notes_tag_model(tags_result):
    """The タグ model: the tag rows verbatim (name / notes /
    occurrences / inline / frontmatter) and the totals rows in the
    engine's own layout (the per-reason skipped counts ride the
    SKIP_REASONS words)."""
    rows = []
    for tag in tags_result["tags"]:
        rows.append({"name": tag["name"], "notes": tag["notes"],
                     "occurrences": tag["occurrences"],
                     "inline": tag["inline"],
                     "frontmatter": tag["frontmatter"]})
    totals = tags_result["totals"]
    total_rows = [
        ("notes_tags_total_notes", totals["notes"]),
        ("notes_tags_with_notes", totals["notes_with_tags"]),
        ("notes_tags_distinct", totals["tags_distinct"]),
        ("notes_tags_occurrences", totals["tag_occurrences"]),
        ("notes_tags_frontmatter_ignored", totals["frontmatter_ignored"]),
        ("notes_tags_excluded_dirs", totals["excluded_dirs"]),
    ]
    for word in sieve_notes.SKIP_REASONS:
        total_rows.append(("notes_skip_" + word, totals["skipped"][word]))
    return {"rows": rows, "totals": total_rows}


def notes_plan_model(plan_result):
    """The 整理の計画 model.  The two engine modes return different
    shapes (measured on the published 0.5.0 wheel) and the model keeps
    them apart:

    - an engine error dict (both modes given, or neither) comes back
      verbatim under ``{"mode": "error", "error": {...}}``;
    - ``mode == "order"`` (the 並べ方 ranking) carries ``key``,
      ``unresolved_lines`` and one flat row per ranked note (folder /
      rank / path / value - the order mode has no totals and no plans);
    - ``mode == "rules"`` (the 規則 plan) carries the totals rows (the
      PLAN_STATES words), the plan rows (path / state / destination /
      rule), the transitions counts, the changed-link rows and the
      before/after link-state counts - all verbatim.
    """
    if plan_result.get("error") is not None:
        return {"mode": "error", "error": dict(plan_result)}
    mode = plan_result.get("mode")
    if mode == "order":
        rows = []
        for folder in plan_result.get("folders", []):
            for note in folder.get("notes", []):
                rows.append({"folder": folder.get("folder"),
                             "rank": note.get("rank"),
                             "path": note.get("path"),
                             "value": note.get("value")})
        return {"mode": "order", "key": plan_result.get("key"),
                "rows": rows,
                "unresolved_lines": plan_result.get("unresolved_lines")}
    totals = plan_result["totals"]
    total_rows = [("notes_plan_total_notes", totals["notes"])]
    for word in sieve_notes.PLAN_STATES:
        total_rows.append(("notes_plan_state_" + word, totals[word]))
    rows = []
    for plan in plan_result.get("plans", []):
        rows.append({"path": plan["path"], "state": plan["state"],
                     "destination": plan.get("destination"),
                     "rule": plan.get("rule")})
    changed = []
    for link in plan_result.get("changed_links", []):
        changed.append({"note": link["note"], "line": link["line"],
                        "link_type": link["link_type"],
                        "from": link.get("from"), "to": link.get("to")})
    return {"mode": mode, "totals": total_rows, "rows": rows,
            "transitions": dict(plan_result.get("transitions") or {}),
            "changed_rows": changed,
            "links_before": dict(plan_result.get("links_before") or {}),
            "links_after": dict(plan_result.get("links_after") or {})}


def notes_graph_output(graph_result):
    """The リンク図 output: the engine's ``output_text`` string as-is
    (the bytes the save writes), the color groups verbatim when the
    run carries them (the legend's rows), or the engine error dict
    verbatim (``too_many_nodes`` when the vault exceeds the engine's
    default node cap - Tray does not raise the cap)."""
    if graph_result.get("error") is not None:
        return {"error": dict(graph_result)}
    return {"view": graph_result.get("view"),
            "output_text": graph_result.get("output_text"),
            "groups": list(graph_result.get("groups") or [])}


# the engine's own words ride at call time (the module's own rule);
# the no-color word reads off the graph call's own default, the
# currentcolor word off the themes' pair (the unpack names the shape
# loudly if the engine ever changes it)


def notes_graph_color_default():
    """The engine's own no-color word (the color argument's default on
    the graph call - Tray carries no copy)."""
    return inspect.signature(
        sieve_notes.graph_vault).parameters["color_by"].default


def notes_graph_currentcolor_theme():
    """The engine's own currentcolor theme word (the second word of
    the engine's ``GRAPH_THEMES`` pair - Tray carries no copy)."""
    _fixed, currentcolor = sieve_notes.GRAPH_THEMES
    return currentcolor


def notes_graph_color_words():
    """The color words in the screen's own order: the engine's own
    no-color word first, then the rest in the engine's own order (the
    words ride the engine's ``GRAPH_COLOR_KEYS`` - Tray carries no
    copy)."""
    none_word = notes_graph_color_default()
    return [none_word] + [word for word in sieve_notes.GRAPH_COLOR_KEYS
                          if word != none_word]


def notes_graph_args(*, view, fmt, include_hidden_dirs, aliases=False,
                     focus=None, depth=None, search=None, color_by=None,
                     mark_orphans=False):
    """The graph call's arguments, the engine's own names.

    The nothing-selected run hands the plain call's arguments alone -
    the same shape the 2.46.0 screen handed the engine, so the drawn
    bytes stay the same.  An argument joins only when its item is
    chosen: the depth rides the focus (the engine answers
    ``invalid_option`` for a depth without one), the color joins when
    the choice is not the engine's own no-color word, and the theme
    and the orphan mark ride the svg figure only (the engine's own
    rule) - the screen draws the svg with the engine's currentcolor
    theme so the color pass follows the light and the dark scheme.
    The words ride the callers - Tray adds none."""
    args = {"view": view, "fmt": fmt,
            "include_hidden_dirs": bool(include_hidden_dirs)}
    if aliases:
        args["aliases"] = True
    narrowed = False
    if focus:
        args["focus"] = focus
        if depth is not None:
            args["depth"] = depth
        narrowed = True
    if search:
        args["search"] = search
        narrowed = True
    if color_by and color_by != notes_graph_color_default():
        args["color_by"] = color_by
        narrowed = True
    if mark_orphans and fmt == "svg":
        args["mark_orphans"] = True
        narrowed = True
    if narrowed and fmt == "svg":
        args["theme"] = notes_graph_currentcolor_theme()
    return args


def notes_graph_focus_choices(index_result):
    """The vault's note paths in the engine's own order (the overview
    table's own rows) - the focus box's choices."""
    return [note["path"] for note in index_result["notes"]]


def notes_graph_legend_rows(groups):
    """The legend's rows: one ``(name, color, count)`` tuple per color
    group, every piece the engine's own return verbatim (the engine's
    own group order)."""
    return [(str(group.get("key")), str(group.get("color")),
             group.get("count")) for group in groups or []]


def line_ranges(numbers):
    """The engine's line numbers as the compact strings the tables
    show: consecutive runs join with ``-``, disjoint runs with ``, ``
    (``[16, 17, 18, 19, 20]`` reads ``16-20``)."""
    if not numbers:
        return ""
    runs = []
    start = prev = int(numbers[0])
    for number in numbers[1:]:
        number = int(number)
        if number == prev + 1:
            prev = number
            continue
        runs.append((start, prev))
        start = prev = number
    runs.append((start, prev))
    return ", ".join(f"{a}-{b}" if b > a else f"{a}" for a, b in runs)


def notes_tasks_model(tasks_result):
    """The タスク model: the totals rows in the engine's own layout
    and the per-note rows verbatim - the counts and the line numbers
    only.  The engine never emits the task text and the model never
    asks for it.  An engine error dict comes back verbatim under
    ``error``.

    2.50.0: a run that carried ``due_month`` brings the due counts
    home, and the rows grow only then - the totals gain the five due
    rows (``due`` / ``due_open`` / ``due_done`` / ``due_other`` /
    ``bad_due``, the engine's own keys and order) and every per-note
    row gains its ``due`` cell.  A run without the month answers the
    2.49.0 shape byte for byte: no due key in the return, no due row,
    no due cell - the plain run stays the plain run (the request §0)."""
    if tasks_result.get("error") is not None:
        return {"error": dict(tasks_result)}
    totals = tasks_result["totals"]
    total_rows = [
        ("notes_tasks_total_notes", totals["notes"]),
        ("notes_tasks_total_with", totals["notes_with_tasks"]),
        ("notes_tasks_total_open", totals["open"]),
        ("notes_tasks_total_done", totals["done"]),
        ("notes_tasks_total_other", totals["other"]),
    ]
    with_due = "due" in totals
    if with_due:
        total_rows += [
            ("notes_tasks_total_due", totals["due"]),
            ("notes_tasks_total_due_open", totals["due_open"]),
            ("notes_tasks_total_due_done", totals["due_done"]),
            ("notes_tasks_total_due_other", totals["due_other"]),
            ("notes_tasks_total_bad_due", totals["bad_due"]),
        ]
    rows = []
    for note in tasks_result.get("notes", []):
        row = {"note": note["note"], "open": note["open"],
               "done": note["done"], "other": note["other"],
               "lines": line_ranges(note.get("lines", []))}
        if with_due:
            row["due"] = note.get("due")
        rows.append(row)
    return {"totals": total_rows, "rows": rows}
