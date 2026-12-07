"""The 2.9.1 tests (MW-T10 .. MW-T11): the open lanes run through the
real signal emissions.

2.9.0 shipped the open lanes with optional path parameters wired to
clicked / triggered, which hand their checked boolean (False) into
any slot that can accept one argument - the handler received
path=False, skipped the dialog and died on Path(False) before
anything could show (the packaged app has no stderr, so the button
just did nothing).  The 2.9.0 pins called the handlers from Python
with a real path, so the emission never ran; these tests click and
trigger the real signals with the dialogs stubbed - the same
headless-safe shape as the editor page tests (no clock reads, no
modal exec inside a tested flow).
"""

from sieve_tray_storage import Storage
from test_v1_4_scan import _require_qt
from test_editor_page_gui import _pump, _shell_gone


# ===========================================================================
# MW-T10 - the write page's "Open File..." lanes (the button, the
# File-menu action and its OS-standard shortcut behind it) run their
# dialog through the real clicked / triggered emissions, and a real
# path still skips the dialog (the direct-call lane keeps its shape).
# ===========================================================================

def test_mw_t10_open_lanes_emit_real_signals(tmp_path, monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication
    import sieve_notes
    import sieve_tray_gui as gui
    from sieve_tray_gui import EditorPage
    app = QApplication.instance() or QApplication([])
    vault = tmp_path / "vault"
    vault.mkdir()
    sieve_notes.write_vault_files(vault, {"a.md": "# a\n"})
    storage = Storage(str(tmp_path / "history.db"))
    page = EditorPage("ja", storage)
    page._recovery_timer.stop()
    page._set_vault(vault)
    assert _pump(lambda: page._index is not None
                 and page.tree.topLevelItemCount() > 0)
    assert _pump(lambda: _shell_gone(page))
    opened = []

    def _dialog(*_a, **_kw):
        opened.append(1)
        return (str(vault / "a.md"), "")

    monkeypatch.setattr(gui.QFileDialog, "getOpenFileName",
                        staticmethod(_dialog))
    try:
        # -- the button: the real clicked emission opens the tab
        page.open_file_button.click()
        assert opened, "the dialog guard never ran"
        widget = page._current_editor()
        assert widget is not None and widget.relpath == "a.md"
        assert page.tabs.count() == 1
        # -- the menu action (the OS-standard shortcut rides it): the
        # same note never opens twice
        page._act_open_file.trigger()
        assert page.tabs.count() == 1
        # -- a real path still skips the dialog (the direct-call lane)
        page.open_note_file(str(vault / "a.md"))
        assert page.tabs.count() == 1
    finally:
        page.shutdown_thread()
        page.close()


# ===========================================================================
# MW-T11 - the masking page's PNG button runs through the real clicked
# emission and reaches the region editor; the direct-call lane (the
# drop) still skips the file dialog.  The region editor rides a stub
# that records the path and rejects, so nothing runs the engine.
# ===========================================================================

def test_mw_t11_image_button_click_reaches_the_dialog(tmp_path,
                                                      monkeypatch):
    _require_qt()
    from PySide6.QtWidgets import QApplication, QDialog
    import sieve_tray_gui as gui
    from sieve_tray_gui import MaskPage
    app = QApplication.instance() or QApplication([])
    png = tmp_path / "picture.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n")
    calls = []

    class _EditorStub(QDialog):
        def __init__(self, image_path, lang, parent=None):
            super().__init__(parent)
            calls.append(image_path)

        def exec(self):
            return QDialog.Rejected

    storage = Storage(str(tmp_path / "mask.db"))
    page = MaskPage("en", storage)
    try:
        monkeypatch.setattr(gui, "ImageRegionEditorDialog", _EditorStub)
        monkeypatch.setattr(
            gui.QFileDialog, "getOpenFileName",
            staticmethod(lambda *a, **k: (str(png), "")))
        # -- the real clicked emission reaches the region editor with
        # the picked path (2.9.0 delivered False here)
        page.mask_image_btn.click()
        assert calls == [str(png)]
        # -- a real path still skips the file dialog (the drop lane)
        page.run_image_masking(str(png))
        assert calls == [str(png), str(png)]
    finally:
        page.shutdown_thread()
        page.deleteLater()
