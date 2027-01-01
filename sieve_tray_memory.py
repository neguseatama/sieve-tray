"""
sieve_tray_memory.py - the pure part of the 2.53.0 Session & Memory
page.

The page shows the memory database the AI clients write through MCP:
``sieve-recall`` is the engine, and every number and every text the
page shows is a verbatim piece of an engine return - this module only
reshapes the returns into the screen's parts.  It computes no count of
its own, adds no word to the engine's closed vocabularies, and carries
no copy of any engine constant: the review, category, drift, status
and error words ride the engine's own ``REVIEW_STATES``,
``DECISION_CATEGORIES``, ``DRIFT_STATES``, ``CHECKPOINT_STATUSES`` and
``ERROR_WORDS``, read at run time, and the word names live in the i18n
layer under the ``memory_review_<word>`` / ``memory_category_<word>`` /
``memory_drift_<word>`` / ``memory_status_<word>`` /
``memory_error_<word>`` keys.  2.54.0 adds the doctor's own five kinds
(``DOCTOR_KINDS``) under the ``memory_doctor_<kind>`` keys, the same
run-time read.

One piece touches the file system on its own: the existence check.
The engine's ``_connect`` creates a missing database file (and its
parent folder) the first time any read or write entry runs - the 2.53.0
request pins the page to open without creating either, so the page
asks ``memory_db_ready`` first and shows the empty-state guidance
instead of calling the engine when the file is not there.  Nothing
else in this module reads or writes a path.

The layer imports no Qt, so the row builders are testable without a
QApplication.  The record bodies (a summary, a reason) never pass
through a log, a history table or an exception message here: the
builders carry the engine's values untouched and the page shows them
in its own widgets only.

2.55.0 adds the diagram tab's two pieces: ``diagram_args`` shapes the
keyword arguments one ``render_diagram_text`` call carries (the same
house style - an argument at its default stays out), and
``diagram_summary`` turns the engine's own answer into the count rows
the screen shows on one line (the ``memory_diagram_<part>`` keys, the
values the engine answered).  The diagram text itself rides the
engine's ``text`` field untouched - Tray shapes no line of it.

2.56.0 adds the overview and the changes tabs' pieces:
``overview_rows`` turns the engine's ``overview_db`` answer into the
table rows (the engine's values verbatim, the latest checkpoint's
absence riding empty strings), ``changes_args`` shapes one
``changes_since`` call, and ``changes_summary`` turns the changes
answer into the count rows (the ``memory_changes_<part>`` keys).  The
changes text itself rides the engine's ``render_changes_md`` bytes
untouched, and the handoff text gains the engine's own ``budget``
length cap handed through (``None`` keeps the 2.55.0 bytes).

2.57.0 adds the note-drift repairs' summaries: ``relink_summary``
turns the engine's ``relink_notes`` answer into the moves, the
unmatched links and the after-counts, and ``refresh_summary`` turns
the ``refresh_note`` answer into the accepted records and the
after-counts (both read the audit's own ``memory_drift_<word>`` keys
in the engine's own state order).  The paths ride verbatim; no note
body passes through.
"""

from pathlib import Path

import sieve_recall


# ---------------------------------------------------------------------
# the memory file's place: the settings and the existence check
# ---------------------------------------------------------------------

def _setting(settings, key):
    """One setting's text value, from the Storage or a plain mapping.

    The two readers the page meets are the storage's ``get_setting``
    and a dict's ``get``; both answer the empty string when the key is
    unknown, which is the shape the callers rely on.
    """
    reader = getattr(settings, "get_setting", None)
    if reader is not None:
        return reader(key) or ""
    getter = getattr(settings, "get", None)
    if getter is not None:
        return getter(key, "") or ""
    raise TypeError("settings must carry get_setting or get")


def memory_db_path(settings):
    """The memory database's place, from the settings.

    An empty ``memory_db_path`` setting answers the engine's own
    default (``sieve_recall.DEFAULT_DB_PATH``, the hyphenated
    ``~/.sieve-tray/memory.db`` the request names); a non-empty one
    answers that path, expanded.  Pure: nothing is created, nothing is
    read from disk.
    """
    value = _setting(settings, "memory_db_path")
    if not value:
        return sieve_recall.DEFAULT_DB_PATH
    return Path(value).expanduser()


