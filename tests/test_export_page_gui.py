"""The export page's stale-result rule at the GUI level: a shown
check result dies with the next choice change even when the digest
slot is already empty (the integration run's report), while the empty
page before the first check stays silent."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from test_ex_2_13_0 import _export_window, _set_out_dir
from test_ex_2_18_0 import _write_vt
from test_notes_page_gui import _pump
from test_rn_2_12_0 import _click, _click_box, _pairs, _require_qt


def test_stale_result_dies_on_choice_change(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui  # noqa: F401  (the QApplication window)
    from PySide6.QtWidgets import QApplication
    from sieve_tray_i18n import tr
    app = QApplication.instance() or QApplication([])
    vault = _write_vt(tmp_path / "vault")
    win = _export_window(tmp_path, vault)
    page = win.export_site_page
    out = tmp_path / "site"
    try:
        # before the first check the page is empty and stays silent:
        # the choice change stores the setting and shows no stale line
        page.export_site_vault_edit.setText(str(vault))
        _click_box(app, page.export_site_tag_pages_cb)
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_status_label.text() == ""

        # the check runs and the table carries the tag-page count
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        assert page.export_site_result_table.rowCount() > 0
        _set_out_dir(app, page, monkeypatch, out)
        assert page.export_site_run_button.isEnabled()

        # the integration run's state: the digest slot empty while the
        # rows still show.  The shown rows are a check's result on
        # their own, so the next choice change voids them too: the
        # table empties, the export waits, one line says so
        page._preview_sha256 = None
        _click_box(app, page.export_site_date_pages_cb)
        assert page.export_site_result_table.rowCount() == 0
        assert page.export_site_run_button.isEnabled() is False
        assert page.export_site_status_label.text() == \
            tr("ja", "export_site_preview_stale")

        # the next check brings the table back with both page kinds
        _click(app, page.export_site_confirm_button)
        assert _pump(lambda: page.export_site_confirm_button.isEnabled())
        rows = dict(_pairs(page.export_site_result_table))
        assert rows[tr("ja", "export_site_tag_pages")] == "2"
        assert rows[tr("ja", "export_site_date_pages")] == "0"
        assert page.export_site_run_button.isEnabled()
    finally:
        win.close()
