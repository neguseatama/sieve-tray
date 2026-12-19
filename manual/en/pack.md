---
title: Make materials
page: pack
summary: Builds the text for an AI out of a vault, with the inspection attached.
order: 20
---

## What it can do

The notes vault builds the materials text to hand to an AI. One line per note says what entered the materials, and a four-word inspection checks what is missing. The vault is only read.

## How to use it

1. Choose the vault and the starting note.
2. Decide the hops to follow, the template, the goal and the token budget.
3. Press "Build". The materials text comes out with the notes inside it (path, granularity, tokens), the totals and the four-word inspection.
4. Copy and save run only when the button says so. The save writes the materials text and the receipt file.
5. "Reproduce check" asks of a saved receipt whether the saved file is the same materials.

## Reading the results

- The notes in the materials: one line per note with the path, the granularity and the tokens.
- Totals: the notes and the token total.
- The inspection: the four kinds of findings - a reference outside the materials, a broken link, an unfilled blank and a note over the budget.
- The receipt: the record of the settings and the inputs the materials need to reproduce.

## Tips

- The selection takes three parts: narrowing to the connected component, narrowing by a condition (a predicate) and leaving out paths. Empty, they leave the materials untouched.
- To check a reply that came back on the materials, see [[reply_check]].
