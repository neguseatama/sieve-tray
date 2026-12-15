"""
sieve_tray_pdf.py - the pure model layer of the Tidy PDF page: the
page-range parser, the output naming and the three file operations
(the split, the merge and the rotate) on top of pypdf.

The same contract as the other pure layers (sieve_tray_probe,
sieve_tray_pack, the export lanes): the page hands the functions the
user's own file paths, ranges and names, verbatim.  The original files
are only ever read - every output is a new file written into the folder
the page picked, and the operation renders every output into memory
first, so the folder receives all of the outputs or none of them: an
output name that already exists stops the run before anything is
written.

The layer imports no Qt, so the operations are testable without a
QApplication.  The refusal words form one closed vocabulary (the two
input shapes, the three range shapes and the existing-output rule);
the i18n layer carries the display sentences for exactly these words,
and a word outside the vocabulary keeps its raw form.

The outputs are deterministic: the same input bytes and the same call
write the same output bytes.  pypdf's writer sets no document ID and
no creation or modification dates for the page-copying operations
(measured against the published 7.x wheel), and the info dictionary is
stripped of any date keys the running pypdf may have set, so the
output never carries a wall-clock value.
"""

import hashlib
import io
import re
from pathlib import Path

from pypdf import PdfReader, PdfWriter

# the page's own file lane: the drop registration references this
# constant, never a copy
PDF_FILE_EXTS = frozenset({".pdf"})

ANGLE_CHOICES = (90, 180, 270)

# the closed refusal words, in their display order: the two input
# shapes (the reader refuses them), the three range shapes (the
# parser raises them) and the existing-output rule (the folder check
# raises it before anything is written)
ERROR_WORDS = ("encrypted", "unreadable", "range_syntax",
               "range_out_of_bounds", "range_empty", "exists")

_TOKEN_RE = re.compile(r"^(\d+)(?:-(\d*))?$")


def error_words():
    """The closed refusal words, in their fixed order."""
    return ERROR_WORDS


def word_display_key(word):
    """The i18n key of one refusal word, or ``None`` outside the
    vocabulary (the caller then keeps the raw word)."""
    if word in ERROR_WORDS:
        return "pdf_error_" + word
    return None


# ---------------------------------------------------------------------------
# the page ranges: 1-based, comma-separated, "N", "N-M" and "N-" (to
# the last page).  Duplicates stay as they are written - the merge
# order rides the same parser - and split ranges may overlap.
# ---------------------------------------------------------------------------

def parse_ranges(text, page_count):
    """The written ranges as (start, end) pairs, 1-based inclusive.

    ``ValueError`` carries one closed word: ``range_empty`` for a
    blank text, ``range_syntax`` for a token that is no number, range
    or open-ended range (a reversed range included) and
    ``range_out_of_bounds`` for a page number outside 1..page_count.
    """
    if text is None or not text.strip():
        raise ValueError("range_empty")
    chunks = []
    for token in text.split(","):
        token = token.strip()
        match = _TOKEN_RE.match(token)
        if match is None:
            raise ValueError("range_syntax")
        start = int(match.group(1))
        if start == 0 or start > page_count:
            raise ValueError("range_out_of_bounds")
        end_text = match.group(2)
        if end_text is None:
            chunks.append((start, start))
        elif end_text == "":
            chunks.append((start, page_count))
        else:
            end = int(end_text)
            if end == 0 or end > page_count:
                raise ValueError("range_out_of_bounds")
            if end < start:
                raise ValueError("range_syntax")
            chunks.append((start, end))
    return chunks


def parse_page_ranges(text, page_count):
    """The written ranges flattened into one tuple of page numbers,
    duplicates kept as they are written."""
    pages = []
    for start, end in parse_ranges(text, page_count):
        pages.extend(range(start, end + 1))
    return tuple(pages)


def chunk_ranges(page_count, per_file):
    """The N-pages-per-file split plan: one (start, end) pair per
    output, the last one shorter when the page count does not divide."""
    if per_file < 1:
        raise ValueError("range_syntax")
    return [(start, min(start + per_file - 1, page_count))
            for start in range(1, page_count + 1, per_file)]


# ---------------------------------------------------------------------------
# the output names: decided by the operation, never by the clock
# ---------------------------------------------------------------------------

def split_output_name(stem, start, end):
    """``a`` split into the pages 1-2 writes ``a_001-002.pdf``; the
    N-pages-per-file mode uses the same shape."""
    return f"{stem}_{start:03d}-{end:03d}.pdf"


def rotate_output_name(stem):
    """``a`` rotated writes ``a_rotated.pdf`` (the next round rides
    the same rule: ``a_rotated`` rotated writes ``a_rotated_rotated``)."""
    return f"{stem}_rotated.pdf"


def normalize_merge_name(name):
    """The merged file's name: the user's own text, ``.pdf`` added
    when it is missing."""
    name = name.strip()
    return name if name.lower().endswith(".pdf") else name + ".pdf"


