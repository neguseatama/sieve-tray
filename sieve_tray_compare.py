"""
sieve_tray_compare.py - the Compare Versions page's pure layer.

The page lines up two versions of one document and shows which
sentences changed, with the change kind and the observation tags the
Sieve Referee diff lane returns.  This module keeps the decisions the
page makes mechanical and Qt-free: read the two inputs, call the
engine, shape the rows, filter, sort, and carry the review state
between runs.

Everything here runs on the engine's own words:

- ``read_bundle`` reads one input: a single ``.txt``/``.md`` file, a
  Word ``.docx`` or an ODT ``.odt``, or a folder's files of those
  kinds in name order.  The text inputs are UTF-8 (a byte-order mark
  is accepted); the document inputs ride the engine's own extraction
  (``sieve_referee.doc_input.read_document_text`` - this module never
  reads a zip or an XML of its own) and carry the extraction's notice
  lines (``docx_skipped comments`` and friends) back to the page.
  The originals are only read, the file names are matched against the
  folder's own listing, so a case-insensitive file system cannot
  inject a near-miss name, and the SHA-256 rides the file's own bytes
  (the same values the engine's command line reports).
- ``run_compare`` reads both inputs and calls the engine's diff once.
  The result carries the payload (the same shape the engine's
  ``--json-file`` writes), the review state of the new version, and
  the two sentence counts, plus the pieces the HTML export needs: the
  engine's own result object, the two input names (the names' ends
  only) and the two sides' notice lines.  The same inputs always
  build the same result; nothing here reads the clock, the network
  or the screen.
- ``queue_rows`` / ``sort_rows`` / ``filter_rows`` shape the review
  list: the engine's changes in its own order, or the tag count order
  (most tags first, ties in position order), narrowed to one tag.
- ``detail_entries`` shapes one change's details: the removed/added
  value lists the engine reports (the numbers that left and the ones
  that arrived), in the engine's tag order.
- ``load_review_state`` reads a review-record file through the
  engine's own readers: the review state (sentence hash -> status and
  note) first, then the confirmation record (backing/scope), whose
  sentences arrive as checked.  The review state lives keyed by the
  sentence hash, so a sentence confirmed in one comparison stays
  confirmed in the next one that carries the same sentence.
- ``export_html_text`` writes the engine's own one-file HTML report
  (``sieve_referee.diff_html.render_diff_html``, the ``--html-file``
  bytes): the caller carries the run's own result, names and notice
  lines, and the page writes the text's UTF-8 bytes as they are.
- ``doc_skip_rows`` shapes one side's notice lines into the display
  rows (the file's own name and the skipped kinds' names), and
  ``doc_error_display`` names the engine's document error words -
  every word of the engine's two tables carries a name in both
  languages (the completeness test keeps the tables covered).
"""
import hashlib
import json
import os
from pathlib import Path

import sieve_referee
import sieve_tray_i18n
from sieve_referee.diff_engine import (
    ALL_TAGS,
    DiffInputError,
    audit_entries_as_review,
    diff_documents,
    load_diff_audit_tags,
    load_review_file,
)
from sieve_referee.diff_html import render_diff_html
from sieve_referee.doc_input import (
    DOC_ERROR_WORDS,
    DOC_SKIPPED_KINDS,
    read_document_text,
)
from sieve_referee.quantifier_audit import TagFileError

# the input kinds the diff lane reads: the text pair, and the two
# document kinds the engine extracts through its own doc_input lane
# (the folder scan matches the folder's own listing against this tuple)
INPUT_SUFFIXES = (".txt", ".md", ".docx", ".odt")

# the document kinds (the engine extracts the body text out of the
# file's own bytes; the notice lines and the error words are the
# engine's own closed vocabulary)
DOC_SUFFIXES = (".docx", ".odt")

# the review statuses, the engine's own closed pair
STATUS_PENDING = "pending"
STATUS_CHECKED = "checked"
REVIEW_STATUSES = (STATUS_PENDING, STATUS_CHECKED)


def _sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _decode_text(raw: bytes, display: str) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DiffInputError("input is not valid UTF-8: %s" % display)


