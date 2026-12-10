"""The offline HTML viewer trial (the in-app WebEngine prototype).

``OfflineViewer`` renders an in-memory HTML string inside the
application: no local HTTP server, no base URL, and a constraint set
the component keeps itself - JavaScript off, local-file and remote
loads off, no context menu, requests outside the component's own
schemes refused by an interceptor, downloads, new windows and
printing off, and the content-security-policy line inserted ahead of
the caller's markup (the one change the component makes to the
markup).

The link behavior carries the trial's measurement.  With ``set_html``
the page loads as a ``data:`` URL, Chromium refuses top-level
navigations away from data: pages before any Qt hook runs, and the
refusal replaces the displayed content with an empty blocked page -
so the viewer holds the mouse clicks back on that path and the page
stays.  ``set_html_via_scheme`` serves the same in-memory string
through the in-process scheme handler; there the click reaches the
page hook and ``link_activated`` carries the link target while the
page stays.  Both halves are pinned by the trial tests.

Where QtWebEngine cannot be imported, ``available`` is False and the
viewer renders nothing.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

from PySide6.QtCore import QBuffer, QEvent, QIODevice, Qt, QUrl, Signal
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

CSP_META = ('<meta http-equiv="Content-Security-Policy" '
            'content="default-src \'none\'; style-src \'unsafe-inline\'; '
            'img-src data:;">')

VIEWER_SCHEME = b"sieve-viewer"

_HEAD_OPEN = re.compile(r"<head[^>]*>", re.IGNORECASE)


def insert_csp_meta(html: str) -> str:
    """Return the HTML with the CSP line as the first thing in <head>.

    An HTML without a head tag gets the line ahead of everything else;
    everything the caller wrote stays byte-for-byte after the line.
    """
    text = html or ""
    match = _HEAD_OPEN.search(text)
    if match is None:
        return CSP_META + text
    index = match.end()
    return text[:index] + CSP_META + text[index:]


def _register_scheme():
    """Register the in-process content scheme, once, before any profile.

    A late or duplicate registration leaves the default load path
    untouched, so the guard swallows the failure.
    """
    try:
        from PySide6.QtWebEngineCore import QWebEngineUrlScheme
        scheme = QWebEngineUrlScheme(VIEWER_SCHEME)
        scheme.setFlags(QWebEngineUrlScheme.Flag.SecureScheme)
        QWebEngineUrlScheme.registerScheme(scheme)
    except Exception:
        pass


def available() -> bool:
    """True when QtWebEngine imports in this environment."""
    try:
        importlib.import_module("PySide6.QtWebEngineCore")
        importlib.import_module("PySide6.QtWebEngineWidgets")
    except Exception:
        return False
    return True


_register_scheme()

_WEBENGINE_READY = available()

if _WEBENGINE_READY:
    from PySide6.QtWebEngineCore import (
        QWebEnginePage,
        QWebEngineProfile,
        QWebEngineSettings,
        QWebEngineUrlRequestInterceptor,
        QWebEngineUrlSchemeHandler,
    )
    from PySide6.QtWebEngineWidgets import QWebEngineView

    class _OfflinePage(QWebEnginePage):
        """The page that refuses in-page navigation and reports links."""

        link_requested = Signal(str)

        def acceptNavigationRequest(self, url, nav_type, is_main_frame):  # noqa: N802
            if nav_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
                self.link_requested.emit(url.toString())
                return False
            return True

        def createWindow(self, _window_type):  # noqa: N802
            return None

    class _RequestBlocker(QWebEngineUrlRequestInterceptor):
        """Refuse every request outside the component's own schemes."""

        _allowed = frozenset({"data", "about", VIEWER_SCHEME.decode()})

        def interceptRequest(self, info):  # noqa: N802
            if info.requestUrl().scheme() not in self._allowed:
                info.block(True)

    class _ContentHandler(QWebEngineUrlSchemeHandler):
        """Serve the owning viewer's in-memory HTML; no disk file."""

        def __init__(self, provider, parent=None):
            super().__init__(parent)
            self._provider = provider

        def requestStarted(self, job):  # noqa: N802
            buffer = QBuffer(self)
            buffer.setData(self._provider())
            buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            job.reply(b"text/html; charset=utf-8", buffer)


