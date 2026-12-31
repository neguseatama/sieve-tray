---
title: Diagrams and math
page:
summary: See the mermaid diagrams, the chart fences and the LaTeX formulas of a note as pictures and characters in the preview, and carry the diagrams into the exports.
order: 37
---

## What it can do (diagrams, flowcharts, mermaid, charts, formulas, LaTeX)

You write diagrams (flowcharts) and formulas inside a note. The
preview of the **Write notes** screen turns a ` ```mermaid ` fence into
an SVG picture through the engine's own renderer (Sieve Notes). Since
2.42.0 the pie, the Gantt chart, the ER diagram and the state diagram
forms and the ` ```chart ` fences (the bar, the line and the pie) draw
as the same pictures. Since 2.45.0 the sequence diagram, the mind map
and the timeline forms draw as the same pictures too. Since 2.46.0 the
class diagram draws as the same picture, and since 2.49.0 the journey
and the quadrant chart draw as the same pictures too. Since 2.51.0 the
git graph (`gitGraph`) draws as the same picture too. Since 2.52.0 the
kanban and the flow (Sankey) diagrams draw as the same pictures, and
since 2.54.0 the XY chart (`xychart-beta`) draws as the same picture
too, and since 2.55.0 the packet diagram (`packet-beta`) and the block
diagram (`block-beta`) draw as the same pictures. The
text color follows the preview's own scheme (light / dark), and
switching the scheme redraws the diagrams. The image's size follows the
screen's scale; a diagram wider than the pane scrolls sideways (nothing
scales it down).

A formula rides `$…$` or `$$…$$`. The expressions the engine's Unicode
conversion reaches show as their own characters (`α`, `√`, and
friends); the ones it does not reach show through the engine's MathML
render (when the offline viewer works here); the rest stay code.

The diagram code and the LaTeX stay in the note's body exactly as
written. The preview and the exports never rewrite the note's `.md`
file.

## How to use it (writing the fences and the formulas)

A diagram is the ` ```mermaid ` fence in the note. The subset carries
thirteen forms: the `flowchart` and the `graph`, the `pie`, the `gantt`,
the `erDiagram`, the `stateDiagram-v2`, the `sequenceDiagram`, the
`mindmap`, the `timeline`, the `classDiagram`, the `journey`, the
`quadrantChart` and the `gitGraph`. A chart rides the
` ```chart ` fence (the `type` is one of `bar`, `line` and `pie`; the
`labels` and the `values` lines pair up). A shape outside the subset draws
as a square, a line outside the subset draws as a solid arrow, and a
group (subgraph) draws without its frame. The color, shape, click and
directive settings stay unused. The keys outside the subset stay
unused (the note line names them). In a class diagram, the lines that
start with `note`, `namespace`, `direction`, `click`, `cssClass` and
`title` stay undrawn (the note line names them).

A paragraph that carries nothing but one `![[name.canvas]]` embed draws
that canvas's figure in the preview (2.45.0; only a `.canvas` of the
vault draws, an embed inside a longer paragraph keeps the file-name
form).

The insert menu carries seventeen fences (2.41.0's "Diagram (flowchart)"
plus 2.42.0's "State diagram", "Chart", "Gantt chart" and "ER
diagram", plus 2.45.0's "Sequence diagram", "Mind map" and
"Timeline", plus 2.46.0's "Class diagram", plus 2.49.0's "Journey
diagram" and "Quadrant chart", plus 2.51.0's "Git graph", plus
2.52.0's "Kanban" and "Flow (Sankey)", plus 2.54.0's "XY chart", plus
2.55.0's "Packet diagram" and "Block diagram").
Each places its fence at
the caret in one undo step, the screen's own language inside (the
English screen carries `Draft`, `Count`, `Jan`, and friends; the
class, kanban, sankey and XY chart fences ride the same bytes in both
languages).
The same menu's "Canvas embed" picks one
of the vault's `.canvas` files and places the `![[name.canvas]]` line
(2.45.0; only the vault's own `.canvas` files are the choices).

The save line under a figure ("Save the SVG") writes that figure's SVG
where you pick (an existing file asks before the overwrite).

A formula rides inline `$x^2$` and display `$$…$$`. The LaTeX in the
editor never changes.

## Reading the results

- A drawn diagram can carry the quiet note "N line(s) are not drawn".
  Pressing it opens the list of the kinds' names and the note lines; a
  list row moves the editor to that line.
- A diagram the engine refused keeps the code form with its own note
  line: "This diagram does not draw: 〈the reason's name〉 (line N)".
  A chart's example is "The labels and the values do not line up"
  (`length_mismatch`), the gantt's "A duration is not right"
  (`bad_duration`), the ER's "A relation's spelling is not right"
  (`bad_relation`), the journey's "The journey carries no task"
  (`journey_none`), the quadrant chart's "The axis line's shape
  does not read" (`bad_axis`) and the git graph's "The git graph
  carries no commit" (`git_none`).
- When the export keeps formulas as code, the preview carries one note
  line: "N formula(s) stay code in the export". Pressing it opens the
  list of those formulas (the reason's own name and the line) — the
  list carries no formula bodies.
- Every reason name answers one engine word one to one (for example
  `unsupported_subgraph` is "The group (subgraph) draws without its
  frame", `bad_edge` is "The line's spelling is not right"; the table
  rides `docs/diagrams-and-math.md`).

The export screens (the write screen's HTML export, the Export site
page) carry the "Include the diagrams as pictures" choice (on by
default, the choice is saved). On, the export rides the engine's own
`--diagrams` behavior and the fences export as the drawn SVG figures.
Off, the fences stay code (the output matches the previous releases'
bytes). The slides lane shows the choice disabled with its one-line
reason. The result tables carry the failed-diagram counts with the
error words' own names; the formula counts ride the math rows when the
MathML render is on.

The Browse notes screen gains two checks: Diagram checks and Math
checks. The diagram check lists the syntax errors
(`mermaid_syntax_error`) and the constructs without support
(`mermaid_unsupported`) with the note and the line; the math check
lists the formulas the export keeps as code (`math_not_rendered`). A
click opens the note at that line. The list carries no formula bodies
and no diagram code.

## Tips

- A note with two or more diagrams exports without a duplicate arrow id
  inside one chapter (the engine numbers the figures per document).
- The screen words and the engine words' correspondence table rides
  `docs/diagrams-and-math.md`.
- The subset is the engine's own closed vocabulary; the diagram types
  outside it join when the engine carries them (2.46.0's arrival is
  the class diagram, 2.49.0's the journey and the quadrant chart,
  2.51.0's the git graph, 2.52.0's the kanban and the flow diagram,
  2.54.0's the XY chart, 2.55.0's the packet and the block diagrams).
