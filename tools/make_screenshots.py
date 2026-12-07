"""Generate the README screenshots offscreen (no user interaction).

2.9.0: one script for the whole set - the fourteen existing screens
(7 screens x ja/en) re-shot under the same conditions, plus the three
new screens (write notes / browse notes / masking).  2.10.0 adds the
write-notes page with the preview beside it (one shot per language).  The bundled
sample (samples/notes_sample, four notes) is opened through the
editor's own seeding, the run pumps the queued signal deliveries with
the test suite's 10 ms breath, and every image is an offscreen
widget.grab().

Conditions (the 2.2.0 offscreen set, kept): the main window at
960x640, the default (light) palette, one run per language, the page
shots grab the page widget itself.

Usage:  python tools/make_screenshots.py [--out docs/screenshots]
"""
import argparse
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

# the pages the README shows, in shooting order; the key is the page
# identifier, the shot name keeps the historical file names
PAGE_SHOTS = (
    ("crowd", "anonymize-tab"),
    ("manifest", "manifest-page"),
    ("draw", "draw-page"),
    ("clean", "clean-page"),
    ("normalize", "normalize-page"),
    ("table_diff", "table-diff-page"),
    ("mask", "mask-page"),
    ("editor", "editor-page"),
    ("notes", "notes-page"),
)

MAIN_WINDOW_SIZE = (960, 640)


def _pump(app, ready, limit=2000):
    """The test suite's pump: processEvents plus a 10 ms breath."""
    from PySide6.QtCore import QThread
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


def _tree_filled(page):
    return page._index is not None and page.tree.topLevelItemCount() > 0


def _notes_filled(page):
    return page.notes_totals_table.rowCount() > 0


def shoot(lang, out_dir, app):
    from sieve_tray_storage import Storage
    import sieve_tray_gui as gui

    tmp = Path(tempfile.mkdtemp(prefix="shots_%s_" % lang))
    win = gui.MainWindow(storage=Storage(str(tmp / "history.db")),
                         lang=lang)
    win.resize(*MAIN_WINDOW_SIZE)
    win.show()
    _pump(app, lambda: True)

    # the sample opened on the editor page: the seeding copies the
    # bundled four notes under the settings store, outside the tree
    editor_page = win.editor_page
    editor_page.open_sample()
    seeded = editor_page._settings_dir / "notes_sample"
    ok = _pump(app, lambda: _tree_filled(editor_page))
    if not ok:
        raise SystemExit("the editor index never arrived (%s)" % lang)
    editor_page.open_note_relpath("はじめに.md")
    _pump(app, lambda: editor_page.tabs.count() == 1)

    # the notes page observes the same seeded sample
    notes_page = win.notes_page
    notes_page.notes_input_edit.setText(str(seeded))
    notes_page.run_observe()
    ok = _pump(app, lambda: _notes_filled(notes_page))
    if not ok:
        raise SystemExit("the notes observation never arrived (%s)" % lang)
    notes_page.notes_input_edit.setText(str(seeded))

    # the whole window on the start page (the historical main-window
    # shot keeps the window in its start state)
    win.grab().save(str(out_dir / ("main-window-%s.png" % lang)))

    for key, name in PAGE_SHOTS:
        win._select_page(key)
        app.processEvents()
        # every registered page is the page object itself (the editor,
        # the notes page and the mask page included)
        page = win.pages.currentWidget()
        pix = page.grab()
        pix.save(str(out_dir / ("%s-%s.png" % (name, lang))))
        print("%s-%s.png %dx%d" % (name, lang, pix.width(), pix.height()))

    # 2.10.0: the write-notes page with the preview beside it - the
    # pane renders the sample's own links (the shot comes after the
    # plain editor-page shot, which keeps the preview off)
    win._select_page("editor")
    app.processEvents()
    editor_page._act_preview_side.trigger()
    _pump(app, lambda: editor_page.preview_pane._links)
    pix = win.pages.currentWidget().grab()
    pix.save(str(out_dir / ("editor-preview-%s.png" % lang)))
    print("editor-preview-%s.png %dx%d" % (lang, pix.width(), pix.height()))

    win.editor_page.shutdown_thread()
    win.notes_page.shutdown_thread()
    win.mask_page.shutdown_thread()
    win.close()


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(REPO / "docs" / "screenshots"))
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    for lang in ("ja", "en"):
        print("== %s ==" % lang)
        shoot(lang, out_dir, app)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
