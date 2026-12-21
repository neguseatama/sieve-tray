#!/usr/bin/env python3
"""The Office sample pack generator (the screenshots' capture parts).

Deterministic: the same script run twice produces byte-identical files
(the Office blobs are zip archives with a fixed timestamp stamp; the
PDF is built from fixed bytes and the other files are written as fixed
UTF-8 bytes).  Running

    python3 generate.py [target]

writes the sample files into the target folder (default: this folder).
The pack is entirely fictional: the names, the addresses, the answers
and the minutes below are invented for the README screenshots and for
trying the pages out, and they never reference real people or real
documents.

The six shapes and their purpose:

1. survey.xlsx      - a workbook with a hidden sheet, a cell comment
                      and the document properties (the document
                      page's detail dialog reads them as its own kind
                      table)
2. talk.pptx        - a presentation with speaker notes, one hidden
                      slide and the document properties
3. minutes.docx     - a Word document with the sample rules' values in
                      the body, a comment, a tracked insertion and the
                      document properties (the masking page's Word run
                      reports the counts and the two keep choices)
4. rules.txt        - the Redact rules file the masking runs take
5. published.csv /
   external.csv     - the two tables the anonymize page's external
                      matching reads
6. handout.pdf      - a three-page PDF the tidy-PDF page splits
"""

import io
import sys
import zipfile
from pathlib import Path

TARGET = Path(__file__).resolve().parent

# the fixed zip stamp (every Office part carries the same one)
ZIP_STAMP = (2020, 1, 1, 0, 0, 0)
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
SS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
DC = "http://purl.org/dc/elements/1.1/"
CP = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"

# the fictional sample values the rules file and the documents share
PERSON = "山田 花子"
PHONE = "090-1234-5678"
MAIL = "hanako@example.jp"


