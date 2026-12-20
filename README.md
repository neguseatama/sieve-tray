**English** | [日本語](README.ja.md)

# Sieve Tray v2.37.0

**A desktop app for everyday notes and for the checks you run before handing things over**

Sieve Tray writes your notes and runs the checks you need before you pass
files on. **Write notes** in a folder of Markdown files — saving never
touches a byte outside the body, and the character, size and token counts
update as you write. **Browse notes** read-only — the links between the
notes, the broken ones and the tags. **Check and mask before you share** —
hidden text and hidden prompts in documents, similar submissions, and
personal information masked in folders and PNG images (the **Cohort** tab
compares the submissions of a folder against each other and writes a
privacy-checked sharing record; the full report stays on your machine).
**Tidy files** — file lists with checksums, renames and table comparison.
**Find the right screen** — the Help page lists what you want to do and
answers a typed question with sentences from the bundled manual.

[![Test](https://github.com/neguseatama/sieve-tray/actions/workflows/test.yml/badge.svg)](https://github.com/neguseatama/sieve-tray/actions/workflows/test.yml)
[![Release](https://github.com/neguseatama/sieve-tray/actions/workflows/release.yml/badge.svg)](https://github.com/neguseatama/sieve-tray/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](https://www.python.org/)

---

## 💡 Concept

[Sieve Lens](https://github.com/neguseatama/sieve-lens) answers "does this
document contain something AI can read but a human can't see?".
[Sieve Scope](https://github.com/neguseatama/sieve-scope) answers "do these two
source files share suspiciously similar logic, beyond coincidence?".
[Sieve Referee](https://github.com/neguseatama/sieve-referee) answers "does
this text say the same thing as that one, just reworded?".
[Sieve Redact](https://github.com/neguseatama/sieve-redact) handles "hide
exactly the regions you chose, and prove nothing else changed".
[Sieve Crowd](https://github.com/neguseatama/sieve-crowd) handles "share this
table without exposing the individuals in it". All five are zero-dependency,
deterministic engines in the Sieve series — but checking a folder of
submissions by hand meant running separate tools and cross-referencing the
output yourself.

**Sieve Tray** removes that step. Point it at a directory containing one
subfolder per submission, and it automatically routes each file to the right
engine: documents go to Sieve Lens (the Excel workbooks and PowerPoint
presentations included — the detail dialog reads their hidden sheets, notes
and properties as its own kind table), `.py` files go to Sieve Scope's pairwise
comparison, and plain-text files (`.txt`/`.md`) additionally go to Sieve
Referee's pairwise paraphrase comparison **and** Sieve Referee's quantifier
audit lane (new in v0.8.0, powered by Sieve Referee >=1.3.0). Results land in
a single window, with local history so nothing has to be re-run, and a detail
view showing exactly which observation axis fired and why — never a bare
verdict, only what the underlying engines actually observed. The **Anonymize Tables**
page additionally puts Sieve Crowd one click away for table files, and the
Masking page puts Sieve Redact one click away for folders of text files,
for images and for Word documents.

> Like the rest of the Sieve series, this is an **observation tool, not a
> judgment tool**. A flagged item means "this deserves a human look", not
> "this is confirmed misconduct".

---

## 📝 Write Notes

Pick the folder that keeps your notes and write. Every note opens in its
own tab, and the same note never opens twice. Saving goes through the
engine's save core, so only the body changes — the encoding, the BOM and
the line endings stay exactly as they were. While you write, the status
line shows the character count, the size and the approximate token count.
The left tree lists the folder's notes, the right panel shows the headings
and the links of the note you are writing, and any single `.md` file opens
directly from the Open File button.

One note lives in one window: opening it again from elsewhere brings the
holding window forward with that note's tab. The page can also open in its
own standalone window (**Open in a New Window**), and unsaved work rides
the recovery drafts. Typing `[[` in the body offers the note-name
candidates, and a link opens its note with Ctrl+click or the context
menu's Go to Link Target. The View menu's Preview shows the rendered
note in a read-only pane beside the editor (or in its place), with the
link states visible at a glance and math formulas rendered in their
drawn shape (the view menu's Render Math check switches that off).

The left column's **Rename Note** renames the open note and rewrites
every link that points at it, so they keep landing on the same note: the
preview shows the move and the exact rewrite spots before anything is
written, an open note with unsaved changes inside the rename's reach
refuses to run until it is saved, and the undo log (kept outside the
notes folder, the newest twenty) rolls the change back. **Export as
HTML** renders the open note to one self-contained HTML file in the
folder you pick — numbering the file on request when the name exists —
and **Open** shows it in the default app on its own click. **Convert**
flips the open note between the document and the outline shapes — the
converted text lands in a read-only pane with the kept pieces and the
shape changes counted — and **Save as a new note** writes it to a fresh
`.outline.md` / `.document.md` note without touching the original.
**Check in browser** opens the saved note as MathML-rendered HTML in
your default browser on its own click, and the export panel and the
export page carry two checkboxes (off by default) for the MathML
rendering and a table of contents. The export panel also picks the
theme of the written pages and resolves links through the notes'
frontmatter aliases, and a draw-the-footnotes checkbox numbers the
`[^id]` footnotes in the written file, the browser check and the
preview, with the counts in the status.

The New Note dialog carries six LaTeX math templates — the basics,
the reference card, the equations, the matrices and vectors, the
statistics and the logic — twelve bundled templates in total, with
the six originals in their places.

The write-notes page also carries the caret line's band,
the matching-bracket highlight and jump (Ctrl+M), the space and
newline marks, the list continuation and the auto-close brackets
(idle during an IME conversion), the save encoding and newline choices
on the status line, the appearance (system / light / dark), the
heading outline with the fold marks, the split view and the four line
operations (duplicate, move up and down, delete) in the edit menu, the
bookmark marks beside the line numbers with the F2 walks, the snippet
list with its filter box, and the word completion (Ctrl+Space) from
the open note's own words.

![The write-notes page](docs/screenshots/editor-page-en.png)

![The write-notes page with the preview](docs/screenshots/editor-preview-en.png)

Details: [docs/editor-page.md](docs/editor-page.md).

## 👀 Browse Notes

The browse page observes a notes folder read-only: the overview, the
findings, the tasks, the link graph, the tags and a tidy plan. The link observation
names every broken link — a note that does not exist, an ambiguous name, a
missing heading — with the note and the line it sits on. The optional
Markdown checks add the heading jumps, the code fences without a
language and the required frontmatter keys to the findings (off by
default keeps the seven findings), the alias check resolves links that
name a note's frontmatter aliases, and the two new checks report the
attachments no note references and the notes that carry the same
content. The tasks view counts the open,
done and other items per note — the task text never leaves the engine.
A findings or tasks row opens its note in the editor at the line on a
double-click. Nothing is
written to disk; the page shows the engine's return values as they are. A
single `.md` file can be picked with **Choose File...**, and its parent
folder becomes the observation target.

![The browse-notes page](docs/screenshots/notes-page-en.png)

Details: [docs/notes-page.md](docs/notes-page.md).

## 📤 Export Site

The export page turns the notes folder into one interlinked static HTML
site — the whole vault, or a walk that follows from the starting notes.
The **Check** runs the export into a temporary folder, shows the counts
and the manifest digest, and always removes the folder; the **Export**
writes into the folder you pick, and the manifest digest says whether the
written site still matches the check. The pages take a theme (standard,
dark, print) and resolve links through the notes' frontmatter aliases,
and two checkboxes add one page per tag and one page per month. A
format choice also writes the selection as one electronic book (EPUB)
file — the book shares the selection and takes a title of its own, and
the site-only choices gray out while the book is chosen. The selection
also takes a connected-component flag, a list of where predicates and a
list of exclude paths, so the walk can stay inside one linked group,
filter by predicate and drop notes by path. The draw-the-footnotes
choice numbers the `[^id]` footnotes on every lane and adds their
counts to the results. The color-coding choice colors the written
pages' code blocks on every lane, the paper, the orientation and
the margin shape the HTML pages' print rules, and the book takes
an author, a description, a publisher, a rights line and a cover
image picked from the vault's own pictures, with a cover page of
its own at the front of the book when a cover is picked. The
tables
carry the counts and the digest only — no note body leaves the screen.

Details: [docs/export-page.md](docs/export-page.md).

## 📊 Slides

The slides page turns one note into a slide deck that scrolls one slide at
a time in the browser — split by horizontal rules, headings 2 or headings 1.
The **Check in browser** writes into the tray's own store and opens the
default browser; the **Export** writes into the folder you pick. The deck
takes a theme and resolves links through the notes' frontmatter aliases,
and the speaker callouts can stay, leave the slides, or come out as their
own notes file with an open button of its own. A draw-the-footnotes
choice numbers the `[^id]` footnotes per slide and adds their counts
to the result.

Details: [docs/slides-page.md](docs/slides-page.md).

## 🚪 Gate (Export for Sharing)

Pick a folder, and Gate gets it ready to hand to an AI or to other people.

- Extracts only the text that is visible in each document
- Replaces personal information such as names and email addresses with `[REDACTED]1`, `[REDACTED]2`, …
- Checks for prompts aimed at an AI hidden in invisible text (text in the same color as the background, for example)

PDFs are checked for five kinds of invisible text: characters the page never
paints (render modes 3 and 7), characters a text-recognition layer rides
invisibly on top of (as in a scanned PDF), text too small to read, text drawn
outside the page, text on a hidden layer, and white text with no
background. White text standing on a painted rectangle stays visible and
reaches the output — the background is judged, not assumed.

Output is split into two folders:

- `handoff/` — files that are ready to hand on
- `local/` — files you keep (the detailed report)

`handoff/` also holds a receipt (`gate-receipt.json`). It contains only counts and checksums — no text, no names. Run `verify` later to confirm the files you handed over are exactly what was exported.

```
python3 sieve_tray.py gate <input-folder> -o <output-folder>
python3 sieve_tray.py verify <output-folder>/handoff/gate-receipt.json
```

## 🧷 Attachments

The attachments page lists a vault's attachments (images, PDFs and
more), read-only: which notes use each one, which sit unused, and which
share the same bytes, in a summary and a list table. Selecting a row in
a duplicate group lights its same-bytes companions up, and each row can
copy its vault-relative path or reveal its folder. The result saves as
one JSON file. The editor's **See this vault's attachments** puts the
open vault into the page's input. The tables carry the counts, the
paths and the hashes only.

Details: [docs/attachments-page.md](docs/attachments-page.md).

---

## 📊 Probe

The Probe page reads collected one-word answer files (observation
JSON) and shows, as tables, how close each recording stays to the
reference distributions you declare: the compare run picks the nearest
reference and the margin, the stability run measures each cell's
answer noise, the coverage run lists the answers an observation never
produced, and the series run arranges several observations in order.
The page only reads: it writes nothing and collects nothing.

Details: [docs/probe-page.md](docs/probe-page.md).

---

## 👥 Cohort (Compare Submissions)

Cohort compares every submission in a folder against every other and finds pairs that look alike.

- Text files (.txt, .md) — compare the text
- Word and PDF files (.docx, .pdf) — check for hidden text (not compared with each other)
- Python — finds the same structure even when variable names were changed
- Other programming languages — compared with a common method (a small file contained whole inside a larger one is found too)

As with Gate, output goes to `handoff/` (the receipt only) and `local/` (the comparison report). The report lists the similar pairs and where they overlap (from which character to which character). A similar pair is a candidate to check, not a verdict of misconduct.

If every submission shares some material, such as an assignment text or a template, name it as the base document and it is left out of the overlap.

```
python3 sieve_tray.py cohort <input-folder> -o <output-folder>
python3 sieve_tray.py verify <output-folder>/handoff/cohort-receipt.json
```

If file names contain people's names, add `--no-paths`. The receipt then identifies files by sequence number.

Details on the receipt vocabulary and how overlap is counted: [docs/receipt-reference.md](docs/receipt-reference.md).

## 🎯 Masking

The masking page gathers the two Sieve Redact operations: masking a folder
of files with a Redact rules file, and masking parts of a PNG image in the
region editor. The page shows the masked item count, the integrity
verdict, the failed files and the excluded files, and every run lands in
the masking history. A folder or a PNG dropped on the start page lands in
this page's fields. The whole-folder run masks every text file in one
pass — the same value keeps the same symbol in every file — and the
anonymize page's final check runs the engine's verify on a table before
it travels, with the matching under it observing how far an external
table reaches into a published one. A Word document (`.docx`) or a folder
of them joins the same rules file — the run reports the per-part counts,
the comments it removed and the properties it emptied, and the two keep
choices leave the properties and the comments in the output.

![The masking page](docs/screenshots/mask-page-en.png)

## 🧰 Make materials and check replies

The materials page builds the text you hand to an AI from your notes:
pick the vault, the starting notes, how many link steps to follow, a
template, a goal and a token budget, and the page shows the finished
text, the notes inside it, the totals and a four-word inspection (a
reference outside the materials, a broken link, an unfilled blank, a
note over the budget). Copy and Save run on their buttons only - a
save writes the text plus a receipt file next to it, and the reproduce
check re-reads that receipt to tell whether the saved file is still
the same materials. A checkbox resolves links through the notes'
frontmatter aliases while the materials are built. The selection also
takes a connected-component flag, a list of where predicates and a list
of exclude paths. The reply check page takes the receipt of the last
build and a pasted reply, and reports which quotes really come from
your notes and which links resolve inside the materials - the reply
stays in the paste field and is never written anywhere. The vault is
only read.

Details: [docs/pack-page.md](docs/pack-page.md).

---

## 📋 File List and Check Code

Write the contents of a folder out as one table, so it can be checked later. Each entry carries its checksum and size, and the whole folder gets a folder checksum. With `--key-file` a check code is added, and checking it requires the same key file.

1. Run it on the folder (`--against` for a diff, `--key-file` for the check code)
2. Hand over the receipt in `handoff/`; keep `local/` for yourself
3. The receiver runs `verify` to confirm the match

```
python3 sieve_tray.py manifest <input-folder> -o <output-folder>
python3 sieve_tray.py manifest <A> --against <B> -o <output-folder>
python3 sieve_tray.py verify <output-folder>/handoff/manifest-receipt.json
```

Details of the receipt shape and the check code rules: [docs/manifest-format.md](docs/manifest-format.md).

## 🧹 Rename

Build a plan that tidies file names by a fixed rule, check it, then apply it. The original folder is untouched; applying creates a renamed copy.

1. Run it with `--pattern` and read the plan
2. When the plan looks right, add `--apply` to build the copy
3. If the names carry people's names, add `--no-paths` (the receipt identifies items by sequence number)

```
python3 sieve_tray.py rename <input-folder> --pattern '{stem}_{seq:3}{ext}' -o <output-folder>
python3 sieve_tray.py rename <input-folder> --pattern '{stem}_{seq:3}{ext}' --apply -o <output-folder>
```

The rule fields are `{seq}`, `{stem}`, `{ext}`, `{hash8}` and `{parent}` (`{seq:3}` sets the digit width); name collisions are listed before anything runs. Details: [docs/rename-procedure.md](docs/rename-procedure.md).

## 🎲 Draw

Draw lots over a roster with a public seed, so anyone can produce the same result. The order comes from the seed and the groups are dealt round-robin.

1. Prepare a roster (one item per line)
2. Give `--seed` a string, then pick `--groups` or `--size`
3. The result lands in `local/` and the receipt in `handoff/` (the receipt carries no names)

```
python3 sieve_tray.py draw <roster> --seed <string> --groups 3 -o <output-folder>
```

The procedure and how to re-check it by hand: [docs/draw-procedure.md](docs/draw-procedure.md).

---

## 🧼 Clean Metadata

Strip the metadata from PDF, JPEG, PNG and Office files before sharing them; the pages, the pictures and the documents themselves stay unchanged.

1. Pick the folder (or a single file) and the output folder
2. The cleaned copies land in `handoff/`, next to the record
3. The report in `local/` shows the removed values (the record carries only counts)

```
python3 sieve_tray.py clean <input-folder> -o <output-folder>
```

What is removed and what stays, per format: [docs/clean-metadata.md](docs/clean-metadata.md).

---

## 🧽 Normalize

Turn text, JSON and CSV files into UTF-8 with even line endings; JSON keys are sorted and CSV cells keep their values. The character code is never guessed.

1. Pick the input and the output folder
2. A file that is not UTF-8 needs its code named (`--from-encoding cp932`); without the name it is refused, with the strictly readable candidates
3. `--check` writes the record only (no copies)

```
python3 sieve_tray.py normalize <input> -o <output-folder> [--from-encoding cp932]
```

The rules and the JSON / CSV styles: [docs/normalize-format.md](docs/normalize-format.md).

---

## 🗂️ Scratch Run

The scratch run page runs a snippet of your own code once in the language you pick (Python, JavaScript on Node.js, C, C++), with your permissions: your code runs with your account, so run only your own code. A note's code block at the caret opens here from the write screen, every run works in a fresh temp folder that is removed when the run ends, and nothing about a run - the code included - is stored.

---

## 🗂️ Tidy PDF

The tidy-PDF page splits PDFs by page ranges or by a pages-per-file count, merges a reordered list into one file and turns picked pages by 90, 180 or 270 degrees, writing into the folder you pick - the originals keep their bytes, and an output name that already exists writes nothing.

---

## 🗂️ Page Images & OCR

The page-images-and-OCR page writes one PNG per picked PDF page and reads the text of picked pages and PNG/JPEG images with the OS standard text recognition - the Japanese recognition rides the language features the OS itself carries.

---

## 📊 Compare Tables

Compare two CSV tables by the key columns and see what was added, changed, removed, or duplicated.

1. Pick table A, table B, and the key columns (`--key id` or `--key id,region`)
2. The record in `handoff/` carries the counts only; the row detail goes to the report in `local/`
3. A key column missing from either table refuses (exit code 2)

```
python3 sieve_tray.py table-diff <A.csv> <B.csv> --key id -o <output-folder>
```

The states and the record: [docs/table-diff.md](docs/table-diff.md).

---

## 📄 Check files and folders

`sieve-tray check PATH...` observes files and folders the same way the
Gate does and reports, per file, the hidden text (with the kind word
and the page number) and the invisible characters. Nothing is written
out, and the exit code reads 0 (nothing found) / 1 (found) / 2 (cannot
run). `--format text|json|github` picks the output shape; `--exclude`,
`--only-hidden` and `--strict` tune the run. Folder targets skip the
`.obsidian/` and `.trash/` folders by default
(`--include-hidden-dirs` keeps them).

The same check runs before every commit through the pre-commit hook:

```yaml
repos:
  - repo: https://github.com/neguseatama/sieve-tray
    rev: v2.37.0
    hooks:
      - id: sieve-check
```

and inside a workflow:

```yaml
- uses: neguseatama/sieve-tray@v2.37.0
  with:
    paths: docs
```

The Gate's export can mask repeated values with the same symbol
("Same value, same symbol", off by default - the numbered
order-of-appearance labels stay as they are).

---

## 🧩 The Sieve Series

Sieve is a family of deterministic, zero-dependency engines that share
the same design principles (deterministic output, no telemetry, fully
local) — each engine observes or treats one specific risk, and they
compose:

| Package | Role | Connects to |
|---------|------|-------------|
| [sieve-core-engine](https://github.com/neguseatama/sieve-core) | Deterministic structure aggregation & confidence scoring — the base engine of the ecosystem | — |
| [sieve-lens](https://github.com/neguseatama/sieve-lens) | Observes invisible content & hidden prompts in documents | → redact via `--from-lens`, → tray |
| [sieve-scope](https://github.com/neguseatama/sieve-scope) | Observes structural similarity between source files | → tray |
| [sieve-referee](https://github.com/neguseatama/sieve-referee) | Screens text structure, reuse, and paraphrase | → tray |
| [sieve-redact](https://github.com/neguseatama/sieve-redact) | Deterministic masking of chosen regions with change records & completeness verification | ← lens, → tray |
| [sieve-order](https://github.com/neguseatama/sieve-order) | Observes prompt surface structure in a 6-bit observation space and issues receipts | — |
| [sieve-crowd](https://github.com/neguseatama/sieve-crowd) | Anonymizes table data with deterministic math transforms | → tray |
| [sieve-tray](https://github.com/neguseatama/sieve-tray) | Local front-end that unifies the engines | ← all engines |

Observation → masking in one pass: Lens finds what a human can't see,
Redact removes it with a receipt that proves nothing else changed.

## 🔥 Key Features

- **One folder in, everything checked** — routes `.py` files to Sieve Scope,
  plain-text files (`.txt`, `.md`) additionally to Sieve Referee (both pairwise
  paraphrase comparison **and** the quantifier audit lane), and all
  documents (including `.html`, `.docx`, `.pdf`, images) to Sieve Lens,
  automatically, by extension.
- **Background-threaded GUI** — scanning never freezes the window, even on
  large submission sets.
- **Table observation (`scan`) & three-stage unobserved colors** — pick one
  CSV/Excel file and read Crowd's one-page HTML view of the current table in
  your browser; rows Tray could not observe are grouped into three readable
  stages in the app and the HTML report (amber = fixable on the file side,
  gray = engine-side gap, faint gray = out of scope by design), with the
  reason text always shown alongside the color.
- **English and Japanese UI** — switch languages from the Settings dialog
  (English by default). Note: Sieve Referee's own explanation text for a
  flagged text pair is generated in Japanese regardless of UI language,
  since the engine's calibration is Japanese-specific; the detail dialog
  shows it labeled as such.
- **Sortable, filterable results** — click any column to sort; filter
  documents by filename and/or "flagged only"; filter code/text pairs by
  filename.
- **Detail dialog** — double-click any row to see the per-axis observation
  states and the underlying evidence/scores/reason the engine recorded, not
  just the mask string.
- **Detect Universal Statements (new in v0.8.0)** — every scanned `.txt`/`.md`
  file is also passed through Sieve Referee's quantifier audit lane, which
  flags sentences that make universal claims without backing (`theorem` /
  `enumerated` / `sample`) — the kind of "all X are Y" claim that, with no
  proof or finite enumeration behind it, is a hallucination candidate.
  Flagged sentences surface in their own **Detect Universal Statements** page, one row
  per sentence, with the signal (RED = unbacked universal, YELLOW =
  sample-only or unbacked measured), the matched patterns, and a separate
  **Certainty Markers** section in the detail dialog showing any epistemic
  certainty markers (e.g. 「明白に」「例外なく」) co-occurring in the sentence.
  The lane ships with a bundled default modifier-vocab file; users can
  override the path from Settings to swap in a custom vocabulary.
- **Local history** — every scan and anonymization run is saved to a
  local SQLite database
  (`~/.sieve_tray/history.db`); revisit a past run without re-scanning.
- **Configurable** — default export folder, history retention, UI language,
  and the audit lane's modifier-vocab file (empty = bundled default) are all
  adjustable from a Settings dialog.
- **File or folder selection (new in v0.9.0)** — point Sieve Tray
  at a whole folder (the original mode) or pick individual files; the
  audit lane runs on a single document, so file-selection mode is a
  natural fit for quick one-off checks.
- **Self-contained report export (HTML or Markdown)** — every result
  can be exported as a standalone HTML report, or as a Markdown report
  for plain-text / version-controlled workflows.
- **History clear (new in v0.9.0)** — the History and Masking History
  pages each have a "Clear History" button for when you want to wipe the
  local SQLite store.
- **Improved signal colors (new in v0.9.0)** — RED and YELLOW rows
  have stronger pastel backgrounds and the signal column is rendered
  in a signal-colored foreground, so flagged rows are easy to spot at a
  glance even on calibrated monitors.
- **Mask text files** — run the bundled Sieve Redact engine over the
  selected folder's `.txt`/`.md` files with a rules file of your choice;
  every output gets a machine-readable receipt, and the summary always
  reports the masked item count and the byte-integrity verification.
- **Mask an image** — drag rectangles on a PNG (8-bit RGB/RGBA) in the
  region editor, preview the real engine output in place, and save a reusable
  region config; every output gets a machine-readable receipt (pixel integrity
  is verified; byte integrity is not applicable to PNG re-encoding).
- **Mask a folder of images** — apply one region config to every PNG
  (8-bit RGB/RGBA) in the folder. The config kind routes the run:
  region-only configs target PNGs, rule/builtin configs target
  `.txt`/`.md`, and files that don't match are reported as excluded
  (never as failures). A config mixing both kinds is rejected up front
  with nothing processed. Every output gets a machine-readable receipt.
- **Safer images, wider phone coverage (new in v1.3.0)** — the bundled
  Sieve Redact is 0.10.0: images beyond the engine's pixel limit are
  refused up front with a readable message instead of being processed,
  and phone numbers written with a full-width or half-width katakana
  long-vowel mark (`090ー1234ー5678` / `090ｰ1234ｰ5678`) are observed and
  masked exactly like their hyphenated twin.
- **Engine skips surface as unobserved (new in v1.3.0)** — when an
  engine reports that it could not observe a file, Tray lists it under
  "unobserved" with the engine's own reason, so a gap in the analysis
  is never presented as a clean result.
- **Anonymize Tables (new in v0.10.0)** — the **Anonymize Tables** page sends a
  table file (`.csv`/`.json`/`.xml`) to the bundled Sieve Crowd engine:
  inspect columns (distinct counts, unique ratios, suggested roles), dry-run
  the transform to compare before/after alone-row counts, generate a
  pseudonym key, and run deterministic anonymization with a
  machine-readable receipt (records in/out, suppressed count, k achieved,
  status). Protection is k-anonymity against an outsider who knows the
  declared quasi-identifiers; if the requested k is not achievable, the
  engine refuses without writing an output file. Every run is saved to the
  local history database and included in exported reports. The page also
  keeps an 8-column run history view (latest 20 runs, refreshed at
  startup and after each run; new in v1.0.0).
- **CP932 and Excel input (new in v1.3.0)** — the Anonymize Tables page reads
  CP932 (Windows-31J) CSVs and Excel `.xlsx` workbooks through the same
  engine, with the character code auto-detected (a UTF-8 BOM, then
  strict UTF-8, then strict CP932; anything else is refused). The
  engine's notices — encoding adoption, sheet selection, missing formula
  caches — surface in the result details, never in the table area or
  the history.
- **Masking history page** — every masking run (folder and single
  image) is listed in its own page with timestamp, folder, config,
  output location, files and ok count, masked items, and integrity
  failures, and refreshes the moment a run completes.
- **Runs entirely on your machine** — scanning happens 100% locally. Submission
  contents never leave your device: no cloud upload, no API calls involved.
- **Zero-dependency core** — the scanning engine (`sieve_tray.py`) itself
  uses only the Python standard library plus Sieve Lens / Sieve Scope /
  Sieve Referee. The GUI is an optional layer (`PySide6`) on top, kept
  separate so the core stays consistent with the rest of the Sieve series'
  "zero dependency, offline, deterministic" design.
- **Cross-platform desktop builds** — CI produces standalone Windows and
  macOS (Apple Silicon + Intel) apps via PyInstaller; no Python installation
  required to run them.
- **Read the manual in the app** — every screen's chapter (what it does, how
  to use it, how to read its results) travels inside the app and reads
  offline, from the sidebar's Manual page or a page's ? button.

---

## 📦 Installation

### Option 1: Download a pre-built app (recommended)

No Python required. Download the build for your platform from the
[latest release](https://github.com/neguseatama/sieve-tray/releases/latest) -
the asset names are decided from the tag, and `<version>` below is the
release version:

| Platform | Asset |
|---|---|
| Windows | `SieveTray-<version>-windows.zip` |
| macOS (Apple Silicon / M-series) | `SieveTray-<version>-macos-arm64.zip` |
| macOS (Intel) | `SieveTray-<version>-macos-intel.zip` |

Unzip and run `SieveTray.exe` / `SieveTray.app`. If macOS does not open the
app right after the download, run this one line in Terminal and open it
again — it clears both the "unidentified developer" note and the "damaged"
note:

    xattr -dr com.apple.quarantine /Applications/SieveTray.app

(move the path to where you keep the app). Windows SmartScreen may show a
similar one-time note; choose **More info → Run anyway**.

### Option 2: Install from source

```bash
git clone https://github.com/neguseatama/sieve-tray.git
cd sieve-tray
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[gui]"
python3 sieve_tray_gui.py
```

Requires Python 3.10–3.13 (PySide6 does not yet support 3.14).

Installing also brings in the readers that check invisible text in HTML and PDF (the CSS analysis of tinycss2 and cssselect2, and the PDF reader pypdf), as add-on packages of Sieve Lens.

Core only, no GUI (for CLI usage or scripting):

```bash
pip install -e .
```

---

## 💻 Quick Start

### GUI

1. Launch the app. It opens on **Start** — the page names what every
   page does, and dropping a file or a folder on it lists the pages that
   can take it (with the input filled for you when you pick one).
2. Click **Select Folder...** and pick a directory containing one subfolder
   per submission.
3. Click **Run Scan**.
4. Browse results in the **Check Documents**, **Compare Code**, **Compare Texts**,
   and **Detect Universal Statements** pages — sort by column, filter by filename, and
   double-click any row for the full per-axis breakdown (audit rows show a
   separate **Certainty Markers** section in the detail dialog).
5. Export a shareable report with **Export HTML Report**. Past runs are
   always available under the **History** page.

(The interface language defaults to English; switch to Japanese from the
Settings dialog. Takes effect after restart.)

### CLI

```bash
python3 sieve_tray.py path/to/submissions -o report.html
```

Expects a directory of subdirectories, one per submission:

```
submissions/
    student_a/
        essay.docx
        solution.py
    student_b/
        essay.docx
        solution.py
```

### As a library

```python
from pathlib import Path
from sieve_tray import run_scan, render

result = run_scan(Path("submissions"), progress=print)
print(result.doc_results)   # path / mask / flagged / h_states / evidence
print(result.code_pairs)    # a / b / mask / h_states / scores
print(result.text_pairs)    # a / b / signal / mask / pattern_name / reason / h_states / scores
print(result.audit_results) # v0.8.0: file / sentence_sha256 / sentence_text /
                           #         patterns / backing / scope / signal /
                           #         pattern_name / reason / certainty_markers /
                           #         modifier_vocab_sha256 / modifier_vocab_count

Path("report.html").write_text(render(result))
```

---

## 🚀 First launch

Download the zip for your platform from the
[latest release](https://github.com/neguseatama/sieve-tray/releases/latest),
unzip it, and run `SieveTray`. If macOS does not open the app right away,
run `xattr -dr com.apple.quarantine /Applications/SieveTray.app` in
Terminal (move the path to where you keep the app) and open it again — it
clears both the "unidentified developer" note and the "damaged" note;
Windows shows its SmartScreen note once — click **More info** →
**Run anyway**, and after that the app starts normally. Each release also
publishes a `SHA256SUMS.txt` list next to the assets and carries the build
provenance, so you can verify the download before the first start —
`shasum -a 256 SieveTray-<version>-macos-arm64.zip` (macOS/Linux) or
`certutil -hashfile SieveTray-<version>-windows.zip SHA256` (Windows) —
and compare it with the list.

---

## 🖼️ Screenshots

| Main window (the Start page) | Anonymize Tables |
|---|---|
| ![Main window](docs/screenshots/main-window-en.png) | ![Anonymize tab](docs/screenshots/anonymize-tab-en.png) |

| File List and Check Code | Draw |
|---|---|
| ![File List and Check Code](docs/screenshots/manifest-page-en.png) | ![Draw](docs/screenshots/draw-page-en.png) |

| Clean Metadata | Normalize |
|---|---|
| ![Clean Metadata](docs/screenshots/clean-page-en.png) | ![Normalize](docs/screenshots/normalize-page-en.png) |

| Compare Tables | |
|---|---|
| ![Compare Tables](docs/screenshots/table-diff-page-en.png) | |

---

## 🔬 Testing

```bash
pip install -e . pytest
pytest -v
```

132 tests cover the core scan/render pipeline (including regression tests for
a CSS rendering bug and for Sieve Referee's paraphrase detection), the
history/settings storage layer (save / load / delete / retention pruning,
including migration from pre-Referee databases), and the i18n string tables
(English/Japanese key parity), plus the vendored Sieve Redact
integration (byte-pin sync and exit-code mapping), and the image
sanitize path (region helpers, receipt handling, and editor widgets
under an offscreen Qt platform), and the folder-uniform image
sanitize flow (config-kind routing, excluded-file reporting, and
tree-level config errors), and the bundled Sieve Crowd integration
(core wrapper, storage, UI widgets, report section, vendor pin sync,
and the About engine list).

CI runs this suite on every push (Python 3.12, on Ubuntu), and
builds Windows/macOS desktop apps on every version tag.

---

## ⚠️ Known Limitations

1. **Code comparison is Python-only.** `.py` is the only extension routed to
   Sieve Scope; other languages are treated as plain documents (or ignored)
   for now.
2. **Text-similarity comparison is plain-text only.** `.txt`/`.md` are
   routed to Sieve Referee; rich formats (`.docx`, `.pdf`) are not
   currently extracted to plain text for this comparison, even though
   Sieve Lens still observes them individually.
3. **Sieve Referee's `reason` text is Japanese-only,** regardless of UI
   language, since the engine's similarity thresholds are calibrated for
   Japanese text. The detail dialog surfaces it labeled as such.
4. **Desktop builds are not code-signed.** Windows SmartScreen and macOS
   Gatekeeper will warn on first launch; this is expected for an unsigned
   build.
5. **This is an observation tool, not a judgment tool** (inherited from
   Sieve Lens, Sieve Scope, and Sieve Referee). A flag means "a human should
   look at this", not "this is confirmed misconduct".
6. **Masking covers plain text and PNG images only** — the masking page's
   folder flow routes by config kind (region-only configs target PNGs,
   rule/builtin configs target `.txt`/`.md`) in a background thread; the
   image editor handles single PNGs (8-bit RGB/RGBA, non-interlaced). Both
   write a machine-readable receipt next to every output. PDF and JPEG
   masking are not supported by the bundled engine.
7. **Quantifier audit is Japanese-calibrated** (new in v0.8.0). The audit
   lane's default universal-scope vocabulary and modifier vocabulary are
   tuned for Japanese text; sentences in other languages may not trigger the
   lane even when they make equivalent universal claims. The lane surfaces
   the vocab sha256 and count in the detail dialog so the calibration is
   visible, and the modifier-vocab file can be overridden from Settings.
8. **Quantifier audit surfaces candidates, not verdicts.** A RED signal
   means "this sentence makes a universal claim with no backing recorded in
   the tagfile" — it is a hallucination *candidate*, not a confirmed
   hallucination. The tagfile is the source of truth for backing labels
   (`theorem` / `enumerated` / `sample` / `unbacked`); audit_text() does not
   populate the tagfile automatically. A human must confirm whether a
   flagged sentence is actually unbacked or merely un-tagged.
9. **Anonymization protects against the declared quasi-identifiers only**
   (new in v0.10.0). Sieve Crowd's k-anonymity guarantee holds against an
   outsider who knows exactly the columns declared as `qi`; columns you
   forget to declare are not protected. The declared qi, the achieved k,
   and the before/after alone-row counts are always surfaced, so the
   protection scope stays visible — and the engine refuses to write an
   output file when the requested k is not achievable.

---

## 📚 Related Projects

- [Sieve Core](https://github.com/neguseatama/sieve-core) — deterministic
  structure aggregation & confidence scoring base engine
- [Sieve Lens](https://github.com/neguseatama/sieve-lens) — invisible-content
  observation engine (documents)
- [Sieve Scope](https://github.com/neguseatama/sieve-scope) — code
  similarity detection engine
- [Sieve Referee](https://github.com/neguseatama/sieve-referee) — text
  paraphrase / plagiarism detection engine
- [Sieve Redact](https://github.com/neguseatama/sieve-redact) — deterministic
  masking with change records (text & PNG)
- [Sieve Order](https://github.com/neguseatama/sieve-order) — prompt surface
  structure observation engine (6-bit observation space)
- [Sieve Crowd](https://github.com/neguseatama/sieve-crowd) — table
  anonymization / privacy protection engine

---

## 🎨 Application Icon

<img src="assets/icon.png" width="96" alt="Application icon">

Design: [AURA_HYSTERICA](http://www.maroon.dti.ne.jp/clover-hp/)

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details.

Copyright (c) 2026 Kai IWASAKI

---

## 👤 Author

* **Kai IWASAKI**
