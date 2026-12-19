---
title: Clean Metadata
page: clean
summary: Builds copies with the bundled metadata of documents and images removed, before you hand them over.
order: 14
---

## What it can do

PDF, JPEG, PNG and Office files come out as copies with their metadata removed. The pages, the images and the document bodies stay as they are. The original files never change.

## How to use it

1. Choose the target folder (or files) and the output folder.
2. Run. The cleaned copies and the record land in `handoff/`.
3. `verify` checks that the output is exactly what the export wrote.

## Reading the results

- `handoff/`: the folder you may hand over, with the cleaned copies.
- `local/`: the folder you keep, with the list of the removed values. The record carries the counts only.
- The record (`clean-receipt.json`): the record of the run with the number of targets and the number of removed items.
- Not observed: on a document after the clean, it says the removed metadata no longer comes out of the observation. It is not a promise about any other property.

## Tips

- The list of what each format removes and keeps sits in the clean-metadata of docs.
- [[normalize]] tidies text and tables; [[gate]] runs the whole submission in one pass.
