---
title: Explore notes
page: explore_notes
summary: The vault under five tabs - the files, the properties, the tags, the saved searches and the note tables. The properties change in bulk.
order: 35
---

## What it can do

The screen for finding notes in the vault. **Files** reuses the write screen's own tree part, with the path and file name search and the narrowing by tag or property. **Properties** lists the keys (the note count, the types, the variant mark, the definition's description) and, per key, the values with their counts. **Tags** lists the tags, the counts and the tag spelling variants. **Saved searches** keep the conditions you narrowed with under a name and run them again on demand. **Note tables** show the notes of a saved condition in a table whose columns you pick. Every note opens in the write screen with a double-click.

## Saved searches

The condition you narrow with saves under a name: the files tab's narrowing, the properties tab's picked key and value, and the tags tab's picked tag each carry a **Save this condition...** entry. The saved searches ride the fourth tab, the listing carries the name, the note count and the description, and picking a row lands the search's own notes below. The **Edit** dialog rewrites the name, the description and the conditions. A wrong condition line carries its reason's word.

## The note tables

The **Note tables** tab builds a table of the notes a condition picks, for the moments you want a table of the notes. The columns carry the name, the path, the tags, the links and the vault's properties, so listing the properties of the notes rides the same screen. A table saves with its source search (all notes or one saved search), its conditions, its columns and its sort, and picking a listing row lands the table below; a double-click on a row opens the note. When you want to export notes to CSV, the **Export...** entry writes the table as CSV, Markdown or HTML.

## How to use it

1. Pick the notes folder (a folder drop works too).
2. In **Files**, typing in the search field narrows the tree. A tag and a property condition (`KEY=VALUE`) with **Narrow** runs the engine's find lane and keeps the matching notes only. **Clear** brings the whole tree back.
3. In **Properties**, picking a key on the left fills the right side with the values and their counts (the top 10 and "More (N)", expanded by Show all). Picking a value lists the notes that carry it.
4. Clicking a variant mark answers with the spelling group (say, `Tags` and `tags`) and its notes. The **Tags** tab answers the same way from a tag variant group.
5. With a key and a value picked, **Bulk changes** runs an operation: **Preview the plan**, then **Apply**, then **Undo** when needed. The notes to change ride either the tab's own condition or one saved search.
6. **Edit definitions** edits the keys' definition file in one table and saves it.
7. In **Saved searches**, picking a listing row lands the search's notes below. **New search**, **Edit**, **Remove** and **Reload** rewrite the saved searches.
8. In **Note tables**, picking a listing row lands the table below. **New table**, **Edit**, **Remove**, **Export...** and **Reload** rewrite the tables.

## Reading the results

- The key list runs by the note count first (ties in the key name's order). The types are the engine's own words (string, number, boolean, date, list, empty, other).
- A value's count is the note count per value on a scalar key, and the item count on a list key.
- The bulk plan lists the per-note before and after with the state; a refused note stays unwritten and its reason word rides the state column.
- The saved searches' listing stays in the definition file's own order. A zero-match search reads "0", and a search whose condition does not parse carries its reason word in the count's column.
- The note tables' listing stays in the definition file's own order. A zero-row table reads "0", and a table whose conditions refuse carries its reason word in the row-count column. The table's cells stay on the screen and in the exported file.
- The value and the key texts stay on the screens. The history keeps the operation kind, the key names, the counts, the timestamp and the undo flag; the search dialogs' rows and the table dialogs' rows carry the counts only.

## Tips

- The property editing (the editor's property panel) and the definitions have their own chapter: [[properties]].
- The narrowing conditions follow the engine's find words; a malformed condition answers with its reason word.
- The saved searches live in the vault's `.sieve-notes/searches.json`.
- The note tables live in the vault's `.sieve-notes/views.json`.
