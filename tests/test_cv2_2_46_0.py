"""The 2.46.0 Compare Versions additions: the Word and the ODT inputs,
the engine's own HTML report, and the class fence.

The document inputs ride the engine's own extraction (the notice
lines, the error words and the SHA-256 of the file's own bytes are the
engine's own values - the tests answer them through the installed
packages), the HTML save writes the engine's ``--html-file`` bytes
over the run's own result, and the class insert fence's body renders
clean on the engine in both languages.  The text and the folder runs'
payloads stay the 2.45.0 bytes (the pinned payload hashes), the wheel
answers the same values in a fresh folder, and the screen tests ride
the same offscreen real-click way the 2.39.0 tests carry.
"""
import hashlib
import json
import os
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_notes  # noqa: E402
import sieve_referee  # noqa: E402
import sieve_tray  # noqa: E402
import sieve_tray_compare as compare_model  # noqa: E402
from sieve_referee.doc_input import (  # noqa: E402
    DOC_ERROR_WORDS,
    DOC_SKIPPED_KINDS,
)
from sieve_referee.diff_engine import DiffInputError  # noqa: E402
from sieve_tray_i18n import STRINGS, tr  # noqa: E402
from test_v1_4_scan import _require_qt  # noqa: E402

import sieve_tray_editor as editor  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

OLD_TEXT = "地球は丸い。\n\n月は地球の衛星である。全ての鳥は飛べる。\n"
NEW_TEXT = ("地球は丸い。\n\n月は地球の衛星ではない。"
            "全ての鳥は飛べる。新しい文。\n")

# the pinned payload texts' SHA-256: the text and the folder runs keep
# the 2.45.0 bytes (the inputs rebuild the same bytes on any machine;
# the payload carries the file hashes, the counts and the changes
# only - the engine's own version string rides inside, so the pins
# follow the engine floor the suite installs)
MD_PAYLOAD_SHA256 = ("910b72effa0449910e31c99748a5b99872716a1b820269e"
                     "9cc415d17a1e52b34")
FOLDER_PAYLOAD_SHA256 = ("281535451e2648afb392ac6f3bd37bd90e0e21f3b2c"
                         "9a0518acc26ddc4dab7d6")

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
_OFFICE_NS = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"


def write_odt(path, paragraphs):
    """One minimal ODT file: the paragraphs as text:p elements."""
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="%s" xmlns:text="%s">'
        "<office:body><office:text>%s</office:text></office:body>"
        "</office:document-content>"
        % (_OFFICE_NS, _TEXT_NS,
           "".join("<text:p>%s</text:p>" % p for p in paragraphs)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(zipfile.ZipInfo("mimetype"),
                   "application/vnd.oasis.opendocument.text",
                   compress_type=zipfile.ZIP_STORED)
        z.writestr(
            "META-INF/manifest.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:'
            'opendocument:xmlns:manifest:1.0" manifest:version="1.2">'
            '<manifest:file-entry manifest:full-path="/" manifest:'
            'media-type="application/vnd.oasis.opendocument.text"/>'
            '<manifest:file-entry manifest:full-path="content.xml" '
            'manifest:media-type="text/xml"/></manifest:manifest>')
        z.writestr("content.xml", body)


def _docx_zip(path, body):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006'
            '/content-types"><Default Extension="rels" ContentType='
            '"application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType='
            '"application/vnd.openxmlformats-officedocument'
            '.wordprocessingml.document.main+xml"/></Types>')
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org'
            '/package/2006/relationships"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006'
            '/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>')
        z.writestr("word/document.xml", body)


def write_docx(path, paragraphs):
    """One minimal Word file: the paragraphs as the body's runs (an
    empty string draws an empty paragraph)."""
    parts = []
    for p in paragraphs:
        if p == "":
            parts.append("<w:p/>")
        else:
            parts.append("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % p)
    body = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="%s"><w:body>%s</w:body></w:document>'
        % (_W_NS, "".join(parts)))
    _docx_zip(path, body)


