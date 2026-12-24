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

# 2.41.0: the whole-suite local runs met an interpreter whose PySide6
# cannot load at all - the GUI extra not installed into the python the
# suite runs with, or a wheel whose native libraries the host cannot
# dlopen.  The test bodies already answer for that shape: _require_qt
# and the pytest.importorskip callers skip where a usable Qt is
# missing.  But a file whose PySide6 import line sits at column 0 dies
# before any body runs, the collector counts the file as an error, and
# the whole-suite run ends as "N errors during collection" before a
# single test executes.  The hook at the bottom of this file runs
# before each file imports and, where Qt is unusable here, skips the
# files whose real import chain raises - the suite degrades to skips,
# the rest of the tree still runs and still measures.  Where Qt works
# (every CI leg, the GUI venvs) the one-time probe succeeds and the
# hook answers nothing, so collection stays exactly as it was.
_IGNORE_STATE = {"checked": False, "broken": ()}


def _files_that_fail_to_import():
    """The test files whose real import chain raises in this
    interpreter, decided once in one subprocess.

    The probe imports the candidate modules with the repo root and the
    tests directory on sys.path - the same import the collector would
    perform - and reports the names that raise.  One process for the
    whole suite keeps the probe itself short; a probe that cannot run
    (or that times out) answers empty, so collection behaves exactly
    as before.  The candidates are the files whose source mentions the
    Qt-side modules at all; the import decides, so a file that only
    reads GUI sources as text still collects."""
    import json
    import os
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    markers = ("PySide6", "sieve_tray_gui", "sieve_tray_manual",
               "sieve_tray_editor", "sieve_tray_help",
               "from test_", "import test_")
    candidates = []
    for path in sorted((root / "tests").glob("test_*.py")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if any(marker in text for marker in markers):
            candidates.append(path.stem)
    if not candidates:
        return ()
    code = (
        "import importlib, json, sys\n"
        "names = json.loads(sys.argv[1])\n"
        "bad = []\n"
        "for name in names:\n"
        "    try:\n"
        "        importlib.import_module(name)\n"
        "    except Exception:\n"
        "        bad.append(name)\n"
        "print(json.dumps(bad))\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(root), str(root / "tests"), env.get("PYTHONPATH", "")])
    try:
        out = subprocess.run(
            [sys.executable, "-c", code, json.dumps(candidates)],
            capture_output=True, text=True, timeout=300, env=env,
            cwd=str(root), check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ()
    for line in reversed(out.stdout.splitlines()):
        line = line.strip()
        if line.startswith("["):
            try:
                return tuple(json.loads(line))
            except ValueError:
                return ()
    return ()


def pytest_ignore_collect(collection_path, config):
    """Skip, not error, the files this interpreter cannot import."""
    from pathlib import Path

    path = Path(collection_path)
    if not (path.name.startswith("test_") and path.suffix == ".py"):
        return None
    if not _IGNORE_STATE["checked"]:
        _IGNORE_STATE["checked"] = True
        try:
            import PySide6.QtWidgets  # noqa: F401
        except Exception:
            _IGNORE_STATE["broken"] = _files_that_fail_to_import()
    if path.stem in _IGNORE_STATE["broken"]:
        print("collection skip (this interpreter cannot import it): %s"
              % path.name, flush=True)
        return True
    return None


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

    The 2.31.0 main runs (macos-15 and ubuntu-24.04, run
    49788536364) caught the flush itself.  Both runners aborted
    (Fatal Python error: Aborted / exit 134) inside the forced
    deferred-delete right after a pane test whose page was still
    mid-reload - test_pane_update_keeps_the_scroll_position ends
    exactly as the reloaded document's restored offset lands, the
    update's own load riding behind it - and the stress run (the
    viewer suite repeated eight times in one session) reproduced the
    abort locally at a varying test boundary, every death on the
    flush's own line, never tied to one test.  The three mitigations
    before this one had given the flush loop turns ahead of it, but
    the destruction still landed inside one synchronous
    sendPostedEvents pass, and the render process's own work raced
    that pass.  The deletes ride real loop turns now: a running
    QEventLoop delivers the DeferredDelete events a bare pump never
    answers (both shapes measured in the venv), with the dispatcher's
    own turns between the destructions - the timers, the socket
    notifiers and the render process's messages land between the
    deletes the way every interactive close always rode - and the
    reclaim waits until the widgets are actually gone before it moves
    on.  The forced flush keeps its old job as the backstop for
    whatever a running loop somehow leaves alive.  One more move rides
    ahead of the close: every web view's page stops its load first,
    because a pane update test ends with the reloaded document's load
    or its scroll restore still in flight, and the destruction raced
    that load on both runners.
    """
    yield
    if QApplication is None:
        return
    app = QApplication.instance()
    if app is None:
        return
    from shiboken6 import isValid
    from PySide6.QtCore import QEvent, QEventLoop, QThread, QTimer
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
    # 2.41.0 (run 51302988256): a page left without its shutdown - the
    # older suites' shape - still owns live worker lanes, and the
    # reclaim's own loop turns fire the page's debounced timers, so a
    # lane can start while the deletion below is already queued.  The
    # page's destruction then lands inside the worker's run (a QThread
    # destroyed while running is undefined behavior) and the death
    # surfaces pages away from its cause - the property panel's
    # findings lane was the one caught dying at a later test's start.
    # The pending one-shot timers therefore stop first (a stopped
    # debounce never starts a lane behind the reclaim's back), and
    # every widget-owned thread finishes its run here, while its page
    # is still alive: the turns below hand the worker its result, the
    # thread its quit and the deferred delete its turn, and the
    # deletion only starts once nothing runs.  Bounded by the same
    # 5-second shape the page shutdowns use; a worker still stuck past
    # it rides the deletion as before.
    for widget in QApplication.topLevelWidgets():
        try:
            if not isValid(widget):
                continue
        except RuntimeError:
            continue
        for timer in widget.findChildren(QTimer):
            try:
                timer.stop()
            except RuntimeError:
                pass  # the wrapper's object is already gone
    for _ in range(500):
        running = []
        for widget in QApplication.topLevelWidgets():
            try:
                alive = isValid(widget)
            except RuntimeError:
                continue
            if not alive:
                continue
            for thread in widget.findChildren(QThread):
                try:
                    if isValid(thread) and thread.isRunning():
                        running.append(thread)
                except RuntimeError:
                    pass  # the wrapper's object is already gone
        if not running:
            break
        loop = QEventLoop()
        QTimer.singleShot(10, loop.quit)
        loop.exec()
    if QWebEngineView is not None:
        # every page stops while every window is still alive: a pane
        # update test ends with the reloaded document's load or its
        # scroll restore still in flight, and the destruction below
        # raced that load on the macOS and the Linux runner both (the
        # 2.31.0 finding).  The stopped load's loadFinished also
        # settles the viewer's own retry watch, so no stopped page
        # re-issues its load behind the reclaim's back.
        for view in QApplication.allWidgets():
            if isinstance(view, QWebEngineView):
                try:
                    view.stop()
                except RuntimeError:
                    pass  # the page is already gone
    ordinary = []
    web_windows = []
    for widget in QApplication.topLevelWidgets():
        if _contains_web_engine(widget):
            widget.close()
            web_windows.append(widget)
        else:
            widget.deleteLater()
            ordinary.append(widget)
    if web_windows:
        # the drain: real loop turns while every object is alive; a
        # bare pump delivers no DeferredDelete, so nothing dies here
        for _ in range(30):
            app.processEvents()
            QThread.msleep(10)
        for widget in web_windows:
            widget.deleteLater()

    def _alive(widget):
        try:
            return bool(isValid(widget))
        except RuntimeError:
            return False

    def _real_turns(watched, rounds):
        """Real loop turns until every watched widget is gone: a
        running loop delivers the DeferredDelete events a bare pump
        never answers, and the destruction lands inside the loop's own
        dispatch - the timers, the socket notifiers and the render
        process's messages take their turns between the deletes, the
        way every interactive close always rode.  Bounded by the
        rounds; the caller answers for what is still alive."""
        for _ in range(rounds):
            watched[:] = [widget for widget in watched if _alive(widget)]
            if not watched:
                return
            loop = QEventLoop()
            QTimer.singleShot(10, loop.quit)
            loop.exec()

    watched = ordinary + web_windows
    if watched:
        _real_turns(watched, 100)
        if any(_alive(widget) for widget in watched):
            # the backstop: the same synchronous flush the reclaim
            # always rode, for whatever a running loop somehow left
            # alive (the web windows are gone by now in the measured
            # shapes - the flush carries no web window any more)
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            _real_turns(watched, 100)
    # the render process exit rides in behind the view: let it land
    # while the loop still runs
    for _ in range(10):
        app.processEvents()
    gc.collect()
