"""The 2.50.0 calendar tab and the tasks tab's due month: the
request's design values, the byte-consistency and the vocabulary.

The tests ride the installed engine's own values (the published 0.41.0
wheel, measured): the day-count table reads the engine's own ``days``
(the design two rows with the overlay, the one row without), the save
hands the engine's own ``output_text`` over unchanged in the four
formats, the month box's default is the vault's newest dated month -
never the clock's today, and the frozen clock answers the same - the
date rule the month scan applies is cross-checked against the engine's
own ``calendar_month`` counts on the same vaults (the engine is the
oracle), the plain tasks run stays byte-identical to the 2.49.0
screen's own answer (the pinned rows, measured on the published
2.49.0 wheel against the same engine), the due month grows the five
due rows and the 期限 column, the due words read 期限が月内 and
読めなかった期限 with no 期限切れ anywhere, the calendar's five error
words carry their names in both languages (the 2.49.0 watch's table,
asserted here word for word), and the wheel answers the same values in
a fresh folder against the pinned engine 0.41.0.  No test reads a
clock (the one that proves the default does not, freezes it first).
"""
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
import sieve_tray  # noqa: E402
import sieve_tray_calendar as calendar_model  # noqa: E402
import sieve_tray_notes  # noqa: E402
import sieve_tray_i18n  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# the shared vaults: the request §4's tk3 shapes, built fresh per test
# ---------------------------------------------------------------------------

def _tk3_vault(root: Path) -> Path:
    """The request §4's tk3: p.md (one heading, the seven task lines,
    the bad 2026-02-30 due among them) and q.md (the frontmatter date,
    the one heading)."""
    root.mkdir()
    (root / "p.md").write_text(
        "# p\n\n"
        "- [ ] 設計 #todo 📅 2026-12-30\n"
        "- [x] 実装 ✅ 2026-12-20\n"
        "- [ ] 検収 due:: 2026-12-31\n"
        "- [-] 中止\n"
        "- [/] 進行中\n"
        "- [x] 提出 📅 2026-12-30\n"
        "- [ ] 無効 📅 2026-02-30\n", encoding="utf-8")
    (root / "q.md").write_text(
        "---\ndate: 2026-12-30\n---\n\n# Q\n", encoding="utf-8")
    return root


# ---------------------------------------------------------------------------
# the day-count table: the engine's own days, reshaped only
# ---------------------------------------------------------------------------

def test_cal_t01_the_day_table_follows_the_engine_days():
    vault = _tk3_vault(Path(__file__).resolve().parent / "_cal_t01_vault")
    try:
        plain = sieve_notes.calendar_month(
            str(vault), "2026-12", fmt="json")
        overlay = sieve_notes.calendar_month(
            str(vault), "2026-12", fmt="json", tasks=True)
        # the request §4: without the overlay one row (day 30, count
        # 1); with it two rows (30: count 1, tasks 2; 31: no count,
        # tasks 1)
        rows = calendar_model.calendar_day_rows(
            plain["days"], overlay=False)
        assert [(r["day"], r["count"]) for r in rows] == [(30, 1)]
        assert "tasks" not in rows[0]
        rows = calendar_model.calendar_day_rows(
            overlay["days"], overlay=True)
        assert [(r["day"], r["count"], r["tasks"],
                 r["tasks_open"], r["tasks_done"], r["tasks_other"])
                for r in rows] == [(30, 1, 2, 1, 1, 0),
                                   (31, None, 1, 1, 0, 0)]
        # the summary line's numbers are the engine's own totals
        assert calendar_model.calendar_summary(plain) == {"total": 1}
        assert calendar_model.calendar_summary(overlay) == \
            {"total": 1, "tasks_total": 3}
    finally:
        import shutil
        shutil.rmtree(vault, ignore_errors=True)


def test_cal_t02_the_save_text_is_the_engine_output_text():
    vault = _tk3_vault(Path(__file__).resolve().parent / "_cal_t02_vault")
    try:
        for fmt in sieve_notes.CALENDAR_FORMATS:
            result = sieve_notes.calendar_month(
                str(vault), "2026-12", fmt=fmt, tasks=True)
            text = calendar_model.calendar_save_text(result)
            # the save hands the engine's own output over, byte for
            # byte (the request §2-5), all four formats
            assert text == result["output_text"], fmt
            assert text, fmt
        # an engine error dict hands nothing over
        refused = sieve_notes.calendar_month(str(vault), "2026-13")
        assert calendar_model.calendar_save_text(refused) is None
    finally:
        import shutil
        shutil.rmtree(vault, ignore_errors=True)


