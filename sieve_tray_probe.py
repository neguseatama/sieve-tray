"""
sieve_tray_probe.py - the pure model layer of the Probe page: the
argument building, the in-process engine call, the JSON-to-table
shaping and the closed-word maps.

The same contract as the other pure layers (sieve_tray_selection,
sieve_tray_pack, the export lanes): the page hands the engine the
user's own file paths, names and thresholds, verbatim - the functions
below reshape them into the command line's argument list and reshape
the engine's JSON back into table rows.  They never compute a value,
never round a number, never translate a file path and never add a word
to the engine's closed vocabularies.  Numbers arrive as strings and
are shown as strings; a JSON ``null`` arrives as ``None`` and is shown
as an empty cell.

The layer imports no Qt, so the row builders are testable without a
QApplication.  Every closed word (the four status words, the two
nearest words, the three margin words, the observation format's reason
words and the usage reason words of the read commands) is read from
the probe module's own constants at call time - Tray carries no copy
of them, and the i18n completeness test pins the map against those
same constants in both languages.

The error channels carry a prefix before the reason word.  The prefixes
are inline literals of the engine's command line, not constants, so
the reader matches the line shape structurally and looks up only the
reason word after the prefix; the prefixes themselves are never shown.
"""

import contextlib
import io
import json
import re
from pathlib import Path

from sieve_probe import cli as probe_cli
from sieve_probe import engine as probe_engine
from sieve_probe import inputs as probe_inputs


# ---------------------------------------------------------------------------
# the closed words, read from the probe module's own constants
# ---------------------------------------------------------------------------

def status_words():
    """The four status words of the engine, in the engine's own order."""
    return (probe_engine.WITHIN, probe_engine.BEYOND,
            probe_engine.MEASURED, probe_engine.TOO_FEW)


def nearest_words():
    """The two nearest words of the engine."""
    return (probe_engine.NEAREST_DECLARED, probe_engine.NEAREST_OTHER)


def margin_words():
    """The three margin words of the engine."""
    return (probe_engine.DECLARED_SEPARATED, probe_engine.CONFUSABLE,
            probe_engine.OTHER_SEPARATED)


def format_error_words():
    """The closed reason words of the observation file's own format
    (the page reads observation files only, so the battery-side
    reasons cannot surface here and stay unmapped)."""
    return (probe_inputs.UNREADABLE_FILE, probe_inputs.NOT_JSON,
            probe_inputs.NOT_OBJECT, probe_inputs.PROBE_VERSION_MISMATCH,
            probe_inputs.UNKNOWN_TOP_KEY, probe_inputs.MISSING_TOP_KEY,
            probe_inputs.META_NOT_OBJECT, probe_inputs.UNKNOWN_META_KEY,
            probe_inputs.META_VALUE_NOT_STRING,
            probe_inputs.SAMPLES_NOT_LIST,
            probe_inputs.SAMPLE_ENTRY_NOT_OBJECT,
            probe_inputs.UNKNOWN_SAMPLE_KEY,
            probe_inputs.CELL_NOT_STRING,
            probe_inputs.SAMPLE_NOT_INTEGER,
            probe_inputs.ANSWER_NOT_STRING,
            probe_inputs.SAMPLE_SEQUENCE_DUPLICATE,
            probe_inputs.SAMPLE_SEQUENCE_GAP)


def usage_error_words():
    """The closed usage words the four read commands can raise: the
    reference spec shape, the duplicate reference name, the missing
    references, the unknown declared name and the threshold values."""
    return (probe_cli.MISSING_REFERENCE,
            probe_cli.DUPLICATE_REFERENCE_NAME,
            probe_cli.INVALID_REFERENCE_SPEC,
            probe_cli.DECLARED_NOT_IN_REFERENCES,
            probe_cli.INVALID_THRESHOLD)


def missing_reference_word():
    """The engine's own word for a call without references."""
    return probe_cli.MISSING_REFERENCE


def too_few_word():
    """The engine's own status word for a result with too few
    samples (its exit code is 2, but the tables still ride)."""
    return probe_engine.TOO_FEW


