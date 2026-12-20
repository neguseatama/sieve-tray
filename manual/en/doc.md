---
title: Check Documents
page: doc
summary: Lists the documents of a folder and watches for anything hidden from human eyes.
order: 7
---

## What it can do

Give the screen a folder and every document inside is sorted and observed one by one, with the results gathered in one table. Sieve Lens reads the documents and looks for what a human cannot see but a parser can.

## How to use it

1. Name the folder in the input field above, or pick files.
2. Press "Run Scan". The window stays usable while the scan runs.
3. The table sorts by a click on a column heading. The file-name filter and "Flagged only" narrow the rows.
4. A double click on a row opens the detail window with the result per observation axis and the backing, the score and the reason.
5. The results export into an HTML or a Markdown report.

## Reading the results

- `RED` / `YELLOW`: the signals of a check ([[reading-results]]).
- unobserved: a row whose observation did not establish. It carries one of the three shades and a reason word.
- Mask: the short name and state of the file behind the row.
- The detail window: the backing, the score and the reason the engine recorded, per observation axis.

## Office document observation

Excel workbooks (`.xlsx`) and PowerPoint presentations (`.pptx`) join the Word document in the same observation. The kinds are the workbook's hidden sheet, hidden row, hidden column, cell note and defined name, the presentation's hidden slide and slide note, and the document properties (the author and the last modifier) the three formats share. The detail window a double-click opens carries the "Office document observation" table: the kind (with its own explanation), the position and the count. They read the engine's observation rows as they are, and the text of a comment, a note or a memo never appears.

## Tips

- A run of the same folder stays in [[history]], so the results read again without a new run.
- Plain text (`.txt` / `.md`) also goes through the observation of [[text]] and [[audit]].