# ---------------------------------------------------------------------------
# the month box's default: the vault's newest dated month, no clock
# ---------------------------------------------------------------------------

def _freeze_clock(monkeypatch):
    """The frozen clock: the wall readings the standard library
    offers, pinned far away from the vault's own months (the request
    §4: the default must not move with it).  The modules ride through
    their module objects - the freeze itself reads no clock and no
    duration is ever measured."""
    import datetime as datetime_module
    real_datetime = datetime_module.datetime

    class _FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2023, 11, 14, 0, 0, 0)

        @classmethod
        def today(cls):
            return cls(2023, 11, 14, 0, 0, 0)

        @classmethod
        def utcnow(cls):
            return cls(2023, 11, 14, 0, 0, 0)

    monkeypatch.setattr(datetime_module, "datetime", _FrozenDatetime)
    monkeypatch.setattr(sys.modules["time"], "time",
                        lambda *args: 1_700_000_000.0)
    monkeypatch.setattr(sys.modules["sieve_tray_calendar"],
                        "datetime", _FrozenDatetime,
                        raising=False)


def test_cal_t03_the_default_month_is_the_vaults_newest_dated_month(
        tmp_path, monkeypatch):
    vault = _tk3_vault(tmp_path / "tk3")
    assert calendar_model.month_choices(str(vault)) == \
        {"months": ["2026-12"], "default": "2026-12"}
    # the dated-note-less vault: no month at all (the screen then
    # shows 月を選んでください)
    plain = tmp_path / "plain"
    plain.mkdir()
    (plain / "p.md").write_text(
        "# p\n\n- [ ] 設計 #todo 📅 2026-12-30\n"
        "- [x] 実装 ✅ 2026-12-20\n"
        "- [ ] 検収 due:: 2026-12-31\n"
        "- [-] 中止\n- [/] 進行中\n"
        "- [x] 提出 📅 2026-12-30\n"
        "- [ ] 無効 📅 2026-02-30\n", encoding="utf-8")
    assert calendar_model.month_choices(str(plain)) == \
        {"months": [], "default": None}
    # the clock pinned to 2023-11-14 changes nothing (the request §4:
    # today's date never picks the month)
    _freeze_clock(monkeypatch)
    assert calendar_model.month_choices(str(vault))["default"] \
        == "2026-12"
    assert calendar_model.month_choices(str(plain))["default"] is None


def test_cal_t04_the_month_scan_matches_the_engine_verdict(tmp_path):
    """The date rule the scan applies, cross-checked against the
    engine's own counts: for every month of the swept years, the
    engine counts a dated note exactly when the scan lists the month
    (the quoted, the T, the space, the stem, the folded key, the
    full-width digits, the invalid 2026-02-30, the empty date, the
    stem-elsewhere shapes among the probes)."""
    vault = tmp_path / "battery"
    vault.mkdir()
    notes = {
        "a.md": "---\ndate: 2026-01-05\n---\n\nx\n",
        "b.md": "---\ndate: \"2026-02-06\"\n---\n\nx\n",
        "c.md": "---\ndate: 2026-03-07T09:30\n---\n\nx\n",
        "d.md": "---\ndate: 2026-03-08 09:30\n---\n\nx\n",
        "e.md": "---\ndate: '2026-04-09'\n---\n\nx\n",
        "f.md": "---\ndate: 2026-02-30\n---\n\nx\n",
        "2026-05-10.md": "stem date\n",
        "g.md": "---\ndate: 誤\n---\n\nx\n",
        "i.md": "---\nDate: 2026-07-12\n---\n\nx\n",
        "j.md": "---\ndate: ２０２６-０８-１３\n---\n\nx\n",
        "k.md": "---\ndate:\n---\n\nx\n",
        "2026-09-14.md": "---\ndate: 2026-01-01\n---\n\nx\n",
        "l.md": "---\ndate: 2026-10-15T09:30\n---\n\nx\n",
    }
    for name, text in notes.items():
        (vault / name).write_text(text, encoding="utf-8")
    got = calendar_model.month_choices(str(vault))
    mismatches = []
    for year in (2025, 2026, 2027):
        for month in range(1, 13):
            key = "%04d-%02d" % (year, month)
            counted = sieve_notes.calendar_month(
                str(vault), key, fmt="json")["total"] > 0
            if counted != (key in got["months"]):
                mismatches.append((key, counted))
    assert mismatches == []
    assert got["default"] == "2026-10"
    # the hidden folder rides the engine's own switch: off keeps the
    # hidden note's month out, on brings it in
    (vault / ".trash").mkdir()
    (vault / ".trash" / "n.md").write_text(
        "---\ndate: 2025-12-01\n---\n\nx\n", encoding="utf-8")
    assert "2025-12" not in \
        calendar_model.month_choices(str(vault))["months"]
    assert "2025-12" in calendar_model.month_choices(
        str(vault), include_hidden_dirs=True)["months"]


