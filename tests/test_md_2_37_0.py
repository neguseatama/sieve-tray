"""The 2.37.0 Word document masking: the mask page's docx lane runs the
vendored Redact engine's docx processing through the same rules file as
the other lanes, with the two keep choices riding the engine's own
flags (both off by default).

The pure layer pins the call arguments and the receipt rows: the off
choices hand no argument at all, the keep choices ride the engine's
own flags, and the receipt's docx block answers the display rows in
the engine's own part order - nothing recomputed.  The engine lane
measures the real receipt: the masked count, the per-part counts, the
removed comments, the emptied properties, the unprocessed parts, the
byte integrity and the residue; the repeat run is byte-identical; the
both-choices-on run keeps the comment and the author; the Lens
observation reads the default output with no office kind and the
kept-comment output with the comment and the properties; the folder
run answers the same totals and symbols the whole-folder lane shows.
The GUI test clicks the real page: the docx run fills the receipt
table and the folder run fills the folder-wide tables.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import json
import os
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _replace_text, _require_qt  # noqa: E402

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import sieve_tray  # noqa: E402
from sieve_tray import (mask_docx_call_args, mask_docx_run,  # noqa: E402
                        docx_receipt_rows, docx_receipt_parts)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WT = "{" + W + "}"   # the ElementTree tag form of the same namespace
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
RL = "http://schemas.openxmlformats.org/package/2006/relationships"
DC = "http://purl.org/dc/elements/1.1/"
CP = ("http://schemas.openxmlformats.org/package/2006/metadata/"
      "core-properties")
EP = ("http://schemas.openxmlformats.org/officeDocument/2006/"
      "extended-properties")

RULES_TEXT = "rule 鈴木一郎:same-value\nbuiltin phone-jp:same-value\n"
RULES_SUZUKI_ONLY = "rule 鈴木一郎:same-value\n"


def _write_zip(path, parts):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data.encode("utf-8"))


def _build_mask_docx(path):
    """The masking fixture: a bold run inside the first paragraph, a
    table cell with a phone number, a footnote, a comment, and the
    author and the last modifier in the core properties - the eight
    zip entries the receipt's part accounting reads."""
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:document xmlns:w="%s"><w:body>'
        "<w:p>"
        '<w:r><w:t xml:space="preserve">連絡先は</w:t></w:r>'
        '<w:r><w:rPr><w:b/></w:rPr><w:t>鈴木</w:t></w:r>'
        '<w:r><w:t>一郎</w:t></w:r>'
        '<w:r><w:t xml:space="preserve">です。</w:t></w:r>'
        "</w:p>"
        "<w:tbl><w:tr><w:tc><w:p>"
        '<w:r><w:t xml:space="preserve">電話 090-1234-5678</w:t></w:r>'
        "</w:p></w:tc></w:tr></w:tbl>"
        "<w:p>"
        '<w:r><w:t>以上です。</w:t>'
        '<w:footnoteReference w:id="1"/></w:r>'
        '<w:commentRangeStart w:id="0"/>'
        '<w:r><w:commentReference w:id="0"/></w:r>'
        '<w:commentRangeEnd w:id="0"/>'
        "</w:p>"
        "</w:body></w:document>" % W)
    footnotes = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:footnotes xmlns:w="%s">'
        '<w:footnote w:id="1"><w:p>'
        '<w:r><w:t>注：鈴木一郎の件</w:t></w:r>'
        "</w:p></w:footnote></w:footnotes>" % W)
    comments = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:comments xmlns:w="%s">'
        '<w:comment w:id="0" w:author="田中" w:date="2026-01-01T09:00:00Z">'
        "<w:p><w:r><w:t>鈴木一郎へ確認</w:t></w:r></w:p>"
        "</w:comment></w:comments>" % W)
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="%s">'
        '<Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/footnotes.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.footnotes+xml"/>'
        '<Override PartName="/word/comments.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.comments+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType='
        '"application/vnd.openxmlformats-package.core-properties+xml"/>'
        "</Types>" % CT)
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'package/2006/relationships/metadata/core-properties" '
        'Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/extended-properties" '
        'Target="docProps/app.xml"/>'
        "</Relationships>" % RL)
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/footnotes" '
        'Target="footnotes.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/comments" '
        'Target="comments.xml"/>'
        "</Relationships>" % RL)
    core = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="%s" xmlns:dc="%s">'
        "<dc:creator>山田太郎</dc:creator>"
        "<cp:lastModifiedBy>山田花子</cp:lastModifiedBy>"
        "</cp:coreProperties>" % (CP, DC))
    app = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="%s"><Application>Test</Application>'
        "</Properties>" % EP)
    _write_zip(path, [("[Content_Types].xml", ct),
                      ("_rels/.rels", root_rels),
                      ("word/document.xml", document),
                      ("word/_rels/document.xml.rels", doc_rels),
                      ("word/footnotes.xml", footnotes),
                      ("word/comments.xml", comments),
                      ("docProps/core.xml", core),
                      ("docProps/app.xml", app)])