def _zip_parts(parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts:
            info = zipfile.ZipInfo(name, date_time=ZIP_STAMP)
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return buf.getvalue()


def _types(defaults, overrides):
    lines = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<Types xmlns="%s">' % CT]
    for ext, ctype in defaults:
        lines.append('<Default Extension="%s" ContentType="%s"/>'
                     % (ext, ctype))
    for part, ctype in overrides:
        lines.append('<Override PartName="%s" ContentType="%s"/>'
                     % (part, ctype))
    lines.append("</Types>")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# survey.xlsx

_XLSX_TYPES = _types(
    [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
     ("xml", "application/xml")],
    [("/xl/workbook.xml",
      "application/vnd.openxmlformats-officedocument."
      "spreadsheetml.sheet.main+xml"),
     ("/xl/worksheets/sheet1.xml",
      "application/vnd.openxmlformats-officedocument."
      "spreadsheetml.worksheet+xml"),
     ("/xl/worksheets/sheet2.xml",
      "application/vnd.openxmlformats-officedocument."
      "spreadsheetml.worksheet+xml"),
     ("/xl/comments1.xml",
      "application/vnd.openxmlformats-officedocument."
      "spreadsheetml.comments+xml"),
     ("/docProps/core.xml",
      "application/vnd.openxmlformats-package.core-properties+xml"),
     ("/docProps/app.xml",
      "application/vnd.openxmlformats-officedocument."
      "extended-properties+xml")])

_ANSWERS = (("1", "この資料の班の名前", "ひまわり"),
            ("2", "回答の種類", "アンケート"),
            ("3", "提出のしかた", "フォルダごと"))

_CALC = (("1", "件数の合計", "42"),
         ("2", "件数の平均", "14"))


def _sheet_xml(rows, hidden_row=None):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="%s" xmlns:r="%s">' % (SS, R), "<sheetData>"]
    for num, text_a, text_b in rows:
        hidden = ' hidden="1"' if num == hidden_row else ""
        out.append('<row r="%s"%s>' % (num, hidden))
        for col, text in (("A", text_a), ("B", text_b)):
            out.append('<c r="%s%s" t="inlineStr"><is><t>%s</t></is></c>'
                       % (col, num, text))
        out.append("</row>")
    out.append("</sheetData>")
    out.append("</worksheet>")
    return "\n".join(out)


def build_survey_xlsx():
    parts = [
        ("[Content_Types].xml", _XLSX_TYPES),
        ("_rels/.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s/officeDocument" '
         'Target="xl/workbook.xml"/>'
         '<Relationship Id="rId2" Type="%s/metadata/core-properties" '
         'Target="docProps/core.xml"/>'
         '<Relationship Id="rId3" Type="%s/extended-properties" '
         'Target="docProps/app.xml"/>'
         "</Relationships>" % (PR, PR, PR, PR)),
        ("xl/workbook.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<workbook xmlns="%s" xmlns:r="%s">'
         "<bookViews><workbookView/></bookViews>"
         '<sheets><sheet name="回答" sheetId="1" r:id="rId1"/>'
         '<sheet name="計算" sheetId="2" state="hidden" r:id="rId2"/>'
         "</sheets>"
         "</workbook>" % (SS, R)),
        ("xl/_rels/workbook.xml.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s/worksheet" '
         'Target="worksheets/sheet1.xml"/>'
         '<Relationship Id="rId2" Type="%s/worksheet" '
         'Target="worksheets/sheet2.xml"/>'
         "</Relationships>" % (PR, PR, PR)),
        ("xl/worksheets/sheet1.xml", _sheet_xml(_ANSWERS)),
        ("xl/worksheets/sheet2.xml", _sheet_xml(_CALC)),
        ("xl/worksheets/_rels/sheet1.xml.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s" Target="../comments1.xml"/>'
         "</Relationships>" % (PR, PR.replace("relationships", "comments"))),
        ("xl/comments1.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<comments xmlns="%s">'
         '<commentList><comment ref="B2">'
         "<text><r><t>この列は班の名前です。測定の対象外。</t></r></text>"
         "</comment></commentList></comments>" % SS),
        ("docProps/core.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<coreProperties xmlns="%s" xmlns:dc="%s" xmlns:cp="%s">'
         "<dc:creator>%s</dc:creator>"
         "</coreProperties>" % (CP, DC, CP, PERSON)),
        ("docProps/app.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Properties xmlns="%s" xmlns:ep="http://schemas.openxmlformats.'
         'org/officeDocument/2006/extended-properties">'
         "<Application>Table Editor</Application>"
         "<ep:Company>ひまわり資料室</ep:Company>"
         "</Properties>" % CP),
    ]
    return _zip_parts(parts)


# ---------------------------------------------------------------------------
# talk.pptx

_PPTX_TYPES = _types(
    [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
     ("xml", "application/xml")],
    [("/ppt/presentation.xml",
      "application/vnd.openxmlformats-officedocument."
      "presentationml.presentation.main+xml"),
     ("/ppt/slides/slide1.xml",
      "application/vnd.openxmlformats-officedocument."
      "presentationml.slide+xml"),
     ("/ppt/slides/slide2.xml",
      "application/vnd.openxmlformats-officedocument."
      "presentationml.slide+xml"),
     ("/ppt/notesSlides/notesSlide1.xml",
      "application/vnd.openxmlformats-officedocument."
      "presentationml.notesSlide+xml"),
     ("/docProps/core.xml",
      "application/vnd.openxmlformats-package.core-properties+xml"),
     ("/docProps/app.xml",
      "application/vnd.openxmlformats-officedocument."
      "extended-properties+xml")])


def _slide_xml(title, show=True):
    hidden = "" if show else ' show="0"'
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<sld xmlns="%s" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="%s"%s><cSld><spTree><nvGrpSpPr/><grpSpPr/>'
        "<sp><nvSpPr/><spPr/><txBody>"
        "<a:p><a:r><a:t>%s</a:t></a:r></a:p>"
        "</txBody></sp></spTree></cSld></sld>"
        % (P, R, hidden, title))


