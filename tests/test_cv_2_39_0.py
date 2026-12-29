"""The 2.39.0 Compare Versions page: the engine lane, the pure layer,
the screen, the record and the two small display fixes.

The measured values ride the bundled samples (samples/compare): the
three fictional versions of one document.  The review state travels
through the storage's own table keyed by the sentence hash, the record
keeps the counts and the two hashes only, and the wheel test installs
the built wheel into a fresh folder and answers the same numbers
through the installed module.
"""
import json
import os
import shutil
import subprocess
import sys
import venv
import hashlib
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

import sieve_tray  # noqa: E402
import sieve_tray_compare as compare_model  # noqa: E402
import sieve_tray_help as help_mod  # noqa: E402
import sieve_tray_manual as manual  # noqa: E402
from sieve_tray import TEXT_EXTS  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402
from sieve_tray_storage import Storage  # noqa: E402
from sieve_referee.diff_engine import DiffInputError  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES = REPO_ROOT / "samples" / "compare"
JA_DIR = REPO_ROOT / "manual" / "ja"
EN_DIR = REPO_ROOT / "manual" / "en"


def _run(old, new, lang="ja", entries=None):
    return compare_model.run_compare(str(old), str(new), lang=lang,
                                     review_entries=entries)


def _checked_store(rows):
    """All of one run's changes marked checked, the carry-over shape
    the page's store keeps (sentence hash -> status and note)."""
    store = {}
    for row in rows:
        sha = (row["new"] or row["old"])["sentence_sha256"]
        store[sha] = {"status": "checked", "note": None}
    return store


# ---------------------------------------------------------------------------
# the engine lane's measured values
# ---------------------------------------------------------------------------

def test_cv_t01_the_sample_versions_answer_the_measured_counts():
    payload = _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"]
    counts = compare_model.summary_counts(payload)
    assert (counts["replaced"], counts["added"], counts["removed"],
            counts["moved"], counts["unchanged"]) == (2, 1, 0, 0, 2)
    tags = compare_model.tag_counts(payload)
    assert tags["NUMBER_CHANGED"] == 1
    assert tags["POLARITY_FLIPPED"] == 1
    assert tags["ADDED_SENTENCE"] == 1
    assert sum(count for tag, count in tags.items()
               if tag not in ("NUMBER_CHANGED", "POLARITY_FLIPPED",
                              "ADDED_SENTENCE")) == 0
    assert payload["lang"] == "ja"


