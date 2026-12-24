"""
sieve_tray_properties.py - the pure decision layer of the 2.40.0
property features.

The editor's property panel, the Explore notes page and the bulk
management all read and write the note frontmatter only through the
Sieve Notes 0.27.0 property lanes.  This module imports no Qt, so
every decision below is testable without a QApplication: the panel
rows the engine's entries turn into, the typed editor each type draws,
the ops the panel hands back to the engine, the completion candidates
the vault inventory feeds, the bulk plan, the definition document the
definition editor builds and checks, and the property-region diff.

Every value it returns is a verbatim piece of a sieve_notes public
return value or a mechanical reshape of one - it never re-decides an
engine verdict and never adds a word to the engine's closed
vocabularies.  The note text itself is written only by the engine's
``apply_property_ops`` (one op, one text) and ``props_apply_vault``
(plan, then execute); this layer never assembles frontmatter bytes.
"""

import json
import tempfile
from pathlib import Path

import sieve_notes
from sieve_notes import (
    PropertyOpError,
    PROPERTIES_DEFINITION_RELPATH,
    PROP_DEF_TYPES,
    apply_property_ops,
    find_vault,
    load_properties_definition,
    parse_properties,
    props_apply_vault,
    props_file,
    props_inventory_vault,
    tags_vault,
    undo_apply_log,
)

# the types the panel's add-property row offers (the engine's editable
# scalars and the list; `empty` is what a key with no value parses as,
# `other` is the read-only shape)
ADD_TYPES = ("string", "number", "boolean", "date", "list")

# the first value a new key of each offered type writes (the date rides
# the caller's today text - this layer never reads the clock)
ADD_DEFAULT_VALUES = {"string": "", "number": "0", "boolean": "false",
                      "list": []}

# the definition's attributes the definition editor's table edits, in
# the order the columns carry (the engine's own closed attribute set)
DEFINITION_ATTRS = ("type", "required", "description", "example",
                    "values")


