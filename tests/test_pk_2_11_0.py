"""The 2.11.0 tests (PK-T01 .. PK-T10): the materials page and the
reply check.

The model layer runs without Qt against the installed engine (the
0.24.1 pins, re-measured on the published wheel) and pins every value
the two pages show - the four request cases A-E.  The page tests
ride the real inputs like the rest of the suite: QTest mouse clicks
for the buttons and the sidebar rows, QTest key events for the token
budget, and the IME commit event for the Japanese text entry (the real
text-entry path, QTest keystrokes are ASCII-only), with the file
dialogs stubbed (no modal exec inside a tested flow).  The pack runs
leave the UI thread, so every page test pumps the queued signal
deliveries with the bounded no-clock pump.  The distribution smoke
(PK-T10) builds the wheel, installs it into a fresh venv in a fresh
folder and reads the page list out of the installed tree.
"""

import hashlib
import json
import os
import subprocess
import sys
import venv as venv_mod
from pathlib import Path

import pytest

import sieve_notes
import sieve_tray_pack as pack_model
from test_v1_4_scan import _require_qt
from test_notes_page_gui import _pump

REPO_ROOT = Path(__file__).resolve().parent.parent

REPLY_TEXT = ("「書き方は [[使い方]] を見てください。」とあります。"
              "また [[まだ無いノート]] と「存在しない一文です、"
              "これは無い」も。")

# the bundled sample vault, byte for byte (\n only - the same bytes on
# every OS; the sample itself is never touched, the tests write this
# copy in tmp_path)
SAMPLE_FILES = {
    "はじめに.md": "---\ntags: [サンプル]\n---\n# はじめに\n\n"
                   "このフォルダは、Sieve Tray で試せるサンプルのノートです。\n"
                   "\n- 書き方は [[使い方]] を見てください。\n"
                   "- 言葉の意味は [[用語#リンク]] にあります。\n"
                   "- これから書くノート: [[まだ無いノート]]\n",
    "使い方.md": "# 使い方\n\n## 保存と復旧\n\n"
                 "保存するまで、元のファイルは変わりません。\n\n"
                 "## 戻る\n\n最初のノートは [[はじめに]] です。"
                 "今日の記録は [[日記/2026-12-05]]。\n",
    "日記/2026-12-05.md": "# 2026-12-05\n\n今日は [[使い方]] を読んだ。\n",
    "用語.md": "# 用語\n\n## リンク\n\n"
               "`[[ノート名]]` で、別のノートへつなぎます。 #メモ\n",
}

# the pins (measured on the published sieve-notes 0.24.1 wheel; the
# four request cases A-E).  The over-budget row rides the engine's
# own counting: 0.23.0 answers 1, [2] and 0.24.0 onward answers
# 2, [1, 2] (measured on the published 0.23.0 / 0.24.0 / 0.24.1
# wheels) - the pins here carry the 0.24.x form.
CASE_A_TOTALS = {"notes": 3, "chars": 254, "lines": 24, "bytes": 594,
                 "tokens": 268}
CASE_A_NOTES = [("はじめに.md", "full", 134),
                ("使い方.md", "full", 91),
                ("用語.md", "full", 43)]
CASE_A_OUTSIDE = ("pack_inspection_outside_reference", 1,
                  ["日記/2026-12-05.md"])
CASE_A_BROKEN = ("pack_inspection_broken_link", 1, ["はじめに.md"])


def _write_vault(root: Path) -> str:
    root.mkdir(parents=True, exist_ok=True)
    for rel, data in SAMPLE_FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data.encode("utf-8"))
    return str(root)


