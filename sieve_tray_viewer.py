"""The offline HTML viewer: the in-app WebEngine surface.

``OfflineViewer`` renders an in-memory HTML string inside the
application: no external browser, no network, no local HTTP server,
no base URL, and a constraint set the component keeps itself -
JavaScript off, local-file and remote loads off, no context menu,
requests outside the component's own schemes refused by an
interceptor, downloads, new windows and printing off, and the
content-security-policy line inserted ahead of the caller's markup
(the one change the component makes to the markup).

The load path is one: the in-process scheme handler serves the
in-memory string, so a link click reaches the page hook and
``link_activated`` carries the link target while the page stays -
no navigation, no transition.  In-page anchors (``#...`` hrefs) are
rewritten onto a path of the component's scheme before the load, so a
click on them surfaces through the same signal instead of moving the
page (a same-page fragment jump would move the page before any hook
runs).

The scroll position rides over to the next document without any page
script: the load URL carries the fragment of a zero-size marker at
the last scroll offset, and the marker comes from the page's own
``scrollPosition`` signal - the rendered pages carry no script.

The scheme registration rides ``register_scheme``, which the
application startup calls ahead of ``QApplication`` (a late
registration leaves the scheme handler silent and the viewer's links
dead).  The WebEngine classes themselves load on the first viewer
construction - the application startup loads nothing.

One profile serves every viewer the process builds: the profile is
created on the first viewer construction and lives until the
application exits.  A profile per viewer would release the Chromium
backend while the tree teardown still holds the page (the QObject
children are destroyed in creation order, so the first-built profile
dies first) - the release-order abort the macOS runs died on
(Abort trap 6).  The viewers share the profile and differ by the
host token of their load urls; the scheme handler reads the token
and serves the owning viewer's bytes.  The page is the view's child,
so a viewer teardown takes the page with the view and never touches
the profile.

Where QtWebEngine cannot be imported, ``available`` is False and the
viewer renders nothing; the preview pane keeps its QTextBrowser in
that environment.
"""
from __future__ import annotations

import importlib.util
import re

from PySide6.QtCore import QBuffer, QIODevice, Qt, QTimer, QUrl, Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

CSP_META = ('<meta http-equiv="Content-Security-Policy" '
            'content="default-src \'none\'; style-src \'unsafe-inline\'; '
            'img-src data:;">')

VIEWER_SCHEME = b"sieve-viewer"

_RESTORE_ANCHOR = "pv-restore"

_HEAD_OPEN = re.compile(r"<head[^>]*>", re.IGNORECASE)
_BODY_OPEN = re.compile(r"<body[^>]*>", re.IGNORECASE)

# an in-page anchor href (#...) rides a path of the component's own
# scheme, so the click is a full navigation the page hook can refuse (a
# same-page fragment jump would move the page before any hook runs);
# the preview renderer escapes the markup it shows as text, so the
# pattern never reaches rendered code
_IN_PAGE_HREF = re.compile(r'(<a\b[^>]*?\bhref=)"#')
_ANCHOR_PATH = "/anchor#"

_RESTORE_MARKER = ('<span id="%s" style="position:absolute;left:0;'
                   'top:%%dpx;width:0;height:0"></span>' % _RESTORE_ANCHOR)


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


def register_scheme():
    """Register the in-process content scheme (idempotent).

    The registration must precede the application object: a late
    registration leaves the scheme handler silent and the viewer's
    links dead.  The application startup calls this ahead of
    ``QApplication``; the first viewer construction calls it again
    (the guard keeps one registration).
    """
    try:
        from PySide6.QtWebEngineCore import QWebEngineUrlScheme
        scheme = QWebEngineUrlScheme(VIEWER_SCHEME)
        scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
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


_WEBENGINE_CLASSES = False

# the process-wide profile and the per-viewer content providers: the
# handler reads the url's host token and serves the owning viewer's
# bytes, so one profile carries every viewer without a shared state
# between the documents (the profile never dies mid-process - a
# mid-run profile release is the macOS abort class)
_PROFILE = None
_SCHEME_HANDLER = None
_CONTENT_PROVIDERS = {}
_HOST_SEQ = 0


