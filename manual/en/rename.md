---
title: Rename
page: rename
summary: Drafts the new names under one rule, and applies them only when you say so.
order: 13
---

## What it can do

The file names of a folder turn into tidied names under one rule, as a plan. By default the plan stays a plan (the disk never moves); with Apply ticked, the tidied copies are built in the output folder. The original files never change.

## How to use it

1. Choose the input folder and the output folder, and write the rule (for example `{seq:3}_{stem}{ext}`).
2. Press "Plan the names" and the plan lands at `local/rename-plan.json`, with a list of the name collisions when there are any.
3. When the plan is clean, tick "Build the renamed copies (apply)" and run again. The tidied copies are built in the output folder and the record lands at `handoff/rename-receipt.json`.
4. When the names carry personal names, tick "Keep the original names out of the shared record" (the record tells the files apart by sequence numbers).

## Reading the results

- `{seq}`: the sequence number. A width like `{seq:3}` pads with zeros.
- `{stem}`: the original name without the extension.
- `{ext}`: the extension.
- `{hash8}`: the first 8 characters of the file's SHA-256.
- `{parent}`: the name of the parent folder.
- `collisions`: the number of pairs that the rule would drive onto the same name. A collision refuses the apply and builds nothing.

## Tips

- The plan rebuilds as often as you like, as a preview. Only the apply touches the disk.
- The full shape of the naming rules sits in the rename-procedure of docs.