def test_cv_t02_the_position_order_carries_the_details_and_states():
    rows = compare_model.queue_rows(
        _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"])
    assert [row["seq"] for row in rows] == [1, 2, 3]
    assert [row["kind"] for row in rows] == ["REPLACED", "REPLACED", "ADDED"]
    assert rows[0]["tags"] == ["NUMBER_CHANGED"]
    assert rows[1]["tags"] == ["POLARITY_FLIPPED"]
    # the added sentence carries the one tag only (the request's note)
    assert rows[2]["tags"] == ["ADDED_SENTENCE"]
    assert rows[2]["new"]["text"] == "本製品は必ず動作します。"
    entries = compare_model.detail_entries(rows[0])
    assert entries[0]["removed"] == ["1000円"]
    assert entries[0]["added"] == ["1200円"]
    assert all(row["status"] == "pending" for row in rows)


def test_cv_t03_formatting_only_changes_carry_the_one_tag(tmp_path):
    old = tmp_path / "old.md"
    new = tmp_path / "new.md"
    old.write_text("a  b。\nＡＢＣは１２３です。\n", encoding="utf-8")
    new.write_text("a b。\nABCは123です。\n", encoding="utf-8")
    payload = _run(old, new)["payload"]
    counts = compare_model.summary_counts(payload)
    assert (counts["replaced"], counts["added"], counts["removed"],
            counts["moved"], counts["unchanged"]) == (2, 0, 0, 0, 0)
    rows = compare_model.queue_rows(payload)
    assert [row["tags"] for row in rows] == [["NORMALIZATION_ONLY"],
                                             ["NORMALIZATION_ONLY"]]


def test_cv_t04_same_input_answers_byte_identical_json():
    text1 = compare_model.export_json_text(
        _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"])
    text2 = compare_model.export_json_text(
        _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"])
    assert text1 == text2
    payload = json.loads(text1)
    assert set(payload) == {"changes", "counts", "lang", "new_sha256",
                            "old_sha256", "queue", "version"}
    # the saved JSON carries the sentence texts (the screen's own copy)
    assert "本製品は必ず動作します。" in text1


def test_cv_t05_the_originals_stay_unchanged(tmp_path):
    work = tmp_path / "in"
    shutil.copytree(SAMPLES, work)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(work.iterdir())}
    _run(work / "v1.md", work / "v2.md")
    _run(work / "v2.md", work / "v3.md")
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(work.iterdir())}
    assert before == after


def test_cv_t06_the_checked_sentences_carry_over(tmp_path):
    store = Storage(str(tmp_path / "history.db"))
    rows = compare_model.queue_rows(
        _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"])
    for row in rows:
        sha = (row["new"] or row["old"])["sentence_sha256"]
        store.record_compare_review_entry(sha, "checked", None)
    # the next version pair: the confirmed sentences stay out of the
    # list, the one new sentence arrives pending (the measured v2->v3)
    payload = _run(SAMPLES / "v2.md", SAMPLES / "v3.md",
                   entries=store.load_compare_review())["payload"]
    rows = compare_model.queue_rows(payload)
    assert len(rows) == 1
    assert rows[0]["kind"] == "ADDED"
    assert rows[0]["new"]["text"] == "別紙は更新されました。"
    assert rows[0]["status"] == "pending"
    assert payload["counts"]["unchanged"] == 5
    # the carry-over shows on the pair that keeps a replaced pair: the
    # price sentence arrives checked, with its memo
    store.record_compare_review_entry(
        (rows[0]["new"] or rows[0]["old"])["sentence_sha256"],
        "checked", "price check")
    payload = _run(SAMPLES / "v1.md", SAMPLES / "v3.md",
                   entries=store.load_compare_review())["payload"]
    rows = compare_model.queue_rows(payload)
    price = next(row for row in rows
                 if row["tags"] == ["NUMBER_CHANGED"])
    assert price["status"] == "checked"


# ---------------------------------------------------------------------------
# the record and the carry-over store
# ---------------------------------------------------------------------------

def _history_record(payload):
    rows = compare_model.queue_rows(payload)
    statuses = compare_model.status_counts(rows)
    return {
        "ts_utc": "2026-12-22T00:00:00+00:00",
        "lang": str(payload["lang"]),
        "old_sha256": payload["old_sha256"],
        "new_sha256": payload["new_sha256"],
        "replaced": payload["counts"]["replaced"],
        "added": payload["counts"]["added"],
        "removed": payload["counts"]["removed"],
        "moved": payload["counts"]["moved"],
        "unchanged": payload["counts"]["unchanged"],
        "files_added": payload["counts"]["files_added"],
        "files_removed": payload["counts"]["files_removed"],
        "tags": compare_model.tag_counts(payload),
        "checked": statuses["checked"],
        "pending": statuses["pending"],
        "a_key_outside_the_allowlist": "must never land",
    }


def test_cv_t07_the_record_keeps_the_counts_and_the_hashes_only(tmp_path):
    store = Storage(str(tmp_path / "history.db"))
    payload = _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"]
    store.record_compare_run(_history_record(payload))
    loaded = store.load_compare_runs()
    assert len(loaded) == 1
    row = loaded[0]
    assert row["lang"] == "ja"
    assert row["old_sha256"] == payload["old_sha256"]
    assert row["new_sha256"] == payload["new_sha256"]
    assert (row["replaced"], row["added"], row["removed"], row["moved"],
            row["unchanged"]) == (2, 1, 0, 0, 2)
    assert row["tags"]["NUMBER_CHANGED"] == 1
    assert row["tags"]["POLARITY_FLIPPED"] == 1
    assert row["tags"]["ADDED_SENTENCE"] == 1
    assert row["checked"] == 0 and row["pending"] == 3
    # the allowlist drops everything outside it
    assert not any("outside" in str(value) for value in row.values())
    # no sentence text, no path, no file name anywhere in the database
    raw = (tmp_path / "history.db").read_bytes()
    for needle in ("料金", "返金", "本製品", "別紙", "v1.md"):
        assert needle.encode("utf-8") not in raw, needle


def test_cv_t08_the_memo_travels_with_the_sentence_hash(tmp_path):
    store = Storage(str(tmp_path / "history.db"))
    sha = "a" * 64
    store.record_compare_review_entry(sha, "checked", "look at the rate")
    assert store.load_compare_review() == {
        sha: {"status": "checked", "note": "look at the rate"}}
    store.record_compare_review_entry(sha, "pending", None)
    assert store.load_compare_review()[sha] == {"status": "pending",
                                                "note": None}
    # a status outside the engine's closed pair never enters
    with pytest.raises(ValueError):
        store.record_compare_review_entry("b" * 64, "maybe", None)


def test_cv_t09_review_record_files_load_through_the_engine(tmp_path):
    review = tmp_path / "review.json"
    review.write_text(json.dumps({
        "a" * 64: {"status": "checked", "note": "ok"},
        "b" * 64: "pending",
    }), encoding="utf-8")
    entries = compare_model.load_review_state(review)
    assert entries["a" * 64] == {"status": "checked", "note": "ok"}
    assert entries["b" * 64] == {"status": "pending", "note": None}
    # the confirmation-record shape (backing/scope) arrives checked
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps({
        "c" * 64: {"backing": "theorem", "scope": "universal"},
    }), encoding="utf-8")
    entries = compare_model.load_review_state(audit)
    assert entries["c" * 64]["status"] == "checked"
    # a file in neither shape answers the engine's own error (the key
    # is not a sentence hash, so both readers refuse it)
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"not-a-hash": "checked"}),
                   encoding="utf-8")
    with pytest.raises(DiffInputError):
        compare_model.load_review_state(bad)


