"""
sieve_tray_editor.py - the pure decision layer of the 2.8.0 editor page.

The page writes notes only through the sieve_notes public save core
(``save_note`` / ``save_note_as`` / ``create_note``) and writes the
recovery drafts only through ``write_recovery`` (outside the vault).
This layer imports no Qt, so every decision below is testable without
a QApplication: the status-bar parts, the size units, the debounce
judgment, the recovery decision, the template fill and the highlight
spans.  Every value it returns is a verbatim piece of a sieve_notes
public return value or a mechanical reshape of one - it never
re-decides an engine verdict and never adds a word to the engine's
closed vocabularies (the editor ruling: a missing value is
reported as an engine gap, never filled here).
"""

from pathlib import Path
import html
import os
import re

import sieve_notes

# 2.41.0: the diagram lane's pure helpers (the figure markup, the SVG
# color pass, the export rows).  The module imports the engine and the
# i18n tables only - no cycle with this one.
import sieve_tray_diagrams as diagrams

# 2.45.0: the canvas lane's pure helpers (the embed figures, the
# resolution).  The module imports the engine, the i18n tables and the
# diagram lane only - no cycle with this one.
import sieve_tray_canvases as canvases

# the color-coding cutoff (the color-coding cutoff): notes above this
# many characters keep the plain view, with the one-line notice.
EDITOR_HIGHLIGHT_LIMIT = 200_000

# the folder-entry cap for the file-open lanes (the 2.9.0 request): a
# folder that holds more entries than this asks once before it loads.
FOLDER_ENTRY_CAP = 20000

# the five block kinds the color coding covers - the
# word set rides the engine's BLOCK_TYPES, the page just picks these.
HIGHLIGHT_BLOCK_KINDS = ("heading", "code", "quote", "list_item",
                         "frontmatter")

# the recovery thresholds the page passes to the engine's pure
# function (the tray counts and hands the numbers over)
RECOVERY_CHANGE_LIMIT = 20
RECOVERY_IDLE_LIMIT = 5

# the status-bar refresh pauses this long after the last keystroke
# (200-300 ms after the typing stops)
STATUS_DEBOUNCE_MS = 250

# the preview refresh pauses this long after the last keystroke (a
# longer breath than the status line: the rendered pane is heavier)
PREVIEW_DEBOUNCE_MS = 400

# the width of the 2.25.0 fold-mark column beside the line numbers
# (the marks sit on the heading lines only)
FOLD_MARK_WIDTH = 16

# above this many characters the preview stops updating itself: the
# pane keeps the last rendering, a one-line notice names the reason
# (文書が大きいため、手動で更新します) and the pane's update button
# drives every further rendering.
PREVIEW_AUTO_LIMIT_CHARS = 100_000

# the recovery folder lives under the settings store directory,
# outside any vault
RECOVERY_DIR_NAME = "recovery"


def recovery_dir_for(settings_dir):
    """The recovery folder under the settings store directory."""
    return Path(settings_dir) / RECOVERY_DIR_NAME


def recovery_due(changes_since_last, idle_seconds,
                 change_limit=RECOVERY_CHANGE_LIMIT,
                 idle_limit=RECOVERY_IDLE_LIMIT):
    """The engine's own pure judgment, handed the tray's counters."""
    return sieve_notes.should_write_recovery(
        changes_since_last, idle_seconds,
        change_limit=change_limit, idle_limit=idle_limit)


def write_recovery(recovery_dir, vault, relpath, text, base_sha256):
    """The recovery write through the engine's public function."""
    return sieve_notes.write_recovery(
        recovery_dir, vault, relpath, text,
        base_sha256=base_sha256)


def list_recovery(recovery_dir, vault):
    """The engine's own list (relpath / base_sha256 / text / base_unchanged)."""
    return sieve_notes.list_recovery(recovery_dir, vault)


def discard_recovery(recovery_dir, vault, relpath):
    """Drop one note's recovery draft through the engine."""
    return sieve_notes.discard_recovery(recovery_dir, vault, relpath)


def status_parts(text, encoding, bom, newline):
    """The status-bar numbers, verbatim from ``sieve_notes.text_metrics``.

    ``encoding`` / ``bom`` / ``newline`` are the open_note values, so
    the byte count is the byte count the save would produce.  ``bytes``
    is ``None`` exactly when the note holds a character the encoding
    cannot save - the engine's own verdict."""
    return sieve_notes.text_metrics(text, encoding=encoding, bom=bom,
                                    newline=newline)


def selection_parts(text, encoding):
    """The selection's own numbers (no BOM, LF assumption is the
    buffer's own: the selected text carries the buffer's real
    characters, and the byte count uses the note's encoding)."""
    return sieve_notes.text_metrics(text, encoding=encoding)


def thousands(n):
    """The 1,240 form of the request's example."""
    return format(int(n), ",")


def size_label(n):
    """B under 1,024, KB from 1,024, MB from 1,048,576; one decimal
    place on KB and MB (the unit boundaries: 1,023 / 1,024 /
    1,048,575 / 1,048,576)."""
    n = int(n)
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.1f} MB"


def debounce_due(now_ms, last_ms, interval_ms=STATUS_DEBOUNCE_MS):
    """True when the pause since the last keystroke has lasted long
    enough for the status refresh (the pure judgment the tests pin)."""
    return now_ms - last_ms >= interval_ms


def highlight_spans(text):
    """The highlight spans for the five kinds, from the engine's own
    block tree: ``[(start_line, end_line, kind)]`` with 1-based
    inclusive line numbers, in document order.  Only heading, code,
    quote, list_item and frontmatter join; the
    other kinds stay plain."""
    tree = sieve_notes.block_tree(text)
    spans = []
    for block in tree.get("blocks", []):
        kind = block.get("type")
        if kind in HIGHLIGHT_BLOCK_KINDS:
            # the engine's lines are 1-based inclusive already
            lines = block.get("lines") or [0, 0]
            spans.append((lines[0], lines[1], kind))
    return spans


def heading_rows(text):
    """The heading list rows: ``[(line, display_text)]`` - the line is
    the engine's heading line (1-based) and the display text is that
    line of the buffer with the leading ``#`` marks and blanks shaved
    (the buffer's own text, no new words)."""
    rows = []
    tree = sieve_notes.block_tree(text)
    lines = text.split("\n")
    for block in tree.get("blocks", []):
        if block.get("type") != "heading":
            continue
        no = block["lines"][0]  # the engine's line numbers are 1-based
        raw = lines[no - 1] if 0 <= no - 1 < len(lines) else ""
        rows.append((no, raw.lstrip("#").strip()))
    return rows


def heading_sections(text):
    """The outline's sections: ``[(level, title, line, end_line)]`` -
    the level is the heading's own 1..6, the line is the heading's own
    line and the end_line is the section's last line, both 0-based
    (the line before the next heading of the same or a higher level;
    the buffer's last line when no such heading follows).  The engine's
    block tree does the judgment - the frontmatter, the code fences,
    the blank after ``#`` and the level cap are the engine's own words.
    The title shaves the leading ``#`` marks and the trailing closing
    ones (the buffer's own text, no new words)."""
    lines = text.split("\n")
    sections = []
    tree = sieve_notes.block_tree(text)
    for block in tree.get("blocks", []):
        if block.get("type") != "heading":
            continue
        no = block["lines"][0]  # the engine's line numbers are 1-based
        if not 1 <= no <= len(lines):
            continue
        raw = lines[no - 1]
        level = len(raw) - len(raw.lstrip("#"))
        sections.append((level, heading_title(raw), no - 1))
    spans = []
    for i, (level, title, line) in enumerate(sections):
        end_line = len(lines) - 1
        for later_level, _later_title, later_line in sections[i + 1:]:
            if later_level <= level:
                end_line = later_line - 1
                break
        spans.append((level, title, line, end_line))
    return spans


def heading_title(raw):
    """One heading's display text: the leading ``#`` marks and blanks
    shave, and the closing ``#`` sequence at the end goes too (a
    trailing run of ``#`` with nothing but blanks before it - the
    Markdown closing shape; a ``#`` glued to the last word stays)."""
    body = raw.strip()
    while body.startswith("#"):
        body = body[1:]
    body = body.strip()
    end = len(body)
    while end > 0 and body[end - 1] == "#":
        end -= 1
    if end == len(body):
        return body          # no trailing hashes at all
    if end == 0 or body[end - 1].isspace():
        return body[:end].rstrip()
    return body              # the run is glued to a word (C#) - it stays


def line_at(text, pos):
    """The 0-based line the position ``pos`` sits on.  The positions
    are the editor's own character positions; a line's ending newline
    belongs to that line, and the position past the last character
    sits on the last line."""
    if not text:
        return 0
    return text.count("\n", 0, max(0, min(pos, len(text))))


def _touched_lines(text, selection):
    """The first and the last line the selection touches: the closed
    position interval names the lines under its two ends and every
    line between (a selection that ends at a line's first character
    touches that line too - the line it reaches)."""
    start, end = selection
    if start > end:
        start, end = end, start
    return line_at(text, start), line_at(text, end)


def _line_starts(lines):
    """The start position of every line (the lines join with the
    newline each carries)."""
    starts = []
    at = 0
    for line in lines:
        starts.append(at)
        at += len(line) + 1
    return starts


def _moved_span(lines, starts, first, last, text_len):
    """The selection the editor carries after a line move or a
    duplication: the first moved line's start and the last moved
    line's own last point (the newline that ends it, or the buffer's
    end when the block lands at the bottom).  The pair stays inside
    the moved lines - repeating the same operation touches nothing
    beyond them."""
    if last + 1 < len(lines):
        return starts[first], starts[last + 1] - 1
    return starts[first], text_len


def move_lines(text, selection, direction):
    """Move the lines the selection touches one line up or down.  The
    answer is ``(new_text, (start, end))`` - the new selection covers
    the moved lines at their new place.  A block already at the edge
    moves nowhere and the answer carries the input unchanged (no undo
    step on the editor's side)."""
    if direction not in ("up", "down"):
        return text, (selection[0], selection[1])
    lines = text.split("\n")
    first, last = _touched_lines(text, selection)
    if direction == "up":
        if first == 0:
            return text, (selection[0], selection[1])
        lines[first - 1:last + 1] = (lines[first:last + 1]
                                     + [lines[first - 1]])
        new_first = first - 1
    else:
        if last + 1 >= len(lines):
            return text, (selection[0], selection[1])
        lines[first:last + 2] = [lines[last + 1]] + lines[first:last + 1]
        new_first = first + 1
    new_text = "\n".join(lines)
    new_last = new_first + (last - first)
    span = _moved_span(lines, _line_starts(lines), new_first, new_last,
                       len(new_text))
    return new_text, span


