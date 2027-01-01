# Changelog

## [2.58.0] - 2027-01-02

### Added

- The 挿入 menu gains ツリーマップ (`Treemap`), 特性要因図 (`Ishikawa diagram`) and ツリー表示 (`Tree view`): the `treemap-beta`, `ishikawa-beta` and `treeView-beta` fences join after the radar fence with the measured clean bodies drawing with no error and no notice in both languages (the treemap at the pinned viewBox `0 0 512 380`, the ishikawa at `0 0 302 208` in Japanese and `0 0 380 208` in English, the tree view at `0 0 164 112` carrying one body for both languages), the editor preview and the exports' figure lanes drawing the three kinds through the same parts.
- The ishikawa's two new error words carry their names in both languages (`missing_event` for the code without the effect line and `missing_cause` for the code without the category line; the ishikawa's other words and the whole tree view family ride the shared keys, and the treemap family's names joined in the previous release).

### Changed

- The dependency floor moves to `sieve-notes>=0.52.0`, and the vocabulary watch's lane table carries the ishikawa and the tree view families beside the treemap family.

## [2.57.0] - 2027-01-01

### Added

- The 挿入 menu of the note editor gains レーダー図 (`Radar chart`): the `radar-beta` fence joins after the block fence with the measured clean body drawing with no error and no notice in both languages (the title, the axis and the curve lines and the `max` cap riding the engine 0.49.0's own radar renderer), the editor preview and the exports' figure lanes drawing it through the same parts, the radar's four new error words (`missing_axis`, `missing_curve`, `bad_curve`, `bad_option`) and the `value_clipped` notice carrying their names in both languages beside the shared `bad_axis`, `too_large` and `unsupported_syntax`, and the range wording (`bad_range`) changing to one sentence the XY chart and the radar both answer (when the y-axis range does not read and when the radar's maximum does not grow past its minimum).
- The manage tab of the Session & Memory page gains the moved notes' rebind: the dry run shows the links whose note moved with exactly one candidate (the old and the new path beside the decision and checkpoint ids) and the links without one beside their candidate counts, the five drift states after the planned repair ride the engine's own answer (computed for the dry run too), and the dialog's Yes applies the shown moves at once or nothing.
- The manage tab gains the edited note's acceptance: the note's root-relative path names the records whose drift word is `modified`, the dry run shows them beside the after-counts, the dialog's Yes takes the note's present content as their new basis, and both repairs ride the settings' own notes folder while the engine's error words (`path_not_allowed`, `target_not_found`, `human_only`, `db_unusable`) keep the `memory_error_<word>` naming.

### Fixed

- The notes screen's tables name their columns again: the findings and the tasks tables show ノート (`Note`) for the note column instead of the key's own spelling, and the totals tables name their two columns (項目 / 値) instead of the plain numbers 1 and 2.
- Two more screen words that rode keys the tables did not carry show their own sentences again (the note editor's diff dialog close button and the matching status while a run is in flight), and the screens' key watch now checks every key the GUI uses against the tables in both languages, so a missing one cannot show its key's spelling.

## [2.56.0] - 2027-01-01

### Added

- The Session & Memory page gains the 現状 (`Overview`) tab: one row per project with the engine's own counts (`overview_db` verbatim - the decisions, the proposed, the open checkpoints, the latest checkpoint's session label and its next action), a picked row handing the project to the existing list filter and the handoff box, the truncated cap naming its own notice, and the memory file's absence answering the same word the other tabs answer while nothing is created.
- The page gains the 変更 (`Changes`) tab: what moved since a date or a checkpoint, shown as the engine's own `render_changes_md` markdown byte for byte beside the count line (`changes_summary`'s decisions, checkpoints and truncated), the count cap riding the engine's own constants, the copy and the save taking the text out (one new `.md`; an existing file is never overwritten; the memory is only read), and a vault answer naming the engine's own words (`invalid_date`, `target_not_found`) while `(no changes)` keeps the engine's own bytes.
- The handoff tab gains the 文字数の上限 (`Text cap`) box: empty keeps the uncapped bytes, a value hands the engine's own `render_resume_md(..., budget=...)` through (100 to 20000, the engine's own constants read at run time), the display, the copy and the save riding the capped bytes, and a cap the engine's required parts cannot fit naming `too_long`.
- The tasks tab gains 予定（ガント） and 予定（年表） (`Schedule (gantt)` / `Schedule (timeline)`): the notes engine's own `tasks_gantt_text` / `tasks_timeline_text` shown byte for byte in the same view, copy and save flow as the board and the flow texts, a vault without due tasks naming the engine's own `gantt_none` / `timeline_none` (both riding the diagram table beside the board's and the flow's own `*_none` words), and the truncated flag naming its own notice.
- The diagram tab's figure caption save row now works (one new `.svg` written with the engine's own `render_mermaid` bytes; an existing file is never overwritten), and the Sankey lane's names follow the engine's own word (サンキー図 / `Sankey diagram` in the 挿入 menu, サンキー図のテキスト / `Sankey text` in the tasks tab; the saved keys and the settings stay untouched).

### Changed

- The dependency floors move to `sieve-notes>=0.48.0` and `sieve-recall>=0.8.0,<1`, the overview, the changes and the schedule lanes carrying the engines' own values and bytes with Tray carrying no copy of any constant.

## [2.55.0] - 2026-12-31

### Added