def _para_text(docx_path, part="word/document.xml"):
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read(part))
    return ["".join(t.text or "" for t in p.iter(WT + "t"))
            for p in root.iter(WT + "p")]


def _write_rules(tmp_path, text):
    rules = tmp_path / "rules.txt"
    rules.write_text(text, encoding="utf-8")
    return rules


# ---------------------------------------------------------------------------
# MD-T01: the pure layer
# ---------------------------------------------------------------------------

def test_md_t01_call_args_and_the_receipt_rows():
    # the off choices hand no argument at all
    argv = mask_docx_call_args("in.docx", ["鈴木一郎:same-value"],
                               ["phone-jp:same-value"], "out.docx")
    assert argv == ["in.docx", "-o", "out.docx",
                    "--rule", "鈴木一郎:same-value",
                    "--builtin", "phone-jp:same-value"]
    # the keep choices ride the engine's own flags
    argv = mask_docx_call_args("in.docx", [], [], "out.docx",
                               receipt_path="r.json",
                               keep_properties=True, keep_comments=True)
    assert argv == ["in.docx", "-o", "out.docx", "--keep-properties",
                    "--keep-comments", "--receipt", "r.json"]
    # the part words are the engine's own closed vocabulary, in the
    # engine's own order
    import sieve_redact
    assert docx_receipt_parts() == sieve_redact.DOCX_PART_TYPES
    # the receipt rows read the receipt's docx block, nothing recomputed
    receipt = {
        "total_redactions": 3,
        "byte_integrity_verified": True,
        "pattern_appearance_in_output": "none",
        "docx": {
            "processed_parts": {"body": 1, "footnotes": 1, "endnotes": 0,
                                "header": 0, "footer": 0, "comments": 0},
            "removed_comments": 1,
            "removed_revisions": 0,
            "emptied_properties": 2,
            "unprocessed_parts": 2,
        },
    }
    rows = docx_receipt_rows(receipt)
    assert rows["parts"] == [("body", 1), ("footnotes", 1), ("endnotes", 0),
                             ("header", 0), ("footer", 0), ("comments", 0)]
    assert rows["removed_comments"] == 1
    assert rows["removed_revisions"] == 0
    assert rows["emptied_properties"] == 2
    assert rows["unprocessed_parts"] == 2
    assert rows["total_redactions"] == 3
    assert rows["integrity_verified"] is True
    assert rows["residue"] == "none"
    # a receipt without the docx block yields empty values
    empty = docx_receipt_rows({})
    assert empty["parts"] == [(name, None) for name in
                              docx_receipt_parts()]
    assert empty["removed_comments"] is None


# ---------------------------------------------------------------------------
# MD-T02: the engine lane
# ---------------------------------------------------------------------------