def build_talk_pptx():
    slide_type = PR.replace("relationships", "slide")
    notes_type = PR.replace("relationships", "notesSlide")
    parts = [
        ("[Content_Types].xml", _PPTX_TYPES),
        ("_rels/.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s/officeDocument" '
         'Target="ppt/presentation.xml"/>'
         '<Relationship Id="rId2" Type="%s/metadata/core-properties" '
         'Target="docProps/core.xml"/>'
         '<Relationship Id="rId3" Type="%s/extended-properties" '
         'Target="docProps/app.xml"/>'
         "</Relationships>" % (PR, PR, PR, PR)),
        ("ppt/presentation.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<presentation xmlns="%s" xmlns:r="%s">'
         '<sldIdLst><sldId id="256" r:id="rId1"/>'
         '<sldId id="257" r:id="rId2"/></sldIdLst>'
         '<sldSz cx="9144000" cy="6858000"/></presentation>' % (P, R)),
        ("ppt/_rels/presentation.xml.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s" Target="slides/slide1.xml"/>'
         '<Relationship Id="rId2" Type="%s" Target="slides/slide2.xml"/>'
         "</Relationships>" % (PR, slide_type, slide_type)),
        ("ppt/slides/slide1.xml", _slide_xml("観測のはじめ（1 枚目）")),
        ("ppt/slides/slide2.xml", _slide_xml("補足資料（2 枚目）", show=False)),
        ("ppt/slides/_rels/slide1.xml.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s" '
         'Target="../notesSlides/notesSlide1.xml"/>'
         "</Relationships>" % (PR, notes_type)),
        ("ppt/notesSlides/notesSlide1.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<notes xmlns="%s" '
         'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
         "<cSld><spTree><nvGrpSpPr/><grpSpPr/>"
         "<sp><nvSpPr/><spPr/><txBody>"
         "<a:p><a:r><a:t>この枚では、測る対象を三つ挙げてから進める。</a:t>"
         "</a:r></a:p>"
         "</txBody></sp></spTree></cSld></notes>" % P),
        ("docProps/core.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<coreProperties xmlns="%s" xmlns:dc="%s" xmlns:cp="%s">'
         "<dc:creator>%s</dc:creator>"
         "<cp:lastModifiedBy>%s</cp:lastModifiedBy>"
         "</coreProperties>" % (CP, DC, CP, PERSON, PERSON)),
        ("docProps/app.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Properties xmlns="%s" xmlns:ep="http://schemas.openxmlformats.'
         'org/officeDocument/2006/extended-properties">'
         "<Application>Deck Editor</Application>"
         "<ep:Company>ひまわり資料室</ep:Company>"
         "</Properties>" % CP),
    ]
    return _zip_parts(parts)


# ---------------------------------------------------------------------------
# minutes.docx

_DOCX_TYPES = _types(
    [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
     ("xml", "application/xml")],
    [("/word/document.xml",
      "application/vnd.openxmlformats-officedocument."
      "wordprocessingml.document.main+xml"),
     ("/word/comments.xml",
      "application/vnd.openxmlformats-officedocument."
      "wordprocessingml.comments+xml"),
     ("/docProps/core.xml",
      "application/vnd.openxmlformats-package.core-properties+xml"),
     ("/docProps/app.xml",
      "application/vnd.openxmlformats-officedocument."
      "extended-properties+xml")])


def build_minutes_docx():
    comments_type = PR.replace("relationships", "comments")
    body = [
        '<w:p><w:r><w:t>打ち合わせの記録（架空のサンプル）</w:t></w:r></w:p>',
        '<w:p>'
        '<w:commentRangeStart w:id="1"/>'
        '<w:r><w:t>連絡先: %s／%s／%s</w:t></w:r>'
        '<w:commentRangeEnd w:id="1"/>'
        '<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr>'
        '<w:commentReference w:id="1"/></w:r></w:p>' % (
            PERSON, PHONE, MAIL),
        '<w:p><w:ins w:id="9" w:author="%s" w:date="2020-01-01T09:00:00Z">'
        '<w:r><w:t>次回は配布物の最終確認を行う。</w:t></w:r></w:ins></w:p>'
        % PERSON,
        '<w:p><w:r><w:t>配布前にこの記録を伏せ字にして渡す。</w:t></w:r></w:p>',
    ]
    parts = [
        ("[Content_Types].xml", _DOCX_TYPES),
        ("_rels/.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s/officeDocument" '
         'Target="word/document.xml"/>'
         '<Relationship Id="rId2" Type="%s/metadata/core-properties" '
         'Target="docProps/core.xml"/>'
         '<Relationship Id="rId3" Type="%s/extended-properties" '
         'Target="docProps/app.xml"/>'
         "</Relationships>" % (PR, PR, PR, PR)),
        ("word/document.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<w:document xmlns:w="%s"><w:body>%s'
         '<w:sectPr/></w:body></w:document>'
         % (W, "".join(body))),
        ("word/_rels/document.xml.rels",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Relationships xmlns="%s">'
         '<Relationship Id="rId1" Type="%s" Target="comments.xml"/>'
         "</Relationships>" % (PR, comments_type)),
        ("word/comments.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<w:comments xmlns:w="%s">'
         '<w:comment w:id="1" w:author="%s" w:date="2020-01-01T09:00:00Z">'
         "<w:p><w:r><w:t>電話番号の並びは配布前に必ず確認。</w:t></w:r></w:p>"
         "</w:comment></w:comments>" % (W, PERSON)),
        ("docProps/core.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<coreProperties xmlns="%s" xmlns:dc="%s" xmlns:cp="%s">'
         "<dc:creator>%s</dc:creator>"
         "<cp:lastModifiedBy>%s</cp:lastModifiedBy>"
         "</coreProperties>" % (CP, DC, CP, PERSON, PERSON)),
        ("docProps/app.xml",
         '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
         '<Properties xmlns="%s" xmlns:ep="http://schemas.openxmlformats.'
         'org/officeDocument/2006/extended-properties">'
         "<Application>Word Processor</Application>"
         "<ep:Company>ひまわり資料室</ep:Company>"
         "</Properties>" % CP),
    ]
    return _zip_parts(parts)


