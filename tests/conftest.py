"""One QApplication for the whole pytest process.

Each GUI test module creates and destroys its own module-scoped
QApplication. Re-creating a QApplication after destroying the previous
one leaves the macOS cocoa event dispatcher in an inconsistent state,
and the first test that actually pumps the event loop
(test_sanitize_thread_affinity) segfaults in sendPostedEvents /
activateTimers. Holding a single session-scoped instance keeps every
module's `QApplication.instance()` returning the same app, so no second
QApplication is ever created and none is destroyed. Test modules stay
unchanged.
"""

import gc
import sys

import pytest

# Acceptance runs use `python -m pytest`, which puts the repo root on
# sys.path; importing sieve_crowd from the tree then writes __pycache__
# into the working copy. Stop test runs from leaving bytecode caches.
sys.dont_write_bytecode = True

try:
    from PySide6.QtWidgets import QApplication
except ImportError:          # non-GUI runs (e.g. CI without gui extra)
    QApplication = None


@pytest.fixture(scope="session", autouse=True)
def _single_qapplication():
    if QApplication is None:
        yield None
        return
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    QWebEngineView = None


def _contains_web_engine(widget) -> bool:
    if QWebEngineView is None or widget is None:
        return False
    if isinstance(widget, QWebEngineView):
        return True
    return bool(widget.findChildren(QWebEngineView))


@pytest.fixture(autouse=True)
def _reclaim_widgets_between_tests():
    """Reclaim every test's top-level widgets between tests.

    Found by the 2.0.0 acceptance run (r3, 2026-11-09): the GUI
    fixtures only win.close(), pytest keeps the fixture values alive
    for the whole session, and one MainWindow tree is ~250 widgets -
    so the session accumulated 5,500 widgets and 44 top-level windows
    by test 147, where the first heavy event-pumping test
    (test_sanitize_thread_affinity) segfaulted on macOS inside
    processEvents (the v0.6 crash class, back through a different
    door).  Deliver pending events while the current test's widgets
    are still alive, then delete every top-level widget, flush the
    deferred deletes and collect, so nothing accumulates across the
    session.

    The 2.27.0 acceptance run found the WebEngine side of the same
    mechanism.  The first flush that deletes a WebEngine window after
    a pane click test aborted macOS inside the forced deferred-delete
    (Abort trap: 6 / exit 134), and the first workaround - close the
    WebEngine windows and never delete them - let their trees
    accumulate until the session guard failed on all three OSes
    (1,826 widgets alive at one test start).  A WebEngine window
    therefore leaves in three moves now: the focus leaves the render
    widget, the window closes, and the page's click work and the
    compositor get real loop turns while every object is still alive
    (a bare pump delivers no DeferredDelete, so nothing dies in the
    drain) - then the same forced flush the ordinary windows always
    rode deletes them all, and a few more pumps let the render process
    exit land while the loop still runs.

    The 2.30.0 main run (macos-15) caught the ordinary door of the
    same mechanism.  test_pv_t05_preview_modes is the editor suite's
    first pane-click test, its pages carry the plain QTextBrowser
    surface (no WebEngine view inside), so its two closed pages and
    the menus the in-page menu bar owns left the flush with no web
    window and rode the raw order - the deleteLater batch and the
    forced deferred-delete with no loop turn in between, and no focus
    clear (the 2.27.0 move guarded the WebEngine windows alone) - and
    the flush aborted macOS (Abort trap: 6 / exit 134) the same way
    the render-widget door did.  The focus therefore leaves whatever
    the test left it on ahead of every deletion move, and the
    ordinary deletes take live loop turns before the forced flush -
    the same order the WebEngine windows always rode.
    """
    yield
    if QApplication is None:
        return
    app = QApplication.instance()
    if app is None:
        return
    from PySide6.QtCore import QEvent, QThread
    app.processEvents()
    # the focus leaves whatever the test left it on - a pane click
    # leaves it inside a tree the flush below is about to destroy, and
    # the destruction raced that focus on macOS (the 2.27.0 finding;
    # the 2.30.0 run caught the same race on the plain pane door) -
    # so it moves out now, while every tree is still alive
    focused = QApplication.focusWidget()
    if focused is not None:
        focused.clearFocus()
        app.processEvents()
    deleted = False
    web_windows = []
    for widget in QApplication.topLevelWidgets():
        if _contains_web_engine(widget):
            widget.close()
            web_windows.append(widget)
        else:
            widget.deleteLater()
            deleted = True
    if web_windows:
        # the drain: real loop turns while every object is alive; a
        # bare pump delivers no DeferredDelete, so nothing dies here
        for _ in range(30):
            app.processEvents()
            QThread.msleep(10)
        for widget in web_windows:
            widget.deleteLater()
        deleted = True
    if deleted:
        # the ordinary deletes take the live turns the web windows
        # always rode: the pending hides, the child destruction
        # notices and the platform's own teardown work land while
        # every object is still alive, ahead of the forced flush (the
        # 2.30.0 macOS run caught that flush destroying a pane-click
        # test's closed pages with no turn in between)
        for _ in range(6):
            app.processEvents()
            QThread.msleep(10)
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    # the render process exit rides in behind the view: let it land
    # while the loop still runs
    for _ in range(10):
        app.processEvents()
    gc.collect()