class OfflineViewer(QWidget):
    """The read-only in-app HTML surface with its own constraint set.

    Callers render pages with ``set_html`` (or the measured scheme
    path) and receive link targets through ``link_activated``; the
    constraints ride the component, not the caller.
    """

    link_activated = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = None
        self._page = None
        self._scheme_html = b""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        if not _WEBENGINE_READY:
            return
        profile = QWebEngineProfile(self)
        profile.downloadRequested.connect(self._hold_download)
        self._handler = _ContentHandler(lambda: self._scheme_html, profile)
        profile.installUrlSchemeHandler(VIEWER_SCHEME, self._handler)
        page = _OfflinePage(profile, self)
        page.setUrlRequestInterceptor(_RequestBlocker(page))
        settings = page.settings()
        attributes = QWebEngineSettings.WebAttribute
        settings.setAttribute(attributes.JavascriptEnabled, False)
        settings.setAttribute(attributes.JavascriptCanOpenWindows, False)
        settings.setAttribute(attributes.JavascriptCanAccessClipboard, False)
        settings.setAttribute(attributes.LocalContentCanAccessRemoteUrls,
                              False)
        settings.setAttribute(attributes.LocalContentCanAccessFileUrls,
                              False)
        settings.setAttribute(attributes.PluginsEnabled, False)
        settings.setAttribute(attributes.PdfViewerEnabled, False)
        settings.setAttribute(attributes.ErrorPageEnabled, False)
        settings.setAttribute(attributes.FullScreenSupportEnabled, False)
        page.printRequested.connect(self._hold_print)
        page.link_requested.connect(self.link_activated)
        view = QWebEngineView(self)
        view.setPage(page)
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        layout.addWidget(view)
        self._view = view
        self._page = page
        self._guard_target = None
        page.loadFinished.connect(self._attach_input_guard)

    def _hold_download(self, request):
        request.cancel()

    def _hold_print(self, *_args):
        pass

    def _attach_input_guard(self, *_args):
        """Point the click guard at the current render widget.

        Every document load rebuilds the widget that receives the mouse
        events, so the guard follows it (and the context-menu policy
        rides along).  The guard watches one object, so its filter
        always runs in the GUI thread.
        """
        if self._view is None:
            return
        if self._guard_target is not None:
            try:
                self._guard_target.removeEventFilter(self)
            except RuntimeError:
                pass  # the previous render widget is already gone
        proxy = self._view.focusProxy()
        if proxy is None:
            self._guard_target = None
            return
        proxy.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        proxy.installEventFilter(self)
        self._guard_target = proxy

    def eventFilter(self, obj, event):  # noqa: N802
        """Hold the left clicks of the data: load path back.

        Chromium refuses top-level navigations away from data: pages
        and replaces the content with its blocked marker; holding the
        clicks back keeps the displayed page in place on that path.
        The scheme path needs no protection - the page hook refuses
        the navigation itself and the page stays.
        """
        if event.type() not in (QEvent.Type.MouseButtonPress,
                                QEvent.Type.MouseButtonRelease,
                                QEvent.Type.MouseButtonDblClick):
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False
        if self._page is None or self._page.url().scheme() != "data":
            return False
        return True

    def set_html(self, html: str):
        """Render the in-memory HTML string (setHtml, no base URL)."""
        if self._page is None:
            return
        self._page.setHtml(insert_csp_meta(html or ""))

    def set_html_via_scheme(self, html: str):
        """Render the same in-memory string through the in-process
        scheme handler, so link clicks reach the page hook.

        The trial's measured alternative to the data: load path; no
        server and no disk file ride it.
        """
        if self._page is None:
            return
        self._scheme_html = insert_csp_meta(html or "").encode("utf-8")
        self._page.load(QUrl(VIEWER_SCHEME.decode() + ":///note"))


def _fixed_sample_html() -> str:
    """The fixed sample page shared with the trial tests (tests/)."""
    source = Path(__file__).resolve().parent / "tests" / "fixed_viewer_html.py"
    if not source.exists():
        return ("<html><body><p>The fixed sample page ships with the "
                "repository tree; this installation carries none.</p>"
                "</body></html>")
    spec = importlib.util.spec_from_file_location("fixed_viewer_html",
                                                  source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.FIXED_HTML


class TrialViewerDialog(QDialog):
    """The development dialog of the trial: the fixed sample page in
    the offline viewer, outside the public menus, present only with
    the trial environment variable set."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Offline viewer (trial)")
        self.resize(560, 480)
        layout = QVBoxLayout(self)
        self.viewer = OfflineViewer(self)
        layout.addWidget(self.viewer, 1)
        self.link_label = QLabel("link: (none)", self)
        layout.addWidget(self.link_label)
        self.viewer.link_activated.connect(self._show_link)
        self.viewer.set_html(_fixed_sample_html())

    def _show_link(self, target: str):
        self.link_label.setText("link: " + target)
