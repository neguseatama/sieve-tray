---
title: Detect Universal Statements
page: audit
summary: Finds the sentences of the form every X is Y, with their backing.
order: 11
---

## What it can do

Among the sentences of the scanned `.txt` / `.md`, the universal claims of the form "every X is Y" come out with their backing. A universal without backing lands in the table as a candidate for a misreading or an invention.

## How to use it

1. Name the folder in the input field above, or pick files.
2. Press "Run Scan". The flagged sentences come out, one per row.
3. A double click on a row reads the detail, including the Certainty Markers section.
4. The vocabulary file of the certainty markers swaps in Settings (an empty field reads the bundled default).

## Reading the results

- `RED`: a universal sentence without backing.
- `YELLOW`: a universal built on a sample only, or a measured value without backing.
- Backing: the word says the kind - `theorem` (a proof), `enumerated` (every case listed), `sample` (a sample).
- The matched vocabulary pattern: the shape of the expression the sentence fell into.
- Scope: the range the sentence claims.

## Tips

- The detection rides the same scan as [[doc]]. The passage observation sits in [[text]].
