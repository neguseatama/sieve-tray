"""sieve_tray_diagrams.py — the diagram lane of Sieve Tray: the
preview's figure markup, the SVG the save writes, and the export's
failed-diagram rows.

The same contract as the other pure layers: every value the surfaces
show is a verbatim piece of a sieve_notes public return value - the
``render_mermaid`` and ``render_chart`` shapes (svg, notices, errors,
nodes, edges, tasks, sections, entities, relations, points, series),
the fixed words of ``MERMAID_WORDS`` and ``CHART_WORDS``, the
``find_mermaid_blocks`` and ``find_chart_blocks`` blocks and the
diagnose findings - and the functions below only shape that
material.  They never parse a diagram of their own, never add a word to
the engine's closed vocabularies, never write and never touch a widget.
The same arguments always produce the same bytes.  Standard library
only, no Qt.

2.42.0: the lane covers the engine 0.31.0's whole diagram surface -
the ``chart`` fences (the bar, the line and the pie) ride the preview
next to the mermaid fences under one numbering, the mermaid shapes
beyond the flowcharts (the pie, the gantt, the ER and the state
lanes) draw without reading fields only the flowchart's result
carries, and the export's counts read the chart lane's syntax errors
next to the mermaid ones."""
import base64
import html as _html
import re
import zipfile
from pathlib import Path

import sieve_notes
import sieve_tray_i18n

# the img src names the preview markup carries (one per mermaid block,
# numbered in the note's own order); the surfaces swap the name for the
# bytes they can load - the offline viewer rides data URLs, the
# QTextBrowser rides its document's image resources
FIGURE_SCHEME = "preview-diagram"

# the quiet note row and the save ride the offline viewer's own link
# scheme, so both surfaces report the click the same way (the path
# names the list, the query names the figure)
_LIST_URL = "sieve-viewer://note-view/preview-list/%s?index=%d"

_SVG_TAG_RE = re.compile(r"<svg\b[^>]*>", re.IGNORECASE)
_SVG_WIDTH_RE = re.compile(r'\bwidth="([0-9.]+)"')
_SVG_HEIGHT_RE = re.compile(r'\bheight="([0-9.]+)"')
_ARIA_RE = re.compile(r'\baria-label="([^"]*)"')
_IMG_SRC_RE = re.compile(r'(<img\b[^>]*?\bsrc=")(' + FIGURE_SCHEME
                         + r"-\d+)(\")")


def _attr(text):
    """The attribute-safe form of one fixed word (the engine's own
    aria words carry no quotes; the escape stays for the shape)."""
    return _html.escape(str(text), quote=True)


def replace_current_color(svg, color):
    """The SVG text with every ``currentColor`` swapped for ``color``
    (the 16-hex text color the preview draws with).  The engine's own
    SVG carries the word in the strokes and the fills; the picture the
    preview shows keeps the theme's own color instead."""
    return svg.replace("currentColor", color)


def svg_size(svg):
    """``(width, height)`` from the engine's own svg tag, or
    ``(0.0, 0.0)`` when the tag carries neither (the engine's own
    canvas always carries both)."""
    match = _SVG_TAG_RE.search(svg or "")
    if match is None:
        return (0.0, 0.0)
    tag = match.group(0)
    width = _SVG_WIDTH_RE.search(tag)
    height = _SVG_HEIGHT_RE.search(tag)
    try:
        return (float(width.group(1)) if width else 0.0,
                float(height.group(1)) if height else 0.0)
    except ValueError:
        return (0.0, 0.0)


def figure_pixels(width, height, scale):
    """The image's pixel size: the engine's own canvas size carried
    through the screen's scale (the size attribute pair the markup
    names; the vector stays the vector, the screen rasterizes it)."""
    return (max(1, int(round(float(width) * float(scale)))),
            max(1, int(round(float(height) * float(scale)))))


