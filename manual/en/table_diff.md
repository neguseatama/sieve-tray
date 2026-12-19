---
title: Compare Tables
page: table_diff
summary: Matches two CSV tables on the key columns and finds the kinds of change.
order: 12
---

## What it can do

Two CSV tables match on the key columns, and the rows that stayed the same, changed, went away, arrived or duplicated a key come out. The original files never change.

## How to use it

1. Choose Table A (CSV) and Table B (CSV), comma-separated.
2. Name the key columns (one is fine, several too: `id,region`).
3. Run. The output folder gains `handoff/` (the record) and `local/` (the row detail report).

## Reading the results

- Same: a row whose key matches and whose values did not move.
- Changed: a row whose key matches and whose values moved.
- Removed: a key that only Table A carries.
- Added: a key that only Table B carries.
- Duplicate key: a key that repeats inside one table.
- The record: the counts land in `handoff/`, the row detail in the `local/` report.

## Tips

- When the key columns sit in neither table, the run refuses. Check the names of the key columns.
- To even out the CSV's encoding and line endings first, [[normalize]] is the sure way.
