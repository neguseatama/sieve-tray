---
title: Attachments
page: attachments
summary: Lists a vault's attachments read-only and shows how each one is used.
order: 24
---

## What it can do

The vault's attachments (images, PDFs and more) list read-only. Which notes use each one, which sit unused and which share the same bytes come out. The table carries the counts, the paths and the hashes only.

## How to use it

1. Choose the vault (in [[editor]], "See this vault's attachments" fills the input field with the open vault).
2. Run the observation and the two tables - the summary and the list - refresh.
3. Choosing a duplicate row highlights the group that shares the bytes. A row copies its path or shows its folder.
4. The results save as JSON.

## Reading the results

- The summary table: the vault-wide counts - the attachments, the ones in use, the unused ones and the duplicates.
- The list table: per attachment, the path, the size, the `sha256` (the checksum) and the number of notes that use it.
- Duplicates: the attachments that share the same `sha256`. It says the bytes are the same.

## Tips

- The unused attachments also come out of the Findings of [[notes]] ("Look for unreferenced attachments").