def figure_name(index):
    """The img src name of one figure (1-based, the note's own order)."""
    return "%s-%d" % (FIGURE_SCHEME, index)


def svg_data_url(svg):
    """The offline viewer's form of one SVG: the utf-8 bytes as the
    ``data:`` URL the CSP's ``img-src`` allows."""
    payload = base64.b64encode(str(svg).encode("utf-8")).decode("ascii")
    return "data:image/svg+xml;charset=utf-8;base64," + payload


def inline_images(doc, images):
    """The document with the preview's figure srcs swapped for the
    data URLs the offline viewer loads (an unknown name stays as it
    is - nothing here invents bytes)."""
    def swap(match):
        svg = images.get(match.group(2))
        if not svg:
            return match.group(0)
        return match.group(1) + svg_data_url(svg) + match.group(3)
    return _IMG_SRC_RE.sub(swap, doc)


def list_href(kind, index):
    """The href of one preview note row (the figure's notice line, the
    save line and the math note ride the same shape)."""
    return _LIST_URL % (kind, int(index))


def _lang_word(lang):
    """The engine's own two-language words read one word each."""
    return "en" if lang == "en" else "ja"


def diagram_blocks(text):
    """The note's diagram fences in the note's own order: the mermaid
    blocks and the chart blocks (the engine's own fence parsers), one
    1-based ``index`` across the kinds (2.42.0 - the preview numbers
    the figures in the note's own order whatever kind each fence
    rides).  Each block carries ``kind`` (``mermaid`` or ``chart``),
    ``start``, ``end``, ``body`` and ``index``; the fence parsers read
    the bodies and nothing here re-parses them."""
    blocks = []
    for block in sieve_notes.find_mermaid_blocks(text):
        blocks.append({"kind": "mermaid", "start": int(block["start"]),
                       "end": int(block["end"]), "body": block["body"]})
    for block in sieve_notes.find_chart_blocks(text):
        blocks.append({"kind": "chart", "start": int(block["start"]),
                       "end": int(block["end"]), "body": block["body"]})
    blocks.sort(key=lambda block: block["start"])
    for position, block in enumerate(blocks, start=1):
        block["index"] = position
    return blocks


def aria_word(svg, result=None, lang="ja"):
    """The engine's own aria word for one drawn diagram, read off the
    svg tag the render returned (2.42.0).  The engine 0.31.0 writes
    the ``aria-label`` into the svg itself - the flowchart's "N nodes"
    word, the gantt's own word, the ER's own word, the pie's and the
    chart's kind words with the title.  Reading it back keeps every
    shape the preview shows a verbatim piece of the render's return
    value (the flowchart result's ``nodes`` and ``edges`` stay the
    fallback when an svg carries no label)."""
    match = _ARIA_RE.search(svg or "")
    if match:
        return _html.unescape(match.group(1))
    if result and "nodes" in result and "edges" in result:
        return sieve_notes.MERMAID_WORDS["aria"][_lang_word(lang)] \
            % (result["nodes"], result["edges"])
    return ""