# ---------------------------------------------------------------------------
# the call's arguments: the plain call plain, the choices riding
# ---------------------------------------------------------------------------

def test_cal_t05_the_args_assembly_keeps_the_plain_call_plain(tmp_path):
    vault = _tk3_vault(tmp_path / "tk3")
    default_week = calendar_model.calendar_default_week_start()
    default_fmt = calendar_model.calendar_default_fmt()
    assert (default_week, default_fmt) == ("mon", "svg")
    plain = calendar_model.calendar_args(
        month="2026-12", week_start=default_week, fmt=default_fmt,
        tasks=False)
    assert plain == {"month": "2026-12"}
    chosen = calendar_model.calendar_args(
        month="2026-12", week_start="sun", fmt="svg", tasks=True,
        include_hidden_dirs=True, aliases=True)
    assert chosen == {"month": "2026-12", "week_start": "sun",
                      "tasks": True, "include_hidden_dirs": True,
                      "aliases": True}
    save = calendar_model.calendar_args(
        month="2026-12", week_start=default_week, fmt="md",
        tasks=True, out_path=str(tmp_path / "out.md"))
    assert save["fmt"] == "md" and save["tasks"] is True \
        and save["out_path"].endswith("out.md")
    # the drawn bytes: the assembled plain call answers the same svg
    # the engine's own plain call answers (measured byte-identical
    # twice on the engine itself)
    engine_svg = sieve_notes.calendar_month(
        str(vault), "2026-12")["output_text"]
    assembled = sieve_notes.calendar_month(str(vault), **plain)
    assert assembled["output_text"] == engine_svg
    assert assembled["output_text"] == sieve_notes.calendar_month(
        str(vault), "2026-12")["output_text"]
    # the chosen shape rides every argument it carries
    engine_sun_tasks = sieve_notes.calendar_month(
        str(vault), "2026-12", week_start="sun", tasks=True,
        include_hidden_dirs=True, aliases=True)["output_text"]
    assert sieve_notes.calendar_month(
        str(vault), **chosen)["output_text"] == engine_sun_tasks


# ---------------------------------------------------------------------------
# the tasks tab: the 2.49.0 bytes stay, the due month grows the rows
# ---------------------------------------------------------------------------

# the plain run's answer, measured on the published 2.49.0 wheel
# against the same engine (the request §4: byte-identical when nothing
# is selected)
_T249_PLAIN_JSON = (
    '{"rows": [{"done": 2, "lines": "3-9", "note": "p.md", "open": 3, '
    '"other": 2}], "totals": [["notes_tasks_total_notes", 2], '
    '["notes_tasks_total_with", 1], ["notes_tasks_total_open", 3], '
    '["notes_tasks_total_done", 2], ["notes_tasks_total_other", 2]]}')


def test_cal_t06_the_plain_tasks_run_matches_the_2_49_0_bytes(tmp_path):
    vault = _tk3_vault(tmp_path / "tk3")
    result = sieve_notes.tasks_vault(str(vault))
    model = sieve_tray_notes.notes_tasks_model(result)
    got = json.dumps(model, ensure_ascii=False, sort_keys=True)
    assert got == _T249_PLAIN_JSON
    # and the engine's own plain call carried no due key to begin with
    assert "due" not in result["totals"]


