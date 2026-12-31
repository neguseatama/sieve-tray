"""The 2.29.0 Tidy PDF page: the split, the merge and the rotate.

The pure layer (sieve_tray_pdf) is measured against the request's
expectation matrix: the page-range parser, the decided output names,
the three operations' page counts and dimensions, the refusal words,
the untouched originals and the deterministic output bytes.  The PDF
fixtures are generated in these tests with pypdf itself - blank pages
with per-page dimensions, five pages in ``a`` and three in ``b`` - no
binary rides the repository.  The GUI tests click the real page
(the QTest path, the dialogs stubbed at QFileDialog), and the wheel
smoke runs the pure layer from an installed wheel.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import sieve_tray

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _require_qt  # noqa: E402
from test_mr_2_28_0 import _switch_combo  # noqa: E402

import sieve_tray_pdf as pdf_model  # noqa: E402
from sieve_tray_i18n import STRINGS, tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the fixtures: blank pages with per-page dimensions, written by pypdf
# in the tests themselves (no binary in the repository)
# ---------------------------------------------------------------------------

def _page_sizes(count, w0, h0, dw, dh):
    return [(w0 + dw * i, h0 + dh * i) for i in range(count)]


def _write_pdf(path, pages):
    from pypdf import PdfWriter
    writer = PdfWriter()
    for width, height in pages:
        writer.add_blank_page(width=width, height=height)
    buffer = io.BytesIO()
    writer.write(buffer)
    path.write_bytes(buffer.getvalue())


def _widths(path):
    from pypdf import PdfReader
    return [round(float(page.mediabox.width))
            for page in PdfReader(str(path)).pages]


def _angles(path):
    from pypdf import PdfReader
    return [page.rotation for page in PdfReader(str(path)).pages]


def _a(tmp_path):
    src = tmp_path / "a.pdf"
    _write_pdf(src, _page_sizes(5, 200, 300, 10, 5))
    return src


def _b(tmp_path):
    src = tmp_path / "b.pdf"
    _write_pdf(src, _page_sizes(3, 150, 260, 7, 3))
    return src


# ---------------------------------------------------------------------------
# TP-T01..T03: the page-range parser and the decided names
# ---------------------------------------------------------------------------

def test_tp_t01_parse_page_ranges_matrix():
    # the request's own cases, measured verbatim
    assert pdf_model.parse_page_ranges("1-3,5,7-", 9) == \
        (1, 2, 3, 5, 7, 8, 9)
    assert pdf_model.parse_page_ranges("2", 9) == (2,)
    # duplicates stay as they are written (the merge order rides the
    # same parser)
    assert pdf_model.parse_page_ranges("1,1", 9) == (1, 1)
    # the closed error words
    for text, word in (("3-1", "range_syntax"), ("0", "range_out_of_bounds"),
                       ("10", "range_out_of_bounds"), ("", "range_empty"),
                       ("abc", "range_syntax"), ("1,,2", "range_syntax"),
                       ("5-10", "range_out_of_bounds"),
                       ("2-0", "range_out_of_bounds"),
                       ("1-3-5", "range_syntax"),
                       ("10-", "range_out_of_bounds")):
        with pytest.raises(ValueError) as exc:
            pdf_model.parse_ranges(text, 9)
        assert str(exc.value) == word, (text, str(exc.value), word)
    # the bounds ride the file's own page count
    assert pdf_model.parse_page_ranges("1-", 9) == \
        tuple(range(1, 10))
    assert pdf_model.parse_page_ranges("9", 9) == (9,)
    with pytest.raises(ValueError) as exc:
        pdf_model.parse_ranges("2", 1)
    assert str(exc.value) == "range_out_of_bounds"
    # the surrounding whitespace never reaches the numbers
    assert pdf_model.parse_page_ranges(" 1-3 , 5 ", 9) == (1, 2, 3, 5)


def test_tp_t02_split_plans():
    assert pdf_model.chunk_ranges(5, 2) == [(1, 2), (3, 4), (5, 5)]
    assert pdf_model.chunk_ranges(4, 4) == [(1, 4)]
    assert pdf_model.chunk_ranges(4, 9) == [(1, 4)]
    with pytest.raises(ValueError) as exc:
        pdf_model.chunk_ranges(4, 0)
    assert str(exc.value) == "range_syntax"


def test_tp_t03_output_names():
    assert pdf_model.split_output_name("a", 1, 2) == "a_001-002.pdf"
    assert pdf_model.split_output_name("a", 3, 5) == "a_003-005.pdf"
    assert pdf_model.split_output_name("a", 9, 9) == "a_009-009.pdf"
    assert pdf_model.rotate_output_name("a") == "a_rotated.pdf"
    assert pdf_model.rotate_output_name("a_rotated") == \
        "a_rotated_rotated.pdf"
    assert pdf_model.normalize_merge_name("merged") == "merged.pdf"
    assert pdf_model.normalize_merge_name("book") == "book.pdf"
    assert pdf_model.normalize_merge_name("b.PDF") == "b.PDF"
    assert pdf_model.normalize_merge_name(" b.pdf ") == "b.pdf"


# ---------------------------------------------------------------------------
# TP-T04..T07: the three operations, measured against the request's
# expectations
# ---------------------------------------------------------------------------

def test_tp_t04_split_by_ranges(tmp_path):
    src = _a(tmp_path)
    before = src.read_bytes()
    out = tmp_path / "out"
    out.mkdir()
    result = pdf_model.run_split(src, out, "1-2,3-5")
    assert "rows" in result, result
    rows = result["rows"]
    assert [row["file"] for row in rows] == ["a_001-002.pdf",
                                             "a_003-005.pdf"]
    assert [row["pages"] for row in rows] == [2, 3]
    # the row page counts sum to the ranges' own total
    assert sum(row["pages"] for row in rows) == 5
    # every written page keeps the source page's dimensions
    assert _widths(out / "a_001-002.pdf") == [200, 210]
    assert _widths(out / "a_003-005.pdf") == [220, 230, 240]
    # the digests are the written files' own sha256
    for row in rows:
        assert row["sha256"] == hashlib.sha256(
            (out / row["file"]).read_bytes()).hexdigest()
    # the original keeps its bytes
    assert src.read_bytes() == before


def test_tp_t05_split_by_page_count(tmp_path):
    src = _a(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    result = pdf_model.run_split(src, out, "", per_file=2)
    assert [row["file"] for row in result["rows"]] == \
        ["a_001-002.pdf", "a_003-004.pdf", "a_005-005.pdf"]
    assert [row["pages"] for row in result["rows"]] == [2, 2, 1]
    assert sum(row["pages"] for row in result["rows"]) == 5
    assert _widths(out / "a_005-005.pdf") == [240]


def test_tp_t06_rotate(tmp_path):
    src = _a(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    result = pdf_model.run_rotate(src, out, "2", 90)
    assert [row["pages"] for row in result["rows"]] == [5]
    assert _angles(out / "a_rotated.pdf") == [0, 90, 0, 0, 0]
    assert _widths(out / "a_rotated.pdf") == [200, 210, 220, 230, 240]
    # the rotation adds up: the written copy rotated again rides 180
    result = pdf_model.run_rotate(out / "a_rotated.pdf", out, "2", 90)
    assert _angles(out / "a_rotated_rotated.pdf") == [0, 180, 0, 0, 0]
    # an empty page text turns every page
    other = tmp_path / "out2"
    other.mkdir()
    pdf_model.run_rotate(src, other, "", 270)
    assert _angles(other / "a_rotated.pdf") == [270, 270, 270, 270, 270]


def test_tp_t07_merge(tmp_path):
    a = _a(tmp_path)
    b = _b(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    result = pdf_model.run_merge([a, b], out, "merged")
    assert [row["pages"] for row in result["rows"]] == [8]
    # the order rides the list: a's five pages, then b's three
    assert _widths(out / "merged.pdf") == \
        [200, 210, 220, 230, 240, 150, 157, 164]
    # the name rides the user's text, .pdf added when missing
    result = pdf_model.run_merge([a, b], out, "book")
    assert result["rows"][0]["file"] == "book.pdf"
    assert _widths(out / "book.pdf") == \
        [200, 210, 220, 230, 240, 150, 157, 164]


# ---------------------------------------------------------------------------
# TP-T08..T09: the refusal words and the untouched folder
# ---------------------------------------------------------------------------

def test_tp_t08_refusal_words(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    # an encrypted PDF is refused, no password is asked
    from pypdf import PdfWriter
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("secret")
    buffer = io.BytesIO()
    writer.write(buffer)
    encrypted = tmp_path / "locked.pdf"
    encrypted.write_bytes(buffer.getvalue())
    assert pdf_model.run_split(encrypted, out, "1") == \
        {"error": "encrypted"}
    assert pdf_model.run_merge([encrypted], out, "x") == \
        {"error": "encrypted"}
    assert pdf_model.run_rotate(encrypted, out, "1", 90) == \
        {"error": "encrypted"}
    # a broken file is unreadable
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf header at all")
    assert pdf_model.run_split(broken, out, "1") == \
        {"error": "unreadable"}
    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"")
    assert pdf_model.run_merge([empty], out, "x") == \
        {"error": "unreadable"}
    assert list(out.iterdir()) == []


def test_tp_t09_existing_output_writes_nothing(tmp_path):
    src = _a(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    # a first split writes both files; a second run of the same ranges
    # stops with the closed word and the folder keeps its bytes
    assert "rows" in pdf_model.run_split(src, out, "1-2,3-5")
    (out / "a_rotated.pdf").write_bytes(b"keep me")
    before = {p.name: p.read_bytes() for p in sorted(out.iterdir())}
    assert pdf_model.run_split(src, out, "1-2,3-5") == \
        {"error": "exists"}
    assert pdf_model.run_rotate(src, out, "1", 90) == {"error": "exists"}
    after = {p.name: p.read_bytes() for p in sorted(out.iterdir())}
    assert after == before
    # a fresh folder: the pre-created target stops the merge too
    other = tmp_path / "out2"
    other.mkdir()
    (other / "book.pdf").write_bytes(b"keep me")
    b = _b(tmp_path)
    assert pdf_model.run_merge([src, b], other, "book") == \
        {"error": "exists"}
    assert (other / "book.pdf").read_bytes() == b"keep me"
    assert list(other.iterdir()) == [other / "book.pdf"]


# ---------------------------------------------------------------------------
# TP-T10: the deterministic bytes (the same input, the same call, the
# same output bytes, twice)
# ---------------------------------------------------------------------------

def test_tp_t10_deterministic_bytes(tmp_path):
    a = _a(tmp_path)
    b = _b(tmp_path)
    out1 = tmp_path / "out1"
    out2 = tmp_path / "out2"
    out1.mkdir()
    out2.mkdir()
    one = pdf_model.run_split(a, out1, "1-2,3-5")
    two = pdf_model.run_split(a, out2, "1-2,3-5")
    assert [row["sha256"] for row in one["rows"]] == \
        [row["sha256"] for row in two["rows"]]
    for name in ("a_001-002.pdf", "a_003-005.pdf"):
        assert (out1 / name).read_bytes() == (out2 / name).read_bytes()
    one = pdf_model.run_merge([a, b], out1, "merged")
    two = pdf_model.run_merge([a, b], out2, "merged")
    assert one["rows"][0]["sha256"] == two["rows"][0]["sha256"]
    assert (out1 / "merged.pdf").read_bytes() == \
        (out2 / "merged.pdf").read_bytes()
    one = pdf_model.run_rotate(a, out1, "2", 90)
    two = pdf_model.run_rotate(a, out2, "2", 90)
    assert one["rows"][0]["sha256"] == two["rows"][0]["sha256"]
    assert (out1 / "a_rotated.pdf").read_bytes() == \
        (out2 / "a_rotated.pdf").read_bytes()


# ---------------------------------------------------------------------------
# TP-T11: the closed refusal words and their i18n keys
# ---------------------------------------------------------------------------

def test_tp_t11_words_closed_set():
    words = pdf_model.error_words()
    assert words == ("encrypted", "unreadable", "range_syntax",
                     "range_out_of_bounds", "range_empty", "exists")
    assert len(words) == len(set(words))
    keys = set()
    for word in words:
        key = pdf_model.word_display_key(word)
        assert key == "pdf_error_" + word, word
        keys.add(key)
        for lang in ("en", "ja"):
            assert key in STRINGS[lang], (lang, key)
            assert STRINGS[lang][key] != key, (lang, key)
    # nothing extra: the i18n carries exactly these word keys
    carried = {k for k in STRINGS["en"] if k.startswith("pdf_error_")}
    assert carried == keys
    # an unknown word keeps the raw word (no key, no invention)
    assert pdf_model.word_display_key("not_a_word_yet") is None


# ---------------------------------------------------------------------------
# TP-T12: the registration and the docs
# ---------------------------------------------------------------------------

def test_tp_t12_registration_and_docs():
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 40
    pages = [d for d in gui.PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in gui.PAGE_DEFS if d["kind"] == "head"]
    # 2.30.0: the scratch page joins after attachments (27 pages)
    assert len(pages) == 33 and len(heads) == 7
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("normalize") + 1] == "pdf"
    # 2.31.0: the page-images-and-OCR page joins after the tidy-PDF
    # page, so the notes group follows it now
    assert keys[keys.index("pdf") + 1] == "ocr"
    assert keys[keys.index("ocr") + 1] == "grp_notes"
    assert keys[keys.index("attachments") + 1] == "scratch"
    assert keys[keys.index("scratch") + 1] == "grp_records"
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "pdf")
    assert d["name_key"] == "pdf_tab" and d["tip_key"] == "pdf_tip"
    assert d["folder_input"] is False
    assert d["file_exts"] == pdf_model.PDF_FILE_EXTS
    assert d["file_delivers"] is False
    # the card: the tidy-PDF page rides the tidy card after normalize,
    # and the 2.31.0 page-images-and-OCR page rides after it
    assert dict(gui.START_CARDS)["start_card_tidy"] == \
        ("rename", "clean", "normalize", "pdf", "ocr")
    # the drop lanes: a .pdf file opens the page, a folder never
    # matches it
    import tempfile
    folder = Path(tempfile.mkdtemp()) / "pdf-drop"
    folder.mkdir()
    pdf_file = folder / "doc.pdf"
    pdf_file.write_bytes(b"")
    cands = gui.drop_candidates([pdf_file])
    assert ("pdf", "open", "all") in cands
    assert all(c[0] != "pdf" for c in gui.drop_candidates([folder]))
    # the page-registry wording stays in step with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "40 行（ページ 33 + 見出し 7）" in registry
    assert "`pdf` は `grp_tidy` の見出しの下" in registry
    for lang in ("en", "ja"):
        assert tr(lang, "pdf_tab") != "pdf_tab"
        assert tr(lang, "pdf_tip") != "pdf_tip"
    names = [tr(lang, entry["name_key"]) for entry in gui.PAGE_DEFS]
    assert len(names) == len(set(names))


# ---------------------------------------------------------------------------
# TP-T13..T16: the GUI (real clicks, the dialogs stubbed at QFileDialog)
# ---------------------------------------------------------------------------

def _pdf_window(tmp_path):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("pdf")
    # the stacked panels' buttons take their geometry from a shown
    # window: the clicks land on the mapped position only then
    win.show()
    QApplication.instance().processEvents()
    return win


def test_tp_t13_gui_split_run(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401 - the QApplication window
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = QApplication.instance() or QApplication([])
    src = _a(tmp_path)
    before = src.read_bytes()
    out = tmp_path / "out"
    out.mkdir()
    win = _pdf_window(tmp_path)
    page = win.pdf_page
    try:
        picked = {"src": str(src), "out": str(out)}

        def _fake_file_dialog(*_args, **_kwargs):
            return picked["src"], ""

        def _fake_dir_dialog(*_args, **_kwargs):
            return picked["out"]

        monkeypatch.setattr(QFileDialog, "getOpenFileName",
                            staticmethod(_fake_file_dialog))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(_fake_dir_dialog))
        _click(app, page.pdf_input_pick_button)
        assert page.pdf_input_edit.text() == str(src)
        _click(app, page.pdf_output_pick_button)
        assert page.pdf_output_edit.text() == str(out)
        page.pdf_ranges_edit.setText("1-2,3-5")
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_notice_label.text() == ""
        assert page.pdf_status_label.text() == tr(
            "ja", "pdf_status_wrote", n=2)
        table = page.pdf_result_table
        assert table.rowCount() == 2
        assert table.item(0, 0).text() == "a_001-002.pdf"
        assert table.item(0, 1).text() == "2"
        assert table.item(0, 2).text() == hashlib.sha256(
            (out / "a_001-002.pdf").read_bytes()).hexdigest()
        assert table.item(1, 0).text() == "a_003-005.pdf"
        assert table.item(1, 1).text() == "3"
        assert [table.horizontalHeaderItem(c).text() for c in range(3)] == [
            tr("ja", "pdf_col_file"), tr("ja", "pdf_col_pages"),
            tr("ja", "pdf_col_sha256")]
        # the original keeps its bytes
        assert src.read_bytes() == before
    finally:
        win.close()


def test_tp_t14_gui_merge_run(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = QApplication.instance() or QApplication([])
    a = _a(tmp_path)
    b = _b(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    win = _pdf_window(tmp_path)
    page = win.pdf_page
    try:
        _switch_combo(page.pdf_op_combo, "merge")
        picked = {"out": str(out), "files": [str(a), str(b)]}

        def _fake_files_dialog(*_args, **_kwargs):
            return picked["files"], ""

        def _fake_dir_dialog(*_args, **_kwargs):
            return picked["out"]

        monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                            staticmethod(_fake_files_dialog))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(_fake_dir_dialog))
        _click(app, page.pdf_output_pick_button)
        # the source row is the split/rotate lane's own: the merge
        # hides it
        assert page.pdf_input_edit.isVisibleTo(page) is False
        _click(app, page.pdf_merge_pick_button)
        assert page.pdf_merge_list.count() == 2
        assert page.pdf_merge_list.item(0).text() == str(a)
        assert page.pdf_merge_list.item(1).text() == str(b)
        # the reorder rides the real clicks: down moves the first row
        # beneath the second, up brings it back
        page.pdf_merge_list.setCurrentRow(0)
        _click(app, page.pdf_merge_down_button)
        assert page.pdf_merge_list.item(0).text() == str(b)
        assert page.pdf_merge_list.item(1).text() == str(a)
        _click(app, page.pdf_merge_up_button)
        assert page.pdf_merge_list.item(0).text() == str(a)
        # the default name rides the edit
        assert page.pdf_merge_name_edit.text() == "merged.pdf"
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_status_label.text() == tr(
            "ja", "pdf_status_wrote", n=1)
        table = page.pdf_result_table
        assert table.rowCount() == 1
        assert table.item(0, 0).text() == "merged.pdf"
        assert table.item(0, 1).text() == "8"
        assert _widths(out / "merged.pdf") == \
            [200, 210, 220, 230, 240, 150, 157, 164]
        # the remove rides its click too
        page.pdf_merge_list.setCurrentRow(1)
        _click(app, page.pdf_merge_remove_button)
        assert page.pdf_merge_list.count() == 1
    finally:
        win.close()


def test_tp_t15_gui_rotate_and_refusals(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = QApplication.instance() or QApplication([])
    src = _a(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    win = _pdf_window(tmp_path)
    page = win.pdf_page
    try:
        picked = {"src": str(src), "out": str(out)}

        def _fake_file_dialog(*_args, **_kwargs):
            return picked["src"], ""

        def _fake_dir_dialog(*_args, **_kwargs):
            return picked["out"]

        monkeypatch.setattr(QFileDialog, "getOpenFileName",
                            staticmethod(_fake_file_dialog))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(_fake_dir_dialog))
        _switch_combo(page.pdf_op_combo, "rotate")
        _click(app, page.pdf_input_pick_button)
        _click(app, page.pdf_output_pick_button)
        page.pdf_rotate_pages_edit.setText("2")
        # the angle rides the combo's own order (90, 180, 270)
        assert [page.pdf_angle_combo.itemData(i) for i
                in range(page.pdf_angle_combo.count())] == [90, 180, 270]
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert _angles(out / "a_rotated.pdf") == [0, 90, 0, 0, 0]
        # the second run refuses the existing output with the closed
        # word's own sentence, and the folder keeps its bytes
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_notice_label.text() == tr("ja", "pdf_error_exists")
        assert page.pdf_result_table.rowCount() == 0
        # the encrypted PDF carries its own sentence
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.encrypt("secret")
        buffer = io.BytesIO()
        writer.write(buffer)
        locked = tmp_path / "locked.pdf"
        locked.write_bytes(buffer.getvalue())
        picked["src"] = str(locked)
        _click(app, page.pdf_input_pick_button)
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_notice_label.text() == \
            tr("ja", "pdf_error_encrypted")
        assert page.pdf_result_table.rowCount() == 0
    finally:
        win.close()


def test_tp_t16_gui_guides_and_stale_results(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401
    from PySide6.QtWidgets import QApplication, QFileDialog
    app = QApplication.instance() or QApplication([])
    src = _a(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    win = _pdf_window(tmp_path)
    page = win.pdf_page
    try:
        picked = {"src": str(src), "out": str(out), "next": str(other)}

        def _fake_file_dialog(*_args, **_kwargs):
            return picked["src"], ""

        def _fake_files_dialog(*_args, **_kwargs):
            return [picked["src"]], ""

        def _fake_dir_dialog(*_args, **_kwargs):
            return picked["out"]

        monkeypatch.setattr(QFileDialog, "getOpenFileName",
                            staticmethod(_fake_file_dialog))
        monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                            staticmethod(_fake_files_dialog))
        monkeypatch.setattr(QFileDialog, "getExistingDirectory",
                            staticmethod(_fake_dir_dialog))
        # without the output folder the run says so and stays silent
        _click(app, page.pdf_run_button)
        assert page.pdf_notice_label.text() == tr("ja", "pdf_need_output")
        assert page.pdf_result_table.rowCount() == 0
        _click(app, page.pdf_output_pick_button)
        # without the source file the split says so
        _click(app, page.pdf_run_button)
        assert page.pdf_notice_label.text() == tr("ja", "pdf_need_input")
        # a broken range text carries the closed word's own sentence
        _click(app, page.pdf_input_pick_button)
        page.pdf_ranges_edit.setText("3-1")
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_notice_label.text() == \
            tr("ja", "pdf_error_range_syntax")
        # the merge's own guides ride the same shape
        _switch_combo(page.pdf_op_combo, "merge")
        assert page.pdf_input_edit.isVisibleTo(page) is False
        _click(app, page.pdf_run_button)
        assert page.pdf_notice_label.text() == \
            tr("ja", "pdf_need_merge_files")
        page.pdf_merge_name_edit.setText("")
        _click(app, page.pdf_merge_pick_button)
        _click(app, page.pdf_run_button)
        assert page.pdf_notice_label.text() == tr("ja", "pdf_need_name")
        page.pdf_merge_name_edit.setText("merged.pdf")
        # a finished split's rows die on the next choice change
        _switch_combo(page.pdf_op_combo, "split")
        page.pdf_ranges_edit.setText("1-2")
        _click(app, page.pdf_run_button)
        assert _pump(lambda: page.pdf_run_button.isEnabled())
        assert page.pdf_result_table.rowCount() == 1
        picked["out"], picked["next"] = picked["next"], picked["out"]
        _click(app, page.pdf_output_pick_button)
        assert page.pdf_output_edit.text() == str(other)
        assert page.pdf_result_table.rowCount() == 0
        assert page.pdf_status_label.text() == ""
    finally:
        win.close()


# ---------------------------------------------------------------------------
# TP-T17: the installed wheel rides the pure layer
# ---------------------------------------------------------------------------

TP_SMOKE_SCRIPT = """\
import importlib.metadata, json
import sieve_tray_pdf as pdf_model
out = {
    "ranges": pdf_model.parse_page_ranges("1-3,5,7-", 9),
    "split_name": pdf_model.split_output_name("a", 1, 2),
    "rotate_name": pdf_model.rotate_output_name("a"),
    "merge_name": pdf_model.normalize_merge_name("book"),
    "words": list(pdf_model.error_words()),
    "requires": [r for r in importlib.metadata.requires("sieve-tray")
                 if r.startswith(("pypdf", "sieve-notes"))],
    "version": importlib.metadata.version("sieve-tray"),
}
print(json.dumps(out))
"""


def test_tp_t17_wheel_smoke(tmp_path):
    _require_qt()
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    import venv as venv_mod
    venv_dir = tmp_path / "venv"
    venv_mod.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0]),
         "sieve-recall==0.3.0"],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the engines travel from the running environment (the smoke
    # measures the wheel's own completeness)
    staging = tmp_path / "staging"
    staging.mkdir()
    from test_pk_2_11_0 import _stage_smoke_modules
    _stage_smoke_modules(staging)
    proc = subprocess.run(
        [str(py), "-c", TP_SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["ranges"] == [1, 2, 3, 5, 7, 8, 9]
    assert out["split_name"] == "a_001-002.pdf"
    assert out["rotate_name"] == "a_rotated.pdf"
    assert out["merge_name"] == "book.pdf"
    assert out["words"] == list(pdf_model.error_words())
    # the installed wheel's own Requires-Dist carries the new floor
    # (the packaging canonical order, the sieve-probe line's shape)
    assert out["requires"] == ["sieve-notes>=0.47.0", "pypdf<8,>=6.10.0"]
    assert out["version"] == sieve_tray.__version__