def preview_figure(index, block, lang, scale=1.0, color="#22262b"):
    """One diagram block (a ``mermaid`` or a ``chart`` fence, 2.42.0)
    as the preview's figure markup.

    Returns ``(html, record, svg)``.  ``html`` is ``None`` when the
    engine refused the diagram - the caller keeps the plain code form
    and the record carries the error word with the note line.  A drawn
    figure returns the ``<figure>`` markup (the colored SVG as the
    image, the engine's own quiet note under it when the render carries
    notices, the save line always), the record the pane keeps for the
    note rows and the save, and the colored SVG text (the bytes the
    save writes).  ``scale`` is the screen's own devicePixelRatio; the
    image's size attributes carry the canvas size through it.  The
    kind picks the engine's own renderer (``render_mermaid`` or
    ``render_chart``); the alt word rides the svg's own ``aria-label``
    through :func:`aria_word`, so every diagram type the engine draws
    - the flowcharts, the pies, the gantt, the ER and the state lanes
    - names itself without the result fields only the flowchart
    carries."""
    render = sieve_notes.render_chart \
        if str(block.get("kind") or "mermaid") == "chart" \
        else sieve_notes.render_mermaid
    result = render(block["body"], _lang_word(lang))
    start = int(block["start"])
    if result["errors"]:
        error = result["errors"][0]
        record = {"index": index, "start": start, "state": "failed",
                  "word": error["word"],
                  "line": start + int(error["line"])}
        return None, record, None
    width, height = svg_size(result["svg"])
    pixels_w, pixels_h = figure_pixels(width, height, scale)
    name = figure_name(index)
    svg = replace_current_color(result["svg"], color)
    img = ('<img src="%s" width="%d" height="%d" alt="%s">'
           % (_attr(name), pixels_w, pixels_h,
              _attr(aria_word(result["svg"], result, lang))))
    parts = ['<figure class="preview-diagram">',
             '<div class="preview-diagram-scroll">%s</div>' % img]
    notices = [{"kind": n["kind"], "line": start + int(n["line"])}
               for n in result["notices"]]
    row = []
    if notices:
        count = len({n["line"] for n in notices})
        row.append('<a href="%s">%s</a>'
                   % (list_href("diagrams", index),
                      _attr(sieve_notes.MERMAID_WORDS["note"][
                          _lang_word(lang)] % count)))
    row.append('<a href="%s">%s</a>'
               % (list_href("save", index),
                  _attr(sieve_tray_i18n.tr(lang, "diagram_save_svg"))))
    parts.append('<figcaption class="preview-diagram-note">%s</figcaption>'
                 % " · ".join(row))
    parts.append("</figure>")
    record = {"index": index, "start": start, "state": "drawn",
              "name": name, "width": pixels_w, "height": pixels_h,
              "notices": notices}
    return "\n".join(parts), record, svg


def failed_note_html(lang, word, line):
    """The one-line note a refused diagram keeps under its code: the
    kind's own name and the note line (the plain text the note row
    carries, no link)."""
    return ('<p class="preview-diagram-note">%s</p>'
            % _attr(sieve_tray_i18n.tr(lang, "diagram_preview_failed",
                                       word=error_name(lang, word),
                                       line=int(line))))


def math_footer_html(lang, count):
    """The preview's one math note line: the count of the formulas the
    export keeps as code, one line under the body (the list rides the
    same click shape the figures carry)."""
    return ('<p class="preview-diagram-note"><a href="%s">%s</a></p>'
            % (list_href("math", 0),
               _attr(sieve_tray_i18n.tr(lang, "math_export_note",
                                        count=int(count)))))


def notice_name(lang, kind):
    """The kind's own display name (the screen's word for one engine
    notice word)."""
    return sieve_tray_i18n.tr(lang, "diagram_notice_" + str(kind))


def error_name(lang, word):
    """The error word's own display name."""
    return sieve_tray_i18n.tr(lang, "diagram_error_" + str(word))


def math_reason_name(lang, reason, command=None):
    """The math reason's own display name, with the command's name
    when the engine carried one."""
    name = sieve_tray_i18n.tr(lang, "math_reason_" + str(reason))
    if command:
        return sieve_tray_i18n.tr(lang, "math_reason_command",
                                  name=name, command=str(command))
    return name


def note_rows(record, lang):
    """The ``(name, line)`` rows of one drawn figure's note list - the
    kinds' own names and the note lines, in the note's own order."""
    return [(notice_name(lang, n["kind"]), int(n["line"]))
            for n in (record or {}).get("notices", [])]


def math_note_rows(math_notes, lang):
    """The ``(name, line)`` rows of the preview's math note list, the
    note lines ascending (the formulas' own bodies stay out)."""
    rows = [(math_reason_name(lang, n.get("reason"), n.get("command")),
             int(n.get("line") or 0)) for n in (math_notes or [])]
    return sorted(rows, key=lambda row: (row[1], row[0]))


