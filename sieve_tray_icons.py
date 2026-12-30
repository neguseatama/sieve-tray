"""
sieve_tray_icons.py - the one-place icon layer.

Every on-screen icon comes from here: a closed vocabulary of names maps
to a single-color SVG path, and ``icon(name, size)`` renders that SVG
into a QIcon.  The SVGs travel as strings inside this module - no
external image file, no external load - so the frozen build and the
installed wheel resolve them the same way.  The strokes ride the text
colour the caller names (the window text by default), so the icons stay
readable on both the light and the dark palette and follow the theme on
the next draw.

The definitions (``ICON_PATHS``, ``svg_source``) are pure strings - the
distribution self-check reads them without Qt.  Only ``icon()`` touches
PySide6, imported inside the call so the CLI self-check runs on a core
install too.  Standard library only at import time, no network, no
randomness.
"""
from weakref import ref

import re

# The one-color line style every icon shares: a 24x24 viewBox, a 2px
# stroke with round caps, no fill.  The colour rides {color} so the
# same path draws on both palettes.
_SVG_HEAD = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
    'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
)

# The closed vocabulary: name -> the SVG body (the drawing itself).
# 31 page names (one per selectable sidebar page) and 7 action names
# (open / save / run / delete / search / stop / preview).
ICON_PATHS = {
    # -- pages ---------------------------------------------------------
    "start": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 10v11h14V10"/>'
             '<path d="M9 21v-6h6v6"/>',
    "gate": '<path d="M3 5h18l-7 8.5V19l-4 2.5v-8L3 5z"/>',
    "crowd": '<circle cx="8" cy="8" r="3"/>'
             '<path d="M3 20c0-3 2.5-5 5-5s5 2 5 5"/>'
             '<circle cx="17" cy="9" r="2.5"/>'
             '<path d="M15 20c0-2.5 1.5-4.5 4-4.5 1.5 0 2.5.5 3.5 1.5"/>',
    "mask": '<path d="M4 4l16 16"/>'
            '<path d="M10.6 5.1C11 5 11.5 5 12 5c5 0 8.5 4 10 7'
            '-.7 1.3-1.7 2.7-3 3.9M6.6 6.6C4.8 7.9 3.4 9.7 2 12'
            'c1.5 3 5 7 10 7 1.8 0 3.4-.5 4.8-1.3"/>',
    "doc": '<path d="M14 3H7a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h10a1 1 0 0 0 '
           '1-1V7l-4-4z"/><path d="M14 3v4h4"/><path d="M9 12h6"/>'
           '<path d="M9 16h6"/>',
    "cohort": '<rect x="3" y="4" width="7" height="16" rx="1"/>'
              '<rect x="14" y="4" width="7" height="16" rx="1"/>',
    "text": '<path d="M4 6h16"/><path d="M4 12h10"/><path d="M4 18h13"/>',
    "code": '<path d="M8 8l-4 4 4 4"/><path d="M16 8l4 4-4 4"/>'
            '<path d="M13.5 5.5l-3 13"/>',
    "audit": '<path d="M9 3h6v3H9z"/><path d="M5 6h14v15H5z"/>'
             '<path d="M9 13.5l2 2 4-4"/>',
    "table_diff": '<rect x="3" y="5" width="18" height="14" rx="1"/>'
                  '<path d="M3 10h18"/><path d="M9 10v9"/>'
                  '<path d="M15 10v9"/>',
    # 2.39.0 (the Compare Versions page): the two versions side by
    # side, the arrow reading old -> new.
    "compare_versions": '<rect x="3" y="5" width="7" height="14" rx="1"/>'
                        '<rect x="14" y="5" width="7" height="14" rx="1"/>'
                        '<path d="M10 12h3"/>'
                        '<path d="M11.5 10.5l1.5 1.5-1.5 1.5"/>',
    "rename": '<path d="M4 20l1-4L16 5l3 3L8 19l-4 1z"/>'
              '<path d="M13.5 7.5l3 3"/>',
    "clean": '<path d="M15 3l6 6-9 9H6v-6z"/><path d="M3 21h8"/>',
    "normalize": '<path d="M4 7h9"/><circle cx="17" cy="7" r="2"/>'
                 '<path d="M4 17h5"/><circle cx="13" cy="17" r="2"/>'
                 '<path d="M17 17h3"/>',
    "pdf": '<path d="M14 3H7a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h10a1 1 0 0 0 '
           '1-1V7l-4-4z"/><path d="M14 3v4h4"/>',
    "ocr": '<path d="M4 8V6a2 2 0 0 1 2-2h2"/><path d="M16 4h2a2 2 0 0 1 '
           '2 2v2"/><path d="M20 16v2a2 2 0 0 1-2 2h-2"/>'
           '<path d="M8 20H6a2 2 0 0 1-2-2v-2"/>'
           '<path d="M8 10h8"/><path d="M8 14h5"/>',
    "editor": '<path d="M12 20h9"/>'
              '<path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "notes": '<path d="M2 4h6a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H2z"/>'
             '<path d="M22 4h-6a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h7z"/>',
    # 2.40.0 (the Explore notes page): the magnifier over the note sheet
    "explore_notes": '<rect x="3" y="4" width="10" height="16" rx="1"/>'
                     '<path d="M6 9h4"/><path d="M6 13h4"/>'
                     '<circle cx="16" cy="12" r="4"/>'
                     '<path d="M19 15l3 3"/>',
    "pack": '<path d="M21 8v8l-9 5-9-5V8l9-5 9 5z"/>'
            '<path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>',
    "reply_check": '<rect x="3" y="5" width="18" height="14" rx="2"/>'
                   '<path d="M8 12l2.5 2.5L16 9"/>',
    "export_site": '<circle cx="12" cy="12" r="9"/>'
                   '<path d="M3 12h18"/>'
                   '<path d="M12 3c3 3.5 3 14 0 18"/>'
                   '<path d="M12 3c-3 3.5-3 14 0 18"/>',
    "slides": '<path d="M3 4h18"/><path d="M5 4v10h14V4"/>'
              '<path d="M12 14v4"/><path d="M8 21l4-3 4 3"/>',
    "attachments": '<path d="M21 12l-8.5 8.5a5 5 0 0 1-7-7L14 4'
                   'a3.5 3.5 0 0 1 5 5l-9 9a2 2 0 0 1-3-3l8-8"/>',
    "scratch": '<path d="M4 17l6-5-6-5"/><path d="M12 19h8"/>',
    "manifest": '<path d="M8 6h13"/><path d="M8 12h13"/>'
                '<path d="M8 18h13"/><path d="M4 6h.01"/>'
                '<path d="M4 12h.01"/><path d="M4 18h.01"/>',
    "draw": '<rect x="4" y="4" width="16" height="16" rx="3"/>'
            '<path d="M9 9v.01"/><path d="M15 15v.01"/>'
            '<path d="M15 9v.01"/><path d="M9 15v.01"/>'
            '<path d="M12 12v.01"/>',
    "probe": '<path d="M5 20v-6"/><path d="M11 20V8"/>'
             '<path d="M17 20V10"/><path d="M3 20h18"/>',
    "history": '<circle cx="12" cy="12" r="9"/>'
               '<path d="M12 7v5l3 3"/>',
    "sanitize_history": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9'
                        '-4.5-1-8-4-8-9V6l8-3z"/>'
                        '<path d="M8.5 11.5l2.5 2.5 4.5-4.5"/>',
    "manual": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>'
              '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15'
              'A2.5 2.5 0 0 1 6.5 2z"/>',
    # 2.53.0 (the Session & Memory page): the stored memory as the
    # three-disk stack - the records pile up one layer at a time, the
    # way the engine's decisions and checkpoints do.
    "memory": '<ellipse cx="12" cy="5" rx="8" ry="3"/>'
              '<path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/>'
              '<path d="M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7"/>',
    # -- actions -------------------------------------------------------
    "open": '<path d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10'
            'a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6z"/>',
    "save": '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11'
            'a2 2 0 0 1-2 2z"/><path d="M17 21v-8H7v8"/>'
            '<path d="M7 3v5h8"/>',
    "run": '<path d="M7 4l13 8-13 8V4z"/>',
    "delete": '<path d="M3 6h18"/><path d="M8 6V4h8v2"/>'
              '<path d="M19 6l-1 14H6L5 6"/>'
              '<path d="M10 11v6"/><path d="M14 11v6"/>',
    "search": '<circle cx="11" cy="11" r="7"/>'
              '<path d="M21 21l-4.5-4.5"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="1"/>',
    "preview": '<path d="M2 12c1.5-3 5-7 10-7s8.5 4 10 7c-1.5 3-5 7-10 7'
               'S3.5 15 2 12z"/><circle cx="12" cy="12" r="3"/>',
}