def duplicate_lines(text, selection):
    """Duplicate the lines the selection touched right below them.
    The answer is ``(new_text, (start, end))`` - the new selection
    covers the copy."""
    lines = text.split("\n")
    first, last = _touched_lines(text, selection)
    lines[last + 1:last + 1] = lines[first:last + 1]
    new_text = "\n".join(lines)
    span = _moved_span(lines, _line_starts(lines), last + 1,
                       last + 1 + (last - first), len(new_text))
    return new_text, span


def delete_lines(text, selection):
    """Delete the lines the selection touched, whole lines only.  The
    answer is ``(new_text, (caret, caret))`` - the caret lands where
    the deleted block began (clamped into the shorter buffer)."""
    lines = text.split("\n")
    first, _last = _touched_lines(text, selection)
    starts = _line_starts(lines)
    at = starts[first]
    del lines[first:_last + 1]
    new_text = "\n".join(lines)
    caret = min(at, len(new_text))
    return new_text, (caret, caret)


# ---------------------------------------------------------------------------
# 2.26.0: the editor's bookmarks, snippets and word completion.  All
# Qt-free and deterministic: the marks are ascending 1-based line
# numbers, a snippet body knows three symbols ({{cursor}}, {{date}},
# {{time}} - every other {{...}} stays literal) and the completion
# reads the note's own words only.
# ---------------------------------------------------------------------------

BOOKMARK_MARK_WIDTH = 16

SNIPPET_CURSOR = "{{cursor}}"
SNIPPET_DATE = "{{date}}"
SNIPPET_TIME = "{{time}}"

# the built-in snippets: (key, body) pairs - the key carries the i18n
# name (editor_snippet_name_<key>) and the body is the text the
# insert expands at the caret
SNIPPET_PRESETS = (
    ("date", "{{date}}"),
    ("time", "{{time}}"),
    ("heading", "## "),
    ("table", "| {{cursor}} |  |  |\n|---|---|---|\n|  |  |  |"),
    ("callout", "> [!note]\n> {{cursor}}"),
    ("code_block", "```\n{{cursor}}\n```"),
    ("footnote", "[^1]\n\n[^1]: "),
    ("math_block", "$$\n{{cursor}}\n$$"),
)


def diagram_insert_text(start_word, end_word):
    """The mermaid fence the 挿入 menu puts at the caret: the four
    lines exactly as they draw, the two node labels in the screen's
    own language.  The buffer's own undo groups the insert (the page
    rides beginEditBlock / endEditBlock) - one undo step takes the
    fence back out."""
    return "```mermaid\nflowchart LR\n  %s --> %s\n```" % (start_word,
                                                           end_word)


# 2.42.0: the other fences the 挿入 menu places - the state, the chart,
# the gantt and the ER fence, the screen's own language inside (the
# bodies the wheel test answers through the installed modules)
DIAGRAM_INSERT_BODIES = {
    "state": {
        "ja": "```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
              "  Draft --> Done : 完了\n  Done --> [*]\n```",
        "en": "```mermaid\nstateDiagram-v2\n  [*] --> Draft\n"
              "  Draft --> Done : finish\n  Done --> [*]\n```",
    },
    "chart": {
        "ja": "```chart\ntype: bar\ntitle: 件数\n"
              "labels: [1月, 2月, 3月]\nvalues: [12, 18, 9]\n```",
        "en": "```chart\ntype: bar\ntitle: Count\n"
              "labels: [Jan, Feb, Mar]\nvalues: [12, 18, 9]\n```",
    },
    "gantt": {
        "ja": "```mermaid\ngantt\n  title 計画\n"
              "  dateFormat YYYY-MM-DD\n  section 準備\n"
              "  設計 :a1, 2026-01-05, 5d\n  実装 :after a1, 7d\n```",
        "en": "```mermaid\ngantt\n  title Plan\n"
              "  dateFormat YYYY-MM-DD\n  section Prepare\n"
              "  Design :a1, 2026-01-05, 5d\n  Build :after a1, 7d\n```",
    },
    "er": {
        "ja": "```mermaid\nerDiagram\n"
              "  CUSTOMER ||--o{ ORDER : places\n```",
        "en": "```mermaid\nerDiagram\n"
              "  CUSTOMER ||--o{ ORDER : places\n```",
    },
    # 2.45.0: the three fences the engine 0.34.0 draws - the sequence,
    # the mind map and the timeline fence, the measured clean bodies
    # (the mind map's root rides the square form: the circle form the
    # engine draws with its own unsupported-shape notice)
    "sequence": {
        "ja": "```mermaid\nsequenceDiagram\n  A->>B: こんにちは\n"
              "  B-->>A: どうも\n```",
        "en": "```mermaid\nsequenceDiagram\n  A->>B: Hello\n"
              "  B-->>A: Hi there\n```",
    },
    "mindmap": {
        "ja": "```mermaid\nmindmap\nroot[題]\n  子1\n  子2\n```",
        "en": "```mermaid\nmindmap\nroot[Topic]\n  One\n  Two\n```",
    },
    "timeline": {
        "ja": "```mermaid\ntimeline\n  title 年表\n  2020 : 事A\n"
              "  2021 : 事B\n```",
        "en": "```mermaid\ntimeline\n  title Timeline\n  2020 : One\n"
              "  2021 : Two\n```",
    },
    # 2.46.0: the class fence the engine 0.36.0 draws - the measured
    # clean body (no natural words inside, so both languages ride the
    # same bytes; two classes, one relation)
    "class": {
        "ja": "```mermaid\nclassDiagram\nclass Animal {\n"
              "  +name\n  +speak()\n}\nclass Dog\n"
              "Animal <|-- Dog\n```",
        "en": "```mermaid\nclassDiagram\nclass Animal {\n"
              "  +name\n  +speak()\n}\nclass Dog\n"
              "Animal <|-- Dog\n```",
    },
    # 2.49.0: the two fences the engine 0.39.0 draws - the journey and
    # the quadrant fence, the measured clean bodies (the journey rides
    # one section, two tasks and two actors; the quadrant chart rides
    # both axes, four quadrant names and two points)
    "journey": {
        "ja": "```mermaid\njourney\n  title 一日\n  section 朝\n"
              "  起きる: 3: 私\n  食べる: 5: 私, 猫\n```",
        "en": "```mermaid\njourney\n  title A day\n  section Morning\n"
              "  Wake up: 3: me\n  Eat: 5: me, cat\n```",
    },
    "quadrant": {
        "ja": "```mermaid\nquadrantChart\n  title 優先度\n"
              "  x-axis 低 --> 高\n  y-axis 低 --> 高\n"
              "  quadrant-1 拡大\n  quadrant-2 宣伝\n"
              "  quadrant-3 見直し\n  quadrant-4 改善\n"
              "  タスクA: [0.3, 0.6]\n  タスクB: [0.7, 0.4]\n```",
        "en": "```mermaid\nquadrantChart\n  title Priority\n"
              "  x-axis Low --> High\n  y-axis Low --> High\n"
              "  quadrant-1 Grow\n  quadrant-2 Promote\n"
              "  quadrant-3 Revisit\n  quadrant-4 Improve\n"
              "  Task A: [0.3, 0.6]\n  Task B: [0.7, 0.4]\n```",
    },
    # 2.51.0: the git fence the engine 0.42.0 draws - the measured
    # clean body (one commit on the main line, one branch with one
    # commit of its own, one merge back: commits 3, branches 2,
    # merges 1, tags 0, no error and no notice in either language)
    "git": {
        "ja": "```mermaid\ngitGraph\n"
              "  commit id: \"初期\"\n  branch develop\n"
              "  checkout develop\n  commit\n  checkout main\n"
              "  merge develop\n```",
        "en": "```mermaid\ngitGraph\n"
              "  commit id: \"Start\"\n  branch develop\n"
              "  checkout develop\n  commit\n  checkout main\n"
              "  merge develop\n```",
    },
    # 2.52.0: the kanban and sankey fences the engine 0.44.0 and
    # 0.45.0 draw join the menu (the measured clean bodies; the two
    # carry the request's own words and ride both languages' bytes)
    "kanban": {
        "ja": "```mermaid\nkanban\n"
              "  todo[未着手]\n    a1[タスクの名前]\n"
              "  doing[進行中]\n  done[完了]\n```",
        "en": "```mermaid\nkanban\n"
              "  todo[未着手]\n    a1[タスクの名前]\n"
              "  doing[進行中]\n  done[完了]\n```",
    },
    "sankey": {
        "ja": "```mermaid\nsankey-beta\n"
              "予算,開発,60\n予算,運用,40\n"
              "開発,画面,35\n開発,基盤,25\n```",
        "en": "```mermaid\nsankey-beta\n"
              "予算,開発,60\n予算,運用,40\n"
              "開発,画面,35\n開発,基盤,25\n```",
    },
    # 2.54.0: the XY chart fence the engine 0.46.0 draws joins the
    # menu (the measured clean body - no error and no notice in either
    # language, the pinned viewBox `0 0 208 296`; the natural words
    # inside ride one body, so both languages carry the same bytes)
    "xychart": {
        "ja": "```mermaid\nxychart-beta\n  title \"売上\"\n"
              "  x-axis [1月, 2月, 3月]\n  y-axis \"件\" 0 --> 10\n"
              "  bar [3, 5, 2]\n  line [1, 2, 4]\n```",
        "en": "```mermaid\nxychart-beta\n  title \"売上\"\n"
              "  x-axis [1月, 2月, 3月]\n  y-axis \"件\" 0 --> 10\n"
              "  bar [3, 5, 2]\n  line [1, 2, 4]\n```",
    },
    # 2.55.0: the packet and block fences the engine 0.47.0 draws join
    # the menu (the measured clean bodies - no error and no notice in
    # either language; the packet rides the pinned viewBox
    # `0 0 572 120` in both languages, the block rides `0 0 244 136`
    # in Japanese and `0 0 328 136` in English, where the word
    # "Process" makes the unit width)
    "packet": {
        "ja": "```mermaid\npacket-beta\n  title 通信の形式\n"
              "  0-15: \"送信元ポート\"\n  16-31: \"宛先ポート\"\n"
              "  32-63: \"シーケンス番号\"\n```",
        "en": "```mermaid\npacket-beta\n  title Packet format\n"
              "  0-15: \"Source port\"\n  16-31: \"Destination port\"\n"
              "  32-63: \"Sequence number\"\n```",
    },
    "block": {
        "ja": "```mermaid\nblock-beta\n  columns 3\n"
              "  a[\"入力\"] b[\"処理\"] c[\"出力\"]\n"
              "  d[\"保存\"]:3\n```",
        "en": "```mermaid\nblock-beta\n  columns 3\n"
              "  a[\"Input\"] b[\"Process\"] c[\"Output\"]\n"
              "  d[\"Store\"]:3\n```",
    },
    # 2.57.0: the radar fence the engine 0.49.0 draws joins the menu
    # (the same one-undo insert; the body renders clean in both
    # languages)
    "radar": {
        "ja": "```mermaid\nradar-beta\n  title 能力\n"
              "  axis a[\"速さ\"], b[\"力\"], c[\"技\"]\n"
              "  curve x[\"A\"]{3, 4, 5}\n"
              "  curve y[\"B\"]{5, 3, 2}\n  max 5\n```",
        "en": "```mermaid\nradar-beta\n  title Skills\n"
              "  axis a[\"Speed\"], b[\"Power\"], c[\"Skill\"]\n"
              "  curve x[\"A\"]{3, 4, 5}\n"
              "  curve y[\"B\"]{5, 3, 2}\n  max 5\n```",
    },
    # 2.58.0: the treemap, the ishikawa and the tree view fences the
    # engines 0.50.0-0.52.0 draw join the menu (the same one-undo
    # insert; the bodies render clean in both languages at the
    # measured viewBoxes - the tree view carries one body for both)
    "treemap": {
        "ja": "```mermaid\ntreemap-beta\n  title 予算\n"
              "\"開発\"\n  \"画面\": 6\n  \"API\": 4\n\"運用\": 5\n```",
        "en": "```mermaid\ntreemap-beta\n  title Budget\n"
              "\"Dev\"\n  \"UI\": 6\n  \"API\": 4\n\"Ops\": 5\n```",
    },
    "ishikawa": {
        "ja": "```mermaid\nishikawa-beta\n  遅い画面\n  通信\n"
              "    回線が細い\n    再送が多い\n  画面\n"
              "    画像が大きい\n      未圧縮\n  人\n```",
        "en": "```mermaid\nishikawa-beta\n  Slow page\n  Network\n"
              "    Thin line\n    Many resends\n  Page\n"
              "    Large images\n      Uncompressed\n  People\n```",
    },
    "treeview": {
        "ja": "```mermaid\ntreeView-beta\n  my-project/\n    src/\n"
              "      index.js\n    \"read me.md\"\n```",
        "en": "```mermaid\ntreeView-beta\n  my-project/\n    src/\n"
              "      index.js\n    \"read me.md\"\n```",
    },
}