def _scalar_text(value):
    """The text form of one JSON scalar, the way the engine writes
    them (bool first, then number, then the string itself)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    return str(value)


# ---------------------------------------------------------------------
# the panel's rows (one engine entry -> one row)
# ---------------------------------------------------------------------

def panel_entries(text) -> dict:
    """The engine's parse of one note text, verbatim: the region
    format, the region's line range and the entry list.  Nothing is
    written."""
    parsed = parse_properties(text)
    return {"format": parsed["format"], "start": parsed["start"],
            "end": parsed["end"], "entries": parsed["entries"]}


def typed_editor_kind(entry, def_spec=None) -> tuple:
    """``(kind, value)`` for one entry: the widget the panel draws.

    The kinds are ``read_only`` (the `other` shape and every
    non-editable entry), ``line`` (string, and empty without a
    definition), ``number``, ``checkbox`` (boolean), ``date_pick``
    (a plain YYYY-MM-DD value), ``date_line`` (the datetime shapes -
    the one-line input the format check rides) and ``tag_list`` (the
    list, and an empty key the definition declares as a list).  A
    definition type drives an empty key's editor (the definition's
    default).  The value is the display form: the engine strips one
    pair of quotes from a written string, so the text rides as is."""
    kind = entry["type"]
    if not entry["editable"] or kind == "other":
        return "read_only", None
    if kind == "string":
        return "line", entry["value"] or ""
    if kind == "number":
        return "number", entry["value"] or ""
    if kind == "boolean":
        return "checkbox", entry["value"] == "true"
    if kind == "date":
        value = entry["value"] or ""
        if len(value) == 10 and value[4] == "-" and value[7] == "-" \
                and value[:4].isdigit() and value[5:7].isdigit() \
                and value[8:].isdigit():
            return "date_pick", value
        return "date_line", value
    if kind == "list":
        return "tag_list", list(entry["items"] or [])
    if kind == "empty":
        spec_type = (def_spec or {}).get("type")
        if spec_type == "list":
            return "tag_list", []
        if spec_type == "boolean":
            return "checkbox", False
        if spec_type == "number":
            return "number", ""
        if spec_type == "date":
            return "date_pick", ""
        return "line", ""
    return "read_only", None


# ---------------------------------------------------------------------
# the ops (the engine's own closed op shapes, built mechanically)
# ---------------------------------------------------------------------

def set_op(key, kind, value) -> dict:
    """One ``set`` op.  The value rides as the panel holds it (the
    texts for the scalar kinds, the item list for a list); the engine
    checks the type fit and renders the written form."""
    return {"op": "set", "key": key, "type": kind, "value": value}


def remove_op(key) -> dict:
    return {"op": "remove", "key": key}


def rename_op(key, new_key) -> dict:
    return {"op": "rename_key", "key": key, "new_key": new_key}


def list_add_op(key, value) -> dict:
    return {"op": "list_add", "key": key, "value": value}


def list_remove_op(key, value) -> dict:
    return {"op": "list_remove", "key": key, "value": value}


def add_property_op(key, kind, today_text="") -> dict:
    """The op the add-property row writes: the type's first value (a
    date takes the caller's today text; this layer never reads the
    clock)."""
    value = ADD_DEFAULT_VALUES.get(kind)
    if kind == "date":
        value = today_text or ""
    return set_op(key, kind, value)


def try_apply(text, op) -> dict:
    """One op against one note text through the engine.  The result
    carries the new text, or the engine's own rejection word (the
    closed ``PROP_REJECTS`` vocabulary plus the ops-shape word
    ``invalid_option``) with the key it named."""
    try:
        return {"text": apply_property_ops(text, [op]),
                "word": None, "key": None}
    except PropertyOpError as error:
        return {"text": None, "word": error.word, "key": error.key}


# ---------------------------------------------------------------------
# the property-region diff (the 保存前の差分 view)
# ---------------------------------------------------------------------

def region_lines(text) -> list:
    """The lines of the leading property region of one note text (the
    delimiters included); an empty list when the note carries none."""
    parsed = parse_properties(text)
    if parsed["format"] == "none" or parsed["start"] is None:
        return []
    lines = text.split("\n")
    return list(lines[parsed["start"]:parsed["end"] + 1])


def region_diff(saved_text, buffer_text) -> dict:
    """The property-region-only diff between the saved text and the
    buffer: the common head and tail lines stay out, the rest is the
    change.  The body never enters the answer.  ``changed`` is false
    when the two regions are equal."""
    before = region_lines(saved_text)
    after = region_lines(buffer_text)
    head = 0
    while head < len(before) and head < len(after) \
            and before[head] == after[head]:
        head += 1
    tail = 0
    while tail < len(before) - head and tail < len(after) - head \
            and before[len(before) - 1 - tail] == after[len(after) - 1 - tail]:
        tail += 1
    removed = before[head:len(before) - tail]
    added = after[head:len(after) - tail]
    return {"changed": bool(removed or added),
            "removed": removed, "added": added}


# ---------------------------------------------------------------------
# the completion (the vault inventory + the definition)
# ---------------------------------------------------------------------

def completion_model(inventory, definition=None) -> dict:
    """The completion candidates one inventory (and one definition)
    feed: the keys in the engine's own order (the note count
    descending, ties in code point order), the value texts per key in
    the engine's own order, and the definition's description,
    required mark, allowed value texts and default type per key."""
    rows = inventory.get("keys") or []
    def_keys = (definition or {}).get("keys") or {}
    keys = [(row["key"], int(row["notes"])) for row in rows]
    values = {}
    for row in rows:
        spec = def_keys.get(row["key"])
        if spec is not None and "values" in spec:
            values[row["key"]] = [_scalar_text(v) for v in spec["values"]]
        else:
            values[row["key"]] = [item["value"] for item in row["values"]]
    described = dict((key, {"description": spec.get("description", ""),
                            "required": bool(spec.get("required", False)),
                            "choices": [_scalar_text(v) for v
                                        in spec.get("values", [])]
                            if "values" in spec else None,
                            "type": spec.get("type")})
                     for key, spec in def_keys.items())
    return {"keys": keys, "values": values, "definition": described}


def value_choices(key, current, completion) -> list:
    """The value editor's choices for one key: the definition's own
    choices when it declares them, the inventory's observed values
    otherwise; the current value joins so the editor shows what the
    note carries.  Duplicates go; the order stays."""
    info = (completion or {}).get("definition", {}).get(key)
    if info is not None and info.get("choices") is not None:
        base = list(info["choices"])
    else:
        base = list((completion or {}).get("values", {}).get(key) or [])
    if current is not None and str(current) not in base:
        base.append(str(current))
    seen = set()
    out = []
    for text in base:
        if text not in seen:
            seen.add(text)
            out.append(text)
    return out


# ---------------------------------------------------------------------
# the vault lanes (the page's reads, the engine's own shapes)
# ---------------------------------------------------------------------

def read_inventory(vault, include_hidden_dirs=False):
    """The vault's property inventory, verbatim.  The values per key
    ride uncapped (a large ``top``) - the pages slice the top 10 and
    count the rest themselves."""
    return props_inventory_vault(vault, top=10000,
                                 include_hidden_dirs=include_hidden_dirs)


def read_tags(vault, include_hidden_dirs=False):
    """The vault's tag observation, verbatim (the variants ride the
    engine's own ``tag_variants``)."""
    return tags_vault(vault, include_hidden_dirs=include_hidden_dirs)


