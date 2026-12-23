---
title: Diagrams and math
page:
summary: See the mermaid diagrams and the LaTeX formulas of a note as pictures and characters in the preview, and carry the diagrams into the exports.
order: 35
---

## What diagrams and math do

You write diagrams (flowcharts) and formulas inside a note. The
preview of the **Write notes** screen turns a ` ```mermaid ` fence into
an SVG picture through the engine's own renderer (Sieve Notes), and a
diagram it cannot draw stays code with its reason in one line. A
formula in `$…$` or `$$…$$` shows as its own characters when the
conversion reaches it (`$\alpha+\beta$` shows `α+β`). The diagram code
and the LaTeX stay in the note's body exactly as written - the preview
never rewrites the note.

## How to write a diagram (flowchart, mermaid)

Put the fence into the note. The insert menu (Insert → Diagram
(flowchart)) places the same fence at the caret (one undo step takes it
back out).

````
```mermaid
flowchart LR
  A[Start] --> B[End]
```
````

The preview draws the fence as the SVG picture. The text color follows
the preview's own scheme (light / dark), and switching the scheme
redraws the diagrams. The image's size follows the screen's scale; a
diagram wider than the pane scrolls sideways (nothing scales it down).
The save line under the figure ("Save the SVG") writes that figure's
SVG where you pick (an existing file asks before the overwrite).

The subset carries the `flowchart` and the `graph` forms. A shape
outside the subset draws as a square, a line outside the subset draws
as a solid arrow, and a group (subgraph) draws without its frame. The
color, shape, click and directive settings stay unused.

## How to write a formula (LaTeX)

Inline rides `$x^2$`, display rides `$$…$$`. The preview shows the
expressions the engine's Unicode conversion reaches as their own
characters; the ones it does not reach show through the engine's MathML
render (when the offline viewer works here); the rest stay code.

The preview can carry one note line: "N formula(s) stay code in the
export". Pressing it opens the list of those formulas (the reason's own
name and the line) - the list carries no formula bodies. The LaTeX in
the editor never changes.

## Reading the result

- A drawn diagram can carry the quiet note "N line(s) are not drawn".
  Pressing it opens the list of the kinds' names and the note lines; a
  list row moves the editor to that line.
- A diagram the engine refused keeps the code form with its own note
  line: "This diagram does not draw: 〈the reason's name〉 (line N)".
- Every reason name answers one engine word one to one (for example
  `unsupported_subgraph` is "The group (subgraph) draws without its
  frame", `bad_edge` is "The line's spelling is not right").

## The exports

The export screens (the write screen's HTML export, the Export site
page) carry the "Include the diagrams as pictures" choice (the HTML,
the site and the book lanes). It starts on and the choice is saved.
On, the export rides the engine's own `--diagrams` behavior and the
fences export as the drawn SVG figures. Off, the fences stay code (the
output matches the previous releases' bytes).

The slides lane shows the choice disabled with its one-line reason (the
slides export takes no diagrams argument). The result tables carry the
failed-diagram counts with the error words' own names; the formula
counts ride the math rows (the rendered and the code-stayed formulas)
when the MathML render is on.

## The checks

The Browse notes screen gains two checks: Diagram checks and Math
checks. The diagram check lists the syntax errors
(`mermaid_syntax_error`) and the constructs without support
(`mermaid_unsupported`) with the note and the line; the math check
lists the formulas the export keeps as code (`math_not_rendered`). A
click opens the note at that line. The list carries no formula bodies
and no diagram code.

## Hints

- The diagram code stays the note's body. The preview and the exports
  never rewrite the `.md` file.
- A note with two or more diagrams exports without a duplicate arrow id
  inside one chapter (the engine numbers the figures per document).
- The screen words and the engine words' correspondence table rides
  `docs/diagrams-and-math.md`.
