---
title: Normalize
page: normalize
summary: Builds copies with one shared encoding and even line endings.
order: 15
---

## What it can do

Text, JSON and CSV files come out as copies in UTF-8 with even line endings. The encoding is never guessed: without an instruction, a file that is not UTF-8 refuses with the list of candidates.

## How to use it

1. Choose the input and the output.
2. A file that is not UTF-8 refuses with the candidate list, unless the encoding is given (for example `cp932`). With the encoding given, the file reads in that encoding and writes as UTF-8.
3. Run as "Observe only" and the observation runs alone, building no copies.

## Reading the results

- `replacement_char` / `c1_controls` / `nul_bytes` / `utf8_invalid` / `mixed_newlines`: the five words of the mojibake signs. They say, in order: a replacement character is there, control characters run in a row, NUL bytes are there, bytes do not read as UTF-8, and the line endings mix.
- `in_content`: the word that says the change target sits inside comments, tracked changes or hidden sheets and slides (the observation alone comes out).
- The candidate list: the list that comes out when no encoding is given, as the ways the file might read.

## Tips

- The tidied CSV feeds [[table_diff]] as it is.
- The rules and the JSON / CSV shapes sit in the normalize-format of docs.
