---
title: Export site
page: export_site
summary: Writes a vault as one static HTML site whose links reach their notes.
order: 22
---

## What it can do

The notes vault writes out as one static HTML site whose links reach their notes. The whole vault or the range that follows from a starting note can be chosen. The screen carries the counts and the digest only - the note bodies never appear on it.

## How to use it

1. Choose the vault and the destination, and decide the selection of the notes to write (the range that follows from the starting notes takes three parts: narrowing to the connected component, narrowing by a condition (a predicate) and leaving out paths. Empty, they leave the selection untouched).
2. "Check" runs the export in a temporary folder, shows the counts and the manifest digest, and always removes the temporary folder.
3. "Export" writes into the chosen folder and shows on the screen whether the manifest digest matches the check's.
4. The theme (Standard, Dark, Print), the tag pages, the date pages, the footnote drawing, the code coloring and the paper, orientation and margin are choices.
5. The format switch writes the selection as one e-book (EPUB) file instead. The book carries the cover, the author, the description, the publisher and the rights, and a chosen cover adds the cover page at the book's start.
6. The graph items are choices too (each off by default): "List the backlinks on each page" (each page lists the notes that link to it, under the body), "Draw a neighborhood graph on each page" (a small figure of the notes around it, depth 1 to 3), "Write the whole-site graph page" (`graph.html`), and "Graph color coding" (none, tag, folder; it picks up when one of the graph items is on).
7. The calendar items are choices too (each off by default): "Write the monthly calendar into the date pages" puts a month grid of that month's dated notes onto the date pages (it picks up when the date pages choice is on), and "Overlay the due tasks" draws the tasks that fall due onto each day of the calendar (it picks up when the monthly calendar is on). The line under the two items names the reason while one cannot ride yet. The calendar pages (`dates/2026-12.html` and friends) ride the file count as it comes. A page where nothing new is chosen writes the same bytes the previous version wrote.

## Reading the results

- Counts: the number of notes written.
- The manifest digest: the checksum that folds the export's contents into one value. When the check and the export share the value, the same contents were written.
- The footnote count: the number of `[^id]` footnotes drawn, numbered.
- Notices: when the return carries a notice, its name shows above the result (the `graph_empty` line means no notes to draw, so graph.html was not written).

## Tips

- One note as slides sits in the [[slides]] chapter. The alias link resolution through the frontmatter serves the site and the e-book alike.