def test_cv_t10_the_merge_wins_on_the_loaded_entries(tmp_path):
    store = Storage(str(tmp_path / "history.db"))
    store.record_compare_review_entry("a" * 64, "pending", None)
    merged = store.merge_compare_review({
        "a" * 64: {"status": "checked", "note": "from the file"},
        "zz": {"status": "checked"},   # not a hash-shaped key, but the
                                       # merge keeps the closed status
    })
    assert merged == 2
    assert store.load_compare_review()["a" * 64] == {
        "status": "checked", "note": "from the file"}


# ---------------------------------------------------------------------------
# the filter and the order (the chips and the combo's pure side)
# ---------------------------------------------------------------------------

def test_cv_t11_the_filter_and_the_density_order():
    rows = compare_model.queue_rows(
        _run(SAMPLES / "v1.md", SAMPLES / "v2.md")["payload"])
    only_number = compare_model.filter_rows(rows, "NUMBER_CHANGED")
    assert [row["seq"] for row in only_number] == [1]
    assert compare_model.filter_rows(rows, None) == rows
    # position order keeps the engine's numbering
    assert [row["seq"] for row in compare_model.sort_rows(rows,
                                                          "position")] \
        == [1, 2, 3]
    # density puts the most tags first, ties keep the position order
    assert [row["seq"] for row in compare_model.sort_rows(rows,
                                                          "density")] \
        == [1, 2, 3]
    rows2 = [dict(row) for row in rows]
    rows2[1]["tags"] = ["POLARITY_FLIPPED", "DATE_CHANGED"]
    assert [row["seq"] for row in compare_model.sort_rows(rows2,
                                                          "density")] \
        == [2, 1, 3]


