---
title: Reading the results
page: 
summary: The words that the results of every screen share.
order: 2
---

## What it can do

The words that every screen's results share are read here once. The words that only one screen shows sit in that screen chapter's "Reading the results".

## How to use it

1. Find the unfamiliar word in a result table or a summary line.
2. Look it up in the list below, or in the screen chapter's "Reading the results".

## Reading the results

- `RED` / `YELLOW`: the signals of a check. `RED` marks a state without backing, `YELLOW` a state with backing on part of it.
- unobserved: the report that an observation did not establish. It is not the report that everything is fine. The rows come in three shades.
- Light amber: a row that the file side lets the tool observe.
- Gray: a row that the engine side could not observe.
- Lighter gray: a row that this tool keeps out of scope by design.
- `handoff/`: the output folder that holds the files you may hand over.
- `local/`: the output folder that holds the files you keep - the detailed reports.
- The record (`*-receipt.json`): the record of a run. It carries counts and checksums only - never body text or names.
- `verify`: the check that matches the record and the files left in the output folder, so nothing changed after the export.
- Checksum (hash value): the SHA-256 value computed from a file's bytes. The same value means the same bytes.

## Tips

- The observation words keep one spelling across the screens, the README and the written reports.
- The basic habit: hand over the contents of `handoff/` only, and keep `local/` at hand.
