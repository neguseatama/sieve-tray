"""
sieve_tray_canvases.py - the pure decision layer of the 2.45.0
canvas lanes.

The Explore notes screen's canvas tab reads the vault's `.canvas`
files only through the Sieve Notes 0.35.0 canvas lanes: the listing
(``canvases``), the one canvas's read (`open_note`) and its draw
(`render_canvas`).  The editor page's preview draws a note's
`![[x.canvas]]` embeds the engine's own export draws them: a paragraph
that carries nothing but one canvas embed renders the figure form, an
embed inside a longer paragraph keeps the file-name form, and a render
that carries an error word keeps that form too (the engine's own
--diagrams treatment).  This module imports no Qt, so every decision
below is testable without a QApplication.

Every value it returns is a verbatim piece of a sieve_notes public
return value or a mechanical reshape of one - it never re-decides an
engine verdict and never adds a word to the engine's closed
vocabularies.  Nothing here writes: the original `.canvas` bytes are
read and never touched.
"""

import re
import unicodedata

import sieve_notes
import sieve_tray_diagrams as diagrams

# the engine's own solo-embed shape (0.35.0: a paragraph that carries
# nothing but one `.canvas` embed renders the figure form - a figure
# inside a <p> would not be valid HTML, an embed inside a longer
# paragraph keeps the link form)
SOLO_EMBED_RE = re.compile(r"!\[\[([^\]]*)\]\]")


def _fold_key(text):
    """The engine's own match key (the engine docstring's words: NFC
    and case-insensitive)."""
    return unicodedata.normalize("NFC", str(text)).casefold()


def _lang_word(lang):
    """The engine's two-language words read one word each."""
    return "en" if lang == "en" else "ja"


def canvas_listing(vault):
    """The vault's `.canvas` listing rows (the engine's ``canvases``
    lane verbatim): one row per canvas in the walk's own order - the
    vault-relative ``path``, the ``nodes``, ``edges``, ``files`` (the
    ``file`` nodes) and ``missing`` counts, and the ``status`` (``ok``,
    or the engine's first error word, or the engine's read reason).  A
    broken listing answers the engine's own error word and no rows."""
    result = sieve_notes.list_canvases(str(vault))
    if result.get("error") is not None:
        return {"rows": [], "totals": {}, "error": str(result["error"])}
    return {"rows": list(result.get("canvases") or []),
            "totals": dict(result.get("totals") or {}),
            "error": None}


def canvas_status_key(word):
    """The i18n key of one listing row's status word, or ``None`` when
    the word shows as it is: a word the engine's canvas error tuple
    carries rides the diagram words' table (誤りは名前で), a read
    reason rides the skipped-file words' table, ``ok`` and any other
    word keep the engine's own spelling."""
    word = str(word or "")
    if word in sieve_notes.CANVAS_ERROR_WORDS:
        return "diagram_error_" + word
    if word in sieve_notes.SKIP_REASONS:
        return "notes_skip_" + word
    return None


def canvas_detail(vault, rel, lang="ja"):
    """One canvas's preview payload, read off the engine's own lanes:
    the engine's ``open_note`` reads the file (nothing is written, a
    file that must not read carries the engine's own reason word), the
    engine's ``render_canvas`` draws it against the vault.  Returns
    ``error`` (the read lane's own word, or ``None``), the render's
    ``svg`` (``None`` when an error word stopped the draw), its
    ``errors`` and ``notices`` verbatim and the svg tag's own ``width``
    and ``height``."""
    opened = sieve_notes.open_note(str(vault), str(rel))
    if opened.get("error") is not None:
        return {"error": str(opened["error"]), "svg": None,
                "errors": [], "notices": [], "width": 0.0, "height": 0.0}
    if opened.get("mode") == "read_only":
        return {"error": str(opened.get("reason") or ""), "svg": None,
                "errors": [], "notices": [], "width": 0.0, "height": 0.0}
    result = sieve_notes.render_canvas(opened.get("text") or "",
                                       vault=str(vault),
                                       lang=_lang_word(lang))
    svg = result.get("svg")
    width, height = diagrams.svg_size(svg or "")
    return {"error": None, "svg": svg,
            "errors": list(result.get("errors") or []),
            "notices": list(result.get("notices") or []),
            "width": width, "height": height}