def word_display_key(word):
    """The Tray i18n key of one closed word, built on the probe
    module's own constants at call time.  A word outside the map hands
    ``None`` back - the caller keeps the raw word in that case."""
    keys = {}
    for w in status_words():
        keys[w] = "probe_status_" + w
    for w in nearest_words():
        keys[w] = "probe_nearest_" + w
    for w in margin_words():
        keys[w] = "probe_margin_" + w
    for w in format_error_words():
        keys[w] = "probe_error_" + w
    for w in usage_error_words():
        keys[w] = "probe_error_" + w
    return keys.get(word)


# ---------------------------------------------------------------------------
# the input parsing (the page's own fields -> the engine's own shapes)
# ---------------------------------------------------------------------------

def obs_paths(lines):
    """The non-empty stripped lines of the observation input - the
    ordered observation file paths.  One file feeds the compare, the
    stability and the coverage runs; the series takes the lines in
    order, two or more."""
    return [line.strip() for line in (lines or "").splitlines()
            if line.strip()]


def parse_reference_lines(lines):
    """The reference rows of the multi-line input.

    Each line carries a name and a file: ``NAME=FILE`` like the
    engine's own reference spec, or a bare path whose name is the
    file's stem.  Blank lines and surrounding whitespace are ignored.
    Returns ``(refs, error)``: ``refs`` is the ordered ``[(name,
    path)]`` list, ``error`` is one of the engine's own usage words
    (the invalid spec and the duplicate name keep the engine's own
    words) or ``None``."""
    refs = []
    seen = set()
    for line in (lines or "").splitlines():
        line = line.strip()
        if not line:
            continue
        name, separator, path = line.partition("=")
        if separator:
            name = name.strip()
            path = path.strip()
            if not name or not path:
                return [], probe_cli.INVALID_REFERENCE_SPEC
        else:
            path = line
            name = Path(line).stem
        if name in seen:
            return [], probe_cli.DUPLICATE_REFERENCE_NAME
        seen.add(name)
        refs.append((name, path))
    return refs, None


def _threshold_args(min_samples, min_cells, top=None):
    """The threshold arguments of one call.  An empty value hands no
    argument at all (the engine's own defaults keep the plain call);
    a filled value rides as it is typed."""
    args = []
    if min_samples:
        args += ["--min-samples", min_samples]
    if min_cells:
        args += ["--min-cells", min_cells]
    if top:
        args += ["--top", top]
    return args


def _reference_args(refs):
    """The reference arguments of one call, in the input's own order."""
    args = []
    for name, path in refs:
        args += ["--reference", name + "=" + path]
    return args


def compare_argv(obs, refs, declare, min_samples=None, min_cells=None,
                 top=None):
    """The argument list of the compare call."""
    argv = ["compare", obs]
    argv += _reference_args(refs)
    argv += ["--declare", declare]
    argv += _threshold_args(min_samples, min_cells, top)
    argv += ["--format", "json"]
    return argv


def stability_argv(obs, min_samples=None, min_cells=None):
    """The argument list of the stability call (no references, no
    declaration)."""
    argv = ["stability", obs]
    argv += _threshold_args(min_samples, min_cells)
    argv += ["--format", "json"]
    return argv


def coverage_argv(obs, refs):
    """The argument list of the coverage call (no thresholds, no
    declaration)."""
    argv = ["coverage", obs]
    argv += _reference_args(refs)
    argv += ["--format", "json"]
    return argv


def series_argv(obs_list, refs, declare, min_samples=None, min_cells=None,
                gaps=False):
    """The argument list of the series call.  The observation paths
    ride in the input's own order; the room columns ride only when the
    gaps choice is on."""
    argv = ["series"] + list(obs_list)
    argv += _reference_args(refs)
    argv += ["--declare", declare]
    argv += _threshold_args(min_samples, min_cells)
    if gaps:
        argv += ["--gaps"]
    argv += ["--format", "json"]
    return argv


# ---------------------------------------------------------------------------
# the engine call (one CLI call in this process, both channels captured)
# ---------------------------------------------------------------------------

_ERROR_LINE = re.compile(r"^([a-z_]+): ([a-z_]+)$")