# ---------------------------------------------------------------------------
# the file operations: read the originals, render every output in
# memory, refuse on an existing name before anything is written, then
# write all of the outputs
# ---------------------------------------------------------------------------

def _open_pdf(path):
    """The reader of one input file, or ``ValueError`` carrying the
    closed input word: ``encrypted`` for an encrypted file,
    ``unreadable`` for anything the parser cannot open."""
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ValueError("encrypted")
        len(reader.pages)
        return reader
    except ValueError:
        raise
    except Exception:  # noqa: BLE001 - any parser failure is unreadable
        raise ValueError("unreadable")


def _write_bytes(writer):
    """The output's bytes, rendered fully in memory."""
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _clean_info(writer):
    """No wall-clock value rides the output: pypdf's writer sets no
    document ID and no dates for the page-copying operations, and any
    date key the running pypdf may set is removed here."""
    info = writer._info_obj
    info.pop("/CreationDate", None)
    info.pop("/ModDate", None)
    return writer


def _row(target, pages, data):
    """One result row: the output file's name, its page count and its
    sha256 digest.  The file's body is never shown."""
    return {"file": target.name, "pages": pages,
            "sha256": hashlib.sha256(data).hexdigest()}


def run_split(src, out_dir, ranges_text, per_file=None):
    """The split: one output file per range, the pages copied in the
    source's own order.  ``ranges_text`` is the user's own text (one
    output per written range, overlapping ranges allowed);
    ``per_file`` switches to the N-pages-per-file plan and ignores
    the text.  Returns ``{"rows": [...]}`` or ``{"error": word}``."""
    try:
        reader = _open_pdf(src)
    except ValueError as error:
        return {"error": str(error)}
    page_count = len(reader.pages)
    try:
        if per_file is None:
            chunks = parse_ranges(ranges_text, page_count)
        else:
            chunks = chunk_ranges(page_count, per_file)
    except ValueError as error:
        return {"error": str(error)}
    stem = Path(src).stem
    plans = [(Path(out_dir) / split_output_name(stem, start, end),
              start, end) for start, end in chunks]
    if any(target.exists() for target, _start, _end in plans):
        return {"error": "exists"}
    rendered = []
    try:
        for target, start, end in plans:
            writer = PdfWriter()
            for index in range(start - 1, end):
                writer.add_page(reader.pages[index])
            _clean_info(writer)
            rendered.append((target, end - start + 1, _write_bytes(writer)))
    except Exception:  # noqa: BLE001 - a page the parser opened but
        return {"error": "unreadable"}  # cannot copy stays unreadable
    for target, _pages, data in rendered:
        target.write_bytes(data)
    return {"rows": [_row(target, pages, data)
                     for target, pages, data in rendered]}


def run_merge(srcs, out_dir, name):
    """The merge: the listed files joined top to bottom into the one
    named output.  Returns ``{"rows": [...]}`` or ``{"error": word}``."""
    readers = []
    for src in srcs:
        try:
            readers.append(_open_pdf(src))
        except ValueError as error:
            return {"error": str(error)}
    target = Path(out_dir) / normalize_merge_name(name)
    if target.exists():
        return {"error": "exists"}
    writer = PdfWriter()
    try:
        for reader in readers:
            for page in reader.pages:
                writer.add_page(page)
    except Exception:  # noqa: BLE001 - a page the parser opened but
        return {"error": "unreadable"}  # cannot copy stays unreadable
    _clean_info(writer)
    data = _write_bytes(writer)
    target.write_bytes(data)
    return {"rows": [_row(target, len(writer.pages), data)]}


def run_rotate(src, out_dir, pages_text, angle):
    """The rotate: the written pages (an empty text turns every page)
    carry the angle in the written copy.  ``angle`` rides
    ANGLE_CHOICES.  Returns ``{"rows": [...]}`` or ``{"error": word}``."""
    try:
        reader = _open_pdf(src)
    except ValueError as error:
        return {"error": str(error)}
    page_count = len(reader.pages)
    try:
        if pages_text and pages_text.strip():
            pages = parse_page_ranges(pages_text, page_count)
        else:
            pages = ()
    except ValueError as error:
        return {"error": str(error)}
    if not pages:
        pages = tuple(range(1, page_count + 1))
    target = Path(out_dir) / rotate_output_name(Path(src).stem)
    if target.exists():
        return {"error": "exists"}
    writer = PdfWriter()
    try:
        for index, page in enumerate(reader.pages, start=1):
            if index in pages:
                page.rotate(angle)
            writer.add_page(page)
    except Exception:  # noqa: BLE001 - a page the parser opened but
        return {"error": "unreadable"}  # cannot copy stays unreadable
    _clean_info(writer)
    data = _write_bytes(writer)
    target.write_bytes(data)
    return {"rows": [_row(target, page_count, data)]}