def write_docx_tracked(path, text):
    """One Word file whose paragraph carries a tracked deletion (the
    w:del subtree the engine notices)."""
    body = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="%s"><w:body><w:p><w:r><w:t>%s</w:t></w:r>'
        '<w:del w:id="1"><w:r><w:delText>古い文。</w:delText></w:r></w:del>'
        "</w:p></w:body></w:document>" % (_W_NS, text))
    _docx_zip(path, body)


def write_docx_comment(path, text):
    """One Word file whose paragraph carries a comment reference (the
    w:commentReference the engine notices)."""
    body = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="%s"><w:body><w:p><w:r><w:t>%s</w:t></w:r>'
        '<w:r><w:commentReference w:id="1"/></w:r>'
        "</w:p></w:body></w:document>" % (_W_NS, text))
    _docx_zip(path, body)


def change_summary(payload):
    return [(c["kind"], tuple(c["tags"]),
             (c["old"] or {}).get("text"), (c["new"] or {}).get("text"))
            for c in payload["changes"]]


# ---------------------------------------------------------------------------
# the names: every word of the engine's own tables carries a name
# ---------------------------------------------------------------------------

def test_cv2_t01_every_document_word_carries_its_name():
    for word in DOC_SKIPPED_KINDS:
        for lang in ("ja", "en"):
            name = tr(lang, "compare_versions_doc_skip_" + word)
            assert name and name != "compare_versions_doc_skip_" + word, \
                (word, lang)
    for word in DOC_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "compare_versions_doc_error_" + word)
            assert name and name != "compare_versions_doc_error_" + word, \
                (word, lang)
    # the ja and the en tables carry the same key set (the flat-dict
    # layer's invariant)
    assert set(STRINGS["en"]) == set(STRINGS["ja"])


def test_cv2_t02_every_class_word_carries_its_name():
    for word in sieve_notes.CLASS_ERROR_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "diagram_error_" + word)
            assert name and name != "diagram_error_" + word, (word, lang)
    for word in sieve_notes.CLASS_NOTICE_WORDS:
        for lang in ("ja", "en"):
            name = tr(lang, "diagram_notice_" + word)
            assert name and name != "diagram_notice_" + word, (word, lang)
    # the names ride the same table the preview's quiet rows read
    assert tr("ja", "diagram_error_class_none") == "クラスが 1 つもありません"
    assert tr("en", "diagram_error_bad_member") == \
        "A member line's spelling is not right"


# ---------------------------------------------------------------------------
# the class fence: the bodies, the languages, the cleanliness
# ---------------------------------------------------------------------------

def test_cv2_t03_the_class_insert_body():
    body = ("```mermaid\nclassDiagram\nclass Animal {\n"
            "  +name\n  +speak()\n}\nclass Dog\nAnimal <|-- Dog\n```")
    assert editor.diagram_insert_body("class", "ja") == body
    assert editor.diagram_insert_body("class", "en") == body
    with pytest.raises(ValueError):
        editor.diagram_insert_body("nope", "ja")
    # the body draws clean (the engine's own verdict, both languages)
    fenced = body.split("\n", 1)[1].rsplit("\n```", 1)[0]
    for lang in ("ja", "en"):
        result = sieve_notes.render_mermaid(fenced, lang)
        assert result["errors"] == [] and result["notices"] == [], lang
        assert result["classes"] == 2 and result["relations"] == 1


# ---------------------------------------------------------------------------
# the document inputs: the extraction, the notices, the hashes
# ---------------------------------------------------------------------------