def memory_db_ready(path):
    """Whether the memory database file exists right now.

    The page calls this before every engine entry: the engine's own
    connect creates a missing file and its parent folder, so the
    existence check is the page's one guard - with the file absent the
    page shows the guidance and calls nothing.  Pure: a ``Path.is_file``
    look, no creation.
    """
    return Path(path).is_file()


# ---------------------------------------------------------------------
# the list tab: the call's arguments and the table rows
# ---------------------------------------------------------------------

def decisions_args(entity=None, review=None, category=None, query=None,
                   include_superseded=False, offset=0):
    """The keyword arguments one ``list_decisions`` call carries.

    The house style: an argument at its default stays out, so the
    default call is ``{}`` and the engine's own defaults ride - the
    50-per-page paging is the engine's own ``limit``.  Only the values
    the screen actually narrows by enter the mapping; an empty query
    and a zero offset stay out like the untouched filters.
    """
    args = {}
    if entity:
        args["entity"] = entity
    if review:
        args["review"] = review
    if category:
        args["category"] = category
    if query:
        args["query"] = query
    if include_superseded:
        args["include_superseded"] = True
    if offset:
        args["offset"] = offset
    return args


def decisions_model(result):
    """The decision table's rows, one per engine item, in engine order.

    The columns ride the request's order - id, entity, category,
    summary, review, drift, source_client - and every value is the
    engine's own: the summary and the reason pass through untouched
    (newlines, headings and all; the table cell keeps the string the
    engine answered).  The row order is the engine's own ``items``
    order (the descending id), never re-sorted here.
    """
    rows = []
    for item in result.get("items") or []:
        rows.append(
            {
                "id": item["id"],
                "entity": item["entity"],
                "category": item["category"],
                "summary": item["summary"],
                "review": item["review"],
                "drift_status": item["drift_status"],
                "source_client": item["source_client"],
            }
        )
    return rows


def detail_model(result):
    """One decision's detail pairs, in the screen's order.

    Each pair is (i18n key, engine value); the engine's values pass
    through untouched, the two link lists included - the supersession
    chain and the checkpoint ids stay the engine's own lists.  The
    detail view reads nothing the engine did not answer.
    """
    return [
        ("memory_detail_id", result.get("id")),
        ("memory_detail_entity", result.get("entity")),
        ("memory_detail_category", result.get("category")),
        ("memory_detail_summary", result.get("summary")),
        ("memory_detail_reason", result.get("reason")),
        ("memory_detail_review", result.get("review")),
        ("memory_detail_drift", result.get("drift_status")),
        ("memory_detail_note", result.get("note_rel_path")),
        ("memory_detail_supersedes", result.get("supersedes_id")),
        ("memory_detail_superseded_by", result.get("superseded_by")),
        ("memory_detail_chain", result.get("chain")),
        ("memory_detail_checkpoints", result.get("checkpoints")),
        ("memory_detail_source", result.get("source_client")),
        ("memory_detail_created", result.get("created_at")),
    ]


# ---------------------------------------------------------------------
# the audit tab and the manage tab: the counts and the rows
# ---------------------------------------------------------------------

def audit_model(result):
    """The drift audit's three parts, the engine's own numbers.

    ``counts`` rides the engine's own ``DRIFT_STATES`` order with the
    ``memory_drift_<word>`` keys, ``records`` is the engine's own
    total, and ``items`` is the engine's own non-unlinked table (the
    engine already leaves the unlinked records out) as the row tuples
    the screen shows - (kind, id, entity, drift_status).  The kind
    words stay the engine's own two words.
    """
    counts = result.get("counts") or {}
    count_rows = [
        (f"memory_drift_{state}", counts.get(state))
        for state in sieve_recall.DRIFT_STATES
    ]
    item_rows = [
        (item.get("kind"), item.get("id"), item.get("entity"),
         item.get("drift_status"))
        for item in result.get("items") or []
    ]
    return {
        "counts": count_rows,
        "records": result.get("records"),
        "items": item_rows,
    }