def _shared_profile():
    """The process-wide off-the-record profile, created once.

    The profile parents to the running application when one exists (it
    dies with the application, never mid-process) and stays
    module-owned otherwise.  The scheme handler and the download hold
    ride the profile once for every viewer the process builds.  The
    handler stays module-owned too: an unparented handler nothing
    holds would be collected and the scheme would go silent.
    """
    global _PROFILE, _SCHEME_HANDLER
    if _PROFILE is None:
        from PySide6.QtWidgets import QApplication
        parent = QApplication.instance()
        profile = QWebEngineProfile(parent)
        profile.downloadRequested.connect(_hold_download)
        _SCHEME_HANDLER = _ContentHandler()
        profile.installUrlSchemeHandler(VIEWER_SCHEME, _SCHEME_HANDLER)
        _PROFILE = profile
    return _PROFILE


def _hold_download(request):
    request.cancel()


def _next_host():
    """The next unique host token for a viewer's load urls."""
    global _HOST_SEQ
    _HOST_SEQ += 1
    return "v%d" % _HOST_SEQ


def _ensure_webengine_classes():
    """Load the WebEngine classes on the first viewer construction.

    The classes subclass the WebEngine types, so the imports ride the
    first call; the application object already exists by then (the
    viewer is built when the preview first shows, never at startup).
    """
    global _WEBENGINE_CLASSES
    if _WEBENGINE_CLASSES:
        return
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
            if nav_type == \
                    QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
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
        """Serve the owning viewer's in-memory HTML; no disk file.

        The request url's host token names the viewer the load rode
        (every viewer builds its loads on its own token), so one
        process-wide handler carries every viewer's documents without
        mixing them."""

        def requestStarted(self, job):  # noqa: N802
            provider = _CONTENT_PROVIDERS.get(job.requestUrl().host())
            data = provider() if provider is not None else b""
            buffer = QBuffer(self)
            buffer.setData(data)
            buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            job.reply(b"text/html; charset=utf-8", buffer)

    globals().update({
        "_OfflinePage": _OfflinePage,
        "_RequestBlocker": _RequestBlocker,
        "_ContentHandler": _ContentHandler,
        "QWebEngineView": QWebEngineView,
        "QWebEngineProfile": QWebEngineProfile,
        "QWebEngineSettings": QWebEngineSettings,
    })
    _WEBENGINE_CLASSES = True


