---
title: Compare Submissions
page: cohort
summary: Compares the submissions of a folder in every pair and finds the pairs too similar to be chance.
order: 8
---

## What it can do

The submissions collected in a folder compare in every pair, and the pairs too similar to be chance come out. Text compares through overlapping passages, Word and PDF through hidden characters, Python through matching structure, and the other languages through a shared method.

## How to use it

1. Choose the input folder (one subfolder per submitter) and the output folder.
2. The material every submitter shares - the assignment text or a template - goes into "Base documents (optional, multiple)" and leaves the overlaps.
3. Run "Compare". The output folder gains `handoff/` (the record) and `local/` (the comparison report).
4. "Verify comparison record" checks the record against the files.

## Reading the results

- The similar pairs: the list of candidates to review. It is not a verdict.
- Where the overlap sits: the report carries the character positions.
- The `handoff/` record: counts only. With `--no-paths`, the names give way to sequence numbers instead of file names that carry personal names.
- The `local/` comparison report: the detailed report of which pair overlaps where.

## Tips

- The record's vocabulary and the way the overlaps are counted are detailed in the receipt-reference of docs.
- [[rename]] serves to tidy the names first.