def diagram_insert_body(key, lang):
    """The fence one 挿入 menu entry (2.42.0) places at the caret: the
    state, the chart, the gantt, the ER and the class fence (2.46.0),
    the journey and the quadrant fence (2.49.0), the git fence
    (2.51.0), the kanban and sankey fences (2.52.0), the XY chart
    fence (2.54.0), the packet and block fences (2.55.0), the
    radar fence (2.57.0), and the treemap, the ishikawa and the
    tree view fences (2.58.0), the screen's own language inside (the
    ER, the class, the kanban, the sankey, the XY chart and the tree
    view fences carry no language split and ride both languages'
    bytes).  The buffer's own undo groups the insert - one undo step
    takes the fence back out.  A key outside the preset raises."""
    bodies = DIAGRAM_INSERT_BODIES.get(str(key))
    if bodies is None:
        raise ValueError("the insert fence must be one of the preset "
                         "keys, got %r" % (key,))
    return bodies["en" if lang == "en" else "ja"]


def toggle_bookmark(marks, line):
    """Attach or detach one line's bookmark: the marks are an
    ascending tuple of 1-based line numbers and the answer keeps them
    ascending (an attached line joins, a marked line loses it)."""
    if line in marks:
        return tuple(m for m in marks if m != line)
    return tuple(sorted(marks + (line,)))


def shift_bookmarks(marks, edit_line, delta):
    """Move the marks the way a buffer edit moves the lines: ``delta``
    lines enter (positive) or leave (negative) at ``edit_line`` - the
    lines before it stay, the ones after it slide, and a mark on a
    deleted line disappears (a deleted line keeps no mark)."""
    if delta == 0 or not marks:
        return tuple(marks)
    if delta > 0:
        return tuple(m if m < edit_line else m + delta for m in marks)
    gone_end = edit_line - delta - 1
    return tuple(m + delta if m > gone_end else m
                 for m in marks if not edit_line <= m <= gone_end)


def next_bookmark(marks, line, direction):
    """The next mark in ``direction`` from ``line`` (1-based): the
    ends wrap around, a marked line does not stop the walk and a note
    without marks answers None."""
    if not marks:
        return None
    if direction >= 0:
        for m in marks:
            if m > line:
                return m
        return marks[0]
    for m in reversed(marks):
        if m < line:
            return m
    return marks[-1]


def bookmark_shift_from_lines(old_lines, new_lines):
    """The line-count change between two versions of the buffer, as
    the ``(edit_line, delta)`` pair ``shift_bookmarks`` takes, or None
    when the line count did not move (the marks keep their lines).
    The first line that differs pins the edit line."""
    if len(old_lines) == len(new_lines):
        return None
    pre = 0
    while pre < len(old_lines) and pre < len(new_lines) \
            and old_lines[pre] == new_lines[pre]:
        pre += 1
    return pre + 1, len(new_lines) - len(old_lines)


def expand_snippet(body, now):
    """One snippet body against the insert moment: ``{{date}}`` and
    ``{{time}}`` become the date and the time, ``{{cursor}}`` marks
    the caret spot (the body's end when it is absent) and every other
    ``{{...}}`` stays literal.  The answer is ``(text, cursor_offset)``
    - the offset counts characters from the inserted text's start."""
    text = body.replace(SNIPPET_DATE, now.strftime("%Y-%m-%d"))
    text = text.replace(SNIPPET_TIME, now.strftime("%H:%M"))
    at = text.find(SNIPPET_CURSOR)
    if at < 0:
        return text, len(text)
    return text[:at] + text[at + len(SNIPPET_CURSOR):], at


def filter_snippets(names, query):
    """The snippet names one filter query keeps: a partial match that
    ignores the case, in the names' own order."""
    q = query.lower()
    return tuple(n for n in names if q in n.lower())


# the completion's word kinds: the half-width letters, digits and the
# underscore ride one kind, the hiragana, the katakana and the kanji
# each ride their own - a word ends where the kind changes, every
# other character separates the words.
_WORD_OTHER = 0
_WORD_ASCII = 1
_WORD_HIRAGANA = 2
_WORD_KATAKANA = 3
_WORD_KANJI = 4


def _word_kind(ch):
    o = ord(ch)
    if ch.isascii():
        return _WORD_ASCII if (ch.isalnum() or ch == "_") else _WORD_OTHER
    if 0x3041 <= o <= 0x309F:
        return _WORD_HIRAGANA
    if 0x30A1 <= o <= 0x30FA or 0x30FC <= o <= 0x30FF \
            or 0xFF66 <= o <= 0xFF9F:
        return _WORD_KATAKANA
    if o == 0x3005 or o == 0x3007 or 0x3400 <= o <= 0x4DBF \
            or 0x4E00 <= o <= 0x9FFF:
        return _WORD_KANJI
    return _WORD_OTHER


def _split_words(text):
    """The note's own words in order of appearance: runs of one kind,
    the kind change splits a run, every other character separates."""
    words = []
    kind = _WORD_OTHER
    chars = []
    for ch in text:
        k = _word_kind(ch)
        if k == _WORD_OTHER:
            if chars:
                words.append("".join(chars))
                chars = []
            kind = k
            continue
        if k != kind and chars:
            words.append("".join(chars))
            chars = []
        kind = k
        chars.append(ch)
    if chars:
        words.append("".join(chars))
    return words


def word_candidates(text, prefix, limit=8):
    """The completion candidates one typed prefix keeps, from the
    note's own words: a forward match, the most frequent first, the
    equally frequent in first-appearance order, at most ``limit`` of
    them, and the word being typed (the buffer's last word) is not
    among them.  A prefix shorter than two characters answers
    nothing."""
    if len(prefix) < 2:
        return ()
    words = _split_words(text)
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    typing = words[-1] if words else None
    rows = [w for w in counts if w.startswith(prefix) and w != typing]
    rows.sort(key=lambda w: -counts[w])
    return tuple(rows[:max(0, limit)])


def word_prefix_at(line_text, col):
    """The word fragment the caret completes: the run of one kind that
    ends at ``col`` (empty at the line start, past the line end or
    when the character before the caret is a separator)."""
    if col <= 0 or col > len(line_text):
        return ""
    kind = _word_kind(line_text[col - 1])
    if kind == _WORD_OTHER:
        return ""
    start = col - 1
    while start > 0 and _word_kind(line_text[start - 1]) == kind:
        start -= 1
    return line_text[start:col]


def outlink_model(buffer_text, index, relpath):
    """The outgoing-link model of one buffer, verbatim from the
    engine's ``resolve_note``: the state counts (resolved / broken /
    ambiguous / fragment_missing) and the unresolved rows (line, name,
    reason, candidates) - the same rows ``index --explain`` prints."""
    result = index.resolve_note(relpath, buffer_text)
    return {"counts": dict(result.get("links", {})),
            "rows": list(result.get("broken_links", [])),
            "verbatim": result}


def backlink_count(index, relpath):
    """The backlinks count of one saved note, verbatim.  (The list of
    the linking notes is NOT in the 0.7.1 public API - ``backlinks``
    reports the count only - so the page shows the count and the gap
    is reported, never filled.)"""
    return index.backlinks(relpath)


def read_only_reason_key(reason):
    """The i18n key of a read_only reason (the engine's six words)."""
    return "editor_read_only_reason_" + reason


