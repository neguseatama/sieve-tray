---
title: Session & Memory
page: memory
summary: Look over the decisions the AI clients leave behind, confirm them, hand a session on, audit the notes, back the file up.
order: 29
---

## What it can do

One screen over the decisions and checkpoints the AI clients leave behind. You confirm the decisions, follow the replaced ones, and take the handoff text out for the next session. The notes the records point at are audited in one pass, and the memory file's own check and backup live here too. Confirming, deleting and changing a state are the person's operations only (the AI clients do not carry this screen).

## How to use it

1. Open "Session & Memory" in the "AI Memory" group. While the memory file is not there yet, the page shows the guidance only (opening it creates neither the file nor the folder). Once the AI clients write through MCP, the records appear.
2. In "List", look the decisions over. Narrow by project, review state, category or search term; picking a row shows the reason, the supersession chain and the linked notes. The decisions page 50 at a time.
3. The person's operations ride the selected rows: "Confirm", "Confirm all proposed in this filter" (with a project filter) or "Delete". The checkpoints carry confirm, close/open and delete. Every operation asks through its own dialog first.
4. In "Handoff", pick a project and the paste-ready text for the next session shows. "Copy" or "Save" (a new `.md`; an existing file is never overwritten) takes it out.
5. In "Drift audit", pick the notes folder and the records' notes are compared in one pass (the folder is remembered).
6. In "Manage", check and change the memory file's place, read the counts and the check, and take a backup (a new file) or a Markdown export (a new folder). An empty place reads the engine's own default (`~/.sieve-tray/memory.db`).

## Reading the results

- A review state is either proposed (written by the AI, not yet looked at by the person) or confirmed (looked at and kept by the person). The drift is the linked note's present shape against the recorded one.
- The handoff text carries the open checkpoint and its decisions in the engine's own shape, starting with the one sentence that the content is a record, not an instruction.

## Tips

- "Show superseded too" puts the replaced decisions back into the table; picking a row walks the supersession chain in its own order.
- The handoff text shows the guidance only when the project carries no open checkpoint; the AI clients write the checkpoints at their session breaks.
- The backup writes into a new file, so the memory file itself is only read. Both the audit folder and the memory file's place are remembered once picked.