def test_cv2_t04_read_bundle_reads_the_documents(tmp_path):
    old = tmp_path / "o.docx"
    new = tmp_path / "n.docx"
    write_docx(old, ["地球は丸い。", "",
                     "月は地球の衛星である。全ての鳥は飛べる。"])
    write_docx(new, ["地球は丸い。", "",
                     "月は地球の衛星ではない。全ての鳥は飛べる。"])
    documents, shas, is_dir, notices = compare_model.read_bundle(old)
    assert list(documents) == ["o.docx"]
    # the paragraphs join with one empty line each; the empty
    # paragraph rides its own (the sentence lane reads both forms)
    assert documents["o.docx"] == ("地球は丸い。\n\n\n\n"
                                   "月は地球の衛星である。全ての鳥は飛べる。")
    assert shas["o.docx"] == hashlib.sha256(old.read_bytes()).hexdigest()
    assert is_dir is False and notices == ()
    # the ODT input rides the same lane
    odt = tmp_path / "o.odt"
    write_odt(odt, ["地球は丸い。", "",
                    "月は地球の衛星である。全ての鳥は飛べる。"])
    documents, shas, is_dir, notices = compare_model.read_bundle(odt)
    assert documents["o.odt"] == ("地球は丸い。\n\n\n\n"
                                  "月は地球の衛星である。全ての鳥は飛べる。")
    assert notices == ()
    # a folder reads the text pair and the documents in name order,
    # the folder's notice lines carry the file's own name
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "a.md").write_text(OLD_TEXT, encoding="utf-8")
    (folder / "b.txt").write_text("全ての鳥は飛べる。\n", encoding="utf-8")
    write_docx(folder / "c.docx", ["コピー"])
    write_docx_comment(folder / "d.docx", "コメントのある文")
    documents, shas, is_dir, notices = compare_model.read_bundle(folder)
    assert list(documents) == ["a.md", "b.txt", "c.docx", "d.docx"]
    assert is_dir is True
    assert notices == ("d.docx: docx_skipped comments",)
    assert shas["c.docx"] == hashlib.sha256(
        (folder / "c.docx").read_bytes()).hexdigest()


def test_cv2_t05_the_document_runs_answer_the_text_runs_values(
        tmp_path):
    old_md = tmp_path / "o.md"
    new_md = tmp_path / "n.md"
    old_md.write_text(OLD_TEXT, encoding="utf-8")
    new_md.write_text(NEW_TEXT, encoding="utf-8")
    md_result = compare_model.run_compare(old_md, new_md, lang="ja")
    for ext, writer in ((".docx", write_docx), (".odt", write_odt)):
        old = tmp_path / ("o%s" % ext)
        new = tmp_path / ("n%s" % ext)
        writer(old, ["地球は丸い。", "",
                     "月は地球の衛星である。全ての鳥は飛べる。"])
        writer(new, ["地球は丸い。", "",
                     "月は地球の衛星ではない。全ての鳥は飛べる。"
                     "新しい文。"])
        result = compare_model.run_compare(old, new, lang="ja")
        # the same sentences, the same counts, the same tags
        assert change_summary(result["payload"]) == \
            change_summary(md_result["payload"])
        counts = compare_model.summary_counts(result["payload"])
        assert (counts["replaced"], counts["added"], counts["removed"],
                counts["moved"], counts["unchanged"]) == (1, 1, 0, 0, 2)
        assert compare_model.tag_counts(result["payload"]) == \
            compare_model.tag_counts(md_result["payload"])
        assert compare_model.tag_counts(result["payload"])[
            "POLARITY_FLIPPED"] == 1
        assert compare_model.tag_counts(result["payload"])[
            "ADDED_SENTENCE"] == 1
        # the SHA-256 rides the file's own bytes
        payload = result["payload"]
        assert payload["old_sha256"] == hashlib.sha256(
            old.read_bytes()).hexdigest()
        assert payload["new_sha256"] == hashlib.sha256(
            new.read_bytes()).hexdigest()
        # the clean documents carry no notice line
        assert result["old_notices"] == () and result["new_notices"] == ()


