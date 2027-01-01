**English** | [日本語](https://github.com/neguseatama/sieve-tray/blob/main/README.ja.md)

# Sieve Tray v2.56.0

**A desktop app for everyday notes and for the checks you run before
handing things over**

Sieve Tray keeps your notes and gets your files ready to hand on, and
everything runs on your machine:

- **Write and view notes** — a notes folder of Markdown files, the
  read-only browse of the links, the tasks, the tags and the month
  calendar, the export to
  one HTML site or one electronic book, the slides, the attachments
  overview, and the materials you build from the notes for an AI with
  the reply checked against them.
- **Check and mask before you hand things over** — the folder export
  that splits what you hand on from what you keep, the hidden text and
  hidden prompts the document check observes (the Excel workbooks and
  PowerPoint presentations included), the similar submissions
  Compare Submissions reports, the masking of folders of text files,
  PNG images and Word documents, and the metadata that leaves the
  files before they travel.
- **Anonymize tables and check them against each other** — the
  deterministic table anonymization, the matching of a published table
  against an external one, and the comparison of two CSV tables by the
  key columns.
- **Tidy files** — rename plans, UTF-8 normalization, the PDF split /
  merge / rotate, page images and text recognition, the file list with
  the check code, the lots drawn with a public seed, and the collected
  answers measured against your own references.
- **Find the screen you want** — the Start page names what every page
  does, Help answers a typed question with the bundled manual's own
  sentences, the manual reads offline, and the past runs reopen from
  the two history pages.

A flagged item means "this deserves a human look", not "this is
confirmed misconduct" — Tray is an observation tool, and the engines
under it observe, they do not judge.

![The main window (the Start page)](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/main-window-en.png)

Install:

```bash
pip install "sieve-tray[gui]" && sieve-tray-gui
```

The pre-built Windows and macOS apps ride the
[latest release](https://github.com/neguseatama/sieve-tray/releases/latest);
on macOS, run `xattr -dr com.apple.quarantine /Applications/SieveTray.app`
once and open the app again (move the path to where you keep the app).

---

## ✍️ Write and view notes

The **Write notes** page takes the folder that keeps your notes, and
you write. Saving touches the
body only — the encoding, the BOM and the line endings stay exactly as
they were — and the status line counts the characters, the size and the
approximate tokens while you write. The preview shows the rendered note
beside the editor with the link states and the drawn math, typing `[[`
offers the note names, and the six LaTeX math templates join the sixteen
bundled templates. The preview draws the ` ```mermaid ` fences as the
diagram pictures: the text color follows the screen's own scheme, a
diagram wider than the pane scrolls sideways, and the line under a
figure opens the list of the lines it did not draw and saves that
figure's SVG. The ` ```chart ` fences (the bar, the line
and the pie) and the pie, the Gantt, the ER, the state, the sequence,
the mind map, the timeline, the class diagram, the journey, the
quadrant chart and the git graph forms draw as the
same pictures, and the insert menu carries the state, the chart, the
Gantt, the ER, the sequence, the mind map, the timeline, the class,
the journey, the quadrant and the git
fence next to the flowchart fence. The `$…$` formulas show as their own characters when the
conversion reaches them (`α`, and friends). The insert menu places a
diagram fence at the caret in one undo step, and the exports carry the
"Include the diagrams as pictures" choice (on by default) — the HTML
site and the book carry the drawn figures (the slides lane shows the
choice disabled with its reason). The note's leading metadata (the
properties) edits
in the **property panel** with the input each type takes — strings,
numbers, booleans, dates and lists, one row per key, one operation per
undo step — and the property region's diff comes up before the save.
The **Explore notes** screen searches the vault's keys, values and
tags: pick a key and its values with their notes come up, spelling
variants included, and the picked key or value carries the bulk
operations — preview the plan, apply, undo — while the definition
editor writes the keys' description, type, required mark and choices
to `.sieve-notes/properties.json`. The condition you narrowed with
saves under a name into the **saved searches**, the listing runs the
picked search's own notes, and one saved search can drive the bulk
operations' targets. The **note tables** show the notes of a saved
condition in a table whose columns you pick, and **Export...** writes
the table as CSV, Markdown or HTML. The **Browse notes** page observes
the same folder
read-only:
the findings name every broken link with its note and line, the tasks
count their items per note — typing a due month (YYYY-MM) adds the
month's due rows to the totals and the due column to the note table —
and nothing is written to disk. The **Calendar** tab draws the
vault's own month calendar: the month box carries the vault's dated
months with the newest one chosen to begin with, the week start is
Monday or Sunday, and ticking "Overlay due tasks" draws the month's
due tasks beside the dated notes, with the day counts under the
figure. The save writes the engine's own output as SVG, Markdown,
HTML or JSON to the place you pick (an existing file is never
written). The link
graph narrows what it draws: a focus note with a depth (the notes
around it), a saved search as the filter, the tag or folder colors
with their legend beside the figure, and a dashed mark on the notes
without any link. The notes
travel too: **Export site** writes one interlinked HTML site or one
electronic book (EPUB) - each page can carry the notes that link to
it (the backlinks), a small figure of the notes around it (the
neighborhood graph, depth 1 to 3), and the site can write one whole
graph page colored by tag or folder,
**Slides** turns one note into slides the
browser sends one page at a time, **Attachments** lists the images and PDFs
the notes use with the unused and the duplicate ones, **Make
materials** builds the text you hand to an AI from the notes with a
receipt that **Check replies** reads back, **Check in browser** opens
the open note as MathML-rendered HTML, and **Scratch Run** runs a
snippet of your own code once, in a fresh temp folder that is removed
when the run ends.

![The write-notes page](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-page-en.png)

![The write-notes page with the preview](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-preview-en.png)

![The write-notes page with the diagram preview](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-diagram-en.png)

![The write-notes page with the property panel](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/editor-properties-en.png)

![The explore screen's properties](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-properties-page-en.png)

![The explore screen's saved searches](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-searches-page-en.png)

![The explore screen's note tables](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/explore-tables-page-en.png)

![The browse-notes page](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/notes-page-en.png)

Details: [the write-notes page](https://github.com/neguseatama/sieve-tray/blob/main/docs/editor-page.md),
[the browse-notes page](https://github.com/neguseatama/sieve-tray/blob/main/docs/notes-page.md),
[the properties](https://github.com/neguseatama/sieve-tray/blob/main/docs/properties.md),
[the diagrams and the math](https://github.com/neguseatama/sieve-tray/blob/main/docs/diagrams-and-math.md),
[the explore screen](https://github.com/neguseatama/sieve-tray/blob/main/docs/explore-notes.md),
[the export page](https://github.com/neguseatama/sieve-tray/blob/main/docs/export-page.md),
[the slides page](https://github.com/neguseatama/sieve-tray/blob/main/docs/slides-page.md),
[the attachments page](https://github.com/neguseatama/sieve-tray/blob/main/docs/attachments-page.md),
[the materials and reply check](https://github.com/neguseatama/sieve-tray/blob/main/docs/pack-page.md).

## 🚪 Check and mask before you hand things over

**Export for Sharing** gets a folder ready to hand to an AI or to other
people: only the visible text travels, personal information turns into
numbered symbols, and the receipt in the sharing folder carries the
counts and the checksums that **Verify export record** reads back. The
**Check Documents** page observes the hidden text and the hidden
prompts per file — the Excel workbooks and PowerPoint presentations
included, with the detail dialog answering their hidden sheets, speaker
notes, cell comments and document properties — and **Compare
Submissions** compares the submissions of a folder against each other,
with **Compare Texts**, **Compare Code** and
**Detect Universal Statements** riding the text, the code structure
and the unbacked universal claims. **Compare Versions** lines up two
versions of a document and tags every changed sentence with its kind —
Word (`.docx`) and ODT (`.odt`) files compare through the engine's own
extraction, the elements it leaves out show with their own names, the
tag chips count the changed numbers, the dates and the swapped
affirmatives and negatives, a sentence you mark checked carries
over to the next comparison, and the result saves as the
sentence-carrying JSON or as the engine's one-file HTML report. The **Masking** page masks folders of text files, PNG
images and Word documents through one rules file — the same value keeps
the same symbol in every file, a Word run reports the removed comments
and the emptied properties, and the comments and the properties stay
in the output when you tick their choices. **Clean Metadata** strips the
metadata from PDF, JPEG, PNG and Office files, and the same document
observations run from the command line and before every commit.

![The gate result and the verification](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/gate-result-en.png)

![The Office evidence in the detail dialog](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/office-detail-en.png)

![The Word document masking result](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/docx-mask-en.png)

![The masking page](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/mask-page-en.png)

![The metadata removal](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/clean-page-en.png)

![The Compare Versions page](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/compare-versions-page-en.png)

Details: [the features behind this section](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md),
[the receipt vocabulary](https://github.com/neguseatama/sieve-tray/blob/main/docs/receipt-reference.md),
[what the metadata removal takes away](https://github.com/neguseatama/sieve-tray/blob/main/docs/clean-metadata.md),
[the command-line check](https://github.com/neguseatama/sieve-tray/blob/main/docs/check-cli.md).

## 🔗 Anonymize tables and check them against each other

**Anonymize Tables** sends a table file (CSV, JSON, XML — an Excel
workbook included) to the bundled engine: inspect the columns, measure
the before-and-after alone rows in a dry run, generate the pseudonym
key, and run the transform that refuses to write anything when the
requested k is not achievable. The final check runs the engine's verify
on a table before it travels, and **Matching against an external
table** counts, on the columns the external table shares with the
published one, how many rows of the external table each published row
matches — the 0 / 1 / 2-or-more counts, the single-match
share in per mille and every column's leave-one-out count. **Compare
Tables** reads two CSV tables by the key columns you name and reports
what was added, changed, removed or duplicated.

![The anonymize page](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/anonymize-tab-en.png)

![The external-table matching result](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/crowd-link-en.png)

![The table comparison](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/table-diff-page-en.png)

Details: [the features behind this section](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md),
[the table comparison](https://github.com/neguseatama/sieve-tray/blob/main/docs/table-diff.md).

## 🧹 Tidy files

**Rename** drafts new names under one rule (`{seq}`, `{stem}`, `{ext}`,
`{hash8}`, `{parent}`) and shows the plan before anything is written —
applying builds the renamed copies and the originals stay unchanged.
**Normalize** turns text, JSON and CSV files into UTF-8 with even line
endings, and the character code is never guessed. **Tidy PDF** splits
PDFs by page ranges or by a pages-per-file count, merges a reordered
list into one file and turns picked pages by 90, 180 or 270 degrees.
**Page Images & OCR** writes one PNG per picked PDF page and reads the
text of picked pages and images with the OS standard text recognition.
**Manifest & Check Code** writes the folder out as one table with
checksums — with a key file the record carries a check code only the
key holder can produce, and the receiver's verify confirms the match.
**Draw** deals lots and groups over a roster with a public seed, so
anyone can produce the same result, and **Measure response
distribution** reads collected one-word answers and shows how close
each recording stays to the references you declare.

![The file list with the key file](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/manifest-page-en.png)

![The rename plan](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/rename-plan-en.png)

![The tidy-PDF split](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/pdf-page-en.png)

![The normalization](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/normalize-page-en.png)

![The draw](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/draw-page-en.png)

Details: [the features behind this section](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md),
[the rename procedure](https://github.com/neguseatama/sieve-tray/blob/main/docs/rename-procedure.md),
[the normalization rules](https://github.com/neguseatama/sieve-tray/blob/main/docs/normalize-format.md),
[the manifest format](https://github.com/neguseatama/sieve-tray/blob/main/docs/manifest-format.md),
[the draw procedure](https://github.com/neguseatama/sieve-tray/blob/main/docs/draw-procedure.md),
[the response-distribution page](https://github.com/neguseatama/sieve-tray/blob/main/docs/probe-page.md).

## 🔎 Find the screen you want

The **Start** page names what every page does — dropping a file or a folder on it lists the pages that can take it, with the input filled for you when you pick one. **Help** answers a typed question with the
bundled manual's own sentences — the purpose cards move straight to
their page, and an answer's **Open this chapter** brings the section up
in the manual. The **Manual** page reads every screen's chapter
offline, in
the language the screen speaks, and the past runs reopen from
**History** and **Masking History**.

![The help page with one question answered](https://raw.githubusercontent.com/neguseatama/sieve-tray/main/docs/screenshots/help-page-en.png)

Details: [the features behind this section](https://github.com/neguseatama/sieve-tray/blob/main/docs/features.md).

## 📦 Installation

### Option 1: Download a pre-built app (recommended)

No Python required. Download the build for your platform from the
[latest release](https://github.com/neguseatama/sieve-tray/releases/latest) -
the download file names are decided from the tag, and `<version>` below
is the release version:

| Platform | File |
|---|---|
| Windows | `SieveTray-<version>-windows.zip` |
| macOS (Apple Silicon / M-series) | `SieveTray-<version>-macos-arm64.zip` |
| macOS (Intel) | `SieveTray-<version>-macos-intel.zip` |

Unzip and run `SieveTray.exe` / `SieveTray.app`. Windows SmartScreen may
show a one-time note; choose **More info → Run anyway**.

### Option 2: Install from source

```bash
git clone https://github.com/neguseatama/sieve-tray.git
cd sieve-tray
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[gui]"
python3 sieve_tray_gui.py
```

Requires Python 3.10–3.13 (PySide6 does not yet support 3.14).

Installing also brings in the readers that check invisible text in HTML
and PDF (the CSS analysis of tinycss2 and cssselect2, and the PDF
reader pypdf), as add-on packages of Sieve Lens.

Core only, no GUI (for CLI usage or scripting):

```bash
pip install -e .
```

## 🚀 First launch

Download the zip for your platform from the
[latest release](https://github.com/neguseatama/sieve-tray/releases/latest),
unzip it, and run `SieveTray`. If macOS does not open the app right
away, run `xattr -dr com.apple.quarantine /Applications/SieveTray.app`
in Terminal (move the path to where you keep the app) and open it again
— it clears both the "unidentified developer" note and the "damaged"
note; Windows shows its SmartScreen note once — click **More info** →
**Run anyway**, and after that the app starts normally. Each release
also publishes a `SHA256SUMS.txt` list next to the download files and
carries
the build provenance, so you can verify the download before the first
start — `shasum -a 256 SieveTray-<version>-macos-arm64.zip`
(macOS/Linux) or `certutil -hashfile SieveTray-<version>-windows.zip
SHA256` (Windows) — and compare it with the list.

## 🔬 Testing

```bash
pip install -e . pytest
pytest -v
```

The suite runs on every push on Linux, Windows and macOS, and the
release workflow builds the desktop apps on every version tag. The
README screenshots ride their own capture script
(`tools/make_screenshots.py`); the tests check the written images only.

## ⚠️ Known limitations

1. **The scan's code comparison is Python-only.** `Compare Code` pairs
   Python files; the other programming languages compare in `Compare
   Submissions` with the common method.
2. **The text comparison is plain-text only.** `.txt` / `.md` pair up in
   `Compare Texts`; the rich formats observe individually and do not
   pair up.
3. **Sieve Referee's `reason` text is Japanese-only,** whatever the
   screen language is, since the engine's thresholds are calibrated for
   Japanese text; the detail dialog shows it labeled as such.
4. **The desktop builds are not code-signed.** Windows SmartScreen and
   macOS Gatekeeper show a one-time note on the first launch.
5. **A flag is a candidate, not a verdict.** Every signal means "this
   deserves a human look" — the engines observe, and the human decides.
6. **Masking covers text files, PNG images and Word documents.** PDF
   and JPEG masking is not part of the bundled engine.
7. **The quantifier audit is Japanese-calibrated.** Sentences in other
   languages may not trigger the lane even when they make equivalent
   universal claims; the vocabulary stays visible in the detail dialog.
8. **Anonymization protects the declared quasi-identifiers only.** The
   declared columns, the achieved k and the alone-row counts stay
   visible, and the engine refuses to write an output when the
   requested k is not achievable.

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

## 🎨 Application Icon

<img src="assets/icon.png" width="96" alt="Application icon">

Design: [AURA_HYSTERICA](http://www.maroon.dti.ne.jp/clover-hp/)

## 📄 License

MIT License. See [LICENSE](https://github.com/neguseatama/sieve-tray/blob/main/LICENSE) for details.

Copyright (c) 2026 Kai IWASAKI

## 👤 Author

* **Kai IWASAKI**