class OfflineViewer(QWidget):
    """The read-only in-app HTML surface with its own constraint set.

    Callers render pages with ``set_html`` and receive link targets
    through ``link_activated``; the constraints and the scroll
    handling ride the component, not the caller.
    """

    link_activated = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = None
        self._page = None
        self._scheme_html = b""
        self._base_html = ""
        self._fragment_load = False
        # 2.36.0: the caller's own anchor (the help page's "open this
        # chapter" names one section): the load URL carries that
        # fragment and the browser brings the element with the id up
        self._named_fragment = None
        self._scroll_y = 0.0
        self._load_seq = 0
        self._load_in_flight = False
        self._load_settled = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        if not available():
            return
        _ensure_webengine_classes()
        register_scheme()
        profile = _shared_profile()
        self._host = _next_host()
        _CONTENT_PROVIDERS[self._host] = lambda: self._scheme_html
        host = self._host
        self.destroyed.connect(
            lambda *_: _CONTENT_PROVIDERS.pop(host, None))
        self._load_watch = QTimer(self)
        self._load_watch.setSingleShot(True)
        self._load_watch.timeout.connect(self._verify_load_took)
        # the view is built first and owns the page (the page rides the
        # view's destruction - a viewer teardown takes the page with the
        # view and never touches the process-wide profile)
        view = QWebEngineView(self)
        page = _OfflinePage(profile, view)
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
        page.loadStarted.connect(self._load_started)
        page.loadFinished.connect(self._load_finished)
        page.loadFinished.connect(self._apply_no_menu_policy)
        page.scrollPositionChanged.connect(self._remember_scroll)
        view.setPage(page)
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        layout.addWidget(view)
        self._view = view
        self._page = page

    def _hold_print(self, *_args):
        pass

    def _apply_no_menu_policy(self, *_args):
        """Keep the context menu closed on the render widget too.

        Every document load rebuilds the widget that receives the mouse
        events, so the policy follows it after each load.
        """
        if self._view is None:
            return
        proxy = self._view.focusProxy()
        if proxy is not None:
            proxy.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def _remember_scroll(self, position):
        """The last scroll offset, straight from the page's own
        signal (no script runs for this)."""
        self._scroll_y = float(position.y())

    def _load_started(self):
        """A navigation is on its way (the retry watch reads this, so
        an in-flight load is never replaced)."""
        self._load_in_flight = True

    def _load_finished(self, _ok):
        self._load_in_flight = False
        self._load_settled = True

    def set_html(self, html: str, fragment: str = None):
        """Render the in-memory HTML string through the in-process
        scheme handler - the load path the component owns, so link
        clicks reach the page hook while the page stays.

        The scroll position rides over: the load URL carries the
        fragment of the zero-size marker placed at the last scroll
        offset, and the pages carry no script.  Each load rides its own
        path, so a second render of the same document is a new document
        for the browser (an identical url would read as the same page
        and never load).

        ``fragment`` names one anchor id in the document instead: the
        load URL carries that fragment and the browser brings the
        element with the id up (the restore marker has no part there).
        The caller guarantees the id exists - a fragment without its
        element simply loads the document at the top.
        """
        if self._page is None:
            return
        text = insert_csp_meta(html or "")
        text = _IN_PAGE_HREF.sub(r'\1"' + _ANCHOR_PATH, text)
        self._base_html = text
        self._named_fragment = str(fragment) if fragment else None
        self._fragment_load = _BODY_OPEN.search(text) is not None
        self._load_settled = False
        self._start_load()

    def _start_load(self):
        """One load attempt: the in-memory string rides the handler,
        the path is new (a repeat of an identical url would read as the
        same page), and the scroll restore fragment rides when the
        document carries a body.  The marker is placed fresh on every
        attempt, so the stored base text never grows.  The url's host
        token names this viewer (the shared scheme handler reads the
        token and serves this viewer's bytes)."""
        scheme_name = VIEWER_SCHEME.decode()
        self._load_seq += 1
        self._load_in_flight = False
        if self._named_fragment:
            # the caller's own anchor: the served bytes stay as they
            # are and the fragment does the bringing-up
            self._scheme_html = self._base_html.encode("utf-8")
            url = "%s://%s/note-%d#%s" % (scheme_name, self._host,
                                          self._load_seq,
                                          self._named_fragment)
        elif self._fragment_load:
            offset = int(round(self._scroll_y))
            match = _BODY_OPEN.search(self._base_html)
            index = match.end()
            self._scheme_html = (self._base_html[:index]
                                 + _RESTORE_MARKER % offset
                                 + self._base_html[index:]).encode("utf-8")
            url = "%s://%s/note-%d#%s" % (scheme_name, self._host,
                                          self._load_seq, _RESTORE_ANCHOR)
        else:
            self._scheme_html = self._base_html.encode("utf-8")
            url = "%s://%s/note-%d" % (scheme_name, self._host,
                                       self._load_seq)
        self._page.load(QUrl(url))
        self._load_watch.start(100)

    def _verify_load_took(self):
        """The navigation either started or the same content rides
        again: a page freshly created inside a laid-out tree can eat
        its very first load (no loadStarted, no commit), so the viewer
        re-issues it - the path moves, the content stays, nothing in
        the page runs for this.  The page's own url is no judge here
        (it can report the requested address before the navigation is
        real); the loadStarted and loadFinished signals are."""
        if self._page is None:
            return
        try:
            self._page.url()
        except RuntimeError:
            return  # the page is already gone (a torn-down viewer)
        if self._load_settled or self._load_in_flight:
            return
        if self._load_seq < 50:
            self._start_load()