def encoding_key(encoding):
    """The i18n key of an encoding word (utf-8 -> editor_enc_utf_8)."""
    return "editor_enc_" + str(encoding).replace("-", "_")


def newline_key(newline):
    """The i18n key of a newline word (the engine's four kinds)."""
    return "editor_newline_" + str(newline).replace("-", "_")


def outlink_state_key(word):
    """The i18n key of a link state (the engine's four states)."""
    return "editor_link_state_" + word


def outlink_reason_key(word):
    """The i18n key of a link reason (the engine's closed words)."""
    return "editor_reason_" + word


def template_asks(text):
    """The ``{{ask:...}}`` holes of one template, in file order:
    ``[(inner_text, placeholder)]``.  The placeholder keeps the exact
    ``{{ask:...}}`` spelling so one pass can fill it."""
    asks = []
    for token, inner in _iter_holes(text):
        if token == "ask" and inner is not None:
            asks.append((inner, "{{ask:" + inner + "}}"))
    return asks


def complete_note_suffix(name):
    """Append ``.md`` to a note name that carries no extension, so the
    new note joins the tree as a note: a suffix-less file is indexed as
    an attachment, and the tree never opens an attachment.  A name that
    already ends with a dot stays as it is - the engine names that
    verdict (`invalid_name` / `trailing_dot_or_space`) and the page
    never re-decides it.  A folder-prefixed name is judged by its last
    segment only."""
    base = name.rpartition("/")[2]
    if base.endswith("."):
        return name
    stem, dot, suffix = base.rpartition(".")
    if dot and stem and suffix:
        return name
    return name + ".md"


def fill_template(text, *, title, date, ask=None):
    """One pass of plain string replacement: ``{{title}}`` gets the
    note title, ``{{date}}`` gets today's YYYY-MM-DD (handed in by the
    caller), every ``{{ask:...}}`` hole gets its answer (an empty
    answer is allowed - the hole then just disappears).  The result is
    NOT re-expanded: a filled value that itself contains ``{{...}}``
    stays literal."""
    out = text
    out = out.replace("{{title}}", title or "")
    out = out.replace("{{date}}", date or "")
    for inner, placeholder in template_asks(text):
        answer = (ask or {}).get(inner, "")
        out = out.replace(placeholder, answer)
    return out


def _iter_holes(text):
    """The ``{{name}}`` / ``{{name:value}}`` holes of a template, in
    file order: ``[(name, value_or_None)]``."""
    holes = []
    i = 0
    while True:
        i = text.find("{{", i)
        if i < 0:
            return holes
        j = text.find("}}", i + 2)
        if j < 0:
            return holes
        inner = text[i + 2:j]
        name, sep, value = inner.partition(":")
        holes.append((name.strip(), value if sep else None))
        i = j + 2


# ---------------------------------------------------------------------------
# 2.9.0: the file-open lanes (the editor's ファイルを開く and the notes
# page's ファイルを選ぶ).  Two pure pieces, no Qt: the capped entry count
# that asks once before a large folder loads, and the window registry
# that keeps one note in one window.
# ---------------------------------------------------------------------------

def count_entries_capped(root, cap=FOLDER_ENTRY_CAP):
    """``(counted, exceeded)`` for the folder ``root`` - files and
    folders counted together, the walk stops as soon as the count
    passes ``cap`` (``counted`` then reads exactly ``cap`` and
    ``exceeded`` is True).  A folder that cannot be entered counts as
    one entry and adds nothing; the walk never raises for an
    unreadable entry."""
    root = Path(root)
    counted = 0
    try:
        top = list(os.scandir(root))
    except OSError:
        return (0, False)
    stack = [iter(top)]
    while stack:
        try:
            entry = next(stack[-1])
        except StopIteration:
            stack.pop()
            continue
        counted += 1
        if counted >= cap:
            # the cap is met - one more possible entry means exceeded
            try:
                next(stack[-1])
                return (cap, True)
            except StopIteration:
                pass
            # the last entry of this level: the walk may still continue
            # one level down from an earlier directory entry
            exceeded = _has_more_below(stack)
            return (cap, exceeded) if exceeded else (counted, False)
        try:
            if entry.is_dir(follow_symlinks=False):
                stack.append(iter(os.scandir(entry.path)))
        except OSError:
            pass
    return (counted, False)


def _has_more_below(stack):
    """True when any pending iterator on the stack can still yield
    (one yield is enough - the caller stops the walk anyway)."""
    for it in stack:
        try:
            next(it)
        except StopIteration:
            continue
        return True
    return False


class NoteWindowRegistry:
    """Which window holds which note (the 2.9.0 editor windows).

    Pure Python, no Qt: the keys are the note files' absolute paths as
    the caller normalizes them (``os.path.normcase(os.path.realpath(
    ...))``), the owners are the windows' own identifiers.  One note
    lives in one window: ``claim`` grants a free key and names the
    holder of a taken one, ``release`` frees a key only for its
    holder, and ``release_owner`` frees everything a closing window
    held."""

    def __init__(self):
        self._holders = {}

    @staticmethod
    def key_for(path):
        """The registry key of one note path (absolute, case-folded
        where the OS folds case, symlinks resolved)."""
        return os.path.normcase(os.path.realpath(str(path)))

    def owner_of(self, key):
        """The owner holding ``key``, or ``None``."""
        return self._holders.get(key)

    def claim(self, key, owner):
        """``("granted", owner)`` for a free key, ``("held", holder)``
        when another owner already holds it.  Re-claiming a key the
        same owner already holds grants again (idempotent)."""
        holder = self._holders.get(key)
        if holder is None:
            self._holders[key] = owner
            return ("granted", owner)
        if holder == owner:
            return ("granted", owner)
        return ("held", holder)

    def release(self, key, owner):
        """Free ``key`` only when ``owner`` is its holder; ``False``
        leaves the registry unchanged."""
        if self._holders.get(key) == owner:
            del self._holders[key]
            return True
        return False

    def release_owner(self, owner):
        """Free every key ``owner`` holds; returns the freed keys."""
        freed = [key for key, holder in self._holders.items()
                 if holder == owner]
        for key in freed:
            del self._holders[key]
        return freed


# ---------------------------------------------------------------------------
# 2.24.0: the editor basics.  The bracket pair, the list continuation,
# the auto-close pairs and the color scheme are pure decisions: no Qt,
# no clock, the same arguments always produce the same answer.  The
# engine's words ride the engine's own constants - the save-option
# constants below only name the measured refusals of the save core,
# and the tests re-pin every one of them against the installed engine
# on every run.
# ---------------------------------------------------------------------------

# the bracket search walks at most this many characters in each
# direction (a longer document never waits on a cursor move)
BRACKET_SEARCH_LIMIT = 10_000

_BRACKET_OPENERS = {"(": ")", "[": "]", "{": "}"}
_BRACKET_CLOSERS = {v: k for k, v in _BRACKET_OPENERS.items()}

# the auto-close pairs: the three half-width pairs and the three
# full-width pairs the choice covers
BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}",
                 "（": "）", "「": "」", "『": "』"}


def match_bracket(text, pos):
    """``(open, close)`` for the bracket the caret sits beside, or
    ``None``.  The character before the caret wins over the one after
    it (the one a hand just typed); an opener scans forward, a closer
    scans backward, and the walk counts its own pair only - strings
    and code stay out (the simple nesting the page pins).  The walk
    never crosses ``BRACKET_SEARCH_LIMIT`` characters, so a huge note
    never stalls the caret."""
    text = str(text)
    pos = int(pos)
    if pos < 0 or pos > len(text):
        return None
    before = text[pos - 1] if pos >= 1 else ""
    after = text[pos] if pos < len(text) else ""
    ch = ""
    if before in _BRACKET_OPENERS or before in _BRACKET_CLOSERS:
        ch = before
    elif after in _BRACKET_OPENERS or after in _BRACKET_CLOSERS:
        ch = after
    if not ch:
        return None
    if ch in _BRACKET_OPENERS:
        opener, closer = ch, _BRACKET_OPENERS[ch]
        start = pos - 1 if ch == before else pos
        stop = min(len(text), start + BRACKET_SEARCH_LIMIT)
        depth = 0
        for i in range(start, stop):
            if text[i] == opener:
                depth += 1
            elif text[i] == closer:
                depth -= 1
                if depth == 0:
                    return (start, i)
        return None
    closer, opener = ch, _BRACKET_CLOSERS[ch]
    start = pos - 1 if ch == before else pos
    stop = max(-1, start - BRACKET_SEARCH_LIMIT)
    depth = 0
    for i in range(start, stop, -1):
        if text[i] == closer:
            depth += 1
        elif text[i] == opener:
            depth -= 1
            if depth == 0:
                return (i, start)
    return None


# the list marks the continuation keeps: the three bullets, the
# ordered number and the task box
_LIST_ITEM = re.compile(
    r"(?P<indent>\s*)(?:(?P<bullet>[-*+])|(?P<num>\d+)(?P<dot>\.))"
    r"(?P<gap>\s+)(?P<task>\[[ xX]\](?P<task_gap>\s+))?")
_QUOTE_PREFIX = re.compile(r"(?:\s*> ?)+")


def continue_list(line, col):
    """The Enter decision on one list or quote line, taken at the line
    end only (any other column answers ``None`` and the key stays the
    Qt standard newline): ``("insert", text)`` puts the next item's
    own mark on the new line (the number grows by one, a task box
    reopens as ``[ ]``, the indent and the quote marks ride along),
    ``("clear", (start, end))`` says the mark itself leaves the line
    (an empty item turns back into a plain line - the key then also
    breaks the line), and ``None`` keeps the plain newline.  The text
    is a pure reshape of the line's own characters; no word is
    invented here."""
    line = str(line)
    col = int(col)
    if col < 0 or col != len(line):
        return None
    quote = _QUOTE_PREFIX.match(line).group(0) \
        if _QUOTE_PREFIX.match(line) else ""
    rest = line[len(quote):]
    item = _LIST_ITEM.match(rest)
    if item:
        content = rest[item.end():]
        if not content:
            return ("clear", (0, len(quote) + item.end()))
        indent = item.group("indent")
        if item.group("bullet") is not None:
            mark = item.group("bullet") + " "
        else:
            mark = str(int(item.group("num")) + 1) + ". "
        task = "[ ] " if item.group("task") else ""
        return ("insert", "\n" + quote + indent + mark + task)
    if quote and rest:
        return ("insert", "\n" + quote)
    if quote:
        return ("clear", (0, len(quote)))
    return None


