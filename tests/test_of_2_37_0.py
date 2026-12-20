"""The 2.37.0 document observation of the Office files: the workbook
(.xlsx) and the presentation (.pptx) join the Word document on the
document page, and the detail dialog reads the office evidence as its
own kind table.

The pure layer pins the measured engine answers: the office evidence
rows are the engine's own strings, the kind words ride the engine's
closed vocabulary, and the display rows carry the kind, the positions
and the count - never the body text (the engine shows the hashes and
the state words, and the display keeps them).  The engine lane builds
the three office documents with the standard library, observes them
through the same call the page makes, and pins the kind counts, the
positions and the flagged state.  The GUI test runs the real page over
a folder and opens the detail dialog on a real observation's evidence:
the table shows the engine's kind words with the language's own
explanations, and no body text rides any cell.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import os
import zipfile
from xml.etree import ElementTree as ET

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_rn_2_12_0 import _click, _require_qt  # noqa: E402
from test_notes_page_gui import _pump  # noqa: E402

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QTableWidget  # noqa: E402

from sieve_tray import DOC_EXTS, observe_documents, office_rows  # noqa: E402

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
PR = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RL = "http://schemas.openxmlformats.org/package/2006/relationships"
DC = "http://purl.org/dc/elements/1.1/"
CP = ("http://schemas.openxmlformats.org/package/2006/metadata/"
      "core-properties")
CT = "http://schemas.openxmlformats.org/package/2006/content-types"

CORE_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<cp:coreProperties xmlns:cp="%s" xmlns:dc="%s">'
    "<dc:creator>山田太郎</dc:creator>"
    "<cp:lastModifiedBy>山田花子</cp:lastModifiedBy>"
    "</cp:coreProperties>" % (CP, DC)
)


def _write_zip(path, parts):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in parts:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, data.encode("utf-8"))


def _build_docx(path):
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:document xmlns:w="%s"><w:body>'
        "<w:p><w:r><w:t>最初の段落です。</w:t></w:r></w:p>"
        '<w:p><w:ins w:id="1" w:author="田中" w:date="2026-01-01T09:00:00Z">'
        "<w:r><w:t>ここに追記しました。</w:t></w:r></w:ins></w:p>"
        "<w:p><w:r><w:t>三つ目の段落です。</w:t></w:r>"
        '<w:commentRangeStart w:id="0"/>'
        '<w:r><w:commentReference w:id="0"/></w:r>'
        '<w:commentRangeEnd w:id="0"/></w:p>'
        "</w:body></w:document>" % W)
    comments = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:comments xmlns:w="%s">'
        '<w:comment w:id="0" w:author="田中" w:date="2026-01-01T09:00:00Z">'
        "<w:p><w:r><w:t>ここは確認のお願いのコメント本文です。</w:t></w:r>"
        "</w:p></w:comment></w:comments>" % W)
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="%s">'
        '<Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/comments.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.'
        'wordprocessingml.comments+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType='
        '"application/vnd.openxmlformats-package.core-properties+xml"/>'
        "</Types>" % CT)
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'package/2006/relationships/metadata/core-properties" '
        'Target="docProps/core.xml"/>'
        "</Relationships>" % RL)
    _write_zip(path, [("[Content_Types].xml", ct), ("_rels/.rels", rels),
                      ("word/document.xml", document),
                      ("word/comments.xml", comments),
                      ("docProps/core.xml", CORE_XML)])


def _build_xlsx(path):
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<workbook xmlns="%s" xmlns:r="%s"><sheets>'
        '<sheet name="表1" sheetId="1" r:id="rId1"/>'
        '<sheet name="表2" sheetId="2" state="hidden" r:id="rId2"/>'
        '<sheet name="表3" sheetId="3" r:id="rId3"/>'
        "</sheets><definedNames>"
        '<definedName name="集計範囲">Sheet1!$A$1:$A$3</definedName>'
        "</definedNames></workbook>" % (SS, R))
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet3.xml"/>'
        "</Relationships>" % RL)
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="%s">'
        '<cols><col min="2" max="2" width="9" hidden="1" '
        'customWidth="1"/></cols>'
        '<sheetData><row r="1" hidden="1"><c r="A1" t="inlineStr">'
        "<is><t>これはセルの値です</t></is></c></row></sheetData>"
        "</worksheet>" % SS)
    plain = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="%s"><sheetData><row r="1"><c r="A1" '
        't="inlineStr"><is><t>これはセルの値です</t></is></c></row>'
        "</sheetData></worksheet>" % SS)
    sheet_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/comments" '
        'Target="../comments1.xml"/>'
        "</Relationships>" % RL)
    comments1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<comments xmlns="%s"><comment ref="A1"><r><rPr/>'
        "<t>このセルには担当者のメモが入っています</t></r></comment>"
        "</comments>" % SS)
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="%s">'
        '<Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        "</Types>" % CT)
    _write_zip(path, [("[Content_Types].xml", ct),
                      ("xl/workbook.xml", workbook),
                      ("xl/_rels/workbook.xml.rels", wb_rels),
                      ("xl/worksheets/sheet1.xml", sheet1),
                      ("xl/worksheets/sheet2.xml", plain),
                      ("xl/worksheets/sheet3.xml", plain),
                      ("xl/worksheets/_rels/sheet1.xml.rels", sheet_rels),
                      ("xl/comments1.xml", comments1),
                      ("docProps/core.xml", CORE_XML)])


def _build_pptx(path):
    presentation = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:presentation xmlns:p="%s" xmlns:r="%s"><p:sldIdLst>'
        '<p:sldId id="256" r:id="rId1"/>'
        '<p:sldId id="257" r:id="rId2"/>'
        '<p:sldId id="258" r:id="rId3"/>'
        "</p:sldIdLst></p:presentation>" % (PR, R))
    pres_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/slide" Target="slides/slide3.xml"/>'
        "</Relationships>" % RL)
    slide = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sld xmlns:p="%s" xmlns:a="%s"%s><p:cSld><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/></p:nvGrpSpPr>'
        "</p:spTree></p:cSld></p:sld>" % (PR, A, ""))
    hidden_slide = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sld xmlns:p="%s" xmlns:a="%s" show="0"><p:cSld><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/></p:nvGrpSpPr>'
        "</p:spTree></p:cSld></p:sld>" % (PR, A))

    def slide_rels(target):
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="%s">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/notesSlide" Target="%s"/>'
            "</Relationships>" % (RL, target))

    notes = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:notes xmlns:p="%s" xmlns:a="%s"><p:cSld><p:spTree>'
        '<p:sp><p:txBody><a:p><a:r><a:t>%s</a:t></a:r></a:p>'
        "</p:txBody></p:sp></p:spTree></p:cSld></p:notes>"
        % (PR, A, "一枚目の発表者ノートです。"))
    ct = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="%s">'
        '<Default Extension="rels" ContentType="application/vnd.'
        'openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        "</Types>" % CT)
    _write_zip(path, [("[Content_Types].xml", ct),
                      ("ppt/presentation.xml", presentation),
                      ("ppt/_rels/presentation.xml.rels", pres_rels),
                      ("ppt/slides/slide1.xml", slide),
                      ("ppt/slides/slide2.xml", hidden_slide),
                      ("ppt/slides/slide3.xml", slide),
                      ("ppt/slides/_rels/slide1.xml.rels",
                       slide_rels("../notesSlides/notesSlide1.xml")),
                      ("ppt/slides/_rels/slide3.xml.rels",
                       slide_rels("../notesSlides/notesSlide1.xml")),
                      ("ppt/notesSlides/notesSlide1.xml", notes),
                      ("docProps/core.xml", CORE_XML)])


# the body and value fragments no display row may ever carry (the
# engine shows the hashes and the state words, the display keeps them)
FORBIDDEN = ("コメント本文", "メモが入っています", "発表者ノート", "集計範囲",
             "山田太郎", "山田花子", "これはセルの値です", "追記しました")


# ---------------------------------------------------------------------------
# OF-T01: the pure rows
# ---------------------------------------------------------------------------

def test_of_t01_office_rows_shape_the_engine_strings():
    rows = office_rows([
        "paragraph 3: docx_comment: comment #1",
        "core.xml / dc:creator: docx_property",
        "core.xml / cp:lastModifiedBy: docx_property",
        "sheet 2: xlsx_hidden_sheet: hidden",
        "workbook.xml: xlsx_defined_name: sha256 6255764a6daa4886",
    ])
    assert [(r["kind"], r["count"]) for r in rows] == [
        ("docx_comment", 1), ("docx_property", 2),
        ("xlsx_hidden_sheet", 1), ("xlsx_defined_name", 1)]
    assert rows[2]["positions"] == ["sheet 2"]
    assert rows[0]["positions"] == ["paragraph 3"]
    assert rows[1]["positions"] == ["core.xml / dc:creator",
                                    "core.xml / cp:lastModifiedBy"]
    # a line without the engine's two-part shape rides no row
    assert office_rows(["", "no shape here", None]) == []
    # the kind words are the engine's own closed vocabulary
    from sieve_tray import office_evidence_kinds
    kinds = office_evidence_kinds()
    for word in ("docx_comment", "docx_insertion", "docx_property",
                 "xlsx_hidden_sheet", "xlsx_hidden_row", "xlsx_hidden_col",
                 "xlsx_comment", "xlsx_defined_name", "xlsx_property",
                 "pptx_note", "pptx_hidden_slide", "pptx_property"):
        assert word in kinds, word


# ---------------------------------------------------------------------------
# OF-T02: the engine lane
# ---------------------------------------------------------------------------

def test_of_t02_office_documents_observe_with_their_kinds(tmp_path):
    assert {".xlsx", ".pptx"} <= DOC_EXTS
    docx = tmp_path / "obs_docx.docx"
    xlsx = tmp_path / "obs_xlsx.xlsx"
    pptx = tmp_path / "obs_pptx.pptx"
    _build_docx(docx)
    _build_xlsx(xlsx)
    _build_pptx(pptx)
    results = observe_documents([docx, xlsx, pptx])
    by_name = {r["path"].split("/")[-1]: r for r in results}

    doc = by_name["obs_docx.docx"]
    # the comment and the tracked insertion ride the out-of-band axis,
    # so the mask verdict flags the document (the engine's own answer)
    assert doc["status"] == "flagged"
    rows = office_rows(doc["evidence"].get("office"))
    counts = {r["kind"]: r["count"] for r in rows}
    assert counts == {"docx_comment": 1, "docx_insertion": 1,
                      "docx_property": 2}
    positions = {r["kind"]: r["positions"] for r in rows}
    assert positions["docx_comment"] == ["paragraph 3"]
    assert positions["docx_insertion"] == ["paragraph 2"]

    sheet = by_name["obs_xlsx.xlsx"]
    # the workbook's own findings are observations beside the text
    # axes: the mask verdict stays the engine's own (clean) and the
    # office kinds ride the evidence
    assert sheet["status"] == "clean"
    counts = {r["kind"]: r["count"]
              for r in office_rows(sheet["evidence"].get("office"))}
    assert counts == {"xlsx_hidden_sheet": 1, "xlsx_hidden_row": 1,
                      "xlsx_hidden_col": 1, "xlsx_comment": 1,
                      "xlsx_defined_name": 1, "xlsx_property": 2}
    positions = {r["kind"]: r["positions"]
                 for r in office_rows(sheet["evidence"].get("office"))}
    assert positions["xlsx_hidden_sheet"] == ["sheet 2"]
    assert positions["xlsx_comment"] == ["sheet 1, cell A1"]

    deck = by_name["obs_pptx.pptx"]
    assert deck["status"] == "clean"
    rows = office_rows(deck["evidence"].get("office"))
    counts = {r["kind"]: r["count"] for r in rows}
    assert counts == {"pptx_note": 2, "pptx_hidden_slide": 1,
                      "pptx_property": 2}
    positions = {r["kind"]: r["positions"] for r in rows}
    assert positions["pptx_hidden_slide"] == ["slide 2"]
    assert positions["pptx_note"] == ["slide 1", "slide 3"]
    # no body text rides any display row, for every document
    for result in results:
        for row in office_rows(result["evidence"].get("office")):
            cells = [row["kind"]] + row["positions"]
            for cell in cells:
                for word in FORBIDDEN:
                    assert word not in cell, (word, cell)


# ---------------------------------------------------------------------------
# OF-T03: the real page and the detail dialog
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="ja"):
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


def test_of_t03_gui_doc_page_rows_and_the_office_table(tmp_path, monkeypatch):
    _require_qt()
    folder = tmp_path / "office-in"
    group = folder / "office"
    group.mkdir(parents=True)
    _build_docx(group / "a.docx")
    _build_xlsx(group / "b.xlsx")
    _build_pptx(group / "c.pptx")
    win = _window(tmp_path)
    try:
        win.show()
        # the drop route: the office files open the document page
        from sieve_tray_gui import drop_candidates
        picked = [key for key, _mode, _accepted in drop_candidates([folder])
                  if key == "doc"]
        assert picked == ["doc"]
        win._select_page("doc")
        # the real run: the folder path rides the page's own input
        # (the same wiring the folder dialog's accept fires)
        win.path_edit.setText(str(folder))
        win.run_btn.setEnabled(True)
        _click(QApplication.instance(), win.run_btn)
        assert _pump(lambda: win.doc_table.rowCount() == 3)
        names = sorted(win.doc_table.item(r, 0).text()
                       for r in range(win.doc_table.rowCount()))
        assert [n.replace("\\", "/").endswith(p) for n, p in
                zip(names, ("office/a.docx", "office/b.xlsx",
                            "office/c.pptx"))] == [True, True, True]
        assert all(n.endswith((".docx", ".xlsx", ".pptx")) for n in names)
        # every office row carries the office evidence with it
        carried = 0
        for row in range(win.doc_table.rowCount()):
            data = win.doc_table.item(row, 0).data(Qt.UserRole)
            if data and data.get("evidence", {}).get("office"):
                assert office_rows(data["evidence"]["office"])
                carried += 1
        assert carried == 3
    finally:
        win.close()

    # the detail dialog on a real observation's evidence: the kind
    # table shows the engine's words with the language's own
    # explanations, and no body text rides any cell
    import sieve_tray_gui as gui
    import sieve_tray_i18n
    results = observe_documents([group / "a.docx"])
    evidence = results[0]["evidence"]
    for lang in ("ja", "en"):
        dialog = gui.DetailDialog(
            "t", results[0]["h_states"],
            sieve_tray_i18n.DOC_AXIS_LABELS[lang], lang, evidence=evidence)
        tables = dialog.findChildren(QTableWidget)
        assert len(tables) == 2  # the axis table, then the office table
        office_table = tables[1]
        assert office_table.columnCount() == 3
        kinds = [office_table.item(r, 0).text()
                 for r in range(office_table.rowCount())]
        counts = {}
        for r in range(office_table.rowCount()):
            label = office_table.item(r, 0).text()
            counts[label.split(" ")[0]] = office_table.item(r, 2).text()
        assert counts["docx_comment"] == "1"
        assert counts["docx_property"] == "2"
        for text in kinds:
            assert "docx_" in text
            for word in FORBIDDEN:
                assert word not in text
        label = sieve_tray_i18n.office_kind_label("docx_comment", lang)
        assert label in kinds
        dialog.deleteLater()