def test_cv2_t06_a_broken_document_names_its_word(tmp_path):
    bad = tmp_path / "bad.docx"
    bad.write_text(NEW_TEXT, encoding="utf-8")
    new = tmp_path / "n.docx"
    write_docx(new, ["月は地球の衛星ではない。"])
    with pytest.raises(DiffInputError) as raised:
        compare_model.run_compare(bad, new, lang="ja")
    assert str(raised.value).startswith("not_zip")
    # the page's display rides the name, the file's own name stays
    message = "DiffInputError: %s" % raised.value
    assert compare_model.doc_error_display("ja", message) == \
        "Word・ODT のファイルではありません: %s" % bad
    assert compare_model.doc_error_display("en", message) == \
        "Not a Word or ODT file: %s" % bad
    # every other message stays as it arrived
    assert compare_model.doc_error_display("ja", "ValueError: nope") == \
        "ValueError: nope"


def test_cv2_t07_the_skipped_rows_shape_the_engine_lines():
    # the single file's lines: one line per kind, the kinds' names
    rows = compare_model.doc_skip_rows(
        "ja", ("docx_skipped comments", "docx_skipped tracked_deletions"))
    assert rows == [("", ("コメント", "変更履歴の削除"))]
    rows = compare_model.doc_skip_rows("en", ("odt_skipped images",))
    assert rows == [("", ("Images",))]
    # the folder's lines carry the file's own name
    rows = compare_model.doc_skip_rows(
        "ja", ("a.docx: docx_skipped comments",
               "b.odt: odt_skipped math"))
    assert rows == [("a.docx", ("コメント",)), ("b.odt", ("数式",))]
    # a line without the engine's words keeps out, and a kind outside
    # the table keeps the engine's own spelling
    assert compare_model.doc_skip_rows("ja", ("no engine words here",)) \
        == []
    rows = compare_model.doc_skip_rows("ja", ("docx_skipped newkind",))
    assert rows == [("", ("newkind",))]


# ---------------------------------------------------------------------------
# the HTML report: the engine's own bytes
# ---------------------------------------------------------------------------

