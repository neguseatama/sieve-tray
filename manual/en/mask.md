---
title: Masking
page: mask
summary: Masks folder files by rules and PNG images by areas.
order: 6
---

## What it can do

The two operations of Sieve Redact live on one screen: masking the text of a folder through a rules file, and hiding parts of a PNG image through the area editor. The original files never change. A whole-folder run processes the folder in one pass and gives the same value the same symbol in every file.

## How to use it

1. Text masking: choose the input folder and the rules file (`.json`) and run.
2. Whole-folder masking: choose the folder and press "Run whole folder" with the same rules file as the text masking. The output is a new folder that keeps the input's folder structure. When an output of the same name already exists, the run refuses and does nothing.
3. Image masking: choose a PNG, open the area editor, drag the areas to hide, save the settings and run.
4. The kind of settings decides the targets: an area-only setting takes PNGs, a rules file or a bundled setting takes `.txt` / `.md`. Files that do not match come out as not applicable.
5. Every run leaves one line in [[sanitize_history]].

## Reading the results

- Masked items: the number of hidden places.
- Integrity: the result of the output files' byte check (an image re-encode verifies the pixel integrity instead).
- Failed: the files that could not be read or processed.
- Not applicable: the files that did not match the kind of settings. They are counted apart from the failures.
- The record: the record of a folder run; every output carries one.
- The whole-folder run's result: the totals (the files processed, the masked items, the files not processed, the hidden folders not processed, the matches in file names), the symbol table (symbol, occurrences, files) and one row per file (index, masked items, the consistency check). No body text and no paths come out. When a word matched inside a file name, one line says the file name stays as it is. The receipt file is `receipt.json` inside the output folder.

## Word document masking

Choose one Word document (`.docx`) or a folder and press "Run the Word document" with the same rules file as the text masking. A file input writes a new `.docx` into the export folder and replaces an output of the same name; a folder input runs the whole-folder masking into a new folder. By default the comments are removed, the document properties (the author and the last modifier) are emptied, and the tracked changes ride the accepted body text. The two choices "Keep the document properties" and "Keep the comments" keep them (a kept comment is masked through the same rules). The result table carries the per-part counts, the comments removed, the revisions accepted, the properties emptied, the parts not processed, the "docx integrity" and the "Pattern residue in the output".

## Tips

- The image area settings save and serve again: the same settings apply to every PNG of a folder.
- The whole-folder run's receipt carries each file's masked items and the consistency check. The same value keeps the same symbol across the files, so the value correspondence stays readable on the receiving side too.