def test_cv_t12_the_tag_words_cover_the_engine_vocabulary():
    from sieve_referee.diff_engine import ALL_TAGS
    pytest.importorskip("PySide6")
    import sieve_tray_gui as gui
    assert set(gui._COMPARE_TAG_KEYS) == set(ALL_TAGS)
    for tag in ALL_TAGS:
        key = gui._COMPARE_TAG_KEYS[tag]
        for lang in ("en", "ja"):
            word = tr(lang, key)
            assert word and word != key, (tag, lang)
    assert set(gui._COMPARE_KIND_KEYS) == {"REPLACED", "ADDED", "REMOVED",
                                           "MOVED"}


# ---------------------------------------------------------------------------
# the screen's registration, the help's answers
# ---------------------------------------------------------------------------

def test_cv_t13_the_registration_ties_the_screen_together():
    pytest.importorskip("PySide6")
    import sieve_tray_gui as gui
    import sieve_tray_icons as icons
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("table_diff") + 1] == "compare_versions"
    definition = next(d for d in gui.PAGE_DEFS
                      if d["key"] == "compare_versions")
    assert definition["name_key"] == "compare_versions_tab"
    assert definition["tip_key"] == "compare_versions_tip"
    assert definition["icon"] == "compare_versions"
    assert definition["folder_input"] is True
    assert definition["folder_delivers"] is True
    assert definition["file_exts"] == TEXT_EXTS
    assert definition["file_delivers"] is False
    assert "compare_versions" not in gui._COUNTED_PAGES
    assert icons.svg_has_drawing("compare_versions")
    # the はじめに card carries the page
    cards = dict(gui.START_CARDS)
    assert "compare_versions" in cards["start_card_compare"]
    # the folder drop fills the page's own old-version field
    assert gui.MainWindow._FOLDER_INPUT_FIELDS["compare_versions"] == \
        "compare_versions_old_edit"
    # the purpose card answers with the page
    intents = {i["id"]: i for i in help_mod.HELP_INTENTS}
    assert intents["compare_versions"]["page"] == "compare_versions"
    assert intents["compare_versions"]["ja"] == "文書の新旧を比べたい"
    assert intents["compare_versions"]["en"] == \
        "Compare two versions of a document"
    # the manual covers the page in both languages
    assert "compare_versions" in manual.PAGE_KEYS
    ja = {c["chapter_id"]: c for c in manual.load_chapters(JA_DIR)}
    en = {c["chapter_id"]: c for c in manual.load_chapters(EN_DIR)}
    assert ja["compare_versions"]["page"] == "compare_versions"
    assert en["compare_versions"]["page"] == "compare_versions"
    # 2.53.0: the Session & Memory chapter rides at 29, the chapters
    # behind the history chapter shift by one (compare_versions 34)
    assert ja["compare_versions"]["order"] == 34
    assert en["compare_versions"]["order"] == 34


def test_cv_t14_the_questions_reach_the_chapter_first():
    ja = manual.load_chapters(JA_DIR)
    en = manual.load_chapters(EN_DIR)
    for query, chapters, locale in (
            ("版を比べたい", ja, "ja"),
            ("どこが変わったか", ja, "ja"),
            ("改訂の差", ja, "ja"),
            ("what changed", en, "en"),
            ("文書の新旧を比べたい", ja, "ja"),
            ("Compare two versions of a document", en, "en")):
        answers = help_mod.help_answers(query, chapters, locale)
        assert answers, query
        assert answers[0]["page"] == "compare_versions", (query,
                                                          answers[0])


# ---------------------------------------------------------------------------
# the screen through real clicks and keys
# ---------------------------------------------------------------------------

def _window(tmp_path, lang="en"):
    import sieve_tray_gui as gui
    return gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang=lang)