def test_md_t02_docx_run_receipt_and_the_repeat(tmp_path):
    src = tmp_path / "mask_in.docx"
    _build_mask_docx(src)
    rules = _write_rules(tmp_path, RULES_TEXT)
    out1 = tmp_path / "out1.docx"
    result = mask_docx_run(src, rules, out1)
    assert result["ok"] and result["rc"] == 0, result["stderr_line"]
    rows = docx_receipt_rows(result["receipt"])
    assert rows["total_redactions"] == 3
    assert rows["parts"] == [("body", 1), ("footnotes", 1), ("endnotes", 0),
                             ("header", 0), ("footer", 0), ("comments", 0)]
    assert rows["unprocessed_parts"] == 2
    assert rows["removed_comments"] == 1
    assert rows["removed_revisions"] == 0
    assert rows["emptied_properties"] == 2
    assert rows["integrity_verified"] is True
    assert rows["residue"] == "none"
    # the output text: the same symbol for the same value, the table
    # cell and the footnote ride along, the comment part is gone and
    # the author is empty
    paras = _para_text(out1)
    assert paras[0] == "連絡先は[REDACTED]1です。"
    assert paras[1] == "電話 [REDACTED]2"
    foot = _para_text(out1, "word/footnotes.xml")
    assert foot[0] == "注：[REDACTED]1の件"
    with zipfile.ZipFile(out1) as zf:
        names = zf.namelist()
        core = zf.read("docProps/core.xml").decode("utf-8")
    assert "word/comments.xml" not in names
    assert "creator" not in core and "lastModifiedBy" not in core
    # the same input again: the output is byte-identical
    out2 = tmp_path / "out2.docx"
    result2 = mask_docx_run(src, rules, out2)
    assert result2["ok"]
    assert out1.read_bytes() == out2.read_bytes()


def test_md_t02b_both_choices_keep_the_comment_and_the_author(tmp_path):
    src = tmp_path / "mask_in.docx"
    _build_mask_docx(src)
    rules = _write_rules(tmp_path, "rule 鈴木一郎:same-value\n")
    out = tmp_path / "out_keep.docx"
    result = mask_docx_run(src, rules, out, keep_properties=True,
                           keep_comments=True)
    assert result["ok"], result["stderr_line"]
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
        comments = zf.read("word/comments.xml").decode("utf-8")
        core = zf.read("docProps/core.xml").decode("utf-8")
    assert "word/comments.xml" in names
    assert "[REDACTED]1へ確認" in comments
    assert "山田太郎" in core and "山田花子" in core
    # the Lens round trip: the default output carries no office kind,
    # the kept output carries the comment and the properties
    from sieve_lens import SieveLensEngine
    engine = SieveLensEngine()
    default_out = tmp_path / "out_default.docx"
    assert mask_docx_run(src, rules, default_out)["ok"]
    for path, expect in ((default_out, {}),
                         (out, {"docx_comment": 1, "docx_property": 2})):
        obs = engine.observe(str(path))
        kinds = {k: v for k, v in obs.diagnostics.items()
                 if k.startswith("docx_")}
        assert kinds == expect, (path, kinds)


def test_md_t02c_folder_run_answers_the_totals(tmp_path):
    src = tmp_path / "mask_in.docx"
    _build_mask_docx(src)
    folder_in = tmp_path / "folder_in"
    folder_in.mkdir()
    shutil.copy(src, folder_in / "mask_in.docx")
    (folder_in / "mask_text.txt").write_text("担当は鈴木一郎です。\n",
                                             encoding="utf-8")
    rules = _write_rules(tmp_path, RULES_SUZUKI_ONLY)
    out_dir = tmp_path / "folder_out"
    result = sieve_tray.mask_folder_run(folder_in, rules, out_dir)
    assert result["ok"], result["stderr_line"]
    receipt = result["receipt"]
    assert receipt["totals"]["files"] == 2
    assert receipt["totals"]["redactions"] == 3
    assert receipt["symbols"] == [{"symbol": "[REDACTED]1",
                                   "occurrences": 3, "files": 2}]
    # the docx file's receipt block rides the folder receipt too
    docx_entry = [f for f in receipt["files"]
                  if f.get("docx")][0]
    assert docx_entry["docx"]["removed_comments"] == 1
    assert docx_entry["docx"]["unprocessed_parts"] == 2


