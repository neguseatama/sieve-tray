---
title: History
page: history
summary: Reads the records of past runs again from the local database.
order: 29
---

## What it can do

Every scan and every anonymization run is recorded in the local SQLite database (`~/.sieve_tray/history.db`). This page reads the past runs again, without running them once more.

## How to use it

1. Choosing a row of the table reads that run's results.
2. A double click on a row reads the detail.
3. "Clear History" removes the local records.

## Reading the results

- Time (UTC) / Folder: when the run happened and the folder it read.
- Groups / Documents / Compare Code / Text Pairs / Audit: the counts per kind of run.

## Tips

- The masking runs' records sit in the [[sanitize_history]] chapter; the observation screen sits in [[doc]].
