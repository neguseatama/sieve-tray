---
title: Anonymize Tables
page: crowd
summary: Turns a table into a shareable form without exposing any single person's values.
order: 5
---

## What it can do

Reads a CSV, JSON, XML or Excel table, rearranges the rows so that no single person's values can be guessed, and writes the result. When the requested k cannot be reached, the run refuses and writes no output file. The original file never changes.

## How to use it

1. Choose the table file (`.csv` / `.json` / `.xml` / `.xlsx`; the encoding is never guessed - the file reads as UTF-8 or CP932).
2. "Inspect Table" lists the columns with their distinct counts, empty values, unique rates and suggested roles.
3. Write the anonymization config in "Config (JSON)" and declare the target columns (qi). The config saves and loads again.
4. "Dry Run" compares the alone-rows counts before and after, without writing anything.
5. If needed, "Generate Key" builds the pseudonymization key, then run. Every run leaves one line in the page's run history (the latest 20).
6. Under the run's result, "Final check" reviews the output table before it travels: only the k and l values accept input (an empty field reads the config), and another table can be chosen.

## Reading the results

- Status: `anonymized` says the anonymized output was written, `refused` says the run refused (no output file was written).
- Records In / Records Out: the rows read and the rows written.
- Suppressed: the rows left out of the conversion.
- k Achieved: the smallest number of rows that share the same values. At the declared k or above, the request is met.
- Receipt: the record of the run. It carries counts, never the original values.
- Reason: the one line that says why a run refused.
- The final check's verdict: `satisfied` meets the request, `not_satisfied` does not. It reports the record counts, the number of equivalence classes, the smallest equivalence class, the unique rows, the rows and classes below k, the columns still standing as identifiers and the diversity of the sensitive columns (the smallest number of distinct values, the classes below l). No cell value of the table comes out.

## Tips

- The protection aims at a reader who knows the columns you declared as qi. Guesses from the columns you did not declare stay outside the protection.
- The pseudonymization key file is the only key that turns the values back. Never share it.
- The final check reads the table the anonymization run just produced, and another table can be chosen. The config stays the anonymization config, and only k and l accept input (an empty field reads the config). When a configured column is missing from the table, the engine's refusal line comes out.