def auto_bracket_action(ch, selected="", after=""):
    """The auto-close decision for one typed character: an opener
    inserts its pair (``("insert", pair)``, the caret lands between),
    an opener over a selection wraps it (``("wrap", opener, closer)``),
    and a closer typed right before the same closer overtypes it
    (``("overtype",)``) instead of doubling.  Everything else answers
    ``None`` and the key keeps the standard behavior."""
    ch = str(ch)
    selected = "" if selected is None else str(selected)
    after = "" if after is None else str(after)
    if ch in BRACKET_PAIRS:
        if selected:
            return ("wrap", ch, BRACKET_PAIRS[ch])
        return ("insert", ch + BRACKET_PAIRS[ch])
    for _opener, closer in BRACKET_PAIRS.items():
        if closer == ch and after == ch:
            return ("overtype",)
    return None


# ---------------------------------------------------------------------------
# 2.24.0: the save options.  The words ride the engine's own
# EDITOR_ENCODINGS and NEWLINE_KINDS; the two constants below hold only
# the measured refusals and the choice's own exclusions (sieve-notes
# 0.20.0, re-pinned against the installed engine on every test run):
# cp932 refuses a BOM, the save core refuses ``mixed`` (invalid_option),
# and the choice keeps ``none`` out (a note's own state, not a choice).
# ---------------------------------------------------------------------------

ENCODINGS_WITHOUT_BOM = ("cp932",)
NEWLINE_KINDS_NOT_OFFERED = ("none", "mixed")


def encoding_save_pair(encoding, bom):
    """The ``(encoding, bom)`` one save carries for a chosen encoding
    word: the BOM rides utf-8 only (the engine refuses cp932 with a
    BOM - the choice drops it instead of handing the engine a call it
    always refuses)."""
    encoding = str(encoding)
    if bool(bom) and encoding in ENCODINGS_WITHOUT_BOM:
        bom = False
    return (encoding, bom)


def save_newline_kinds():
    """The newline kinds the choice offers - the engine's own
    ``NEWLINE_KINDS`` without the kinds the choice keeps out: ``mixed``
    the save core refuses (``invalid_option``, measured), and ``none``
    is a note's own state, not a choice (the picker keeps the two the
    save family writes).  The tests re-pin the refusal against the
    installed engine on every run."""
    return tuple(w for w in sieve_notes.NEWLINE_KINDS
                 if w not in NEWLINE_KINDS_NOT_OFFERED)


# ---------------------------------------------------------------------------
# 2.24.0: the editor colors.  The light set keeps the 2.8.0 colors
# verbatim; the dark set names the same roles.  The scheme word is the
# tray's own (light / dark); the engine's theme words ride the engine
# only in the preview pass below.
# ---------------------------------------------------------------------------

EDITOR_THEME_LIGHT = {
    "current_line": "#fdf6dc",
    "bracket_fg": "#1a3c61",
    "bracket_bg": "#dbe7f3",
    "invisible_mark": "#aab2bd",
    "bookmark_mark": "#c0392b",
    "kinds": {
        "heading": (None, True, False, None),
        "code": ("#44506a", False, False, "#f3f4f6"),
        "quote": ("#5c6673", False, True, None),
        "list_item": ("#33517a", False, False, None),
        "frontmatter": ("#8a9099", False, False, None),
    },
}

EDITOR_THEME_DARK = {
    "current_line": "#313b48",
    "bracket_fg": "#9fc6f2",
    "bracket_bg": "#2c3a4d",
    "invisible_mark": "#5f6b7a",
    "bookmark_mark": "#e06c75",
    "kinds": {
        "heading": (None, True, False, None),
        "code": ("#a8b6cc", False, False, "#2c3340"),
        "quote": ("#9aa5b1", False, True, None),
        "list_item": ("#8fb8e8", False, False, None),
        "frontmatter": ("#78808a", False, False, None),
    },
}


def editor_theme_colors(scheme):
    """The color set of one scheme (``light`` or ``dark`` - anything
    else reads as light, the colors the page has always shown)."""
    return EDITOR_THEME_DARK if scheme == "dark" else EDITOR_THEME_LIGHT


def effective_scheme(setting, system_scheme="light"):
    """The scheme the editor draws with: an explicit light / dark
    choice wins, システムに合わせる rides the host's own scheme (light
    when the host says nothing)."""
    if setting in ("light", "dark"):
        return setting
    return "dark" if system_scheme == "dark" else "light"


# ---------------------------------------------------------------------------
# 2.24.0: the preview's dark pass.  The theme word is the engine's own
# EXPORT_THEMES entry (the unpack names the shape loudly if the engine
# ever changes it); the light stylesheet keeps the previous bytes.
# ---------------------------------------------------------------------------

(_PREVIEW_THEME_DEFAULT, _PREVIEW_THEME_DARK,
 _PREVIEW_THEME_PRINT) = sieve_notes.EXPORT_THEMES


def preview_dark_word():
    """The engine's own theme word that names the dark scheme - the
    word the dark preview hands the renderer (Tray carries no copy of
    the word)."""
    return _PREVIEW_THEME_DARK


# ---------------------------------------------------------------------------
# 2.10.0: write-while-linking.  The completion candidates, the confirm
# text, the mechanical mapping from a link target back to a note file,
# and the read-only preview renderer.  All Qt-free and deterministic:
# the same arguments always produce the same bytes.  The preview keeps
# the note's text untouched - it never calls a write function, the
# saved bytes cannot move.
# ---------------------------------------------------------------------------

_WIKILINK = re.compile(r"\[\[([^\[\]]+)\]\]")
_EMBED = re.compile(r"!\[\[([^\[\]]+)\]\]")
_MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]*)\)")
_MD_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]*)\)")
_MATH = re.compile(r"\$\$([^$]+)\$\$|\$([^$\n]+)\$")

# the block kinds whose lines never carry a rendered link (the
# engine's own BLOCK_TYPES words): the front matter stays verbatim,
# code / math / raw html / comments render escaped, links inside them
# stay text.
PREVIEW_UNLINKED_BLOCKS = ("frontmatter", "properties", "code", "math",
                           "comment", "html")


def _note_name(path):
    """The note name of one vault path: the last segment without its
    extension (``日記/2026-12-05.md`` -> ``2026-12-05``).  A final
    segment that ends with a dot keeps its text - the engine names
    that verdict and nothing here re-decides it."""
    base = str(path).rpartition("/")[2]
    stem, dot, suffix = base.rpartition(".")
    if dot and stem and suffix:
        return stem
    return base


def _without_ext(path):
    """The vault path without the final segment's extension."""
    parts = str(path).split("/")
    parts[-1] = _note_name(parts[-1]) if "." in parts[-1] else parts[-1]
    return "/".join(parts)


def link_candidates(query, note_paths):
    """The completion candidates for ``query``: the vault paths whose
    note name starts with ``query`` first, then the ones whose name
    contains it, then the ones whose folder part contains it; every
    path joins the first group it matches, so no path shows twice.
    Within a group the order is the note name, then the path
    (code-point ascending).  The extension never joins the match, and
    an empty ``query`` lists every note in the first group."""
    groups = ([], [], [])
    query = "" if query is None else str(query)
    for path in note_paths:
        name = _note_name(path)
        folder = str(path).rpartition("/")[0]
        if not query or name.startswith(query):
            groups[0].append((name, path))
        elif query in name:
            groups[1].append((name, path))
        elif query in folder:
            groups[2].append((name, path))
    out = []
    for group in groups:
        for _name, path in sorted(group):
            out.append(path)
    return out


def link_text_for(path, note_paths):
    """The link text that lands in the buffer when a candidate is
    confirmed: the note name alone when it picks exactly one note
    among ``note_paths``, otherwise the shortest path prefix (without
    the extension) that does.  A name two notes share stays out - the
    text the buffer receives always resolves to one note."""
    path = str(path)
    parts = path.split("/")
    for take in range(1, len(parts) + 1):
        text = "/".join(parts[-take:])
        text = _note_name(text) if take == 1 else text
        hits = [p for p in note_paths
                if _note_name(p) == text or _without_ext(p) == text]
        if len(hits) == 1:
            return text
    return _without_ext(path)


def resolve_link_target(target, note_paths):
    """The mechanical mapping from a link target back to a note file:
    ``(path, ambiguous_paths)``.  The fragment after ``#`` drops and
    the leading ``../`` / ``./`` segments shave off; a path-shaped
    target (it holds a ``/``) matches the vault paths, a bare name
    matches the note names - one name picks the note, several names
    follow the engine's own answer (the shortest vault path wins when
    one note owns it, a depth tie returns the candidate paths for the
    picker), none returns ``(None, [])``."""
    text = str(target).partition("#")[0].strip()
    while text.startswith("../") or text.startswith("./"):
        text = text[3:]
    if not text:
        return (None, [])
    if "/" in text:
        for candidate in (text, text + ".md"):
            for path in note_paths:
                if _without_ext(path) == _without_ext(candidate):
                    return (path, [])
        return (None, [])
    hits = [p for p in note_paths if _note_name(p) == text]
    if len(hits) == 1:
        return (hits[0], [])
    if len(hits) > 1:
        # the engine's 0.26.0 answer: a name-only match with several
        # file hits picks the note of the shortest vault path (a depth
        # tie keeps the ambiguous state, as before) - the click opens
        # the note the pane's resolved state already names
        depth = min(p.count("/") for p in hits)
        shortest = [p for p in hits if p.count("/") == depth]
        if len(shortest) == 1:
            return (shortest[0], [])
        return (None, sorted(hits))
    return (None, [])