def canvas_object_name(entry):
    """The node or edge piece of one canvas error or notice entry (the
    engine's own result lines' shape: ``node <id>`` or ``edge <id>``,
    the 1-based index when the object carries none, and nothing for a
    whole-canvas word)."""
    kind = entry.get("kind")
    if kind not in ("node", "edge"):
        return ""
    object_id = entry.get("id")
    if object_id is None:
        object_id = entry.get("index")
    return "%s %s" % (kind, object_id)


def canvas_detail_rows(detail, lang):
    """The ``(name, piece)`` rows the detail pane shows: the errors'
    and the notices' own names (the diagram words' table) with the
    engine's own node or edge piece beside them, in the render's own
    order."""
    rows = []
    for entry in detail.get("errors") or []:
        rows.append((diagrams.error_name(lang, str(entry.get("word"))),
                     canvas_object_name(entry)))
    for entry in detail.get("notices") or []:
        rows.append((diagrams.notice_name(lang, str(entry.get("kind"))),
                     "node %s" % entry.get("id")))
    return rows


def resolve_canvas_rel(name, index):
    """The vault-relative path one embed name answers, or ``None``: the
    engine's own attachment matching applied to the engine's own
    attachment listing.  The alias and the fragment drop first (the
    engine's own classify), a name that does not end in ``.canvas`` is
    not a canvas embed at all, a name that carries a folder matches the
    folded path (exact first, then a suffix at a component boundary), a
    bare name matches the folded file name, and anything but exactly
    one answer - no hit, or two same-named canvases - keeps the embed's
    file-name form."""
    if index is None:
        return None
    target = str(name).split("|", 1)[0].split("#", 1)[0].strip()
    if not target or not target.lower().endswith(".canvas"):
        return None
    paths = index.attachment_paths()
    key = _fold_key(target)
    if "/" in target:
        hits = [p for p in paths if _fold_key(p) == key]
        if not hits:
            hits = [p for p in paths
                    if _fold_key(p).endswith("/" + key)]
    else:
        hits = [p for p in paths
                if _fold_key(p.rsplit("/", 1)[-1]) == key]
    if len(hits) == 1:
        return hits[0]
    return None


def canvas_embed_figure(vault, rel, lang="ja", scale=1.0, color="#22262b"):
    """The preview figure of one vault canvas: the engine's own read
    (``open_note``) and draw (``render_canvas``), the svg's own
    ``currentColor`` swapped for the sheet's text color, the pixels
    carried through the screen's scale.  A render that carries an error
    word answers ``None`` - the embed keeps the file-name form (the
    engine's own ``--diagrams`` treatment).  ``caption`` carries the
    engine's own missing-file note word when the render carries
    notices."""
    opened = sieve_notes.open_note(str(vault), str(rel))
    if opened.get("error") is not None \
            or opened.get("mode") == "read_only" \
            or not opened.get("text"):
        return None
    result = sieve_notes.render_canvas(opened["text"], vault=str(vault),
                                       lang=_lang_word(lang))
    raw_svg = result.get("svg") or ""
    if result.get("errors"):
        return None
    width, height = diagrams.svg_size(raw_svg)
    pixels_w, pixels_h = diagrams.figure_pixels(width, height, scale)
    notices = list(result.get("notices") or [])
    caption = None
    if notices:
        caption = sieve_notes.CANVAS_WORDS["note"][_lang_word(lang)] \
            % len(notices)
    return {"svg": diagrams.replace_current_color(raw_svg, color),
            "width": pixels_w, "height": pixels_h,
            "alt": diagrams.aria_word(raw_svg), "caption": caption}


def canvas_insert_choices(index):
    """The choices the canvas embed's picker offers: the vault's own
    `.canvas` paths of the engine's attachment listing, in the
    listing's own ascending order (no index, or a vault without
    canvases, answers none)."""
    if index is None:
        return ()
    return tuple(p for p in index.attachment_paths()
                 if str(p).lower().endswith(".canvas"))


def canvas_embed_figures(vault, index, names, lang="ja", scale=1.0,
                         color="#22262b"):
    """The canvas figures one note's embeds draw: one entry per name
    that resolves to exactly one vault canvas (the engine's own
    matching) and renders without an error word, keyed by the name as
    written.  A name the vault answers no single canvas for - and a
    canvas the engine refuses - stays out, so the embed keeps the
    file-name form."""
    figures = {}
    for name in dict.fromkeys(str(n) for n in names or []):
        rel = resolve_canvas_rel(name, index)
        if rel is None:
            continue
        figure = canvas_embed_figure(vault, rel, lang, scale, color)
        if figure is not None:
            figures[name] = figure
    return figures
