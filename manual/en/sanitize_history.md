---
title: Masking History
page: sanitize_history
summary: Reads the record of every masking run again.
order: 30
---

## What it can do

Every masking run - folders and single images alike - leaves one line on this page. The table refreshes as soon as a run ends, and the past runs read again.

## How to use it

1. Read the rows of the table: each run's time and result.
2. "Clear History" removes the local records.

## Reading the results

- Time (UTC) / Folder: when the run happened and the folder it read.
- Config: the name of the settings file the run used.
- Output: where the output went.
- Files (ok): the number of files the run processed.
- Masked: the number of hidden places.
- Integrity fail: the number of files whose output check failed. 0 says every check passed.

## Tips

- The masking screen sits in [[mask]]; the scan history sits in [[history]].