def _inline_tokens(line):
    """The inline tokens of one line, left to right:
    ``[(kind, text, start, end)]`` with the raw span (the delimiters
    included) as ``start`` / ``end``.  Kinds: text, code (backticks),
    math ($...$ and $$...$$), wikilink ([[target]]), embed (![[...]]),
    mdimage (![alt](target)), mdlink ([text](target)).  An unclosed
    opener stays plain text - the buffer's own characters never move."""
    tokens = []
    buf = []
    i = 0
    n = len(line)

    def flush():
        if buf:
            tokens.append(("text", "".join(buf), i - len(buf), i))

    def scan_pattern(pattern, kind, i):
        match = pattern.match(line, i)
        if match:
            flush()
            tokens.append((kind, match.group(0), match.start(),
                           match.end()))
        return match.end() if match else i + 1

    while i < n:
        ch = line[i]
        if ch == "`":
            j = line.find("`", i + 1)
            if j > i:
                flush()
                tokens.append(("code", line[i:j + 1], i, j + 1))
                i = j + 1
                buf = []
                continue
            buf.append(ch)
            i += 1
            continue
        if ch == "!":
            if _EMBED.match(line, i):
                i = scan_pattern(_EMBED, "embed", i)
                buf = []
                continue
            if _MD_IMAGE.match(line, i):
                i = scan_pattern(_MD_IMAGE, "mdimage", i)
                buf = []
                continue
            buf.append(ch)
            i += 1
            continue
        if line.startswith("[[", i) and _WIKILINK.match(line, i):
            i = scan_pattern(_WIKILINK, "wikilink", i)
            buf = []
            continue
        if ch == "$":
            match = _MATH.match(line, i)
            if match:
                flush()
                tokens.append(("math", match.group(0), match.start(),
                               match.end()))
                i = match.end()
                buf = []
                continue
            buf.append(ch)
            i += 1
            continue
        if ch == "[":
            match = _MD_LINK.match(line, i)
            if match:
                flush()
                tokens.append(("mdlink", match.group(0), match.start(),
                               match.end()))
                i = match.end()
                buf = []
                continue
            buf.append(ch)
            i += 1
            continue
        buf.append(ch)
        i += 1
    flush()
    return tokens


def line_wikilinks(line_text):
    """The ``[[target]]`` occurrences of one line, outside inline code
    and without the embeds: ``[(start, end, target)]`` with the raw
    span in line coordinates (the click mapping uses the columns)."""
    out = []
    for kind, raw, start, end in _inline_tokens(str(line_text)):
        if kind != "wikilink":
            continue
        out.append((start, end, _WIKILINK.match(raw).group(1).strip()))
    return out


def embed_names(text):
    """The ``![[...]]`` names one buffer carries, in document order,
    deduplicated (the superset the canvas figures pre-render from - a
    name inside a code fence never swaps, the solo-paragraph rule keeps
    it out)."""
    names = []
    seen = set()
    for line in str(text).split("\n"):
        for kind, raw, _start, _end in _inline_tokens(line):
            if kind != "embed":
                continue
            name = _EMBED.match(raw).group(1).strip()
            if name and name not in seen:
                seen.add(name)
                names.append(name)
    return names


def _wikilink_rows(resolve_result):
    """The wikilink rows of one resolve_note result, verbatim, in the
    engine's own order."""
    rows = []
    for row in (resolve_result or {}).get("broken_links", []):
        if row.get("link_type") == "wikilink":
            rows.append(row)
    return rows


# the four link states ride the engine's own words (the tray carries
# no copy of the closed set - the unpack names the shape loudly if the
# engine ever changes it)
(STATE_RESOLVED, STATE_BROKEN, STATE_AMBIGUOUS,
 STATE_FRAGMENT_MISSING) = sieve_notes.LINK_STATES


def _pending_by_line(rows):
    """``{line: [row, ...]}`` - the rows of one line keep the engine's
    order, so two equal targets on one line consume in turn."""
    pending = {}
    for row in rows:
        pending.setdefault(int(row.get("line") or 0), []).append(row)
    return pending


def _take_state(pending, line_no, target):
    """``(state, candidates)`` for one occurrence: the first
    unconsumed row of that line and target names the state, a link no
    row claims is resolved (the resolve_note result lists only the
    links that did not resolve)."""
    queue = pending.get(line_no)
    if queue:
        for index, row in enumerate(queue):
            if row.get("name") == target:
                del queue[index]
                return (row.get("state", STATE_RESOLVED),
                        row.get("candidates"))
    return (STATE_RESOLVED, None)


def line_link_states(link_states, line_no):
    """``{target: [(state, candidates), ...]}`` for one line, in the
    engine's own order - the editor's click mapping consumes one entry
    per occurrence, left to right."""
    pending = _pending_by_line(_wikilink_rows(link_states))
    out = {}
    for row in pending.get(int(line_no), []):
        out.setdefault(row.get("name"), []).append(
            (row.get("state", STATE_RESOLVED), row.get("candidates")))
    return out


def preview_links(text, link_states):
    """The preview's link list: one entry per ``[[target]]`` the body
    renders, in document order - ``{"line", "kind", "target", "state",
    "start", "end"}`` (the kind is the engine's link type word, the
    state one of the engine's four link states, the columns are line
    coordinates).  The front matter, code fences, math, raw html and
    comments render as text, so their ``[[...]]`` stays out; embeds
    are shown as the file name and stay out too."""
    rows = _wikilink_rows(link_states)
    pending = _pending_by_line(rows)
    tree = sieve_notes.block_tree(text)
    lines = text.split("\n")
    skip = set()
    for block in tree.get("blocks", []):
        if block.get("type") in PREVIEW_UNLINKED_BLOCKS:
            start, end = block.get("lines") or (0, 0)
            skip.update(range(start, end + 1))
    links = []
    for line_no, line in enumerate(lines, start=1):
        if line_no in skip:
            continue
        for kind, raw, start, end in _inline_tokens(line):
            if kind != "wikilink":
                continue
            target = _WIKILINK.match(raw).group(1).strip()
            state, candidates = _take_state(pending, line_no, target)
            entry = {"line": line_no, "kind": "wikilink",
                     "target": target, "state": state,
                     "start": start, "end": end}
            if candidates is not None:
                entry["candidates"] = list(candidates)
            links.append(entry)
    return links


# the preview's own stylesheet - a fixed light palette, the same
# arguments always produce the same bytes.
PREVIEW_CSS = (
    "body { color: #22262b; margin: 12px 16px; }"
    "h1, h2, h3, h4, h5, h6 { margin: 0.8em 0 0.35em; }"
    "p { margin: 0.35em 0; }"
    "pre.preview-frontmatter { background-color: #f0f1f3;"
    " color: #5c6673; padding: 6px 10px; }"
    "pre.preview-code { background-color: #f3f4f6; color: #44506a;"
    " padding: 6px 10px; }"
    "pre.preview-math { background-color: #f7f7f9; color: #44506a;"
    " padding: 6px 10px; }"
    "code { background-color: #f3f4f6; color: #44506a; }"
    "code.preview-math-inline { background-color: #f7f7f9; }"
    "blockquote { color: #5c6673; margin: 0.4em 0; padding-left: 10px; }"
    ".preview-callout { background-color: #f6f8fa; padding: 6px 10px;"
    " margin: 0.5em 0; }"
    ".preview-callout-label { color: #33517a; }"
    "table { border-collapse: collapse; }"
    "th, td { border: 1px solid #c9ced6; padding: 2px 8px; }"
    "a.link-resolved { color: #2b5a8c; }"
    ".link-broken { color: #a13c3c; }"
    ".link-ambiguous { color: #7a5c00; }"
    ".link-fragment_missing { color: #7a5c00; }"
    ".preview-embed, .preview-url { color: #82898f; }"
    ".preview-comment { color: #82898f; font-size: small; }"
    ".preview-raw { color: #5c6673; }"
)

# the one sheet the math rendering adds: the block's centering and its
# breathing room; the plain preview never carries it, so its bytes stay
# the 2.16.0 ones
PREVIEW_MATH_CSS = (".preview-math-block { text-align: center;"
                    " margin: 0.6em 0; }")

# the 2.41.0 sheet the diagram figures and the note rows add: the
# figure's own block, the horizontal scroll the wide canvases ride
# (the picture keeps its size - the pane scrolls, nothing scales) and
# the note rows under the figures.  A note without diagrams and
# without the math note never carries it, so its bytes stay the ones
# above.
PREVIEW_DIAGRAM_CSS = (
    ".preview-diagram { margin: 0.6em 0; }"
    ".preview-diagram-scroll { overflow-x: auto; }"
    ".preview-diagram img { display: block; }"
    ".preview-diagram-note { color: #82898f; font-size: small;"
    " margin: 0.2em 0 0.6em; }")

# the preview's own text colors, the hex strings the diagram SVGs
# ride instead of `currentColor` (the sheet above names the same
# colors in its body rule - the structural test reads the pairs off
# the sheets so the two cannot drift apart)
PREVIEW_TEXT_COLORS = {
    "light": "#22262b",
    "dark": "#d7dde5",
}


def preview_text_color(theme):
    """The sheet's own text color one preview render draws with (the
    dark word swaps the sheet, the color follows) - the same color the
    canvas figures and the canvas detail ride."""
    return PREVIEW_TEXT_COLORS["dark"] if theme == _PREVIEW_THEME_DARK \
        else PREVIEW_TEXT_COLORS["light"]

# the 2.24.0 dark sheet - the same selectors with the dark palette's
# own colors; the light preview never carries it, so its bytes stay
# the ones above
PREVIEW_DARK_CSS = (
    "body { color: #d7dde5; margin: 12px 16px; }"
    "h1, h2, h3, h4, h5, h6 { margin: 0.8em 0 0.35em; }"
    "p { margin: 0.35em 0; }"
    "pre.preview-frontmatter { background-color: #262c35;"
    " color: #8a9099; padding: 6px 10px; }"
    "pre.preview-code { background-color: #262c35; color: #a8b6cc;"
    " padding: 6px 10px; }"
    "pre.preview-math { background-color: #262c35; color: #a8b6cc;"
    " padding: 6px 10px; }"
    "code { background-color: #262c35; color: #a8b6cc; }"
    "code.preview-math-inline { background-color: #262c35; }"
    "blockquote { color: #9aa5b1; margin: 0.4em 0; padding-left: 10px; }"
    ".preview-callout { background-color: #262c35; padding: 6px 10px;"
    " margin: 0.5em 0; }"
    ".preview-callout-label { color: #8fb8e8; }"
    "table { border-collapse: collapse; }"
    "th, td { border: 1px solid #4a5563; padding: 2px 8px; }"
    "a.link-resolved { color: #7fb3e8; }"
    ".link-broken { color: #e08a8a; }"
    ".link-ambiguous { color: #d8b45a; }"
    ".link-fragment_missing { color: #d8b45a; }"
    ".preview-embed, .preview-url { color: #82898f; }"
    ".preview-comment { color: #82898f; font-size: small; }"
    ".preview-raw { color: #9aa5b1; }"
)

