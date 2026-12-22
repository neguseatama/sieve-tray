"""
sieve_tray_compare.py - the Compare Versions page's pure layer.

The page lines up two versions of one document and shows which
sentences changed, with the change kind and the observation tags the
Sieve Referee diff lane returns.  This module keeps the decisions the
page makes mechanical and Qt-free: read the two inputs, call the
engine, shape the rows, filter, sort, and carry the review state
between runs.

Everything here runs on the engine's own words:

- ``read_bundle`` reads one input: a single ``.txt``/``.md`` file, or
  a folder's ``.txt``/``.md`` files in name order.  The text is UTF-8
  (a byte-order mark is accepted), the originals are only read, and
  the file names are matched against the folder's own listing, so a
  case-insensitive file system cannot inject a near-miss name.
- ``run_compare`` reads both inputs and calls the engine's diff once.
  The result carries the payload (the same shape the engine's
  ``--json-file`` writes), the review state of the new version, and
  the two sentence counts.  The same inputs always build the same
  result; nothing here reads the clock, the network or the screen.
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
"""
import hashlib
import json
import os
from pathlib import Path

import sieve_referee
from sieve_referee.diff_engine import (
    ALL_TAGS,
    DiffInputError,
    audit_entries_as_review,
    diff_documents,
    load_diff_audit_tags,
    load_review_file,
)
from sieve_referee.quantifier_audit import TagFileError

# the input kinds the diff lane reads (the engine's own lane reads
# .txt and .md only; the registration table references the engine
# side's TEXT_EXTS for the drop match)
INPUT_SUFFIXES = (".txt", ".md")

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
    """One input as ``(name -> text, name -> sha256, is_dir)``.

    A single file arrives under its own name; a folder's readable
    ``.txt``/``.md`` files arrive in name order.  The listing is the
    folder's own spelling, so the match survives a case-insensitive
    file system.  A missing, unreadable or non-UTF-8 input raises the
    engine's own input error; the file itself is only read.
    """
    path = Path(path)
    if not path.exists():
        raise DiffInputError("input not found: %s" % path)
    if path.is_dir():
        documents = {}
        shas = {}
        names = sorted(
            name for name in os.listdir(path)
            if name.lower().endswith(INPUT_SUFFIXES)
            and (path / name).is_file())
        for name in names:
            try:
                raw = (path / name).read_bytes()
            except OSError:
                raise DiffInputError("input is not readable: %s" % name)
            documents[name] = _decode_text(raw, name)
            shas[name] = _sha256_hex(raw)
        return documents, shas, True
    if not path.is_file():
        raise DiffInputError("input is not a regular file: %s" % path)
    try:
        raw = path.read_bytes()
    except OSError:
        raise DiffInputError("input is not readable: %s" % path)
    return {path.name: _decode_text(raw, path)}, \
        {path.name: _sha256_hex(raw)}, False


def run_compare(old_path, new_path, lang="auto",
                review_entries=None) -> dict:
    """One comparison: the engine's diff over the two inputs.

    ``lang`` is ``ja`` / ``en`` / ``auto`` (the engine resolves the
    auto profile deterministically).  ``review_entries`` carries the
    review state keyed by the sentence hash; the engine inherits the
    checked status from it.  The result dict carries the payload (the
    engine's ``--json-file`` shape), the new version's review state,
    and the two sentence counts.  The inputs are only read.
    """
    old_documents, old_shas, old_is_dir = read_bundle(old_path)
    new_documents, new_shas, new_is_dir = read_bundle(new_path)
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