def stats_rows(result):
    """The manage tab's count rows, the engine's own numbers in order.

    The order follows the engine's own vocabularies: the decisions
    total, the review states, the categories, the checkpoints total,
    the checkpoint statuses, the projects count.  Every row is
    (i18n key, engine value) and no count is computed here.
    """
    decisions = result.get("decisions") or {}
    review = decisions.get("review") or {}
    category = decisions.get("category") or {}
    checkpoints = result.get("checkpoints") or {}
    status = checkpoints.get("status") or {}
    rows = [("memory_stats_decisions_total", decisions.get("total"))]
    rows.extend(
        (f"memory_review_{state}", review.get(state))
        for state in sieve_recall.REVIEW_STATES
    )
    rows.extend(
        (f"memory_category_{name}", category.get(name))
        for name in sieve_recall.DECISION_CATEGORIES
    )
    rows.append(("memory_stats_checkpoints_total",
                 checkpoints.get("total")))
    rows.extend(
        (f"memory_status_{name}", status.get(name))
        for name in sieve_recall.CHECKPOINT_STATUSES
    )
    rows.append(("memory_stats_entities", result.get("entities")))
    return rows


# ---------------------------------------------------------------------
# 2.54.0: the doctor's rows and the manage operations' summaries
# ---------------------------------------------------------------------

def doctor_model(result):
    """The diagnosis table's rows, one per engine finding, in the
    engine's own order.

    The kind column rides the name keys - ``memory_doctor_<kind>`` with
    the kind words spelled from the engine's own ``DOCTOR_KINDS``, the
    same run-time read the other vocabularies ride.  Every other field
    of a finding (the entity, the count, the ids, the record word and
    the id) passes through untouched, so the screen shows the engine's
    own values whatever the kind carries; the row also keeps the
    engine's own ``kind`` word beside the key.  Nothing is computed
    here.
    """
    rows = []
    for finding in result.get("findings") or []:
        row = {"key": "memory_doctor_%s" % (finding.get("kind"),)}
        row.update(finding)
        rows.append(row)
    return rows


def dump_summary(result):
    """The dump's own rows, the engine's values verbatim.

    The order follows the engine's answer: the status word, the two
    counts, the dump file's sha256.  The screen reads the values out of
    the rows and shows them in its own sentence; no count is computed
    here.
    """
    return [
        ("memory_dump_status", result.get("status")),
        ("memory_dump_decisions", result.get("decisions")),
        ("memory_dump_checkpoints", result.get("checkpoints")),
        ("memory_dump_sha256", result.get("sha256")),
    ]


def import_summary(result):
    """The import's own rows, the engine's values verbatim.

    The added and the skipped counts ride the engine's own two
    sub-mappings untouched, and the redaction count is the engine's own
    number (the masks the engine's write path applied, never Tray's).
    """
    added = result.get("added") or {}
    skipped = result.get("skipped") or {}
    return [
        ("memory_import_status", result.get("status")),
        ("memory_import_added_decisions", added.get("decisions")),
        ("memory_import_added_checkpoints", added.get("checkpoints")),
        ("memory_import_skipped_decisions", skipped.get("decisions")),
        ("memory_import_skipped_checkpoints", skipped.get("checkpoints")),
        ("memory_import_redactions", result.get("redaction_count")),
    ]


def prune_summary(result):
    """The prune's own rows, the dry run's or the apply's own values.

    The two counts and the two id lists ride the engine's answer
    untouched (the ids stay the engine's own ascending list), and the
    status word says which run answered - the dry run first, the apply
    only after the dialog's Yes.
    """
    decisions = result.get("decisions") or {}
    checkpoints = result.get("checkpoints") or {}
    return [
        ("memory_prune_status", result.get("status")),
        ("memory_prune_decisions", decisions.get("count")),
        ("memory_prune_decision_ids",
         list(decisions.get("ids") or [])),
        ("memory_prune_checkpoints", checkpoints.get("count")),
        ("memory_prune_checkpoint_ids",
         list(checkpoints.get("ids") or [])),
    ]