# ---------------------------------------------------------------------------
# MD-T03: the real page
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="ja"):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)
    export = tmp_path / "export"
    export.mkdir(exist_ok=True)
    win.storage.set_setting("export_dir", str(export))
    return win


def test_md_t03_gui_docx_run_and_the_folder_run(tmp_path):
    _require_qt()
    src = tmp_path / "mask_in.docx"
    _build_mask_docx(src)
    rules = _write_rules(tmp_path, RULES_TEXT)
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("mask")
        page = win.mask_page
        # the defaults: both keep choices start off
        assert page.mask_keep_properties_cb.isChecked() is False
        assert page.mask_keep_comments_cb.isChecked() is False
        # the run button arms only with the input and the rules file
        assert page.mask_docx_run_button.isEnabled() is False
        _replace_text(QApplication.instance(), page.mask_rules_edit,
                      str(rules))
        _replace_text(QApplication.instance(), page.mask_docx_edit,
                      str(src))
        assert page.mask_docx_run_button.isEnabled() is True
        # the real click: the receipt table fills from the engine's
        # receipt
        _click(QApplication.instance(), page.mask_docx_run_button)
        assert _pump(lambda: page.mask_docx_table.rowCount() > 0)
        cells = {}
        for r in range(page.mask_docx_table.rowCount()):
            cells[page.mask_docx_table.item(r, 0).text()] = \
                page.mask_docx_table.item(r, 1).text()
        assert cells["body"] == "1"
        assert cells["footnotes"] == "1"
        assert cells["comments"] == "0"
        ja = "ja" if win.lang == "ja" else "en"
        from sieve_tray_i18n import tr
        assert cells[tr(ja, "mask_docx_item_removed_comments")] == "1"
        assert cells[tr(ja, "mask_docx_item_emptied_properties")] == "2"
        assert cells[tr(ja, "mask_docx_item_unprocessed_parts")] == "2"
        assert cells[tr(ja, "mask_docx_item_integrity")] == \
            tr(ja, "mask_docx_integrity_ok")
        assert cells[tr(ja, "mask_docx_item_residue")] == "none"
        # the output landed in the export folder and a repeat run
        # replaces it (the single-file convention)
        export = Path(win.storage.get_setting("export_dir"))
        output = export / (src.stem + "_sanitized.docx")
        assert output.is_file()
        first = output.read_bytes()
        _click(QApplication.instance(), page.mask_docx_run_button)
        assert _pump(lambda: page.mask_docx_table.rowCount() > 0)
        assert output.read_bytes() == first
        # the history page gained the docx run's row
        assert _pump(lambda: len(win.storage.load_sanitizations()) >= 1)
    finally:
        win.close()

    # the folder input: the whole-folder worker fills the folder-wide
    # tables from the engine's receipt
    folder_in = tmp_path / "folder_in"
    folder_in.mkdir()
    shutil.copy(src, folder_in / "mask_in.docx")
    (folder_in / "mask_text.txt").write_text("担当は鈴木一郎です。\n",
                                             encoding="utf-8")
    rules_only = _write_rules(tmp_path, RULES_SUZUKI_ONLY)
    win2 = _window(tmp_path, lang="ja")
    try:
        win2.show()
        win2._select_page("mask")
        page = win2.mask_page
        _replace_text(QApplication.instance(), page.mask_rules_edit,
                      str(rules_only))
        _replace_text(QApplication.instance(), page.mask_docx_edit,
                      str(folder_in))
        _click(QApplication.instance(), page.mask_docx_run_button)
        assert _pump(lambda: page.mask_folder_files_table.rowCount() == 2)
        assert page.mask_folder_symbols_table.rowCount() == 1
        assert page.mask_folder_symbols_table.item(0, 0).text() == \
            "[REDACTED]1"
        assert page.mask_folder_symbols_table.item(0, 1).text() == "3"
        assert page.mask_folder_symbols_table.item(0, 2).text() == "2"
    finally:
        win2.close()