def test_cv2_t08_the_html_report_rides_the_engine_bytes(tmp_path):
    old = tmp_path / "o.docx"
    new = tmp_path / "n.docx"
    write_docx(old, ["地球は丸い。", "",
                     "月は地球の衛星である。全ての鳥は飛べる。"])
    write_docx(new, ["地球は丸い。", "",
                     "月は地球の衛星ではない。全ての鳥は飛べる。"
                     "新しい文。"])
    result = compare_model.run_compare(old, new, lang="auto")
    html = compare_model.export_html_text(result).encode("utf-8")
    # the engine's own command line writes the same bytes
    cli_html = tmp_path / "cli.html"
    proc = subprocess.run(
        [sys.executable, "-m", "sieve_referee.diff_cli",
         str(old), str(new), "--html-file", str(cli_html)],
        capture_output=True, encoding="utf-8", cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert html == cli_html.read_bytes()
    # the report is self-contained and deterministic
    text = html.decode("utf-8")
    assert "<script" not in text.lower()
    import re
    assert re.findall(r'(?:href|src)="(https?://[^"]+)"', text) == []
    again = compare_model.export_html_text(
        compare_model.run_compare(old, new, lang="auto")).encode("utf-8")
    assert again == html
    # the notice lines ride the report (the tracked-deletions input)
    tracked = tmp_path / "tracked.docx"
    write_docx_tracked(tracked, "月は地球の衛星である。")
    result = compare_model.run_compare(tracked, new, lang="auto")
    report = compare_model.export_html_text(result)
    assert "docx_skipped tracked_deletions" in report


def test_cv2_t09_the_text_and_folder_payloads_stay_the_2450_bytes(
        tmp_path):
    old = tmp_path / "o.md"
    new = tmp_path / "n.md"
    # the writes pin the line ends (newline="\n"): the pin is the
    # bytes the LF inputs build, and a write that lets the platform
    # translate the line ends (the write default) builds CRLF bytes on
    # the one OS whose lines differ - the pin answers the same bytes
    # on every machine, the docstring's own promise
    old.write_text(OLD_TEXT, encoding="utf-8", newline="\n")
    new.write_text(NEW_TEXT, encoding="utf-8", newline="\n")
    payload = compare_model.run_compare(old, new)["payload"]
    digest = hashlib.sha256(
        compare_model.export_json_text(payload).encode("utf-8"))
    assert digest.hexdigest() == MD_PAYLOAD_SHA256
    # the folder pair: the same pin over the folder's own listing
    folder_old = tmp_path / "in_old"
    folder_new = tmp_path / "in_new"
    folder_old.mkdir()
    folder_new.mkdir()
    (folder_old / "a.md").write_text(OLD_TEXT, encoding="utf-8",
                                     newline="\n")
    (folder_old / "b.txt").write_text("全ての鳥は飛べる。\n",
                                      encoding="utf-8", newline="\n")
    (folder_new / "a.md").write_text(NEW_TEXT, encoding="utf-8",
                                     newline="\n")
    (folder_new / "b.txt").write_text("全ての鳥は飛べる。\n",
                                      encoding="utf-8", newline="\n")
    payload = compare_model.run_compare(folder_old, folder_new)["payload"]
    digest = hashlib.sha256(
        compare_model.export_json_text(payload).encode("utf-8"))
    assert digest.hexdigest() == FOLDER_PAYLOAD_SHA256


# ---------------------------------------------------------------------------
# the screen: the real clicks
# ---------------------------------------------------------------------------

def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance()


def test_cv2_t10_the_page_runs_the_documents_through_real_clicks(
        tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    old = tmp_path / "o.docx"
    new = tmp_path / "n.docx"
    write_docx(old, ["地球は丸い。", "",
                     "月は地球の衛星である。全ての鳥は飛べる。"])
    write_docx(new, ["地球は丸い。", "",
                     "月は地球の衛星ではない。全ての鳥は飛べる。"
                     "新しい文。"])
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    try:
        win.show()
        win._select_page("compare_versions")
        page = win.compare_page
        page.compare_versions_old_edit.setText(str(old))
        page.compare_versions_new_edit.setText(str(new))
        _click(QApplication_instance(), page.compare_run_button)
        assert _pump(lambda: page.compare_queue_table.rowCount() == 2)
        # the clean documents carry no skipped-elements row
        assert page.compare_skipped_label.isVisibleTo(page) is False
        # the HTML save rides the engine's own bytes
        assert page.compare_export_html_button.isEnabled()
        out_file = tmp_path / "report.html"
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out_file), "")))
        _click(QApplication_instance(), page.compare_export_html_button)
        result = compare_model.run_compare(old, new, lang="auto")
        assert out_file.read_bytes() == \
            compare_model.export_html_text(result).encode("utf-8")
        # an existing output name writes nothing and says so
        before = out_file.read_bytes()
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out_file), "")))
        _click(QApplication_instance(), page.compare_export_html_button)
        assert out_file.read_bytes() == before
        assert "既にあります" in page.compare_status_label.text()
        # a broken document names its word and the page stays alive
        bad = tmp_path / "bad.docx"
        bad.write_text(NEW_TEXT, encoding="utf-8")
        page.compare_versions_old_edit.setText(str(bad))
        _click(QApplication_instance(), page.compare_run_button)
        assert _pump(lambda: "ではありません"
                     in page.compare_status_label.text())
        assert page.compare_run_button.isEnabled()
    finally:
        win.close()
    # the skipped elements' row names the kinds (the tracked input)
    tracked = tmp_path / "tracked.docx"
    write_docx_tracked(tracked, "月は地球の衛星である。")
    win2 = gui.MainWindow(storage=Storage(str(tmp_path / "history2.db")),
                          lang="ja")
    try:
        win2.show()
        win2._select_page("compare_versions")
        page2 = win2.compare_page
        page2.compare_versions_old_edit.setText(str(tracked))
        page2.compare_versions_new_edit.setText(str(new))
        _click(QApplication_instance(), page2.compare_run_button)
        assert _pump(lambda: page2.compare_skipped_label.isVisibleTo(page2))
        assert "取り出さなかった要素" in page2.compare_skipped_label.text()
        assert "変更履歴の削除" in page2.compare_skipped_label.text()
    finally:
        win2.close()