def _vault_hashes(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[p.relative_to(root).as_posix()] = \
                hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _commit_ime(app, widget, text):
    """The IME commit event - the real text-entry path for Japanese."""
    from PySide6.QtGui import QInputMethodEvent
    event = QInputMethodEvent()
    event.setCommitString(text)
    app.sendEvent(widget, event)


def _click(app, button):
    """A real mouse click on a button (the QTest path)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)


def _click_sidebar(app, win, key):
    """A real mouse click on a sidebar row (the page switch path)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    row = win._sidebar_row_of(key)
    rect = win.sidebar.visualItemRect(win.sidebar.item(row))
    QTest.mouseClick(win.sidebar.viewport(), Qt.MouseButton.LeftButton,
                     pos=rect.center())


def _pairs(table):
    """The (label, value) pairs of a two-column table as shown."""
    out = []
    for r in range(table.rowCount()):
        item = table.item(r, 0)
        value = table.item(r, 1)
        out.append((item.text() if item else None,
                    value.text() if value else None))
    return out


def _table_cells(table):
    out = []
    for r in range(table.rowCount()):
        out.append(tuple(table.item(r, c).text()
                         if table.item(r, c) else ""
                         for c in range(table.columnCount())))
    return out


def _pack_window(tmp_path, lang="ja"):
    """The main window with the pack page selected (offscreen; the
    sample and the pins are the home-language strings)."""
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang=lang)
    win._select_page("pack")
    return win


def _build(page, app):
    """Click the build button and pump until the run is back."""
    _click(app, page.pack_run_button)
    assert _pump(lambda: page.pack_run_button.isEnabled())


