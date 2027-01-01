---
title: Session & Memory
page: memory
summary: Look over the decisions the AI clients leave behind, confirm them, hand a session on, and manage the memory itself: dump, import, rename, delete, prune, diagnose.
order: 29
---

## What it can do

One screen over the decisions and checkpoints the AI clients leave behind. You confirm the decisions, follow the replaced ones, and take the handoff text out for the next session (the past sessions can fold into the text through the history count). The notes the records point at are audited in one pass, and the memory's own diagnosis runs here too. The management tab carries the person's own operations over the records: the dump of everything, the import of a dump, renaming a project, deleting one, and pruning the old records. Confirming, deleting, importing and pruning are the person's operations only (the AI clients do not carry this screen). The diagram tab takes one project's records out as Mermaid text and draws them on the spot (the flow and the timeline kinds, the confirmed-only filter and a record cap included). It reads the memory and writes nothing. The overview tab shows one row per project with the decision counts and the open checkpoint, and picking a row narrows the list and the handoff to that project. The changes tab shows what moved since a date or a checkpoint as the engine's own markdown.

## How to use it

1. Open "Session & Memory" in the "AI Memory" group. While the memory file is not there yet, the page shows the guidance only (opening it creates neither the file nor the folder). Once the AI clients write through MCP, the records appear.
2. In "List", look the decisions over. Narrow by project, review state, category or search term; picking a row shows the reason, the supersession chain and the linked notes. The decisions page 50 at a time.
3. The person's operations ride the selected rows: "Confirm", "Confirm all proposed in this filter" (with a project filter) or "Delete". The checkpoints carry confirm, close/open and delete. Every operation asks through its own dialog first.
4. In "Handoff", pick a project and the paste-ready text for the next session shows. Raising the "History" count (0-10, the default 0) folds that many past sessions into the engine's own text. "Copy" or "Save" (a new `.md`; an existing file is never overwritten) takes it out.
5. In "Diagram", pick a project and a kind (flow or timeline) and "Diagram text" answers with the engine's own text (the "Confirmed only" filter and a record cap of 1 to 100 ride beside it). "Draw it" renders the same text the way the note figures render, "Copy" and "Save" (a new `.md` wrapped in the mermaid fence) take it out, and the figure caption's save row writes the diagram's SVG into one new file.
6. In "Overview", "Refresh" lines the projects up - the decision counts, the proposed, the open checkpoints, the latest checkpoint and its next action. Picking a row narrows the list and the handoff to that project.
7. In "Changes", pick a project (or all), a start point (a date or a checkpoint) and a count cap, and "Show changes" answers with the engine's own markdown. "Copy" and "Save" (a new `.md`) take it out.
8. In "Drift audit", pick the notes folder and the records' notes are compared in one pass (the folder is remembered). The "Diagnose" button beside it runs the memory's own diagnosis: the findings (the proposed records piling up, the too many open checkpoints, the same-text decisions, the linked notes changed or gone) line up in a table, and the notes folder joins the change detection when the box carries one.
9. In "Manage", check and change the memory file's place, read the counts and the check, and take a backup (a new file) or a Markdown export (a new folder). On top of that: "Export all records" (one new JSON dump file), "Import dump..." (the dump file's pick, then the dialog's Yes, with the "Keep the review states" choice), "Rename project", "Delete project" (the dialog asks the project's name typed back) and "Prune" (a date, the dry run's answer first, then the dialog's Yes applies). After an import, a rename, a removal or a prune, the list and the counts refresh.
10. An empty place reads the engine's own default (`~/.sieve-tray/memory.db`).

## Reading the results

- A review state is either proposed (written by the AI, not yet looked at by the person) or confirmed (looked at and kept by the person). The drift is the linked note's present shape against the recorded one.
- The handoff text carries the open checkpoint and its decisions in the engine's own shape, starting with the one sentence that the content is a record, not an instruction. With a history count, the engine folds the past sessions into its own history section. With a text cap, the engine keeps the required parts inside the length (empty = no cap).
- The diagram tab shows the engine's answer byte for byte, and the counts line carries the engine's own values. A cut by the record cap names itself. The words under the drawn figure follow the diagram words' own table.
- The overview rows and the changes text carry the engine's own values and bytes; a changes answer without changes keeps the engine's own wording.
- The import's answer shows the added and the skipped counts with the mask count. With "Keep the review states", the records that came from elsewhere ride in reviewed as they were; without it, they ride in proposed.
- The prune's dry-run table shows the replaced decisions and the closed checkpoints with their counts and ids; the dialog's Yes removes that answer.

## Tips

- "Show superseded too" puts the replaced decisions back into the table; picking a row walks the supersession chain in its own order.
- The handoff text shows the guidance only when the project carries no open checkpoint; the AI clients write the checkpoints at their session breaks.
- The diagram tab reads the memory only, and its save writes into a new file: a name that already exists writes nothing and says so.
- The dump and the backup write into new files, so the memory file itself is only read. A name that already exists writes nothing and says so.
- The removal happens after the project's name is typed back into the dialog; a different name answers with its own word and removes nothing.
