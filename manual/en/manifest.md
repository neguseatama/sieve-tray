---
title: Manifest & Check Code
page: manifest
summary: Folds a folder's contents into one table that can be checked later.
order: 26
---

## What it can do

A folder's contents fold into one table (path, size, SHA-256) with the whole-folder checksum attached. Tying a key file adds a check code, and checking then needs the same key file. The original files never change.

## How to use it

1. Choose the input folder and the output folder. The key file is optional.
2. Run "Write the file list". The record lands at `handoff/manifest-receipt.json` and the detailed list in `local/`.
3. Tick "Also write the browser check page (verify.html)" and `verify.html` lands in `handoff/`, ready for a browser check without installing anything.
4. The difference of two folders runs with the second folder named as the one to compare against.
5. The receiving side checks the match with `verify`.

## Reading the results

- Checksum (hash value): the SHA-256 value computed from a file's bytes.
- The whole-folder checksum: the folder's whole contents folded into one value.
- The check code: the value that says "the holder of this key gave these contents this code". It serves no check without the key file.
- The difference: the list of the files that arrived, left or changed, against the folder to compare against.

## Tips

- The record's shape and the check code's rules sit in the manifest-format of docs.
- The whole-submission pass sits in [[gate]]; the draw sits in [[draw]].