def read_bundle(path) -> tuple:
    """One input as ``(name -> text, name -> sha256, is_dir, notices)``.

    A single file arrives under its own name; a folder's readable
    files (the text pair and the two document kinds) arrive in name
    order.  The listing is the folder's own spelling, so the match
    survives a case-insensitive file system.  A missing, unreadable,
    non-UTF-8 or unreadable-as-a-document input raises the engine's
    own input error; the file itself is only read.

    A document input (``.docx``/``.odt``) rides the engine's own
    extraction, and the notice lines (``docx_skipped comments`` and
    friends) come back: one tuple for a single file, and one line per
    file in a folder with the file's own name in front (the folder's
    own listing spells it).  The SHA-256 rides the file's own bytes
    for every kind - the values the engine's command line reports.
    """
    path = Path(path)
    if not path.exists():
        raise DiffInputError("input not found: %s" % path)
    if path.is_dir():
        documents = {}
        shas = {}
        notices = []
        names = sorted(
            name for name in os.listdir(path)
            if name.lower().endswith(INPUT_SUFFIXES)
            and (path / name).is_file())
        for name in names:
            try:
                raw = (path / name).read_bytes()
            except OSError:
                raise DiffInputError("input is not readable: %s" % name)
            text, lines = _read_file_bytes(raw, name)
            documents[name] = text
            shas[name] = _sha256_hex(raw)
            notices.extend("%s: %s" % (name, line) for line in lines)
        return documents, shas, True, tuple(notices)
    if not path.is_file():
        raise DiffInputError("input is not a regular file: %s" % path)
    try:
        raw = path.read_bytes()
    except OSError:
        raise DiffInputError("input is not readable: %s" % path)
    text, lines = _read_file_bytes(raw, path)
    return {path.name: text}, {path.name: _sha256_hex(raw)}, False, lines


def _read_file_bytes(raw: bytes, display) -> tuple:
    """One file's bytes as ``(text, notice lines)``: the two document
    kinds ride the engine's own extraction, the text pair decodes as
    UTF-8 with no notice.  The display names the file the way the
    engine's own error messages carry it."""
    name = str(display)
    dot = name.rfind(".")
    suffix = name[dot:].lower() if dot >= 0 else ""
    if suffix in DOC_SUFFIXES:
        return read_document_text(raw, name, suffix)
    return _decode_text(raw, display), ()


def run_compare(old_path, new_path, lang="auto",
                review_entries=None) -> dict:
    """One comparison: the engine's diff over the two inputs.

    ``lang`` is ``ja`` / ``en`` / ``auto`` (the engine resolves the
    auto profile deterministically).  ``review_entries`` carries the
    review state keyed by the sentence hash; the engine inherits the
    checked status from it.  The result dict carries the payload (the
    engine's ``--json-file`` shape), the new version's review state,
    the two sentence counts, and the pieces the HTML export and the
    skipped-elements row read (the engine's own result object, the
    two names' ends, the two sides' notice lines).  The inputs are
    only read.
    """
    old_documents, old_shas, old_is_dir, old_notices = read_bundle(old_path)
    new_documents, new_shas, new_is_dir, new_notices = read_bundle(new_path)
    if old_is_dir != new_is_dir:
        raise DiffInputError(
            "inputs must both be files or both be directories")
    if not old_documents and not new_documents:
        raise DiffInputError(
            "no comparable .txt or .md files in the input directories")
    result = diff_documents(
        old_documents, new_documents,
        lang=lang,
        directory_mode=old_is_dir,
        review_entries=review_entries or None,
        order="position",
        old_sha256=(old_shas if old_is_dir
                    else list(old_shas.values())[0]),
        new_sha256=(new_shas if new_is_dir
                    else list(new_shas.values())[0]),
        version=sieve_referee.__version__)
    return {
        "payload": result.payload,
        "review_out": result.review_out,
        "old_sentence_count": result.old_sentence_count,
        "new_sentence_count": result.new_sentence_count,
        # the pieces the HTML export and the skipped-elements row read:
        # the engine's own result object, the names' ends only, and the
        # two sides' notice lines (the engine's own lines, one line per
        # skipped kind)
        "result": result,
        "old_name": Path(old_path).name,
        "new_name": Path(new_path).name,
        "old_notices": old_notices,
        "new_notices": new_notices,
    }


def queue_rows(payload) -> list:
    """The review list's rows: the engine's changes in the position
    order the engine numbered them in.  The rows are the engine's own
    dicts, unedited - the sentence texts stay inside them for the
    screen, and the caller never writes them anywhere."""
    return list(payload.get("changes") or [])


def sort_rows(rows, order) -> list:
    """The rows in the display order: ``position`` keeps the engine's
    numbering, ``density`` puts the changes with the most tags first
    (ties keep the position order).  A new list comes back; the rows
    themselves stay unedited."""
    if order == "density":
        return sorted(rows, key=lambda r: (-len(r.get("tags") or []),
                                           r.get("seq", 0)))
    return sorted(rows, key=lambda r: r.get("seq", 0))


def filter_rows(rows, tag) -> list:
    """The rows that carry ``tag``; ``None`` keeps every row.  The
    tags are the engine's own - the display never adds one."""
    if tag is None:
        return list(rows)
    return [row for row in rows if tag in (row.get("tags") or [])]


def tag_counts(payload) -> dict:
    """The per-tag counts, the engine's closed tag vocabulary, zeros
    included."""
    return dict((payload.get("counts") or {}).get("tags") or {})