def find_notes(vault, tag_text="", property_text=""):
    """The notes one tag and one property condition select (the
    engine's find lane; ``property_text`` is ``KEY`` or ``KEY=VALUE``).
    The texts ride as typed (the engine strips a leading ``#`` on the
    tag itself); the result carries the matched paths and the engine's
    own error word with its reason when a condition does not parse."""
    predicates = []
    tag = (tag_text or "").strip()
    if tag:
        predicates.append("tag:" + tag)
    condition = (property_text or "").strip()
    properties = [condition] if condition else []
    if not predicates and not properties:
        return None
    return find_vault(vault, predicates=predicates,
                      properties=properties)


def read_definition(vault):
    """The vault's definition file through the engine's loader: the
    definition dict, or the engine's own error (one key name and one
    closed reason).  A vault without the file arrives as
    ``(None, None)``."""
    path = Path(vault) / PROPERTIES_DEFINITION_RELPATH
    if not path.exists():
        return None, None
    loaded = load_properties_definition(str(path))
    return loaded["definition"], loaded["error"]


def definition_document(keys_spec) -> str:
    """The definition file's text one key table builds: ``schema`` 1,
    the keys sorted by name, two-space indent, LF, one trailing
    newline."""
    doc = {"schema": 1, "keys": {}}
    for name in sorted(keys_spec):
        spec = keys_spec[name]
        clean = {}
        for attr in DEFINITION_ATTRS:
            if attr not in spec:
                continue
            value = spec[attr]
            if attr == "type":
                if not value:
                    continue
                # a value outside the engine's type set rides through:
                # the engine's own check refuses the save with its word
                clean[attr] = value
            elif attr == "required":
                clean[attr] = bool(value)
            elif attr in ("description", "example"):
                text = str(value or "")
                if text:
                    clean[attr] = text
            elif attr == "values":
                values = [v for v in (value or [])
                          if isinstance(v, (str, int, float, bool))]
                if values:
                    clean[attr] = values
        doc["keys"][name] = clean
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def validate_definition_text(text) -> dict:
    """The engine's own check of one definition text: the file the
    bytes would build is loaded through ``load_properties_definition``
    (a temporary copy carries the bytes - the vault is never written).
    The result carries the definition, or the engine's error with its
    key name and closed reason."""
    path = Path(tempfile.gettempdir()) / "sieve-tray-definition-check.json"
    try:
        path.write_text(text, encoding="utf-8")
        loaded = load_properties_definition(str(path))
    finally:
        try:
            path.unlink()
        except OSError:
            pass
    return {"definition": loaded["definition"], "error": loaded["error"]}


def definition_rows(definition) -> list:
    """The definition editor's table rows from one loaded definition
    (or an empty table when there is none): one row per key, the
    engine's attribute set in the columns' order."""
    def_keys = (definition or {}).get("keys") or {}
    rows = []
    for key in sorted(def_keys):
        spec = def_keys[key]
        rows.append({"key": key,
                     "type": spec.get("type", "string"),
                     "required": bool(spec.get("required", False)),
                     "description": spec.get("description", ""),
                     "example": spec.get("example", ""),
                     "values": [_scalar_text(v) for v
                                in spec.get("values", [])]})
    return rows


# ---------------------------------------------------------------------
# the bulk lanes (plan -> apply -> undo)
# ---------------------------------------------------------------------