- The Session & Memory page gains the 図 (`Diagram`) tab: one project's records as Mermaid text, the engine's own `render_diagram_text` answer shown byte for byte (the flow and the timeline kinds, the confirmed-only filter off by default and the record cap of 1 to 100 riding the engine's own constants read at run time), the counts line carrying the engine's own values (the decisions, the checkpoints, the edges or the dates, and the truncated flag naming its own notice), and a project without records naming the engine's own word while the database stays untouched.
- The tab's 「描いて見る」 (`Draw it`) renders the same text through the notes engine's own `render_mermaid` in the preview part the note figures already render through (no new display part), the render's error and notice words naming themselves through the diagram table beside the cut's notice; 「コピー」 and 「保存」 ride the handoff tab's own flow, the save wrapping the text in the ` ```mermaid ` fence into one new `.md` (an existing file is never overwritten, the memory is only read, and the record bodies stay out of the logs, the history and the exception messages).
- The 挿入 menu gains 「パケット図」 (`Packet diagram`) and 「ブロック図」 (`Block diagram`): the `packet-beta` and `block-beta` fences join after the XY chart fence, the measured clean bodies drawing with no error and no notice (the packet at the pinned viewBox `0 0 572 120` in both languages, the block at `0 0 244 136` in Japanese and `0 0 328 136` in English, where the word "Process" makes the unit width).
- This release names the notes 0.47.0 packet and block families in both languages through the diagram table (`missing_field`, `bad_field`, `not_contiguous`, `missing_block`, `bad_block`, `bad_columns`, `bad_span` and the `label_wide` notice beside the shared `too_large` and `unsupported_syntax`), the vocabulary watch's lane table and the release's own vocabulary check carrying the two families.
- The manual gains the diagram tab in the Session & Memory chapter and the two fences in the diagrams chapter (both languages).

## [2.54.0] - 2026-12-30

### Added

- The Session & Memory page's manage tab carries the memory's own management, every operation the person's own (`actor="human"`), with the irreversible ones behind their own dialogs (a No changes nothing): the dump of every record into one new JSON file (`dump_db`), the import of a dump with the keep-the-review-states choice off by default (`import_dump`, the answer showing the added and the skipped counts and the mask count), renaming a project (`rename_entity`), deleting one after the dialog asks the project's name typed back (`forget_entity`; a mismatched name answers `confirm_mismatch` and removes nothing), and pruning the replaced decisions and the closed checkpoints that predate a date (`prune_db`; the dry run's counts and ids show first, the dialog's Yes applies). An import, a rename, a removal or a prune refreshes the list and the counts.
- The drift audit tab gains the diagnosis: the engine's own `doctor_db` walk (the notes folder riding the audit's own box when it holds one) with the findings in a table - the finding's name through the `memory_doctor_<kind>` keys, the project, and the count, the ids or the record's id the engine answered.
- The handoff tab gains the 履歴 (`History`) count (0-10, the default 0): the engine's `resume_session(..., history=N)` folds that many past sessions into its own text, and 0 keeps the 2.53.0 bytes.
- The tasks tab gains the kanban and the flow texts: the 「かんばんのテキスト」「流れ図のテキスト」 buttons run the notes engine's own `tasks_kanban_text` / `tasks_sankey_text` (the display is their bytes, the same string the CLI standard output carries, the screen's language inside), the copy and the save take the text out, and the save wraps the text in the ` ```mermaid ` fence into one new `.md` (an existing file is never overwritten, the notes themselves are only read). A vault without the tasks names the engine's own word (`kanban_none` / `sankey_none`), and the truncated flag names its own notice.
- The 挿入 menu gains 「XY グラフ」 (`XY chart`): the `xychart-beta` fence joins after the flow fence, the measured clean body drawing with no error and no notice at the pinned viewBox `0 0 208 296`, the one-undo insert.

### Changed

- The dependency floors move to `sieve-notes>=0.46.0` and `sieve-recall>=0.5.0,<1`, and this release names the engines' new words in both languages: the notes 0.46.0 XY chart's four error words (`missing_x_axis`, `missing_series`, `bad_range`, `value_out_of_range` through the diagram table) and the recall 0.5.0 additions (`invalid_history` and `invalid_date` beside the error words, and the doctor's five kinds as the `memory_doctor_<kind>` keys), with the vocabulary watch's lane table carrying the XY chart family and the completeness walk covering `DOCTOR_KINDS` and `XYCHART_*`; the pure layer (`sieve_tray_memory`) gains the doctor's row builder and the five operations' summaries, every value the engine's own, and `handoff_text` hands the history count through.
- The manual gains the memory chapter's management (both languages), the tasks tab's two texts, and the XY chart in the diagrams chapter's insert list; `scripts/release_vocab_check.py` joins the release (one empty environment with the latest public engines and the built wheel, walking every word the engines carry; an environment without the network skips it).

## [2.53.0] - 2026-12-29

### Added

- The navigation gains the seventh group 「AI の記憶」 (`AI Memory`) and its page 「セッションと記憶」 (`Session & Memory`): one screen over the memory database the AI clients write through MCP. The page carries four tabs (一覧 `List`, 引き継ぎ `Handoff`, 点検 `Drift audit`, 管理 `Manage`), every value it shows is a verbatim piece of a sieve-recall public return, and every operation calls the engine with actor="human": confirming the selected decisions, confirming all proposed of a project filtered by its name (the dialog asks first), deleting the selected decisions and checkpoints, and closing or opening the checkpoints. The decisions list pages 50 at a time; picking a row shows the reason, the supersession chain, the checkpoints it sits in and the linked notes with their drift.
- The handoff tab shows the engine's own paste-ready text for the picked project (and an optional session name), taken out with Copy or Save; the save writes one new `.md` and never overwrites an existing file.
- The drift audit tab picks the notes folder (the pick is remembered) and shows the engine's own audit: the five states' counts and the table of the records other than unlinked.
- The manage tab carries the memory file's place (the pick is remembered; an empty place reads the engine's own default), the engine's counts, the file's check, the backup into one new file and the Markdown export into one new folder, with the include-proposed choice.
- Opening the page while the memory file is away shows the guidance and creates nothing - neither the file nor its folder. The engine's own connect would create both, so the page asks for the file's existence before every engine call.
- The engine's words carry their names in both languages, read at run time off the engine's own vocabularies: the error words, the review states, the categories, the drift states and the checkpoint statuses.
- The manual gains the セッションと記憶 chapter in both languages, and the wheel adds `sieve-recall>=0.3.0,<1` to its dependencies.

## [2.52.0] - 2026-12-29

### Added

- The calendar tab gains the year display: the 「月か年」 switch rides the row (the month keeps the default, so the 2.51.0 screen and run stay what they were), the year box carries the vault's own dated years newest first (the same walk the month scan runs fills both boxes), the draw hands the engine's own `calendar_year` call (svg, md and json - the formats the engine's year carries - the week start riding the engine's own default), the summary answers the total and the count of the months with notes, and the save writes the engine's own output the same never-overwrite way. A year the engine refuses (outside 1900-2999) names its word through the calendar table.
- The 挿入 menu gains 「かんばん」 and 「流れ図」 (`Kanban`, `Flow (Sankey)`): the two fences join the eleven presets, the bodies ride the engine's own clean renders (the measured viewboxes), and the insert stays the one-undo step.
- The screen names the ten error words the engine 0.43.0-0.45.0 added (`kanban_none`, `bad_column`, `bad_card`, `bad_meta`, `sankey_none`, `bad_row`, `self_link`, `cycle`, `duplicate_link`, and the yearly calendar's `bad_year`) in both languages, and the 2.49.0 vocabulary watch keeps covering the two new families through the diagram table's own prefix.
- The manual gains the year calendar and the two fences (the notes and the diagrams chapters, both languages).

## [2.51.0] - 2026-12-28

### Added

- The site export gains two calendar items (each off by default): the
  monthly calendar onto the date pages, and the due tasks overlaid on
  the calendar's days, with the line under the items naming why an
  item cannot ride yet.
- The write-notes screen's insert menu gains the git graph fence
  (gitGraph), whose preset body draws clean in both languages.

### Changed

- The sieve-notes floor moves to 0.42.0, the release that draws the
  git graphs; the six git error words carry their screen names in
  both languages.

## [2.50.0] - 2026-12-27

### Added

- The Notes screen's **Calendar** tab (the eighth view): the engine's
  own month calendar (`calendar_month`) drawn as the SVG preview - the
  same color pass the other previews ride, so the figure follows the
  light and the dark scheme - with the day-count table under it and
  the engine's own totals in the summary line. The month box carries
  the vault's own dated months, newest first, and fills with the
  newest dated month to begin with - never the clock's today; a vault
  without a dated note leaves the box empty and asks for a month
  (月を選んでください). The week start rides the engine's own
  `CALENDAR_WEEK_STARTS` at run time (Monday the default), the
  due-task overlay rides its checkbox (off the default), and 描く
  draws outside the window (the one-lane worker the other tabs ride).
  The box's choices scan rides the engine's own walk
  (`build_vault_index` - the inclusion set, the hidden-folder rule,
  the caps, the skipped files) plus the engine's documented date rule
  (the frontmatter `date` first, else a `YYYY-MM-DD` file stem; a
  date that is not a real calendar day is no date); the engine
  publishes no dated-months lane, so the scan mirrors the documented
  rule and the tests cross-check it against the engine's own
  `calendar_month` counts on the same vaults (the engine is the
  oracle).
- The calendar's save: the engine's own output for the chosen format
  (SVG / Markdown / HTML / JSON, the engine's own `CALENDAR_FORMATS`
  list at run time) written byte for byte to the picked place - an
  existing place is never written, and the HTML's saved wording
  carries the one-line note that the note headings and the links ride
  the file.
- The tasks tab's **期限の月**: a month typed there rides the observe
  run's `tasks_vault(due_month=...)` call - the totals gain the five
  due rows (期限が月内 / 未完 / 完了 / その他 / 読めなかった期限) and
  the note table gains the 期限 column. The empty box hands no
  argument at all, so the plain run's call (and its counts) stay
  byte-identical to 2.49.0. An unreadable month names its word
  (bad_month) and keeps the parts up.

### Changed

- The `sieve-notes` floor moves to the published 0.41.0 - the release
  the tab reads (`calendar_month` with the week start, the four
  formats, the languages, the aliases and the hidden-dir switch, the
  due-task overlay; `tasks_vault` with the `due_month` narrowing).
  Measured in a fresh venv against the PyPI wheel: the request's
  design values reproduce on the engine's own functions (the tk3
  calendar with the overlay answering the two day rows, the tasks due
  month answering due 3 / due_open 2 / due_done 1 / due_other 0 /
  bad_due 1, the SVG byte-identical twice). The GUI wheel tests'
  version and floor pins follow 2.50.0 (the house's per-release
  update); the manual's notes chapter grows the Calendar rows and the
  README names the calendar and the due month.

### Tests

- `tests/test_cal_2_50_0.py` (the design values, all on
  the installed engine): the day table's rows (one row without the
  overlay, two with), the save's byte-identity in the four formats,
  the default month with the clock frozen (a pinned date - the
  answer does not move), the date-rule cross-check battery against
  the engine's own counts over 36 swept months (the quoted, the T,
  the space, the stem, the folded key, the full-width digits, the
  invalid day, the empty value, the hidden folder), the plain-call
  shape and the drawn-byte equality, the plain tasks run's byte-match
  against the pinned 2.49.0 wheel answer, the due rows and the 期限
  cell, the words (the five error names, the due words with no
  期限切れ anywhere, the week-start names), the screen wiring (the
  eighth tab, the fills, the named errors, the save and its refusal,
  the HTML note) and the wheel (the module, the floor, the installed
  answers against the pinned 0.41.0); `tests/test_notes_page_gui.py`
  pins the notes tabs at the eight tabs (2.12.0 → 2.45.0 → 2.50.0).

## [2.49.0]

### Added

- The journey and the quadrant lanes: the engine 0.39.0's six new
  error words carry their display names in both languages (bad_axis
  reading the axis line's shape, not its presence - a later engine
  stops reading an omitted axis as an error), the insert menu carries
  the journey and the quadrant fences (measuring clean in both
  languages), and the vocabulary watch enumerates the engine's own
  word tuples so every published error and notice word answers a
  screen name in both languages (a family the table does not
  classify fails the check).
- The engine 0.40.0's calendar tool words carry their names ahead of
  the calendar screen (the `calendar_error_` keys, the watch's own
  family).

### Changed

- The `sieve-notes` floor moves to the published 0.39.0 (the journey
  and the quadrant draw lanes and their word tuples).

(Older sections live in the repository's full CHANGELOG.)

## [2.49.0] - 2026-12-27

### Added
- The preview draws the journey and the quadrant chart fences (the
  engine's own lanes), and the insert menu carries the journey and the
  quadrant fence next to the class fence, in the screen's own language
  (the journey rides one section, two tasks and two people; the
  quadrant chart rides both axes, four quadrant names and two points).
- The screen names the journey's and the quadrant chart's own error
  words in both languages: the empty journey and the task scores, the
  quadrant chart's axis lines, the points and their range.
- The screen carries the names of the calendar tool words the engine
  0.40.0 adds (the monthly calendar of the dated notes) in both
  languages, so the vocabulary watch keeps covering the family the
  engine added after the floor.

### Changed
- The Sieve Notes floor moves to the published 0.39.0 (the journey and
  the quadrant chart lanes).

## [2.48.0] - 2026-12-27

### Added
- The Export site page carries the per-page graph items: each exported
  page can list the notes that link to it (the backlinks) and carry a
  small figure of the notes around it (the neighborhood graph, with
  the depth 1 to 3 answering the choice alone).
- The Export site page carries the whole-site graph page (one
  graph.html that draws all the site's notes, listed at the head of
  the sitemap) and the graph's color choice (the tag and the folder
  words the engine carries; it picks up when one of the graph items is
  on, so the engine's own refusal stays off the screen).
- The export's own notices show above the result with their names in
  both languages (the engine's own EXPORT_SITE_NOTICE_WORDS).

### Changed
- The Sieve Notes floor moves to the published 0.38.0 (the export's
  backlinks, the neighborhood graphs, the graph page and the graph
  color).

## [2.47.0] - 2026-12-26

### Added
- The Link Graph tab carries the focus note and the depth: the graph
  draws only the notes around the chosen note (the overview table's
  selection rides the box too), and clearing the choice returns to
  the whole vault.
- The Link Graph tab carries the saved searches' filter: the box
  lists the same searches the saved searches' screen shows, and the
  notes the chosen search matches are the ones that draw.
- The Link Graph tab carries the color choice (the tag and the folder
  words the engine carries) with the legend beside the result: one
  colored row per color with the name and the note count.
- The Link Graph tab carries the orphan-notes mark (the notes without
  any link draw with a dashed line), and the engine's own error words
  carry their names in both languages.

### Changed
- The Sieve Notes floor moves to the published 0.37.0 (the graph's
  focus, filters, colors and orphan marks).

## [2.46.0] - 2026-12-26

### Added
- The Compare Versions page reads the Word and the ODT files (the
  `.docx` and the `.odt` files beside the `.txt` and the `.md` pair, a
  folder's documents in the name order too): the extraction rides
  Sieve Referee 1.8.0's own document lane, the SHA-256 stays the
  file's own bytes, and the originals are only read.
- The elements the extraction leaves out (the images, the math, the
  headers and footers, the footnotes, the comments and the tracked
  deletions) show above the result with their own names, and a
  document the engine refuses names its own word (not a Word or ODT
  file, no body part, the body does not read, too large) while the
  page stays alive.
- The Compare Versions page carries "Save HTML..." next to the JSON
  save: the engine's own one-file HTML report (no script, no outside
  read, the same bytes the engine's `--html-file` writes), the
  document notices riding it, and an output name that already exists
  writes nothing and says so.

### Changed
- The insert menu carries the class diagram fence (the body renders
  with no error word and no notice on the engine), and the screen
  names the class words (the diagram carries no class, a member
  line's spelling, the lines the class lane does not draw).
- The Sieve Referee floor moves to the published 1.8.0 (the document
  input lane and the one-file HTML report) and the Sieve Notes floor
  to the published 0.36.0 (the class diagrams).

## [2.45.0] - 2026-12-26

### Added
- The insert menu carries the three fences the engine draws since
  Sieve Notes 0.34.0 (the sequence diagram, the mind map and the
  timeline; the bodies render with no error word and no notice on the
  engine), and the vault's own canvases join the menu: the Canvas
  embed entry lists the vault's `.canvas` files and places the
  `![[name.canvas]]` line in one undo step.
- The preview draws a note's `![[x.canvas]]` embed the engine's own
  `--diagrams` way: a paragraph that carries nothing but one canvas
  embed renders the canvas's SVG figure (the text color the other
  figures ride, the engine's own missing-file note line, the numbering
  shared with the fences), and an embed inside a longer paragraph and
  a render that carries an error word keep the file-name form.
- The Browse notes screen carries the Canvas view: the vault's
  `.canvas` listing in the engine's own walk order (the path, the
  nodes, the edges, the files, the missing count and the status), and
  a double click draws that canvas's SVG with the errors' and the
  notices' own names beside it.  The original `.canvas` never changes.
- The screen names every word of the engine's four diagram families
  (the sequence, the mind map, the timeline and the canvas words) in
  both languages, and the Sieve Notes floor moves to the published
  0.35.0 - the canvas lanes (the listing, the read and the draw) ride
  it.

## [2.44.1] - 2026-12-26

### Fixed
- The notes screen names the canvas check: the published Sieve Notes
  0.35.0 wheel adds the canvas check to the diagnose's checkbox row
  (the row builds from the engine's own list at run time), and the
  2.44.0 screen showed the raw key (`notes_check_canvas`) as the
  checkbox's label and tooltip.  The English and the Japanese wording
  name the check now (Canvas checks / キャンバスの点検).
- The counts table names the canvas finding kinds: the published
  0.35.0 wheel adds the two canvas kinds (the canvases that do not
  read and the ones that name a missing file) to the engine's own
  kind list, and the screen's wording names them now (読めない
  キャンバス / 見つからないファイルを指すキャンバス).  The Sieve
  Notes floor stays 0.34.0: the 0.34.0 answers reproduce unchanged,
  and the 0.35.0 additions touch no other word.
- The notes page's manual carries the canvas check: the new section
  describes the two findings the check adds (the name cell carries
  the engine's error word, or the file node's id for the missing
  file), and the checkbox keeps the row's on/off memory.

## [2.44.0] - 2026-12-25

### Added
- The Explore notes screen carries the note tables: the fifth tab
  lists the vault's saved tables with their row and column counts in
  the definition file's own order, a table whose conditions refuse
  names its reason's word in the row-count column, and the picked
  table lands below with the engine's own headings and rows - the
  caption names the table and its row count, a table over 5000 rows
  says so on one line, and a double-click opens the note.
- The tables are made and edited in one dialog: the name, the
  description, the source search (all notes or one saved search), the
  conditions (one predicate per line, the saved searches' own check),
  the columns (the closed five and the vault's property columns,
  added from the choices and ordered with up, down and out) and the
  sort (none, or one column with its order).  The engine's own checks
  run while the typing pauses and keep the save off while a defect
  shows; the dry run's adds, changes and removes show before the
  write, a same-name save asks for the replacement, and the searches
  tab's Make a table entry starts from the picked search.
- The tables export through the engine's CSV, Markdown and HTML
  lanes: the suggested file name is the table's name with the
  reserved file-name characters replaced, a refused destination names
  the engine's own word and brings the dialog back (nothing is
  overwritten), and the success line counts the rows.  The notes
  page's diagnose carries the note tables' check (the tables that do
  not run and the ones that match nothing, the findings carry the
  table's name and number), the help page answers the table questions
  from the chapter, and the history rows carry the action word and
  the counts only (the new actions are `view_save`, `view_edit`,
  `view_remove` and `view_rename`; the tables' kind names read
  読めない表 and 0 件の表 on the Japanese screen).

## [2.43.1] - 2026-12-25

### Fixed
- The saved searches' listing can no longer start after the notes
  screen's shutdown: the listing re-runs from a queued post (the
  observe's finish and the write's finish queue it), so its start
  could land on a page whose delete is already deferred, and the
  thread's destruction aborted the app pages away from its cause.
  The stopped page starts no lane now, and the window's own shutdowns
  close the page right after, so no live path re-opens one.
- The Sieve Notes floor is bounded at 0.34.0: the 2.43.0 wheel allowed
  any newer engine, and the published 0.33.0 carries the views lane's
  two finding kinds (the views that do not run and the ones that match
  nothing) that the notes page's closed vocabularies did not name.
  The English and the Japanese wording name the two words now, and the
  wheel tests' child installs ride the 0.34.0 engine - the engine's
  sequence diagrams, mind maps and timelines draw on it, so the
  preview draws them, and the engine's own unsupported-diagram-type
  example rides classDiagram.

## [2.43.0] - 2026-12-24

### Added
- The Explore notes screen carries the saved searches: the fourth tab
  lists the vault's saved searches with their note counts in the
  definition file's own order, the picked search's notes land under
  the listing, and the editor checks the conditions' spelling while
  the typing pauses (the first wrong line names its reason's word;
  the save stays off while a defect shows).
- The three condition entries save into the same vault: the files
  tab's narrowing, the properties tab's picked key and value, and the
  tags tab's picked tag each carry a save entry with the condition
  joined the way the engine's predicates read (the suggested name
  joins the typed texts; a same-name save asks for the replacement;
  the dry run's counts show before the write).
- The bulk changes' targets take one saved search as well - the plan
  and the apply ride the same checked list of its own matches; the
  notes page's diagnose carries the saved searches' check (the counts
  name the searches that do not run and the ones that match nothing,
  the findings carry the search's name and number with the reason's
  word), and the history rows the search dialogs write carry the
  action word and the counts only (the new actions are `search_save`,
  `search_edit`, `search_remove` and `search_rename`; the diagram
  guard keeps the refused block's note with the new `render_failed`
  word).

### Changed
- The Sieve Notes floor rose to 0.33.0 - the release that carries the
  saved searches' definition file and the `diagnose` searches check
  the screen reads, and the views lane whose two finding kinds (the
  views that do not run and the ones that match nothing) join the
  words the notes page's counts and findings tables name.

### Fixed
- One diagram's crash in the write screen's preview (the renderer
  raising or answering a shape the screen does not read) returns only
  its own block to the code form with its one-line note - the other
  diagrams and the preview itself stay on the page.

## [2.42.0] - 2026-12-24

### Added
- The preview draws the ` ```chart ` fences (the bar, the line and the
  pie) next to the mermaid fences under one numbering, and the mermaid
  shapes beyond the flowcharts - the pie, the gantt, the ER diagram
  and the state diagram - draw now: the figure reads the aria word
  the engine writes into its own svg tag, so the shapes whose result
  carries no nodes-and-edges pair draw instead of keeping the preview
  from rendering (2.41.0's crash shapes ride the figure lane).
- The insert menu carries four more fences: the state diagram, the
  chart, the Gantt chart and the ER diagram (one undo step each, the
  screen's own language inside, the ER fence carrying no words).
- The export's failed-diagram counts read the chart lane's syntax
  errors next to the mermaid ones, and the result tables list the
  gantt's, the ER's and the chart's own error words after the
  mermaid words (a word two lanes share still lists once).

### Changed
- The Sieve Notes floor rose to 0.31.0 - the release that carries the
  chart fences, the gantt, the ER and the state lanes and the chart
  checks the new shapes read.
- The manual's 図と数式 / Diagrams and math chapter, docs/
  diagrams-and-math.md and the two READMEs carry the new kinds, the
  four insert fences and the words' names; the editor-diagram
  screenshots are re-shot on the fictional note that carries a chart
  and a Gantt figure next to the flowcharts.

## [2.41.0] - 2026-12-23

### Added
- The preview draws the mermaid fences as the engine's own SVG
  pictures: the text color rides the light and the dark sheets, the
  image's size carries the screen's scale, a wide diagram scrolls
  sideways, and the note line under a figure opens the list of the
  lines it did not draw and saves that figure's SVG. A diagram the
  engine refused keeps the code form with its reason's own name and
  the note line. The insert menu places the diagram fence at the caret
  in one undo step, and the formulas the engine's unicode conversion
  covers show as their own characters, with one note line for the
  formulas the export keeps as code.
- The HTML, the site and the book exports carry the Include the
  diagrams as pictures choice (on by default, one saved value): the
  fences export as the drawn figures, the slides lane shows the choice
  disabled with its one-line reason, and the result tables name the
  failed diagrams with the error words' own names. The notes page's
  checks gain the diagram and the math kinds (the engine's own
  diagnose words) with the notes and the lines.
- The manual gains the 図と数式 / Diagrams and math chapter in both
  languages, the purpose cards carry 図を描きたい / Draw a diagram and
  数式を書きたい / Write math, and docs/diagrams-and-math.md carries the
  flows, the closed vocabularies and the measured examples.

### Changed
- The Sieve Notes floor rose to 0.29.0 - the release the request names
  as the start condition: the per-document diagram marker ids (the
  book's chapters keep their arrow ids unique) and the wider math set.
- The help's single-character questions (図) reach the chapter that
  names them - the pair lane's own one-character form.

## [2.40.0] - 2026-12-22

### Added
- The editor's property panel shows the note's leading properties
  (the frontmatter) one row per key, with the input each type takes -
  the string and the empty key as a one-line input, the number as a
  number field, the boolean as a check box, the date as a date choice
  (the datetime shapes stay a one-line input with the engine's own
  format check), the list as the tag input, and the `other` shape
  read-only with its notice line.  Every change rides one engine op
  and one undo step, the completion names the vault's keys and values
  (a definition's description rides the tooltip, its required mark the
  label and its choices the combo box), the property diff shows the
  region's change before the save, and the engine's findings (the
  missing required key, the type, the choices, the spelling variant)
  ride the quiet list under the rows.
- The Explore notes screen searches the vault three ways: Files
  reuses the write screen's own tree with the path, tag and property
  narrowing on the engine's find lane, Properties lists the keys and
  their values (the top 10 and the rest behind one expand, the variant
  marks opening the spelling group), and Tags lists the tags with the
  engine's own variants.  A double-click opens the note in the write
  screen.
- The bulk changes run the engine's plan first: the per-note diff and
  the counts (changed, unchanged, refused with its reason word), then
  the explicit apply whose confirmation names the counts, the undo log
  kept in the app's data folder outside the vault, and the Undo that
  brings the bytes back.  The history screen's Property operations
  table keeps the operation kind, the key names, the counts, the
  timestamp and the undo flag - no property value ever enters it.  The
  definition editor writes `.sieve-notes/properties.json` through the
  engine's own check, showing the diff (a new file whole) before the
  save, four property templates (memo, meeting, reading, daily report)
  join the new-note templates, and the manual gains the プロパティ /
  Properties and ノートを探す / Explore notes chapters beside the new
  purpose cards in both languages.

### Changed
- The Sieve Notes floor rose to 0.27.0 - the release that carries the
  property lanes the new screens read.
- The READMEs say the screen words plainly: the external-table
  matching counts how many external rows each published row matches,
  the download files are named as such, and the slides turn one note
  into slides the browser sends one page at a time.  The same wording
  joins the property features' README sections in both languages.

## [2.39.0] - 2026-12-22

### Added
- The Compare Versions page lines up two versions of a document (.txt
  or .md files, or folders) and shows which sentences changed, with
  the kind and the tags the Sieve Referee diff lane returns: the
  counts and the tag chips on top (a chip keeps that kind only), the
  review list in the middle, and the details below with the old and
  the new sentence one above the other.
- The review state travels with the sentence's hash: a sentence marked
  checked stays checked in the next comparison that carries it, the
  memo travels with it, and a review-record file loads back.  The
  engine's JSON, sentence texts included, saves to a file; the record
  keeps the counts and the two hashes only.
- The manual gains the 版の比較 / Compare Versions chapter in both
  languages, the purpose cards carry "文書の新旧を比べたい" /
  "Compare two versions of a document", and the fictional sample
  documents the page compares ride samples/compare.

### Changed
- The Sieve Referee floor rose to 1.7.0 - the release that carries the
  diff lane the new page reads.

### Fixed
- The document detail dialog's Office table keeps its 件数 / Count
  column inside the dialog: the kind and the count columns keep the
  content width and the position column wraps instead of pushing the
  count column past the edge.  The sidebar gives the long page names
  room to read whole, and a row the ellipsis still cuts carries its
  full name in the tooltip.

## [2.38.1] - 2026-12-21

### Changed
- README.ja.md is rewritten in natural Japanese: the sentences are
  short, and each one states one fact.
- The Japanese wording follows the screens and the bundled manual: the
  page and button names are the ones the app shows, and the prose no
  longer translates the English idioms word for word.
- The flag paragraph and the known-limitations item say the same rule:
  a flag marks a spot for a human look, and nothing is judged.

## [2.38.0] - 2026-12-21

### Changed
- The README walks the app by purpose: the first screen names what the
  five groups of screens do, every purpose section shows its own
  screens, and the long feature details moved into docs/features.md
  and docs/check-cli.md.
- All README screenshots are re-shot offscreen from the bundled
  samples, and the gate result, the Office evidence dialog, the Word
  masking result, the external-table matching, the file list with the
  key file, the rename plan, the PDF split and the answered help page
  join the set.

### Added
- samples/office joins the repository's sample packs: the fictional
  workbook, presentation, Word document, tables and PDF that the
  README's screenshots capture.

### Fixed
- The gate page's run button hands the engine its arguments the right
  way again (the click answered a TypeError instead of writing the
  export).

## [2.37.0] - 2026-12-20

### Added
- The document page observes Excel workbooks (.xlsx) and PowerPoint
  presentations (.pptx) next to Word documents: the evidence table
  answers the hidden sheets, the hidden rows and columns, the speaker
  notes, the cell comments, the defined names, the hidden slides and
  the document properties as counts, positions and state words, and
  the body text stays out of it.
- The masking page masks Word documents (.docx) through the same rules
  file as the other lanes: the receipt reports the masked counts per
  part, the removed comments, the emptied properties, the byte
  integrity and the residue, and the two keep choices leave the
  properties and the comments in the output.
- The anonymize page gains the external-table matching: it observes
  how far an external table reaches into a published one on the
  matched columns, and it reports the 0 / 1 / 2-or-more match counts,
  the per-mille share and every column's leave-one-out count.
- The help page's search reaches the purpose cards too, and English
  questions match on word units, so a question in either language
  lands on the same chapter.

### Changed
- The bundled Redact and Crowd engines follow their 0.14.0 and 0.11.0
  releases, the Sieve Lens floor rose to 0.26.0 and the Sieve Notes
  floor to 0.26.2, and `--self-check` resolves the new vocabularies
  against the engines.

## [2.36.0] - 2026-12-19

### Added
- The Help page finds a screen by what you want to do: purpose cards
  move straight to their page, and a typed question answers with up
  to three cards whose excerpts are the bundled manual's own
  sentences (the same question always gives the same answer).
- The manual gains the ヘルプ / Help chapter in both languages, and
  "Open this chapter" on an answer brings that section up in the
  manual page.

### Changed
- A link that names a note two folders share follows the notes
  engine's 0.26.0 answer: the note of the shortest vault path opens
  (the preview's link reads resolved and the click opens that note),
  a same-depth pair keeps asking with the candidates, and the notes
  engine floor rose to 0.26.0.

## [2.35.0] - 2026-12-19

### Added
- The manual ships 31 English chapters that mirror the Japanese ones:
  an English screen reads the English chapters, a Japanese screen
  keeps the Japanese ones.
- docs/glossary.md collects the English words the manual and the
  English screens use.

### Changed
- `--self-check` inspects the English chapters too, so a distribution
  that lost them says so instead of quietly reading the Japanese ones.
- The notes engine floor rose to 0.25.0, so the exports follow its own
  defaults: the `[^id]` footnotes draw with their counts and one embed
  note fills a whole paragraph without a choice, and the export
  summaries carry the footnote counts and the embed expansion states
  on every call.

## [2.34.0] - 2026-12-19

### Added
- The sidebar pages and the main action buttons carry single-color
  icons drawn from one bundled set, and the icons follow the text
  color of the light and the dark theme.
- The quick-jump palette opens with Ctrl+K (Cmd+K on macOS): typing
  narrows the pages, the manual chapters and the open notes, Enter
  moves and Esc closes.

### Changed
- The Probe page is named 応答分布を測る in Japanese and Measure
  response distribution in English; its page id and its manual
  chapter stay unchanged.

## [2.33.2] - 2026-12-18

### Fixed
- The macOS downloads ship with the release again: the 2.33.1 release
  page carried the Windows build only, so the sealed arm64 and Intel
  bundles and the checksum list were missing from it.
- `SHA256SUMS.txt` and the build provenance are published with the
  release again.

### Changed
- The distribution carries no code change from 2.33.1; the version is
  2.33.2.

## [2.33.1] - 2026-12-18

### Fixed
- **The macOS app ships sealed again**: the release build removes the
  stray extended attributes, signs the bundle ad hoc after the build,
  and verifies the seal before the zip and again after the zip
  expands.

### Added
- **`--self-check` reports the app's own files**: the command checks
  that the bundled manual chapters cover every registered screen and
  that the startup icon and the bundled resource directories resolve,
  prints each missing name on its own line, and every distribution
  runs it right after the zip expands in the release build.

### Changed
- The manual travels as the whole directory (every language
  subdirectory), and the manual page resolves the chapter language
  per screen - the screen's language first, then English, then
  Japanese, with the existing notice when a non-Japanese screen reads
  the Japanese chapters.
- The tests read and write their files with the explicit UTF-8
  encoding.

## [2.33.0] - 2026-12-18

### Added
- **The whole-folder masking run**: the masking page masks every text
  file in one pass - the same value keeps the same symbol in every
  file - and the run's receipt (counts and symbols only, no body and
  no path) lands in the new output folder.
- **The final check for anonymized tables**: the anonymize page runs
  the engine's verify on the table the last run wrote (or another
  picked table) and shows the verdict word and the counts - never a
  cell value.

### Changed
- The engines move to the published releases: Redact 0.13.0 (the
  folder processing), Crowd 0.10.0 (the verify check), and the Lens
  floor rises to 0.25.0, whose Markdown comment rules surface the
  `%%…%%` and `<!-- … -->` comments in the Gate's H5 evidence rows.

## [2.32.1] - 2026-12-17

### Fixed
- **The pack delimiter lines survive the Gate**: `%%--note ...--%%` and
  `%%--end--%%` are no longer read as hidden comments, so a packed
  handoff keeps its note boundaries while the note bodies between the
  delimiters are quarantined exactly as before.

### Changed
- The Gate's hidden-segment record covers the note bodies of a pack
  only - the delimiter lines are never counted as withheld text.

## [2.32.0] - 2026-12-17

### Added
- **The manual page**: every screen's chapter (what it can do, how to use
  it, how to read its results) travels inside the app and reads offline.
- **The chapter list filters by a word** without changing the chapter
  order, the chapter links jump between chapters, and each page's ?
  button opens that page's chapter.

### Changed
- The notes engine floor rose to 0.24.1, so the site and e-book exports
  carry its link-URL fixes.

## [2.31.0] - 2026-12-16

### Added
- **The Page Images & OCR page**: picked PDF pages become PNG images
  (75, 150, 200 or 300 dpi) and picked pages and PNG/JPEG images
  become UTF-8 text files, using the OS's own features only - macOS
  PDFKit and Vision, Windows OCR. The originals keep their bytes, and
  an output name that already exists writes nothing.
- **The language picker lists the languages the OS itself carries**,
  and the result table carries the page number, the char count or the
  pixel dimensions and the sha256 of each written file - the
  recognized text stays in the files.
- **A run leaves the UI thread and stops cleanly**: one call's whole
  process tree dies on the 120-second budget or on the stop button,
  and the page says plainly when an OS has no standard route (Linux).

## [2.30.0] - 2026-12-15

### Added
- **The Scratch Run page**: a snippet of your own code runs once in
  the language you pick - Python, JavaScript on Node.js, C or C++ -
  with your permissions, in a fresh temp folder that is removed when
  the run ends. The stdout and the stderr are collected apart, a run
  longer than the picked timeout (5, 10, 30 or 60 seconds) is stopped
  with its whole process tree, and the stop button does the same.
- **A note's code block opens there**: the write screen's action
  (Ctrl+Shift+X) takes the block at the caret into the run pane; the
  note itself never changes.
- **The frozen app runs your Python when no system Python is found**:
  the app re-starts itself in a run-only mode inside a fresh process;
  the run leaves no history and nothing about a run - the code
  included - is stored.

### Changed
- The Test workflow installs PyInstaller and builds a small replica
  on each OS to measure that run-only child; the release build
  carries the whole standard library for it.

## [2.29.0] - 2026-12-15

### Added
- **The Tidy PDF page**: PDFs split by page ranges or by a
  pages-per-file count, a reordered list merges into one file, and
  picked pages turn by 90, 180 or 270 degrees, writing into the
  folder the page picks. The originals keep their bytes, and an
  output name that already exists writes nothing.
- **The result table carries the written files' names, page counts
  and sha256 digests** - the files' bodies never leave the disk.

### Changed
- The written files are deterministic: the same input and the same
  call write the same bytes.
- pypdf joins the dependencies (6.10.0 or newer, under 8).

## [2.28.0] - 2026-12-14

### Added
- **The margin choice shapes the HTML pages' print margins**: a combo
  beside the paper and the orientation on the export page's site lane
  and the editor's export panel picks narrow, normal or wide; the
  unspecified entry — the default — hands the engine no argument and
  the output stays the same bytes.
- **The book takes a publisher and a rights line**: two fields beside
  the author and the description on the book lane, and the written
  book carries them in its metadata. An empty field hands the engine
  no value at all.
- **A picked cover puts a cover page at the front of the book**: the
  book's first spine item is the cover page, and the result table's
  cover row says so.

### Changed
- sieve-notes floor moves to 0.23.0 (the margin keyword on the HTML
  lanes, the publisher and the rights keywords on the book lane, and
  the cover value's page flag).

## [2.27.0] - 2026-12-14

### Added
- **The color-coding choice joins every export lane**: a combo on the
  export page (the site and the book share one saved value), the
  slides page and the editor's export panel picks how the written
  pages color their code blocks, and the block and language counts
  ride the results. Off — the default — hands the engine no argument
  and the output stays the same bytes.
- **The paper and the orientation shape the HTML pages' print rules**:
  the export page's site lane and the editor's export panel pick the
  paper size and the orientation; the unspecified entry — the default
  — hands the engine no argument.
- **The book carries its own facts**: the book lane takes an author,
  a description and a cover image picked from the vault's own png /
  jpg / jpeg / gif files (none hands no cover), and the written book
  carries them in its metadata.

### Changed
- sieve-notes floor moves to 0.22.0 (the highlight, paper,
  orientation, author, description and cover keywords on the export
  lanes).

## [2.26.0] - 2026-12-14

### Added
- **The editor's bookmarks**: the edit menu attaches a mark to the
  caret's line (Ctrl+F2), the mark column beside the line numbers
  shows every marked line, F2 and Shift+F2 walk to the next and the
  previous one (the ends wrap), and the marks follow the lines when
  the note gains or loses lines. The marks are the tab's own state -
  never saved, gone when the tab closes or the note reopens.
- **The snippets**: the edit menu (Ctrl+Shift+I) opens a filtered
  list of the eight built-ins (date, time, heading, table, callout,
  code block, footnote, math block) and the user's own ones, and the
  chosen snippet inserts at the caret with the cursor where the body
  put it. The add and the delete ride the same list; the names stay
  unique (a duplicate is refused) and the user's snippets ride the
  settings store.
- **The word completion**: Ctrl+Space offers the open note's own
  words that match the typed fragment (never on its own), the keys
  choose, Enter replaces the fragment, Esc closes, and the list
  follows the typing.

## [2.25.0] - 2026-12-13

### Added
- **The heading outline joins the details panel**: the headings' own
  nested tree above the flat list, a click moves the caret, the
  section under the caret carries the highlight, and the tree follows
  the typing once the keystrokes stop.
- **The heading folds**: a mark beside the line numbers folds or
  unfolds a section on the click (the heading's line stays), the view
  menu folds or expands everything, a caret or a search hit inside a
  folded section opens it, and the fold is a display state only - the
  note's characters, the saves and the undo history never carry it.
- **The split view**: the view menu puts one open tab's document beside
  the editor (the same note shares the very document, so the typing,
  the modified marker and the undo stack stay one), the pane carries
  the tab picker and the scroll-sync check (off by default, same-note
  only), and removing the split closes nothing.
- **The line operations**: the edit menu duplicates, moves up or down
  and deletes the lines the selection touches (a selection that ends
  on a line touches that line), each operation reverts in one undo
  step, and an IME conversion keeps every operation out.

## [2.24.0] - 2026-12-13

### Added
- **The editor's writing basics**: the caret line's band, the matching
  bracket highlight with a jump to its pair (Ctrl+M), and the space,
  tab, full-width-space and newline marks. Every decoration is
  display-only - the note's own characters never move.
- **The typing aids**: Enter continues lists (the number grows, a task
  reopens, an empty item loses its mark) and quotes, and the optional
  auto-close completes the half-width and the full-width bracket pairs
  (over a selection it wraps, before the standing closer it overtakes).
  During an IME conversion the aids stay out of the way, and every aid
  edit reverts in one undo step.
- **The save encoding and newline become explicit choices**: the two
  words on the status line open their own menus (the engine's own
  words), the choice waits for the next save and shows its pending
  mark, and picking alone never writes a byte.
- **The appearance (system / light / dark)**: the whole window and the
  editor's own colors draw readable on both schemes, and the in-app
  preview renders with the engine's own dark theme word when the
  application is dark.

## [2.23.0] - 2026-12-13

### Added
- **The draw-the-footnotes choice joins every export lane**: a
  checkbox on the editor's export panel (with the browser check and
  the in-app preview), the export page (the site and the book share
  one saved value), and the slides page. Off — the default — hands
  the engine no argument and the output stays the same bytes.
- **The footnote counts ride the results**: the drawn, undefined and
  unused counts appear in the editor's status and in the export
  tables only when the engine's return carries them.

## [2.22.0] - 2026-12-12

### Added
- **The Probe page reads observation files and shows the results as
  tables**: the compare run picks the nearest declared reference and
  the margin, the stability run measures each cell's answer noise,
  the coverage run lists the answers an observation never produced,
  and the series run arranges several observations in order. The page
  only reads: it writes nothing and collects nothing.
- **The page shows the engine's own values verbatim**: numbers stay
  the strings the engine wrote, a ``null`` becomes the empty cell,
  and the status, nearest, margin and error words carry their own
  display names in both languages.

### Changed
- ``sieve-probe>=0.6.0,<1`` joins the dependencies: the read-only
  reader of the new page needs it, so it installs with the package.

## [2.21.0] - 2026-12-12

### Added
- **The 新規ノート dialog carries six LaTeX math templates**: the
  basics, the reference card, the equations, the matrices and
  vectors, the statistics and the logic. The six originals keep
  their places and their behavior, so the dialog lists twelve.
- **Every LaTeX template is one file that rides the wheel, the sdist
  and the release build unchanged**, and its note is born from one
  pass of ``{{title}}`` replacement, byte for byte.

## [2.20.0] - 2026-12-12

### Added
- **The export and materials pages take three more selection parts**:
  the connected component, the conditions (where predicates) and the
  exclude paths. Every off or empty choice hands the engine no
  argument, so the plain output stays byte-identical.
- **The three parts are the same shared part across the site, the
  electronic book and the materials**: the export site and the export
  epub share one set of values, the materials page keeps its own, and
  both ride the settings.
- **The where input shows the engine's own predicate words** in one
  line under the field, read from the engine at call time.

## [2.19.0] - 2026-12-12

### Added
- **The export page writes the selection as one electronic book
  (EPUB)**: the format choice at the top of the page picks the site or
  the book and rides the settings. The book shares the vault, the
  selection, the language, the frontmatter, the math render and the
  alias resolution with the site, takes a book title of its own, and
  saves to one .epub file; the site-only choices gray out while the
  book is chosen and come back with the site.
- **The book's check and export follow the site's manners**: the check
  renders the book into a temporary folder and the table shows the
  chapter, link, embed and sha256 values, the export writes the picked
  file and compares the written sha256 with the check's (a mismatch
  hints at a vault changed after the check), the open button opens the
  folder the file went into, and the sitemap button belongs to the
  site.

## [2.18.0] - 2026-12-11

### Added
- **The notes page resolves aliases and runs two more diagnosis
  checks** (the unreferenced attachments and the same-content note
  groups): the choices sit off by default and ride the settings, the
  link graph resolves aliases too, and the overview and the findings
  table carry the alias-resolved count and the new rows.
- **The export lanes take a theme and the alias resolution** (the
  editor's HTML export, the export page and the slides page): the
  words ride the engine's own lists, the browser checks carry the
  same choices, and a changed choice voids the export page's check
  until the next one.
- **The export page builds the tag pages and the date pages**, and
  the slides page keeps, hides or splits the speaker notes into their
  own file, with an open button of its own; the result tables carry
  the new counts when the engine return provides them.
- **The materials page resolves aliases** into the packed selection
  the same way.

### Changed
- The sieve-notes floor rises to 0.18.0 (the theme, aliases,
  tag_pages, date_pages and speaker_notes calls; the attachments and
  duplicates checks of the diagnosis).

## [2.17.0] - 2026-12-11

### Added
- **The preview renders math**: inline `$...$` formulas and the `$$...$$`
  blocks show as MathML (the conversion rides the engine's own function;
  a formula the engine cannot render stays verbatim), and the choice
  rides the view menu's Render Math check (on by default) and the
  settings.
- **The preview keeps its scroll position** across updates, with no
  script in the rendered pages.

### Changed
- The preview pane displays on the in-app offline viewer: no external
  browser and no network is involved, and the pane keeps the previous
  text browser where QtWebEngine is unusable.

## [2.16.0] - 2026-12-11

### Added
- **The slides page turns one note into a slide deck**: a horizontal rule,
  a heading 2 or a heading 1 splits the note into slides; the check in
  browser writes into the tray's own store and opens the default browser,
  the export writes into the folder you pick, and the tables carry the
  counts and the sha256 only.
- **Expand note embeds** on the export page and the editor's HTML export
  panel: a note embed (`![[note]]`) that fills a whole paragraph is
  inlined into the HTML. The export page's result table carries the
  expanded, cyclic, depth-limited and missing-fragment counts; the
  editor's status line carries them too when the engine return provides
  them.

## [2.15.0] - 2026-12-10

### Added
- **Check in browser**: the write page's export panel opens the saved
  note as MathML-rendered HTML in the default browser, on its own
  click, into one reused place in the tray's own store (swept at
  startup; the vault is never written).
- **Two export checkboxes, off by default**: MathML rendering and a
  table of contents, on the export panel and the export page — the
  counts of the rendered and the refused math ride the status line and
  the result table, and a changed choice voids the export page's check
  until the next one.

### Changed
- The sieve-notes floor rises to 0.17.0 (the math counts in the export
  returns; the first release that answers the `math` / `toc` calls),
  and the notes page's kind column names the two finding kinds the new
  floor reports (unreferenced_attachment, duplicate_note_content) in
  both languages.

## [2.14.0] - 2026-12-09

### Added
- **The attachments page lists a vault's attachments, read-only**: the
  summary and the list tables name every attachment with its bytes, its
  referencing notes and its full sha256, the four-view filter reshapes
  the list without running the engine again, a duplicate row lights its
  same-bytes companions up, and the path copy, the folder reveal and
  the JSON save ride their own clicks.
- **The write page gains この vault の添付を見る**: the open vault lands
  in the attachments page's input, and the observation runs on its own
  click there.

### Changed
- The sieve-notes floor rises to 0.12.0 (the attachments observation).

## [2.13.0] - 2026-12-09

### Added
- **The export page turns the notes folder into one interlinked static
  HTML site**: the whole vault, or a walk that follows from the starting
  notes — the check runs the export into a temporary folder and always
  removes it, the export rides its own click only, and the written
  manifest digest must still match the check's before the two opens
  ride their own clicks.
- **The editor converts one note between the document and the outline
  shapes**: the conversion works on the editor's current content (the
  original note stays as it is), the result lands in a read-only pane
  with the kept pieces and the shape changes counted, the round trip
  says whether the text comes back the same, and the save-as-new writes
  a fresh `.outline.md` / `.document.md` note (fixed LF bytes, an
  existing name writes nothing).