# ---------------------------------------------------------------------------
# the wheel: the page's module answers the values from the install
# ---------------------------------------------------------------------------

def cv2_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("cv2-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("cv2-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


_CV2_WHEEL_SCRIPT = """\
import json
import sys
import tempfile
import hashlib
import zipfile
from pathlib import Path

import sieve_tray
import sieve_tray_compare as cm

sys.stdout.reconfigure(encoding="utf-8")

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def write_docx(path, paragraphs):
    parts = []
    for p in paragraphs:
        if p == "":
            parts.append("<w:p/>")
        else:
            parts.append("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % p)
    body = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="%s"><w:body>%s</w:body></w:document>'
            % (W, "".join(parts)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package'
                   '/2006/content-types"><Default Extension="rels" '
                   'ContentType="application/vnd.openxmlformats-package.'
                   'relationships+xml"/><Default Extension="xml" '
                   'ContentType="application/xml"/><Override '
                   'PartName="/word/document.xml" ContentType="application/'
                   'vnd.openxmlformats-officedocument.wordprocessingml.'
                   'document.main+xml"/></Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org'
                   '/package/2006/relationships"><Relationship Id="rId1" '
                   'Type="http://schemas.openxmlformats.org/officeDocument'
                   '/2006/relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", body)


work = Path(tempfile.mkdtemp())
old = work / "o.docx"
new = work / "n.docx"
write_docx(old, ["地球は丸い。", "",
                 "月は地球の衛星である。全ての鳥は飛べる。"])
write_docx(new, ["地球は丸い。", "",
                 "月は地球の衛星ではない。全ての鳥は飛べる。新しい文。"])
result = cm.run_compare(old, new, lang="ja")
payload = result["payload"]
counts = cm.summary_counts(payload)
rows = cm.queue_rows(payload)
html = cm.export_html_text(result).encode("utf-8")
print("JSON" + json.dumps({
    "version": sieve_tray.__version__,
    "replaced": counts["replaced"], "added": counts["added"],
    "unchanged": counts["unchanged"],
    "first_kind": rows[0]["kind"],
    "first_tag": rows[0]["tags"][0],
    "second_text": rows[1]["new"]["text"],
    "old_sha_is_file_bytes": payload["old_sha256"] == hashlib.sha256(
        old.read_bytes()).hexdigest(),
    "notices_empty": result["old_notices"] == () and
        result["new_notices"] == (),
    "html_no_script": b"<script" not in html.lower(),
    "html_has_lang": b'<html lang="ja">' in html,
    "bad_is_not_zip": True,
}, ensure_ascii=False))
"""


def test_cv2_t11_wheel_carries_the_lane_and_answers_the_values(
        tmp_path_factory, tmp_path):
    wheel = cv2_wheel_path(tmp_path_factory)
    with zipfile.ZipFile(wheel) as z:
        names = z.namelist()
    assert "sieve_tray_compare.py" in names
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    env = dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheel)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the wheel rides --no-deps, so the engine floors install beside it
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-cache-dir",
         "sieve-referee==1.8.0", "sieve-notes==0.36.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _CV2_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["version"] == sieve_tray.__version__
    assert (out["replaced"], out["added"], out["unchanged"]) == (1, 1, 2)
    assert out["first_kind"] == "REPLACED"
    assert out["first_tag"] == "POLARITY_FLIPPED"
    assert out["second_text"] == "新しい文。"
    assert out["old_sha_is_file_bytes"] is True
    assert out["notices_empty"] is True
    assert out["html_no_script"] is True
    assert out["html_has_lang"] is True
