"""The 2.37.0 external-table matching: the crowd page's matching section
runs the vendored Crowd engine's link observation next to the final
check, with the settings riding the page's own config editor.

The pure layer pins the display rows on the measured findings: the two
tables' row counts, the matched columns (the pair text stays the
engine's own COLUMN and PUBLIC=EXTERNAL forms), the 0 / 1 / 2-or-more
counts, the per-mille share and the leave-one-out rows.  The engine
lane measures the real answers on the tables the section reads: the
four-row example answers 1 / 1 / 2 with the share 250 and one
single-match row per column, the same input answers the same findings
again, the header-only external table answers the public table's row
count in the zero bucket with the rest at 0 (the engine's own answer,
displayed as it is), and a column mismatch surfaces the engine's own
one-line refusal.  The GUI test clicks the real page: the run arms
with both tables picked, the findings fill the table, and the refusal
lands in the one-line label.

Every file this module reads or writes carries the explicit UTF-8
encoding, so the Windows runs read the same bytes.
"""
import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _require_qt  # noqa: E402

from PySide6.QtWidgets import QApplication  # noqa: E402

import sieve_tray  # noqa: E402
from sieve_tray import crowd_link_findings, crowd_link_rows  # noqa: E402

PUBLIC_CSV = (
    "age,zip,sex,diagnosis\n"
    "20-24,15100**,F,cold\n"
    "20-24,15100**,F,flu\n"
    "30-34,16000**,M,none\n"
    "40-44,17000**,F,none\n")
EXTERNAL_CSV = (
    "name,age,zip,sex\n"
    "A,21,1510011,F\n"
    "B,22,1510012,F\n"
    "C,31,1600001,M\n"
    "D,70,9999999,M\n")
EMPTY_CSV = "name,age,zip,sex\n"

CONFIG_JSON = json.dumps({
    "k": 5,
    "l": 2,
    "columns": {
        "age": {"role": "qi", "type": "numeric", "widths": [5, 10, 20]},
        "zip": {"role": "qi", "type": "prefix", "length": 4},
        "sex": {"role": "qi", "type": "exact"},
        "diagnosis": {"role": "sensitive"},
    },
}, ensure_ascii=False)


def _write_tables(tmp_path):
    public = tmp_path / "public.csv"
    external = tmp_path / "external.csv"
    public.write_text(PUBLIC_CSV, encoding="utf-8")
    external.write_text(EXTERNAL_CSV, encoding="utf-8")
    return public, external


# ---------------------------------------------------------------------------
# MT-T01: the pure rows
# ---------------------------------------------------------------------------

def test_mt_t01_the_display_rows_read_the_findings():
    findings = {
        "public_records": 4,
        "external_records": 4,
        "on": [{"table": "age", "external": "age"},
               {"table": "zip", "external": "zip"},
               {"table": "sex", "external": "sex"}],
        "matches": {"zero": 1, "one": 1, "two_or_more": 2},
        "one_match_permille": 250,
        "leave_one_out": [{"without": "age", "single_match": 1},
                          {"without": "zip", "single_match": 1},
                          {"without": "sex", "single_match": 1}],
    }
    rows = crowd_link_rows(findings)
    assert rows == [
        ("crowd_match_public_rows", 4),
        ("crowd_match_external_rows", 4),
        ("crowd_match_on", "age, zip, sex"),
        ("crowd_match_zero", 1),
        ("crowd_match_one", 1),
        ("crowd_match_two", 2),
        ("crowd_match_share", 250),
        ("crowd_match_loo", ""),
        ("age", 1), ("zip", 1), ("sex", 1)]
    # the pair text: the same name stands alone, a mapped name rides
    # the engine's own PUBLIC=EXTERNAL form
    assert crowd_link_rows({})[2][1] == ""
    from sieve_tray import crowd_link_pair_text
    assert crowd_link_pair_text({"table": "age", "external": "age"}) == "age"
    assert crowd_link_pair_text({"table": "age",
                                 "external": "years"}) == "age=years"


# ---------------------------------------------------------------------------
# MT-T02: the engine lane
# ---------------------------------------------------------------------------