def _type_spin(spin, value):
    """The real key path into a spinbox: select all, type the digits."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    QTest.keyClick(spin, Qt.Key.Key_A,
                   Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(spin, str(value))


# ---------------------------------------------------------------------------
# PK-T01: the model layer against the engine's own values (no Qt) -
# the four request cases A-E as the row builders show them.
# ---------------------------------------------------------------------------

def test_pk_t01_pack_model_rows(tmp_path):
    vault = _write_vault(tmp_path / "vault")
    a = sieve_notes.pack_vault(vault, roots=["はじめに.md"], hops=1,
                               direction="out", goal="使い方を確認")
    # the totals rows in the engine's own layout
    assert pack_model.pack_totals_rows(a) == [
        ("pack_total_notes", 3), ("pack_total_chars", 254),
        ("pack_total_lines", 24), ("pack_total_bytes", 594),
        ("pack_total_tokens", 268)]
    assert [tuple(row.values()) for row in
            pack_model.pack_note_rows(a)] == [
        (path, gran, tokens) for path, gran, tokens in CASE_A_NOTES]
    ins = pack_model.pack_inspection_rows(a["inspection"])
    assert ins[0] == CASE_A_OUTSIDE
    assert ins[1] == CASE_A_BROKEN
    assert ins[2] == ("pack_inspection_placeholder_unfilled", 0, [])
    assert ins[3] == ("pack_inspection_over_budget", 0, [])
    # the engine row order is the constant's order
    assert [row[0] for row in ins] == [
        "pack_inspection_" + word for word in
        sieve_notes.PACK_INSPECTION_WORDS]

    # case B: the budget moves the over-budget row only (the engine's
    # own counting since 0.24.0: two notes over the 50-token budget,
    # the per-note indices 1 and 2)
    b = sieve_notes.pack_vault(vault, roots=["はじめに.md"], hops=1,
                               direction="out", goal="使い方を確認",
                               budget_tokens=50)
    assert b["totals"] == a["totals"]
    b_ins = pack_model.pack_inspection_rows(b["inspection"])
    assert b_ins[3] == ("pack_inspection_over_budget", 2, [1, 2])

    # the error words map onto a guidance key; the mapping is complete
    for word in sieve_notes.PACK_ERROR_WORDS:
        key = pack_model.pack_error_guidance_key(word)
        for lang in ("en", "ja"):
            from sieve_tray_i18n import tr
            assert tr(lang, key) != key, (lang, word)
    # the verify causes and the reply levels have display strings too
    from sieve_tray_i18n import tr
    for word in sieve_notes.PACK_VERIFY_CAUSES:
        assert tr("en", "pack_verify_cause_" + word) != \
            "pack_verify_cause_" + word
    v = sieve_notes.pack_verify(vault, a["receipt"])
    rows = pack_model.pack_verify_rows(v)
    assert rows[0] == ("pack_verify_result", "reproduced")
    assert all(count == 0 for _key, count in rows[1:])

    # the ask labels ride the engine's own {{ask:...}} format
    body = sieve_notes.load_template("check")
    assert pack_model.pack_ask_labels(body) == ["確認項目"]
    assert pack_model.pack_ask_labels("no blanks here") == []

    # case E: the reply rows verbatim
    paths = sieve_notes.paths_from_receipt(a["receipt"])
    assert paths == ["はじめに.md", "使い方.md", "用語.md"]
    check = sieve_notes.reply_check(vault, REPLY_TEXT, paths=paths)
    quotes = pack_model.reply_quote_rows(check)
    assert len(quotes) == 2
    assert quotes[0]["level"] == "exact"
    assert quotes[0]["level_key"] == "pack_level_exact"
    assert quotes[0]["lines"] == "1"
    assert quotes[0]["matches"] == "はじめに.md:8"
    assert quotes[1]["level"] == "absent"
    assert quotes[1]["matches"] is None
    assert pack_model.reply_math_rows(check) == []
    links = pack_model.reply_link_rows(check)
    assert len(links) == 2
    assert links[0]["state"] == "resolved"
    assert links[0]["in_scope"] is True
    assert links[0]["reason"] is None
    assert links[1]["state"] == "broken"
    assert links[1]["reason"] == "no_such_note"
    assert links[1]["in_scope"] is False
    totals = pack_model.reply_totals_rows(check)
    assert ("pack_totals_quotes", 2) in totals
    assert ("pack_level_exact", 1) in totals
    assert ("pack_level_absent", 1) in totals
    assert ("pack_totals_links", 2) in totals
    assert ("pack_links_state_resolved", 1) in totals
    assert ("pack_links_state_broken", 1) in totals
    assert ("pack_totals_links_in_scope", 1) in totals

    # the receipt bytes a save writes: byte-stable and re-verifiable
    blob = pack_model.receipt_to_bytes(a["receipt"])
    again = pack_model.receipt_to_bytes(a["receipt"])
    assert blob == again
    assert blob.endswith(b"\n")
    back = json.loads(blob.decode("utf-8"))
    assert sieve_notes.pack_verify(vault, back) == \
        {"result": "reproduced", "causes": []}


# ---------------------------------------------------------------------------
# PK-T02: the registration table grows by two pages; the pack def
# rides the notes lane shape; the reply check has no drop lane; the
# drop delivery fills the pack page's field; the sidebar rows switch
# pages on a real click.
# ---------------------------------------------------------------------------

def test_pk_t02_registration_and_drop(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    defs = {d["key"]: d for d in gui.PAGE_DEFS}
    pack = defs["pack"]
    assert pack["name_key"] == "pack_tab" and pack["tip_key"] == "pack_tip"
    assert pack["folder_input"] is True and pack["folder_delivers"] is True
    assert pack["file_exts"] == frozenset({".md"})
    assert pack["file_delivers"] is False
    reply = defs["reply_check"]
    assert reply["name_key"] == "reply_check_tab"
    assert "folder_input" not in reply and "file_exts" not in reply
    win = _pack_window(tmp_path)
    try:
        assert win._FOLDER_INPUT_FIELDS["pack"] == "pack_vault_edit"
        # a real sidebar click switches to the pack page and back
        _click_sidebar(None, win, "pack")
        assert win.pages.currentWidget() is win.pack_page
        _click_sidebar(None, win, "reply_check")
        assert win.pages.currentWidget() is win.reply_page
        # the reply page starts without a context
        from sieve_tray_i18n import tr
        assert win.reply_page.reply_context_label.text() == \
            tr(win.lang, "reply_context_none")
        assert not win.reply_page.reply_run_button.isEnabled()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T03: the case A build, the save and the reproduce check - real
# clicks and IME commits; the save writes the text plus the receipt
# file; the verify answers reproduced; the vault keeps its bytes.
# ---------------------------------------------------------------------------

def test_pk_t03_build_save_verify(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(Path(vault))
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        _build(page, app)
        # the totals, the notes and the inspection as case A pins them
        assert _pairs(page.pack_totals_table) == [
            ("ノート", "3"), ("文字数", "254"), ("行数", "24"),
            ("バイト数", "594"), ("トークン（目安）", "268")]
        assert _table_cells(page.pack_note_table) == [
            (path, gran, str(tokens)) for path, gran, tokens
            in CASE_A_NOTES]
        cells = _table_cells(page.pack_inspection_table)
        assert cells[0][:2] == ("材料の外への参照", "1")
        assert "日記/2026-12-05.md" in cells[0][2]
        assert cells[1][:2] == ("切れたリンク", "1")
        assert "はじめに.md" in cells[1][2]
        assert cells[2][1] == "0" and cells[3][1] == "0"
        # the preview carries the engine's text verbatim
        engine = sieve_notes.pack_vault(vault, roots=["はじめに.md"],
                                        hops=1, direction="out",
                                        goal="使い方を確認")
        assert page.pack_preview.toPlainText() == engine["text"]
        assert page._last_receipt is not None
        # the save writes the text and the receipt (dialog stubbed)
        out = tmp_path / "out" / "materials.md"
        out.parent.mkdir()
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(out), "")))
        _click(app, page.pack_save_button)
        assert out.read_bytes() == engine["text"].encode("utf-8")
        receipt_path = Path(str(out) + pack_model.RECEIPT_SUFFIX)
        back = json.loads(
            receipt_path.read_text(encoding="utf-8"))
        assert back == engine["receipt"]
        # the reproduce check reads the saved receipt: reproduced
        _click(app, page.pack_verify_button)
        assert _pump(lambda: bool(page.pack_verify_label.text()))
        from sieve_tray_i18n import tr
        assert page.pack_verify_label.text() == \
            tr("ja", "pack_verify_word_reproduced")
        # the vault keeps its bytes
        assert _vault_hashes(Path(vault)) == before
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T04: the case B build - the token budget rides the spinbox's real
# key path; the over-budget row moves, the totals do not.
# ---------------------------------------------------------------------------

def test_pk_t04_budget_overrun(tmp_path):
    _require_qt()
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        QTest.keyClick(page.pack_budget_spin,
                       Qt.Key.Key_A,
                       Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(page.pack_budget_spin, "50")
        assert page.pack_budget_spin.value() == 50
        _build(page, app)
        cells = _table_cells(page.pack_inspection_table)
        assert cells[3] == ("予算を超えたノート", "2", "1, 2")
        assert _pairs(page.pack_totals_table)[1:] == [
            ("文字数", "254"), ("行数", "24"), ("バイト数", "594"),
            ("トークン（目安）", "268")]
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T05: the case C build - the closed-vocabulary error word surfaces
# as its own guidance sentence, the results stay empty.
# ---------------------------------------------------------------------------

def test_pk_t05_bad_selection_guidance(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "nothing.md")
        _build(page, app)
        from sieve_tray_i18n import tr
        assert page.pack_status_label.text() == \
            tr("ja", "pack_error_bad_selection")
        assert page.pack_preview.toPlainText() == ""
        assert not page.pack_copy_button.isEnabled()
        assert not page.pack_save_button.isEnabled()
        assert not page.pack_verify_button.isEnabled()
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T06: the case D build - the template's blank joins as a field, an
# empty blank is the engine's ask_missing, a filled blank substitutes.
# ---------------------------------------------------------------------------

def test_pk_t06_template_blank(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        # the combo rides its own signal: the blank field appears
        index = page.pack_template_combo.findData("check")
        assert index >= 0
        page.pack_template_combo.setCurrentIndex(index)
        assert list(page._ask_edits) == ["確認項目"]
        assert not page.pack_asks_area.isHidden()
        assert page.pack_asks_empty_label.isHidden()
        # the empty blank: the engine's ask_missing guidance
        _build(page, app)
        from sieve_tray_i18n import tr
        assert page.pack_status_label.text() == \
            tr("ja", "pack_error_ask_missing")
        # the filled blank substitutes into the body
        _commit_ime(app, page._ask_edits["確認項目"], "保存のしかた")
        _build(page, app)
        text = page.pack_preview.toPlainText()
        assert "保存のしかた" in text
        assert "{{ask:確認項目}}" not in text
        assert "素材の主張を確認し" in text
        cells = _table_cells(page.pack_inspection_table)
        assert cells[2] == ("埋まっていない空欄", "0", "")
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T07: the case E reply check - the sidebar click carries the
# context, the IME commit types the reply, the tables pin the levels
# and the links, and the reply text reaches no file.
# ---------------------------------------------------------------------------

def test_pk_t07_reply_check_never_writes(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        _build(page, app)
        # a real sidebar click moves to the reply check
        _click_sidebar(app, win, "reply_check")
        assert win.pages.currentWidget() is win.reply_page
        reply = win.reply_page
        assert vault in reply.reply_context_label.text()
        assert reply.reply_run_button.isEnabled()
        # the reply goes in through the paste field's real entry path
        _commit_ime(app, reply.reply_edit, REPLY_TEXT)
        assert reply.reply_edit.toPlainText() == REPLY_TEXT
        _click(app, reply.reply_run_button)
        assert _pump(lambda: reply.reply_run_button.isEnabled())
        # the quotes: exact with its match, absent without one
        cells = _table_cells(reply.reply_quotes_table)
        assert len(cells) == 2
        assert cells[0][1] == "一致（そのまま）"
        assert cells[0][3] == "はじめに.md:8"
        assert cells[1][1] == "見つからない"
        assert cells[1][3] == ""
        # the links: resolved inside, broken outside with its reason
        cells = _table_cells(reply.reply_links_table)
        assert len(cells) == 2
        assert cells[0] == ("1", "使い方.md", "つながる", "",
                            "材料の中")
        assert cells[1] == ("1", "まだ無いノート", "切れている",
                            "no_such_note", "材料の外")
        # the totals: the engine's own layout, links_in_scope 1
        pairs = _pairs(reply.reply_totals_table)
        assert ("引用", "2") in pairs
        assert ("リンク", "2") in pairs
        assert ("材料の中のリンク", "1") in pairs
        # the reply text reached no file anywhere under tmp_path
        needle = "存在しない一文です".encode("utf-8")
        hit = [str(p) for p in sorted(tmp_path.rglob("*"))
               if p.is_file() and needle in p.read_bytes()]
        assert hit == [], hit
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T08: the explicit lanes - nothing runs on its own: the clipboard
# and the disk move on the pressed button only, and a save target
# inside the vault writes nothing and shows the word's guidance.
# ---------------------------------------------------------------------------

def test_pk_t08_explicit_lanes_only(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        vault_listing = sorted(
            p.relative_to(tmp_path).as_posix()
            for p in tmp_path.rglob("*") if p.is_file())
        # the build itself copies nothing and writes nothing
        clipboard = QGuiApplication.clipboard()
        clipboard.setText("")
        _build(page, app)
        text = page.pack_preview.toPlainText()
        assert clipboard.text() == ""
        assert page.pack_status_label.text() == ""
        assert sorted(
            p.relative_to(tmp_path).as_posix()
            for p in tmp_path.rglob("*") if p.is_file()) == vault_listing
        # the copy runs on this click only
        _click(app, page.pack_copy_button)
        assert clipboard.text() == text
        # a save target inside the vault: nothing written, the word's
        # guidance shown
        inside = Path(vault) / "materials.md"
        monkeypatch.setattr(
            gui.QFileDialog, "getSaveFileName",
            staticmethod(lambda *a, **k: (str(inside), "")))
        _click(app, page.pack_save_button)
        from sieve_tray_i18n import tr
        assert page.pack_status_label.text() == \
            tr("ja", "pack_error_output_inside_vault")
        assert not inside.exists()
        assert not Path(str(inside) +
                        pack_model.RECEIPT_SUFFIX).exists()
        # a fresh build resets the saved receipt: the verify picks
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _build(page, app)
        assert page._last_receipt_path is None
        monkeypatch.setattr(
            gui.QFileDialog, "getOpenFileName",
            staticmethod(lambda *a, **k: ("", "")))
        _click(app, page.pack_verify_button)
        assert page.pack_verify_label.text() == ""
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T09: the whole pipeline leaves the vault's bytes unchanged - the
# builds (A and B), the template run, the save outside, the reproduce
# check and the reply check around one fingerprint.
# ---------------------------------------------------------------------------

def test_pk_t09_vault_bytes_unchanged(tmp_path):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    vault = _write_vault(tmp_path / "vault")
    before = _vault_hashes(Path(vault))
    win = _pack_window(tmp_path)
    page = win.pack_page
    try:
        page.pack_vault_edit.setText(vault)
        _type_spin(page.pack_hops_spin, 1)
        _commit_ime(app, page.pack_roots_edit, "はじめに.md")
        _commit_ime(app, page.pack_goal_edit, "使い方を確認")
        _build(page, app)
        page.pack_budget_spin.setValue(50)
        _build(page, app)
        page.pack_budget_spin.setValue(0)
        page.pack_template_combo.setCurrentIndex(
            page.pack_template_combo.findData("check"))
        _commit_ime(app, page._ask_edits["確認項目"], "確認する点")
        _build(page, app)
        page.pack_template_combo.setCurrentIndex(0)
        _build(page, app)
        # the reply check rides the same context
        _click_sidebar(app, win, "reply_check")
        reply = win.reply_page
        _commit_ime(app, reply.reply_edit, REPLY_TEXT)
        _click(app, reply.reply_run_button)
        assert _pump(lambda: reply.reply_run_button.isEnabled())
        assert _vault_hashes(Path(vault)) == before
    finally:
        win.close()


# ---------------------------------------------------------------------------
# PK-T10: the distribution smoke - the wheel installs into a fresh
# venv in a fresh folder and the two new pages appear in the page list
# of the installed tree.
# ---------------------------------------------------------------------------

SMOKE_MODULES = (
    "sieve_lens", "sieve_lens_ext", "sieve_scope", "sieve_referee",
    "sieve_notes", "sieve_probe", "tinycss2", "cssselect2",
    "webencodings", "pypdf",
)


def _stage_smoke_modules(dest: Path) -> None:
    """Stage SMOKE_MODULES (plus the Qt pair) and the engines' install
    dependencies from the running environment.  The staged set grows
    from each module's installed distribution Requires-Dist (markers
    evaluated against the running interpreter): pypdf 7.x imports
    typing_extensions only on Python < 3.11, so the bare module list
    left the smoke venvs without it there (measured 2026-12-14,
    Python 3.10.11).  A single-module distribution travels as its .py
    file, a package as its folder (the same shape they sit in
    site-packages)."""
    import shutil as _shutil
    from importlib.metadata import (distribution as _meta_distribution,
                                    distributions as _all_distributions)
    try:
        from packaging.requirements import Requirement as _Requirement
    except ImportError:  # pragma: no cover - packaging rides with pytest
        _Requirement = None

    def _norm(name):
        return name.replace("-", "_").lower()

    # the module -> distribution map comes from every installed
    # distribution's recorded files: top_level.txt is absent on the
    # flit-built wheels (pypdf, typing_extensions) the 3.10 closure
    # rides through, so packages_distributions() missed them there
    # (measured 2026-12-14)
    module_distributions = {}
    distribution_modules = {}
    for dist in _all_distributions():
        dist_name = dist.metadata["Name"]
        for file in (dist.files or []):
            parts = file.parts
            # only real top-level entries: a package's __init__.py or
            # one bare module file.  Recorded bytecode caches, data
            # folders and egg-info listings never qualify, and an egg
            # -info left by a local wheel build must not queue its
            # repo folders as modules (measured 2026-12-14)
            if len(parts) == 2 and parts[1] == "__init__.py":
                top = parts[0]
            elif len(parts) == 1 and file.suffix == ".py":
                top = parts[0][:-3]
            else:
                continue
            module_distributions.setdefault(top, set()).add(dist_name)
            distribution_modules.setdefault(_norm(dist_name),
                                            set()).add(top)
    queue = list(SMOKE_MODULES) + ["PySide6", "shiboken6"]
    staged = set()
    seen_distributions = set()
    while queue:
        name = queue.pop(0)
        if name in staged:
            continue
        staged.add(name)
        mod = __import__(name)
        # PySide6 6.12 ships as a namespace package (no __init__.py, a
        # None __file__): the package directory itself stages as-is,
        # the single-file modules keep their one-file copy
        src = Path(mod.__file__) if mod.__file__ else None
        if src is None and getattr(mod, "__path__", None):
            _shutil.copytree(list(mod.__path__)[0], dest / name,
                             ignore=_shutil.ignore_patterns("__pycache__"))
            src = None
        elif src is not None and src.name == "__init__.py":
            _shutil.copytree(src.parent, dest / name,
                             ignore=_shutil.ignore_patterns("__pycache__"))
        else:
            _shutil.copy2(src, dest / src.name)
        # the module's own distribution requirements (skipping the
        # extras: the extras' key packages are SMOKE_MODULES seeds)
        for dist_name in module_distributions.get(name, ()):
            if dist_name in seen_distributions:
                continue
            seen_distributions.add(dist_name)
            try:
                requires = _meta_distribution(dist_name).requires or []
            except Exception:  # noqa: BLE001
                continue
            if _Requirement is None:
                continue
            for req_text in requires:
                try:
                    req = _Requirement(req_text)
                    if req.marker is not None and not req.marker.evaluate():
                        continue
                except Exception:  # noqa: BLE001
                    continue
                for dep in distribution_modules.get(_norm(req.name), ()):
                    if dep not in staged and dep not in queue:
                        queue.append(dep)


SMOKE_SCRIPT = """\
import json, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
app = QApplication([])
import sieve_tray_gui as gui
from sieve_tray_storage import Storage
td = tempfile.mkdtemp()
win = gui.MainWindow(storage=Storage(os.path.join(td, "h.db")))
keys = [d["key"] for d in gui.PAGE_DEFS]
out = {"rows": len(gui.PAGE_DEFS),
       "has_pack": "pack" in keys,
       "has_reply_check": "reply_check" in keys,
       "pages_registered": (hasattr(win, "pack_page")
                            and hasattr(win, "reply_page"))}
win.close()
print(json.dumps(out))
"""


def test_pk_t10_wheel_page_list(tmp_path):
    _require_qt()
    import shutil as _shutil
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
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
    # the engines and Qt travel from the running environment (the
    # smoke measures the wheel's own completeness, not the engines')
    staging = tmp_path / "staging"
    staging.mkdir()
    _stage_smoke_modules(staging)
    proc = subprocess.run(
        [str(py), "-c", SMOKE_SCRIPT],
        capture_output=True, text=True, cwd=str(tmp_path),
        env=dict(os.environ, PYTHONPATH=str(staging)))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["rows"] == 40
    assert out["has_pack"] is True
    assert out["has_reply_check"] is True
    assert out["pages_registered"] is True
