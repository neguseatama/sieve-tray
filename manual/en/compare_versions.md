---
title: Compare Versions
page: compare_versions
summary: Line up two versions of a document and tag every changed sentence by its kind.
order: 33
---

## What it can do

Compare Versions is the screen for the question "what changed" between two versions of a document. It lines up the old and the new version and shows what changed, sentence by sentence. Every changed sentence carries the tags the engine returned, and the counts and the tag chips show the revision's shape at one look. The tags are observations, not judgments.

## How to use it

1. Pick the old version and the new version (a .txt or .md file, or a folder of them).
2. Pick the language (Auto, Japanese, or English; Auto is the default) and the review list's order (Position in the new document is the default).
3. Press Run. The counts and the tag chips appear on top, the review list in the middle, and the details at the bottom.

## Reading the results

- The counts are the numbers of replaced, added, removed, moved and unchanged sentences.
- The tag chips count each kind - Number changed, Date changed, Affirmative and negative swapped, and the rest. Press one to keep that kind only; press it again to bring every row back.
- The review list carries the number, the kind, the tags, the old sentence and the new sentence. The details show the old sentence and the new sentence one above the other; a number change shows the removed values and the added values.
- A sentence you mark Checked stays Checked in the next comparison that carries it - the state travels with the sentence's hash, and the memo travels with it.

## Tips

- No tag does not mean no change: changes without tags stay in the list.
- A sentence added to the document carries the Sentence added tag only.
- Load a review record... reads a review-state file or a confirmation record back. Save JSON... writes the engine's JSON, the sentence texts included.