## [2.12.0] - 2026-12-09

### Added
- **The write page renames a note and keeps every link landing on the
  same target**: the preview shows the move and the exact rewrite spots
  before anything is written, an open note with unsaved changes inside
  the rename's reach refuses to run until it is saved, and the undo log
  (kept outside the notes folder, the newest twenty) rolls the change
  back.
- **The write page exports the open note as one self-contained HTML
  file** into the folder you pick, numbering the file on request when
  the name exists, with an Open button that rides its own click.
- **The browse page gains the optional Markdown checks** - heading
  jumps, code fences without a language and required frontmatter keys
  (off by default keeps the seven findings) - and a **tasks view** that
  counts the open, done and other items per note; the task text never
  leaves the engine.
- **A findings or tasks row opens its note in the editor at the line**
  on a double-click.

## [2.11.0] - 2026-12-09

### Added
- **The materials page builds the text you hand to an AI**: pick the
  vault, the starting notes, the link steps, a template (its blanks
  join as fields), a goal, constraints and a token budget, and the
  page shows the materials text, the notes inside it with their token
  counts, the totals and a four-word inspection - a reference outside
  the materials, a broken link, an unfilled blank, a note over the
  budget - with the paths or numbers each finding names.
- **Copy, Save and the reproduce check run on their buttons only**:
  the save writes the materials text plus a receipt file next to it
  (a save target inside the notes folder writes nothing and says so),
  and the reproduce check reads that receipt and tells whether the
  saved file is still the same materials.