def rename_summary(result):
    """The rename's own rows, the engine's values verbatim."""
    return [
        ("memory_rename_status", result.get("status")),
        ("memory_rename_decisions", result.get("decisions")),
        ("memory_rename_checkpoints", result.get("checkpoints")),
    ]


def forget_summary(result):
    """The removal's own rows, the engine's values verbatim."""
    return [
        ("memory_forget_status", result.get("status")),
        ("memory_forget_decisions", result.get("decisions")),
        ("memory_forget_checkpoints", result.get("checkpoints")),
    ]


# ---------------------------------------------------------------------
# 2.55.0: the diagram tab's call and the count rows
# ---------------------------------------------------------------------

def diagram_args(entity, kind, confirmed_only=False, limit=40):
    """The keyword arguments one ``render_diagram_text`` call carries.

    The house style: an argument at its default stays out, so the
    plain call carries the project and the kind only - the engine's
    own defaults ride (the confirmed-only filter off, the cap of 40).
    Only the values the screen actually narrows by enter the mapping:
    the confirmed-only flag joins when it is on, the cap joins when it
    leaves the engine's default.  The kind stays the engine's own two
    words (``flow`` / ``timeline``); the caller picks one of the two
    choices the screen offers.
    """
    args = {"entity": entity, "kind": kind}
    if confirmed_only:
        args["confirmed_only"] = True
    if limit != 40:
        args["limit"] = limit
    return args


def diagram_summary(result):
    """The diagram's count rows, the engine's values verbatim.

    The order follows the engine's answer: the decisions, the
    checkpoints, then the edges of a flow or the dates of a timeline,
    and the truncated flag.  Every row is (i18n key, engine value) -
    the ``memory_diagram_<part>`` keys - and no count is computed
    here; the screen reads the rows and shows them on its one line.
    """
    rows = [
        ("memory_diagram_decisions", result.get("decisions")),
        ("memory_diagram_checkpoints", result.get("checkpoints")),
    ]
    if "edges" in result:
        rows.append(("memory_diagram_edges", result.get("edges")))
    else:
        rows.append(("memory_diagram_dates", result.get("dates")))
    rows.append(("memory_diagram_truncated", result.get("truncated")))
    return rows


# ---------------------------------------------------------------------
# the handoff tab: the engine's own markdown, byte for byte
# ---------------------------------------------------------------------

def handoff_text(db, entity, session_label=None, *, root=None,
                 lang="ja", history=0, budget=None):
    """The paste-ready handoff text, the engine's own bytes.

    ``resume_session`` answers the open checkpoint and its active
    decisions and ``render_resume_md`` shapes the answer; this module
    hands the markdown back untouched - no heading, no line, no notice
    added, the same string the engine's own call would answer.  The
    language rides the engine's own two; the caller picked the file
    exists before calling (the engine's connect would create one).
    2.54.0 hands the engine the history count too: ``0`` (the default)
    is the engine's own default answer, and a count up to 10 folds
    that many past sessions into the engine's own text - the folding
    is the engine's, never Tray's.  2.56.0 hands the engine the
    budget, the text length cap the engine's own ``render_resume_md``
    answers with (``None`` keeps the uncapped bytes; a cap that the
    engine's required parts cannot fit raises the engine's own
    ``too_long``).
    """
    result = sieve_recall.resume_session(
        db, entity, session_label, root=root, history=history)
    if budget is None:
        return sieve_recall.render_resume_md(result, lang)
    return sieve_recall.render_resume_md(result, lang, budget=budget)

# ---------------------------------------------------------------------
# 2.56.0: the overview and the changes tabs' rows and call shapes
# ---------------------------------------------------------------------