RULES_TEXT = """\
# ひなげし会議メモのサンプルの規則（架空の値）
rule 山田 花子:same-value
builtin phone-jp:same-value
builtin email:same-value
"""

KEY_TEXT = "sieve-tray sample key 2020-01-01\n"

PUBLISHED_CSV = """\
名前,電話番号,都道府県
山田 花子,090-1234-5678,東京都
鈴木 一郎,090-2345-6789,大阪府
高橋 京子,080-3456-7890,愛知県
渡辺 健,070-4567-8901,福岡県
"""

EXTERNAL_CSV = """\
氏名,電話番号,所在
山田 花子,090-1234-5678,東京都
鈴木 一郎,090-2345-6789,大阪府
山田 花子,090-1234-5678,埼玉県
佐々木 悟,090-1111-2222,京都府
"""


# ---------------------------------------------------------------------------
# handout.pdf - a three-page PDF built from fixed bytes (no dates)

_PDF_PAGES = ("Handout sample: the three pages of a class handout.",
              "Page 2: the group schedule and the sheets to bring.",
              "Page 3: questions travel with the receipt of the run.")


def _pdf_escape(text):
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def build_handout_pdf():
    n_pages = len(_PDF_PAGES)
    page_ids = [4 + i * 2 for i in range(n_pages)]
    objects = []  # (object id, body bytes) for the pages and streams
    for i, text in enumerate(_PDF_PAGES):
        stream = ("BT /F1 18 Tf 72 720 Td (%s) Tj ET"
                  % _pdf_escape(text)).encode("ascii")
        objects.append((page_ids[i], (
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            "/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
            % (page_ids[i] + 1)).encode("ascii")))
        objects.append((page_ids[i] + 1,
                        b"<< /Length %d >>\nstream\n%s\nendstream"
                        % (len(stream), stream)))
    objects.sort(key=lambda pair: pair[0])
    fixed = {}  # object id -> byte offset, filled as the body is written
    body = io.BytesIO()
    body.write(b"%PDF-1.4\n")
    body.write(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    kids = " ".join("%d 0 R" % pid for pid in page_ids)
    body.write(b"2 0 obj\n<< /Type /Pages /Kids [%s] /Count %d >>\nendobj\n"
               % (kids.encode("ascii"), n_pages))
    body.write(b"3 0 obj\n<< /Type /Font /Subtype /Type1 "
               b"/BaseFont /Helvetica >>\nendobj\n")
    cursor = body.tell()
    for oid, data in objects:
        fixed[oid] = cursor
        chunk = b"%d 0 obj\n%s\nendobj\n" % (oid, data)
        body.write(chunk)
        cursor += len(chunk)
    # the three fixed objects sit before the pages, offsets 0, 1, 2
    head = body.getvalue()
    fixed[1] = len(b"%PDF-1.4\n")
    fixed[2] = head.index(b"2 0 obj\n")
    fixed[3] = head.index(b"3 0 obj\n")
    xref_at = cursor
    count = max(fixed) + 1
    body.write(b"xref\n0 %d\n" % count)
    body.write(b"0000000000 65535 f \n")
    for oid in range(1, count):
        body.write(b"%010d 00000 n \n" % fixed[oid])
    body.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n"
               b"%%%%EOF\n" % (count, xref_at))
    return body.getvalue()


def main(argv):
    target = Path(argv[1]) if len(argv) > 1 else TARGET
    target.mkdir(parents=True, exist_ok=True)
    files = {
        "survey.xlsx": build_survey_xlsx(),
        "talk.pptx": build_talk_pptx(),
        "minutes.docx": build_minutes_docx(),
        "rules.txt": RULES_TEXT.encode("utf-8"),
        "key.txt": KEY_TEXT.encode("utf-8"),
        "published.csv": PUBLISHED_CSV.encode("utf-8"),
        "external.csv": EXTERNAL_CSV.encode("utf-8"),
        "handout.pdf": build_handout_pdf(),
    }
    for name, data in files.items():
        (target / name).write_bytes(data)
        print(name, len(data), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