def test_mt_t02_link_answers_and_the_repeat(tmp_path):
    public, external = _write_tables(tmp_path)
    result = crowd_link_findings(public, external,
                                 ["age", "zip", "sex"], CONFIG_JSON)
    assert result.get("error") is None
    f = result["findings"]
    assert f["matches"] == {"zero": 1, "one": 1, "two_or_more": 2}
    assert f["one_match_permille"] == 250
    assert f["public_records"] == 4 and f["external_records"] == 4
    assert {e["without"]: e["single_match"]
            for e in f["leave_one_out"]} == {"age": 1, "zip": 1, "sex": 1}
    # the same input again: the same findings (the engine's own
    # deterministic answer)
    again = crowd_link_findings(public, external,
                                ["age", "zip", "sex"], CONFIG_JSON)
    assert again["findings"] == f


def test_mt_t02b_empty_external_and_the_refusal(tmp_path):
    public, external = _write_tables(tmp_path)
    empty = tmp_path / "empty.csv"
    empty.write_text(EMPTY_CSV, encoding="utf-8")
    # the header-only external table: the engine's own answer - the
    # zero bucket carries the public table's rows, the rest stay 0 -
    # and Tray displays it as it is, no Tray-side special case
    result = crowd_link_findings(public, empty,
                                 ["age", "zip", "sex"], CONFIG_JSON)
    assert result.get("error") is None
    f = result["findings"]
    assert f["matches"] == {"zero": 4, "one": 0, "two_or_more": 0}
    assert f["one_match_permille"] == 0
    assert f["external_records"] == 0
    assert all(e["single_match"] == 0 for e in f["leave_one_out"])
    # a column the configuration does not declare: the engine's own
    # one-line refusal comes back unchanged
    bad = crowd_link_findings(public, external,
                              ["diagnosis"], CONFIG_JSON)
    assert bad.get("findings") is None
    assert bad["error"]
    assert "\n" not in bad["error"].strip()


# ---------------------------------------------------------------------------
# MT-T03: the real page
# ---------------------------------------------------------------------------

def test_mt_t03_gui_matching_run_and_the_refusal_line(tmp_path):
    _require_qt()
    public, external = _write_tables(tmp_path)
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(
        storage=Storage(str(tmp_path / "history.db")), lang="ja")
    try:
        win.show()
        win._select_page("crowd")
        # the config editor carries the settings the matching section
        # shares with the anonymization flow
        win.crowd_config_edit.setPlainText(CONFIG_JSON)
        # the two picks (the same state the file dialogs' accept sets)
        win.mask_page  # the pages are built with the window
        win._crowd_match_public = public
        win._crowd_match_external = external
        win.crowd_match_public_path.setText(str(public))
        win.crowd_match_external_path.setText(str(external))
        win._sync_crowd_match_ready()
        assert win.crowd_match_btn.isEnabled() is True
        # the match columns ride one line each
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        win.crowd_match_on_edit.setPlainText("age\nzip\nsex")
        _click(QApplication.instance(), win.crowd_match_btn)
        assert _pump(lambda: win.crowd_match_table.rowCount() > 0)
        cells = {}
        for r in range(win.crowd_match_table.rowCount()):
            cells[win.crowd_match_table.item(r, 0).text()] = \
                win.crowd_match_table.item(r, 1).text()
        assert cells["公開する表の行数"] == "4"
        assert cells["外部の表の行数"] == "4"
        assert cells["突き合わせの列"] == "age, zip, sex"
        assert cells["外部の 0 行に一致する行"] == "1"
        assert cells["外部の 1 行にだけ一致する行"] == "1"
        assert cells["外部の 2 行以上に一致する行"] == "2"
        assert cells["1 件一致の割合（千分率）"] == "250"
        assert cells["age"] == "1" and cells["zip"] == "1" \
            and cells["sex"] == "1"
        # no cell value ever rides the table: the diagnosis column's
        # words stay out
        rendered = "\n".join(
            win.crowd_match_table.item(r, c).text()
            for r in range(win.crowd_match_table.rowCount())
            for c in range(2))
        for word in ("cold", "flu", "diagnosis", "1510011", "山田"):
            assert word not in rendered, word
        # the engine's one-line refusal lands in the label as-is
        win.crowd_match_on_edit.setPlainText("diagnosis")
        _click(QApplication.instance(), win.crowd_match_btn)
        assert _pump(lambda: win.crowd_match_result_label.text() != "")
        assert "\n" not in win.crowd_match_result_label.text()
        assert win.crowd_match_table.rowCount() == 0
    finally:
        win.close()
