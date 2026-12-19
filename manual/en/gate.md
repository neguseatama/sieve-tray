---
title: Export for Sharing
page: gate
summary: Tidies a submission folder into a shareable form in one pass: visible text only, personal information masked, hidden characters observed.
order: 4
---

## What it can do

Before a submission goes to an AI or to another person, one input folder runs three steps together: the visible text alone comes out, the personal information is masked, and the hidden characters are observed. The original files keep every byte.

## How to use it

1. Choose the input folder (the submissions) and the output folder.
2. If needed, choose whether names and mail addresses turn into numbered symbols like `[REDACTED]1`, whether the same value keeps the same symbol, whether file paths stay out of the record, and whether the input files' fingerprints stay out of the record.
3. Press "Export for sharing". The output folder gains `handoff/` (the files you may hand over) and `local/` (the detailed report you keep).
4. Hand over the contents of `handoff/` only. The record (`gate-receipt.json`) travels in the same folder.
5. Press "Verify export record" to check that the handed-over files are exactly the exported ones.

## Reading the results

- `handoff/`: the files you may hand over and the record.
- `local/`: the detailed report with excerpts of the original text. It does not travel.
- `[REDACTED]1`, `[REDACTED]2` …: the symbols of the masked personal information, numbered in order of appearance. With "Same value, same symbol" on, the same value keeps the same symbol.
- The record (`gate-receipt.json`): the record of the run with counts and checksums only - no body text, no names.
- The `verify` result: the files are the exported ones and the run reproduces under the same settings.
- "Self-check with samples": the run that matches the bundled sample pack's expected observations. The export target is a temporary folder only.

## Tips

- In a PDF the observation covers the characters a page never paints, characters too small to read, characters painted outside the page, characters on hidden layers and white characters without a background.
- A white character painted over a colored shape stays in the output as text a human can read.
- A Markdown comment counts as text a human cannot see.