def bulk_ops(action, key, value="", new_value="", new_key="",
             value_type="string") -> list:
    """The op list one bulk action builds (the engine's own op shapes).

    ``rename_key`` renames the key; ``replace_value`` sets the key's
    value with the resolved type (the definition's, the single
    observed one, or string); ``remove_key`` removes the key;
    ``list_add`` and ``list_remove`` ride the list ops."""
    if action == "rename_key":
        return [rename_op(key, new_key)]
    if action == "replace_value":
        return [set_op(key, value_type, new_value)]
    if action == "replace_list_item":
        return [list_remove_op(key, value), list_add_op(key, new_value)]
    if action == "remove_key":
        return [remove_op(key)]
    if action == "list_add":
        return [list_add_op(key, value)]
    if action == "list_remove":
        return [list_remove_op(key, value)]
    return []


def plan_bulk(vault, ops, notes=()):
    """The plan of one bulk run (the engine's dry run): per note the
    changed lines of the property region or the first rejection, the
    totals, and the unchanged count the selection implies.  Nothing is
    written."""
    result = props_apply_vault(vault, ops=ops, notes=tuple(notes),
                               execute=False)
    if result.get("command") != "props-apply":
        return {"error": result, "plan": None}
    totals = result.get("totals") or {}
    changed = int(totals.get("changed") or 0)
    rejected = sum(1 for row in result.get("notes") or []
                   if row.get("rejects"))
    unchanged = int(totals.get("notes") or 0) - changed - rejected
    return {"error": None, "plan": result, "changed": changed,
            "rejected": rejected, "unchanged": max(0, unchanged)}


def apply_bulk(vault, ops, notes, undo_log_path):
    """The executed run (the engine's execute lane): the notes whose
    plan carries changes are written and the undo log lands outside
    the vault, at the path the caller picks."""
    return props_apply_vault(vault, ops=ops, notes=tuple(notes),
                             execute=True,
                             undo_log_path=str(undo_log_path))


def undo_last(log_path):
    """One undo log through the engine's own undo lane."""
    return undo_apply_log(str(log_path))


def undo_log_name(stamp) -> str:
    """One apply's log file name (sortable by name, unique per
    stamp)."""
    return "props-%s.json" % stamp


def undo_log_dir(settings_dir) -> Path:
    """The undo logs' folder: the tray's own store, outside every
    vault."""
    return Path(settings_dir) / "property-undo"


def prune_undo_logs(log_dir, limit=20) -> list:
    """Keep the newest ``limit`` logs, delete the rest (oldest first).
    Returns the kept names, newest first."""
    log_dir = Path(log_dir)
    if not log_dir.is_dir():
        return []
    names = sorted(p.name for p in log_dir.iterdir()
                   if p.is_file() and p.name.startswith("props-")
                   and p.name.endswith(".json"))
    for name in names[:max(0, len(names) - int(limit))]:
        try:
            (log_dir / name).unlink()
        except OSError:
            pass
    kept = sorted((p.name for p in log_dir.iterdir()
                   if p.is_file() and p.name.startswith("props-")
                   and p.name.endswith(".json")), reverse=True)
    return kept


def read_note_props(path):
    """One note file's properties through the engine (the same shape
    the CLI answers)."""
    return props_file(path)


# ---------------------------------------------------------------------
# the saved searches (2.43.0): the entry points build the predicates,
# the listing and the run ride the engine's own lanes verbatim
# ---------------------------------------------------------------------

def files_tab_predicates(tag_text, property_text):
    """The predicates the files tab's own condition saves: the
    property first (``property:KEY=VALUE``), then the tag
    (``tag:name``), one predicate per typed condition - the AND the
    engine rides.  An empty text builds nothing."""
    predicates = []
    condition = (property_text or "").strip()
    if condition:
        predicates.append("property:" + condition)
    tag = (tag_text or "").strip()
    if tag:
        predicates.append("tag:" + tag)
    return predicates


def property_tab_predicates(key, value):
    """The predicates the properties tab's picked key and value save
    (``property:KEY=VALUE``).  A key without a value builds nothing -
    the engine's predicate needs the value (measured: ``property:status``
    reads back ``bad_syntax``)."""
    key = (key or "").strip()
    value = str(value or "").strip()
    if not key or not value:
        return []
    return ["property:%s=%s" % (key, value)]