def call_probe(argv):
    """Runs one probe command in this process and captures both output
    channels.

    The engine writes its output through ``sys.stdout.buffer``, so the
    capture containers carry a real ``buffer`` (a ``TextIOWrapper``
    over ``BytesIO``) and are flushed before the bytes are read.  The
    exit code is the call's own return value; the command line's own
    usage errors leave through ``SystemExit`` and the code rides it.

    Returns ``{"exit_code", "stdout", "stderr", "json",
    "error_word"}``: the JSON document of a JSON result (``None`` when
    the output is not JSON) and the closed reason word of an error
    line (``None`` when no known reason word appears on either
    channel).  The reason word is looked up against the word map, so
    an unknown word stays ``None`` and the page shows its own generic
    guide."""
    out_buf = io.BytesIO()
    err_buf = io.BytesIO()
    out = io.TextIOWrapper(out_buf, encoding="utf-8")
    err = io.TextIOWrapper(err_buf, encoding="utf-8")
    exit_code = None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            exit_code = probe_cli.main(list(argv))
        except SystemExit as e:
            code = e.code
            exit_code = (code if isinstance(code, int)
                         else (0 if code is None else 2))
    out.flush()
    err.flush()
    stdout_text = out_buf.getvalue().decode("utf-8")
    stderr_text = err_buf.getvalue().decode("utf-8")
    doc = None
    try:
        doc = json.loads(stdout_text)
    except ValueError:
        doc = None
    error_word = None
    for line in stdout_text.splitlines() + stderr_text.splitlines():
        m = _ERROR_LINE.match(line.strip())
        if m and word_display_key(m.group(2)):
            error_word = m.group(2)
            break
    return {"exit_code": exit_code, "stdout": stdout_text,
            "stderr": stderr_text, "json": doc, "error_word": error_word}


# ---------------------------------------------------------------------------
# the JSON -> table rows shaping (every value a verbatim piece of the
# engine's JSON; a ``null`` becomes the empty cell)
# ---------------------------------------------------------------------------

def _text(value):
    """One plain cell: the value as it arrived, the empty cell for a
    ``null``."""
    return ("text", "" if value is None else str(value))


def _word(word):
    """One closed-word cell: the word's own display key, or the raw
    word when the map does not know it."""
    key = word_display_key(word) if word else None
    if key:
        return ("key", key)
    return ("text", word or "")


def compare_view(doc):
    """The compare JSON -> the page's tables: the summary rows, the
    per-reference rows, the per-cell rows and the top-cell rows (the
    last only when the call carried a top count).  A ``too few
    samples`` result carries no distances at all, so the reference,
    per-cell and top tables are left out and the summary shows the
    status."""
    margin = doc.get("margin") or {}
    summary = [
        ("probe_summary_status", _word(doc.get("status"))),
        ("probe_summary_nearest", _word(doc.get("nearest"))),
        ("probe_summary_margin", _word(margin.get("word"))),
        ("probe_summary_margin_value", _text(margin.get("value"))),
        ("probe_summary_next", _text(margin.get("next"))),
        ("probe_summary_next_distance", _text(margin.get("next_distance"))),
        ("probe_summary_s_obs", _text(doc.get("s_obs"))),
        ("probe_summary_common_cells", _text(doc.get("common_cells"))),
    ]
    tables = [{
        "title": ("key", "probe_table_references"),
        "headers": [("key", "probe_col_name"), ("key", "probe_col_rank"),
                    ("key", "probe_col_distance"), ("key", "probe_col_s_ref")],
        "rows": [[_text(ref.get("name")), _text(ref.get("rank")),
                  _text(ref.get("distance")), _text(ref.get("s_ref"))]
                 for ref in (doc.get("references") or [])],
    }] if doc.get("references") else []
    if doc.get("per_cell") is not None:
        ref_names = [ref.get("name") for ref in (doc.get("references") or [])]
        headers = [("key", "probe_col_cell")]
        headers += [("text", name) for name in ref_names]
        headers += [("key", "probe_col_noise_obs")]
        rows = []
        for entry in doc.get("per_cell") or []:
            distances = entry.get("distances") or {}
            row = [_text(entry.get("cell"))]
            row += [_text(distances.get(name)) for name in ref_names]
            row += [_text(entry.get("noise_obs"))]
            rows.append(row)
        tables.append({
            "title": ("key", "probe_table_per_cell"),
            "headers": headers,
            "rows": rows,
        })
    if doc.get("top_cells"):
        tables.append({
            "title": ("key", "probe_table_top_cells"),
            "headers": [("key", "probe_col_cell"),
                        ("key", "probe_col_contribution"),
                        ("key", "probe_col_distance")],
            "rows": [[_text(entry.get("cell")),
                      _text(entry.get("contribution")),
                      _text(entry.get("distance"))]
                     for entry in doc.get("top_cells")],
        })
    return {"summary": summary, "tables": tables,
            "status_word": doc.get("status")}