- **The reply check page checks a pasted reply against the last
  materials**: every 「…」 quote is matched at its level (exact,
  spacing, absent, too short), every math block likewise, and every
  `[[link]]` is reported resolved, broken, ambiguous or missing its
  heading, with the in-materials verdict and the totals; the reply
  stays in the paste field and is never written to a file, the
  settings or the history.

## [2.10.0] - 2026-12-07

### Added
- **The write page completes the links as you type**: `[[` opens the
  note-name candidates at the caret (the input narrows them, Up / Down
  choose, Enter fills the text through the closing `]]`, Esc closes,
  an IME conversion keeps them closed), and `[[name#` offers the target
  note's headings in document order.
- **The links open while you write**: Ctrl/Cmd+click or the context
  menu's "Go to Link Target" opens the linked note in its tab (a note
  another window holds comes forward there), a link to a missing note
  offers "Create as New Note" through the engine's create core, and a
  name several notes share asks with the candidate paths.
- **The preview shows the note rendered, read-only**: the View menu's
  Preview runs Off / Side by Side / Switch and the choice is
  remembered; the pane renders the headings, paragraphs, lists, code,
  quotes, callouts, tables and rules, colors the links by the states
  the engine named (a resolved link opens its note from the pane), and
  shows the embeds, the images and the outside addresses as text that
  is never loaded or opened.