def test_cal_t07_the_due_month_grows_the_five_rows_and_the_column(
        tmp_path):
    vault = _tk3_vault(tmp_path / "tk3")
    # the request §4: due_month='2026-12' grows the totals by the five
    # due rows (due 3 / due_open 2 / due_done 1 / due_other 0 /
    # bad_due 1) and p.md's due cell reads 3
    result = sieve_notes.tasks_vault(str(vault), due_month="2026-12")
    model = sieve_tray_notes.notes_tasks_model(result)
    assert [key for key, _value in model["totals"]] == [
        "notes_tasks_total_notes", "notes_tasks_total_with",
        "notes_tasks_total_open", "notes_tasks_total_done",
        "notes_tasks_total_other", "notes_tasks_total_due",
        "notes_tasks_total_due_open", "notes_tasks_total_due_done",
        "notes_tasks_total_due_other", "notes_tasks_total_bad_due"]
    due_values = dict(model["totals"])
    assert (due_values["notes_tasks_total_due"],
            due_values["notes_tasks_total_due_open"],
            due_values["notes_tasks_total_due_done"],
            due_values["notes_tasks_total_due_other"],
            due_values["notes_tasks_total_bad_due"]) == (3, 2, 1, 0, 1)
    assert model["rows"][0]["due"] == 3
    # an empty month keeps the words and drops the counts (the
    # engine's own answer, verbatim)
    empty = sieve_tray_notes.notes_tasks_model(
        sieve_notes.tasks_vault(str(vault), due_month="2026-11"))
    values = dict(empty["totals"])
    assert (values["notes_tasks_total_due"],
            values["notes_tasks_total_bad_due"]) == (0, 1)
    # the engine's bad_month rides the model untouched (the fill names
    # it; the parts do not fall)
    refused = sieve_tray_notes.notes_tasks_model(
        sieve_notes.tasks_vault(str(vault), due_month="2026-13"))
    assert refused == {"error": {"notes_version": 1, "command": "tasks",
                                 "error": "bad_month", "exit_code": 2}}


# ---------------------------------------------------------------------------
# the words: the calendar's five error words and the due rows' names
# ---------------------------------------------------------------------------

def test_cal_t08_the_calendar_error_words_carry_their_names():
    names = {
        "bad_month": ("月の書き方が正しくありません。",
                      "The month's spelling is not right."),
        # 2.52.0: the yearly calendar's own word rides beside bad_month
        "bad_year": ("年の書き方が正しくありません。",
                     "The year's spelling is not right."),
        "input_not_found": ("入力のボールトがありません。",
                            "The input vault is not there."),
        "not_a_directory": ("入力のパスがフォルダではありません。",
                            "The input path is not a folder."),
        "output_exists": ("出力先のファイルがすでにあります。",
                          "The output file already exists."),
        "invalid_option": ("カレンダーの指定が正しくありません。",
                           "The calendar request is not valid."),
    }
    # the engine's own tuple carries exactly the words named above
    # 2.52.0: the engine 0.43.0 adds the yearly calendar's word - the
    # set grows to six and the name rides the same lane (the word sits
    # beside bad_month in the engine's own tuple, so the dict's own
    # order reads the tuple back word for word)
    assert sieve_notes.CALENDAR_ERROR_WORDS == tuple(names)
    for word, (ja, en) in names.items():
        assert tr("ja", "calendar_error_" + word) == ja, word
        assert tr("en", "calendar_error_" + word) == en, word