def stability_view(doc):
    """The stability JSON -> the summary rows (the status and the
    noise) and the per-cell rows.  A ``too few samples`` result keeps
    its (empty) per-cell table, so the table still shows."""
    summary = [
        ("probe_summary_status", _word(doc.get("status"))),
        ("probe_summary_noise", _text(doc.get("noise"))),
    ]
    tables = [{
        "title": ("key", "probe_table_per_cell"),
        "headers": [("key", "probe_col_cell"), ("key", "probe_col_samples"),
                    ("key", "probe_col_distinct"),
                    ("key", "probe_col_mode_share"),
                    ("key", "probe_col_noise")],
        "rows": [[_text(entry.get("cell")), _text(entry.get("samples")),
                  _text(entry.get("distinct")),
                  _text(entry.get("mode_share")), _text(entry.get("noise"))]
                 for entry in (doc.get("per_cell") or [])],
    }]
    return {"summary": summary, "tables": tables,
            "status_word": doc.get("status")}


def coverage_view(doc):
    """The coverage JSON -> the per-reference rows and one unseen-cell
    table per reference (titled with the reference's own name; a
    reference without unseen answers carries an empty table)."""
    summary = []
    tables = [{
        "title": ("key", "probe_table_references"),
        "headers": [("key", "probe_col_name"), ("key", "probe_col_samples"),
                    ("key", "probe_col_unseen_samples"),
                    ("key", "probe_col_unseen_share")],
        "rows": [[_text(ref.get("name")), _text(ref.get("samples")),
                  _text(ref.get("unseen_samples")),
                  _text(ref.get("unseen_share"))]
                 for ref in (doc.get("references") or [])],
    }]
    for ref in (doc.get("references") or []):
        tables.append({
            "title": _text(ref.get("name")),
            "headers": [("key", "probe_col_cell"), ("key", "probe_col_unseen"),
                        ("key", "probe_col_share")],
            "rows": [[_text(entry.get("cell")), _text(entry.get("unseen")),
                      _text(entry.get("share"))]
                     for entry in (ref.get("per_cell") or [])],
        })
    return {"summary": summary, "tables": tables,
            "status_word": None}


def series_view(doc):
    """The series JSON -> one row per observation, in the input's own
    order.  The room columns ride only when the rows carry them (the
    gaps choice); a ``null`` room change keeps its empty cell."""
    rows_json = doc.get("rows") or []
    headers = [("key", "probe_col_index"), ("key", "probe_col_file"),
               ("key", "probe_col_label"), ("key", "probe_col_collected_on"),
               ("key", "probe_col_status"), ("key", "probe_col_nearest"),
               ("key", "probe_col_margin"), ("key", "probe_col_margin_value"),
               ("key", "probe_col_distance"), ("key", "probe_col_s_obs"),
               ("key", "probe_col_s_ref")]
    with_room = any("room" in row for row in rows_json)
    if with_room:
        headers += [("key", "probe_col_room"), ("key", "probe_col_room_change")]
    rows = []
    for row in rows_json:
        margin = row.get("margin") or {}
        cells = [_text(row.get("index")), _text(row.get("file")),
                 _text(row.get("label")), _text(row.get("collected_on")),
                 _word(row.get("status")), _word(row.get("nearest")),
                 _word(margin.get("word")), _text(margin.get("value")),
                 _text(row.get("distance")), _text(row.get("s_obs")),
                 _text(row.get("s_ref"))]
        if with_room:
            cells += [_text(row.get("room")), _text(row.get("room_change"))]
        rows.append(cells)
    tables = [{
        "title": ("key", "probe_table_rows"),
        "headers": headers,
        "rows": rows,
    }]
    return {"summary": [], "tables": tables,
            "status_word": None}


def view(doc, command):
    """The JSON document of one command -> the command's own view.
    An unknown command hands ``None`` back (the page never calls one)."""
    builders = {"compare": compare_view, "stability": stability_view,
                "coverage": coverage_view, "series": series_view}
    build = builders.get(command)
    return build(doc) if build else None