def overview_rows(result):
    """The overview table's rows, one per project, in the engine's own
    order.

    Every row is ``{"entity", "decisions", "proposed",
    "open_checkpoints", "label", "next_action"}`` - the engine's own
    values verbatim (the counts and the names), with the latest open
    checkpoint's absence riding empty strings for the label and the
    next action (the engine answers ``latest_open: null`` there).
    Nothing is computed here."""
    rows = []
    for item in result.get("entities") or []:
        latest = item.get("latest_open") or {}
        rows.append(
            {
                "entity": item.get("entity"),
                "decisions": item.get("decisions"),
                "proposed": item.get("proposed"),
                "open_checkpoints": item.get("open_checkpoints"),
                "label": latest.get("session_label", "")
                if isinstance(latest, dict) else "",
                "next_action": latest.get("next_action", "")
                if isinstance(latest, dict) else "",
            }
        )
    return rows


def changes_args(entity=None, since_date=None, since_checkpoint=None,
                 limit=100):
    """The keyword arguments one ``changes_since`` call carries.

    The house style: an argument at its default stays out, so the
    plain call is ``{}`` and the engine's own defaults ride (every
    project, no start point, the cap of 100).  Only the values the
    screen actually narrows by enter the mapping."""
    args = {}
    if entity:
        args["entity"] = entity
    if since_date:
        args["since_date"] = since_date
    if since_checkpoint is not None:
        args["since_checkpoint"] = since_checkpoint
    if limit != 100:
        args["limit"] = limit
    return args


def changes_summary(result):
    """The changes' count rows, the engine's values verbatim.

    The order follows the screen's one line: the decisions, the
    checkpoints, the truncated flag.  The counts ride the engine's own
    ``counts`` mapping.  Every row is (i18n key, engine value) - the
    ``memory_changes_<part>`` keys - and no count is computed here."""
    counts = result.get("counts") or {}
    return [
        ("memory_changes_decisions", counts.get("decisions")),
        ("memory_changes_checkpoints", counts.get("checkpoints")),
        ("memory_changes_truncated", result.get("truncated")),
    ]


# ---------------------------------------------------------------------
# 2.57.0: the note-drift repairs' summaries (the auto rebind and the
# edited-note acceptance)
# ---------------------------------------------------------------------

def _after_rows(counts):
    """The five drift states' rows in the engine's own order, the
    ``memory_drift_<word>`` keys - the audit tab's own shape, so the
    repair's after-counts read the same way the audit does."""
    counts = counts or {}
    return [
        (f"memory_drift_{state}", counts.get(state))
        for state in sieve_recall.DRIFT_STATES
    ]


def relink_summary(result):
    """The auto rebind's answer, the engine's values verbatim.

    ``moves`` carries the links with exactly one candidate - the old
    path, the new path and the decision and checkpoint ids ascending;
    ``unresolved`` carries the links without one (the engine's own
    answer groups them under its own word), with the candidate
    count beside them; ``after`` is the audit's five states after the
    planned repair, computed by the engine for the dry run too.  No
    path or record body passes through - the screen's rows read these
    three parts."""
    counts = result.get("after") or {}
    return {
        "moves": [
            {"from": row.get("from"), "to": row.get("to"),
             "decisions": list(row.get("decisions") or []),
             "checkpoints": list(row.get("checkpoints") or [])}
            for row in result.get("moves") or []
        ],
        "unresolved": [
            {"path": row.get("path"), "candidates": row.get("candidates"),
             "decisions": list(row.get("decisions") or []),
             "checkpoints": list(row.get("checkpoints") or [])}
            for row in result.get("unmatched") or []
        ],
        "after": _after_rows(counts),
    }


def refresh_summary(result):
    """The edited-note acceptance's answer, the engine's values
    verbatim.

    The note path, the decision and checkpoint ids ascending whose
    drift word was ``modified``, and the audit's five states after the
    planned acceptance (the engine computes them for the dry run too,
    so an empty answer rides the present counts).  No note body
    passes through."""
    return {
        "note": result.get("note"),
        "decisions": list(result.get("decisions") or []),
        "checkpoints": list(result.get("checkpoints") or []),
        "after": _after_rows(result.get("after")),
    }