def test_cal_t09_the_due_words_read_the_request_pins():
    # the request §3: due reads 期限が月内, bad_due reads
    # 読めなかった期限, and 期限切れ stays out (the engine never
    # reads the clock)
    assert tr("ja", "notes_tasks_total_due") == "期限が月内"
    assert tr("ja", "notes_tasks_total_bad_due") == "読めなかった期限"
    assert tr("en", "notes_tasks_total_due") == "Due in the month"
    assert tr("en", "notes_tasks_total_bad_due") == \
        "Unreadable due dates"
    assert tr("ja", "notes_tasks_col_due") == "期限"
    assert tr("en", "notes_tasks_col_due") == "Due"
    for lang in ("ja", "en"):
        assert "期限切れ" not in sieve_tray_i18n.STRINGS[lang][
            "notes_tasks_total_due"]
        assert "期限切れ" not in sieve_tray_i18n.STRINGS[lang][
            "notes_tasks_total_bad_due"]
    # the week-start names ride the engine's own words
    for word in sieve_notes.CALENDAR_WEEK_STARTS:
        for lang in ("ja", "en"):
            assert tr(lang, "notes_calendar_week_start_" + word) \
                not in (word, "notes_calendar_week_start_" + word), \
                (lang, word)
    # every new display key answers in both languages (the key sets
    # stay together)
    new_keys = [name for name in sieve_tray_i18n.STRINGS["en"]
                if name.startswith(("notes_calendar_",))
                or name in ("notes_tasks_due_label",
                            "notes_tasks_due_placeholder",
                            "notes_tasks_due_tooltip",
                            "notes_tasks_total_due",
                            "notes_tasks_total_due_open",
                            "notes_tasks_total_due_done",
                            "notes_tasks_total_due_other",
                            "notes_tasks_total_bad_due",
                            "notes_tasks_col_due")]
    assert len(new_keys) >= 22
    for key in new_keys:
        assert sieve_tray_i18n.STRINGS["ja"].get(key), key


# ---------------------------------------------------------------------------
# the screen: the calendar tab joins last, the fills name the words
# ---------------------------------------------------------------------------

def test_cal_t10_the_screen_wires_the_calendar_and_the_due_month(
        tmp_path):
    pytest.importorskip("PySide6")
    from test_v1_4_scan import _require_qt
    _require_qt()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QThread
    app = QApplication.instance() or QApplication([])
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage

    win = gui.MainWindow(storage=Storage(tmp_path / "history.db"),
                         lang="ja")
    win.show()
    # the notes page on the stack (the fills' visible states read only
    # when the page itself is the shown one)
    win._select_page("notes")
    try:
        page = win.notes_page
        tabs = page.notes_tabs
        # the eighth tab, after the seven the 2.49.0 screen carried
        assert tabs.count() == 8, tabs.count()
        assert tabs.tabText(7) == tr("ja", "notes_calendar_tab")
        vault = _tk3_vault(tmp_path / "tk3")
        page.notes_input_edit.setText(str(vault))

        def pump(cond, limit=400):
            for _ in range(limit):
                app.processEvents()
                if cond():
                    return True
                QThread.msleep(20)
            return False

        # selecting the calendar tab scans the months: the default is
        # the vault's newest dated month, the note stands down
        tabs.setCurrentIndex(7)
        assert pump(lambda: page.notes_calendar_month_combo
                    .currentText() == "2026-12")
        assert not page.notes_calendar_pick_label.isVisible()
        # the week start rides the engine's own default
        assert page.notes_calendar_week_combo.currentData() == \
            calendar_model.calendar_default_week_start()
        # the draw fills the svg and the day table; the save wakes up
        page.notes_calendar_tasks_cb.setChecked(True)
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_summary.isVisible())
        table = page.notes_calendar_days_table
        assert table.columnCount() == 3
        assert [(table.item(r, 0).text(), table.item(r, 1).text(),
                 table.item(r, 2).text())
                for r in range(table.rowCount())] == \
            [("30", "1", "2"), ("31", "", "1")]
        assert page.notes_calendar_save_button.isEnabled()
        # a typed bad month names its word and keeps the parts up
        page.notes_calendar_month_combo.setCurrentText("2026-13")
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_status.isVisible())
        assert page.notes_calendar_status.text() == \
            tr("ja", "calendar_error_bad_month")
        assert page.notes_calendar_days_table.rowCount() == 0
        assert not page.notes_calendar_save_button.isEnabled()
        # the plain draw answers one row and two columns
        page.notes_calendar_month_combo.setCurrentText("2026-12")
        page.notes_calendar_tasks_cb.setChecked(False)
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_summary.isVisible())
        table = page.notes_calendar_days_table
        assert table.columnCount() == 2
        assert table.rowCount() == 1
        # the tasks tab: the plain run shows five totals and no 期限
        # column; the due month grows them; a bad month names itself
        tabs.setCurrentIndex(2)
        page.notes_run_button.click()
        assert pump(lambda: page.notes_tasks_totals_table.rowCount()
                    == 5)
        assert page.notes_tasks_table.columnCount() == 5
        assert not page.notes_tasks_status.isVisible()
        page.notes_tasks_due_edit.setText("2026-12")
        page.notes_run_button.click()
        assert pump(lambda: page.notes_tasks_totals_table.rowCount()
                    == 10)
        assert page.notes_tasks_table.columnCount() == 6
        assert page.notes_tasks_table.horizontalHeaderItem(4).text() \
            == tr("ja", "notes_tasks_col_due")
        assert page.notes_tasks_table.item(0, 4).text() == "3"
        page.notes_tasks_due_edit.setText("2026-13")
        page.notes_run_button.click()
        assert pump(lambda: page.notes_tasks_status.isVisible())
        assert page.notes_tasks_status.text() == \
            tr("ja", "calendar_error_bad_month")
        assert page.notes_tasks_totals_table.rowCount() == 0
        # the save: the engine's own bytes land at the picked place,
        # an existing place is never written (the engine's own
        # output_exists word names it), and the html's one-line note
        # rides the saved wording
        page.notes_tasks_due_edit.setText("")
        page.notes_calendar_month_combo.setCurrentText("2026-12")
        page.notes_calendar_draw_button.click()
        assert pump(lambda: page.notes_calendar_save_button.isEnabled())
        out = tmp_path / "saved"
        out.mkdir()
        target = out / "calendar-2026-12.md"
        page._calendar_save_path = str(target)
        result = sieve_notes.calendar_month(
            str(vault), "2026-12", fmt="md")
        page._fill_calendar_save(result)
        assert target.read_bytes() == result["output_text"].encode(
            "utf-8")
        assert page.notes_calendar_status.text() == \
            tr("ja", "notes_calendar_saved", path=str(target))
        page._calendar_save_path = str(target)
        page._fill_calendar_save(result)
        assert page.notes_calendar_status.text() == \
            tr("ja", "calendar_error_output_exists")
        assert target.read_bytes() == result["output_text"].encode(
            "utf-8")
        html = sieve_notes.calendar_month(
            str(vault), "2026-12", fmt="html")
        page.notes_calendar_format_combo.setCurrentText("html")
        page._calendar_save_path = str(out / "calendar-2026-12.html")
        page._fill_calendar_save(html)
        assert (out / "calendar-2026-12.html").read_bytes() == \
            html["output_text"].encode("utf-8")
        assert "html にはノートの見出しとリンクが入ります" in \
            page.notes_calendar_status.text()
        page.notes_calendar_format_combo.setCurrentText("svg")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# the wheel: the distribution answers the same values in a fresh folder
