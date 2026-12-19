---
title: Draw
page: draw
summary: Draws lots from a roster and a published seed, so anyone can reproduce the result.
order: 27
---

## What it can do

A roster and a seed string published beforehand make a draw whose result anyone can reproduce. The order comes from the seed and the groups are dealt round-robin.

## How to use it

1. Choose the roster file (one item per line).
2. Decide the seed string and write it (publishing it before the result is the basic habit).
3. Decide the split: a number of groups or a number of members per group.
4. Choose the output folder and run. The named groups land at `local/draw-result.json` and the record at `handoff/draw-receipt.json`.

## Reading the results

- The group list: the names in order per group, dealt round-robin from the top of the roster.
- The record: the roster's checksum, the seed and the result's checksum. No names come out.
- The check: the same seed and the same roster give the same result to whoever runs it. The record's checksums confirm it.

## Tips

- The procedure and the way to check it sit in the draw-procedure of docs.
- Tidying the roster's file names sits in the [[rename]] chapter.