# the state words ride the engine's own LINK_STATES (derived above,
# no re-typed set): the css classes and the symbols are the pane's own
# display wording, keyed by the class the renderer emits
PREVIEW_STATE_CLASSES = {word: "link-" + word
                         for word in sieve_notes.LINK_STATES}
PREVIEW_STATE_SYMBOLS = {"link-broken": "×", "link-ambiguous": "？"}


def _state_style(state):
    """``(class, symbol)`` for one link state: the class derives from
    the engine's word, the symbol rides the class (the state never
    rides the color alone - the broken and the ambiguous carry one)."""
    cls = PREVIEW_STATE_CLASSES.get(state,
                                    PREVIEW_STATE_CLASSES[STATE_RESOLVED])
    return (cls, PREVIEW_STATE_SYMBOLS.get(cls, ""))


def _escaped(value):
    return html.escape(value, quote=False)


def _attr(value):
    return html.escape(value, quote=True)


def _render_inline(line, line_no, pending, links_out, math_out=None):
    """One pass over the line's tokens: the wikilink states are
    consumed in occurrence order, every rendered link appends its
    entry (line, kind, target, state and the line columns) to
    ``links_out`` - the anchors and the link list always agree.  With
    ``math_out`` every math token appends its record (line, LaTeX, the
    display mark) - the same spans the math switch reads."""
    parts = []
    for kind, raw, start, end in _inline_tokens(line):
        if kind == "text":
            parts.append(_escaped(raw))
        elif kind == "code":
            parts.append("<code>%s</code>" % _escaped(raw))
        elif kind == "math":
            if math_out is not None:
                math_out.append({"line": line_no, "latex": raw[1:-1],
                                 "display": raw.startswith("$$")})
            parts.append('<code class="preview-math-inline">%s</code>'
                         % _escaped(raw))
        elif kind == "wikilink":
            target = _WIKILINK.match(raw).group(1).strip()
            state, candidates = _take_state(pending, line_no, target)
            entry = {"line": line_no, "kind": "wikilink",
                     "target": target, "state": state,
                     "start": start, "end": end}
            if candidates is not None:
                entry["candidates"] = list(candidates)
            links_out.append(entry)
            cls, symbol = _state_style(state)
            if state == STATE_RESOLVED:
                parts.append('<a class="%s" href="%s">%s</a>'
                             % (cls, _attr(target), _escaped(target)))
            else:
                parts.append('<span class="%s">%s%s</span>'
                             % (cls, _escaped(symbol),
                                _escaped(target)))
        elif kind == "embed":
            name = _EMBED.match(raw).group(1).strip()
            parts.append('<span class="preview-embed">%s</span>'
                         % _escaped(name))
        elif kind == "mdimage":
            name = _MD_IMAGE.match(raw).group(2).strip()
            parts.append('<span class="preview-embed">%s</span>'
                         % _escaped(name))
        elif kind == "mdlink":
            label = _MD_LINK.match(raw).group(1)
            target = _MD_LINK.match(raw).group(2).strip()
            parts.append('%s <span class="preview-url">(%s)</span>'
                         % (_escaped(label), _escaped(target)))
    return "".join(parts)


_LIST_MARK = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")

# the rendered math elements (the inline token and the math block the
# renderer emits) - the shapes the math switch replaces
_MATH_INLINE_RE = re.compile(r'<code class="preview-math-inline">(.*?)</code>')
_MATH_BLOCK_RE = re.compile(r'<pre class="preview-math">(.*?)</pre>',
                            re.DOTALL)


def _display_math_content(lines):
    """The LaTeX inside one ``$$`` ... ``$$`` block pair, or ``None``
    when the first line does not open and the last line does not close
    with the pair (the one extraction both the math switch and the
    note rows read, so the two can never drift apart)."""
    lines = list(lines or [])
    if not lines:
        return None
    if not (lines[0].startswith("$$") and lines[-1].endswith("$$")):
        return None
    if len(lines) == 1:
        return lines[0][2:-2]
    return (lines[0][2:] + "\n" + "\n".join(lines[1:-1])
            + "\n" + lines[-1][:-2])


def _inline_math_substitute(match, unicode_only=False):
    """The inline element with the formula's own Unicode text (the
    engine's ``latex_to_unicode`` converts the simple expressions, the
    display keeps the formula's characters and never the code), or the
    engine's MathML, or the element itself when the engine refuses the
    formula (the verbatim text the plain preview shows).  With
    ``unicode_only`` the conversion stops after the Unicode pass - the
    surface without MathML keeps the verbatim element."""
    raw = html.unescape(match.group(1))
    if not (raw.startswith("$") and raw.endswith("$") and len(raw) >= 2):
        return match.group(0)
    fallback = sieve_notes.latex_to_unicode(raw[1:-1])
    if fallback.get("state") == "converted" and fallback.get("text"):
        return ('<code class="preview-math-inline">%s</code>'
                % _escaped(fallback["text"]))
    if unicode_only:
        return match.group(0)
    result = sieve_notes.latex_to_mathml(raw[1:-1])
    if result.get("state") == "rendered" and result.get("mathml"):
        return result["mathml"]
    return match.group(0)


def _block_math_substitute(match, unicode_only=False):
    """The math block element wrapped as the block div - with the
    formula's own Unicode text when the engine's ``latex_to_unicode``
    converts it, with the engine's display MathML when the engine
    renders the formula; every other block keeps the verbatim
    element.  With ``unicode_only`` the conversion stops after the
    Unicode pass."""
    raw = html.unescape(match.group(1))
    content = _display_math_content(raw.split("\n"))
    if content is None:
        return match.group(0)
    fallback = sieve_notes.latex_to_unicode(content)
    if fallback.get("state") == "converted" and fallback.get("text"):
        return ('<div class="preview-math-block">%s</div>'
                % _escaped(fallback["text"]))
    if unicode_only:
        return match.group(0)
    result = sieve_notes.latex_to_mathml(content.strip(), display=True)
    if result.get("state") == "rendered" and result.get("mathml"):
        return '<div class="preview-math-block">%s</div>' % result["mathml"]
    return match.group(0)


def _replace_math(doc, unicode_only=False):
    """The document with the rendered math elements swapped for the
    engine's MathML - the conversion rides the engine's own function
    alone; nothing here reads or rewrites LaTeX.  With
    ``unicode_only`` the swap stops after the Unicode pass (the
    MathML-less surface keeps the verbatim elements)."""
    doc = _MATH_INLINE_RE.sub(
        lambda m: _inline_math_substitute(m, unicode_only), doc)
    return _MATH_BLOCK_RE.sub(
        lambda m: _block_math_substitute(m, unicode_only), doc)


def _solo_canvas_figure(chunk, canvas_figures, records, images):
    """The figure markup of one solo canvas embed paragraph, or
    ``None``: the engine's own 0.35.0 ``--diagrams`` treatment draws a
    paragraph that carries nothing but one ``![[x.canvas]]`` embed (a
    figure inside a ``<p>`` would not be valid HTML - an embed inside a
    longer paragraph keeps the file-name form).  The figure rides the
    fence figures' own numbering, the engine's own missing-file note
    word under the image, no save line (the canvas is the vault's own
    file, not the note's fence)."""
    if len(chunk) != 1 or not canvas_figures:
        return None
    solo = canvases.SOLO_EMBED_RE.fullmatch(chunk[0].strip())
    if solo is None:
        return None
    figure = canvas_figures.get(solo.group(1).strip())
    if figure is None:
        return None
    index = len(records) + 1
    name = diagrams.figure_name(index)
    img = ('<img src="%s" width="%d" height="%d" alt="%s">'
           % (_attr(name), int(figure["width"]), int(figure["height"]),
              _attr(figure["alt"])))
    parts = ['<figure class="preview-diagram">',
             '<div class="preview-diagram-scroll">%s</div>' % img]
    caption = figure.get("caption")
    if caption:
        parts.append('<figcaption class="preview-diagram-note">%s</figcaption>'
                     % _attr(caption))
    parts.append("</figure>")
    records.append({"index": index, "start": 0, "state": "drawn",
                    "name": name, "width": int(figure["width"]),
                    "height": int(figure["height"]), "notices": []})
    images[name] = figure["svg"]
    return "\n".join(parts)