- **The preview stays a reader**: the body is escaped so nothing in it
  acts as a tag, the front matter and the LaTeX stay verbatim, the
  refresh rides the pause after the typing (the pure judgment), a note
  over 100,000 characters updates by hand with a one-line reason, the
  rendering runs on its own thread, and the preview has no save path -
  the saved bytes never move.

## [2.9.1] - 2026-12-07

### Fixed
- **The "Open File..." lanes ignored the click**: the button, the
  File-menu action and its OS-standard shortcut handed Qt's checked
  flag (False) into the slot's optional path parameter, so the slot
  skipped the dialog and died on `Path(False)` - the packaged app has
  no stderr, the surface was a dead button.  The write page's lanes
  (button / menu / shortcut) and the masking page's PNG button now
  tell the checked flag from a real path and open their dialogs; a
  real path keeps skipping them (the direct-call lane).  The tests
  ride the real clicked / triggered emissions with the dialogs
  stubbed (they fail on the 2.9.0 tree).

## [2.9.0] - 2026-12-07

### Added
- **One note file opens directly**: the write-notes page gains
  "Open File..." (menu and button, the OS-standard shortcut).  A file
  inside the current notes folder opens as a tab; a file outside makes
  its parent folder the notes folder first (the same save / discard /
  cancel confirm per unsaved tab, and the old folder's tabs close), and
  a folder over the entry cap asks once before it loads.  The browse
  page gains "Choose File..." - the picked file's parent folder becomes
  the observation target.
- **The masking operations have their own page**: the folder flow
  (folder -> Redact rules -> run) and the image flow (PNG -> region
  editor -> run) leave the scan row for a "Masking" page under
  "Before Sharing with AI".  The engine call, the summary message and
  the history rows stay exactly as they were; the screen word is now
  Masking on both languages, and a dropped PNG enters the image flow.
- **The write and browse pages open in standalone windows**
  ("Open in a New Window"): the main window stays usable, one note
  lives in one window (opening a held note raises the holding window
  and selects its tab), closing asks the same save / discard / cancel
  confirm per unsaved tab, one cancel keeps the app open, and each
  window kind remembers its size.

### Changed
- The README now leads with what the app does (write notes and browse
  notes first); the screenshots are re-shot by one tools script from
  the bundled sample (20 images, ja/en), and the sidebar's heading rows
  carry a light gray background.

## [2.8.2] - 2026-12-06

### Fixed
- **The first new-note creation on the editor page wrote the file but
  never opened it**: the rebuild guard
  touched the previous build thread after Qt had already deleted it
  (`finished -> deleteLater`), and the RuntimeError killed the rest of
  the flow silently (the packaged app has no stderr), so the `.md`
  file landed on disk while no tab opened, the tree never showed the
  new note and no error line appeared.  The editor now reads its
  previous thread the notes-page way: the deleted shell counts as not
  running, a still-winding-down thread is stopped and waited for
  (cap 5000 ms), and `shutdown_thread` (the window-close path) got
  the same robustness, so closing the window after visiting the
  editor no longer raises inside closeEvent either.

## [2.8.1] - 2026-12-06

### Fixed
- **The new-note flow on the packaged app** (2.8.0 の実機確認で見つかった):
  the PyInstaller build shipped no `samples/note_templates` and no
  `samples/notes_sample`, so the new-note dialog filled the note from an
  empty template and every new note came out blank (and "open the
  sample" could only report the missing folder).  The release build now
  bundles both folders again (Windows and macOS alike), and the page
  refuses to create a note when the chosen template is not in the
  bundle instead of writing an empty one.
- **A suffix-less new-note name** joined the tree as an attachment
  (gray, unable to open), so the note could not be handled again once
  its tab closed.  The page now appends `.md` to a name that carries no
  extension (the dialog says so in one line; a name that ends with a
  dot stays as it is and the engine's verdict stands).
- **A second notes run started while the previous thread was still
  winding down** could be silently dropped: the run buttons come back
  before the leaving thread has fully stopped (the quit delivery is
  queued behind the fill), and the start guard used to just return, so
  the tables kept the previous run's values (the full-suite pin run
  failed with a stale zero-row plan table).  The page now stops the
  leaving thread and waits for it, so every run reaches the engine.

## [2.8.0] - 2026-12-06

### Added
- **The editor page** (ノートを書く): write a note in a notes folder
  you choose.  The folder tree lists the notes (the attachments stay
  gray and cannot open), the tabbed editors keep one tab per note and
  mark the unsaved ones with a ●, and the side panel shows the
  headings, the outgoing links of the buffer (the state counts and the
  unresolved rows the engine's `resolve_note` returns, with the
  candidates) and the backlinks count.  The status line shows the
  engine's own `text_metrics` values — the characters, the lines, the
  byte count under the note's own encoding (the selection wins, and a
  note whose encoding cannot save a character reports it instead of a
  size) — plus the encoding and the newline as `open_note` names them.
  Saving goes through the engine's save core only: `saved` clears the
  marker and updates the index, `external_change` offers reload /
  save-as / overwrite with a confirmation for each, `unencodable`
  names the line and the column and moves the cursor there, and
  `write_failed` explains itself by cause without ever swallowing the
  failure.  The new-note dialog carries the bundled templates (six
  kinds; the `{{title}}` / `{{date}}` / `{{ask:...}}` holes are filled
  in one pass and never re-expanded), the recovery drafts ride
  `write_recovery` in the settings folder, outside the vault, and the
  page offers them back on the next open (restore or throw away).
  The bundled sample (four notes) seeds a writable copy under the
  settings folder.
- The engine floor moves to `sieve-notes>=0.7.1` (published on PyPI).
  The sidebar grows to 24 rows (18 pages + 6 headings).
- `docs/editor-page.md`: the screen layout, the save flow with the
  three-choice dialog, the recovery and the settings keys.

### Fixed
- The はじめに card of the notes group shows its title again
  (ノートを書きたい・見たい / I want to write or browse notes) instead
  of a bare key, the card's description says notes folder instead of
  the internal word, and the group heading reads Notes / ノート.

## [2.7.0] - 2026-12-03

### Added
- **The Notes page** (ノートを見る): a read-only observation of a
  [Sieve Notes](https://github.com/neguseatama/sieve-notes) vault, in
  five tabs — Overview (totals and the per-note table), Findings (the
  counts by kind and the finding list, with the ambiguous-link
  candidates joined from `index --explain`), Link Graph (the engine's
  SVG rendered with QtSvg, every text format shown as-is, a byte-for-
  byte save), Tags, and Tidy Plan (the rules plan and the order
  ranking, the two exclusive engine modes).  Every value the page
  shows is a verbatim piece of a `sieve_notes` public return value;
  the page computes nothing, adds no word to the engine's closed
  vocabularies and never fills a gap — an engine error dict
  (`too_many_nodes`, `invalid_option`) is displayed as-is.  The
  observations run outside the UI thread (the same pattern as the
  Cohort page) and write nothing to disk.
- The engine floor moves to `sieve-notes>=0.5.0` (published on PyPI;
  the wheel's module is byte-identical to the release-0.5.0 tree the
  pre-work measurements ran on).  The sidebar grows to 23 rows
  (17 pages + 6 headings) and the はじめに page to five cards.

## [2.6.0] - 2026-11-26

### Added
- **sieve-tray check**: observe files and folders for hidden text and
  invisible characters - the same observation the Gate makes, with
  nothing written out. Text, JSON and GitHub-annotation outputs ride
  the same command, and a pre-commit hook plus a GitHub Action call it
  before every commit / pull request.
- **Same value, same symbol**: the Gate's export can mask repeated
  values with the same symbol (off by default; the numbered
  order-of-appearance labels stay as they are).

### Changed
- The engines move to sieve-lens 0.24.0 - the hidden PDF text now
  carries the structured kind words (nine kinds; transparent, clipped
  and same_color join) - and to the published Redact 0.12.0.
- The .obsidian/ and .trash/ folders drop out of folder ingests by
  default; --include-hidden-dirs keeps them.

## [2.5.1] - 2026-11-23

### Fixed
- **The sidebar's History heading** no longer duplicates the page row
  under it: the 2.5.0 heading rode the same string the kept history
  page already carried (ja 履歴 / 履歴 (0), en History / History (0),
  the adjacent rows 18 and 19 - the acceptance on the Mac counted the
  21 rows and saw the pair; the structure pin reads each row's expected
  name from the same dictionary it asserts against, so a
  dictionary-internal collision passed it).  The heading reads
  **履歴を見る / View History** now (the verb-phrase style of
  比べる・調べる / ファイルを整える); the page names, the i18n keys,
  the tooltip and the processing records are untouched.  The new
  uniqueness pin (NV-T13) holds all 21 row names distinct per language
  (the rendered counted suffix stripped) and was measured red on the
  2.5.0 tree before the rename; the startup landing stays the §1.3/§3.4
  last_page restore (ruled unchanged - the observed 表の比較 was the
  saved page, not a defect).

## [2.5.0] - 2026-11-23

### Added
- **The Start page (はじめに)**: the app opens on it; it names what every
  page does (four cards built from the one page-registration table) and
  it takes a drop - the candidates are decided mechanically (extension
  and folder-ness only, never the contents) from the engine-side
  constants, listed in the sidebar page order and split into the pages
  that accept everything you dropped and the pages that accept only some
  of it (a folder-and-file mix puts the folder-only pages - rename and
  manifest - in the "some" group).  An input candidate moves the page and
  fills its input; an open candidate only opens the page (the one-line
  hint rides it); a type no page accepts (.zip, a video) says so.
- **The sidebar headings**: five non-selectable group rows (Before
  Sharing with AI / Compare & Inspect / Tidy Files / Records &
  Verification / History) join the sixteen pages - 21 rows; the arrow
  keys skip the headings and Ctrl/Cmd+1..9 count the pages only; every
  row carries a one-sentence tooltip (ja/en); the selected row always
  scrolls into the viewport.

### Changed
- **Six display names** (the i18n values only - the keys never move):
  Documents -> **Check Documents** / 文書の確認, Text Similarity ->
  **Compare Texts** / 文章の比較, Code Pairs -> **Compare Code** /
  コードの比較, Anonymize -> **Anonymize Tables** / 表の匿名化,
  Quantifier Audit -> **Detect Universal Statements** /
  全称表現の検出, Sanitize History -> **Masking History** /
  マスキング履歴.  The sidebar, the tooltips, the counted titles, the
  Start-page cards, the READMEs and the docs ride the new names; the
  processing records, the JSON keys and values, the CLI, the history
  allowlist and the report outputs keep their 2.4.0 wording.
- **The file-select dialogs of the scan pages** are machine-generated
  from the page's own extension constant (doc -> DOC_EXTS, code ->
  CODE_EXTS, text and audit -> TEXT_EXTS; the label is 対応ファイル /
  Supported files and the All Files secondary filter stays) instead of
  the shared narrower .txt/*.md filter; the Crowd dialog's pattern rides
  `tableio._EXTENSIONS` (the display stays identical).
- **`last_page` fallbacks**: a saved value that does not read as an
  identifier (missing, empty, numeric, unknown) lands on Start (row 0)
  instead of the first scan page; the save and the restore keep riding
  the stable identifiers.

## [2.4.0] - 2026-11-21

### Added
- **PDF joins the metadata clean (`clean`)**: the Info dict is removed
  entirely, the XMP `/Metadata` leaves at every level (the catalog, the
  page, the image and form XObjects, the AcroForm) together with the
  page `/Thumb` and `/PieceInfo`, and the orphans are dropped so no
  removed value survives in the output bytes; the page and the content
  streams, the annotations, the embedded files and the form values stay
  (`content_checksum_match`).  The output `/ID` is derived from the
  content, and an incremental update (/Prev) is rewritten so the old
  front-half metadata survives nowhere.
- **The local kind record**: Gate writes `local/gate-hidden-kinds.json`
  when a PDF hides text - one entry per hidden body carrying the page
  position and one of the six fixed kinds (Tr 3, Tr 7, tiny_font,
  off_page, off_layer, white_text) matched against the fixed list with
  the quoted name part thrown away.  The record never enters `handoff/`,
  the digest or the verify verdict, and a run without PDFs writes
  nothing.
- **The clean page gains the file and the drop entries**: the input now
  accepts a single file (the dialog filter derives from the clean
  extensions) and files/folders can be dropped on the page, beside the
  folder walk and the CLI.
- **The self-check known examples**: `gate --self-check` runs 15 checks
  (a white-background PDF probe joins), `clean --self-check` runs 6
  (a hand-built PDF with a full Info dict joins; no absolute sha256 -
  the same-version two-run equality is the contract).

### Changed
- **The dependency floor**: `sieve-lens[pdf,html-css-full]>=0.23.0` -
  0.23.x reports the six fixed hidden kinds the Gate hidden count and
  the kind record read, and its white-text background judgment keeps
  white text standing on a painted rectangle visible while bare white
  text hides.  pypdf still rides the lens pdf extra and is not declared
  on this side.
- **Cohort and PDFs**: the document lane observes PDFs (the hidden
  count and the fragments reach the receipt and the local report) while
  the PDF text never joins the comparison pool (the existing closed
  words: `not_compared` + `not_applicable`).
- **`clean` reason words for PDFs**: encrypted = `refused`, broken =
  `parse_failed`, no pypdf = `engine_unavailable` - the existing closed
  vocabulary only.

### Fixed
- **The never-painted text no longer leaks as visible**: since Lens
  0.23, the visible text and the hidden report come from one shared
  classification, so characters a PDF never paints (the render-mode 3
  leak that rode the 0.22.1 extraction) cannot re-enter the visible
  side; Gate's handoff output carries only what the page paints, and
  the white-text background judgment keeps white-on-painted visible
  without re-opening the leak.


### Changed
- **Table comparison exit code**: `table-diff` now exits with 1 when
  the comparison finds differences - any of changed / removed / added
  above zero, or a duplicate key (those rows are not compared, so the
  tables do not agree) - and with 0 only when the tables agree;
  2.3.0 exited with 0 in every compared run.  A missing key column or
  a refused read still refuses with exit code 2, so the contract is
  0 = agree / 1 = differ / 2 = cannot run.

## [2.3.0] - 2026-11-17

### Added
- **Metadata clean (`clean`)**: the metadata of JPEG, PNG and Office
  files (docx / xlsx / pptx) is removed into `handoff/` copies - the
  entropy body, the frame and table definitions, the ICC profile, the
  Adobe marker and the `docProps`-outside parts stay byte-identical
  (`content_checksum_match`); an Orientation other than 1 keeps the
  orientation-only minimal EXIF (`orientation_kept`); the same
  observation runs again on every output (all zeros) and the removed
  values appear only in the `local/` report.  PDF stays out of scope
  (`not_applicable`, the reason rides the receipt) until a version
  that can write PDFs.
- **Text, JSON and CSV normalization (`normalize`)**: UTF-8 without a
  BOM, LF (or CRLF) line endings, one trailing newline.  The character
  code is never guessed: a file without a BOM and without valid UTF-8
  is refused with `encoding_unknown` and the strictly readable
  candidates, and is converted only when `--from-encoding` names the
  codec.  `--nfc`, `--newline crlf`, `--check` (observe only).
- **JSON**: the pretty style (indent 2, codepoint-sorted keys, big
  integers exact) and the JCS style of RFC 8785 (UTF-16 key order,
  ECMAScript numbers - pinned against the real Appendix B vectors -
  and `json_number_unsafe` beyond 2^53).
- **CSV**: minimal quoting, untouched cell values, ragged rows counted
  (`csv_ragged_rows`, never fixed), the stable byte-order `--sort-by`.
- **Table comparison (`table-diff`)**: two CSVs keyed by the named
  columns into the closed 5 states (same / changed / removed / added /
  duplicate_key); the receipt carries counts and normalized checksums
  only - the values, the key values and the column names stay in the
  `local/` report.  A missing key column refuses with exit code 2.
- **Verify covers the three new receipts** with the existing closed
  vocabulary (no new reason) and the same exit codes 0 / 1 / 2.
- **GUI**: three new pages (Clean Metadata / Normalize / Compare
  Tables) join at the end of the sidebar (15 items; the last one
  enters the viewport on selection); `--self-check` rides
  `clean`, `normalize` and `table-diff`, the frozen entry dispatches
  them before QApplication, and release.yml runs the three checks on
  every release OS.

## [2.2.1] - 2026-11-16

### Changed
- **PDF observation is back**: the 2.2.0 safety measure that treated
  every PDF as unobserved is lifted.  2.2.0 shipped it because the
  visible-text extraction of the day let the never-painted text leak
  into handoff/ (one sentence of history, measured in the 2.2
  start-up report); Sieve Lens 0.22.1 now excludes the characters a
  PDF does not paint (render mode 3, for example) from its visible
  text, so Gate observes PDFs again and reports the hidden bodies on
  the item.  A PDF without pypdf keeps the closed engine_unavailable
  reason (no detail), and the closed vocabulary is unchanged.

### Fixed
- Invisible text no longer appears as visible text: the leak is fixed
  at the source in Sieve Lens 0.22.1 and the Gate PDF lane rides that
  fix - the invisible marker stays out of the whole handoff/ tree
  (measured by the PD tests, raw bytes, ascii and utf-16).
- `gate --self-check` carries one more item: a hand-built PDF (one
  visible line + one render-mode-3 line) must come back observed with
  the hidden body reported and the marker nowhere in handoff/ -
  the item proves pypdf actually works inside the frozen apps on
  every release OS (the expected count is 13 + 1 = 14).

## [2.2.0] - 2026-11-14

### Added
- **File list and check code (`manifest`)**: list a folder into a
  handoff receipt - every regular file as path/bytes/sha256 in
  relative POSIX form sorted by UTF-8 name bytes (NFC never applied,
  a name that is not valid UTF-8 rides as path null + path_hex),
  duplicates confirmed by real byte comparison, and the whole-folder
  checksum as the hash tree of docs/manifest-format.md §1.
  `--against` diffs a folder into the closed five states
  (same/changed/removed/added/moved, moved pairs bound per sha group
  with one ambiguous_move per multi-candidate group). The receipt
  keeps the 2.1.1 frame (receipt_version 1) and is written last; a
  run without the key stays byte-identical in shape.
- **Check code (`--key-file`)**: gate/cohort/manifest/pack share the
  optional key file - the receipt gains the check_code section
  (key_id = the first 8 HMAC bytes in hex, check_code = HMAC over the
  whole-folder checksum and the canonical receipt body,
  docs/manifest-format.md §2). `verify` gains `--key-file` and
  `--root`, adds exactly two not_verifiable reasons
  (`code_key_missing` / `code_key_mismatch`) while the file-list
  check keeps running and its results still land in items, and keeps
  the 0/1/2 exit codes and the published vocabulary; a real
  difference still dominates not_verifiable, so the list results are
  never hidden.
- **Rename and audit-names**: `rename` plans by default and never
  touches the source - `--apply` builds the renamed copy at
  <out>/renamed (the rule fields are closed - seq / seq:width / stem
  / ext / hash8 / parent - and collisions are detected at the plan
  stage over exact + casefold + NFC against each other and the
  existing directories); `audit-names` audits files AND directories
  with the closed 8 symbols and reports path + symbol only. The
  handoff carries the rule, the counts and the mapping hash only -
  the names stay in local/rename-plan.json
  (docs/rename-procedure.md).
- **Pack and unpack**: `pack` writes the deterministic zip (entries
  in bare-path byte order, 1980-01-01 00:00:00 stamps, ZIP_STORED by
  default, --deflate on file entries only) at `-o` itself next to a
  handoff/pack-receipt.json carrying zip_sha256 and the
  manifest-identical whole-folder checksum; `unpack` runs every
  safety check (absolute path, `..` component, drive letter, and
  collision over exact/casefold/file-inside-file) BEFORE creating
  anything and refuses with zero extraction (exit 1, the receipt
  still written); the roundtrip is byte-identical including empty
  directories.
- **verify.html (`--verify-page`)**: manifest/pack can write the
  self-contained handoff/verify.html BEFORE the receipt and record
  its sha256 in the optional verify_page section - the file list is
  embedded as escaped canonical JSON (a file name cannot close the
  script block), the SHA-256 is a pure-JS core checked against 4
  known values, and the receiver picks a folder (webkitdirectory)
  and reads every file through Blob.slice in 1 MiB chunks; same /
  changed / missing / extra is shown on screen only in plain ja and
  en - no network, no external references, and the check-code
  verification stays with Sieve Tray's verify.
- **Draw (`draw`)**: a verifiable draw over a roster - key(x) =
  SHA-256(UTF-8(seed) || NUL || x), the items ordered by key bytes
  and dealt round-robin into k groups (--groups, or --size so the
  last group can be short); the result with the names lands in
  local/draw-result.json (written before the receipt) and the
  receipt carries the roster hash, the public seed, the parameters
  and the result hash - never the names. docs/draw-procedure.md
  spells the procedure byte by byte with two measured known values
  (KV-D1/KV-D2) and the seed warning sentence.
- **The PDF clause**: the Gate document lane short-circuits a PDF to
  unobserved / engine_unavailable (detail
  pdf_visible_extraction_disabled) BEFORE any engine.observe call,
  regardless of pypdf presence - pypdf's visible extraction ignores
  the 3 Tr render mode, so observing a PDF is where the invisible
  text would start to leak.
- **GUI**: the sidebar grows to twelve pages - the three new pages
  (en: Manifest & Check Code / Rename / Draw, ja: ファイル一覧と照合コード /
  名前の整理 / 抽選・班分け) run the real engines behind the same
  manners (a description written from the actual behavior, a tooltip
  on every part, a placeholder in the result field), the scan
  operation row shows on the scan pages only, and the settings ride
  the menu as a PreferencesRole action (macOS relocates it into the
  application menu, Windows/Linux keep it in the window menu). The
  new pages render uncut at the 880x560 minimum under ja/en and a
  dark palette, and last_page restores them too.
- **README and docs**: the Gate/Cohort sections are rewritten for the
  general software-manual style (the old technical paragraphs moved
  verbatim into docs/receipt-reference.md with one link line in each
  README), the three new features get sections in the same four
  manners (what it does, up to 3 numbered steps, one command block,
  one docs link), and the screenshots are re-shot offscreen at
  1042x900 for both languages (8 shots) with the icon at width 96.
- **The frozen app runs the three Seal self-checks (SL-T20)**:
  release.yml's post-processing starts the built artifact with
  `manifest --self-check` / `pack --self-check` / `draw --self-check`
  on every OS leg after gate/cohort - each builds a small known input
  in a temp folder at run time (the published KV-2 / KV-D1 / KV-D2
  fixtures) and compares the expected values under the same 0/1/2
  exit contract, so a tagged bundle that cannot list, pack or draw
  fails the release.

### Changed
- **Lens extra**: the dependency is now
  sieve-lens[html-css-full]>=0.22.0 (the floor unchanged) - measured
  2026-11-14 in a fresh venv: a bare install cannot observe the
  hidden HTML text (the item is reported engine_unavailable) while
  the same input is observed and flagged once tinycss2 + cssselect2
  are present; pypdf stays out because the Gate PDF lane
  short-circuits by design with or without it. Both READMEs name the
  extra packages in the install note.
- **Screen vocabulary**: the screen strings and the new docs follow
  the M2 vocabulary ruling (キーファイル / 処理記録); the ja wording
  drops the legacy words and docs/manifest-format.md says 順序付け
  (sort key).

## [2.1.1] - 2026-11-13

### Fixed
- **The windows leg of the three-OS Test matrix (run #84: 18 failed,
  five root classes)**: every path string entering a ScanResult, a
  report and the history takes the canonical POSIX-slash form (the
  gate-walk idiom, and `_posix_path_str` at the storage boundary) while
  the engine still opens the native path; the two sample generators pin
  `ZipInfo.create_system = 3` and write the cohort MANIFEST through
  `write_bytes`; the mold fixtures are written with fixed LF
  (`newline=""`); the POSIX-only observation scenarios (the unreadable
  chmod lane, the mkfifo lane, the keygen 0o600 pin) ride the v1.4.0
  `os.name == "posix"` idiom; the GUI startup-geometry pins accept the
  platform layout minimum (`max(decision, minimumSizeHint())`); and the
  single-image sanitize history pin compares the canonical form the
  boundary certifies. The repository pins its own checkout
  normalization (`.gitattributes`: `* text=auto eol=lf`), so every text
  file checks out in the canonical LF form the byte-pins certify on all
  three runners.
- **gate --self-check rides the 0/1/2 exit codes** (CH-T21): 0 = the
  expected observations matched, 1 = a difference, 2 = could not run -
  a difference now exits 1 and fails CI, the same contract the cohort
  leg already had.
- **GUI wording**: the Gate result gains its placeholder (GU-T06), the
  About credits Sieve Order and the tagline names the export (GU-T08),
  the base picker asks for files (GU-T18), the history header fits
  (GU-T19).

### Changed
- **The Test workflow rides the three release OS legs** (ubuntu-24.04 /
  windows-latest / macos-15 on Python 3.12, fail-fast: false): the
  distributed Windows/macOS builds are tested on their own runners, and
  the vendored sieve_redact verification is checkout-normalization-proof.
- **Release trials without publishing**: release.yml gained
  workflow_dispatch - the three-OS build and the two frozen-artifact
  self-checks run headlessly (the frozen GUI entry dispatches
  gate|cohort --self-check to the CLI before QApplication, exit 1/2
  fails the release) while every Release attach sits behind the push
  guard.
- **Release assets take the tag, and the body comes from the
  CHANGELOG** (the 2026-11-13 ruling): the asset names ride
  github.ref_name (SieveTray-v2.1.1-windows.zip and siblings), the
  SHA-256 list and the provenance attestation follow the built zips,
  and the release body is the CHANGELOG section of the tag version,
  extracted by tools/extract_changelog.py - a tag without its CHANGELOG
  section fails the release structurally.
- **Version notation is unified** (the 2026-11-13 ruling): the README
  titles carry the release version as their single version literal,
  downloads point at releases/latest with the asset names described
  generically, and one test pins pyproject (dynamic attr) ==
  __version__ == the first CHANGELOG section == both README titles;
  the six version observation pins follow the bump.

### Note
- 2.1.0 was published to PyPI only - no GitHub tag/Release was cut for
  it (the 2026-11-11 ruling: the pre-fix workflow must not turn a
  v2.1.0 tag into a Release), and PyPI 2.1.0 stays as published. The
  first GitHub tag/Release is v2.1.1.

## [2.1.0] - 2026-11-10

### Added
- **Cohort (the M2 comparison lane)**: pick a submissions folder (plus
  optional base documents) and Cohort compares the submissions against
  each other - Scope's strip_base_sources removes the base text from
  each side (the letter §3.5 span contract), the remaining spans are
  matched, and a pair is flagged when either side reaches 700 per mille
  (the recorded match_per_mille is the higher of the two sides, so an
  inclusion is not missed). The result is a local HTML report (en/ja)
  with the leading line, the marked spans (capped; located by character
  offsets - characters, not tokens; the only token counts are the
  base-removal ratios) and a deterministic SVG graph, plus a
  privacy-checked sharing record: the record identifies items and pairs
  by sequence number only - submission file names (where the personal
  names live) never reach the handoff side, while the local report
  keeps the names. CLI `cohort` (`--base`, `--lang`, `--no-paths`) and
  a GUI "Compare Submissions / 提出物の比較" tab (the ninth sidebar
  page) with the comparison run outside the UI thread (busy-bar
  progress, live engine messages, report/record openers, sample
  self-check).
- **Verification**: `verify` recognizes the sieve-cohort receipt (the
  receipt-only handoff defaults to outputs_only), cross-checks the
  summary arithmetic in every scope (flagged == listed pairs, per-lane
  counts, GREEN == total - RED - YELLOW; a record that does not hold
  together is not_verifiable / summary_inconsistent), hashes the given
  base files against the recorded settings (settings_unavailable on a
  mismatch, required for replay when the record has bases), and replays
  run_cohort with the recorded settings; the verify CLI gains `--base`.
- **Sample pack**: `samples/cohort/` - the seven shapes (the paraphrased
  essay pair, the quotes+bibliography pair, the verbatim assignment
  with --base, the hidden vanish .docx, the unrelated submission, the
  renamed-identifier .py pair, and the .js pair where the excerpt side
  alone reaches 937 per mille) with MANIFEST.json (the sha256 list, the
  run config and the measured expectations - never a digest) and
  `cohort --self-check` (exit 0 matched / 1 difference / 2 could not
  run); generate.py rebuilds every file byte-identically.
- **History**: a dedicated `cohort_runs` allowlist table (no paths, no
  bodies) wired into run_cohort with the gate rule that a broken
  storage never fails the run.
- **Sidebar navigation**: the pages move into a left sidebar
  (QListWidget + QStackedWidget, 160-240px with elide+tooltip,
  Ctrl+1..9, last-page restore), and the window gains the geometry
  restore/reset menu (addendum §3.1).

### Changed
- **Screen wording (addendum §3.2)**: Gate is "Export for Sharing /
  共有前の書き出し" and its receipt is the "sharing record /
  書き出し記録" on the screen; every Gate and Cohort control carries a
  §3.3 tooltip including the SHA-256 sentence on the fingerprint
  checkbox. The sidebar rows keep the original 6px padding and every
  row state names an explicit text colour, so the fixed light sidebar
  stays readable under an OS dark theme (selected row: explicit
  background + colour).
- **Receipt ruling (§2-5, the 2026-11-10 instruction)**: the sharing
  record identifies items and pairs by sequence number only
  (include_paths off) while the input fingerprints stay; the READMEs
  gain the one-line --no-paths advice for CLI runs whose submission
  file names carry personal names.
- **Wheel and distribution (§3.10)**: the two sample packs (gate/* and
  cohort/*) travel in the wheel as package-data, so `gate --self-check`
  / `cohort --self-check` run from an installed wheel; the distribution
  smoke runs from the wheel (measured: gate 13/13, cohort 19/19, exit
  0, in a fresh venv).  The distribution half joins the contract (the
  2026-11-11 ruling): every release.yml bundle carries both packs
  (`--add-data "samples/cohort"` on Windows and macOS), the frozen
  artifact runs both self-checks headlessly right after the build and
  any exit code but 0 fails the release (measured on Linux: gate 13/13
  and cohort 19/19, exit 0, with no display available - and the
  missing-pack state measured at exit 2 / sample_pack_not_available),
  `workflow_dispatch` joins the tag push for the no-publish trial run
  (the release attach sits behind the push guard), and the frozen GUI
  entry dispatches `gate|cohort --self-check` to the CLI before
  QApplication so a self-check run never opens a window.
- **Dependency floors**: sieve-scope raised from >=1.3.0 to >=1.5.0 and
  sieve-referee from >=1.3.0 to >=1.6.0 (sieve-lens stays >=0.22.0) -
  the cohort lane consumes Scope's strip_base_sources and the letter
  §3.5 span contract, and Referee's explanation spans, the
  quotes/bibliography citation split and the 16-char base minimum. All
  three floors are published on PyPI (measured 2026-11-10).

## [2.0.0] - 2026-11-08

### Added
- **Gate (the M1 quarantine lane)**: pick a folder and one pass keeps only
  the visible text of the documents, replaces personal data with Redact's
  label mode (sequential per-occurrence labels), observes the hidden text
  for AI-instruction vocabulary (Lens x Order coupling - only the not-
  visible segments, first 10,000 chars each, up to 500 segments per
  document, truncations and skips recorded), and splits the output into
  `handoff/` (what gets passed on) and `local/` (the operator report and
  the engine receipts with content_sha256).  The normalized receipt
  (`handoff/gate-receipt.json`, written last) carries counts, hashes and
  closed-vocabulary codes - never bodies, hidden text or the replaced
  values.  CLI `gate` / `verify` shapes (the legacy
  `<input folder> -o report.html` shape is unchanged) and a GUI "Gate"
  tab (en/ja).
- **HTML observation lane** (§3.2 as amended 2026-11-08): Lens core does
  not detect `<style>`-rule hiding, so Gate uses the extras lane
  (html_css_selectors) with a charset pre-check done by Gate itself
  (BOM UTF-8 -> strict UTF-8 -> strict CP932 -> refused; CP932 HTML is
  observed through a user-only UTF-8 temp copy removed afterwards).
  Measured (0.22.0): the extras lane reports a rule match as a css_hidden
  segment while its body emitter still marks the matched body visible, so
  Gate fails closed - such an HTML is `not_produced` (`engine_refused`)
  and its visible text is never written to `handoff/`.  Without the
  extras lane the HTML is `not_produced` (`engine_unavailable`).
- **Verification**: `verify` re-checks a receipt at three scopes
  (outputs_only / inputs_and_outputs / replay); overall is match /
  differs / not_verifiable with CLI exit codes 0 / 1 / 2 and closed
  reason vocabularies (7 item reasons, 5 not-verifiable reasons).
- **Sample pack**: `samples/gate/` (13 harmless samples across the 10
  §3.5 categories) with `MANIFEST.json` (SHA-256 + expected
  observations, never a digest); deterministic regeneration via
  `tools/make_gate_samples.py`; a self-check (GUI button and
  `gate --self-check`) compares the expected observations.
- **History**: a dedicated `gate_runs` table (allowlisted counts,
  receipt digest, engine versions; no paths, no bodies), added with
  `CREATE TABLE IF NOT EXISTS`; the existing tables stay untouched.

### Changed
- Vendored Redact 0.11.0 (the certified M1 implementation) and vendored
  sieve-order v1.1.0 (both byte-identical to upstream); `sieve-lens`
  floor raised to the published 0.22.0.  The receipt reports the
  redaction counts as `redact.by_mode` (the earlier draft's
  `redact.aliases` was renamed: 0.11.0 labels occurrences sequentially
  and shares one counter with `label`, so mode counts are the accurate
  vocabulary).

## [1.4.0] - 2026-11-06

### Added
- **Table observation (`scan`) in the Crowd tab**: pick one CSV (UTF-8 or
  CP932) or `.xlsx` file and Crowd 0.9.0's one-page HTML report of how the
  table currently looks — roles, groups, hidden-character findings; no cell
  values — opens in the system browser. The HTML is Crowd's output byte for
  byte (Tray never post-processes it); it is written to a user-only temp
  file (mode 0600), never enters the history, is swept at the next start
  and removed at exit, and a "Save scan HTML as..." action writes the very
  same bytes to a chosen path. Refused inputs surface through the existing
  closed-vocabulary code wording — no values, no traceback.
- **First-launch guidance and distribution verification**: each release
  now publishes a `SHA256SUMS.txt` list of the three assets next to the
  binaries, and the release workflow attaches a build-provenance
  attestation (`actions/attest@v4`; free for public repositories). The
  README (en/ja) gains a short "First launch" section — macOS "Open
  Anyway", Windows "More info → Run anyway" — plus the SHA-256 check.

### Changed
- **Three-stage coloring of unobserved rows (design §3.2)**: the closed
  8-reason vocabulary is grouped into remedy (amber `#fff4d6`; refused,
  parse_failed, unreadable, too_large, symlink_skipped), environment (the
  v1.3.0 gray `#f0f0f0`; engine_unavailable) and excluded (faint gray
  `#f8f8f8`; not_applicable, empty_input). The row background follows the
  stage in the GUI and the HTML report; the reason text stays in the row;
  the aggregate line shows only when something is unobserved; the
  zero-unobserved reports (HTML and Markdown) stay byte-identical to
  v1.3.0.
- **Input notes shape (design §3.3)**: Crowd's per-input observations move
  to the top of the result details as a short bulleted list under the
  "About the input" heading, without color or icon; they stay hidden when
  there is nothing to note.

## [1.3.0] - 2026-11-06

### Added
- **Crowd 0.9.0 vendored (engine update)**: the Anonymize tab now reads
  CP932 (Windows-31J) CSVs and Excel `.xlsx` workbooks through the same
  engine (`sieve_crowd.tabular.read_input`). The character code is
  auto-detected only — a UTF-8 BOM, then strict UTF-8, then strict
  CP932; anything else is refused — with no encoding UI (design doc
  §3.2). Crowd's stderr-equivalent notices (encoding adoption, sheet
  selection, missing formula caches) surface in the result details of
  the tab and nowhere else: they never enter the table area or the
  history payload (the allowlist is unchanged; 0.9.0 added no output
  items — report.py and inspect.py are byte-identical to 0.8.2).
- **Redact 0.10.0 vendored (engine update)**: the sanitize screens get
  the pixel-limit refusal (images beyond 64,000,000 pixels are refused
  up front with a readable message through the existing error path —
  no traceback) and the wider phone observation (`090ー1234ー5678` /
  `090ｰ1234ｰ5678` — full-width and half-width katakana long-vowel
  marks — are observed and masked like the hyphenated twin). The
  existing text anonymization output is byte-identical (golden mold).
- **Engine "could not observe" folds into unobserved (design doc
  §3.4)**: Scope's `skipped` entries (1.3.1+) land in the unobserved
  list with the engine's own closed vocabulary; `scores: null` pairs
  (H1=0) are handled safely; an out-of-vocabulary reason falls to
  `parse_failed` with the original string kept out of the results;
  Tray's own pre-classification and an engine skip pointing at the
  same path count once (the engine's reason wins). Engines without
  the keys (scope 1.3.0, referee 1.5.x) behave exactly as v1.2.0.
- **Series character-code policy in Tray's own reads (design doc
  §3.5)**: `_read_limited` (the 8 MiB-limited read feeding Scope and
  Referee) now decodes strictly — UTF-8 BOM, strict UTF-8, strict
  CP932 — and anything else is recorded as unobserved `refused`
  (detail `unsupported_encoding`). `errors="replace"` is gone
  (v1.0.0 read with replace; the 8 MiB limit arrived in v1.1.0, the
  strict policy only now — measured on the tags), so a CP932 file
  now yields the same result as its UTF-8 twin and no replacement
  character can leak into a result. UTF-16/UTF-32 BOMs refuse
  outright.

### Changed
- **README alignment**: `README.md` (English) now follows
  `README.ja.md` again — same heading structure, same version; the
  limitations section is unchanged (not extended).
- **Referee `skipped` note (measured)**: referee 1.5.1's `skipped`
  payload lives in its CLI/dashboard layer; the `batch_evaluate`
  library API Tray calls returns no such key, so Tray's text lane
  keeps the v1.2.0 behavior (the key-less branch design doc §3.4
  allows). Folding it in awaits an upstream library key.

## [1.2.0] - 2026-11-05

### Added
- **Up-to-date engines in one screen**: the bundled Sieve Crowd is now
  upstream 0.8.2 (the sha256-pinned character table `chartable_v1.json`
  ships with it via package-data; every vendored file is byte-identical
  to the upstream tag) and the bundled Sieve Redact is upstream 0.9.0.
  The latest Crowd/Redact conversion, verification and receipt work is
  available from the existing anonymize/sanitize screens unchanged.
- **Neutral wording for unobserved formats** (design doc §3.5-1): Lens
  reports a missing optional extractor and a truly unknown suffix as the
  same null observation (measured on Lens 0.20.2/0.21.1 - there is no
  distinguishing signal), so the document detail dialog shows
  "This format was not observed." / 「この形式は観測できませんでした。」
  instead of the raw "Unsupported format: <suffix>" engine text. The
  classification (`engine_unavailable`) and the closed 8-item reason
  vocabulary are unchanged.

### Changed
- **Engine floors**: `sieve-lens` raised to `>=0.20.2` (the first
  release carrying all 13 refusal codes Tray's classification maps to
  detail labels, including `unsupported_namespace`); the full suite is
  measured green on both 0.20.2 and 0.21.1. `sieve-referee` stays at
  `>=1.3.0` (suite measured green on 1.3.0 and 1.5.0). `sieve-scope`
  stays at `>=1.3.0` (the only published release).
- **Referee 1.5.0 follow-up**: the quantifier audit lane surfaces the 7
  certainty-marker vocabulary items referee 1.5.0 added (必然的に /
  不可避的に / 自ずと / おのずと / 疑いようがない / 疑いようもない /
  言うまでもなく) in the audit tab, both report renderings and history
  without dropping rows. Vocab names are engine strings displayed as-is
  (measured: Tray keeps no i18n indirection for them).
- **Crowd history allowlist unchanged**: Crowd 0.8.2 adds no item the
  crowd screen reads (the receipt JSON gains `result.missing_suppressed`
  and `settings.missing_value_policy` only), so no key was added to the
  storage allowlist; table data (header/rows) stays out of the stored
  payload and pre-existing history rows keep loading.

## [1.1.0] - 2026-11-05

### Added
- **The third observation state "unobserved"**: files Tray could not
  observe (the engine refused extraction, the source does not parse, the
  file is unreadable, too large for Tray's own read limit, behind a
  symbolic link, or the required engine/extension is unavailable) are no
  longer invisible or indistinguishable from "clean". They are reported
  with a closed vocabulary of reasons in the results table, the summary
  counts, the saved history and the HTML/Markdown reports, each with the
  note that unobserved means the observation did not establish - not
  that the file is problem-free.

### Changed
- **Crowd run history keeps only display/report fields**: the saved
  payload is now an allowlist (input/output paths, record/risk numbers,
  status/reason, receipt text) instead of the full run summary, so
  anonymized table data (header/rows) is never written to
  `history.db`. Existing records are sanitized on read, and a one-time
  idempotent migration scrubs stored payloads and vacuums the database.
- **Tray's own reads are capped and link-safe**: `.py`/`.txt`/`.md`
  reads stop at the 8 MiB limit (reported as `too_large`), symbolic
  links are neither followed nor read (`symlink_skipped`), special files
  are never opened (`unreadable`), and empty or comment-only sources are
  reported (`not_applicable`) instead of being silently dropped from the
  comparison.

Earlier history: this file starts at 1.1.0; for previous versions see
the git history.
