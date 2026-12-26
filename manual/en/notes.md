---
title: Browse notes
page: notes
summary: Watches a vault read-only and reports what to tidy.
order: 19
---

## What it can do

The notes folder (the vault) is observed without writing a byte to the disk. Seven views - Overview, Findings, Tasks, Link Graph, Tags, Tidy Plan and Canvas - read the vault as it stands.

## How to use it

1. Choose the vault folder (choosing a `.md` file makes its parent folder the target).
2. Run the observation and the view tabs above switch between the seven views.
3. A double click on a Findings or a Tasks row opens that row's note in [[editor]].
4. As needed, tick "Markdown checks", "Resolve links through aliases (aliases)", "Look for unreferenced attachments" or "Look for notes with the same content".

## Reading the results

- Overview: the vault-wide counts - the notes, the links, the tags and more.
- Findings: the points to tidy, such as broken links (a note that is not there, an ambiguous name, a missing heading), with the note and the line.
- Tasks: the unfinished, the done and the other counts per note. The task bodies never come out.
- Link Graph: how the notes' links connect, drawn with a focus note
  and a depth, a saved search as the filter, the tag or folder colors
  with their legend beside the figure, and a dashed mark on the notes
  without any link.
- Tags: the vault's tags with their counts.
- Tidy Plan: the plan of the tidying candidates that the observation suggests.
- Canvas: the vault's `.canvas` files with their path, nodes, edges, files, missing count and status. Opening a row draws that canvas (2.45.0). The original never changes.
- Markdown checks: heading jumps, code fences without a language and frontmatter missing a required key join the findings.

## Tips

- The vault's attachments (images, PDFs and more) list in the [[attachments]] chapter; the materials building sits in [[pack]].
