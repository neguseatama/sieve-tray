---
title: Properties (frontmatter)
page: 
summary: The note's leading metadata (frontmatter) edited with typed inputs, and the vault-wide bulk management.
order: 34
---

## What it can do

The screens for the note's leading metadata (the frontmatter, the properties). The **property panel** in the write screen shows the note's leading properties one row per key, with the input each type takes: a one-line input for a string, a number field, a check box, a date choice, and the tag input for a list. The vault's keys and values join up in the **Properties** tab of the Explore notes screen, where one key or one value carries the bulk operations. The description, the type, the required mark and the choices of a key live in the definition file (`.sieve-notes/properties.json`).

## How to use it

1. Open a note in the write screen and turn on the **property panel** in the view menu. The properties ride the panel one row per key.
2. Changing a value rewrites only that line of the note text (one operation, one undo step). The body does not move. The save stays the save you know.
3. **Add a property** takes a key name (with the completion) and a type. **Remove** takes the key out. An `other` shape stays read-only; edit it in the note editor.
4. Before the save, **Preview the property diff** shows the diff of the property region only (the body never joins).
5. In the Explore notes screen's **Properties** tab, pick a key, then a value, and the notes that carry it come up. **Bulk changes** renames the key, replaces the value, removes the key, or adds to and removes from a list. The targets default to every matching note, narrowed with the checks.
6. **Preview the plan** comes first: the per-note diff and the counts (changed, unchanged, refused). **Apply** is the explicit step after it, and its confirmation names the counts. **Undo** brings the bytes back.
7. **Edit definitions** edits the type, the required mark, the description, the example and the choices per key in one table, runs the engine's own check before the save, and writes `.sieve-notes/properties.json`.

## Reading the results

- The quiet bullet list under the panel carries the engine's findings (a missing required key, a type mismatch, a value outside the choices, a spelling variant). The save never stops on them. The metadata's rewrite rides an engine op, and the panel reads the frontmatter again.
- The bulk plan lists the per-note before and after lines with the state (changed, or refused with its reason word).
- A definition's description rides the row's tooltip, a required key carries its mark, and a key with choices reads through a combo box.
- The history screen's "Property operations" table carries the operation kind, the key names, the counts, the timestamp and the undo flag. The property values never enter the history. The undo log stays in the app's data folder, outside every vault.

## Tips

- The four property templates (memo, meeting, reading, daily report) join the new-note templates.
- When the frontmatter is rewritten right in the note editor, the panel reads it again.
- A key's spelling variant (say, `Tags` and `tags`) opens its group and the notes from the mark in the key list. The **Tags** tab shows the tag spelling variants the same way.