def render_preview(text, link_states, *, math=False, footnotes=False,
                   theme=None, lang="ja", scale=1.0,
                   math_unicode_only=False, canvas_figures=None):
    """The read-only preview of one buffer: ``{"html", "links",
    "headings", "diagrams", "images", "math_notes"}``.  ``html`` is a
    full document built from the engine's block tree (headings,
    paragraphs, lists, code, quotes, callouts, tables, rules; the
    front matter stays verbatim in a grey box, LaTeX stays verbatim in
    monospace, every text is escaped so nothing in the body acts as a
    tag).  ``links`` carries the rendered ``[[target]]`` occurrences
    with line, kind, target and state; ``headings`` is
    ``[(level, text)]`` in document order.  With ``math=True`` the
    rendered inline formulas and the ``$$`` math blocks carry the
    formula's own Unicode text when the engine's ``latex_to_unicode``
    converts it, the engine's MathML when it renders it (the refused
    formulas stay verbatim), and ``math_notes`` lists the formulas the
    export keeps as code - the note lines and the reason words only,
    the bodies stay out.  The `` ```mermaid `` fences ride the engine's
    own renderer since 2.41.0, and since 2.42.0 the `` ```chart ``
    fences and the mermaid shapes beyond the flowcharts (the pie, the
    gantt, the ER and the state lanes) ride it too: a drawn diagram
    shows as the figure
    image the pane loads (the SVG's ``currentColor`` swapped for the
    theme's own text color, the canvas size carried through
    ``scale``), the quiet note and the save line under it, a refused
    diagram keeps the code form with its own note line - ``diagrams``
    carries the per-figure records the note rows read, ``images`` the
    colored SVG texts.  ``lang`` is the screen's own language word
    (the engine's fixed words ride it).  With ``footnotes=True`` the body rides the
    engine's own footnote render pass (0.19.1) - the definition
    paragraphs leave the body, the references take the engine's own
    numbers and links, and the referenced definitions gather into the
    engine's own ``<section class="footnotes">`` at the end; the
    engine's HTML is used verbatim, Tray draws no footnote of its own.
    ``theme`` carries the engine's own theme word (an entry of the
    engine's ``EXPORT_THEMES`` - any other word raises); the engine's
    dark word swaps the sheet for the dark one, the default and
    ``None`` keep the light bytes.  2.45.0: ``canvas_figures`` carries
    the vault canvases one note's ``![[x.canvas]]`` embeds draw (the
    caller shapes them through the canvas lane) - a paragraph that
    carries nothing but one embedded canvas renders the figure form
    under the fence figures' own numbering (the engine's own 0.35.0
    ``--diagrams`` treatment), an embed inside a longer paragraph and
    a canvas the engine refuses keep the file-name form.  The same
    arguments always produce the same bytes; nothing here writes."""
    text = str(text)
    if theme is not None and theme not in sieve_notes.EXPORT_THEMES:
        raise ValueError("the preview theme must be one of the engine's "
                         "own words, got %r" % (theme,))
    rows = _wikilink_rows(link_states)
    pending = _pending_by_line(rows)
    tree = sieve_notes.block_tree(text)
    lines = text.split("\n")
    links = []
    headings = []
    body = []
    # 2.42.0: the mermaid and the chart fences ride the engine's own
    # fence parsers under one numbering (the block's start line keys
    # the code branch; the same numbering the engine's own checks read)
    diagram_block_map = {int(block["start"]): block
                         for block in diagrams.diagram_blocks(text)}
    diagram_records = []
    diagram_images = {}
    math_records = []
    canvas_figures = dict(canvas_figures or {})
    # the figure color: the sheet's own text color (the dark word swaps
    # the sheet, the color follows)
    color = preview_text_color(theme)

    def inline(line, line_no):
        """The rendered line; its link entries land in ``links``, its
        math records in ``math_records``."""
        return _render_inline(line, line_no, pending, links,
                              math_records if math else None)

    blocks = tree.get("blocks", [])
    index = 0
    while index < len(blocks):
        block = blocks[index]
        btype = block.get("type")
        start, end = block.get("lines") or (0, 0)
        chunk = lines[start - 1:end]
        if btype in ("frontmatter", "properties"):
            body.append('<pre class="preview-frontmatter">%s</pre>'
                        % _escaped("\n".join(chunk)))
        elif btype == "heading":
            no = start
            level = min(6, int(block.get("depth") or 0) + 1)
            raw = chunk[0] if chunk else ""
            title = raw.lstrip("#").strip()
            headings.append((level, title))
            body.append("<h%d>%s</h%d>" % (level, inline(title, no),
                                           level))
        elif btype == "paragraph":
            figure = _solo_canvas_figure(chunk, canvas_figures,
                                         diagram_records, diagram_images)
            if figure is not None:
                body.append(figure)
            else:
                rendered = "<br>".join(inline(line, start + offset)
                                       for offset, line in enumerate(chunk))
                body.append("<p>%s</p>" % rendered)
        elif btype == "list_item":
            items = []
            ordered = None
            while index < len(blocks) \
                    and blocks[index].get("type") == "list_item":
                s2, _e2 = blocks[index].get("lines") or (0, 0)
                line = lines[s2 - 1] if 0 < s2 <= len(lines) else ""
                if ordered is None:
                    ordered = line.lstrip()[:1].isdigit()
                match = _LIST_MARK.match(line)
                item = line[match.end():] if match else line
                items.append(inline(item, s2))
                index += 1
            tag = "ol" if ordered else "ul"
            body.append("<%s>%s</%s>" % (tag, "".join(
                "<li>%s</li>" % item for item in items), tag))
            continue
        elif btype == "quote":
            shaved = []
            for offset, line in enumerate(chunk):
                text_line = line.lstrip()
                if text_line.startswith(">"):
                    text_line = text_line[1:].lstrip()
                shaved.append(inline(text_line, start + offset))
            body.append("<blockquote><p>%s</p></blockquote>"
                        % "<br>".join(shaved))
        elif btype == "callout":
            first = chunk[0].lstrip() if chunk else ""
            label = ""
            if first.startswith(">"):
                first = first[1:].lstrip()
            if first.startswith("[!"):
                close = first.find("]")
                if close >= 0:
                    label = first[2:close].strip()
                    first = first[close + 1:].strip()
            rest = []
            for offset, line in enumerate(chunk[1:], start=1):
                text_line = line.lstrip()
                if text_line.startswith(">"):
                    text_line = text_line[1:].lstrip()
                rest.append(inline(text_line, start + offset))
            head = "<p><span class=\"preview-callout-label\">%s</span>%s</p>" \
                % (_escaped(label),
                   (" " + inline(first, start)) if first else "")
            body.append('<div class="preview-callout">%s</div>'
                        % (head + ("<p>%s</p>" % "<br>".join(rest)
                                   if rest else "")))
        elif btype == "code":
            fence = chunk[0] if chunk else ""
            inner = chunk[1:]
            if inner and (inner[-1].strip().startswith("```")):
                inner = inner[:-1]
            diagram_block = diagram_block_map.get(start)
            if diagram_block is not None:
                # 2.41.0 (mermaid) / 2.42.0 (the chart fences and the
                # other mermaid shapes): the engine's own renderer
                # draws the block - a drawn diagram rides the figure
                # image, a refused one keeps the code form with its
                # own note line (the block's numbering stays the
                # note's own, one numbering across the kinds)
                # 2.43.0: the call sits inside its own guard - one
                # engine crash (a raised exception or an unexpected
                # result shape) returns only its own block to the code
                # form with the one-line note, the other diagrams and
                # the preview itself stay on the page
                figure = record = svg = None
                try:
                    drawn = diagrams.preview_figure(
                        len(diagram_records) + 1, diagram_block, lang,
                        scale=scale, color=color)
                    if not (isinstance(drawn, tuple) and len(drawn) == 3):
                        raise TypeError("the unexpected figure shape")
                    figure, record, svg = drawn
                    if figure is None:
                        if not (isinstance(record, dict)
                                and isinstance(record.get("word"), str)
                                and isinstance(record.get("line"), int)
                                and isinstance(record.get("start"), int)):
                            raise TypeError("the unexpected failed record")
                    elif not (isinstance(figure, str) and isinstance(svg, str)
                              and isinstance(record, dict)
                              and isinstance(record.get("name"), str)):
                        raise TypeError("the unexpected drawn record")
                except Exception:
                    figure = svg = None
                    record = {"index": len(diagram_records) + 1,
                              "start": start, "state": "failed",
                              "word": "render_failed", "line": start}
                if figure is not None:
                    body.append(figure)
                    diagram_images[record["name"]] = svg
                    diagram_records.append(record)
                else:
                    body.append('<pre class="preview-code">%s</pre>'
                                % _escaped("\n".join(inner)))
                    body.append(diagrams.failed_note_html(
                        lang, record["word"], record["line"]))
                    diagram_records.append(record)
            else:
                body.append('<pre class="preview-code">%s</pre>'
                            % _escaped("\n".join(inner)))
        elif btype == "math":
            body.append('<pre class="preview-math">%s</pre>'
                        % _escaped("\n".join(chunk)))
            if math:
                content = _display_math_content(chunk)
                if content is not None:
                    math_records.append({"line": start,
                                         "latex": content.strip(),
                                         "display": True})
        elif btype == "comment":
            body.append('<div class="preview-comment">%s</div>'
                        % _escaped("\n".join(chunk)))
        elif btype == "html":
            rendered = "<br>".join(inline(line, start + offset)
                                   for offset, line in enumerate(chunk))
            body.append('<p class="preview-raw">%s</p>' % rendered)
        elif btype == "table":
            rows_html = []
            header_done = False
            for offset, line in enumerate(chunk):
                cells = [c.strip() for c in line.strip().strip("|")
                         .split("|")]
                if cells and all(re.fullmatch(r":?-{3,}:?", c)
                                 for c in cells if c != ""):
                    continue  # the separator row
                tag = "th" if not header_done else "td"
                header_done = True
                rendered = "".join("<%s>%s</%s>" % (
                    tag, inline(c, start + offset), tag)
                    for c in cells)
                rows_html.append("<tr>%s</tr>" % rendered)
            body.append("<table>%s</table>" % "".join(rows_html))
        elif btype == "rule":
            body.append("<hr>")
        index += 1

    if footnotes:
        # the 2.23.0 footnote draw choice: the body rides the engine's
        # own footnote render pass - the engine's HTML is used
        # verbatim (the definition paragraphs leave the body, the
        # references take the engine's numbers and links, the
        # referenced definitions gather into the engine's own
        # <section class="footnotes">), Tray draws no footnote of its
        # own.  The pass reads one block per line, so the blocks ride
        # their own lines here only (the default doc keeps the
        # previous bytes).
        joined = "\n".join(body)
        rendered, _counts = sieve_notes._footnote_render_pass(joined)
        body = rendered.split("\n")

    # 2.41.0: the math note line rides under the body (one line, the
    # formulas' own bodies stay out) - the rows read the engine's own
    # mathml verdict on the same spans the switch reads
    math_notes = []
    math_footer = ""
    if math:
        for record in math_records:
            verdict = sieve_notes.latex_to_mathml(
                record["latex"], display=record["display"])
            if verdict.get("state") != "rendered":
                math_notes.append({"line": record["line"],
                                   "reason": verdict.get("reason"),
                                   "command": verdict.get("command")})
        if math_notes:
            math_footer = diagrams.math_footer_html(lang, len(math_notes))
            body.append(math_footer)
    # the 2.24.0 dark pass: the engine's dark word swaps the sheet -
    # the light bytes stay exactly the ones the page has always drawn;
    # the 2.41.0 diagram sheet rides only when the body carries a
    # figure or a note row (a plain note keeps the previous bytes)
    sheet = PREVIEW_CSS
    if theme is not None and theme == _PREVIEW_THEME_DARK:
        sheet = PREVIEW_DARK_CSS
    extra_css = PREVIEW_MATH_CSS if math else ""
    if diagram_records or math_footer:
        extra_css += PREVIEW_DIAGRAM_CSS
    doc = ('<!doctype html><html><head><meta charset="utf-8">'
           "<style>%s</style></head><body>%s</body></html>"
           % (sheet + extra_css,
              "".join(body)))
    if math:
        doc = _replace_math(doc, unicode_only=math_unicode_only)
    return {"html": doc, "links": links, "headings": headings,
            "diagrams": diagram_records, "images": diagram_images,
            "math_notes": math_notes}