# ---------------------------------------------------------------------------

_CAL_WHEEL_SCRIPT = r'''
import json, sys
from pathlib import Path
import sieve_notes, sieve_tray
import sieve_tray_calendar as calendar_model
import sieve_tray_notes
from sieve_tray_i18n import tr

out = {"tray": sieve_tray.__version__,
       "engine": sieve_notes.__version__}

# the §4 vault, built fresh
vault = Path("tk3")
vault.mkdir(exist_ok=True)
(vault / "p.md").write_text(
    "# p\n\n- [ ] 設計 #todo 📅 2026-12-30\n- [x] 実装 ✅ 2026-12-20\n"
    "- [ ] 検収 due:: 2026-12-31\n- [-] 中止\n- [/] 進行中\n"
    "- [x] 提出 📅 2026-12-30\n- [ ] 無効 📅 2026-02-30\n",
    encoding="utf-8")
(vault / "q.md").write_text("---\ndate: 2026-12-30\n---\n\n# Q\n",
                            encoding="utf-8")

out["choices"] = calendar_model.month_choices(str(vault))
overlay = sieve_notes.calendar_month(str(vault), "2026-12",
                                     fmt="json", tasks=True)
out["day_rows"] = calendar_model.calendar_day_rows(
    overlay["days"], overlay=True)
out["save_formats"] = {
    fmt: calendar_model.calendar_save_text(
        sieve_notes.calendar_month(str(vault), "2026-12", fmt=fmt))
        == sieve_notes.calendar_month(str(vault), "2026-12", fmt=fmt)[
            "output_text"]
    for fmt in sieve_notes.CALENDAR_FORMATS}
out["plain_tasks"] = json.dumps(
    sieve_tray_notes.notes_tasks_model(
        sieve_notes.tasks_vault(str(vault))),
    ensure_ascii=False, sort_keys=True)
due = sieve_tray_notes.notes_tasks_model(
    sieve_notes.tasks_vault(str(vault), due_month="2026-12"))
out["due_totals"] = [[k, v] for k, v in due["totals"]]
out["due_cell"] = due["rows"][0]["due"]
out["names"] = {w: [tr("ja", "calendar_error_" + w),
                    tr("en", "calendar_error_" + w)]
                for w in sieve_notes.CALENDAR_ERROR_WORDS}
out["due_words"] = [tr("ja", "notes_tasks_total_due"),
                    tr("ja", "notes_tasks_total_bad_due")]
print(json.dumps(out, ensure_ascii=False, sort_keys=True))
'''