def tag_tab_predicates(tag):
    """The predicate the tags tab's picked tag saves (``tag:name``)."""
    tag = (tag or "").strip()
    if not tag:
        return []
    return ["tag:" + tag]


def search_default_name(conditions):
    """The name one entry point suggests: the typed texts joined with
    one space (``status=draft x``).  An all-blank set suggests nothing."""
    texts = [str(c or "").strip() for c in conditions or []]
    return " ".join(t for t in texts if t)


def search_listing(vault, file=None):
    """The saved searches' listing rows (the engine's ``searches``
    lane with the counts): one row per search in the file's own order
    - the name, the note count, the description and the predicates;
    an invalid search carries the engine's reason word instead of a
    count.  A broken definition file reads back the engine's error
    word (with the search's number when the engine carries one) - the
    screen keeps the rest of its tabs alive."""
    result = sieve_notes.searches_vault(vault, file=file, counts=True)
    if result.get("error") is not None:
        return {"rows": [], "error": {"word": str(result.get("error")),
                                      "search": result.get("search")}}
    rows = []
    for search in result.get("searches") or []:
        rows.append({
            "name": str(search.get("name") or ""),
            "count": search.get("matches"),
            "description": search.get("description"),
            "predicates": list(search.get("where") or []),
            "invalid": bool(search.get("invalid")),
            "reason": search.get("reason"),
            "search": search.get("search"),
        })
    return {"rows": rows, "error": None}


def search_run(vault, name):
    """One saved search's matches (the engine's ``search-run`` lane,
    the find output shape verbatim).  An unknown name carries the
    engine's ``name_not_found``; a broken file the engine's own
    error word."""
    result = sieve_notes.run_search(vault, name)
    if result.get("error") is not None:
        return {"error": str(result.get("error")), "notes": [],
                "totals": {}}
    return result


def search_find(vault, predicates):
    """One predicate set's matches (the engine's find lane; the bulk
    targets' computation and the saved searches' tab ride it)."""
    return find_vault(vault, predicates=list(predicates))


def search_predicates_check(vault, predicates):
    """The engine's own predicate check the edit dialog rides (the
    ``find`` lane's parse, nothing is written): the first defect's
    line (1-based) and reason word, or ``None`` when every line
    parses.  An empty list carries nothing to check."""
    predicates = [p for p in (predicates or []) if str(p).strip()]
    if not predicates:
        return None
    result = find_vault(vault, predicates=predicates)
    if result.get("error") is not None:
        return {"line": result.get("where"),
                "reason": str(result.get("reason") or "")}
    return None


def search_save_preview(vault, name, predicates, description=None,
                        file=None):
    """The dry run one save rides first: the ``added`` / ``changed`` /
    ``removed`` names the write would carry - nothing is written."""
    return sieve_notes.save_search(vault, name, where=list(predicates),
                                   description=description, file=file,
                                   execute=False)


def search_save_exec(vault, name, predicates, description=None, file=None):
    """The executed save (the engine replaces the same name in
    place)."""
    return sieve_notes.save_search(vault, name, where=list(predicates),
                                   description=description, file=file,
                                   execute=True)


def search_remove_preview(vault, name, file=None):
    """The dry run one remove rides first."""
    return sieve_notes.remove_search(vault, name, file=file,
                                     execute=False)


def search_remove_exec(vault, name, file=None):
    """The executed remove (the definition file only)."""
    return sieve_notes.remove_search(vault, name, file=file,
                                     execute=True)


def search_rename_preview(vault, name, new_name, file=None):
    """The dry run one rename rides first."""
    return sieve_notes.rename_search(vault, name, new_name, file=file,
                                     execute=False)


def search_rename_exec(vault, name, new_name, file=None):
    """The executed rename (the definition file only)."""
    return sieve_notes.rename_search(vault, name, new_name, file=file,
                                     execute=True)


# the closed history actions the search dialogs record (the storage's
# own closed set carries the same words)
SEARCH_HISTORY_ACTIONS = ("search_save", "search_edit", "search_remove",
                          "search_rename")


def search_history_record(action, result):
    """The allowlisted history row one search action builds: the
    action word and the counts only - the search's name, its
    predicates and its description never reach the row (the request's
    own rule; the counts ride the write's totals)."""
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