# The drawing elements a bundled icon may carry (the shapes the SVG
# spec renders): a name with none of them is a broken entry.
_DRAWING_RE = re.compile(
    r"<(?:path|rect|circle|line|polyline|polygon)\b")


# The fallback colour when no application palette exists yet (the
# light palette's own window text).
_FALLBACK_COLOR = "#1a2029"


def svg_source(name, color) -> str:
    """The full SVG document of one icon, drawn in ``color``.

    Pure strings - no Qt, so the distribution self-check reads it on
    every install.  An unknown name raises ``KeyError`` - the
    vocabulary is closed."""
    if name not in ICON_PATHS:
        raise KeyError(name)
    return _SVG_HEAD.format(color=color) + ICON_PATHS[name] + "</svg>"


def _window_text_color() -> str:
    """The palette's window text colour, or the light fallback."""
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QColor, QPalette
    app = QApplication.instance()
    if app is not None:
        color = app.palette().color(QPalette.ColorRole.WindowText)
        if color is not None and color.isValid():
            return color.name(QColor.HexRgb)
    return _FALLBACK_COLOR


def icon(name, size=16, color=None):
    """The non-empty QIcon of one name, rendered at ``size`` px.

    The SVG renders from the bundled string with QSvgRenderer - no
    external file is read.  The device pixel ratio of the primary
    screen rides the pixmap, so the icon stays crisp on scaled
    displays.  An unknown name raises ``KeyError``.  PySide6 imports
    inside the call: importing the module itself stays Qt-free."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QIcon, QPainter, QPixmap
    from PySide6.QtSvg import QSvgRenderer
    source = svg_source(
        name, _window_text_color() if color is None else color)
    source = source.encode("utf-8")
    renderer = QSvgRenderer(bytearray(source))
    screen = None
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        screen = app.primaryScreen()
    dpr = screen.devicePixelRatio() if screen is not None else 1.0
    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pixmap)


# The theme follow-up: every widget that received an icon through
# ``attach`` re-renders on ``refresh_all()`` - the next draw after a
# palette change carries the new window-text colour.  Weak refs keep
# the registry from pinning closed widgets.
_HOLDERS = []


def attach(widget, name, size=16, color=None):
    """Set an icon on ``widget`` and remember it for theme refreshes.

    Works on anything with ``setIcon`` (buttons, actions, line edits).
    The same icon comes back to the caller for widgets the caller also
    keeps its own handle on."""
    ico = icon(name, size, color)
    widget.setIcon(ico)
    _HOLDERS.append((ref(widget), name, size, color))
    return ico


def refresh_all() -> None:
    """Re-render every attached icon with the current palette colour.

    Call once per theme change (the next draw follows); dropped
    widgets fall out of the registry on their own.  A widget whose
    C++ object is already gone (a closed window still riding a
    reference somewhere) drops out too, instead of raising."""
    alive = []
    for holder, name, size, color in _HOLDERS:
        widget = holder()
        if widget is None:
            continue
        try:
            widget.setIcon(icon(name, size, color))
        except RuntimeError:
            continue
        alive.append((holder, name, size, color))
    _HOLDERS[:] = alive


def icon_names() -> tuple:
    """Every icon name in the closed vocabulary, sorted."""
    return tuple(sorted(ICON_PATHS))


def svg_has_drawing(name) -> bool:
    """Whether the name's SVG keeps a rendered shape (a path, a rect,
    a circle...).  Pure strings - the distribution self-check reads it
    without Qt; an unknown name raises ``KeyError``."""
    if name not in ICON_PATHS:
        raise KeyError(name)
    return _DRAWING_RE.search(ICON_PATHS[name]) is not None