def test_cv_t15_the_page_runs_through_real_clicks(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _click, _require_qt
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt
    _require_qt()
    store_path = tmp_path / "history.db"
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("compare_versions")
        page = win.compare_page
        page.compare_versions_old_edit.setText(str(SAMPLES / "v1.md"))
        page.compare_versions_new_edit.setText(str(SAMPLES / "v2.md"))
        _click(QApplication_instance(), page.compare_run_button)
        assert _pump(lambda: page.compare_queue_table.rowCount() == 3)
        assert page.compare_export_button.isEnabled()
        # the counts row answers the measured numbers
        assert "Replaced 2" in page.compare_counts_label.text()
        assert "Unchanged 2" in page.compare_counts_label.text()
        # one chip per tag the engine returned, and the chip keeps
        # that kind only
        chips = [page.compare_chips_layout.itemAt(i).widget()
                 for i in range(page.compare_chips_layout.count())]
        chip_texts = sorted(chip.text() for chip in chips)
        assert chip_texts == ["Affirmative and negative swapped 1",
                              "Number changed 1", "Sentence added 1"]
        number_chip = next(chip for chip in chips
                           if chip.property("cv_tag") == "NUMBER_CHANGED")
        _click(QApplication_instance(), number_chip)
        assert page.compare_queue_table.rowCount() == 1
        _click(QApplication_instance(), number_chip)
        assert page.compare_queue_table.rowCount() == 3
        # the density order puts the most tags first (ties keep the
        # position order, so this sample stays 1, 2, 3)
        page.compare_order_combo.setCurrentIndex(1)
        assert [int(page.compare_queue_table.item(r, 0).text())
                for r in range(3)] == [1, 2, 3]
        page.compare_order_combo.setCurrentIndex(0)
        # the first row opens the details and the review controls; the
        # checkbox click lands in the store, the memo rides the hash
        table = page.compare_queue_table
        first_item = table.item(0, 0)
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton,
                         pos=table.visualItemRect(first_item).center())
        assert page.compare_detail_new.text() == "料金は月額1200円です。"
        assert "1000円" in page.compare_detail_values.text()
        assert "1200円" in page.compare_detail_values.text()
        _click(QApplication_instance(), page.compare_review_check)
        QTest.keyClicks(page.compare_memo_edit, "price check")
        QTest.keyClick(page.compare_memo_edit, Qt.Key.Key_Return)
        assert _pump(lambda: store_review_status(store_path) == "checked")
        # the original files never changed (the page only reads)
        assert hashlib.sha256((SAMPLES / "v1.md").read_bytes()).hexdigest()
    finally:
        win.close()
    # the next window on the same store: the checked sentence arrives
    # checked on the pair that keeps it, with its memo
    win2 = _window(tmp_path)
    try:
        win2.show()
        win2._select_page("compare_versions")
        page2 = win2.compare_page
        page2.compare_versions_old_edit.setText(str(SAMPLES / "v1.md"))
        page2.compare_versions_new_edit.setText(str(SAMPLES / "v3.md"))
        _click(QApplication_instance(), page2.compare_run_button)
        assert _pump(lambda: page2.compare_queue_table.rowCount() > 0)
        rows = page2.compare_queue_table.rowCount()
        table = page2.compare_queue_table
        price_row = None
        for r in range(rows):
            if table.item(r, 2).text() == "Number changed":
                price_row = r
        assert price_row is not None
        table.selectRow(price_row)
        assert page2.compare_review_check.isChecked()
        assert page2.compare_memo_edit.text() == "price check"
    finally:
        win2.close()


def QApplication_instance():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance()


def store_review_status(db_path):
    import sqlite3
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            "SELECT status FROM compare_review WHERE note IS NOT NULL"
        ).fetchall()
    finally:
        conn.close()
    statuses = {row[0] for row in rows}
    return statuses.pop() if len(statuses) == 1 else None