def summary_counts(payload) -> dict:
    """The change counts of one run: the four change kinds, the
    unchanged sentences, and the files a folder comparison added or
    removed."""
    counts = payload.get("counts") or {}
    return {key: int(counts.get(key) or 0) for key in
            ("replaced", "added", "removed", "moved", "unchanged",
             "files_added", "files_removed")}


def status_counts(rows) -> dict:
    """The review state of one run, as counts: how many of the listed
    changes are checked and how many are pending."""
    out = {STATUS_CHECKED: 0, STATUS_PENDING: 0}
    for row in rows:
        status = row.get("status")
        if status in out:
            out[status] += 1
    return out


def detail_entries(change) -> list:
    """One change's details, in the engine's tag order.  A pair-shaped
    detail carries the ``removed`` and ``added`` value lists (the
    values that left and the ones that arrived); the other shapes
    carry the engine's own key/value pairs, sorted by key."""
    details = change.get("details") or {}
    entries = []
    for tag in ALL_TAGS:
        if tag not in details:
            continue
        pair = details[tag] or {}
        if "removed" in pair:
            entries.append({"tag": tag,
                            "removed": list(pair.get("removed") or []),
                            "added": list(pair.get("added") or [])})
        else:
            entries.append({"tag": tag,
                            "flat": [(str(key), str(value)) for key, value
                                     in sorted(pair.items())]})
    return entries


def export_json_text(payload) -> str:
    """The JSON text the save action writes: the engine's payload in
    the engine's own ``--json-file`` shape (sorted keys, the sentence
    texts included)."""
    return json.dumps(payload, ensure_ascii=False, indent=2,
                      sort_keys=True)


def export_html_text(record) -> str:
    """The HTML text the save action writes: the engine's own one-file
    report (``render_diff_html``, the ``--html-file`` bytes) over the
    run's own result, names and notice lines.  The engine's function
    takes only the arguments it takes - the report carries the run's
    own order and tags, and nothing here re-sorts or re-filters."""
    return render_diff_html(
        record["result"], record["old_name"], record["new_name"],
        record["old_notices"], record["new_notices"])


def _skip_kind_of(line):
    """``(file name, kind)`` of one notice line, or ``None``: the
    engine's lines are ``docx_skipped comments`` (one line per kind,
    the kinds in the engine's own declaration order), and a folder's
    lines carry the file's own name in front (``name: docx_skipped
    comments``).  A line without the engine's words keeps out."""
    for prefix in ("docx_skipped ", "odt_skipped "):
        at = line.find(prefix)
        if at < 0:
            continue
        file_part = line[:at].rstrip(": ") if at else ""
        return file_part, line[at + len(prefix):].strip()
    return None


def doc_skip_rows(lang, notices) -> list:
    """One side's skipped-element display rows: ``(file, names)``
    pairs, the names of the kinds the engine's lines carry, in the
    lines' own order (the engine's declaration order).  A single
    file's rows carry an empty file name; a folder's rows carry the
    file's own name.  Every kind of the engine's table carries a name
    in both languages (the completeness test keeps the table
    covered); a kind outside the table keeps the engine's own
    spelling - the display never invents a word."""
    rows = []
    for line in notices or ():
        parsed = _skip_kind_of(str(line))
        if parsed is None:
            continue
        file_part, kind = parsed
        key = "compare_versions_doc_skip_" + kind
        name = sieve_tray_i18n.tr(lang, key)
        if name == key:
            name = kind
        if rows and rows[-1][0] == file_part:
            rows[-1][1].append(name)
        else:
            rows.append([file_part, [name]])
    return [(file_part, tuple(names)) for file_part, names in rows]


def doc_error_display(lang, message) -> str:
    """The display form of one failed run's message: the engine's own
    document error word (the word in the engine's closed table) rides
    its name, and the file's own name stays behind it.  Every other
    message stays as it arrived."""
    text = str(message)
    for word in DOC_ERROR_WORDS:
        head = "DiffInputError: %s:" % word
        if head in text or text.startswith("%s:" % word):
            name = sieve_tray_i18n.tr(
                lang, "compare_versions_doc_error_" + word)
            rest = text.split("%s:" % word, 1)[1].strip()
            return "%s: %s" % (name, rest) if rest else name
    return text


def load_review_state(path) -> dict:
    """One review-record file as review entries.

    The engine's own readers validate the two shapes: the review
    state (sentence hash -> status and note) first, then the
    confirmation record (backing/scope), whose sentences arrive as
    checked.  A file in neither shape raises the engine's input error
    with the first reader's message (the engine's readers raise their
    own two error types, and the page reads one).
    """
    first_error = None
    try:
        return load_review_file(str(path))
    except (DiffInputError, TagFileError) as error:
        first_error = error
    try:
        return audit_entries_as_review(
            load_diff_audit_tags(str(path)))
    except (DiffInputError, TagFileError):
        raise DiffInputError(str(first_error))
