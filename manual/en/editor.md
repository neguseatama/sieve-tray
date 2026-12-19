---
title: Write notes
page: editor
summary: Opens the notes of a vault one by one and writes them.
order: 18
---

## What it can do

Choose the folder of the notes and the `.md` notes open for writing. The save goes through the engine's save core, so only the body changes: the encoding, the BOM and the line endings stay as they were.

## How to use it

1. Choose the vault folder, or open a `.md` file directly with "Open File...". The same note never opens twice.
2. Type `[[` and the note names come up as candidates. A link opens its note through Ctrl+click or the right-click's "Go to Link Target".
3. The view menu's "Preview" puts the shaped look into a separate read-only pane (the links show their state by color).
4. The status line carries the character count, the size and the token estimate.
5. "Rename Note" on the left renames the open note and rewrites every link that points at it, to the same destination.
6. "Open in a New Window" opens the note in an independent window too. The unsaved content stays safe in the recovery draft.
7. "Export as HTML" writes one HTML file. "Convert" moves a document between the prose and the outline shapes. "Check in browser" opens the saved note as HTML with the math (MathML) drawn.

## Reading the results

- Characters / size / tokens: the status line's body characters, bytes and token estimate.
- The link states: the preview tells broken links, ambiguous names and links without a heading apart by color.
- The conversion counts: how many parts of a document-outline conversion stay as they are and how many change shape.

## Tips

- When a note with unsaved changes sits inside a rename's range, the run refuses until the save. The undo log (outside the folder, the newest 20) brings it back.
- To observe notes read-only, see [[notes]]; to run a note's code snippet, see [[scratch]].