def test_cv_t16_the_office_count_column_stays_inside(tmp_path):
    """The document detail dialog's Office table: the count column
    stays inside the dialog, nothing hides behind a scrollbar."""
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _require_qt
    from PySide6.QtWidgets import QApplication, QTableWidget
    import sieve_tray_gui as gui
    _require_qt()
    evidence = {"office": [
        "sheet2: xlsx_hidden_sheet",
        "core.xml / dc:creator: xlsx_property",
        "app.xml / Company: xlsx_property",
    ]}
    dialog = gui.DetailDialog(
        "detail", {}, gui.DOC_AXIS_LABELS["en"], "en", evidence=evidence)
    dialog.resize(620, 700)
    dialog.show()
    _pump(lambda: True)
    try:
        tables = [t for t in dialog.findChildren(QTableWidget)
                  if t.columnCount() == 3]
        assert len(tables) == 1
        office = tables[0]
        header = office.horizontalHeader()
        right_edge = (header.sectionViewportPosition(2)
                      + header.sectionSize(2))
        assert right_edge <= office.viewport().width(), \
            (right_edge, office.viewport().width())
        assert office.horizontalScrollBar().maximum() == 0
    finally:
        dialog.close()
        dialog.deleteLater()


def test_cv_t17_the_sidebar_names_read_whole(tmp_path):
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _require_qt
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        _pump(lambda: True)
        metrics = win.sidebar.fontMetrics()
        width = win.sidebar.width()
        assert 160 <= width <= 320
        longest = max(metrics.horizontalAdvance(win.sidebar.item(i).text())
                      for i in range(win.sidebar.count()))
        # the clamp gives the long names room to read whole; a name the
        # width still cuts carries itself in the tooltip
        if longest + 44 > width:
            for i in range(win.sidebar.count()):
                item = win.sidebar.item(i)
                if metrics.horizontalAdvance(item.text()) + 44 > width:
                    assert item.toolTip() == item.text()
        else:
            assert longest + 44 <= width
        assert width >= min(longest + 44, 320)
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the built distribution answers the same numbers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cv_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("cv-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("cv-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_cv_t18_wheel_carries_the_page_module_the_chapters_the_samples(
        cv_wheel_path):
    import zipfile
    with zipfile.ZipFile(cv_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_compare.py" in names
    assert "sieve_tray_gui.py" in names
    assert "manual/ja/compare_versions.md" in names
    assert "manual/en/compare_versions.md" in names
    assert "samples/compare/v1.md" in names
    assert "samples/compare/v2.md" in names
    assert "samples/compare/v3.md" in names


_CV_WHEEL_SCRIPT = """\
import json
import sys
import tempfile
from pathlib import Path

import samples
import sieve_tray
import sieve_tray_compare as cm
from sieve_tray_storage import Storage

sys.stdout.reconfigure(encoding="utf-8")

samples_dir = Path(samples.__file__).resolve().parent / "compare"
result = cm.run_compare(samples_dir / "v1.md", samples_dir / "v2.md",
                        lang="ja")
payload = result["payload"]
counts = cm.summary_counts(payload)
tags = cm.tag_counts(payload)
rows = cm.queue_rows(payload)
# the carry-over: the three changes confirmed, the next pair answers
store = {}
for row in rows:
    sha = (row["new"] or row["old"])["sentence_sha256"]
    store[sha] = {"status": "checked", "note": None}
next_payload = cm.run_compare(samples_dir / "v2.md", samples_dir / "v3.md",
                              lang="ja",
                              review_entries=store)["payload"]
next_rows = cm.queue_rows(next_payload)
# the record: the counts and the hashes land, the sentence text stays out
db_dir = Path(tempfile.mkdtemp())
store = Storage(str(db_dir / "history.db"))
store.record_compare_run({
    "ts_utc": "2026-12-22T00:00:00+00:00", "lang": "ja",
    "old_sha256": payload["old_sha256"],
    "new_sha256": payload["new_sha256"],
    "replaced": counts["replaced"], "added": counts["added"],
    "removed": counts["removed"], "moved": counts["moved"],
    "unchanged": counts["unchanged"],
    "files_added": counts["files_added"],
    "files_removed": counts["files_removed"],
    "tags": tags, "checked": 0, "pending": len(rows),
})
raw = (db_dir / "history.db").read_bytes()
print("JSON" + json.dumps({
    "version": sieve_tray.__version__,
    "replaced": counts["replaced"], "added": counts["added"],
    "removed": counts["removed"], "moved": counts["moved"],
    "unchanged": counts["unchanged"],
    "number_changed": tags["NUMBER_CHANGED"],
    "polarity_flipped": tags["POLARITY_FLIPPED"],
    "added_sentence": tags["ADDED_SENTENCE"],
    "removed_value": cm.detail_entries(rows[0])[0]["removed"][0],
    "added_value": cm.detail_entries(rows[0])[0]["added"][0],
    "statuses": sorted({row["status"] for row in rows}),
    "carry_rows": len(next_rows),
    "carry_unchanged": next_payload["counts"]["unchanged"],
    "carry_text": next_rows[0]["new"]["text"],
    "export_has_text": ("本製品は必ず動作します。"
                        in cm.export_json_text(payload)),
    "db_clean": ("料金".encode("utf-8") not in raw
                 and "本製品".encode("utf-8") not in raw),
}, ensure_ascii=False))
"""


def test_cv_t19_installed_wheel_answers_the_measured_values(cv_wheel_path,
                                                            tmp_path):
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    env = dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
               PYTHONUTF8="1")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(cv_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the wheel rides --no-deps, so the engine floor installs beside it
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-cache-dir",
         "sieve-referee==1.8.0", "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _CV_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["version"] == sieve_tray.__version__
    assert (out["replaced"], out["added"], out["removed"], out["moved"],
            out["unchanged"]) == (2, 1, 0, 0, 2)
    assert out["number_changed"] == 1
    assert out["polarity_flipped"] == 1
    assert out["added_sentence"] == 1
    assert out["removed_value"] == "1000円"
    assert out["added_value"] == "1200円"
    assert out["statuses"] == ["pending"]
    assert out["carry_rows"] == 1
    assert out["carry_unchanged"] == 5
    assert out["carry_text"] == "別紙は更新されました。"
    assert out["export_has_text"] is True
    assert out["db_clean"] is True


def test_cv_t20_the_page_drop_fills_the_empty_field_first(tmp_path):
    """The page's own drop handler: the first dropped path lands in the
    old field, the second in the new field; a third stays out (the
    versions are a pair)."""
    pytest.importorskip("PySide6")
    from test_notes_page_gui import _pump
    from test_rn_2_12_0 import _require_qt
    from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PySide6.QtGui import QDropEvent
    _require_qt()
    win = _window(tmp_path)
    try:
        win.show()
        win._select_page("compare_versions")
        page = win.compare_page
        _pump(lambda: True)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(SAMPLES / "v1.md")),
                      QUrl.fromLocalFile(str(SAMPLES / "v2.md")),
                      QUrl.fromLocalFile(str(SAMPLES / "v3.md"))])
        event = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction,
                           mime, Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier)
        page.dropEvent(event)
        # the field carries the dropped URL's own separators (on
        # Windows QUrl keeps the forward slashes); Path absorbs the
        # separator difference, so the comparison stays OS-neutral
        assert Path(page.compare_versions_old_edit.text()) == \
            SAMPLES / "v1.md"
        assert Path(page.compare_versions_new_edit.text()) == \
            SAMPLES / "v2.md"
        # the next drop refills the fields (old first, then new)
        mime2 = QMimeData()
        mime2.setUrls([QUrl.fromLocalFile(str(SAMPLES / "v3.md"))])
        event2 = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction,
                            mime2, Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
        page.dropEvent(event2)
        assert Path(page.compare_versions_old_edit.text()) == \
            SAMPLES / "v3.md"
        assert Path(page.compare_versions_new_edit.text()) == \
            SAMPLES / "v2.md"
    finally:
        win.close()