@pytest.fixture(scope="module")
def cal_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("cal-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True,
        cwd=str(tmp_path_factory.mktemp("cal-cwd")))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_cal_t11_the_wheel_carries_the_module_and_the_floor(
        cal_wheel_path):
    with zipfile.ZipFile(cal_wheel_path) as z:
        names = z.namelist()
    assert "sieve_tray_calendar.py" in names
    assert "sieve_tray_notes.py" in names
    meta_name = [n for n in names
                 if n.endswith(".dist-info/METADATA")][0]
    with zipfile.ZipFile(cal_wheel_path) as z:
        meta = z.read(meta_name).decode("utf-8")
    # 2.52.0: the floor follows the suite (the year calendar and the
    # kanban/sankey words ride the engine 0.45.0)
    assert "sieve-notes>=0.52.0" in meta


def test_cal_t12_the_installed_wheel_answers_the_values(tmp_path,
        cal_wheel_path):
    venv_dir = tmp_path / "cal-venv"
    builder = venv.EnvBuilder(with_pip=True)
    builder.create(str(venv_dir))
    py = str(venv_dir / ("Scripts" if os.name == "nt" else "bin")
             / ("python.exe" if os.name == "nt" else "python"))
    env = dict(os.environ)
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--quiet",
         "wheel", "setuptools"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", "sieve-notes==0.41.0", "sieve-lens>=0.26.0",
         "sieve-scope>=1.5.0", "sieve-referee>=1.8.0",
         "sieve-recall==0.3.0"],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-m", "pip", "install", "--no-cache-dir", "--no-deps",
         "--quiet", str(cal_wheel_path)],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [py, "-c", _CAL_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8", env=env, cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["tray"] == sieve_tray.__version__
    assert out["engine"] == "0.41.0"
    # the month box's default: the vault's newest dated month
    assert out["choices"] == {"months": ["2026-12"],
                              "default": "2026-12"}
    # the day table's rows: the design two rows with the overlay
    assert out["day_rows"] == [
        {"day": 30, "count": 1, "tasks": 2, "tasks_open": 1,
         "tasks_done": 1, "tasks_other": 0},
        {"day": 31, "count": None, "tasks": 1, "tasks_open": 1,
         "tasks_done": 0, "tasks_other": 0}]
    # the save hands the engine's own output over, all four formats
    assert out["save_formats"] == {"svg": True, "md": True,
                                   "html": True, "json": True}
    # the plain tasks run: the 2.49.0 bytes (the pinned rows)
    assert out["plain_tasks"] == _T249_PLAIN_JSON
    # the due month grows the five rows and p.md's due cell reads 3
    assert out["due_totals"] == [
        ["notes_tasks_total_notes", 2],
        ["notes_tasks_total_with", 1],
        ["notes_tasks_total_open", 3],
        ["notes_tasks_total_done", 2],
        ["notes_tasks_total_other", 2],
        ["notes_tasks_total_due", 3],
        ["notes_tasks_total_due_open", 2],
        ["notes_tasks_total_due_done", 1],
        ["notes_tasks_total_due_other", 0],
        ["notes_tasks_total_bad_due", 1]]
    assert out["due_cell"] == 3
    # the five error words carry their names, both languages
    assert out["names"]["bad_month"] == [
        "月の書き方が正しくありません。",
        "The month's spelling is not right."]
    assert out["due_words"] == ["期限が月内", "読めなかった期限"]