# ---------------------------------------------------------------------------
# the export's failed-diagram rows: the covered notes come off the
# return value alone, the counts ride the engine's own diagnose findings
# ---------------------------------------------------------------------------

def _note_rel(out_name, vault):
    """The source note of one output page, or None: the ``.html``
    suffix reads back to ``.md`` and the name must be a real note file
    in the vault (the sitemap and the tag and date pages name none)."""
    name = str(out_name or "")
    if not name.endswith(".html"):
        return None
    rel = name[:-len(".html")] + ".md"
    try:
        if (Path(vault) / rel).is_file():
            return rel
    except Exception:
        return None
    return None


def covered_note_rels(vault, result, epub_path=None):
    """The source notes one export covered, read off the return value
    alone: the one note's path (the editor lane), the site's own file
    list (the pages that name a real note in the vault), or the book's
    chapter names (the epub's own OEBPS listing).  The tag and date
    pages and the sitemap name no note file and stay out."""
    rels = set()
    command = (result or {}).get("command")
    if command == "export-html":
        rel = _note_rel((result or {}).get("path"), vault)
        if rel:
            rels.add(rel)
    elif command == "export-site":
        for name in (result or {}).get("files") or []:
            rel = _note_rel(name, vault)
            if rel:
                rels.add(rel)
    elif command == "export-epub" and epub_path is not None:
        try:
            with zipfile.ZipFile(str(epub_path)) as book:
                for name in book.namelist():
                    if not name.startswith("OEBPS/") \
                            or not name.endswith(".xhtml"):
                        continue
                    rel = name[len("OEBPS/"):-len(".xhtml")] + ".md"
                    if (Path(vault) / rel).is_file():
                        rels.add(rel)
        except Exception:
            return set()
    return rels


def diagram_export_counts(vault, covered):
    """The failed-diagram counts of the covered notes: one count per
    error word, read off the engine's own diagnose findings (the
    mermaid and the chart checks - 2.42.0 counts the chart lane's
    syntax errors next to the mermaid ones; the notes' bodies stay
    here and ride nowhere).  ``None`` when the diagnose itself refused
    (the rows stay out)."""
    try:
        diagnose = sieve_notes.diagnose_vault(str(vault),
                                              checks=("mermaid", "chart"))
    except Exception:
        return None
    if diagnose.get("error") is not None:
        return None
    covered = set(covered or ())
    counts = {}
    for row in diagnose.get("findings") or []:
        if row.get("kind") not in ("mermaid_syntax_error",
                                   "chart_syntax_error"):
            continue
        if row.get("note") not in covered:
            continue
        word = str(row.get("name") or "")
        counts[word] = counts.get(word, 0) + 1
    return counts


def diagram_rows(counts):
    """The result-table rows of one export's failed-diagram counts:
    the total first, then one row per error word in the engine's own
    order (2.42.0 reads the mermaid words first, then the gantt, the
    ER and the chart words - the same word never lists twice; a word
    outside the engine's own tuples still counts, so a closed
    vocabulary the tray has not seen yet cannot vanish).  An all-clear
    or absent count adds no row."""
    if not isinstance(counts, dict):
        return []
    total = sum(int(value) for value in counts.values() if value)
    if not total:
        return []
    rows = [("diagram_failed", total)]
    order = list(dict.fromkeys(
        sieve_notes.MERMAID_ERROR_WORDS
        + sieve_notes.GANTT_ERROR_WORDS
        + sieve_notes.ER_ERROR_WORDS
        + sieve_notes.CHART_ERROR_WORDS))
    known = set(order)
    for word in order:
        if counts.get(word):
            rows.append(("diagram_error_" + word, int(counts[word])))
    for word in sorted(set(counts) - known):
        if counts.get(word):
            rows.append(("diagram_error_" + word, int(counts[word])))
    return rows
