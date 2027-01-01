---
title: Browse notes
page: notes
summary: Watches a vault read-only and reports what to tidy.
order: 19
---

## What it can do

The notes folder (the vault) is observed without writing a byte to the disk. Eight views - Overview, Findings, Tasks, Link Graph, Tags, Tidy Plan, Canvas and Calendar - read the vault as it stands.

## How to use it

1. Choose the vault folder (choosing a `.md` file makes its parent folder the target).
2. Run the observation and the view tabs above switch between the eight views.
3. A double click on a Findings or a Tasks row opens that row's note in [[editor]].
4. As needed, tick "Markdown checks", "Resolve links through aliases (aliases)", "Look for unreferenced attachments" or "Look for notes with the same content".

## Reading the results

- Overview: the vault-wide counts - the notes, the links, the tags and more.
- Findings: the points to tidy, such as broken links (a note that is not there, an ambiguous name, a missing heading), with the note and the line.
- Tasks: the unfinished, the done and the other counts per note. The task bodies never come out. Typing a due month (YYYY-MM) adds the month's due rows to the totals and the due column to the note table. Since 2.54.0 the "Kanban text" and "Sankey text" buttons answer the tasks' board text and flow text in the engine's own shape (the display is the engine's bytes). Since 2.56.0 the "Schedule (gantt)" and "Schedule (timeline)" buttons answer the due tasks' gantt text and timeline text in the same shape (the due rides the `📅` or `due::` forms naming a real calendar day, the states riding `[ ]`, `[/]` and `[x]`; the rows past the caps stay out, named through the notice and the exit code). "Copy" and "Save" take them out, and the save wraps the text in a ` ```mermaid ` fence into one new `.md` (an existing file is never overwritten, and the notes themselves are only read).
- Link Graph: how the notes' links connect, drawn with a focus note
  and a depth, a saved search as the filter, the tag or folder colors
  with their legend beside the figure, and a dashed mark on the notes
  without any link.
- Tags: the vault's tags with their counts.
- Tidy Plan: the plan of the tidying candidates that the observation suggests.
- Canvas: the vault's `.canvas` files with their path, nodes, edges, files, missing count and status. Opening a row draws that canvas (2.45.0). The original never changes.
- Calendar: the vault's own month calendar. The month box carries the vault's dated months, the newest one first, the week start is Monday or Sunday, and "Overlay due tasks" draws the month's due tasks beside the dated notes. The day counts sit under the figure, and Save writes the engine's own output as SVG, Markdown, HTML or JSON to the place you pick (an existing file is never written). 2.52.0: switching "Period" to "Year" draws the engine's yearly calendar. The year box carries the vault's dated years, the newest one first, and the summary under the figure answers the total and the count of the months with notes. Save writes the engine's own output as SVG, Markdown or JSON to the place you pick (an existing file is never written).
- Markdown checks: heading jumps, code fences without a language and frontmatter missing a required key join the findings.

## Tips

- The vault's attachments (images, PDFs and more) list in the [[attachments]] chapter; the materials building sits in [[pack]].
