"""
sieve_tray_i18n.py - minimal i18n layer for the Sieve Tray GUI.

English is the default language; Japanese is selectable from Settings.
This is a deliberately simple flat-dict approach rather than Qt's
.ts/.qm translation-file workflow: the string set is small and fixed,
and avoiding a Qt Linguist build step keeps the PyInstaller packaging
pipeline (already the most fragile part of this project) unchanged.

Usage:
    from sieve_tray_i18n import tr
    tr("en", "run_scan")          -> "Run Scan"
    tr("ja", "run_scan")          -> "スキャン実行"
    tr("en", "doc_tab", n=3)      -> "Documents (3)"
"""

from typing import Dict

SUPPORTED_LANGUAGES = ["en", "ja"]
DEFAULT_LANGUAGE = "en"

LANGUAGE_NAMES = {
    "en": "English",
    "ja": "日本語",
}

STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "window_title": "Sieve Tray",
        "select_folder_placeholder": "Select a folder to scan",
        "browse_folder": "Select Folder...",
        "browse_file": "Select File...",
        "run_scan": "Run Scan",
        "settings_button": "Settings...",
        "doc_tab": "Check Documents ({n})",
        "code_tab": "Compare Code ({n})",
        "text_tab": "Compare Texts ({n})",
        "audit_tab": "Detect Universal Statements ({n})",
        "history_tab": "History ({n})",
        "doc_header_file": "File",
        "doc_header_mask": "Mask",
        "doc_header_status": "Status",
        "code_header_a": "File A",
        "code_header_b": "File B",
        "code_header_mask": "Mask",
        "text_header_a": "File A",
        "text_header_b": "File B",
        "text_header_signal": "Signal",
        "text_header_pattern": "Pattern",
        "audit_header_file": "File",
        "audit_header_sentence": "Sentence",
        "audit_header_signal": "Signal",
        "audit_header_pattern": "Pattern",
        "audit_header_backing": "Backing",
        "audit_header_scope": "Scope",
        "audit_header_certainty": "Certainty",
        "history_header_timestamp": "Time (UTC)",
        "history_header_folder": "Folder",
        "history_header_groups": "Groups",
        "history_header_docs": "Documents (flagged)",
        "history_header_code_pairs": "Compare Code",
        "history_header_text_pairs": "Text Pairs",
        "history_header_audit": "Audit",
        "filter_by_filename": "Filter by filename",
        "flagged_only": "Flagged only",
        "log_label": "Log",
        "export_html": "Export Report",
        "status_flagged": "flagged",
        "status_clean": "clean",
        # v1.1.0: the third state and its closed vocabulary (design doc §3.1).
        "status_unobserved": "unobserved",
        "unobserved_note": (
            "Unobserved reports that the observation did not establish; "
            "it does not mean the file is problem-free."
        ),
        "reason_refused": "refused",
        "reason_parse_failed": "parse failed",
        "reason_unreadable": "unreadable",
        "reason_too_large": "too large",
        "reason_symlink_skipped": "symlink skipped",
        "reason_engine_unavailable": "engine unavailable",
        "reason_not_applicable": "not applicable",
        "reason_empty_input": "empty input",
        # v1.2.0 (design doc §3.5-1): Lens returns the same null observation
        # for a missing optional extractor and for a truly unknown suffix,
        # so neither Tray nor the engine can tell them apart. The display
        # wording is therefore neutral; the classification stays
        # engine_unavailable and the closed vocabulary keeps its 8 items.
        "unobserved_format_neutral": "This format was not observed.",
        "scanning": "Scanning...",
        "summary_done": (
            "Done: {groups} groups / Documents {docs} ({flagged} flagged, "
            "{unobserved} unobserved) / "
            "Code Pairs {pairs} / Text Pairs {tpairs} / Audit {audit}"
        ),
        "summary_history": (
            "Viewing history #{run_id}: {groups} groups / Documents {docs} "
            "({flagged} flagged) / Code Pairs {pairs} / Text Pairs {tpairs} / "
            "Audit {audit}"
        ),
        "summary_error": "An error occurred",
        "error_title": "Error",
        "error_select_valid_folder": "Please select a valid folder.",
        "scan_error_title": "Scan Error",
        "history_load_error": "This history entry could not be loaded.",
        "save_complete_title": "Save Complete",
        "save_complete_message": "Saved to {path}",
        "settings_title": "Settings",
        "settings_export_dir": "Default export folder:",
        "settings_browse": "Browse...",
        "settings_retention": "History retention (0 = unlimited):",
        "settings_retention_unlimited": "Unlimited",
        "settings_language": "Language:",
        "settings_language_note": "(takes effect after restart)",
        "settings_appearance": "Appearance:",
        "appearance_system": "Match System",
        "appearance_light": "Light",
        "appearance_dark": "Dark",
        "settings_audit_vocab": "Modifier-vocab file for audit lane (empty = bundled default):",
        "settings_audit_vocab_browse": "Browse...",
        "settings_audit_vocab_dialog_title": "Select modifier-vocab file",
        "settings_browse_dialog_title": "Select export folder",
        "ok_button": "OK",
        "cancel_button": "Cancel",
        "close_button": "Close",
        "detail_axis_header": "Observation Axis",
        "detail_result_header": "Result",
        "detail_detected": "Detected",
        "detail_not_detected": "Not detected",
        "detail_section_label": "Details",
        "detail_no_extra_info": "No additional details.",
        "detail_office_section": "Office document observation",
        "office_kind_header": "Kind",
        "office_position_header": "Position",
        "office_count_header": "Count",
        "detail_scores_label": "Scores:",
        "detail_reason_label": "Reason (from the engine, Japanese only):",
        "detail_doc_title": "Document Detail: {name}",
        "detail_code_title": "Code Pair Detail: {a} / {b}",
        "detail_text_title": "Text Pair Detail: {a} / {b}",
        "detail_audit_title": "Audit Sentence Detail: {file}",
        "detail_certainty_section": "Certainty Markers",
        "detail_certainty_none": "No certainty markers in this sentence.",
        "detail_certainty_vocab_label": "Modifier-vocab sha256: {sha}",
        "detail_certainty_count_label": "Modifier-vocab count: {n}",
        "detail_certainty_flagged_label": "Certainty-flagged sentences in this scan: {n}",
        "choose_folder_dialog_title": "Select a folder to scan",
        "save_report_dialog_title": "Save Report",
        # v0.9.0: file selection + report format + history clear
        "choose_files_button": "Select Files...",
        "choose_files_dialog_title": "Select files to scan",
        "supported_files_filter": "Supported files ({pattern})",
        "all_files_filter": "All Files (*)",
        "save_report_filter": "HTML Files (*.html);;Markdown Files (*.md)",
        "history_clear": "Clear History",
        "sanitize_history_clear": "Clear History",
        "confirm_clear_title": "Clear history?",
        "confirm_clear_history": "Delete all scan history rows? This cannot be undone.",
        "confirm_clear_sanitizations": "Delete all masking history rows? This cannot be undone.",
        "help_menu": "Help",
        "about_action": "About Sieve Tray",
        "about_title": "About Sieve Tray",
        "about_tagline": "A general-purpose observation tool for the Sieve series - it observes, sanitizes, compares the submissions, and exports the records and the reports.",
        "about_version": "Version {version}",
        "about_engines_label": "Powered by:",
        "sanitize_config_title": "Select Redact rules file",
        "sanitize_running": "Masking...",
        "sanitize_done_title": "Masking complete",
        "sanitize_done_label": (
            "Masked {ok} of {n} files.\n"
            "Masked items: {masked}\n"
            "Byte integrity: {integrity}"),
        "sanitize_integrity_ok": "verified",
        "sanitize_integrity_fail": "FAILED ({k} files)",
        "sanitize_failed_files": "\nFailed files:\n{files}",
        "sanitize_no_files": "No .txt/.md files to mask.",
        "sanitize_skipped": "Sieve Redact is not available; nothing was masked.",
        "sanitize_history_title": "Masking History",
        "sanitize_history_tab": "Masking History ({n})",
        "sanitize_history_header_config": "Config",
        "sanitize_history_header_output": "Output",
        "sanitize_history_header_files": "Files (ok)",
        "sanitize_history_header_masked": "Masked",
        "sanitize_history_header_integrity": "Integrity fail",
        "image_editor_title": "Image Region Editor",
        "image_mode_label": "Mode",
        "image_arg_label": "Argument",
        "image_delete_button": "Delete Selected",
        "image_save_config_button": "Save Config...",
        "image_preview_button": "Preview",
        "image_integrity_measured": "pixel integrity verified",
        "image_byte_not_applicable": "byte integrity not applicable (PNG re-encode)",
        "image_preview_failed": "preview failed (rc {rc})",
        "image_invalid_arg": "invalid region",
        "sanitize_image_failed": "image masking failed (rc {rc})",
        "sanitize_config_error": "Config error (nothing was masked): {err}",
        "sanitize_excluded_files": "\nExcluded files (not eligible for this config):\n{files}",
        # 2.9.0 (the masking page): the two masking operations leave the
        # scan row and gain their own page; the screen word is Masking
        # on both languages.
        "mask_tab": "Masking",
        "mask_tip": "Masks folder files and parts of PNG images before "
                    "you hand them over.",
        "mask_page_description": "Mask folder files and parts of PNG "
                                 "images before you pass them on.",
        "mask_open_history": "Open the masking history",
        "mask_folder_label": "Folder to mask",
        "mask_folder_browse": "Choose Folder...",
        "mask_rules_label": "Rules file (Redact)",
        "mask_rules_browse": "Choose Rules...",
        "mask_run_folder_button": "Run",
        "mask_running": "Masking...",
        "mask_image_button": "Mask Image...",
        "mask_image_dialog_title": "Choose the PNG image",
        # 2.33.0 (the whole-folder run): the engine processes the folder
        # in one call and one receipt summarizes every file; the words
        # follow the receipt's own keys.
        "mask_folder_wide_label": "Mask a whole folder in one run (the "
                                  "same value gets the same symbol in "
                                  "every file). The output is a new "
                                  "folder.",
        "mask_folder_wide_folder_label": "Folder (one-run masking)",
        "mask_folder_wide_run_button": "Run whole folder",
        "mask_folder_wide_failed": "whole-folder masking failed (rc {rc})",
        "mask_folder_total_files": "Files processed",
        "mask_folder_total_redactions": "Masked items",
        "mask_folder_total_skipped_files": "Files not processed",
        "mask_folder_total_skipped_hidden_dirs": "Hidden folders not "
                                                 "processed",
        "mask_folder_total_name_matches": "Matches found in file names",
        "mask_folder_name_matches_note": "Some file names contain words "
                                         "that match the rules. The file "
                                         "names stay as they are.",
        "mask_folder_symbol_header": "Symbol",
        "mask_folder_occurrences_header": "Occurrences",
        "mask_folder_files_header": "Files",
        "mask_folder_index_header": "No.",
        "mask_folder_redactions_header": "Masked items",
        "mask_folder_integrity_header": "Integrity check",
        "mask_folder_integrity_fail": "FAILED",
        # 2.37.0 (the Word document masking): one .docx or a folder of
        # them, the same rules file as the other lanes; the two keep
        # choices ride the engine's own flags and stay off by default.
        # The receipt item rows follow the receipt's docx block's own
        # words; the part words (body, footnotes, ...) are the engine's
        # own and show as they are.
        "mask_docx_label": "Mask a Word document (.docx) through the "
                           "same rules file. Choose one file or a "
                           "folder: a file writes a new .docx into the "
                           "export folder (an output of the same name "
                           "is replaced), a folder runs the "
                           "whole-folder masking.",
        "mask_docx_input_label": "Word document (.docx) or folder",
        "mask_docx_file_browse": "Choose a .docx...",
        "mask_keep_properties": "Keep the document properties",
        "mask_keep_properties_tooltip": "When on, the output keeps the "
                                        "document properties (the author "
                                        "and the last modifier among "
                                        "them). Off - the default - "
                                        "empties them.",
        "mask_keep_comments": "Keep the comments",
        "mask_keep_comments_tooltip": "When on, the comments stay and "
                                      "their text is masked through the "
                                      "same rules. Off - the default - "
                                      "removes them.",
        "mask_docx_run_button": "Run the Word document",
        "mask_docx_failed": "Word document masking failed (rc {rc})",
        "mask_docx_item_header": "Item",
        "mask_docx_value_header": "Value",
        "mask_docx_item_removed_comments": "Comments removed",
        "mask_docx_item_removed_revisions": "Revisions accepted",
        "mask_docx_item_emptied_properties": "Properties emptied",
        "mask_docx_item_unprocessed_parts": "Parts not processed",
        "mask_docx_item_integrity": "docx integrity",
        "mask_docx_integrity_ok": "verified",
        "mask_docx_integrity_bad": "NOT verified",
        "mask_docx_item_residue": "Pattern residue in the output",
        "crowd_tab": "Anonymize Tables",
        "crowd_file_select": "Select data file",
        "crowd_file_filter": "Table Files ({pattern});;All Files (*)",
        # 2.37.0 (the external-table matching): the words follow the
        # engine's own findings keys and its report lines.
        "crowd_match_title": "Matching against an external table",
        "crowd_match_public_label": "Published table",
        "crowd_match_external_label": "External table",
        "crowd_match_on_hint": "One match column per line: COLUMN, or "
                               "PUBLIC=EXTERNAL when the names differ.",
        # 2.57.0: the matching status while a run is in flight (the
        # label rode a key the table did not carry)
        "crowd_running": "Running...",
        "crowd_match_run": "Run the matching",
        "crowd_match_item_header": "Item",
        "crowd_match_value_header": "Value",
        "crowd_match_public_rows": "Public table rows",
        "crowd_match_external_rows": "External table rows",
        "crowd_match_on": "Matched columns",
        "crowd_match_zero": "Rows matching 0 external rows",
        "crowd_match_one": "Rows matching exactly 1 external row",
        "crowd_match_two": "Rows matching 2 or more external rows",
        "crowd_match_share": "Single-match share (per mille)",
        "crowd_match_loo": "Single-match rows without one column",
        "crowd_notes_label": "Engine notices",
        "crowd_refusal_not_regular_file": "Not a regular file",
        "crowd_refusal_file_too_large": "File too large",
        "crowd_refusal_too_many_entries": "Too many entries in the archive",
        "crowd_refusal_part_too_large": "A part of the file is too large",
        "crowd_refusal_total_too_large": "The expanded contents are too large",
        "crowd_refusal_too_many_elements": "Too many XML elements",
        "crowd_refusal_doctype_not_allowed": "DOCTYPE declarations are not allowed",
        "crowd_refusal_unsupported_encoding": "Unsupported character encoding",
        "crowd_refusal_duplicate_part": "Duplicate part in the archive",
        "crowd_refusal_encrypted": "Encrypted content is not supported",
        "crowd_refusal_malformed_xml": "The file is not well-formed XML",
        "crowd_refusal_main_part_missing": "The workbook definition is missing",
        "crowd_refusal_unsupported_namespace": "Unsupported spreadsheet namespace (e.g. Strict OOXML)",
        "crowd_refusal_unsupported_format": "Unsupported file format",
        "crowd_inspect_button": "Inspect Table",
        "crowd_inspect_column_name": "Column",
        "crowd_inspect_distinct": "Distinct",
        "crowd_inspect_empty": "Empty",
        "crowd_inspect_unique_ratio": "Unique Ratio",
        "crowd_inspect_shape": "Shape",
        "crowd_inspect_hint": "Suggested Role",
        "crowd_config_label": "Config (JSON)",
        "crowd_config_save": "Save Config",
        "crowd_config_load": "Load Config",
        "crowd_config_json_error": "Invalid JSON",
        "crowd_dry_run_button": "Dry Run",
        "crowd_dry_run_before": "Before",
        "crowd_dry_run_after": "After",
        "crowd_dry_run_alone": "Alone rows",
        "crowd_keygen_button": "Generate Key",
        "crowd_key_file": "Key file",
        "crowd_output_label": "Output",
        "crowd_output_default": "default: <name>_anonymized.<ext>",
        "crowd_output_browse": "Browse...",
        "crowd_run_button": "Run",
        # v1.4.0: the table observation (scan) and the input notes
        "crowd_scan_button": "Observe table (scan)",
        "crowd_scan_save_button": "Save scan HTML as...",
        "input_notes_heading": "About the input",
        "crowd_result_status": "Status",
        "crowd_result_records_in": "Records In",
        "crowd_result_records_out": "Records Out",
        "crowd_result_suppressed": "Suppressed",
        "crowd_result_k_achieved": "k Achieved",
        "crowd_result_receipt": "Receipt",
        "crowd_result_premise": "Protection holds only against an outsider who knows the columns you declared as qi.",
        "crowd_result_refused": "Refused (no output file written)",
        "crowd_result_refused_reason": "Reason",
        "crowd_confirm_identifier_title": "Possible identifiers",
        "crowd_confirm_identifier_message": "These columns look like identifiers. Continue anyway?",
        "crowd_history_title": "Crowd History",
        # 2.33.0 (the final check): the engine's verify on a table
        # before it travels; the engine's status words show verbatim.
        "crowd_verify_title": "Final check",
        "crowd_verify_target_label": "Table to check",
        "crowd_verify_browse": "Choose Table...",
        "crowd_verify_kl_hint": "Empty keeps the configured value",
        "crowd_verify_button": "Run final check",
        "crowd_verify_status": "Verdict",
        "crowd_verify_records": "Records",
        "crowd_verify_classes": "Equivalence classes",
        "crowd_verify_smallest_class": "Smallest equivalence class",
        "crowd_verify_unique_rows": "Unique rows",
        "crowd_verify_below_k": "Rows below k / classes below k",
        "crowd_verify_identifiers": "Identifier columns present",
        "crowd_verify_identifiers_none": "none",
        "crowd_verify_diversity": "Diversity of {col}: min distinct {md}, "
                                  "classes below l {bl}",
        "crowd_history_header_timestamp": "Time",
        "crowd_history_header_input": "Input",
        "crowd_history_header_output": "Output",
        "crowd_history_header_records": "Records",
        "crowd_history_header_k": "k",
        "crowd_history_header_suppressed": "Suppressed",
        "crowd_history_header_status": "Status",
        "crowd_history_header_reason": "Reason",
        "crowd_confirm_key_replace": "The key file exists. Replace it?",
        "crowd_confirm_output_replace": "The output file exists. Replace it?",
        "crowd_error_output_is_input": "The output must not be the input file.",
        "crowd_filter_json": "JSON Files (*.json);;All Files (*)",
        "crowd_filter_text": "Text Files (*.txt);;All Files (*)",
        "about_license": "MIT License \u00a9 2026 Kai IWASAKI",
        # v2.0.0 (M1 Gate): the Gate tab wording (§3.6).  The texts
        # describe the actual behavior: sequential per-occurrence
        # labels ([REDACTED]1, [REDACTED]2, ...) - the "same value,
        # same symbol" replacement is NOT in Redact 0.11.0 (§7).
        "window_menu": "Window",
        "window_reset_action": "Reset Window Size",
        # v2.1.0 (addendum §3.2): the screen speaks the operation; the
        # product name stays in the README / About / the CLI.
        "gate_tab": "Export for Sharing",
        "gate_input_label": "Input folder",
        "gate_output_label": "Output folder",
        "gate_run_button": "Export for sharing",
        "gate_verify_button": "Verify export record",
        "gate_selfcheck_button": "Self-check with samples",
        "gate_open_report_button": "Open review report (local only)",
        "gate_open_handoff_button": "Open sharing folder",
        "gate_receipt_label": "Sharing record",
        "gate_redact_label": "Masks email addresses, phone numbers and postal codes (numbered in order of appearance)",
        "gate_no_paths": "Do not record file paths (use sequence numbers)",
        "gate_no_input_hashes": "Do not record input file fingerprints",
        "gate_no_redact": "Do not mask",
        "gate_done": "Gate finished. Items {items}, produced {produced}, not produced {not_produced}.",
        "gate_summary_placeholder": "The results appear here.\n1. Choose the submissions folder and the output folder.\n2. Press the run button (the self-check exercises the bundled sample pack).\nThe run log, the receipt note, and the verification messages go to the log below.",
        "gate_verify_done": "Verification: {overall} (scope {scope}).",
        "gate_selfcheck_done": "Self-check: {matching} / {expected} items matched the expected observations.",
        "gate_selfcheck_unavailable": "Self-check needs the sample pack, which is not part of this installation ({detail}). Run the self-check from the repository tree.",
        # v2.1.0 (addendum §3.3): the tooltips say what happens and
        # where it goes (the four must-have points are carried verbatim).
        "gate_input_tooltip": "Takes the files from this input folder, extracts only the visible text and writes the masked copies to the output folder. The original files are not changed.",
        "gate_output_tooltip": "The export destination. It receives the sharing folder for other people and services, and the local folder for your own review.",
        "gate_run_tooltip": "Extracts only the visible text from the input folder's files, masks it as configured, and writes it out to the sharing folder inside the output folder. The original files are not changed.",
        "gate_report_tooltip": "Contains excerpts of the original text. Do not hand it to other people.",
        "gate_receipt_tooltip": "The sharing record (receipt) travels in the sharing folder together with the files. Only hand over the contents of that folder.",
        "gate_verify_tooltip": "Compares the record with the files, checks whether anything changed after the export, and whether the run can be reproduced with the same settings.",
        "gate_selfcheck_tooltip": "Runs the bundled sample through the export and compares the observations the samples expect; nothing is written outside a temporary folder.",
        "gate_no_redact_tooltip": "Writes the visible text out as it is, without masking addresses or numbers.",
        "gate_no_paths_tooltip": "The record lists the file locations; with this checked the files are identified by sequence numbers instead.",
        "gate_no_input_hashes_tooltip": "The record can carry the SHA-256 value of each input, so that one can tell whether the content is the same. With this checked the fingerprints are not recorded.",
        "gate_same_value": "Same value, same symbol",
        "gate_same_value_tooltip": "Repeated values are masked with the same symbol (one serial counter shared with the per-occurrence labels).",
        # v2.1.0 (request §3.9 / addendum §3.2): the Cohort page speaks
        # the comparison, never the product name.
        "cohort_tab": "Compare Submissions",
        "cohort_input_label": "Submissions folder",
        "cohort_output_label": "Output folder",
        "cohort_base_label": "Base documents (optional, multiple)",
        "cohort_quotes_cb": "Exclude quotations",
        "cohort_bib_cb": "Exclude bibliography",
        "cohort_run_button": "Compare",
        "cohort_open_report_button": "Open comparison report (local only)",
        "cohort_open_local_button": "Open record folder",
        "cohort_verify_button": "Verify comparison record",
        "cohort_selfcheck_button": "Self-check with samples",
        "cohort_input_tooltip": "Each first-level subfolder of this folder is one submission (loose files are single submissions); the comparison reads the visible text of the documents and the source of the code files.",
        "cohort_base_tooltip": "Optional assignment or template files. Their shared passages are removed before the comparison, so a common starter does not make everyone look similar.",
        "cohort_run_tooltip": "Compares the submissions side by side and writes the comparison report to the local folder and the comparison record to the handoff folder. The original files are not changed.",
        "cohort_verify_tooltip": "Compares the record with the files, checks whether anything changed after the run, and whether the comparison can be reproduced with the same settings.",
        "cohort_quotes_tooltip": "Leaves the quoted passages out of the comparison, so a shared quotation does not flag the pair.",
        "cohort_bib_tooltip": "Leaves the bibliography (the reference list at the end) out of the comparison.",
        "cohort_report_tooltip": "Contains excerpts of the original text. Do not hand it to other people.",
        "cohort_local_tooltip": "Opens the local folder, which holds the comparison report; this folder is for your own review.",
        "cohort_selfcheck_tooltip": "Runs the bundled sample pack through the comparison and checks the observations the samples expect; nothing is written outside a temporary folder.",
        "cohort_output_tooltip": "The output folder. It receives the comparison report for your own review, and the handoff folder with the comparison record.",
        "cohort_input_placeholder": "Choose the submissions folder",
        "cohort_base_pick": "Select Files...",
        "cohort_summary_placeholder": "The results appear here.\n1. Choose the submissions folder and the output folder (add the assignment or template as the base, if any).\n2. Press Compare.\nThe similar submission pairs and their matched passages go to the local comparison report.",
        "cohort_done": "Comparison finished. Items {items}, compared {compared}, not compared {not_compared}, flagged pairs {flagged}.",
        "cohort_record_label": "Comparison record",
        "cohort_verify_done": "Verification: {overall} (scope {scope}).",
        "cohort_selfcheck_done": "Self-check: {matching} / {expected} items matched the expected observations.",
        "cohort_selfcheck_unavailable": "Self-check needs the sample pack, which is not part of this installation ({detail}). Run the self-check from the repository tree.",
        # v2.2.0 (request §3.7): the settings leave the scan row and
        # ride the menu (macOS relocates a PreferencesRole action into
        # the application menu; the window menu is the Windows/Linux
        # host the design ruling permits).
        "settings_menu_action": "Settings...",
        # v2.2.0 (request §3.7): the three new pages join after the
        # existing order; the names speak the operation, never the
        # product name.
        "manifest_tab": "Manifest & Check Code",
        "manifest_desc": "Writes the file list of a folder (path, size, SHA-256) with the whole-folder checksum, and with an optional key file a check code. The record goes to the handoff folder, the detailed list to the local folder. The original files are not changed.",
        "manifest_input_label": "Input folder",
        "manifest_output_label": "Output folder",
        "manifest_key_label": "Key file (optional)",
        "manifest_key_placeholder": "Not used (the file list works without a key)",
        "manifest_verify_page_cb": "Also write the browser check page (verify.html)",
        "manifest_run_button": "Write the file list",
        "manifest_open_handoff_button": "Open handoff folder",
        "manifest_open_local_button": "Open local folder",
        "manifest_receipt_label": "File list record",
        "manifest_summary_placeholder": "The results appear here.\n1. Choose the input folder and the output folder (the key file is optional).\n2. Press the run button.\nThe record lands at handoff/manifest-receipt.json; the detailed list lands in the local folder.",
        "manifest_done": "File list finished. Items {items}, skipped {skipped}. Whole-folder checksum {overall}.",
        "manifest_input_tooltip": "Takes the folder whose contents become the file list. The original files are not changed.",
        "manifest_output_tooltip": "The output folder. It receives the record in the handoff folder and the detailed list in the local folder.",
        "manifest_key_tooltip": "Optional. With a key file the record carries a check code that only the key holder can produce; without it the record stays a plain file list.",
        "manifest_verify_page_tooltip": "Also writes verify.html into the handoff folder, so the receiver can check the folder in a browser without installing anything.",
        "manifest_run_tooltip": "Lists the folder (path, size, SHA-256), adds the whole-folder checksum and writes the record to the handoff folder and the detailed list to the local folder. The original files are not changed.",
        "manifest_open_handoff_tooltip": "The handoff folder travels to the receiver; it holds the record and, on request, verify.html.",
        "manifest_open_local_tooltip": "The local folder is for your own review; it holds the detailed file list.",
        "manifest_log_tooltip": "The run log: the receipt path and the per-run progress lines.",
        "rename_tab": "Rename",
        "rename_desc": "Plans new names for the files of a folder with one rule (for example {seq:3}_{stem}{ext}). The default only draws up the plan; nothing changes on disk. With Apply, the renamed copies are built in the output folder and the original files stay unchanged.",
        "rename_input_label": "Input folder",
        "rename_output_label": "Output folder",
        "rename_pattern_label": "Rule",
        "rename_pattern_placeholder": "{seq:3}_{stem}{ext}",
        "rename_apply_cb": "Build the renamed copies (apply)",
        "rename_no_paths_cb": "Keep the original names out of the shared record",
        "rename_run_button": "Plan the names",
        "rename_summary_placeholder": "The results appear here.\n1. Choose the input folder and the output folder, and write the rule.\n2. Press the plan button (with Apply, the copies are built).\nThe plan lands at local/rename-plan.json; the record lands at handoff/rename-receipt.json.",
        "rename_done": "Name plan finished. Files {files}, collisions {collisions}.",
        "rename_input_tooltip": "Takes the folder whose files are renamed by the rule. The original files are not changed.",
        "rename_output_tooltip": "The output folder. It receives the plan in the local folder and the record in the handoff folder; with Apply also the renamed copies.",
        "rename_pattern_tooltip": "The rule for the new names: {seq} the running number, {stem} the old name without extension, {ext} the extension, {hash8} the first 8 characters of the SHA-256, {parent} the folder name. A width as in {seq:3} pads with zeros.",
        "rename_apply_tooltip": "Unchecked, only the plan is drawn up. Checked, the renamed copies are built in the output folder; a collision refuses the apply and nothing is created.",
        "rename_no_paths_tooltip": "The shared record then speaks in sequence numbers instead of the original names.",
        "rename_run_tooltip": "Draws up the plan (and with Apply builds the renamed copies). The plan lands at local/rename-plan.json, the record at handoff/rename-receipt.json. The original files are not changed.",
        "rename_log_tooltip": "The run log: the plan path, the receipt path and the collision report.",
        "draw_tab": "Draw",
        "draw_desc": "Deals the lines of a roster file into groups with a seed string you publish, so that anyone can reproduce the result from the seed and the roster. The groups with the names land in the local folder; the record in the handoff folder carries the roster checksum, the seed and the result checksum - never the names. Publish the seed before looking at the result.",
        "draw_roster_label": "Roster file (one item per line)",
        "draw_seed_label": "Seed (the string you publish)",
        "draw_groups_label": "Number of groups",
        "draw_size_label": "Members per group",
        "draw_output_label": "Output folder",
        "draw_run_button": "Draw",
        "draw_open_local_button": "Open local folder",
        "draw_summary_placeholder": "The results appear here.\n1. Choose the roster file and the output folder, and enter the seed.\n2. Fill in either the number of groups or the members per group (the other stays 0).\n3. Press the draw button.\nThe groups with the names land at local/draw-result.json; the record lands at handoff/draw-receipt.json.",
        "draw_done": "Draw finished. Items {items}, groups {groups}.",
        "draw_roster_tooltip": "A text file with one item per line. The lines are read in file order; the roster itself never travels in the record.",
        "draw_seed_tooltip": "The string you publish together with the roster. The same seed and the same roster always produce the same groups. Publish the seed before looking at the result.",
        "draw_groups_tooltip": "How many groups to deal. Fill this in OR the members per group, not both (the other field stays 0).",
        "draw_size_tooltip": "How many members one group holds; the last group may be short. Fill this in OR the number of groups, not both (the other field stays 0).",
        "draw_output_tooltip": "The output folder. It receives the groups with the names in the local folder and the record in the handoff folder.",
        "draw_run_tooltip": "Orders the roster lines by SHA-256(seed || NUL || item) and deals them round-robin into the groups. The result lands at local/draw-result.json, the record at handoff/draw-receipt.json.",
        "draw_open_local_tooltip": "The local folder is for your own review; it holds the groups with the names.",
        "draw_log_tooltip": "The run log: the result path, the receipt path and the refusal reasons.",

        # Canon 2.3 (request §3.7): the metadata clean page.
        "clean_tab": "Clean Metadata",
        "clean_desc": "Remove the metadata from PDF, JPEG, PNG and "
                      "Office files before sharing them. The pages, "
                      "the pictures and the documents themselves stay "
                      "unchanged.",
        "clean_input_label": "Folder or file",
        "clean_input_tooltip": "The folder (or the single file) to "
                               "clean; files and folders can also be "
                               "dropped onto the page. The original is "
                               "never modified.",
        "clean_output_label": "Output folder",
        "clean_output_tooltip": "The copies without metadata and the "
                                "record go here.",
        "clean_nopaths": "Hide file names",
        "clean_nopaths_tooltip": "The record and the copies carry no "
                                 "file names (sequence numbers "
                                 "instead).",
        "clean_run_button": "Clean",
        "clean_run_tooltip": "Remove the metadata and write the "
                             "copies.",
        "clean_open_local_button": "Open report",
        "clean_open_local_tooltip": "Open the detailed report (it "
                                    "carries the removed values).",
        "clean_summary_placeholder": "The result appears here after a "
                                     "run.",
        "clean_log_tooltip": "The run log.",
        "clean_done": "Done: {cleaned} cleaned, {refused} refused, "
                      "{not_applicable} not in scope.",

        # Canon 2.3 (request §3.7): the table comparison page.
        "table_diff_tab": "Compare Tables",
        "table_diff_desc": "Compare two CSV tables by the key columns "
                           "and see what was added, changed, removed "
                           "or duplicated.",
        "table_diff_a_label": "Table A (CSV)",
        "table_diff_a_tooltip": "The first table.",
        "table_diff_b_label": "Table B (CSV)",
        "table_diff_b_tooltip": "The second table.",
        "table_diff_key_label": "Key columns",
        "table_diff_key_placeholder": "id  (or: id,region)",
        "table_diff_key_tooltip": "The column names that identify a "
                                  "row, comma-separated.",
        "table_diff_output_label": "Output folder",
        "table_diff_output_tooltip": "The record goes into handoff/, "
                                     "the row detail into the report.",
        "table_diff_run_button": "Compare",
        "table_diff_run_tooltip": "Compare the two tables.",
        "table_diff_open_local_button": "Open report",
        "table_diff_open_local_tooltip": "Open the row-level report.",
        "table_diff_summary_placeholder": "The result appears here "
                                          "after a run.",
        "table_diff_log_tooltip": "The run log.",
        "table_diff_done": "Done: {same} same, {changed} changed, "
                           "{removed} removed, {added} added, "
                           "{duplicate_keys} duplicate keys.",

        # Canon 2.3 (request §3.7): the normalization page.
        "normalize_tab": "Normalize",
        "normalize_desc": "Turn text, JSON and CSV files into UTF-8 "
                          "with even line endings. The character code "
                          "is never guessed: a file that is not UTF-8 "
                          "is refused unless you name its code.",
        "normalize_input_label": "Folder or file",
        "normalize_input_tooltip": "The text files (a folder or a "
                                   "single file) to normalize.",
        "normalize_output_label": "Output folder",
        "normalize_output_tooltip": "The copies and the record go "
                                    "here.",
        "normalize_encoding_label": "Character code",
        "normalize_encoding_placeholder": "(empty: BOM or UTF-8 only)",
        "normalize_encoding_tooltip": "The character code to read with "
                                      "(for example cp932). Leave it "
                                      "empty to read only a BOM or "
                                      "valid UTF-8; anything else is "
                                      "refused, never guessed.",
        "normalize_newline_label": "Line endings",
        "normalize_newline_tooltip": "The line endings of the copies "
                                     "(LF, or CRLF for Windows).",
        "normalize_nfc": "Compose characters (NFC)",
        "normalize_nfc_tooltip": "Apply the Unicode NFC composition to "
                                 "the copies.",
        "normalize_check": "Observe only",
        "normalize_check_tooltip": "Write the record only - no copies "
                                   "are made.",
        "normalize_run_button": "Normalize",
        "normalize_run_tooltip": "Write the normalized copies.",
        "normalize_open_output_button": "Open output",
        "normalize_open_output_tooltip": "Open the output folder.",
        "normalize_summary_placeholder": "The result appears here "
                                         "after a run.",
        "normalize_log_tooltip": "The run log.",
        "normalize_done": "Done: {produced} written, {refused} "
                          "refused, {observed} observed.",
        # -----------------------------------------------------------
        # 2.5.0 (the 迷わない画面 request): the はじめに page, the five
        # sidebar headings, the one-sentence tooltips and the new
        # display names (the VALUES only - the keys never move, §3.5).
        # -----------------------------------------------------------
        "start_tab": "Start",
        "start_tip": "Choose what to do, or drop a file to see which "
                     "pages can use it.",
        "start_intro": "Pick what you want to do, or drop a file here.",
        "start_card_before_ai": "Check before sharing with AI",
        "start_card_compare": "Compare or inspect files",
        "start_card_tidy": "Tidy files",
        "start_card_records": "Keep and verify records",
        # 2.8.0: the notes card carries the editor page and the browse
        # page (the editor joins the notes group ahead of the browse
        # page); the title is a want, not an internal word.
        "start_card_notes": "I want to write or browse notes",
        "start_drop_all_label": "Pages that accept everything you dropped",
        "start_drop_some_label": "Pages that accept only some of it",
        "start_drop_none": "No page accepts this kind of file.",
        "start_drop_hint": "You will choose the folder that contains the "
                           "files on the page itself.",
        "grp_before_ai_tab": "Before Sharing with AI",
        "grp_before_ai_tip": "Pages that check and tidy a file before it "
                             "goes to an AI.",
        "grp_compare_tab": "Compare & Inspect",
        "grp_compare_tip": "Pages that compare files or inspect how they "
                           "are written.",
        "grp_tidy_tab": "Tidy Files",
        "grp_tidy_tip": "Pages that tidy file names, bundled metadata and "
                        "encodings.",
        "grp_records_tab": "Records & Verification",
        "grp_records_tip": "Pages that produce file lists, check codes and "
                           "verifiable draws.",
        "grp_history_tab": "View History",
        "grp_history_tip": "Pages that review the records of past runs.",
        # 2.53.0 (the Session & Memory page): the seventh group and its
        # page.  The engine's words (review, category, drift, status,
        # error) are named at run time through the memory_* keys below -
        # the completeness test reads the engine's own vocabularies and
        # fails on a missing name, an empty name or a name that is the
        # word itself.
        "grp_memory_tab": "AI Memory",
        "grp_memory_tip": "Pages that look at the memory the AI clients "
                          "leave behind.",
        "memory_tab": "Session & Memory",
        "memory_tip": "Looks over, confirms and hands on the decisions "
                      "the AI clients recorded.",
        "memory_desc": "Reads the memory the AI clients wrote through "
                       "MCP and works on it as the person: look over the "
                       "decisions, confirm them, hand a session on, audit "
                       "the notes, back the file up.",
        "memory_db_missing_title": "The memory file is not here yet.",
        "memory_db_missing_body": "Nothing is created by opening this "
                                  "page. The AI clients write the memory "
                                  "first, through MCP with --memory-db; "
                                  "once the file exists, this page shows "
                                  "the decisions, the checkpoints, the "
                                  "handoff text, the drift audit and the "
                                  "backup.",
        "memory_db_missing_place": "The place this page looks at: {path}",
        "memory_list_tab": "List",
        "memory_entity_all": "All projects",
        "memory_review_all": "All review states",
        "memory_category_all": "All categories",
        "memory_search_placeholder": "Search in summary and reason",
        "memory_superseded_cb": "Show superseded too",
        "memory_refresh": "Refresh",
        "memory_decisions_caption": "Decisions ({n} per page)",
        "memory_col_id": "id",
        "memory_col_entity": "Project",
        "memory_col_category": "Category",
        "memory_col_summary": "Summary",
        "memory_col_review": "Review",
        "memory_col_drift": "Drift",
        "memory_col_source": "Written by",
        "memory_page_prev": "Previous",
        "memory_page_next": "Next",
        "memory_page_status": "{shown} of {total}",
        "memory_confirm_selected": "Confirm",
        "memory_confirm_all": "Confirm all proposed in this filter",
        "memory_delete_selected": "Delete",
        "memory_confirm_dialog_title": "Confirm the decisions",
        "memory_confirm_dialog_text": "Set the selected {n} decisions "
                                      "to confirmed?",
        "memory_confirm_all_dialog_title": "Confirm all proposed",
        "memory_confirm_all_dialog_text": "Set every proposed decision "
                                          "of {entity} to confirmed?",
        "memory_delete_dialog_title": "Delete the decisions",
        "memory_delete_dialog_text": "Delete the selected {n} decisions? "
                                     "The checkpoints keep, the links "
                                     "go.",
        "memory_checkpoint_confirm": "Confirm",
        "memory_checkpoint_close": "Close",
        "memory_checkpoint_open": "Open",
        "memory_checkpoint_delete": "Delete",
        "memory_checkpoints_caption": "Checkpoints",
        "memory_cp_col_id": "id",
        "memory_cp_col_entity": "Project",
        "memory_cp_col_label": "Session",
        "memory_cp_col_status": "Status",
        "memory_cp_col_review": "Review",
        "memory_cp_col_state": "Reached",
        "memory_cp_col_next": "Next",
        "memory_detail_title": "Decision #{id}",
        "memory_detail_id": "id",
        "memory_detail_supersedes": "Supersedes",
        "memory_detail_superseded_by": "Superseded by",
        "memory_detail_reason": "Reason",
        "memory_detail_chain": "Supersession chain",
        "memory_detail_checkpoints": "Included checkpoints",
        "memory_detail_note": "Linked note",
        "memory_detail_drift": "Drift",
        "memory_detail_source": "Written by",
        "memory_detail_created": "Recorded at",
        "memory_detail_review": "Review",
        "memory_detail_entity": "Project",
        "memory_detail_category": "Category",
        "memory_detail_summary": "Summary",
        "memory_detail_close": "Close",
        "memory_handoff_tab": "Handoff",
        "memory_handoff_desc": "Shapes the open checkpoint and its "
                               "decisions into the paste-ready text the "
                               "engine writes, for the next session.",
        "memory_handoff_entity": "Project",
        "memory_handoff_session": "Session label (optional)",
        "memory_handoff_session_latest": "(the newest open)",
        "memory_handoff_show": "Show",
        "memory_handoff_copy": "Copy",
        "memory_handoff_save": "Save",
        "memory_handoff_save_tip": "Saves as a new .md; an existing "
                                   "file is never overwritten.",
        "memory_handoff_empty": "No open checkpoint for this project.",
        "memory_handoff_copied": "Copied to the clipboard.",
        "memory_handoff_saved": "Saved to {path}.",
        "memory_handoff_exists": "That file already exists; nothing was "
                                 "written.",
        "memory_handoff_save_title": "Where the handoff text goes",
        "memory_audit_tab": "Drift audit",
        "memory_audit_desc": "Compares the notes the records point at "
                             "with the folder you pick, through the "
                             "engine's own audit.",
        "memory_audit_root": "Notes folder",
        "memory_audit_pick": "Pick...",
        "memory_audit_run": "Audit",
        "memory_audit_counts_caption": "The five states",
        "memory_audit_col_state": "State",
        "memory_audit_col_count": "Count",
        "memory_audit_records_caption": "The records other than unlinked",
        "memory_audit_col_kind": "Kind",
        "memory_audit_col_id": "id",
        "memory_audit_col_entity": "Project",
        "memory_audit_col_drift": "Drift",
        "memory_admin_tab": "Manage",
        "memory_admin_db": "Memory file",
        "memory_admin_db_pick": "Pick...",
        "memory_admin_db_note": "Empty = the engine's own default "
                                "(~/.sieve-tray/memory.db). The pick is "
                                "remembered.",
        "memory_admin_refresh": "Refresh",
        "memory_stats_title": "Counts",
        "memory_stats_col_word": "What",
        "memory_stats_col_count": "Count",
        "memory_stats_decisions_total": "Decisions (total)",
        "memory_stats_checkpoints_total": "Checkpoints (total)",
        "memory_stats_entities": "Projects",
        "memory_check_title": "Check",
        "memory_check_run": "Check",
        "memory_check_col_integrity": "Integrity",
        "memory_check_col_version": "Schema",
        "memory_check_col_decisions": "Decisions",
        "memory_check_col_checkpoints": "Checkpoints",
        "memory_backup_run": "Back up",
        "memory_backup_tip": "Copies the file into one new file you "
                             "pick; the source is only read.",
        "memory_backup_done": "Backed up (integrity {integrity}; "
                              "decisions {d}, checkpoints {c}).",
        "memory_backup_title": "Where the backup goes",
        "memory_export_run": "Export Markdown",
        "memory_export_proposed_cb": "Include proposed",
        "memory_export_tip": "Writes into one new folder you pick; a "
                             "folder with content is refused.",
        "memory_export_done": "Exported {d} decisions and {c} "
                              "checkpoints into {n} files.",
        "memory_export_title": "Where the Markdown goes",
        "memory_done_confirm": "Confirmed {n} decisions.",
        "memory_done_confirm_all": "Confirmed every proposed decision of "
                                   "{entity}.",
        "memory_done_delete": "Deleted {n} decisions.",
        "memory_done_cp_confirm": "Confirmed checkpoint #{id}.",
        "memory_done_cp_status": "Checkpoint #{id} is now {status}.",
        "memory_done_cp_delete": "Deleted checkpoint #{id}.",
        # 2.54.0: the doctor's five finding kinds (the keys spell the
        # engine's DOCTOR_KINDS, the completeness test walks them),
        # the handoff's history count, and the manage tab's own
        # operations with their dialogs and answers
        "memory_doctor_proposed_backlog": "Proposed records are piling "
                                          "up",
        "memory_doctor_open_checkpoints": "Too many open checkpoints",
        "memory_doctor_duplicate_decision": "Decisions carry the same "
                                            "text",
        "memory_doctor_note_modified": "A linked note has changed",
        "memory_doctor_note_missing": "A linked note is not there",
        "memory_handoff_history": "History",
        "memory_handoff_history_tip": "How many past sessions the "
                                      "engine folds into the text "
                                      "(0-10).",
        "memory_doctor_title": "Diagnosis",
        "memory_doctor_run": "Diagnose",
        "memory_doctor_caption": "What the diagnosis found",
        "memory_doctor_col_kind": "Finding",
        "memory_doctor_col_entity": "Project",
        "memory_doctor_col_detail": "Count / id",
        "memory_doctor_done": "Nothing was found; the memory reads "
                              "healthy.",
        "memory_dump_run": "Export all records",
        "memory_dump_tip": "Writes one new JSON dump file you pick; an "
                           "existing file is never overwritten.",
        "memory_dump_title": "Where the dump goes",
        "memory_dump_done": "Dumped {d} decisions and {c} checkpoints "
                            "into {path}.",
        "memory_import_run": "Import dump...",
        "memory_import_title": "Which dump to import",
        "memory_import_keep_review_cb": "Keep the review states",
        "memory_import_keep_review_tip": "Imports the records that came "
                                         "from elsewhere as already "
                                         "reviewed.",
        "memory_import_dialog_title": "Import the dump",
        "memory_import_dialog_text": "This takes every record of the "
                                     "dump into this memory file.",
        "memory_import_done": "Added {ad} decisions and {ac} "
                              "checkpoints ({sd} decisions and {sc} "
                              "checkpoints skipped; {r} masks "
                              "applied).",
        "memory_rename_run": "Rename project",
        "memory_rename_old": "From",
        "memory_rename_new": "To",
        "memory_rename_done": "Renamed {old} to {new} ({d} decisions, "
                              "{c} checkpoints).",
        "memory_forget_run": "Delete project",
        "memory_forget_dialog_title": "Delete the project",
        "memory_forget_dialog_text": "This removes every record of "
                                     "{entity}. Type the project's "
                                     "name to confirm.",
        "memory_forget_done": "Deleted {entity} ({d} decisions, {c} "
                              "checkpoints).",
        "memory_prune_date": "Before",
        "memory_prune_date_placeholder": "YYYY-MM-DD",
        "memory_prune_run": "Dry run",
        "memory_prune_apply": "Prune",
        "memory_prune_caption": "What the dry run would remove",
        "memory_prune_col_kind": "Kind",
        "memory_prune_col_count": "Count",
        "memory_prune_col_ids": "ids",
        "memory_prune_kind_decisions": "Replaced decisions",
        "memory_prune_kind_checkpoints": "Closed checkpoints",
        "memory_prune_dialog_title": "Prune the old records",
        "memory_prune_dialog_text": "This removes the {d} decisions "
                                    "and the {c} checkpoints the dry "
                                    "run found.",
        "memory_prune_done": "Pruned {d} decisions and {c} "
                             "checkpoints.",
        "memory_prune_trial_empty": "The dry run found nothing to "
                                    "remove.",
        # 2.57.0: the note-drift repairs (the auto rebind and the
        # edited-note acceptance; the dry run's answer first, the
        # dialog's Yes then applies, the root riding the settings)
        "memory_relink_run": "Dry run",
        "memory_relink_apply": "Rebind",
        "memory_relink_caption": "What the dry run would rebind",
        "memory_relink_moves_caption": "The links with one candidate",
        "memory_relink_unmatched_caption": "The links without one "
                                           "candidate",
        "memory_relink_col_from": "From",
        "memory_relink_col_to": "To",
        "memory_relink_col_path": "Path",
        "memory_relink_col_candidates": "Candidates",
        "memory_relink_col_decisions": "Decisions",
        "memory_relink_col_checkpoints": "Checkpoints",
        "memory_relink_after_caption": "The five states after the "
                                       "repair",
        "memory_relink_empty": "The dry run found nothing to rebind.",
        "memory_relink_dialog_title": "Rebind the moved notes",
        "memory_relink_dialog_text": "This applies the {n} rebinds "
                                     "the dry run found.",
        "memory_relink_done": "Rebound {n} links.",
        "memory_refresh_note": "Note path",
        "memory_refresh_note_placeholder": "b.md",
        "memory_refresh_run": "Dry run",
        "memory_refresh_apply": "Accept",
        "memory_refresh_caption": "What the dry run would accept",
        "memory_refresh_col_note": "Note",
        "memory_refresh_col_decisions": "Decisions",
        "memory_refresh_col_checkpoints": "Checkpoints",
        "memory_refresh_after_caption": "The five states after the "
                                        "acceptance",
        "memory_refresh_empty": "The note carries no edited record.",
        "memory_refresh_dialog_title": "Accept the edited note",
        "memory_refresh_dialog_text": "This takes the note {n}'s "
                                      "present content as the basis "
                                      "of {d} decisions and {c} "
                                      "checkpoints.",
        "memory_refresh_done": "Accepted the note {n}.",
        # 2.55.0: the diagram tab - the engine's own text, byte for
        # byte, the draw through the figures' own preview part, and
        # the copy and the save the handoff tab rides
        "memory_diagram_tab": "Diagram",
        "memory_diagram_desc": "One project's records as Mermaid text "
                               "- the engine's own answer, byte for "
                               "byte. The draw renders it the way the "
                               "note figures render. This reads the "
                               "memory and writes nothing.",
        "memory_diagram_entity": "Project",
        "memory_diagram_kind": "Kind",
        "memory_diagram_kind_flow": "Flow diagram",
        "memory_diagram_kind_timeline": "Timeline",
        "memory_diagram_confirmed": "Confirmed only",
        "memory_diagram_limit": "Record cap",
        "memory_diagram_limit_tip": "The newest records each side "
                                    "takes (1 to 100; the engine's "
                                    "default is 40).",
        "memory_diagram_show": "Diagram text",
        "memory_diagram_draw": "Draw it",
        "memory_diagram_copy": "Copy",
        "memory_diagram_decisions": "Decisions",
        "memory_diagram_checkpoints": "Checkpoints",
        "memory_diagram_edges": "Edges",
        "memory_diagram_dates": "Dates",
        "memory_diagram_truncated": "The record cap cut records; the "
                                    "newest ride the diagram.",
        "memory_diagram_pick_project": "Pick a project first.",
        "memory_diagram_copied": "The diagram text is on the "
                                 "clipboard.",
        "memory_diagram_save": "Save...",
        "memory_diagram_save_tip": "Writes one new .md file wrapped in "
                                   "the mermaid fence; an existing "
                                   "file is never overwritten.",
        "memory_diagram_save_title": "Where the diagram text goes",
        "memory_diagram_exists": "That file exists; nothing was "
                                 "overwritten.",
        "memory_diagram_saved": "Saved into {path}.",
        # 2.56.0: the overview and the changes tabs (the engine's own
        # values and the engine's own markdown, byte for byte)
        "memory_overview_tab": "Overview",
        "memory_overview_desc": "One line per project: the decision "
                                "counts, the open checkpoint and where "
                                "that session stands. Picking a row "
                                "narrowed the list and the handoff to "
                                "that project.",
        "memory_overview_refresh": "Refresh",
        "memory_overview_col_entity": "Project",
        "memory_overview_col_decisions": "Decisions",
        "memory_overview_col_proposed": "Proposed",
        "memory_overview_col_open": "Open checkpoints",
        "memory_overview_col_label": "Latest checkpoint",
        "memory_overview_col_next": "Next",
        "memory_overview_truncated": "The project cap cut projects; the "
                                     "table shows the first {n}.",
        "memory_overview_none": "The memory carries no project yet.",
        "memory_overview_handed": "The list and the handoff now follow "
                                  "{entity}.",
        "memory_changes_tab": "Changes",
        "memory_changes_desc": "What moved since a date or a checkpoint: "
                               "the engine's own markdown, byte for "
                               "byte. This reads the memory and writes "
                               "nothing.",
        "memory_changes_entity": "Project",
        "memory_changes_entity_all": "All",
        "memory_changes_since": "Since",
        "memory_changes_since_date": "Date",
        "memory_changes_since_checkpoint": "Checkpoint",
        "memory_changes_limit": "Count cap",
        "memory_changes_limit_tip": "The changes the answer carries "
                                    "(1 to 200; the engine's default is "
                                    "100).",
        "memory_changes_show": "Show changes",
        "memory_changes_copy": "Copy",
        "memory_changes_copied": "The changes text is on the clipboard.",
        "memory_changes_save": "Save...",
        "memory_changes_save_tip": "Writes one new .md file; an existing "
                                   "file is never overwritten.",
        "memory_changes_save_title": "Where the changes text goes",
        "memory_changes_exists": "That file exists; nothing was "
                                 "overwritten.",
        "memory_changes_saved": "Saved into {path}.",
        "memory_changes_pick": "Pick a date or a checkpoint first.",
        "memory_changes_decisions": "Decisions",
        "memory_changes_checkpoints": "Checkpoints",
        "memory_changes_truncated": "The count cap cut changes; the "
                                    "newest ride the answer.",
        "memory_handoff_budget": "Text cap",
        "memory_handoff_budget_tip": "The text length the engine keeps "
                                     "(100 to 20000; empty = no cap).",
        "memory_handoff_budget_too_long": "The engine's required parts "
                                          "do not fit the cap; raise "
                                          "it or clear it.",
        # 2.53.0: the engine's own words, named at run time (the keys
        # spell the word; the values name it in this language).  The
        # completeness test walks the engine's ERROR_WORDS,
        # REVIEW_STATES, DECISION_CATEGORIES, DRIFT_STATES and
        # CHECKPOINT_STATUSES and fails on a missing or empty name or
        # on a name that is the word itself.
        "memory_error_invalid_category": "The category is not one of "
                                         "the engine's five words.",
        "memory_error_invalid_review": "The review state is not one of "
                                       "the engine's two words.",
        "memory_error_invalid_status": "The checkpoint status is not "
                                       "open or closed.",
        "memory_error_invalid_entity": "The project name does not "
                                       "follow the engine's name rule.",
        "memory_error_invalid_actor": "The actor is neither the person "
                                      "nor the AI client.",
        "memory_error_invalid_option": "An option is not valid.",
        "memory_error_empty_text": "A required text is empty.",
        "memory_error_too_long": "A text is longer than the engine's "
                                 "limit.",
        "memory_error_path_not_allowed": "That place is not allowed "
                                         "(the memory file itself or "
                                         "its folder, for example).",
        "memory_error_target_not_found": "The target record is not in "
                                         "the memory file.",
        "memory_error_receipt_not_found": "The receipt the record "
                                          "points at is not there.",
        "memory_error_invalid_digest": "The digest does not follow the "
                                       "engine's digest shape.",
        "memory_error_supersede_conflict": "That record is already "
                                           "replaced by another one.",
        "memory_error_human_only": "Only the person may do this; the AI "
                                   "client may not.",
        "memory_error_db_inside_root": "The memory file must not sit "
                                       "inside the notes folder.",
        "memory_error_db_unusable": "The memory file cannot be read as "
                                    "a database.",
        "memory_error_db_version_unsupported": "The memory file's "
                                               "schema is newer than "
                                               "this engine reads.",
        "memory_error_not_found": "The record the screen asked for is "
                                  "not there.",
        "memory_error_out_exists": "The destination already exists, so "
                                   "nothing was written.",
        "memory_error_invalid_dump": "The dump file does not follow the "
                                     "engine's dump shape.",
        "memory_error_dump_version_unsupported": "The dump file's "
                                                 "version is newer than "
                                                 "this engine reads.",
        "memory_error_entity_exists": "That project name already holds "
                                      "records.",
        "memory_error_confirm_mismatch": "The confirmation does not name "
                                         "the project being removed.",
        "memory_error_invalid_history": "The history count is outside "
                                        "the engine's 0-10 range.",
        "memory_error_invalid_date": "The date does not follow the "
                                     "engine's YYYY-MM-DD form.",
        "memory_review_proposed": "Proposed",
        "memory_review_confirmed": "Confirmed",
        "memory_category_goal": "Goal",
        "memory_category_context": "Context",
        "memory_category_implementation": "Implementation",
        "memory_category_caveat": "Caveat",
        "memory_category_learning": "Learning",
        "memory_drift_fresh": "Fresh",
        "memory_drift_modified": "Modified",
        "memory_drift_missing": "Missing",
        "memory_drift_unlinked": "Unlinked",
        "memory_drift_unverified": "Unverified",
        "memory_status_open": "Open",
        "memory_status_closed": "Closed",
        "gate_tip": "Tidies a folder's contents into a form that is "
                    "ready to hand to someone else.",
        "crowd_tip": "Replaces the information that can identify a person "
                     "in a table so it stops being readable.",
        "doc_tip": "Checks the documents in a folder for characters "
                   "hidden from human eyes.",
        "cohort_tip": "Compares several people's submissions and finds the "
                      "parts that are too similar.",
        "text_tip": "Compares two texts and reports the parts that are "
                    "similar.",
        "code_tip": "Compares two code files and reports the parts that "
                    "are similar.",
        "audit_tip": "Lists sentences that overstate things (all, always, "
                     "never) for you to review.",
        "table_diff_tip": "Compares two CSV tables, matched up by the key "
                          "columns you name.",
        "rename_tip": "Drafts new file names under a rule you choose, "
                      "without touching anything until you apply it.",
        "clean_tip": "Removes the bundled metadata (author, dates, "
                     "location) that files carry.",
        "normalize_tip": "Converts text and JSON / CSV files to one shared "
                         "encoding and line-ending form.",
        "manifest_tip": "Lists a folder's files and produces check codes "
                        "to verify them later.",
        "draw_tip": "Orders a roster and splits it into groups in a way "
                    "that can be verified later.",
        "history_tip": "Reviews the records of your past scans.",
        "sanitize_history_tip": "Reviews the records of your past masking "
                                "runs.",
        # -----------------------------------------------------------------
        # v2.7.0 (the Notes page): the read-only Sieve Notes observation.
        # The closed words ride the display strings (the display name plus
        # the original word in parentheses); the word SETS themselves are
        # never copied here as data - they are read from the sieve_notes
        # module at call time (NO-T09).
        # -----------------------------------------------------------------
        "grp_notes_tab": "Notes",
        "grp_notes_tip": "Observes a notes vault, read-only.",
        "notes_tab": "Browse notes",
        # 2.8.0 (the editor page): the card description loses
        # the internal word - the notes folder is what the user holds.
        "notes_tip": "Observes a notes folder read-only: overview, "
                     "findings, link graph, tags and a tidy plan.",
        "notes_input_label": "Vault folder",
        "notes_input_placeholder": "Select a notes vault folder",
        "notes_input_tooltip": "The vault folder is only read - the "
                               "observation writes nothing.",
        "notes_hidden_cb": "Include hidden folders",
        "notes_hidden_tooltip": "Also read the folders the engine leaves "
                                "out by default (.obsidian, .trash, "
                                "logseq, .git).",
        "notes_run_button": "Observe",
        "notes_run_tooltip": "Runs the overview, findings and tags "
                             "observations outside the window (the "
                             "graph and the plan have their own "
                             "buttons).",
        "notes_overview_tab": "Overview",
        "notes_findings_tab": "Findings",
        "notes_graph_tab": "Link Graph",
        "notes_tags_tab": "Tags",
        "notes_plan_tab": "Tidy Plan",
        "notes_col_note": "Note",
        "notes_col_item": "Item",
        "notes_col_value": "Value",
        "notes_total": "Notes",
        "notes_link_type_wikilink": "Wikilinks (wikilink)",
        "notes_link_type_embed": "Embeds (embed)",
        "notes_link_type_markdown_link": "Markdown links (markdown_link)",
        "notes_link_type_block_ref": "Block refs (block_ref)",
        "notes_link_state_resolved": "Resolved (resolved)",
        "notes_link_state_broken": "Broken (broken)",
        "notes_link_state_ambiguous": "Ambiguous (ambiguous)",
        "notes_link_state_fragment_missing": "Missing fragment "
                                             "(fragment_missing)",
        "notes_orphan": "Orphan notes",
        "notes_excluded_dirs": "Excluded folders",
        "notes_skip_symlink_skipped": "Symlinks skipped (symlink_skipped)",
        "notes_skip_too_large": "Too large (too_large)",
        "notes_skip_unreadable": "Unreadable (unreadable)",
        "notes_skip_unsupported_encoding": "Unsupported encoding "
                                           "(unsupported_encoding)",
        "notes_skip_file_limit": "File limit (file_limit)",
        "notes_col_path": "Note",
        "notes_h_resolved": "Resolved",
        "notes_h_broken": "Broken",
        "notes_h_ambiguous": "Ambiguous",
        "notes_h_fragment_missing": "Missing fragment",
        "notes_h_wikilink": "Wikilinks",
        "notes_h_embed": "Embeds",
        "notes_h_markdown_link": "Markdown links",
        "notes_h_block_ref": "Block refs",
        "notes_col_backlinks": "Backlinks",
        "notes_col_collapsed": "Collapsed blocks",
        "notes_col_comments": "Comments",
        "notes_col_math_blocks": "Math blocks",
        "notes_col_math_inline": "Math inline",
        "notes_findings_counts_title": "Counts by kind",
        "notes_col_kind": "Kind",
        "notes_col_count": "Count",
        "notes_col_line": "Line",
        "notes_col_name": "Name",
        "notes_col_candidates": "Candidates",
        "notes_kind_broken_link": "Broken link (broken_link)",
        "notes_kind_ambiguous_link": "Ambiguous link (ambiguous_link)",
        "notes_kind_fragment_missing": "Missing fragment (fragment_missing)",
        "notes_kind_orphan_note": "Orphan note (orphan_note)",
        "notes_kind_duplicate_name": "Duplicate name (duplicate_name)",
        "notes_kind_empty_note": "Empty note (empty_note)",
        "notes_kind_skipped_file": "Skipped file (skipped_file)",
        "notes_kind_fence_no_language": "Code fence without language (fence_no_language)",
        "notes_kind_heading_jump": "Heading jump (heading_jump)",
        "notes_kind_missing_front_key": "Missing frontmatter key (missing_front_key)",
        "notes_kind_unreferenced_attachment": "Unreferenced attachment (unreferenced_attachment)",
        "notes_kind_duplicate_note_content": "Duplicate note content (duplicate_note_content)",
        "notes_kind_property_missing_required": "Required property key missing (property_missing_required)",
        "notes_kind_property_type_mismatch": "Property type mismatch (property_type_mismatch)",
        "notes_kind_property_value_not_allowed": "Property value outside the choices (property_value_not_allowed)",
        "notes_kind_property_key_variant": "Property key spelling variant (property_key_variant)",
        "notes_graph_view_label": "View",
        "notes_graph_format_label": "Format",
        "notes_graph_draw": "Draw",
        "notes_graph_draw_tooltip": "Runs the graph observation for the "
                                    "chosen view and format outside the "
                                    "window.",
        "notes_graph_save": "Save...",
        "notes_graph_save_tooltip": "Writes the engine's output string to "
                                    "a file, byte for byte.",
        "notes_graph_placeholder": "Draw the graph to fill this area.",
        # 2.47.0: the graph's narrowing items (the focus, the depth,
        # the saved searches' filter, the colors and the orphan mark;
        # the words ride the engine's own constants)
        "notes_graph_focus_label": "Focus note",
        "notes_graph_focus_whole": "(whole vault)",
        "notes_graph_focus_tooltip": "Draws only the notes around the "
                                     "chosen note. Clearing the choice "
                                     "returns to the whole vault.",
        "notes_graph_focus_pick": "Use the list's selection",
        "notes_graph_focus_pick_tooltip": "Puts the overview table's "
                                          "selected note in the focus "
                                          "box.",
        "notes_graph_depth_label": "Depth",
        "notes_graph_depth_tooltip": "How many steps around the focus "
                                     "note stay.",
        "notes_graph_search_label": "Filter",
        "notes_graph_search_none": "(no filter)",
        "notes_graph_search_tooltip": "Draws only the notes the chosen "
                                      "saved search matches. The list "
                                      "is the saved searches' screen's "
                                      "own list.",
        "notes_graph_search_reload": "Reload",
        "notes_graph_search_reload_tooltip": "Reads the saved searches' "
                                             "list again.",
        "notes_graph_search_broken": "The definition file does not "
                                     "read: {word}",
        "notes_graph_color_label": "Color",
        "notes_graph_color_tooltip": "Colors the notes and shows the "
                                     "legend beside the result.",
        "notes_graph_color_none": "None",
        "notes_graph_color_tag": "Tag",
        "notes_graph_color_folder": "Folder",
        "notes_graph_orphans": "Mark orphan notes",
        "notes_graph_orphans_tooltip": "Draws the notes without any "
                                       "link with a dashed line.",
        "notes_graph_svg_only": "The theme and the orphan marks ride "
                                "the svg format only.",
        "notes_graph_legend_title": "Legend",
        "notes_graph_legend_name": "Name",
        "notes_graph_legend_color": "Color",
        "notes_graph_legend_count": "Notes",
        "notes_graph_error_focus_not_found": "The focus note is not in "
                                             "the vault "
                                             "(focus_not_found)",
        "notes_graph_error_graph_empty": "The filter keeps no note "
                                         "(graph_empty)",
        # 2.45.0: the canvas tab (the listing, the statuses and the
        # row's own preview; the words ride the engine's own lanes)
        "notes_canvas_tab": "Canvas",
        "notes_canvas_run": "List the canvases",
        "notes_canvas_run_tooltip": "Lists the vault's .canvas files "
                                    "with their counts and statuses, "
                                    "outside the window.",
        "notes_canvas_totals": "{count} canvas(es)",
        "notes_canvas_col_path": "Path",
        "notes_canvas_col_nodes": "Nodes",
        "notes_canvas_col_edges": "Edges",
        "notes_canvas_col_files": "Files",
        "notes_canvas_col_missing": "Missing",
        "notes_canvas_col_status": "Status",
        "notes_canvas_placeholder": "Open a row to draw the canvas.",
        "notes_canvas_detail_item": "{name} ({piece})",
        # 2.50.0: the calendar tab (the month box's choices ride the
        # vault's own dated months, the week start the engine's own
        # CALENDAR_WEEK_STARTS, the words the engine's own returns)
        "notes_calendar_tab": "Calendar",
        "notes_calendar_month_label": "Month",
        "notes_calendar_month_placeholder": "YYYY-MM",
        "notes_calendar_month_tooltip": "The month to draw, as "
                                        "YYYY-MM. The vault's newest "
                                        "dated month fills the box to "
                                        "begin with; typing another "
                                        "month draws that one.",
        "notes_calendar_pick_month": "Choose a month - the vault "
                                     "carries no dated note.",
        # 2.52.0: the year display rides the same tab (the month keeps
        # the default - the screen and the run stay the 2.51.0 ones)
        "notes_calendar_period_label": "Period",
        "notes_calendar_period_tooltip": "The period to draw - the "
                                         "month keeps the 2.51.0 "
                                         "screen, the year draws the "
                                         "engine's yearly calendar.",
        "notes_calendar_period_month": "Month",
        "notes_calendar_period_year": "Year",
        "notes_calendar_year_label": "Year",
        "notes_calendar_year_tooltip": "The year to draw, as YYYY. "
                                       "The vault's newest dated year "
                                       "fills the box to begin with; "
                                       "typing another year draws that "
                                       "one.",
        "notes_calendar_pick_year": "Choose a year - the vault "
                                    "carries no dated note.",
        "notes_calendar_year_placeholder": "YYYY",
        "notes_calendar_summary_year": "total {total}, months with "
                                       "notes {months}",
        "notes_calendar_week_start_label": "Week start",
        "notes_calendar_week_start_mon": "Monday",
        "notes_calendar_week_start_sun": "Sunday",
        "notes_calendar_week_start_tooltip": "The day each week "
                                             "starts on (the engine's "
                                             "own choices).",
        "notes_calendar_overlay_cb": "Overlay due tasks",
        "notes_calendar_overlay_tooltip": "Adds the month's due "
                                          "tasks beside the dated "
                                          "notes (the counts stay "
                                          "separate).",
        "notes_calendar_draw": "Draw",
        "notes_calendar_draw_tooltip": "Draws the month calendar "
                                       "outside the window; the day "
                                       "counts follow under it.",
        "notes_calendar_format_label": "Format",
        "notes_calendar_save": "Save...",
        "notes_calendar_save_tooltip": "Writes the engine's own "
                                       "output for the chosen format "
                                       "to the place you pick - an "
                                       "existing file is never "
                                       "written.",
        "notes_calendar_placeholder": "Draw the calendar to fill "
                                      "this area.",
        "notes_calendar_col_day": "Day",
        "notes_calendar_col_count": "Notes",
        "notes_calendar_col_tasks": "Due tasks",
        "notes_calendar_summary": "{total} dated note(s)",
        "notes_calendar_summary_tasks": "{total} dated note(s) / "
                                        "{tasks_total} due task(s)",
        "notes_calendar_saved": "Saved: {path}",
        "notes_calendar_saved_html": "Saved: {path} - the html "
                                     "carries the notes' headings "
                                     "and links (the engine's own "
                                     "output).",
        "notes_verbatim_label": "The sieve_notes return value (as-is):",
        "notes_tags_col_name": "Tag",
        "notes_tags_col_notes": "Notes",
        "notes_tags_col_occurrences": "Occurrences",
        "notes_tags_col_inline": "Inline",
        "notes_tags_col_frontmatter": "Frontmatter",
        "notes_tags_total_notes": "Notes",
        "notes_tags_with_notes": "Notes with tags",
        "notes_tags_distinct": "Distinct tags",
        "notes_tags_occurrences": "Tag occurrences",
        "notes_tags_frontmatter_ignored": "Frontmatter ignored",
        "notes_tags_excluded_dirs": "Excluded folders",
        "notes_plan_mode_rules": "Rules",
        "notes_plan_mode_order": "Order",
        "notes_plan_rules_label": "Rules",
        "notes_plan_rules_placeholder": "One rule per line",
        "notes_plan_rules_tooltip": "The rules text goes to the engine as "
                                    "it is typed - the tidy plan is not "
                                    "applied, only observed.",
        "notes_plan_order_label": "Order",
        "notes_plan_order_tooltip": "The order key goes to the engine as "
                                    "chosen.",
        "notes_plan_run": "Show plan",
        "notes_plan_run_tooltip": "Runs the plan observation outside the "
                                  "window. Rules and order are exclusive "
                                  "in the engine - the page sends one of "
                                  "them.",
        "notes_plan_empty": "Choose rules or an order and show the plan.",
        "notes_plan_state_move": "Move (move)",
        "notes_plan_state_stay": "Stay (stay)",
        "notes_plan_state_unmatched": "Unmatched (unmatched)",
        "notes_plan_state_blocked_collision": "Blocked collision "
                                              "(blocked_collision)",
        # 2.12.0: the markdown checks and the tasks (the notes page).
        # v2.18.0: the diagnose checks ride one checkbox per engine word
        # (the engine's own DIAGNOSE_CHECKS list) - the per-word keys
        # below are complete against it, and the aliases resolution
        # carries one shared pair of strings for every page that offers
        # it.
        "notes_check_markdown": "Markdown checks",
        "notes_check_markdown_tooltip": "Adds the heading-jump, the fence "
                                  "and the required-key checks to the "
                                  "diagnosis.",
        "notes_check_attachments": "Look for unreferenced attachments",
        "notes_check_attachments_tooltip": "Adds the check for "
                                  "attachments no note references "
                                  "(unreferenced_attachment) to the "
                                  "diagnosis.",
        "notes_check_duplicates": "Look for notes with the same content",
        "notes_check_duplicates_tooltip": "Adds the check for note "
                                  "groups that carry the same content "
                                  "(duplicate_note_content) to the "
                                  "diagnosis.",
        "notes_alias_resolved": "Resolved through aliases (alias_resolved)",
        "aliases_resolve_cb": "Resolve links through aliases (aliases)",
        "aliases_resolve_tooltip": "Also resolves a link that names one "
                                   "of a note's frontmatter aliases to "
                                   "the note that carries it.",
        "notes_require_keys_label": "Required keys",
        "notes_require_keys_placeholder": "comma separated - empty "
                                          "turns it off",
        "notes_require_keys_tooltip": "Reports one finding per note "
                                      "whose frontmatter misses one of "
                                      "these keys.",
        "notes_tasks_tab": "Tasks",
        "notes_tasks_totals_title": "Totals",
        "notes_tasks_total_notes": "Notes",
        "notes_tasks_total_with": "Notes with tasks",
        "notes_tasks_total_open": "Open",
        "notes_tasks_total_done": "Done",
        "notes_tasks_total_other": "Other",
        "notes_tasks_col_open": "Open",
        "notes_tasks_col_done": "Done",
        "notes_tasks_col_other": "Other",
        # 2.50.0: the tasks tab's due month (the words the request
        # pins: due reads 期限が月内, bad_due reads 読めなかった期限;
        # no 期限切れ anywhere - the engine never reads the clock)
        "notes_tasks_due_label": "Due month",
        "notes_tasks_due_placeholder": "YYYY-MM - empty keeps the "
                                       "plain counts",
        "notes_tasks_due_tooltip": "A month adds the due counts: the "
                                   "totals gain the five due rows and "
                                   "the note table gains the month's "
                                   "due column.",
        "notes_tasks_total_due": "Due in the month",
        "notes_tasks_total_due_open": "Due in the month (open)",
        "notes_tasks_total_due_done": "Due in the month (done)",
        "notes_tasks_total_due_other": "Due in the month (other)",
        "notes_tasks_total_bad_due": "Unreadable due dates",
        "notes_tasks_col_due": "Due",
        # 2.54.0: the tasks tab's kanban and flow texts (the engine's
        # own public text functions; the display is their bytes)
        "notes_tasks_kanban_btn": "Kanban text",
        "notes_tasks_flow_btn": "Sankey text",
        # 2.56.0: the schedule texts (the gantt and the
        # timeline) join beside the board and the flow ones
        "notes_tasks_gantt_btn": "Schedule (gantt)",
        "notes_tasks_timeline_btn": "Schedule (timeline)",
        "notes_tasks_text_copy": "Copy",
        "notes_tasks_text_save": "Save...",
        "notes_tasks_text_save_tip": "Saves the text as one new .md, "
                                     "wrapped in a ```mermaid fence; an "
                                     "existing file is never "
                                     "overwritten.",
        "notes_tasks_text_save_title": "Where the text goes",
        "notes_tasks_text_copied": "Copied to the clipboard.",
        "notes_tasks_text_saved": "Saved to {path}.",
        "notes_tasks_text_exists": "That file already exists; nothing "
                                   "was written.",
        "notes_tasks_text_truncated": "The output was longer than the "
                                      "engine's limit; the text is "
                                      "cut.",
        "notes_tasks_text_placeholder": "Pick a button to fill this "
                                        "area with the board's or the "
                                        "flow's text.",
        "notes_plan_total_notes": "Notes",
        "notes_plan_col_path": "Note",
        "notes_plan_col_state": "State",
        "notes_plan_col_destination": "Destination",
        "notes_plan_col_rule": "Rule",
        "notes_plan_transitions": "Link state transitions",
        "notes_plan_changed_title": "Changed links",
        "notes_plan_col_changed_note": "Note",
        "notes_plan_col_changed_line": "Line",
        "notes_plan_col_changed_type": "Link type",
        "notes_plan_col_changed_from": "From",
        "notes_plan_col_changed_to": "To",
        "notes_plan_links_before": "Links before",
        "notes_plan_links_after": "Links after",
        "notes_plan_order_col_folder": "Folder",
        "notes_plan_order_col_rank": "Rank",
        "notes_plan_order_col_value": "Value",
        "notes_plan_unresolved": "Unresolved lines",
        # -------------------------------------------------------------
        # 2.11.0 (the pack pages): the materials a note vault yields for
        # an AI request, and the check of the reply that came back.  The
        # screen words are the everyday ones (materials, reply, copy,
        # save); the engine's closed words (the inspection words, the
        # error words, the reply levels and states, the verify causes)
        # ride the display strings exactly like the notes page does -
        # the sets themselves are read from the engine module at call
        # time.  The guidance mapping (one fixed string per error word)
        # lives here and nowhere else.
        # -------------------------------------------------------------
        "pack_tab": "Make materials",
        "pack_tip": "Builds the materials text from notes, shows the "
                    "inspection and checks a saved pack again.",
        "pack_vault_label": "Notes folder",
        "pack_vault_placeholder": "Select a notes vault folder",
        "pack_vault_tooltip": "The vault folder is only read - building "
                              "materials writes nothing into it.",
        "pack_roots_label": "Starting notes (one per line)",
        "pack_roots_placeholder": "one note path per line, e.g. "
                                  "はじめに.md",
        "pack_hops_label": "Hops",
        "pack_hops_tooltip": "How many link steps the selection follows.",
        "pack_direction_label": "Direction",
        "pack_granularity_label": "Granularity",
        "pack_template_label": "Template",
        "pack_template_none": "None",
        "pack_template_tooltip": "Wraps the materials in a template; the "
                                 "blanks of the template are asked "
                                 "below.",
        "pack_asks_label": "Template blanks",
        "pack_asks_empty": "Choose a template with blanks to fill them.",
        "pack_goal_label": "Goal",
        "pack_goal_placeholder": "What the materials are for",
        "pack_constraints_label": "Constraints",
        "pack_constraints_placeholder": "Rules the reply must keep",
        "pack_budget_label": "Token budget (0 = none)",
        "pack_diet_cb": "Diet (condense the notes first)",
        "pack_run_button": "Build",
        "pack_run_tooltip": "Builds the materials outside the window "
                            "and shows them below.",
        "pack_copy_button": "Copy",
        "pack_copy_tooltip": "Copies the materials text - only on this "
                             "click, never automatically.",
        "pack_save_button": "Save to file",
        "pack_save_tooltip": "Writes the materials text and the receipt "
                             "file next to it - only on this click.",
        "pack_verify_button": "Reproduce check",
        "pack_verify_tooltip": "Checks the saved materials against the "
                               "receipt: the same text again or not.",
        "pack_preview_placeholder": "The materials text appears here "
                                    "after you build it.",
        "pack_saved_status": "Saved the materials and the receipt file.",
        "pack_copy_done": "The materials text is on the clipboard.",
        "pack_verify_pick": "Pick the receipt file",
        "pack_verify_not_json": "That file is not a receipt file.",
        "pack_section_preview": "Materials text",
        "pack_section_notes": "Notes in the materials",
        "pack_section_totals": "Totals",
        "pack_section_inspection": "Inspection",
        "pack_col_path": "Path",
        "pack_col_granularity": "Granularity",
        "pack_col_tokens": "Tokens",
        "pack_col_word": "Word",
        "pack_col_count": "Count",
        "pack_col_detail": "Where",
        "pack_total_notes": "Notes",
        "pack_total_chars": "Characters",
        "pack_total_lines": "Lines",
        "pack_total_bytes": "Bytes",
        "pack_total_tokens": "Tokens (estimate)",
        "pack_inspection_outside_reference": "Reference outside the "
                                             "materials",
        "pack_inspection_broken_link": "Broken link",
        "pack_inspection_placeholder_unfilled": "Unfilled blank",
        "pack_inspection_over_budget": "Over the budget",
        "pack_error_no_sections": "A note has no section headings to "
                                  "split - build with the full "
                                  "granularity instead.",
        "pack_error_unknown_template": "That template name is unknown - "
                                       "pick one from the list.",
        "pack_error_unknown_placeholder": "The template has a blank "
                                          "this build cannot fill - "
                                          "check the template body.",
        "pack_error_ask_missing": "A template blank is still empty - "
                                  "fill every blank below the "
                                  "template field.",
        "pack_error_bad_selection": "No note matched the selection - "
                                    "check the starting notes and the "
                                    "hops.",
        "pack_error_output_exists": "The output file already exists - "
                                    "pick another name.",
        "pack_error_output_inside_vault": "The save target sits inside "
                                          "the notes folder - choose a "
                                          "folder outside it.",
        "pack_verify_result": "Result",
        "pack_verify_word_reproduced": "Reproduced - the saved file is "
                                       "the same materials text again.",
        "pack_verify_word_changed": "Changed - the notes or the inputs "
                                    "moved since the save.",
        "pack_verify_cause_note_changed": "A note's content changed",
        "pack_verify_cause_note_missing": "A note is missing",
        "pack_verify_cause_template_changed": "The template changed",
        "pack_verify_cause_buffer_not_verifiable": "The text cannot be "
                                                   "verified",
        "reply_check_tab": "Check replies",
        "reply_check_tip": "Checks a pasted reply's quotes and links "
                           "against the notes of the last materials.",
        "reply_context_none": "Build the materials first - the reply "
                              "check reads the last pack's receipt.",
        "reply_context_ready": "Checking against the last materials: "
                               "{vault} ({n} notes)",
        "reply_input_label": "AI reply",
        "reply_input_placeholder": "Paste the reply here. It stays in "
                                   "this field and is never written to "
                                   "a file.",
        "reply_run_button": "Check",
        "reply_run_tooltip": "Checks the pasted reply outside the "
                             "window.",
        "reply_quotes_title": "Quotes",
        "reply_math_title": "Math",
        "reply_links_title": "Links",
        "reply_totals_title": "Totals",
        "reply_col_lines": "Reply lines",
        "reply_col_level": "Level",
        "reply_col_chars": "Chars",
        "reply_col_matches": "Match",
        "reply_col_target": "Target",
        "reply_col_state": "State",
        "reply_col_reason": "Reason",
        "reply_col_scope": "In scope",
        "reply_scope_yes": "in the materials",
        "reply_scope_no": "outside the materials",
        "pack_level_exact": "Exact",
        "pack_level_spacing": "Spacing differs",
        "pack_level_absent": "Absent",
        "pack_level_short": "Too short to check",
        "pack_link_state_resolved": "Resolved",
        "pack_link_state_broken": "Broken",
        "pack_link_state_ambiguous": "Ambiguous",
        "pack_link_state_fragment_missing": "Heading missing",
        "pack_totals_quotes": "Quotes",
        "pack_totals_math": "Math",
        "pack_totals_links": "Links",
        "pack_totals_links_in_scope": "Links in the materials",
        # -------------------------------------------------------------
        # 2.8.0 (the editor page): writing notes through the sieve_notes
        # save core.  The screen keeps the popular words (note, save,
        # undo); the internal words (vault, the block tree, the receipt,
        # the index) stay out.  The closed word sets ride the display
        # strings exactly like the 2.7.0 notes page does - the sets
        # themselves are read from the engine module at call time.
        # -------------------------------------------------------------
        "editor_tab": "Write notes",
        "editor_tip": "Writes a note in a notes folder you choose. "
                      "Nothing on disk changes until you save.",
        "editor_first_hint": "Choose the folder that keeps your notes, "
                             "or open the bundled sample.",
        "editor_first_vault_button": "Choose notes folder",
        "editor_first_sample_button": "Open the sample",
        "editor_preparing": "Preparing...",
        "editor_vault_dialog_title": "Choose the notes folder",
        "editor_vault_label": "Notes folder",
        "editor_vault_missing": "The notes folder is gone. Choose it again.",
        "editor_sample_missing": "The bundled sample is missing.",
        "editor_index_error": "The index could not be built ({error}).",
        "editor_search_placeholder": "Find notes",
        "editor_new_note_button": "New note",
        "editor_tree_empty": "No notes yet.",
        "editor_attachment_tip": "Attachments cannot open here.",
        "editor_read_only_band": "This note is read-only.",
        "editor_read_only_reason_symlink": "This note is a symbolic link.",
        "editor_read_only_reason_outside_vault": "This path is outside the notes folder.",
        "editor_read_only_reason_too_large": "This note is too large to open for writing.",
        "editor_read_only_reason_unsupported_encoding": "This file's character encoding cannot be read as text.",
        "editor_read_only_reason_mixed_newline": "This file mixes several line endings.",
        "editor_read_only_reason_unreadable": "This file cannot be read.",
        "editor_status_metrics": "{n} chars ｜ {lines} lines ｜ {size} ｜ "
                                 "≈{tokens} tokens (est.)",
        "editor_status_selection_prefix": "[selection] ",
        "editor_status_unencodable_size": "has characters that cannot be saved",
        "editor_token_tooltip": "The real token count varies with the AI "
                                "model and its tokenizer.",
        "editor_enc_utf_8": "UTF-8",
        "editor_enc_cp932": "CP932",
        "editor_enc_bom_suffix": " (BOM)",
        "editor_newline_lf": "LF",
        "editor_newline_crlf": "CRLF",
        "editor_newline_none": "No line endings",
        "editor_newline_mixed": "Mixed (mixed)",
        "editor_menu_file": "File",
        "editor_menu_edit": "Edit",
        "editor_menu_view": "View",
        "editor_menu_new_note": "New Note",
        "editor_menu_open_folder": "Open Notes Folder...",
        "editor_menu_open_file": "Open File...",
        "editor_open_file_filter": "Markdown (*.md)",
        "editor_open_file_missing": "The file cannot be opened.",
        "editor_open_window_button": "Open in a New Window",
        "editor_window_title": "Write notes — {folder}",
        "notes_open_window_button": "Open in a New Window",
        "notes_window_title": "Browse notes — {folder}",
        "notes_choose_file_button": "Choose File...",
        "notes_choose_file_dialog": "Choose the note file",
        "folder_entries_title": "Large folder",
        "folder_entries_confirm": "This folder holds many items; "
                                  "loading may take a while. Continue?",
        "editor_menu_save": "Save",
        "editor_menu_save_as": "Save As...",
        # 2.57.0: the diff dialog's own close word (the button rode a
        # key the table did not carry, so the key showed as it is)
        "editor_find_close": "Close",
        "editor_menu_close_tab": "Close Tab",
        "editor_menu_undo": "Undo",
        "editor_menu_redo": "Redo",
        "editor_menu_find": "Find...",
        "editor_menu_replace": "Replace...",
        "editor_menu_side_panel": "Side Panel",
        "editor_menu_wrap": "Word Wrap",
        "editor_menu_font_bigger": "Bigger Text",
        "editor_menu_font_smaller": "Smaller Text",
        "editor_menu_font_reset": "Default Text Size",
        "editor_menu_line_numbers": "Line Numbers",
        "editor_menu_current_line": "Highlight Current Line",
        "editor_menu_bracket_jump": "Go to Matching Bracket",
        "editor_menu_invisible_chars": "Show Space and Newline Marks",
        "editor_menu_list_continue": "Continue Lists",
        "editor_menu_auto_bracket": "Auto-close Brackets",
        "editor_outline_title": "Outline",
        "editor_menu_fold_all": "Fold All",
        "editor_menu_expand_all": "Expand All",
        "editor_menu_split": "Split the View Left and Right",
        "editor_menu_unsplit": "Remove the Split",
        "editor_split_sync": "Synchronize Scrolling",
        "editor_menu_duplicate_line": "Duplicate the Line",
        "editor_menu_move_line_up": "Move the Line Up",
        "editor_menu_move_line_down": "Move the Line Down",
        "editor_menu_delete_line": "Delete the Line",
        # 2.26.0: the bookmarks, the snippets and the word completion
        "editor_menu_bookmark_toggle": "Toggle the Bookmark",
        "editor_menu_bookmark_next": "Next Bookmark",
        "editor_menu_bookmark_prev": "Previous Bookmark",
        "editor_menu_snippets": "Snippets...",
        "editor_menu_word_complete": "Complete the Word",
        # 2.30.0: the note's code block at the caret opens the scratch
        # run page (the note itself never changes).  The key pair no
        # Qt standard claims and no other action in this page holds.
        "editor_menu_code_scratch": "Open the Code Block in Scratch Run",
        "editor_snippet_title": "Snippets",
        "editor_snippet_filter": "Filter",
        "editor_snippet_insert": "Insert",
        "editor_snippet_add": "Add...",
        "editor_snippet_delete": "Delete",
        "editor_snippet_add_title": "Add a Snippet",
        "editor_snippet_name_label": "Name",
        "editor_snippet_body_label": "Body",
        "editor_snippet_symbols_hint": "The body accepts {{cursor}} (the caret "
                                      "after the insert) and {{date}} / {{time}}; "
                                      "every other {{...}} stays as written.",
        "editor_snippet_name_needed": "Put a name in.",
        "editor_snippet_duplicate": "A snippet with that name already exists.",
        "editor_snippet_name_date": "Date",
        "editor_snippet_name_time": "Time",
        "editor_snippet_name_heading": "Heading",
        "editor_snippet_name_table": "Table",
        "editor_snippet_name_callout": "Callout",
        "editor_snippet_name_code_block": "Code Block",
        "editor_snippet_name_footnote": "Footnote",
        "editor_snippet_name_math_block": "Math Block",
        "editor_pending_suffix": " (applies on save)",
        "editor_tab_modified_marker": "●",
        "editor_close_title": "Unsaved changes",
        "editor_close_text": "This note has unsaved changes. "
                             "What do you want to do?",
        "editor_close_save": "Save",
        "editor_close_discard": "Discard",
        "editor_close_cancel": "Cancel",
        "editor_save_status": "Saved.",
        "editor_save_as_title": "Save As",
        "editor_save_as_name_label": "Note name (folders allowed)",
        "editor_save_as_exists": "There is already a note with this name.",
        "editor_external_title": "The file changed on disk",
        "editor_external_text": "The file on disk has changed since you "
                                "opened it. What do you want to do?",
        "editor_external_reload": "Reload from disk",
        "editor_external_reload_confirm": "Discard your changes and load "
                                          "the file on disk?",
        "editor_external_save_as": "Save As...",
        "editor_external_overwrite": "Overwrite anyway",
        "editor_external_overwrite_confirm": "Overwrite the file on disk "
                                             "with your version?",
        "editor_unencodable_title": "Cannot save",
        "editor_unencodable_status": "Line {line}, column {column}: the "
                                     "character cannot be saved in "
                                     "{encoding}.",
        "editor_write_failed_title": "Save failed",
        "editor_write_failed_permission": "The file cannot be written "
                                          "(permission). Close it "
                                          "elsewhere, then save again.",
        "editor_write_failed_locked": "A sync tool may be using the file. "
                                      "Wait a moment and save again.",
        "editor_write_failed_no_space": "The disk has no room left. Free "
                                        "some space and save again.",
        "editor_write_failed_other": "The file could not be written "
                                     "(other). The note stays unsaved.",
        "editor_save_read_only_result": "This note is read-only; saving "
                                        "is not possible.",
        "editor_new_note_title": "New Note",
        "editor_new_note_name_label": "Note name (folders allowed)",
        "editor_new_note_name_hint": "Folders are fine. Without an "
                                     "extension the name gets \".md\".",
        "editor_new_note_template_label": "Note template",
        "editor_new_note_create": "Create",
        "editor_template_empty": "Empty",
        "editor_template_dev_doc": "Dev document / design memo",
        "editor_template_personal": "Personal memo",
        "editor_template_release": "Release notes / change log",
        "editor_template_writing": "Writing / explainer draft",
        "editor_template_rules": "Rules / checklist / procedure",
        "editor_template_latex_basic": "LaTeX math basics",
        "editor_template_latex_reference": "LaTeX math reference",
        "editor_template_latex_equations": "Equations and systems",
        "editor_template_latex_matrix": "Matrices and vectors",
        "editor_template_latex_statistics": "Statistics and probability",
        "editor_template_latex_logic": "Logic and set theory",
        "editor_name_error_empty": "Enter a note name.",
        "editor_name_error_reserved_char": "The name has a character that "
                                           "cannot be used.",
        "editor_name_error_reserved_name": "This name is reserved and "
                                           "cannot be used.",
        "editor_name_error_trailing_dot_or_space": "The name cannot end "
                                                   "with a dot or a space.",
        "editor_name_error_too_long": "The name is too long.",
        "editor_new_note_exists": "There is already a note with this name.",
        "editor_preview_menu": "Preview",
        "editor_preview_off": "Off",
        "editor_preview_side": "Side by Side",
        "editor_preview_tab": "Switch",
        "editor_preview_render_math": "Render Math",
        "editor_preview_title": "Preview",
        "editor_preview_update": "Update",
        "editor_preview_back": "Edit",
        "editor_preview_show": "Show Preview",
        "editor_preview_manual_notice": "The note is large; the preview updates manually.",
        "editor_preview_error": "The preview failed: {error}",
        "editor_goto_link": "Go to Link Target",
        "editor_create_missing": "Create as New Note",
        "editor_choose_note_title": "Choose a Note",
        "editor_choose_note_text": "Several notes carry this name; choose one.",
        "editor_link_target_missing": "The link target is not in this folder: {target}",
        "editor_fragment_missing": "The heading is not in this note: {name}",
        "editor_new_note_template_missing": "The bundled note templates are "
                                            "missing in this installation; "
                                            "the note was not created.",
        "editor_ask_title": "Note template question",
        "editor_ask_label": "{prompt}",
        "editor_ask_hint": "Leave it empty to create the note.",
        "editor_recovery_title": "Unsaved drafts are left",
        "editor_recovery_text": "These notes carry drafts saved before "
                                "their last save. Restore them or throw "
                                "them away.",
        "editor_recovery_base_changed": "The file on disk has changed.",
        "editor_recovery_restore": "Restore",
        "editor_recovery_discard": "Discard",
        "editor_recovery_restored": "Restored as unsaved. Saving goes "
                                    "through the usual save steps.",
        "editor_recovery_disabled": "Recovery is off: the save place is "
                                    "inside the notes folder.",
        "editor_find_placeholder": "Find",
        "editor_find_replace_placeholder": "Replace with",
        "editor_find_case": "Match case",
        "editor_find_regex": "Regular expression",
        "editor_find_next": "Next",
        "editor_find_prev": "Previous",
        "editor_find_replace_one": "Replace",
        "editor_find_replace_all": "Replace All",
        "editor_find_no_match": "No match.",
        "editor_find_count": "{n} matches",
        "editor_replace_done": "Replaced {n}.",
        "editor_regex_error": "Invalid regular expression.",
        "editor_highlight_off": "Highlighting is off for this large note.",
        "editor_open_error": "Cannot open ({error}).",
        "editor_headings_title": "Headings",
        "editor_outlinks_title": "Outgoing links",
        "editor_backlinks_title": "Backlinks",
        "editor_side_panel_title": "Details",
        "editor_refresh_button": "Refresh",
        "editor_headings_none": "No headings.",
        "editor_outlinks_none": "No outgoing links.",
        "editor_backlinks_count": "{n} backlinks",
        "editor_backlinks_none": "No backlinks.",
        "editor_outlink_candidates": "candidates: {cands}",
        "editor_link_state_resolved": "Resolved (resolved)",
        "editor_link_state_broken": "Broken (broken)",
        "editor_link_state_ambiguous": "Ambiguous (ambiguous)",
        "editor_link_state_fragment_missing": "Missing fragment "
                                              "(fragment_missing)",
        "editor_reason_no_such_note": "No such note (no_such_note)",
        "editor_reason_no_such_attachment": "No such attachment "
                                            "(no_such_attachment)",
        "editor_reason_empty_target": "Empty target (empty_target)",
        "editor_reason_no_such_block_id": "No such block id "
                                          "(no_such_block_id)",
        "editor_reason_heading_missing": "Heading missing "
                                         "(heading_missing)",
        "editor_reason_block_id_missing": "Block id missing "
                                          "(block_id_missing)",
        "editor_reason_several_notes": "Several notes match "
                                       "(several_notes)",
        "editor_reason_several_attachments": "Several attachments match "
                                             "(several_attachments)",
        "editor_reason_several_block_owners": "Several block owners "
                                              "(several_block_owners)",
        # 2.12.0: the note rename, the undo and the HTML export (the
        # editor page).  The refusal words and the name reasons ride
        # the engine's own constants.
        "editor_rename_button": "Rename Note",
        "editor_rename_tooltip": "The rename keeps every link pointing "
                                 "at the same target; the preview "
                                 "writes nothing.",
        "editor_rename_name_label": "New name",
        "editor_rename_name_placeholder": "The current name, without "
                                          "the .md extension",
        "editor_rename_preview_button": "Preview",
        "editor_rename_execute_button": "Execute",
        "editor_rename_undo_button": "Undo the last rename",
        "editor_rename_plan_title": "The plan (nothing is written yet)",
        "editor_rename_col_from": "From",
        "editor_rename_col_to": "To",
        "editor_rename_status_planned": "Nothing is written yet - "
                                        "Execute performs the rename.",
        "editor_rename_status_executed": "The rename is done and the "
                                         "file list is refreshed.",
        "editor_rename_unsaved_block": "An open note with unsaved "
                                       "changes is inside the rename's "
                                       "reach. Save it first.",
        "editor_rename_no_log": "There is no rename to undo yet.",
        "editor_rename_undo_status": "The undo is done and the file "
                                     "list is refreshed.",
        "rename_plan_total_moves": "Moves",
        "rename_plan_total_rewrites": "Links to rewrite",
        "rename_plan_total_ambiguous": "Ambiguous links kept",
        "rename_error_not_found": "No note of that name is in this "
                                  "vault.",
        "rename_error_case_only": "The name differs only in letter "
                                  "case. Rename it in two steps.",
        "rename_error_target_exists": "A note or attachment with that "
                                      "name already exists.",
        "rename_error_invalid_name": "That name cannot be used: "
                                     "{reason}.",
        "rename_error_invalid_option": "The rename request is not "
                                       "valid.",
        "rename_reason_empty": "the name is empty",
        "rename_reason_reserved_char": "it holds a character the names "
                                       "refuse",
        "rename_reason_reserved_name": "the name is reserved",
        "rename_reason_trailing_dot_or_space": "a trailing dot or space "
                                               "is not allowed",
        "rename_reason_too_long": "the name is too long",
        "rename_undo_word_dry_run": "Dry run (dry_run)",
        "rename_undo_word_executed": "Executed (executed)",
        "rename_undo_word_undone": "Undone (undone)",
        "rename_undo_word_already_undone": "Already undone "
                                           "(already_undone)",
        "rename_undo_word_blocked": "Blocked (blocked)",
        "rename_undo_total_moves": "Moved notes",
        "rename_undo_total_links": "Rewritten links",
        "rename_undo_total_notes": "Rewritten notes",
        "rename_undo_total_blocked": "Blocked entries",
        "editor_html_button": "Export as HTML",
        "editor_html_tooltip": "Renders the open note to one "
                               "self-contained HTML file in the folder "
                               "you pick.",
        "editor_html_folder_label": "Export folder",
        "editor_html_alias_cb": "Number the file when the name exists",
        "editor_html_export_button": "Export",
        "editor_html_open_button": "Open",
        "editor_html_open_tooltip": "Opens the exported file with the "
                                    "default app.",
        "editor_html_status_exported": "Exported {name}.",
        "editor_html_unsaved_hint": "The note has unsaved changes - the "
                                    "export writes the saved content.",
        "editor_html_math_cb": "Render the math (MathML)",
        "editor_html_toc_cb": "Add a table of contents",
        "editor_html_embeds_cb": "Expand note embeds",
        "editor_html_browser_button": "Check in browser",
        "editor_html_browser_tooltip": "Renders the saved note as "
                                       "MathML HTML and opens it in the "
                                       "default browser - this click "
                                       "only.",
        "export_error_input_not_found": "The note to export is not in "
                                        "the vault anymore.",
        "export_error_not_a_directory": "The export folder is not a "
                                        "folder.",
        "export_error_output_exists": "A file with that name already "
                                      "exists in the export folder. "
                                      "Turn on the numbering or pick "
                                      "another folder.",
        "export_error_output_inside_vault": "The export folder must "
                                            "stay outside the vault.",
        "export_error_invalid_option": "The export request is not "
                                       "valid.",
        # 2.15.0: the math counts of the export returns (the editor's
        # status and the export page's table); the reason words ride
        # the engine's own closed vocabulary
        "math_rendered": "Math rendered",
        "math_not_rendered": "Math not rendered",
        "math_reason_unsupported_command": "Unsupported command "
                                           "(unsupported_command)",
        "math_reason_unsupported_environment": "Unsupported environment "
                                               "(unsupported_environment)",
        "math_reason_unbalanced": "Unbalanced delimiters (unbalanced)",
        "math_reason_empty": "Empty math (empty)",
        # v2.16.0: the embed expansion states (the export site lane's
        # result table, and the editor's status when the engine return
        # carries them).  The generic prefix rides both lanes.
        "embed_expand_expanded": "Expanded embeds (expanded)",
        "embed_expand_cycle": "Cyclic embeds (cycle)",
        "embed_expand_depth_limit": "Embeds past the depth limit "
                                    "(depth_limit)",
        "embed_expand_fragment_missing": "Embeds with a missing fragment "
                                         "(fragment_missing)",
        # v2.23.0: the footnote draw choice (the editor's export panel,
        # the export page's site and book lanes, the slides page) and
        # the footnote counts of the export returns.  The count names
        # are one set for every lane, and the words in parentheses are
        # the engine's own return keys.
        "footnotes_draw_cb": "Draw the footnotes",
        "footnotes_draw_tooltip":
            "Draws the [^id] footnotes into the export: the referenced "
            "definitions gather, numbered, at the end of the file, and "
            "the counts ride the result.",
        "footnote_rendered": "Footnotes drawn (rendered)",
        "footnote_undefined": "Markers without a definition (undefined)",
        "footnote_unused": "Definitions without a marker (unused)",
        # v2.27.0: the color-coding, the paper and the orientation
        # choices on the export lanes (the export page's site and book
        # lanes, the slides page, the editor's export panel), the
        # book's author, description and cover, and the color-coding
        # and cover rows of the export returns.  The choice words ride
        # the engine's own EXPORT_HIGHLIGHT / EXPORT_PAPER /
        # EXPORT_ORIENTATION; the per-word keys below are complete
        # against them, and the languages' words in the counts row are
        # the return's own words verbatim.
        "export_highlight_label": "Color coding",
        "export_highlight_tooltip": "Colors the written pages' code "
                                    "blocks (the engine's own "
                                    "choices).",
        "export_highlight_none": "No color coding",
        "export_highlight_syntax": "By syntax",
        "export_paper_label": "Paper",
        "export_paper_tooltip": "The paper size of the written pages' "
                                "print rules.",
        "export_paper_unspecified": "Unspecified",
        "export_paper_a4": "A4",
        "export_paper_a5": "A5",
        "export_paper_b5": "B5",
        "export_paper_letter": "Letter",
        "export_orientation_label": "Orientation",
        "export_orientation_tooltip": "The orientation of the written "
                                      "pages' print rules.",
        "export_orientation_unspecified": "Unspecified",
        "export_orientation_portrait": "Portrait",
        "export_orientation_landscape": "Landscape",
        "export_margin_label": "Margin",
        "export_margin_tooltip": "The margins of the written pages' "
                                 "print rules.",
        "export_margin_unspecified": "Unspecified",
        "export_margin_narrow": "Narrow",
        "export_margin_normal": "Normal",
        "export_margin_wide": "Wide",
        "export_epub_author_label": "Author",
        "export_epub_author_placeholder": "Empty hands no author",
        "export_epub_author_tooltip": "The book's author. An empty "
                                      "field hands the engine no "
                                      "author at all.",
        "export_epub_description_label": "Description",
        "export_epub_description_placeholder": "Empty hands no "
                                               "description",
        "export_epub_description_tooltip": "The book's description. An "
                                           "empty field hands the "
                                           "engine no description at "
                                           "all.",
        "export_epub_publisher_label": "Publisher",
        "export_epub_publisher_placeholder": "Empty hands no publisher",
        "export_epub_publisher_tooltip": "The book's publisher. An "
                                         "empty field hands the "
                                         "engine no publisher at "
                                         "all.",
        "export_epub_rights_label": "Rights",
        "export_epub_rights_placeholder": "Empty hands no rights",
        "export_epub_rights_tooltip": "The book's rights statement. An "
                                      "empty field hands the engine "
                                      "no rights at all.",
        "export_epub_cover_label": "Cover",
        "export_epub_cover_tooltip": "The book's cover image, picked "
                                     "from the vault's own png / jpg / "
                                     "jpeg / gif files.",
        "export_epub_cover_none": "None",
        "highlight_blocks": "Color coding",
        "highlight_blocks_value": "{n} block(s) ({langs})",
        "highlight_plain": "Plain blocks",
        "epub_cover": "Cover",
        "epub_cover_value": "{path} ({n} bytes)",
        "epub_cover_page_value": "{path} ({n} bytes), with a cover page",
        # 2.13.0: the editor's conversion (document <-> outline)
        "editor_convert_button": "Convert",
        "editor_convert_tooltip": "Converts the open note between the "
                                  "document and the outline shapes.",
        "editor_convert_to_outline_button": "Convert to outline",
        "editor_convert_to_document_button": "Convert to document",
        "editor_convert_shape_value": "Current shape: {shape}",
        "editor_convert_direction_value": "Direction: {frm} to {to}",
        "editor_convert_section_kept_shape": "The kept pieces and the "
                                             "shape changes",
        "editor_convert_output_label": "Converted text",
        "editor_convert_output_placeholder": "The converted text shows "
                                             "here. The original note "
                                             "stays as it is.",
        "editor_convert_roundtrip_value": "Round trip: {verdict}",
        "editor_convert_save_name_label": "New note name",
        "editor_convert_save_button": "Save as a new note",
        "editor_convert_save_tooltip": "Writes the converted text to a "
                                       "new note - the original note "
                                       "stays as it is.",
        "editor_convert_open_new_cb": "Open the new note after saving",
        "dialect_document": "document",
        "dialect_outline": "outline",
        "convert_kept_kept_as_text_fold_state": "Fold state "
                                                "(kept_as_text_fold_state)",
        "convert_kept_kept_as_text_block_id": "Block id "
                                              "(kept_as_text_block_id)",
        "convert_kept_kept_as_text_properties": "Properties "
                                                "(kept_as_text_properties)",
        "convert_kept_kept_as_text_frontmatter": "Frontmatter "
                                                 "(kept_as_text_frontmatter)",
        "convert_kept_kept_as_text_unsupported": "Unsupported part "
                                                 "(kept_as_text_unsupported)",
        "convert_shape_list_became_paragraphs": "Lists became "
                                                "paragraphs "
                                                "(list_became_paragraphs)",
        "convert_shape_ordered_list_became_bullets": "Ordered lists "
                                                     "became bullets "
                                                     "(ordered_list_became_bullets)",
        "convert_shape_lists_merged": "Lists merged (lists_merged)",
        "round_trip_same": "the same (same)",
        "round_trip_differs": "different (differs)",
        "convert_save_saved": "Saved as {name}.",
        "convert_save_exists": "A note with that name already exists. "
                               "Nothing was written.",
        "convert_save_invalid_name": "The name cannot be used for a "
                                     "note ({reason}).",
        "convert_error_input_not_found": "The note is not in the vault "
                                         "anymore.",
        "convert_error_not_a_directory": "The request is not a folder.",
        "convert_error_output_exists": "A note with that name already "
                                       "exists. Nothing was written.",
        "convert_error_dialect_mismatch": "The text is already in that "
                                          "shape.",
        "convert_error_already_in_target": "The text is already in the "
                                           "target shape.",
        "convert_error_read_failed": "The text cannot be read.",
        # 2.13.0: the export page (the vault-to-static-HTML lane)
        "export_site_tab": "Export site",
        "export_site_tip": "Writes the notes as one interlinked static "
                           "HTML site.",
        "export_site_vault_label": "Notes folder",
        "export_site_vault_placeholder": "The vault to export",
        "export_site_vault_tooltip": "The notes folder the site is "
                                     "built from.",
        "export_site_scope_all": "The whole vault",
        "export_site_scope_roots": "Follow from the roots",
        "export_site_roots_label": "Starting notes (one per line)",
        "export_site_roots_placeholder": "はじめに",
        "export_site_hops_label": "Hops",
        "export_site_hops_tooltip": "How many link steps the selection "
                                    "follows.",
        "export_site_direction_label": "Direction",
        "export_site_direction_tooltip": "The direction the selection "
                                         "follows.",
        "export_site_lang_label": "Language",
        "export_site_lang_tooltip": "The language of the site's own "
                                    "labels.",
        "export_site_frontmatter_cb": "Include the frontmatter",
        "export_site_attachments_cb": "Copy attachments",
        # v2.20.0: the shared selection parts (the connected component,
        # the where predicates and the exclude paths) - the same parts
        # the export epub lane and the pack page use
        "selection_component_cb": "Connected component only",
        "selection_component_tooltip": "Keep only the notes reachable "
                                       "from the roots through links.",
        "selection_where_label": "Conditions (one per line)",
        "selection_where_placeholder": "tag:t",
        "selection_where_tooltip": "One predicate per line. Every line "
                                   "must hold the engine's own form.",
        "selection_where_hint": "Available predicates: {words}.",
        "selection_exclude_label": "Exclude (one relative path per line)",
        "selection_exclude_placeholder": "dup1.md",
        "selection_exclude_tooltip": "One relative path per line. The "
                                      "listed notes leave the selection.",
        "export_site_confirm_button": "Check",
        "export_site_confirm_tooltip": "Runs the export into a "
                                       "temporary folder, shows the "
                                       "counts, and removes the folder "
                                       "- nothing stays.",
        "export_site_section_result": "The export's counts",
        "export_site_total_pages": "Pages",
        "export_site_total_attachments": "Attachments",
        "export_site_total_files": "Files",
        "export_site_manifest": "manifest_sha256",
        "export_site_link_resolved": "Resolved links (resolved)",
        "export_site_link_outside": "Links outside the selection "
                                    "(outside)",
        "export_site_link_broken": "Broken links (broken)",
        "export_site_link_ambiguous": "Ambiguous links (ambiguous)",
        "export_site_link_fragment_missing": "Missing headings "
                                             "(fragment_missing)",
        "export_site_embed_attached": "Attached embeds (attached)",
        "export_site_embed_unresolved": "Unresolved embeds "
                                        "(unresolved)",
        "export_site_status_preview_done": "The check ran in a "
                                           "temporary folder, which is "
                                           "gone now - nothing stayed "
                                           "behind.",
        "export_site_outdir_label": "Destination",
        "export_site_outdir_placeholder": "A folder outside the vault",
        "export_site_overwrite_cb": "Overwrite files with the same "
                                    "name",
        "export_site_math_cb": "Render the math (MathML)",
        "export_site_toc_cb": "Add a table of contents",
        "export_site_embeds_cb": "Expand note embeds",
        # v2.18.0: the theme names serve every export lane; the tag and
        # date page kinds ride the export page alone
        "export_theme_label": "Theme",
        "export_theme_tooltip": "The look of the written pages (the "
                                "engine's own themes).",
        "export_theme_default": "Standard",
        "export_theme_dark": "Dark",
        "export_theme_print": "Print",
        "export_site_tag_pages_cb": "Build the tag pages",
        "export_site_tag_pages_tooltip": "Writes one page per tag, "
                                         "listing the notes that carry "
                                         "it.",
        "export_site_date_pages_cb": "Build the date pages",
        "export_site_date_pages_tooltip": "Writes one page per date, "
                                          "listing the notes of that "
                                          "day.",
        "export_site_tag_pages": "Tag pages",
        "export_site_date_pages": "Date pages",
        "export_site_preview_stale": "The selection changed - run the "
                                     "check again to confirm the "
                                     "export.",
        "export_site_run_button": "Export",
        "export_site_run_tooltip": "Writes the site into the "
                                   "destination folder - this click "
                                   "only.",
        "export_site_open_out_button": "Open destination",
        "export_site_open_out_tooltip": "Opens the destination folder "
                                        "with the default app - on "
                                        "this click only.",
        "export_site_open_sitemap_button": "Open sitemap",
        "export_site_open_sitemap_tooltip": "Opens sitemap.html with "
                                            "the default app - on this "
                                            "click only.",
        "export_site_error_input_not_found": "The notes folder is not "
                                             "there anymore.",
        "export_site_error_not_a_directory": "The destination is not a "
                                             "folder.",
        "export_site_error_output_exists": "The destination already "
                                           "carries files with the "
                                           "same names. Nothing was "
                                           "written - turn on the "
                                           "overwrite or pick another "
                                           "folder.",
        "export_site_error_output_inside_vault": "The destination must "
                                                 "stay outside the "
                                                 "vault.",
        "export_site_error_output_collision": "Two pages would land on "
                                              "the same name. Nothing "
                                              "was written.",
        "export_site_error_invalid_arguments": "The export request is "
                                               "not valid.",
        "export_site_error_invalid_option": "The export request is "
                                            "not valid.",
        # v2.48.0: the graph items (the Sieve Notes 0.38.0 additions):
        # the backlinks list, the per-page neighborhood graph with its
        # depth, the whole-site graph page and the graph's color
        # choice (the color words' own names ride the Link Graph tab's
        # keys - the same words carry the same names).  The result's
        # own notices show above the result with their names; the
        # keys below are complete against the engine's own
        # EXPORT_SITE_NOTICE_WORDS.
        "export_site_backlinks_cb": "List the backlinks on each page",
        "export_site_backlinks_tooltip": "Each page lists the notes "
                                         "that link to it, under the "
                                         "body.",
        "export_site_localgraph_cb": "Draw a neighborhood graph on "
                                     "each page",
        "export_site_localgraph_tooltip": "Each page carries a small "
                                          "figure of the notes around "
                                          "it.",
        "export_site_localdepth_label": "Depth",
        "export_site_localdepth_tooltip": "How many link steps the "
                                          "neighborhood follows (1 to "
                                          "3). It picks up with the "
                                          "neighborhood graphs.",
        "export_site_graphpage_cb": "Write the whole-site graph page",
        "export_site_graphpage_tooltip": "Writes one graph.html that "
                                         "draws all the site's notes.",
        "export_site_graphcolor_label": "Graph color coding",
        "export_site_graphcolor_tooltip": "Colors the figure's notes "
                                          "by tag or folder. It picks "
                                          "up when one of the graph "
                                          "items is on.",
        # 2.51.0: the calendar items (the Sieve Notes 0.41.0 export
        # additions): the monthly calendar rides the date-pages choice
        # alone, and the due-task overlay rides the calendar choice
        # alone - the two rule lines name the reason a disabled item
        # cannot ride yet (the engine's own invalid_option, kept off
        # the screen).
        "export_site_calendar_cb": "Write the monthly calendar into "
                                   "the date pages",
        "export_site_calendar_tooltip": "The date pages carry a small "
                                        "month grid of that month's "
                                        "dated notes.",
        "export_site_tasks_cb": "Overlay the due tasks",
        "export_site_tasks_tooltip": "The calendar's days also carry "
                                     "the tasks that fall due that "
                                     "day.",
        "export_site_calendar_rule": "The monthly calendar needs the "
                                     "date pages choice - turn it on "
                                     "first.",
        "export_site_tasks_rule": "The due tasks need the monthly "
                                  "calendar choice - turn it on "
                                  "first.",
        "export_site_notice_graph_empty": "No notes to draw - "
                                          "graph.html was not written "
                                          "(graph_empty)",
        "export_site_manifest_same": "Exported. The manifest digest "
                                     "matches the check's.",
        "export_site_manifest_differs": "Exported, but the manifest "
                                        "digest differs from the "
                                        "check's.",
        "export_site_hint_vault_changed": "One likely reason: the vault "
                                          "changed after the check.",
        # v2.19.0: the export page's second format - the electronic
        # book (EPUB).  The vault, the selection, the language, the
        # frontmatter, the math render and the alias resolution are
        # the site's own words; the keys below carry the format row,
        # the book's title, the file destination, the book's result
        # rows and the refusal guidance only.
        "export_format_label": "Format",
        "export_format_tooltip": "What the page writes: the interlinked "
                                 "HTML site, or one electronic book "
                                 "(EPUB) file.",
        "export_format_site": "Site (HTML)",
        "export_format_epub": "Electronic book (EPUB)",
        "export_epub_title_label": "Book title",
        "export_epub_title_placeholder": "Empty keeps the engine's "
                                         "default",
        "export_epub_title_tooltip": "The book's title. An empty field "
                                     "hands the engine no title at "
                                     "all.",
        "export_epub_outfile_label": "Output file",
        "export_epub_outfile_placeholder": "notes.epub",
        "export_epub_browse_file": "Choose Output File...",
        "export_epub_chapters": "Chapters",
        "export_epub_attachments": "Attachments in the book",
        "export_epub_attachments_skipped": "Attachments left out",
        "export_epub_link_resolved": "Resolved links (resolved)",
        "export_epub_link_outside": "Links outside the selection "
                                    "(outside)",
        "export_epub_link_broken": "Broken links (broken)",
        "export_epub_link_ambiguous": "Ambiguous links (ambiguous)",
        "export_epub_link_fragment_missing": "Missing headings "
                                             "(fragment_missing)",
        "export_epub_embed_attached": "Attached embeds (attached)",
        "export_epub_embed_unresolved": "Unresolved embeds "
                                        "(unresolved)",
        "export_epub_sha256": "sha256",
        "export_epub_sha_same": "Exported. The book's sha256 matches "
                                "the check's.",
        "export_epub_sha_differs": "Exported, but the book's sha256 "
                                   "differs from the check's.",
        "export_epub_error_input_not_found": "The notes folder is not "
                                             "there anymore.",
        "export_epub_error_not_a_directory": "The vault to export is "
                                             "not a folder.",
        "export_epub_error_output_exists": "The output file already "
                                           "exists. Nothing was "
                                           "written - turn on the "
                                           "overwrite or pick another "
                                           "name.",
        "export_epub_error_output_inside_vault": "The output file "
                                                 "must stay outside "
                                                 "the vault.",
        "export_epub_error_output_collision": "Two chapters would "
                                              "land on the same "
                                              "name. Nothing was "
                                              "written.",
        "export_epub_error_invalid_arguments": "The export request "
                                               "is not valid.",
        "export_epub_error_invalid_option": "The export request is "
                                            "not valid.",
        # v2.16.0 (the slides page): the slide-deck export's words ride
        # the engine's own return values; the keys below carry the
        # page's own display strings and the refusal guidance only.
        "slides_tab": "Slides",
        "slides_tip": "Turn one note into a slide deck and open it in "
                      "the browser.",
        "slides_vault_label": "Vault",
        "slides_vault_placeholder": "Choose the notes folder",
        "slides_vault_tooltip": "The vault that holds the note to turn "
                                "into slides.",
        "slides_note_label": "Note",
        "slides_note_placeholder": "The note to turn into slides (e.g. "
                                   "deck or ideas/plan)",
        "slides_note_tooltip": "One note, by its relative path in the "
                               "vault (the .md suffix is optional).",
        "slides_split_label": "Split",
        "slides_split_tooltip": "How the note splits into slides: a "
                                "horizontal rule, a heading 1 or a "
                                "heading 2.",
        "slides_lang_label": "Language",
        "slides_lang_tooltip": "The language of the slide deck's own "
                               "labels.",
        "slides_attachments_cb": "Copy attachments",
        "slides_browser_button": "Check in browser",
        "slides_browser_tooltip": "Writes the slide deck into the tray's "
                                  "own store and opens it in the default "
                                  "browser - this click only.",
        "slides_section_result": "Result",
        "slides_outdir_label": "Destination",
        "slides_outdir_placeholder": "A folder outside the vault",
        "slides_alias_cb": "Rename to a different name",
        "slides_run_button": "Export",
        "slides_run_tooltip": "Writes the slide deck into the "
                              "destination folder - this click only.",
        "slides_open_out_button": "Open destination",
        "slides_open_out_tooltip": "Opens the destination folder with "
                                   "the default app - on this click "
                                   "only.",
        "slides_open_slides_button": "Open slides",
        "slides_open_slides_tooltip": "Opens the slide deck with the "
                                      "default app - on this click only.",
        "slides_status_browser_done": "The slide deck opened in the "
                                      "browser.",
        "slides_status_exported": "Exported.",
        "slides_count": "Slides",
        "slides_split": "Split",
        "slides_attachments": "Attachments",
        "slides_link_resolved": "Resolved links (resolved)",
        "slides_link_outside": "Links outside the vault (outside)",
        "slides_link_broken": "Broken links (broken)",
        "slides_link_ambiguous": "Ambiguous links (ambiguous)",
        "slides_link_fragment_missing": "Missing headings "
                                        "(fragment_missing)",
        "slides_embed_attached": "Attached embeds (attached)",
        "slides_embed_unresolved": "Unresolved embeds (unresolved)",
        "slides_path": "File",
        "slides_sha256": "sha256",
        # v2.18.0: the speaker-notes words ride the engine's own
        # EXPORT_SLIDES_SPEAKER_NOTES; the result rows carry the counts
        # and the notes file only when the return provides them
        "slides_speaker_label": "Speaker notes",
        "slides_speaker_tooltip": "How the slide's speaker callouts are "
                                  "treated: keep (they stay in the "
                                  "slides), hide (they leave the "
                                  "slides), split (the deck and the "
                                  "speaker notes come out as two "
                                  "files).",
        "slides_speaker_keep": "Keep",
        "slides_speaker_hide": "Hide",
        "slides_speaker_split": "Split into a notes file",
        "slides_speaker_with_notes": "Slides with speaker notes",
        "slides_speaker_notes": "Speaker notes",
        "slides_notes_path": "Speaker notes file",
        "slides_notes_sha256": "Speaker notes sha256",
        "slides_open_notes_button": "Open speaker notes",
        "slides_open_notes_tooltip": "Opens the written speaker notes "
                                     "file with the default app - on "
                                     "this click only.",
        "slides_error_input_not_found": "The notes folder or the note is "
                                        "not there.",
        "slides_error_not_a_directory": "The destination is not a "
                                        "folder.",
        "slides_error_output_inside_vault": "The destination must stay "
                                            "outside the vault.",
        "slides_error_output_exists": "The destination already carries "
                                      "a file with the same name. Nothing "
                                      "was written - turn on the rename "
                                      "or pick another folder.",
        "slides_error_empty_note": "The note has no content to split "
                                   "into slides.",
        "slides_error_invalid_option": "The export request is not "
                                       "valid.",
        # 2.49.0: the calendar tool words the engine 0.40.0 publishes
        # (the monthly calendar of the dated notes).  The tray carries
        # no calendar lane yet - the names ride the tool lanes' own
        # prefix, so the vocabulary watch keeps covering the family the
        # engine added after the floor.
        "calendar_error_bad_month": "The month's spelling is not "
                                    "right.",
        "calendar_error_input_not_found": "The input vault is not "
                                          "there.",
        "calendar_error_not_a_directory": "The input path is not a "
                                          "folder.",
        "calendar_error_output_exists": "The output file already "
                                        "exists.",
        "calendar_error_invalid_option": "The calendar request is not "
                                         "valid.",
        # 2.52.0: the year the engine 0.43.0 draws joins the same lane
        # (the yearly calendar's own word, named through the same
        # prefix)
        "calendar_error_bad_year": "The year's spelling is not right.",
        # 2.14.0 (the attachments page): the observation's words ride
        # the engine's own return values (the state words, the command
        # word); the keys below carry the page's own display strings
        # and the refusal guidance only.
        "attachments_tab": "Attachments",
        "attachments_tip": "See which notes use each attachment, which "
                           "sit unused and which share the same bytes.",
        "attachments_vault_label": "Vault",
        "attachments_vault_placeholder": "Choose the notes folder to "
                                         "observe",
        "attachments_vault_tooltip": "The vault whose attachments the "
                                     "page observes - nothing is read "
                                     "beyond the observation.",
        "attachments_run_button": "Observe",
        "attachments_run_tooltip": "Runs the attachments observation "
                                   "once, with the engine's own "
                                   "defaults.",
        "attachments_summary_title": "Summary",
        "attachments_filter_label": "Show:",
        "attachments_filter_all": "All",
        "attachments_filter_unreferenced": "Unused",
        "attachments_filter_referenced": "In use",
        "attachments_filter_duplicates": "Duplicates",
        "attachments_col_path": "Path",
        "attachments_col_bytes": "Bytes",
        "attachments_col_refs": "Referenced by",
        "attachments_col_state": "State",
        "attachments_col_sha256": "sha256",
        "attachments_total": "Attachments",
        "attachments_used": "In use",
        "attachments_unused": "Unused",
        "attachments_bytes": "Total bytes",
        "attachments_dup_groups": "Duplicate groups",
        "attachments_dup_files": "Files in duplicate groups",
        "attachments_empty": "No attachments in this vault.",
        "attachments_copy_button": "Copy path",
        "attachments_copy_tooltip": "Copies the selected row's "
                                    "vault-relative path.",
        "attachments_copy_done": "Copied.",
        "attachments_show_folder_button": "Show folder",
        "attachments_show_folder_tooltip": "Opens the selected row's "
                                           "folder - on this click only.",
        "attachments_save_button": "Save result",
        "attachments_save_tooltip": "Saves the engine's own return value "
                                    "as one JSON file (paths, counts, "
                                    "hashes).",
        "attachments_saved_status": "Saved the result JSON.",
        "attachments_error_input_not_found": "The folder does not "
                                              "exist. Check the vault "
                                              "input.",
        "attachments_error_not_a_directory": "The input is a file. "
                                             "Choose the notes folder "
                                             "itself.",
        "editor_attachments_button": "See this vault's attachments",
        "editor_attachments_tooltip": "Moves to the attachments page "
                                      "with this vault in its input - "
                                      "the observation runs on its own "
                                      "click there.",
        # 2.22.0 (the Probe page): the read-only observation reader.
        # The closed words ride the engine's own constants (the
        # word_display_key map builds these keys from them); the
        # completeness test pins both sides against the same constants.
        "probe_tab": "Measure response distribution",
        "probe_tip": "Read observation files and see, as tables, how "
                     "close they stay to the declared references.",
        "probe_desc": "Pick observation files and read, as tables, how "
                      "close the collected one-word answers stay to the "
                      "declared reference distributions. This page only "
                      "reads: it writes nothing and collects nothing.",
        "probe_obs_label": "Observation files",
        "probe_obs_tooltip": "One file per line. Compare, stability and "
                             "coverage use the first one; the series "
                             "takes every line in order.",
        "probe_obs_pick": "Pick files...",
        "probe_obs_clear": "Clear",
        "probe_refs_label": "Reference files",
        "probe_refs_tooltip": "One per line: name=file, or a bare path "
                              "whose name is the file's stem. Duplicate "
                              "names cannot run.",
        "probe_refs_pick": "Pick files...",
        "probe_refs_clear": "Clear",
        "probe_declare_label": "Declared reference",
        "probe_declare_tooltip": "The reference name declared as the "
                                 "comparison target in compare and "
                                 "series.",
        "probe_min_samples_label": "min_samples",
        "probe_min_samples_tooltip": "Empty keeps the engine's own "
                                     "default (no argument).",
        "probe_min_cells_label": "min_cells",
        "probe_min_cells_tooltip": "Empty keeps the engine's own "
                                   "default (no argument).",
        "probe_top_label": "top",
        "probe_top_tooltip": "Compare only: lists the cells with the "
                             "largest distance to the declared "
                             "reference. Empty passes nothing.",
        "probe_gaps_cb": "Add the room and the change",
        "probe_gaps_tooltip": "Series only: adds the room and its "
                              "change columns to the rows.",
        "probe_run_compare": "Compare",
        "probe_run_compare_tooltip": "Compares the observation with "
                                     "every reference and shows the "
                                     "nearest and the margin as tables.",
        "probe_run_stability": "Stability",
        "probe_run_stability_tooltip": "Measures each cell's answer "
                                       "noise without references.",
        "probe_run_coverage": "Unseen answers",
        "probe_run_coverage_tooltip": "Shows the share of each "
                                      "reference's answers the "
                                      "observation never produced.",
        "probe_run_series": "Series",
        "probe_run_series_tooltip": "Arranges several observations in "
                                    "order, one row each with the "
                                    "distance and the margin.",
        "probe_run_status": "{command}: exit code {n}",
        "probe_notice_too_few": "Too few samples to measure. Lowering "
                                "min_samples or min_cells may allow a "
                                "measurement.",
        "probe_need_observation": "Pick at least one observation file.",
        "probe_need_declare": "Pick the declared reference.",
        "probe_need_series": "The series needs two or more observation "
                             "files.",
        "probe_usage_error": "The call's shape is not valid. Check the "
                             "inputs.",
        "probe_summary_status": "Status",
        "probe_summary_nearest": "Nearest",
        "probe_summary_margin": "Margin word",
        "probe_summary_margin_value": "Margin value",
        "probe_summary_next": "Next reference",
        "probe_summary_next_distance": "Next distance",
        "probe_summary_s_obs": "s_obs",
        "probe_summary_common_cells": "Common cells",
        "probe_summary_noise": "Noise",
        "probe_table_references": "Per reference",
        "probe_table_per_cell": "Per cell",
        "probe_table_top_cells": "Cells with the largest distance",
        "probe_table_rows": "Series rows",
        "probe_col_item": "Item",
        "probe_col_value": "Value",
        "probe_col_name": "Name",
        "probe_col_rank": "Rank",
        "probe_col_distance": "Distance",
        "probe_col_s_ref": "s_ref",
        "probe_col_cell": "Cell",
        "probe_col_noise_obs": "noise_obs",
        "probe_col_contribution": "Contribution",
        "probe_col_samples": "Samples",
        "probe_col_distinct": "Distinct",
        "probe_col_mode_share": "Mode share",
        "probe_col_noise": "Noise",
        "probe_col_unseen_samples": "Unseen answers",
        "probe_col_unseen_share": "Unseen share",
        "probe_col_unseen": "Unseen",
        "probe_col_share": "Share",
        "probe_col_index": "Index",
        "probe_col_file": "File",
        "probe_col_label": "Label",
        "probe_col_collected_on": "Collected on",
        "probe_col_status": "Status",
        "probe_col_nearest": "Nearest",
        "probe_col_margin": "Margin word",
        "probe_col_margin_value": "Margin value",
        "probe_col_s_obs": "s_obs",
        "probe_col_room": "Room",
        "probe_col_room_change": "Room change",
        "probe_status_within_noise_allowance": "Within the noise "
                                               "allowance",
        "probe_status_beyond_noise_allowance": "Beyond the noise "
                                               "allowance",
        "probe_status_measured": "Measured",
        "probe_status_too_few_samples": "Too few samples",
        "probe_nearest_nearest_is_declared": "The declared reference "
                                             "is the nearest",
        "probe_nearest_nearest_is_other": "Another reference is the "
                                          "nearest",
        "probe_margin_declared_separated": "Separated from the "
                                           "declared reference",
        "probe_margin_confusable": "Confusable",
        "probe_margin_other_separated": "Separated from another "
                                        "reference",
        "probe_error_unreadable_file": "The file could not be read. "
                                       "Check the path.",
        "probe_error_not_json": "Not JSON. Check the file's format.",
        "probe_error_not_object": "The JSON shape is wrong (not an "
                                  "object).",
        "probe_error_probe_version_mismatch": "The file's "
                                              "probe_obs_version does "
                                              "not match.",
        "probe_error_unknown_top_key": "The file carries an unknown "
                                       "top-level key.",
        "probe_error_missing_top_key": "A required top-level key is "
                                       "missing.",
        "probe_error_meta_not_object": "meta is not an object.",
        "probe_error_unknown_meta_key": "meta carries an unknown key.",
        "probe_error_meta_value_not_string": "A meta value is not a "
                                             "string.",
        "probe_error_samples_not_list": "samples is not a list.",
        "probe_error_sample_entry_not_object": "A samples entry is not "
                                               "an object.",
        "probe_error_unknown_sample_key": "A samples entry carries an "
                                          "unknown key.",
        "probe_error_cell_not_string": "A cell name is not a string.",
        "probe_error_sample_not_integer": "A sample number is not an "
                                          "integer.",
        "probe_error_answer_not_string": "An answer is not a string.",
        "probe_error_sample_sequence_duplicate": "A sample number is "
                                                 "duplicated.",
        "probe_error_sample_sequence_gap": "The sample numbers have a "
                                           "gap.",
        "probe_error_missing_reference": "No reference file. Write at "
                                         "least one line.",
        "probe_error_duplicate_reference_name": "A reference name is "
                                                "duplicated. Give the "
                                                "names different "
                                                "values.",
        "probe_error_invalid_reference_spec": "A reference line's "
                                              "shape is wrong "
                                              "(name=file).",
        "probe_error_declared_not_in_references": "The declared name "
                                                  "is not among the "
                                                  "references.",
        "probe_error_invalid_threshold": "A threshold value is not "
                                         "valid.",
        # 2.29.0 (the Tidy PDF page): the split, the merge and the
        # rotate of PDF files.  The refusal words ride the pdf
        # module's own constants (the word_display_key map builds
        # these keys from them); the completeness test pins both
        # sides against the same constants.
        "pdf_tab": "Tidy PDF",
        "pdf_tip": "Split, merge and rotate PDF files into a folder "
                   "you pick.",
        "pdf_desc": "Pick the PDF files and the output folder. The "
                    "split writes one file per page range or per page "
                    "count, the merge joins the listed order into one "
                    "file, the rotate turns the picked pages by 90, "
                    "180 or 270 degrees. The originals are never "
                    "modified, and an output name that already exists "
                    "writes nothing.",
        "pdf_op_label": "Operation",
        "pdf_op_split": "Split",
        "pdf_op_merge": "Merge",
        "pdf_op_rotate": "Rotate",
        "pdf_input_label": "PDF file",
        "pdf_input_tooltip": "The file the operation reads. The "
                             "original stays untouched.",
        "pdf_input_pick": "Choose PDF...",
        "pdf_input_clear": "Clear",
        "pdf_input_filter": "PDF files (*.pdf)",
        "pdf_output_label": "Output folder",
        "pdf_output_tooltip": "Every written file lands here.",
        "pdf_output_pick": "Choose folder...",
        "pdf_split_mode_label": "Cut by",
        "pdf_split_mode_ranges": "Page ranges",
        "pdf_split_mode_n": "Pages per file",
        "pdf_ranges_label": "Page ranges",
        "pdf_ranges_tooltip": "One output per range: 1-2,3-5 writes "
                              "two files.",
        "pdf_n_label": "Pages per file",
        "pdf_n_tooltip": "One file per chunk; the last one may be "
                         "shorter.",
        "pdf_merge_files_label": "PDF files, in order",
        "pdf_merge_files_tooltip": "Joined top to bottom in the "
                                   "listed order.",
        "pdf_merge_pick": "Add PDFs...",
        "pdf_merge_up": "Up",
        "pdf_merge_down": "Down",
        "pdf_merge_remove": "Remove",
        "pdf_merge_clear": "Clear",
        "pdf_merge_name_label": "Output name",
        "pdf_merge_name_tooltip": "The merged file's name. .pdf is "
                                  "added when missing.",
        "pdf_rotate_pages_label": "Pages",
        "pdf_rotate_pages_tooltip": "The pages to turn: 1-3,5. Empty "
                                    "turns every page.",
        "pdf_angle_label": "Angle",
        "pdf_angle_value": "{n}°",
        "pdf_run": "Run",
        "pdf_run_tooltip": "Writes the outputs into the chosen folder "
                           "at once.",
        "pdf_status_wrote": "Wrote {n} files.",
        "pdf_need_input": "Pick a PDF file.",
        "pdf_need_output": "Pick the output folder.",
        "pdf_need_merge_files": "Add the PDF files to join.",
        "pdf_need_name": "Write the output name.",
        "pdf_col_file": "File",
        "pdf_col_pages": "Pages",
        "pdf_col_sha256": "sha256",
        "pdf_error_encrypted": "The PDF is encrypted. Encrypted files "
                               "are not handled.",
        "pdf_error_unreadable": "The PDF could not be read.",
        "pdf_error_range_syntax": "The page ranges' shape is not "
                                  "valid. Write 1-2,3-5.",
        "pdf_error_range_out_of_bounds": "A page number is outside "
                                         "the file's pages.",
        "pdf_error_range_empty": "The page ranges are empty.",
        "pdf_error_exists": "An output name already exists. Nothing "
                            "was written.",
        # 2.30.0 (the Scratch Run page): the four runtimes, the closed
        # result words and the one notice.  The notice is the page's
        # whole promise: the code runs with the user's permissions and
        # nothing is stored - the page promises no containment of any
        # kind, so no other wording rides the page.
        "scratch_tab": "Scratch Run",
        "scratch_tip": "Run a snippet of your own code in the language "
                       "you pick.",
        "scratch_desc": "Paste a snippet, pick the language and the "
                        "timeout, and run it. The run leaves no "
                        "history: nothing about a run - the code "
                        "included - is stored.",
        "scratch_guard": "Your code runs with your permissions. Run "
                         "only your own code.",
        "scratch_lang_python": "Python",
        "scratch_lang_node": "JavaScript (Node.js)",
        "scratch_lang_c": "C",
        "scratch_lang_c++": "C++",
        "scratch_lang_label": "Language",
        "scratch_timeout_label": "Timeout",
        "scratch_timeout_value": "{n} s",
        "scratch_run": "Run",
        "scratch_run_tooltip": "Runs the code once in a fresh temp "
                               "folder; the folder is removed when the "
                               "run ends.",
        "scratch_stop": "Stop",
        "scratch_stop_tooltip": "Stops the run and its whole process "
                                "tree.",
        "scratch_code_label": "Code",
        "scratch_stdin_label": "Standard input",
        "scratch_stdout_label": "Standard output",
        "scratch_stderr_label": "Standard error",
        "scratch_word_ok": "ok",
        "scratch_word_exit_nonzero": "exit nonzero",
        "scratch_word_timeout": "timeout",
        "scratch_word_compile_failed": "compile failed",
        "scratch_word_runtime_missing": "runtime missing",
        "scratch_reason_missing": "not found",
        "scratch_result_exit_code": "exit code {n}",
        "scratch_result_bundled": "the app's own Python (no system "
                                  "Python found)",
        "scratch_result_dropped_out": "discarded: standard output "
                                      "{n} B",
        "scratch_result_dropped_err": "discarded: standard error {n} B",
        # 2.31.0 (the Page Images & OCR page): the two operations, the
        # closed refusal words and the route words.  The refusal words
        # ride the ocr module's own constants (the word_display_key map
        # builds these keys from them); the page-range words ride the
        # pdf module's keys above.  The recognition sentences promise
        # no accuracy: the results are observations.
        "ocr_tab": "Page Images & OCR",
        "ocr_tip": "Turn PDF pages into PNG images and read the text "
                   "of pages and images with the OS's own recognition.",
        "ocr_desc": "Pick the input file and the output folder. The "
                    "page images operation writes one PNG per written "
                    "page (75, 150, 200 or 300 dpi), the text operation "
                    "writes one UTF-8 text file per page with the OS "
                    "standard text recognition. The recognition is an "
                    "observation: it can differ with the OS version "
                    "and its installed languages, and the page promises "
                    "no accuracy. The originals are never modified, and "
                    "an output name that already exists writes nothing.",
        "ocr_op_label": "Operation",
        "ocr_op_raster": "Page images",
        "ocr_op_text": "Text (OCR)",
        "ocr_input_label": "Input file",
        "ocr_input_tooltip": "The PDF or the image the operation "
                             "reads. The original stays untouched.",
        "ocr_input_pick": "Choose file...",
        "ocr_input_clear": "Clear",
        "ocr_filter_pdf": "PDF files (*.pdf)",
        "ocr_filter_any": "PDF and image files (*.pdf *.png *.jpg "
                          "*.jpeg)",
        "ocr_output_label": "Output folder",
        "ocr_output_tooltip": "Every written file lands here.",
        "ocr_output_pick": "Choose folder...",
        "ocr_ranges_label": "Page ranges",
        "ocr_ranges_tooltip": "The pages to read: 1-2,3. One output "
                              "per written page. An image input reads "
                              "no ranges.",
        "ocr_dpi_label": "Resolution",
        "ocr_dpi_value": "{n} dpi",
        "ocr_dpi_tooltip": "The page image's pixel density. 150 dpi is "
                           "the default.",
        "ocr_lang_label": "Language",
        "ocr_lang_tooltip": "The recognition languages the OS itself "
                            "carries.",
        "ocr_lang_refresh": "Refresh",
        "ocr_lang_refresh_tooltip": "Reads the language list from the "
                                    "OS again - the list changes when "
                                    "a language feature is added.",
        "ocr_run": "Run",
        "ocr_run_tooltip": "Writes the outputs into the chosen folder "
                           "at once.",
        "ocr_stop": "Stop",
        "ocr_stop_tooltip": "Stops the run and its whole process "
                            "tree.",
        "ocr_need_input": "Pick the input file.",
        "ocr_need_output": "Pick the output folder.",
        "ocr_need_language": "Pick the language: refresh the list "
                             "first.",
        "ocr_col_page": "Page",
        "ocr_col_dims": "Dimensions",
        "ocr_col_chars": "Characters",
        "ocr_col_sha256": "sha256",
        "ocr_word_os_unsupported": "This page does not work on this "
                                   "OS.",
        "ocr_word_runtime_missing": "The OS's text-recognition feature "
                                    "is not available on this "
                                    "machine.",
        "ocr_word_language_missing": "The chosen language is not in "
                                     "the OS's recognition languages.",
        "ocr_word_image_too_large": "The image is larger than the OS's "
                                    "OCR limit (10,000 pixels on "
                                    "Windows).",
        "ocr_word_encrypted": "The PDF is encrypted. Encrypted files "
                              "are not handled.",
        "ocr_word_unreadable": "The PDF could not be read.",
        "ocr_word_exists": "An output name already exists. Nothing "
                           "was written.",
        "ocr_word_failed": "The run failed or was stopped. Nothing "
                           "was written.",
        "ocr_route_vision_swift": "vision-swift",
        "ocr_route_vision_jxa": "vision-jxa",
        "ocr_route_winrt": "winrt",
        "ocr_notice_os_unsupported": "Not available on this OS: there "
                                     "is no standard raster or "
                                     "text-recognition route.",
        "ocr_notice_language_missing": "Japanese is not in the OS's "
                                       "recognition language list, so "
                                       "it cannot be picked.",
        "ocr_notice_windows_ja": "Adding the Japanese OCR language "
                                 "feature in Windows' settings makes "
                                 "it usable.",
        # 2.32.0 (the manual page)
        "manual_tab": "Manual",
        "manual_tip": "Read what each screen can do and how to read its "
                      "results, offline inside the app.",
        "manual_search_placeholder": "Search the chapters",
        "manual_search_empty": "No chapter carries that word.",
        "manual_lang_notice": "The manual is available in Japanese.",
        "manual_jump_tip": "Open this page's manual",
        "manual_load_failed": "The manual chapters could not be read.",
        # 2.34.0 (the quick-jump palette)
        "palette_menu_action": "Quick jump...",
        "palette_title": "Quick jump",
        "palette_placeholder": "Jump to a page, a manual chapter, a note",
        "palette_kind_page": "page",
        "palette_kind_chapter": "manual",
        "palette_kind_note": "note",
        "palette_not_found": "No matching item",
        # 2.36.0 (the help page)
        "help_tab": "Help",
        "help_tip": "Find a screen by what you want to do, and reach the "
                    "manual's sections through a typed question.",
        "help_intents_caption": "Find it by what you want to do",
        "help_search_placeholder": "Type what you want to do and press "
                                   "Enter",
        "help_search_button": "Search",
        "help_results_caption": "Sections found in the manual",
        "help_not_found": "Nothing matched. Pick a card below, or look "
                          "through the manual's chapter list.",
        "help_open_chapter": "Open this chapter",
        "help_open_page": "Go to this page",
        # 2.39.0 (the Compare Versions page): the two versions line up
        # and every change carries the tags the engine returned.  The
        # sentence texts stay on this screen and in the saved JSON;
        # the record keeps the counts and the two hashes only.
        "compare_versions_tab": "Compare Versions",
        "compare_versions_tip": "Line up two versions of a document and "
                                "see which sentences changed, with the "
                                "kind of each change.",
        "compare_versions_desc": "Pick the old and the new version (a "
                                 ".txt, .md, Word .docx or ODT .odt "
                                 "file, or a folder of them) and run the "
                                 "comparison. The tags are the engine's "
                                 "observations, not judgments.",
        "compare_versions_old_label": "Old version",
        "compare_versions_new_label": "New version",
        "compare_versions_old_tooltip": "The old version: one .txt, .md, "
                                        ".docx or .odt file, or a folder "
                                        "of them.",
        "compare_versions_new_tooltip": "The new version: one .txt, .md, "
                                        ".docx or .odt file, or a folder "
                                        "of them.",
        "compare_versions_pick_file": "Choose a file...",
        "compare_versions_pick_folder": "Choose a folder...",
        "compare_versions_lang_label": "Language",
        "compare_versions_lang_auto": "Auto",
        "compare_versions_lang_ja": "Japanese",
        "compare_versions_lang_en": "English",
        "compare_versions_lang_tooltip": "The engine's language profile. "
                                         "Auto resolves it from the text "
                                         "itself.",
        "compare_versions_order_label": "Order",
        "compare_versions_order_position": "Position in the new document",
        "compare_versions_order_density": "Most tags first",
        "compare_versions_order_tooltip": "The review list's order. The "
                                          "position order keeps the new "
                                          "document's order.",
        "compare_versions_run": "Run",
        "compare_versions_run_tooltip": "Compare the two versions.",
        "compare_versions_status_placeholder": "Pick the two versions and "
                                               "run the comparison.",
        "compare_versions_done": "Done.",
        "compare_versions_count_caption": "Changes",
        "compare_versions_count_replaced": "Replaced",
        "compare_versions_count_added": "Added",
        "compare_versions_count_removed": "Removed",
        "compare_versions_count_moved": "Moved",
        "compare_versions_count_unchanged": "Unchanged",
        "compare_versions_count_files_added": "Files added",
        "compare_versions_count_files_removed": "Files removed",
        "compare_versions_kind_replaced": "Replaced",
        "compare_versions_kind_added": "Added",
        "compare_versions_kind_removed": "Removed",
        "compare_versions_kind_moved": "Moved",
        "compare_versions_tag_number_changed": "Number changed",
        "compare_versions_tag_date_changed": "Date changed",
        "compare_versions_tag_polarity_flipped": "Affirmative and negative "
                                                 "swapped",
        "compare_versions_tag_quantifier_changed": "Universal word changed",
        "compare_versions_tag_citation_changed": "Citation changed",
        "compare_versions_tag_parenthetical_changed": "Parenthetical "
                                                      "changed",
        "compare_versions_tag_heading_changed": "Heading changed",
        "compare_versions_tag_normalization_only": "Formatting only",
        "compare_versions_tag_added_sentence": "Sentence added",
        "compare_versions_tag_removed_sentence": "Sentence removed",
        "compare_versions_queue_caption": "Review list",
        "compare_versions_queue_empty": "The comparison found no changes "
                                        "to review.",
        "compare_versions_col_seq": "No.",
        "compare_versions_col_kind": "Kind",
        "compare_versions_col_tags": "Tags",
        "compare_versions_col_old": "Old sentence",
        "compare_versions_col_new": "New sentence",
        "compare_versions_col_status": "Status",
        "compare_versions_status_pending": "Pending",
        "compare_versions_status_checked": "Checked",
        "compare_versions_details_caption": "Details",
        "compare_versions_detail_old": "Old",
        "compare_versions_detail_new": "New",
        "compare_versions_detail_removed": "Removed values",
        "compare_versions_detail_added": "Added values",
        "compare_versions_review_caption": "Review the selected change",
        "compare_versions_memo_label": "Memo",
        "compare_versions_memo_placeholder": "A memo rides the sentence's "
                                             "hash to the next comparison.",
        "compare_versions_review_saved": "The review state is saved.",
        "compare_versions_load_review": "Load a review record...",
        "compare_versions_load_review_tooltip": "Load a review-state file "
                                                "or a confirmation record; "
                                                "the loaded sentences arrive "
                                                "in their saved state.",
        "compare_versions_review_loaded": "Loaded %d review entries.",
        "compare_versions_review_filter": "Review records (*.json)",
        "compare_versions_export": "Save JSON...",
        "compare_versions_export_tooltip": "Save the engine's JSON, the "
                                           "sentence texts included.",
        "compare_versions_export_filter": "JSON files (*.json)",
        "compare_versions_saved": "Saved: %s",
        "compare_versions_missing_input": "Pick both the old and the new "
                                          "version.",
        "compare_versions_note": "No tag does not mean no change.",
        # 2.46.0: the document inputs (the Word and the ODT files ride
        # the engine's own extraction - the skipped kinds and the
        # error words are the engine's own closed vocabulary, one name
        # each) and the one-file HTML report the engine's own
        # --html-file lane writes
        "compare_versions_file_filter": "Documents (*.txt *.md "
                                        "*.docx *.odt)",
        "compare_versions_doc_skipped_label": "Skipped elements",
        "compare_versions_doc_skip_images": "Images",
        "compare_versions_doc_skip_math": "Math",
        "compare_versions_doc_skip_headers_footers": "Headers and "
                                                     "footers",
        "compare_versions_doc_skip_footnotes": "Footnotes",
        "compare_versions_doc_skip_comments": "Comments",
        "compare_versions_doc_skip_tracked_deletions": "Tracked "
                                                       "deletions",
        "compare_versions_doc_error_not_zip": "Not a Word or ODT file",
        "compare_versions_doc_error_no_body_xml": "The document "
                                                  "carries no body "
                                                  "part",
        "compare_versions_doc_error_bad_xml": "The document body does "
                                              "not read",
        "compare_versions_doc_error_too_large": "The document is too "
                                                "large",
        "compare_versions_html": "Save HTML...",
        "compare_versions_html_tooltip": "Save the engine's one-file "
                                         "HTML report (no outside "
                                         "reads).",
        "compare_versions_html_filter": "HTML files (*.html)",
        "compare_versions_html_exists": "An output name already "
                                        "exists. Nothing was written.",
        "compare_versions_html_failed": "The HTML could not be "
                                        "written.",
        # 2.40.0 (the property features): the editor's property panel
        # shows the note's frontmatter as typed inputs, the Explore
        # notes page observes the vault's keys, values and tags, and
        # the bulk changes run the engine's plan before the apply.
        # The values stay on the screens; the history keeps the key
        # names, the operation kinds and the counts only.
        "props_pane_title": "Properties",
        "props_pane_no_note": "Open a note to see its properties.",
        "props_pane_empty": "This note carries no properties yet.",
        "props_add_caption": "Add a property",
        "props_add_key_placeholder": "Key",
        "props_add_type_label": "Type",
        "props_add_button": "Add",
        "props_remove_button": "Remove",
        "props_remove_tooltip": "Removes this key from the note "
                                "(one undo step).",
        "props_required_mark": "required",
        "props_read_only_note": "This shape cannot be edited here. Edit "
                                "it in the note editor.",
        "props_menu_action": "Property panel",
        "props_menu_action_tooltip": "Shows the note's properties beside "
                                     "the editor.",
        "props_diff_button": "Preview the property diff",
        "props_diff_caption": "Property diff",
        "props_diff_none": "The property region has no difference.",
        "props_diff_before": "Before",
        "props_diff_after": "After",
        "props_finding_property_missing_required": "The required key "
                                                   "{name} is missing.",
        "props_finding_property_type_mismatch": "{name} is not the type "
                                                "the definition declares.",
        "props_finding_property_value_not_allowed": "{name} carries a "
                                                    "value outside the "
                                                    "allowed choices.",
        "props_finding_property_key_variant": "{name} has a spelling "
                                              "variant.",
        "props_reject_not_editable": "This key cannot be edited here.",
        "props_reject_type_mismatch": "The value does not fit this "
                                      "key's shape.",
        "props_reject_no_properties": "The note carries no property "
                                      "region.",
        "props_reject_key_exists": "A key with that name already exists.",
        "props_reject_key_missing": "That key is not in this note.",
        "props_reject_invalid_option": "The value does not fit the "
                                       "chosen type.",
        "editor_template_props_memo": "Memo",
        "editor_template_props_meeting": "Meeting",
        "editor_template_props_reading": "Reading",
        "editor_template_props_daily": "Daily report",
        "explore_notes_tab": "Explore notes",
        "explore_notes_tip": "Searches the vault's files, properties and "
                             "tags, and changes properties in bulk.",
        "explore_notes_desc": "Pick the notes folder. Files narrows the "
                              "tree by path, tag or property; Properties "
                              "lists the keys and their values; Tags "
                              "lists the tags. A note opens in the write "
                              "screen with a double-click.",
        "explore_vault_label": "Notes folder",
        "explore_pick_folder": "Choose a folder...",
        "explore_reload": "Reload",
        "explore_empty_vault": "Choose a notes folder.",
        "explore_files_tab": "Files",
        "explore_properties_tab": "Properties",
        "explore_tags_tab": "Tags",
        "explore_search_placeholder": "Path or file name",
        "explore_tag_filter_label": "Tag",
        "explore_property_filter_label": "Property (KEY=VALUE)",
        "explore_filter_apply": "Narrow",
        "explore_filter_clear": "Clear",
        "explore_tree_empty": "No note matches.",
        "explore_filter_bad": "The condition does not parse: {reason}",
        "explore_open_note_tooltip": "Double-click opens the note in the "
                                     "write screen.",
        "explore_keys_caption": "Keys",
        "explore_col_key": "Key",
        "explore_col_notes": "Notes",
        "explore_col_types": "Types",
        "explore_col_variant": "Variant",
        "explore_col_description": "Description",
        "explore_variant_mark": "variant",
        "explore_values_caption": "Values of {key_name}",
        "explore_col_value": "Value",
        "explore_values_more": "More ({count})",
        "explore_values_expand": "Show all",
        "explore_matched_caption": "Notes with this value",
        "explore_variant_caption": "The spellings {names}",
        "explore_pick_key_first": "Pick a key first.",
        "explore_tags_caption": "Tags",
        "explore_col_tag": "Tag",
        "explore_col_occurrences": "Occurrences",
        "explore_tag_variants_caption": "Tag spelling variants",
        "explore_no_tags": "No tag in this vault.",
        "explore_bulk_caption": "Bulk changes",
        "explore_bulk_action_label": "Operation",
        "explore_bulk_action_rename_key": "Rename the key",
        "explore_bulk_action_replace_value": "Replace the value",
        "explore_bulk_action_remove_key": "Remove the key",
        "explore_bulk_action_list_add": "Add to the list",
        "explore_bulk_action_list_remove": "Remove from the list",
        "explore_bulk_value_label": "Value",
        "explore_bulk_new_key_label": "New key",
        "explore_bulk_new_value_label": "New value",
        "explore_bulk_targets_caption": "Notes to change (all the "
                                        "matching notes are checked)",
        "explore_bulk_plan": "Preview the plan",
        "explore_bulk_apply": "Apply",
        "explore_bulk_undo": "Undo",
        "explore_bulk_plan_caption": "The plan",
        "explore_plan_changed": "Changed",
        "explore_plan_unchanged": "Unchanged",
        "explore_plan_rejected": "Refused",
        "explore_plan_counts": "Changed {changed} / Unchanged "
                               "{unchanged} / Refused {rejected}",
        "explore_plan_col_path": "Note",
        "explore_plan_col_before": "Before",
        "explore_plan_col_after": "After",
        "explore_plan_col_state": "State",
        "explore_reject_not_editable": "not editable",
        "explore_reject_type_mismatch": "type mismatch",
        "explore_reject_no_properties": "no properties",
        "explore_reject_key_exists": "the new key already exists",
        "explore_reject_key_missing": "the key is missing",
        "explore_reject_invalid_option": "wrong condition",
        "explore_reject_unsupported_encoding": "unsupported encoding",
        "explore_reject_too_large": "too large",
        "explore_reject_unreadable": "unreadable",
        "explore_reject_unencodable": "not writable in this encoding",
        "explore_reject_source_changed": "the file changed after the "
                                         "plan",
        "explore_reject_write_failed": "the write failed",
        "explore_reject_file_limit": "over the file limit",
        "explore_bulk_confirm": "Apply now? Changed {changed} / "
                                "Unchanged {unchanged} / Refused "
                                "{rejected}.",
        "explore_bulk_applied": "Applied. The undo log is kept in the "
                                "app's data folder.",
        "explore_bulk_undone": "Undone.",
        "explore_bulk_no_plan": "Preview the plan first.",
        "explore_bulk_blocked": "The apply stopped: {reason}",
        "explore_undo_none": "Nothing to undo.",
        # the 2.43.0 saved searches (the engine 0.32.0's own lanes)
        "explore_searches_tab": "Saved searches",
        "explore_search_col_name": "Name",
        "explore_search_col_count": "Notes",
        "explore_search_col_description": "Description",
        "explore_search_new": "New search",
        "explore_search_edit": "Edit",
        "explore_search_remove": "Remove",
        "explore_search_reload": "Reload",
        "explore_search_result_caption": "Search: {name} ({count})",
        "explore_search_broken": "The definition file does not read: "
                                 "{word}",
        "explore_search_broken_at": "The definition file does not read: "
                                    "{word} (search {search})",
        "explore_search_save_condition": "Save this condition...",
        "explore_search_save_caption": "Save the condition",
        "explore_search_name_label": "Name",
        "explore_search_description_label": "Description (up to 200 "
                                            "characters)",
        "explore_search_predicates_label": "Conditions (one per line; "
                                           "several lines join with AND)",
        "explore_search_empty_name": "Type a name.",
        "explore_search_replace_confirm": "A search of this name exists. "
                                          "Replace it?",
        "explore_search_save_preview": "Adds {added} / changes {changed} "
                                       "/ removes {removed}",
        "explore_search_saved": "Saved.",
        "explore_search_renamed": "Renamed.",
        "explore_search_edit_caption": "Edit the search",
        "explore_search_line_bad": "Line {line}: {reason}",
        "explore_search_condition_bad": "A condition does not parse; the "
                                        "save stays off.",
        "explore_search_remove_confirm": "Remove this search? No undo "
                                         "record is kept - saving the same "
                                         "condition again restores it.",
        "explore_search_removed": "Removed.",
        "explore_bulk_targets_mode_condition": "The current condition",
        "explore_bulk_targets_mode_search": "A saved search",
        "explore_bulk_search_label": "Search",
        "explore_search_pick": "Pick a search.",
        "explore_bulk_action_search_save": "Save a search",
        "explore_bulk_action_search_edit": "Edit a search",
        "explore_bulk_action_search_remove": "Remove a search",
        "explore_bulk_action_search_rename": "Rename a search",
        # the 2.44.0 note tables (the engine 0.33.0's own view lanes)
        "explore_tables_tab": "Note tables",
        "explore_table_col_name": "Name",
        "explore_table_col_rows": "Rows",
        "explore_table_col_columns": "Columns",
        "explore_table_col_description": "Description",
        "explore_table_new": "New table",
        "explore_table_edit": "Edit",
        "explore_table_remove": "Remove",
        "explore_table_export": "Export...",
        "explore_table_reload": "Reload",
        "explore_table_caption": "Table: {name} ({count} rows)",
        "explore_table_truncated": "Over 5000 rows; the table "
                                   "carries the first 5000.",
        "explore_table_broken": "The definition file does not read: "
                                "{word}",
        "explore_table_broken_at": "The definition file does not read: "
                                   "{word} (table {view})",
        "explore_table_pick": "Pick a table.",
        "explore_table_edit_caption": "Edit the table",
        "explore_table_name_label": "Name",
        "explore_table_description_label": "Description (up to 200 "
                                           "characters)",
        "explore_table_source_label": "Source search",
        "explore_table_source_none": "All notes",
        "explore_table_columns_label": "Columns",
        "explore_table_column_add": "Add",
        "explore_table_column_up": "Up",
        "explore_table_column_down": "Down",
        "explore_table_column_out": "Out",
        "explore_table_sort_label": "Sort",
        "explore_table_sort_none": "None",
        "explore_table_sort_asc": "Ascending",
        "explore_table_sort_desc": "Descending",
        "explore_table_replace_confirm": "A table of this name exists. "
                                         "Replace it?",
        "explore_table_saved": "Saved.",
        "explore_table_renamed": "Renamed.",
        "explore_table_removed": "Removed.",
        "explore_table_remove_confirm": "Remove this table? No undo "
                                        "record is kept. Saving the "
                                        "same content again brings it "
                                        "back.",
        "explore_table_export_caption": "Export the table",
        "explore_table_format_label": "Format",
        "explore_table_path_label": "Save to",
        "explore_table_browse": "Browse...",
        "explore_table_exported": "Exported {count} rows.",
        "explore_search_to_table": "Make a table",
        "explore_table_default_name": "{name} table",
        # the engine 0.33.0 view words (the listing's cells and the
        # dialogs read the engine's own VIEW_ERROR_WORDS)
        "view_error_bad_json": "The definition file does not read "
                               "(bad_json)",
        "view_error_bad_schema": "The definition file's shape is not "
                                 "right (bad_schema)",
        "view_error_bad_name": "The name's spelling is not right "
                               "(bad_name)",
        "view_error_duplicate_name": "The same name twice "
                                     "(duplicate_name)",
        "view_error_bad_columns": "The columns' shape is not right "
                                  "(bad_columns)",
        "view_error_bad_column": "A column does not read (bad_column)",
        "view_error_bad_sort": "The sort does not read (bad_sort)",
        "view_error_bad_where": "The conditions' shape is not right "
                                "(bad_where)",
        "view_error_bad_predicate": "The condition does not read "
                                    "(bad_predicate)",
        "view_error_unknown_search": "A search of this name is not "
                                     "saved (unknown_search)",
        "view_error_too_many": "Over the limit (too_many)",
        "view_error_name_not_found": "No table of this name "
                                     "(name_not_found)",
        # the engine 0.33.0 view column forms (the dialogs read the
        # engine's own VIEW_COLUMN_FORMS; a property column names the
        # key with the screen's own template)
        "view_column_name": "Name",
        "view_column_path": "Path",
        "view_column_tags": "Tags",
        "view_column_links_out": "Links out",
        "view_column_links_in": "Links in",
        "view_column_property": "Property: {name}",
        "notes_check_views": "Note tables",
        "notes_check_views_tooltip": "Adds the note tables' own "
                                     "defects and the zero-match "
                                     "tables to the diagnose counts "
                                     "and findings.",
        "explore_def_edit": "Edit definitions...",
        "explore_def_caption": "Key definitions",
        "explore_def_col_key": "Key",
        "explore_def_col_type": "Type",
        "explore_def_col_required": "Required",
        "explore_def_col_description": "Description",
        "explore_def_col_example": "Example",
        "explore_def_col_values": "Choices (comma separated)",
        "explore_def_add_row": "Add a key",
        "explore_def_remove_row": "Remove the selected key",
        "explore_def_save": "Save",
        "explore_def_bad": "The definition does not pass the engine's "
                           "check: {key_name} {reason}",
        "explore_def_reason_unreadable": "unreadable",
        "explore_def_reason_bad_json": "not valid JSON",
        "explore_def_reason_bad_schema": "the schema is wrong",
        "explore_def_reason_unknown_key": "an unknown attribute",
        "explore_def_reason_bad_type": "a wrong type",
        "explore_def_reason_bad_values": "wrong choices",
        "explore_def_reason_bad_required": "required is not true or "
                                           "false",
        "explore_def_reason_bad_text": "the description or the example "
                                       "is not text",
        "explore_def_diff_caption": "The file to write",
        "explore_def_diff_new": "The file does not exist yet; the whole "
                                "content is new.",
        "explore_def_saved": "Saved the definition file.",
        "props_history_caption": "Property operations",
        "props_history_col_ts": "Time",
        "props_history_col_vault": "Folder",
        "props_history_col_action": "Operation",
        "props_history_col_key": "Key",
        "props_history_col_changed": "Changed",
        "props_history_col_undo": "Undo",
        "props_history_undoable": "undoable",
        "props_history_undone": "undone",
        "props_history_none": "-",
        # 2.41.0 (the diagrams and the math): the preview draws the
        # mermaid fences as the engine's own SVG pictures - the text
        # color rides the sheet, the size rides the screen's scale -
        # and the formulas the engine's unicode conversion covers show
        # as their own characters.  The note rows under the figures
        # carry the kinds' names and the note lines only; the diagram
        # code and the formula bodies stay out of every list, every
        # record and the history.
        "editor_menu_insert": "Insert",
        "editor_menu_insert_diagram": "Diagram (flowchart)",
        "editor_menu_insert_state": "State diagram",
        "editor_menu_insert_chart": "Chart",
        "editor_menu_insert_gantt": "Gantt chart",
        "editor_menu_insert_er": "ER diagram",
        # 2.45.0: the three fences the engine 0.34.0 draws and the
        # vault's own canvas embed (the picker carries the `.canvas`
        # paths only)
        "editor_menu_insert_sequence": "Sequence diagram",
        "editor_menu_insert_mindmap": "Mind map",
        "editor_menu_insert_timeline": "Timeline",
        "editor_menu_insert_class": "Class diagram",
        "editor_menu_insert_journey": "Journey diagram",
        "editor_menu_insert_quadrant": "Quadrant chart",
        "editor_menu_insert_git": "Git graph",
        "editor_menu_insert_kanban": "Kanban",
        "editor_menu_insert_sankey": "Sankey diagram",
        "editor_menu_insert_xychart": "XY chart",
        # 2.55.0: the packet and the block fences the engine
        # 0.47.0 draws join the menu
        "editor_menu_insert_packet": "Packet diagram",
        "editor_menu_insert_block": "Block diagram",
        # 2.57.0: the radar fence the engine 0.49.0 draws joins
        # the menu
        "editor_menu_insert_radar": "Radar chart",
        # 2.58.0: the three fences the engines 0.50.0-0.52.0 draw join
        # the menu
        "editor_menu_insert_treemap": "Treemap",
        "editor_menu_insert_ishikawa": "Ishikawa diagram",
        "editor_menu_insert_treeview": "Tree view",
        "editor_menu_insert_canvas": "Canvas embed",
        "canvas_pick_title": "Pick a canvas",
        "canvas_pick_label": "The vault's .canvas files:",
        "canvas_pick_empty": "The vault carries no .canvas file.",
        "diagram_insert_start": "Start",
        "diagram_insert_end": "End",
        "diagram_save_svg": "Save the SVG",
        "diagram_save_failed": "The SVG did not write to that place.",
        "diagram_preview_failed": "This diagram does not draw: {word} "
                                  "(line {line})",
        "diagram_list_title": "The lines not drawn",
        "math_list_title": "The formulas that stay code",
        "diagram_list_item": "{word} (line {line})",
        "diagram_list_close": "Close",
        "math_export_note": "{count} formula(s) stay code in the export",
        # the engine's own notice words, one name each (the quiet
        # lists' rows read them)
        "diagram_notice_unsupported_subgraph": "The group (subgraph) "
                                               "draws without its frame",
        "diagram_notice_unsupported_style": "The color and shape "
                                            "settings are not used",
        "diagram_notice_unsupported_click": "The click settings are "
                                            "not used",
        "diagram_notice_unsupported_shape": "The shapes outside the "
                                            "subset draw as squares",
        "diagram_notice_unsupported_link_type": "The lines outside the "
                                                "subset draw as solid "
                                                "arrows",
        "diagram_notice_unsupported_directive": "The setting lines are "
                                                "not used",
        "diagram_notice_unsupported_label_markup": "The label tags stay "
                                                   "as characters",
        "diagram_notice_self_loop_skipped": "The lines back to the node "
                                            "itself are not drawn",
        # the engine 0.31.0 notice words (the chart, the gantt and the
        # ER lanes' own lists)
        "diagram_notice_unsupported_key": "The keys outside the subset "
                                          "are not used",
        "diagram_notice_duplicate_key": "The same key names two "
                                        "values; the last one is used",
        "diagram_notice_unsupported_tag": "The tags are not used",
        "diagram_notice_unsupported_attribute_comment": "The attribute "
                                                        "comments are "
                                                        "not used",
        # the engine's own error words, one name each
        "diagram_error_missing_header": "The first line carries no "
                                        "diagram type (flowchart and "
                                        "friends)",
        "diagram_error_bad_direction": "The direction word is not right",
        "diagram_error_unclosed_label": "A bracket does not close",
        "diagram_error_bad_edge": "The line's spelling is not right",
        "diagram_error_bad_node": "The node name is not right",
        "diagram_error_too_large": "The diagram is too large",
        "diagram_error_unsupported_diagram_type": "This diagram type "
                                                  "has no support",
        # the engine 0.30.0 pie words (the same renderer's own error
        # list gained the two, so the screen names them)
        "diagram_error_bad_slice": "The slice line's spelling is not "
                                   "right",
        "diagram_error_bad_value": "The slice value is not right",
        # the engine 0.31.0 words (the chart fence, the gantt and the
        # ER lanes join the same renderer - the screen names every
        # word the four error tuples carry)
        "diagram_error_missing_type": "The first line carries no "
                                      "chart type",
        "diagram_error_bad_type": "The chart type is not one of the "
                                  "kinds",
        "diagram_error_missing_labels": "The labels line is missing",
        "diagram_error_missing_values": "The values line is missing",
        "diagram_error_length_mismatch": "The labels and the values do "
                                         "not line up",
        "diagram_error_bad_number": "A value does not read as a "
                                    "number",
        "diagram_error_bad_line": "A line's spelling is not right",
        "diagram_error_unclosed_list": "A bracket list does not close",
        "diagram_error_mixed_values_and_series": "The values and the "
                                                 "series lines do not "
                                                 "go together",
        "diagram_error_unsupported_date_format": "This date format has "
                                                 "no support",
        # the 2.43.0 guard word: the renderer raised or answered a
        # shape the screen does not read (the block keeps its code form)
        "diagram_error_render_failed": "The diagram renderer did not "
                                       "answer",
        "diagram_error_bad_task": "A task line's spelling is not right",
        "diagram_error_bad_date": "A date is not a date",
        "diagram_error_bad_duration": "A duration is not right",
        "diagram_error_unknown_id": "A task names an id that is not "
                                    "there",
        "diagram_error_duplicate_id": "The same id names two tasks",
        "diagram_error_no_tasks": "The chart carries no task",
        "diagram_error_bad_entity": "An entity's spelling is not right",
        "diagram_error_bad_relation": "A relation's spelling is not "
                                      "right",
        "diagram_error_bad_cardinality": "The cardinality marks are "
                                         "not right",
        "diagram_error_unclosed_block": "The attribute block does not "
                                        "close",
        "diagram_error_bad_attribute": "An attribute line's spelling "
                                       "is not right",
        # the engine 0.34.0 and 0.35.0 words (the sequence, the mind
        # map, the timeline and the canvas lanes join the same renderer
        # - the screen names every word the four families carry)
        "diagram_error_bad_participant": "A participant line's spelling "
                                         "is not right",
        "diagram_error_bad_message": "A message line's spelling is not "
                                     "right",
        "diagram_notice_unsupported_arrow": "The arrows outside the four "
                                            "draw as solid arrows with "
                                            "the head",
        "diagram_error_bad_indent": "A line's indent is not spaces or "
                                    "does not follow the tree",
        "diagram_error_multiple_roots": "The map carries more than one "
                                        "root",
        "diagram_error_bad_period": "A period line's spelling is not "
                                    "right",
        "diagram_error_bad_event": "An event line's spelling is not "
                                   "right",
        "diagram_error_bad_section": "A section line's spelling is not "
                                     "right",
        "diagram_error_bad_json": "The canvas file does not read",
        "diagram_error_bad_schema": "The canvas file's shape is not "
                                    "right",
        "diagram_error_unknown_node": "An edge names a node that is not "
                                      "there",
        "diagram_error_bad_color": "A color is not one of the canvas "
                                   "colors",
        "diagram_error_no_nodes": "The canvas carries no node",
        "diagram_notice_file_missing": "The file a node names is not in "
                                       "the folder",
        # the engine 0.36.0 words (the class lane joins the same
        # renderer - the screen names every word the class family
        # carries)
        "diagram_error_class_none": "The diagram carries no class",
        "diagram_error_bad_member": "A member line's spelling is not "
                                    "right",
        "diagram_notice_unsupported_syntax": "The lines the class lane "
                                             "does not draw stay out",
        # the engine 0.39.0 words (the journey and the quadrant lanes
        # join the same renderer - the screen names every word the two
        # families carry)
        "diagram_error_journey_none": "The journey carries no task",
        "diagram_error_bad_score": "A task's score is not right",
        "diagram_error_chart_none": "The chart carries no point",
        "diagram_error_bad_axis": "The axis line's shape does not read",
        "diagram_error_bad_point": "A point line's spelling is not right",
        "diagram_error_point_out_of_range": "A point is outside the "
                                            "chart's range",
        # the engine 0.42.0 words (the git lane joins the same renderer
        # - the screen names every word the git family carries)
        "diagram_error_git_none": "The git graph carries no commit",
        "diagram_error_bad_command": "A command line's spelling is not "
                                     "right",
        "diagram_error_bad_commit": "A commit line's spelling is not "
                                    "right",
        "diagram_error_unknown_branch": "A command names a branch that "
                                        "is not there",
        "diagram_error_duplicate_branch": "Two branches carry the same "
                                          "name",
        "diagram_error_merge_self": "A branch merges itself",
        # 2.52.0: the kanban and sankey families the engine 0.44.0 and
        # 0.45.0 draw (the names ride the diagram table's own prefix,
        # so the vocabulary watch keeps covering the families)
        "diagram_error_kanban_none": "The kanban board carries no "
                                     "column",
        "diagram_error_bad_column": "A column line's spelling is not "
                                    "right",
        "diagram_error_bad_card": "A card line's spelling is not right",
        "diagram_error_bad_meta": "A card's meta tail is not right",
        "diagram_error_sankey_none": "The sankey diagram carries no "
                                     "flow",
        # 2.56.0: the tasks schedule words the notes 0.48.0
        # engine adds (the tasks lane names its own none words
        # beside the board and the flow ones)
        "diagram_error_gantt_none": "The vault carries no due "
                                    "task",
        "diagram_error_timeline_none": "The vault carries no due "
                                       "task",
        "diagram_error_bad_row": "A flow row's spelling is not right",
        "diagram_error_self_link": "A flow joins a node to itself",
        "diagram_error_cycle": "The flows close a loop",
        "diagram_error_duplicate_link": "The same flow is written "
                                        "twice",
        # 2.54.0: the XY chart family the engine 0.46.0 draws (the
        # names ride the diagram table's own prefix, so the vocabulary
        # watch keeps covering the family)
        "diagram_error_missing_x_axis": "The chart carries no x-axis "
                                        "line",
        "diagram_error_missing_series": "The chart carries no bar or "
                                        "line",
        # 2.57.0: the range wording serves the XY chart and the radar
        # both (the radar answers it when the maximum does not grow
        # past the minimum)
        "diagram_error_bad_range": "The range is not right",
        "diagram_error_value_out_of_range": "A value is outside the "
                                            "y-axis range",
        # 2.57.0: the radar family the engine 0.49.0 draws (the names
        # ride the diagram table's own prefix, so the vocabulary watch
        # keeps covering the family)
        "diagram_error_missing_axis": "The radar carries no axis line",
        "diagram_error_missing_curve": "The radar carries no curve line",
        "diagram_error_bad_curve": "A curve line's shape does not read",
        "diagram_error_bad_option": "A setting's value is not right",
        "diagram_notice_value_clipped": "A value outside the range "
                                        "draws at the range's edge",
        # 2.55.0: the packet and the block families the engine 0.47.0
        # draws (the names ride the diagram table's own prefix, so the
        # vocabulary watch keeps covering the two families)
        "diagram_error_missing_field": "The packet carries no field",
        "diagram_error_bad_field": "A field line's spelling is not "
                                   "right",
        "diagram_error_not_contiguous": "The fields leave a gap or "
                                        "overlap, or do not start at "
                                        "bit 0",
        "diagram_error_missing_block": "The block diagram carries no "
                                       "block",
        "diagram_error_bad_block": "A block's spelling is not right, "
                                   "or an id repeats",
        "diagram_error_bad_columns": "The columns line is not a count "
                                     "of 1 to 12, repeats, or rides "
                                     "after a block",
        "diagram_error_bad_span": "A span is below 1 or above the "
                                  "column count",
        "diagram_notice_label_wide": "A field's label is wider than "
                                     "its fragment allows (the field "
                                     "still draws)",
        # engine 0.50.0 treemap words (missing keys only)
        "diagram_error_missing_node": "The treemap has no nodes",
        "diagram_error_bad_depth": "The treemap nesting is too deep",
        "diagram_notice_label_hidden": "Some treemap labels are hidden",
        # 2.58.0: the ishikawa words the engine 0.51.0 draws (the
        # missing keys only - the other ishikawa words ride the shared
        # keys), and the tree view words all ride the shared keys
        "diagram_error_missing_event": "The ishikawa carries no effect "
                                       "line",
        "diagram_error_missing_cause": "The ishikawa carries no "
                                       "category line",
        # the math reasons (the export's code-stayed formulas)
        "math_reason_unsupported_command": "a command without support",
        "math_reason_unsupported_environment": "an environment without "
                                               "support",
        "math_reason_unbalanced": "a bracket does not close",
        "math_reason_macro_recursion": "a macro calls itself",
        "math_reason_empty": "the formula is empty",
        "math_reason_command": "{name} ({command})",
        # the export's own choice (the editor lane, the site lane and
        # the book lane; the slides lane shows the item disabled with
        # its one-line reason) and the notes page's two new checks (the
        # engine's own DIAGNOSE_CHECKS words) with their counts rows
        "diagram_export_cb": "Include the diagrams as pictures",
        "diagram_export_tooltip": "On, the mermaid fences export as the "
                                  "drawn SVG figures. Off, the fences "
                                  "stay code.",
        "diagrams_slides_unavailable": "The slides export cannot include "
                                       "the diagrams as pictures (the "
                                       "slides export takes no diagrams "
                                       "argument).",
        "diagram_failed": "Diagrams not drawn",
        "notes_check_mermaid": "Diagram checks",
        "notes_check_mermaid_tooltip": "Looks for the diagram syntax "
                                       "errors and the unsupported "
                                       "constructs.",
        "notes_check_math": "Math checks",
        "notes_check_math_tooltip": "Looks for the formulas the export "
                                    "keeps as code.",
        # the engine 0.30.0 check word (the checkbox list follows the
        # engine's own DIAGNOSE_CHECKS at run time)
        "notes_check_chart": "Chart checks",
        "notes_check_chart_tooltip": "Looks for the chart block's syntax "
                                     "errors and the unsupported keys.",
        # the engine 0.32.0 saved-search check (one checkbox, the
        # diagnose's own searches lane)
        "notes_check_searches": "Saved searches",
        "notes_check_searches_tooltip": "Adds the saved searches' "
                                        "definition errors and the "
                                        "zero-match searches to the "
                                        "diagnose.",
        # the engine 0.35.0 canvas check (one checkbox, the diagnose's
        # own canvas lane)
        "notes_check_canvas": "Canvas checks",
        "notes_check_canvas_tooltip": "Adds the canvas files' JSON "
                                      "errors and the missing file "
                                      "references to the diagnose.",
        "notes_kind_mermaid_syntax_error": "Diagram syntax error "
                                           "(mermaid_syntax_error)",
        "notes_kind_mermaid_unsupported": "Diagram construct without "
                                          "support (mermaid_unsupported)",
        "notes_kind_math_not_rendered": "Formula the export keeps as "
                                        "code (math_not_rendered)",
        # the engine 0.30.0 finding kinds (the counts and the findings
        # tables read the engine's own FINDING_KINDS)
        "notes_kind_chart_syntax_error": "Chart syntax error "
                                         "(chart_syntax_error)",
        "notes_kind_chart_unsupported": "Chart construct without support "
                                        "(chart_unsupported)",
        # the engine 0.32.0 search finding kinds (the counts table reads
        # the engine's own SEARCH_FINDING_KINDS)
        "notes_kind_search_invalid": "Searches that do not run "
                                     "(search_invalid)",
        "notes_kind_search_empty": "Searches that match nothing "
                                   "(search_empty)",
        # the engine 0.33.0 view finding kinds (the counts table reads
        # the engine's own VIEW_FINDING_KINDS)
        "notes_kind_view_invalid": "Views that do not run "
                                   "(view_invalid)",
        "notes_kind_view_empty": "Views that match nothing "
                                 "(view_empty)",
        # the engine 0.35.0 canvas finding kinds (the counts table
        # reads the engine's own CANVAS_FINDING_KINDS)
        "notes_kind_canvas_invalid": "Canvas files that do not read "
                                     "(canvas_invalid)",
        "notes_kind_canvas_file_missing": "Canvases that name a "
                                          "missing file "
                                          "(canvas_file_missing)",
        # the engine 0.32.0 search words (the listing's error cells and
        # the dialogs read the engine's own SEARCH_ERROR_WORDS and
        # SEARCH_PREDICATE_REASONS)
        "search_error_bad_json": "The definition file does not read "
                                 "(bad_json)",
        "search_error_bad_schema": "The definition file's shape is not "
                                   "right (bad_schema)",
        "search_error_bad_name": "The name's spelling is not right "
                                 "(bad_name)",
        "search_error_duplicate_name": "The same name twice "
                                       "(duplicate_name)",
        "search_error_bad_where": "The conditions' shape is not right "
                                  "(bad_where)",
        "search_error_bad_predicate": "The condition does not read "
                                      "(bad_predicate)",
        "search_error_too_many": "Over the limit (too_many)",
        "search_error_name_not_found": "No search of this name "
                                       "(name_not_found)",
        "search_reason_bad_syntax": "The spelling is not right "
                                    "(bad_syntax)",
        "search_reason_unknown_predicate": "A condition without support "
                                           "(unknown_predicate)",
        "search_reason_bad_glob": "The pattern does not read (bad_glob)",
    },
    "ja": {
        "window_title": "Sieve Tray",
        "select_folder_placeholder": "スキャンするフォルダを選択してください",
        "browse_folder": "フォルダを選択...",
        "browse_file": "ファイルを選択...",
        "run_scan": "スキャン実行",
        "settings_button": "設定...",
        "doc_tab": "文書の確認 ({n})",
        "code_tab": "コードの比較 ({n})",
        "text_tab": "文章の比較 ({n})",
        "audit_tab": "全称表現の検出 ({n})",
        "history_tab": "履歴 ({n})",
        "doc_header_file": "ファイル",
        "doc_header_mask": "マスク",
        "doc_header_status": "ステータス",
        "code_header_a": "ファイルA",
        "code_header_b": "ファイルB",
        "code_header_mask": "マスク",
        "text_header_a": "ファイルA",
        "text_header_b": "ファイルB",
        "text_header_signal": "シグナル",
        "text_header_pattern": "パターン",
        "audit_header_file": "ファイル",
        "audit_header_sentence": "文",
        "audit_header_signal": "シグナル",
        "audit_header_pattern": "パターン",
        "audit_header_backing": "裏付け",
        "audit_header_scope": "スコープ",
        "audit_header_certainty": "確信度",
        "history_header_timestamp": "日時 (UTC)",
        "history_header_folder": "フォルダ",
        "history_header_groups": "グループ",
        "history_header_docs": "文書(フラグ)",
        "history_header_code_pairs": "コードの比較",
        "history_header_text_pairs": "テキストペア",
        "history_header_audit": "監査",
        "filter_by_filename": "ファイル名で絞り込み",
        "flagged_only": "フラグのみ表示",
        "log_label": "ログ",
        "export_html": "レポートを書き出す",
        "status_flagged": "フラグ",
        "status_clean": "クリーン",
        # v1.1.0: 第三の状態とその閉じた語彙（design doc §3.1）。
        "status_unobserved": "未観測",
        "unobserved_note": (
            "未観測は、観測が成立しなかったことの報告であり、"
            "問題がないことを意味しない。"
        ),
        "reason_refused": "拒否",
        "reason_parse_failed": "解析失敗",
        "reason_unreadable": "読めない",
        "reason_too_large": "上限超過",
        "reason_symlink_skipped": "リンクのため未読",
        "reason_engine_unavailable": "エンジン利用不可",
        "reason_not_applicable": "対象外",
        "reason_empty_input": "空入力",
        # v1.2.0（設計書 §3.5-1）: 抽出器の欠落と未知の拡張子を Lens は
        # 区別しないため、表示は中立的な文言にする。分類は
        # engine_unavailable のまま、語彙は 8 種のまま。
        "unobserved_format_neutral": "この形式は観測できませんでした。",
        "scanning": "スキャン中...",
        "summary_done": (
            "完了: {groups}グループ / 文書 {docs}件（うちフラグ {flagged}件、"
            "未観測 {unobserved}件） / "
            "コードペア {pairs}件 / テキストペア {tpairs}件 / 監査 {audit}件"
        ),
        "summary_history": (
            "履歴 #{run_id} を表示中: {groups}グループ / 文書 {docs}件"
            "（うちフラグ {flagged}件） / コードペア {pairs}件 / "
            "テキストペア {tpairs}件 / 監査 {audit}件"
        ),
        "summary_error": "エラーが発生しました",
        "error_title": "エラー",
        "error_select_valid_folder": "有効なフォルダを選択してください。",
        "scan_error_title": "スキャンエラー",
        "history_load_error": "この履歴は読み込めませんでした。",
        "save_complete_title": "保存完了",
        "save_complete_message": "{path} に書き出しました。",
        "settings_title": "設定",
        "settings_export_dir": "レポートの保存先フォルダ:",
        "settings_browse": "参照...",
        "settings_retention": "履歴の保持件数（0で無制限）:",
        "settings_retention_unlimited": "無制限",
        "settings_language": "言語:",
        "settings_language_note": "（再起動後に反映されます）",
        "settings_appearance": "外観:",
        "appearance_system": "システムに合わせる",
        "appearance_light": "ライト",
        "appearance_dark": "ダーク",
        "settings_audit_vocab": "監査レーンの確信度マーカー語彙ファイル（空 = 同梱デフォルト）:",
        "settings_audit_vocab_browse": "参照...",
        "settings_audit_vocab_dialog_title": "語彙ファイルを選択",
        "settings_browse_dialog_title": "保存先フォルダを選択",
        "ok_button": "OK",
        "cancel_button": "キャンセル",
        "close_button": "閉じる",
        "detail_axis_header": "観測軸",
        "detail_result_header": "結果",
        "detail_detected": "検出",
        "detail_not_detected": "検出なし",
        "detail_section_label": "詳細",
        "detail_no_extra_info": "追加の詳細情報はありません。",
        "detail_office_section": "Office 文書の観測",
        "office_kind_header": "種別",
        "office_position_header": "位置",
        "office_count_header": "件数",
        "detail_scores_label": "スコア:",
        "detail_reason_label": "理由（エンジンからの出力、日本語のみ）:",
        "detail_doc_title": "ドキュメントの詳細: {name}",
        "detail_code_title": "コードペアの詳細: {a} / {b}",
        "detail_text_title": "テキストペアの詳細: {a} / {b}",
        "detail_audit_title": "監査文の詳細: {file}",
        "detail_certainty_section": "確信度マーカー",
        "detail_certainty_none": "この文に確信度マーカーはありません。",
        "detail_certainty_vocab_label": "確信度マーカー語彙 sha256: {sha}",
        "detail_certainty_count_label": "語彙収録数: {n}",
        "detail_certainty_flagged_label": "このスキャン中の確信度フラグ件数: {n}",
        "choose_folder_dialog_title": "スキャンするフォルダを選択",
        "save_report_dialog_title": "レポートを保存",
        # v0.9.0: file selection + report format + history clear
        "choose_files_button": "ファイルを選択...",
        "choose_files_dialog_title": "スキャンするファイルを選択",
        "supported_files_filter": "対応ファイル ({pattern})",
        "all_files_filter": "すべてのファイル (*)",
        "save_report_filter": "HTML ファイル (*.html);;Markdown ファイル (*.md)",
        "history_clear": "履歴を消去",
        "sanitize_history_clear": "履歴を消去",
        "confirm_clear_title": "履歴を消去しますか？",
        "confirm_clear_history": "すべてのスキャン履歴を削除します。この操作は取り消せません。",
        "confirm_clear_sanitizations": "すべてのマスキング履歴を削除します。この操作は取り消せません。",
        "help_menu": "ヘルプ",
        "about_action": "Sieve Trayについて",
        "about_title": "Sieve Trayについて",
        "about_tagline": "Sieveシリーズの汎用観測ツール — 観測し・加工し・提出物を比較し、比較の記録を書き出します。",
        "about_version": "バージョン {version}",
        "about_engines_label": "使用エンジン:",
        "sanitize_config_title": "Redactルールファイルを選択",
        "sanitize_running": "マスキング中...",
        "sanitize_done_title": "マスキング完了",
        "sanitize_done_label": (
            "{n}件中{ok}件を処理しました。\n"
            "マスク件数: {masked}\n"
            "バイト完全性: {integrity}"),
        "sanitize_integrity_ok": "検証済み",
        "sanitize_integrity_fail": "失敗（{k}件）",
        "sanitize_failed_files": "\n失敗したファイル:\n{files}",
        "sanitize_no_files": "マスキング対象の .txt/.md ファイルがありません。",
        "sanitize_skipped": "Sieve Redact が利用できないため、マスキングは実行されませんでした。",
        "sanitize_history_title": "マスキング履歴",
        "sanitize_history_tab": "マスキング履歴 ({n})",
        "sanitize_history_header_config": "設定",
        "sanitize_history_header_output": "出力先",
        "sanitize_history_header_files": "ファイル(成功)",
        "sanitize_history_header_masked": "マスク件数",
        "sanitize_history_header_integrity": "完全性失敗",
        "image_editor_title": "画像領域エディタ",
        "image_mode_label": "モード",
        "image_arg_label": "引数",
        "image_delete_button": "選択を削除",
        "image_save_config_button": "設定を保存...",
        "image_preview_button": "プレビュー",
        "image_integrity_measured": "画素完全性を検証済み",
        "image_byte_not_applicable": "バイト完全性は測定対象外（PNG再エンコード）",
        "image_preview_failed": "プレビュー失敗（rc {rc}）",
        "image_invalid_arg": "無効な領域",
        "sanitize_image_failed": "画像のマスキングに失敗しました（rc {rc}）",
        "sanitize_config_error": "設定エラー（マスキング未実行）: {err}",
        "sanitize_excluded_files": "\n対象外ファイル（この設定の対象外）:\n{files}",
        # 2.9.0（マスキングのページ）: 上段の操作行にあった 2 つの操作が
        # 独立したページに移ります。画面の呼び名はマスキングで統一します。
        "mask_tab": "マスキング",
        "mask_tip": "フォルダのファイルと PNG 画像の一部を、渡す前に"
                    "マスクします。",
        "mask_page_description": "フォルダのファイルと PNG 画像の一部を、"
                                 "渡す前にマスクします。",
        "mask_open_history": "マスキング履歴を見る",
        "mask_folder_label": "対象のフォルダ",
        "mask_folder_browse": "フォルダを選ぶ...",
        "mask_rules_label": "ルールのファイル（Redact）",
        "mask_rules_browse": "ルールを選ぶ...",
        "mask_run_folder_button": "実行",
        "mask_running": "マスキング中...",
        "mask_image_button": "画像をマスキング...",
        "mask_image_dialog_title": "PNG 画像を選択",
        # 2.33.0（フォルダ全体の処理）：エンジンがフォルダを 1 回で処理し、
        # 1 つの受領書に全ファイルぶんがまとまる。語は受領書の項目のとおり。
        "mask_folder_wide_label": "フォルダ全体を 1 回でマスキングする（同じ値には"
                                  "どのファイルでも同じ記号）。出力は新しいフォルダです。",
        "mask_folder_wide_folder_label": "フォルダ（1 回の処理）",
        "mask_folder_wide_run_button": "フォルダ全体を実行",
        "mask_folder_wide_failed": "フォルダ全体のマスキングが失敗しました（rc {rc}）",
        "mask_folder_total_files": "処理したファイル数",
        "mask_folder_total_redactions": "マスキングの数",
        "mask_folder_total_skipped_files": "処理しなかったファイル数",
        "mask_folder_total_skipped_hidden_dirs": "処理しなかった隠しフォルダ数",
        "mask_folder_total_name_matches": "ファイル名に一致した数",
        "mask_folder_name_matches_note": "ファイル名に一致した語があります。"
                                         "ファイル名はそのままです",
        "mask_folder_symbol_header": "記号",
        "mask_folder_occurrences_header": "出現数",
        "mask_folder_files_header": "ファイル数",
        "mask_folder_index_header": "通し番号",
        "mask_folder_redactions_header": "マスキング数",
        "mask_folder_integrity_header": "整合の確認結果",
        "mask_folder_integrity_fail": "失敗",
        # 2.37.0（Word 文書のマスキング）：.docx を 1 つかフォルダを、
        # ほかの処理と同じルールのファイルで処理する。残す 2 つの選択は
        # エンジンの旗号に乗り、既定はオフ。受領書の項目の行は、受領書の
        # docx の項の語のとおり。部品の語（body・footnotes など）は
        # エンジンの語のままで出る。
        "mask_docx_label": "Word 文書（.docx）を、ほかの処理と同じルールの"
                           "ファイルでマスクします。入力は 1 つのファイルか"
                           "フォルダ: ファイルのときは書き出しフォルダに新しい"
                           " .docx を出力し（同じ名前の出力があれば置き換えます）、"
                           "フォルダのときはフォルダ全体のマスキングとして"
                           "動きます。",
        "mask_docx_input_label": "Word 文書（.docx）またはフォルダ",
        "mask_docx_file_browse": ".docx を選ぶ...",
        "mask_keep_properties": "文書のプロパティを残す",
        "mask_keep_properties_tooltip": "オンのとき、出力にも文書のプロパティ"
                                        "（作成者・最終更新者など）が残ります。"
                                        "既定のオフでは、プロパティを空にして"
                                        "出力します。",
        "mask_keep_comments": "コメントを残す",
        "mask_keep_comments_tooltip": "オンのとき、コメントも残り、コメントの中も"
                                      "同じ規則でマスキングします。既定のオフでは、"
                                      "コメントを除いて出力します。",
        "mask_docx_run_button": "Word 文書を実行",
        "mask_docx_failed": "Word 文書のマスキングが失敗しました（rc {rc}）",
        "mask_docx_item_header": "項目",
        "mask_docx_value_header": "値",
        "mask_docx_item_removed_comments": "除いたコメント",
        "mask_docx_item_removed_revisions": "承諾した変更履歴",
        "mask_docx_item_emptied_properties": "空にしたプロパティ",
        "mask_docx_item_unprocessed_parts": "処理しなかった部品",
        "mask_docx_item_integrity": "docx 完全性",
        "mask_docx_integrity_ok": "検証済み",
        "mask_docx_integrity_bad": "未検証",
        "mask_docx_item_residue": "出力内パターン残留",
        "crowd_tab": "表の匿名化",
        "crowd_file_select": "データファイルを選択",
        "crowd_file_filter": "表ファイル ({pattern});;すべてのファイル (*)",
        # 2.37.0（外部の表との突き合わせ）：語はエンジンの答えの項目と
        # 報告行のとおり。
        "crowd_match_title": "外部の表との突き合わせ",
        "crowd_match_public_label": "公開する表",
        "crowd_match_external_label": "外部の表",
        "crowd_match_on_hint": "1 行に 1 列: 列名、または名前が違うときは "
                               "公開側=外部側。",
        # 2.57.0: 突き合わせの実行中の表示（表示の名前が表になく、
        # 名前の文字がそのまま出ていた）
        "crowd_running": "実行中…",
        "crowd_match_run": "突き合わせを実行",
        "crowd_match_item_header": "項目",
        "crowd_match_value_header": "値",
        "crowd_match_public_rows": "公開する表の行数",
        "crowd_match_external_rows": "外部の表の行数",
        "crowd_match_on": "突き合わせの列",
        "crowd_match_zero": "外部の 0 行に一致する行",
        "crowd_match_one": "外部の 1 行にだけ一致する行",
        "crowd_match_two": "外部の 2 行以上に一致する行",
        "crowd_match_share": "1 件一致の割合（千分率）",
        "crowd_match_loo": "列を 1 つ除いたときの 1 件一致の行",
        "crowd_notes_label": "エンジンの通知",
        "crowd_refusal_not_regular_file": "通常のファイルではありません",
        "crowd_refusal_file_too_large": "ファイルが大きすぎます",
        "crowd_refusal_too_many_entries": "アーカイブのエントリ数が上限を超えています",
        "crowd_refusal_part_too_large": "ファイルの一部が大きすぎます",
        "crowd_refusal_total_too_large": "展開後の合計サイズが上限を超えています",
        "crowd_refusal_too_many_elements": "XML 要素数が上限を超えています",
        "crowd_refusal_doctype_not_allowed": "DOCTYPE 宣言は許可されていません",
        "crowd_refusal_unsupported_encoding": "対応していない文字コードです",
        "crowd_refusal_duplicate_part": "アーカイブ内に重複したパートがあります",
        "crowd_refusal_encrypted": "暗号化された内容には対応していません",
        "crowd_refusal_malformed_xml": "XML として正しくありません",
        "crowd_refusal_main_part_missing": "ワークブック定義がありません",
        "crowd_refusal_unsupported_namespace": "対応していないスプレッドシートの名前空間です（Strict OOXML など）",
        "crowd_refusal_unsupported_format": "対応していないファイル形式です",
        "crowd_inspect_button": "表を調査",
        "crowd_inspect_column_name": "列名",
        "crowd_inspect_distinct": "異なり数",
        "crowd_inspect_empty": "空値",
        "crowd_inspect_unique_ratio": "一意率",
        "crowd_inspect_shape": "形",
        "crowd_inspect_hint": "提案役割",
        "crowd_config_label": "設定（JSON）",
        "crowd_config_save": "設定を保存",
        "crowd_config_load": "設定を読込",
        "crowd_config_json_error": "JSON が不正です",
        "crowd_dry_run_button": "測定",
        "crowd_dry_run_before": "処理前",
        "crowd_dry_run_after": "処理後",
        "crowd_dry_run_alone": "単独レコード数",
        "crowd_keygen_button": "キーファイルを生成",
        "crowd_key_file": "キーファイル",
        "crowd_output_label": "出力先",
        "crowd_output_default": "既定: <名前>_anonymized.<拡張子>",
        "crowd_output_browse": "参照...",
        "crowd_run_button": "実行",
        # v1.4.0: 表の観測（scan）と入力についてのメモ
        "crowd_scan_button": "表を観測（scan）",
        "crowd_scan_save_button": "scan の HTML を保存...",
        "input_notes_heading": "入力について",
        "crowd_result_status": "状態",
        "crowd_result_records_in": "入力レコード数",
        "crowd_result_records_out": "出力レコード数",
        "crowd_result_suppressed": "除外件数",
        "crowd_result_k_achieved": "達成 k 値",
        "crowd_result_receipt": "受領書",
        "crowd_result_premise": "qi に宣言した列を知る相手までの保護です",
        "crowd_result_refused": "拒否（出力ファイルは書き込まれていません）",
        "crowd_result_refused_reason": "理由",
        "crowd_confirm_identifier_title": "識別子の可能性",
        "crowd_confirm_identifier_message": "この列は識別子の可能性があります。このまま続けますか？",
        "crowd_history_title": "Crowd 履歴",
        # 2.33.0（最終確認）：渡す前にエンジンの verify で表を確認する。
        # 判定の語はエンジンの語をそのまま出す。
        "crowd_verify_title": "最終確認",
        "crowd_verify_target_label": "確認する表",
        "crowd_verify_browse": "表を選ぶ...",
        "crowd_verify_kl_hint": "空欄なら設定の値",
        "crowd_verify_button": "最終確認を実行",
        "crowd_verify_status": "判定",
        "crowd_verify_records": "レコード数",
        "crowd_verify_classes": "同値類の数",
        "crowd_verify_smallest_class": "最小の同値類の大きさ",
        "crowd_verify_unique_rows": "一意な行の数",
        "crowd_verify_below_k": "k 未満の行数・同値類の数",
        "crowd_verify_identifiers": "識別子として残っている列",
        "crowd_verify_identifiers_none": "なし",
        "crowd_verify_diversity": "{col} の多様性: 異なる値の最小 {md}・"
                                  "l 未満の同値類 {bl}",
        "crowd_history_header_timestamp": "日時",
        "crowd_history_header_input": "入力ファイル",
        "crowd_history_header_output": "出力ファイル",
        "crowd_history_header_records": "レコード数",
        "crowd_history_header_k": "k 値",
        "crowd_history_header_suppressed": "除外件数",
        "crowd_history_header_status": "状態",
        "crowd_history_header_reason": "理由",
        "crowd_confirm_key_replace": "キーファイルが存在します。上書きしますか？",
        "crowd_confirm_output_replace": "出力ファイルが存在します。上書きしますか？",
        "crowd_error_output_is_input": "出力先は入力ファイルと同じにできません。",
        "crowd_filter_json": "JSON ファイル (*.json);;すべてのファイル (*)",
        "crowd_filter_text": "テキストファイル (*.txt);;すべてのファイル (*)",
        "about_license": "MIT License \u00a9 2026 Kai IWASAKI",
        # v2.0.0 (M1 Gate): Gate タブの文言（§3.6）。実際の挙動
        # （出現順の連番 [REDACTED]1、[REDACTED]2...）を記述する。
        # 「同じ値を同じ記号にする」置換は Redact 0.11.0 には無い（§7）。
        "window_menu": "ウインドウ",
        "window_reset_action": "初期サイズに戻す",
        # v2.1.0（追補 §3.2）: 画面は動作で書く。製品名は README・About・CLI に残す。
        "gate_tab": "共有前の書き出し",
        "gate_input_label": "入力フォルダ",
        "gate_output_label": "書き出し先",
        "gate_run_button": "共有用に書き出す",
        "gate_verify_button": "書き出し記録を検証",
        "gate_selfcheck_button": "サンプルで動作確認",
        "gate_open_report_button": "確認レポートを開く（手元用）",
        "gate_open_handoff_button": "共有用フォルダを開く",
        "gate_receipt_label": "書き出し記録",
        "gate_redact_label": "メールアドレス・電話番号・郵便番号を伏せ字にします（A1・A2…と出現順に番号をつけます）",
        "gate_no_paths": "ファイルの場所を記録しない（連番で区別）",
        "gate_no_input_hashes": "入力ファイルの指紋を記録しない",
        "gate_no_redact": "伏せ字にしない",
        "gate_done": "Gate が完了しました。項目 {items}（produced {produced}／not produced {not_produced}）。",
        "gate_summary_placeholder": "ここに結果が表示されます。\n1. 提出物フォルダと書き出し先を選びます。\n2. 実行ボタンを押します（自己点検では同梱のサンプルパックを確かめます）。\n実行ログ・受領書の記載・検証メッセージは、下のログに出ます。",
        "gate_verify_done": "検証: {overall}（範囲 {scope}）。",
        "gate_selfcheck_done": "動作確認: 期待どおり {matching} / {expected} 件。",
        "gate_selfcheck_unavailable": "動作確認にはサンプルパックが必要です。このインストールには含まれていません（{detail}）。リポジトリツリーから実行してください。",
        # v2.1.0（追補 §3.3）: ツールチップは「何が起きるか」と「何がどこに出力されるか」（必須の 4 項目の趣旨を含む）。
        "gate_input_tooltip": "この入力フォルダのファイルから見える文章だけを取り出し、設定に従って伏せ字にして、書き出し先に書き出します。元のファイルは変更しません。",
        "gate_output_tooltip": "書き出し先です。他の人やサービスに渡すための共有用フォルダと、手元で確認するための手元用フォルダができます。",
        "gate_run_tooltip": "入力フォルダのファイルから見える文章だけを取り出し、設定に従って伏せ字にして、書き出し先の『共有用フォルダ』に書き出します。元のファイルは変更しません。",
        "gate_report_tooltip": "元の文章の抜粋を含みます。他の人に渡さないでください。",
        "gate_receipt_tooltip": "書き出し記録（受領書・receipt）は、共有用フォルダの中のファイルと一緒に入っています。この中のものだけを渡してください。",
        "gate_verify_tooltip": "記録とファイルを照らし合わせ、書き出し後に変更されていないか、同じ設定で再現できるかを確かめます。",
        "gate_selfcheck_tooltip": "同梱のサンプルを書き出しに通し、サンプルが期待する観測と比べます。一時フォルダの外には何も書き込みません。",
        "gate_no_redact_tooltip": "伏せ字にせず、見える文章をそのまま書き出します。",
        "gate_no_paths_tooltip": "記録にはファイルの場所が載ります。チェックを入れると、代わりに連番で区別します。",
        "gate_no_input_hashes_tooltip": "記録には入力ファイルごとの SHA-256 の値（内容が同じかを確かめる目的で使います）を載せられます。チェックを入れると、この指紋を記録しません。",
        "gate_same_value": "同じ値には同じ記号",
        "gate_same_value_tooltip": "同じ値は同じ記号で伏せ字にします（出現順の番号と同じ通し番号を共有します）。",
        # v2.1.0（本体 §3.9・追補 §3.2）: 提出物の比較の画面文言。
        "cohort_tab": "提出物の比較",
        "cohort_input_label": "提出物フォルダ",
        "cohort_output_label": "書き出し先",
        "cohort_base_label": "課題文・雛形（基準。複数可）",
        "cohort_quotes_cb": "引用部分を除いて比べる",
        "cohort_bib_cb": "参考文献を除いて比べる",
        "cohort_run_button": "比較する",
        "cohort_open_report_button": "比較レポートを開く（手元用）",
        "cohort_open_local_button": "比較記録のフォルダを開く",
        "cohort_verify_button": "比較記録を検証",
        "cohort_selfcheck_button": "サンプルで動作確認",
        "cohort_input_tooltip": "このフォルダの直下のサブフォルダ 1 個が提出物 1 件になります（ばらのファイルはそれぞれ 1 件）。比較では、文書の見えている文章とコードのソースを読みます。",
        "cohort_base_tooltip": "課題文・雛形などの基準ファイル（任意・複数可）。共通する部分を比較の前に取り除くので、共通の雛形が全員を似せて見せることはありません。",
        "cohort_run_tooltip": "提出物を並べて比較し、比較レポートを手元用フォルダに、比較記録を handoff フォルダに書き出します。元のファイルは変更しません。",
        "cohort_verify_tooltip": "記録とファイルを照らし合わせ、実行後に変更されていないか、同じ設定で再現できるかを確かめます。",
        "cohort_quotes_tooltip": "引用された部分を比較の対象から外します。共有した引用だけで旗が立たなくなります。",
        "cohort_bib_tooltip": "参考文献（末尾の文献リスト）を比較の対象から外します。",
        "cohort_report_tooltip": "元の文章の抜粋を含みます。他の人に渡さないでください。",
        "cohort_local_tooltip": "手元用フォルダを開きます。比較レポートが入っています。手元で確認するためのフォルダです。",
        "cohort_selfcheck_tooltip": "同梱のサンプルパックを比較に通し、サンプルが期待する観測と比べます。一時フォルダの外には何も書き込みません。",
        "cohort_output_tooltip": "書き出し先です。手元で確認するための比較レポートと、比較記録の入った handoff フォルダができます。",
        "cohort_input_placeholder": "提出物フォルダを選んでください",
        "cohort_base_pick": "ファイルを選択...",
        "cohort_summary_placeholder": "ここに結果が表示されます。\n1. 提出物フォルダと書き出し先を選びます（課題文・雛形があれば、基準として追加します）。\n2. 「比較する」を押します。\n似ている提出物の組と一致した箇所は、手元用の比較レポートに出力されます。",
        "cohort_done": "比較が完了しました。項目 {items}（compared {compared}／not compared {not_compared}）・要確認の組 {flagged}。",
        "cohort_record_label": "比較記録",
        "cohort_verify_done": "検証: {overall}（範囲 {scope}）。",
        "cohort_selfcheck_done": "動作確認: 期待どおり {matching} / {expected} 件。",
        "cohort_selfcheck_unavailable": "動作確認にはサンプルパックが必要です。このインストールには含まれていません（{detail}）。リポジトリツリーから実行してください。",
        # v2.2.0 (request §3.7): 設定はスキャン行を出てメニューへ
        # （macOS は PreferencesRole がアプリメニューへ移動、
        # Windows/Linux は設計の裁定どおりウインドウメニューに置く）。
        "settings_menu_action": "設定...",
        # v2.2.0 (request §3.7): 新 3 ページ（既存の順の後ろ）。
        # 画面は操作を語り、製品名は出さない。
        "manifest_tab": "ファイル一覧と照合コード",
        "manifest_desc": "フォルダの中身を、パス・サイズ・SHA-256（ハッシュ値）の一覧にして、フォルダ全体のチェックサムを付けます。キーファイルを指定すると、照合コードも付きます。記録は handoff フォルダに、詳しい一覧は local フォルダに入ります。元のファイルは変わりません。",
        "manifest_input_label": "入力フォルダ",
        "manifest_output_label": "出力先フォルダ",
        "manifest_key_label": "キーファイル（省略可）",
        "manifest_key_placeholder": "使わない（キーがなくても一覧は作れます）",
        "manifest_verify_page_cb": "ブラウザで確認できるページ（verify.html）も書き出す",
        "manifest_run_button": "ファイル一覧を書き出す",
        "manifest_open_handoff_button": "handoff フォルダを開く",
        "manifest_open_local_button": "local フォルダを開く",
        "manifest_receipt_label": "ファイル一覧の記録",
        "manifest_summary_placeholder": "ここに結果が出ます。\n1. 入力フォルダと出力先フォルダを選びます（キーファイルは省略できます）。\n2. 実行ボタンを押します。\n記録は handoff/manifest-receipt.json に、詳しい一覧は local フォルダに入ります。",
        "manifest_done": "ファイル一覧が完了しました。項目 {items} 件、対象外 {skipped} 件。フォルダ全体のチェックサム {overall}。",
        "manifest_input_tooltip": "このフォルダの中身がファイル一覧になります。元のファイルは変わりません。",
        "manifest_output_tooltip": "出力先フォルダです。handoff フォルダに記録、local フォルダに詳しい一覧が入ります。",
        "manifest_key_tooltip": "省略できます。キーファイルを指定すると、記録に照合コード（キーを持つ人だけが作れる値）が付きます。指定しなければ、記録はファイル一覧だけの形になります。",
        "manifest_verify_page_tooltip": "handoff フォルダに verify.html も書き出します。受け取る人は、何も入れずにブラウザだけでフォルダを確認できます。",
        "manifest_run_tooltip": "フォルダを一覧にし（パス・サイズ・SHA-256）、フォルダ全体のチェックサムを付けて、handoff フォルダに記録、local フォルダに詳しい一覧を書きます。元のファイルは変わりません。",
        "manifest_open_handoff_tooltip": "渡す側の handoff フォルダです。記録と、指定したときは verify.html が入ります。",
        "manifest_open_local_tooltip": "手元用の local フォルダです。詳しいファイル一覧が入ります。",
        "manifest_log_tooltip": "実行の記録です。記録の位置と進行状況の行が出ます。",
        "rename_tab": "名前の整理",
        "rename_desc": "フォルダの中のファイルに、1 つの規則（例: {seq:3}_{stem}{ext}）で新しい名前を付けます。既定では予定を作るだけで、ディスクは変わりません。適用にチェックを入れると、出力先フォルダに名前を変えたコピーを作ります。元のファイルはそのまま残ります。",
        "rename_input_label": "入力フォルダ",
        "rename_output_label": "出力先フォルダ",
        "rename_pattern_label": "規則",
        "rename_pattern_placeholder": "{seq:3}_{stem}{ext}",
        "rename_apply_cb": "名前を変えたコピーを作る（適用）",
        "rename_no_paths_cb": "共有する記録に元の名前を載せない",
        "rename_run_button": "名前の予定を作る",
        "rename_summary_placeholder": "ここに結果が出ます。\n1. 入力フォルダと出力先フォルダを選び、規則を書きます。\n2. 予定ボタンを押します（適用にチェックがあるときはコピーも作ります）。\n予定は local/rename-plan.json に、記録は handoff/rename-receipt.json に入ります。",
        "rename_done": "名前の予定が完了しました。ファイル {files} 件、衝突 {collisions} 件。",
        "rename_input_tooltip": "このフォルダのファイルが規則に従って名前を変えます。元のファイルは変わりません。",
        "rename_output_tooltip": "出力先フォルダです。local フォルダに予定、handoff フォルダに記録、適用したときは名前を変えたコピーも入ります。",
        "rename_pattern_tooltip": "新しい名前の規則です。{seq} は通し番号、{stem} は拡張子を除いた昔の名前、{ext} は拡張子、{hash8} は SHA-256 の先頭 8 文字、{parent} はフォルダ名。{seq:3} のように幅を書くと 0 埋めされます。",
        "rename_apply_tooltip": "チェックなしだと予定を作るだけです。チェックがあると、出力先フォルダに名前を変えたコピーを作ります。衝突があると適用は拒否され、何も作りません。",
        "rename_no_paths_tooltip": "共有する記録が、元の名前の代わりに通し番号で話すようになります。",
        "rename_run_tooltip": "予定を作ります（適用にチェックがあればコピーも作ります）。予定は local/rename-plan.json に、記録は handoff/rename-receipt.json に入ります。元のファイルは変わりません。",
        "rename_log_tooltip": "実行の記録です。予定の位置、記録の位置、衝突の報告が出ます。",
        "draw_tab": "抽選・班分け",
        "draw_desc": "名簿ファイルの行を、公開する seed（合い言葉）と組み合わせて班に分けます。seed と名簿があれば、誰でも同じ結果を出せます。名前つきの班は local フォルダに入り、handoff フォルダの記録には名簿のチェックサム・seed・結果のチェックサムだけが載ります（名前は載りません）。seed は、結果を見る前に公開してください。",
        "draw_roster_label": "名簿ファイル（1 行に 1 件）",
        "draw_seed_label": "seed（公開する文字列）",
        "draw_groups_label": "班の数",
        "draw_size_label": "1 班の人数",
        "draw_output_label": "出力先フォルダ",
        "draw_run_button": "抽選を実行",
        "draw_open_local_button": "local フォルダを開く",
        "draw_summary_placeholder": "ここに結果が出ます。\n1. 名簿ファイルと出力先フォルダを選び、seed を入力します。\n2. 班の数か、1 班の人数のどちらか一方を入れます（もう一方は 0 のまま）。\n3. 抽選ボタンを押します。\n名前つきの班は local/draw-result.json に、記録は handoff/draw-receipt.json に入ります。",
        "draw_done": "抽選が完了しました。項目 {items} 件、班 {groups} 班。",
        "draw_roster_tooltip": "1 行に 1 件ずつ書いたテキストファイルです。行はファイルの順に読みます。名簿そのものが記録に入ることはありません。",
        "draw_seed_tooltip": "名簿といっしょに公開する文字列です。同じ seed と同じ名簿なら、いつでも同じ班になります。seed は、結果を見る前に公開してください。",
        "draw_groups_tooltip": "分けたい班の数です。「1 班の人数」とのどちらか一方だけを入力します（もう一方は 0 のまま）。",
        "draw_size_tooltip": "1 つの班に入る人数です。最後の班は短くなることがあります。「班の数」とのどちらか一方だけを入力します（もう一方は 0 のまま）。",
        "draw_output_tooltip": "出力先フォルダです。local フォルダに名前つきの班、handoff フォルダに記録が入ります。",
        "draw_run_tooltip": "名簿の行を SHA-256(seed || NUL || 項目) の順に並べ替え、班へ順番に配ります。結果は local/draw-result.json に、記録は handoff/draw-receipt.json に入ります。",
        "draw_open_local_tooltip": "手元用の local フォルダです。名前つきの班が入ります。",
        "draw_log_tooltip": "実行の記録です。結果の位置、記録の位置、拒否の理由が出ます。",

        # Canon 2.3（依頼書 §3.7）: メタデータの除去のページ。
        "clean_tab": "メタデータの除去",
        "clean_desc": "PDF・JPEG・PNG・Office ファイルのメタデータを取り"
                      "除いてから渡せます。ページや画像、文書の中身は変"
                      "わりません。",
        "clean_input_label": "フォルダまたはファイル",
        "clean_input_tooltip": "取り除く対象のフォルダ（またはファイ"
                               "ル）。ファイルやフォルダのドラッグ＆ドロッ"
                               "プでも指定できます。元のファイルは変更しませ"
                               "ん。",
        "clean_output_label": "出力先フォルダ",
        "clean_output_tooltip": "メタデータを取り除いたコピーと処理記録"
                                "が入ります。",
        "clean_nopaths": "ファイル名を載せない",
        "clean_nopaths_tooltip": "処理記録とコピーにファイル名を載せず、"
                                 "連番で区別します。",
        "clean_run_button": "実行",
        "clean_run_tooltip": "メタデータを取り除いてコピーを書き出し"
                             "ます。",
        "clean_open_local_button": "報告を開く",
        "clean_open_local_tooltip": "詳しい報告を開きます（取り除いた"
                                    "値はここにだけ出ます）。",
        "clean_summary_placeholder": "実行すると結果がここに出ます。",
        "clean_log_tooltip": "実行の記録です。",
        "clean_done": "完了: {cleaned} 件を処理、{refused} 件を拒否、"
                      "{not_applicable} 件は対象外。",

        # Canon 2.3（依頼書 §3.7）: 表の比較のページ。
        "table_diff_tab": "表の比較",
        "table_diff_desc": "2 つの CSV を、キー列で突き合わせて比べ、"
                           "同じ・変更・削除・追加・キー重複を見つけま"
                           "す。",
        "table_diff_a_label": "表 A（CSV）",
        "table_diff_a_tooltip": "1 つ目の表。",
        "table_diff_b_label": "表 B（CSV）",
        "table_diff_b_tooltip": "2 つ目の表。",
        "table_diff_key_label": "キー列",
        "table_diff_key_placeholder": "id（複数は id,region）",
        "table_diff_key_tooltip": "行を識別する列名をカンマ"
                                  "区切りで指定します。",
        "table_diff_output_label": "出力先フォルダ",
        "table_diff_output_tooltip": "処理記録は handoff/ に、行の詳細"
                                     "は報告に入ります。",
        "table_diff_run_button": "比較",
        "table_diff_run_tooltip": "2 つの表を比べます。",
        "table_diff_open_local_button": "報告を開く",
        "table_diff_open_local_tooltip": "行ごとの報告を開きます。",
        "table_diff_summary_placeholder": "実行すると結果がここに出ま"
                                          "す。",
        "table_diff_log_tooltip": "実行の記録です。",
        "table_diff_done": "完了: 同じ {same}、変更 {changed}、削除 "
                           "{removed}、追加 {added}、キー重複 "
                           "{duplicate_keys}。",

        # Canon 2.3（依頼書 §3.7）: 整理のページ。
        "normalize_tab": "テキストと JSON / CSV の整理",
        "normalize_desc": "テキスト・JSON・CSV を、文字コード UTF-8・"
                          "改行のそろったファイルに整えます。文字コード"
                          "は推測しません。UTF-8 でないファイルは、指定"
                          "がなければ拒否されます。",
        "normalize_input_label": "フォルダまたはファイル",
        "normalize_input_tooltip": "整理するテキストファイル（フォルダ"
                                   "またはファイル）。",
        "normalize_output_label": "出力先フォルダ",
        "normalize_output_tooltip": "整えたコピーと処理記録が入りま"
                                    "す。",
        "normalize_encoding_label": "文字コード",
        "normalize_encoding_placeholder": "（空欄: BOM か UTF-8 のみ）",
        "normalize_encoding_tooltip": "読み込みに使う文字コード（例: "
                                      "cp932）。空欄のときは BOM か "
                                      "UTF-8 のファイルだけを読み、その"
                                      "ほかは推測せず拒否します。",
        "normalize_newline_label": "改行コード",
        "normalize_newline_tooltip": "コピーの改行コード（LF、または "
                                     "Windows 向けの CRLF）。",
        "normalize_nfc": "文字を合成する（NFC）",
        "normalize_nfc_tooltip": "コピーに Unicode の NFC を適用しま"
                                 "す。",
        "normalize_check": "観測のみ",
        "normalize_check_tooltip": "処理記録だけを書き、コピーは作りま"
                                   "せん。",
        "normalize_run_button": "実行",
        "normalize_run_tooltip": "整えたコピーを書き出します。",
        "normalize_open_output_button": "出力を開く",
        "normalize_open_output_tooltip": "出力先フォルダを開きます。",
        "normalize_summary_placeholder": "実行すると結果がここに出ま"
                                         "す。",
        "normalize_log_tooltip": "実行の記録です。",
        "normalize_done": "完了: {produced} 件を書き出し、{refused} 件"
                          "を拒否、{observed} 件を観測。",
        # -----------------------------------------------------------
        # 2.5.0（迷わない画面 の依頼）: 「はじめに」画面・サイドバーの
        # 見出し 5・1 文のツールチップ・新しい表示名（変えるのは値だけ。
        # キー名は変えない・§3.5）。
        # -----------------------------------------------------------
        "start_tab": "はじめに",
        "start_tip": "やりたいことを選ぶか、ファイルをドロップすると、"
                     "使える画面がわかります。",
        "start_intro": "やりたいことを選ぶか、ファイルをここにドロップ"
                       "してください。",
        "start_card_before_ai": "AI に渡す前に確認したい",
        "start_card_compare": "ファイルを比べたい・調べたい",
        "start_card_tidy": "ファイルを整えたい",
        "start_card_records": "記録を残したい・確かめたい",
        # 2.8.0: the notes card carries the editor page and the browse
        # page; the title is a want, not an internal word.
        "start_card_notes": "ノートを書きたい・見たい",
        "start_drop_all_label": "ドロップしたすべてを受け付ける画面",
        "start_drop_some_label": "一部だけを受け付ける画面",
        "start_drop_none": "この種類のファイルを受け付ける画面はありません。",
        "start_drop_hint": "ファイルのあるフォルダを指定して使います。",
        "grp_before_ai_tab": "AI に渡す前に",
        "grp_before_ai_tip": "AI に渡す前に、ファイルを確認して整える"
                             "画面のまとまりです。",
        "grp_compare_tab": "比べる・調べる",
        "grp_compare_tip": "ファイルを比べたり、書かれ方を調べたりする"
                           "画面のまとまりです。",
        "grp_tidy_tab": "ファイルを整える",
        "grp_tidy_tip": "ファイルの名前や付帯データ、文字コードを整える"
                        "画面のまとまりです。",
        "grp_records_tab": "記録と確認",
        "grp_records_tip": "一覧・照合コード・抽選の記録を作って確かめる"
                           "画面のまとまりです。",
        "grp_history_tab": "履歴を見る",
        "grp_history_tip": "過去の処理の記録を見直す画面のまとまりです。",
        # 2.53.0 (the Session & Memory page): the seventh group and its
        # page.  The engine's words (review, category, drift, status,
        # error) are named at run time through the memory_* keys below -
        # the completeness test reads the engine's own vocabularies and
        # fails on a missing name, an empty name or a name that is the
        # word itself.
        "grp_memory_tab": "AI の記憶",
        "grp_memory_tip": "AI のクライアントが残した記憶を見る画面の"
                          "まとまりです。",
        "memory_tab": "セッションと記憶",
        "memory_tip": "AI が記録した判断を見渡し、確認し、次のセッションへ"
                      "引き継ぎます。",
        "memory_desc": "AI のクライアントが MCP で書き込んだ記憶を読み、"
                       "人の操作として扱います。判断を見渡して確認し、"
                       "セッションを引き継ぎ、ノートの変更を点検し、"
                       "バックアップを取ります。",
        "memory_db_missing_title": "記憶のファイルがまだありません。",
        "memory_db_missing_body": "このページを開いただけでは、ファイルも"
                                  "フォルダも作りません。先に AI の"
                                  "クライアントが、MCP の --memory-db で"
                                  "書き込みます。ファイルができれば、この"
                                  "ページに判断・到達点・引き継ぎの文・"
                                  "変更検知・バックアップが現れます。",
        "memory_db_missing_place": "このページが見る場所: {path}",
        "memory_list_tab": "一覧",
        "memory_entity_all": "すべてのプロジェクト",
        "memory_review_all": "すべての確認の状態",
        "memory_category_all": "すべてのカテゴリ",
        "memory_search_placeholder": "要約と理由を検索",
        "memory_superseded_cb": "置き換え済みも見る",
        "memory_refresh": "更新",
        "memory_decisions_caption": "判断（{n} 件ずつ）",
        "memory_col_id": "id",
        "memory_col_entity": "プロジェクト",
        "memory_col_category": "カテゴリ",
        "memory_col_summary": "要約",
        "memory_col_review": "確認の状態",
        "memory_col_drift": "変更検知",
        "memory_col_source": "書き込んだクライアント",
        "memory_page_prev": "前へ",
        "memory_page_next": "次へ",
        "memory_page_status": "{total} 件中 {shown} 件",
        "memory_confirm_selected": "確認する",
        "memory_confirm_all": "この絞り込みの提案中をすべて確認",
        "memory_delete_selected": "削除",
        "memory_confirm_dialog_title": "判断を確認する",
        "memory_confirm_dialog_text": "選んだ {n} 件の判断を確認済みに"
                                      "しますか？",
        "memory_confirm_all_dialog_title": "提案中をすべて確認する",
        "memory_confirm_all_dialog_text": "{entity} の提案中の判断を"
                                          "すべて確認済みにしますか？",
        "memory_delete_dialog_title": "判断を削除する",
        "memory_delete_dialog_text": "選んだ {n} 件の判断を削除しますか？"
                                     "チェックポイントは残り、結びつきは"
                                     "外れます。",
        "memory_checkpoint_confirm": "確認",
        "memory_checkpoint_close": "閉じる",
        "memory_checkpoint_open": "開く",
        "memory_checkpoint_delete": "削除",
        "memory_checkpoints_caption": "チェックポイント",
        "memory_cp_col_id": "id",
        "memory_cp_col_entity": "プロジェクト",
        "memory_cp_col_label": "セッション",
        "memory_cp_col_status": "状態",
        "memory_cp_col_review": "確認",
        "memory_cp_col_state": "現在地",
        "memory_cp_col_next": "次",
        "memory_detail_title": "判断 #{id}",
        "memory_detail_id": "id",
        "memory_detail_supersedes": "置き換えた判断",
        "memory_detail_superseded_by": "置き換えられた判断",
        "memory_detail_reason": "理由",
        "memory_detail_chain": "置き換えの連なり",
        "memory_detail_checkpoints": "含むチェックポイント",
        "memory_detail_note": "紐づけたノート",
        "memory_detail_drift": "変更検知",
        "memory_detail_source": "書き込んだクライアント",
        "memory_detail_created": "記録した時刻",
        "memory_detail_review": "確認の状態",
        "memory_detail_entity": "プロジェクト",
        "memory_detail_category": "カテゴリ",
        "memory_detail_summary": "要約",
        "memory_detail_close": "閉じる",
        "memory_handoff_tab": "引き継ぎ",
        "memory_handoff_desc": "開いたままの到達点とその判断を、エンジンが"
                               "書く持ち運べる文の形にして、次のセッションへ"
                               "渡せます。",
        "memory_handoff_entity": "プロジェクト",
        "memory_handoff_session": "セッション名（任意）",
        "memory_handoff_session_latest": "（最新のオープン）",
        "memory_handoff_show": "表示",
        "memory_handoff_copy": "コピー",
        "memory_handoff_save": "保存",
        "memory_handoff_save_tip": "新しい .md に保存します。既存の"
                                   "ファイルは上書きしません。",
        "memory_handoff_empty": "このプロジェクトの、開いたままの到達点は"
                                "ありません。",
        "memory_handoff_copied": "クリップボードにコピーしました。",
        "memory_handoff_saved": "{path} に保存しました。",
        "memory_handoff_exists": "同名のファイルがあるため保存しません"
                                 "でした。",
        "memory_handoff_save_title": "引き継ぎの文の保存先",
        "memory_audit_tab": "点検",
        "memory_audit_desc": "記録が指すノートと、選んだフォルダを、"
                             "エンジンの点検で比べます。",
        "memory_audit_root": "ノートのフォルダ",
        "memory_audit_pick": "選ぶ...",
        "memory_audit_run": "点検する",
        "memory_audit_counts_caption": "5 つの状態の件数",
        "memory_audit_col_state": "状態",
        "memory_audit_col_count": "件数",
        "memory_audit_records_caption": "unlinked 以外の記録",
        "memory_audit_col_kind": "種類",
        "memory_audit_col_id": "id",
        "memory_audit_col_entity": "プロジェクト",
        "memory_audit_col_drift": "変更検知",
        "memory_admin_tab": "管理",
        "memory_admin_db": "記憶のファイル",
        "memory_admin_db_pick": "選ぶ...",
        "memory_admin_db_note": "空なら既定の場所（~/.sieve-tray/"
                                "memory.db）。選ぶと覚えます。",
        "memory_admin_refresh": "更新",
        "memory_stats_title": "集計",
        "memory_stats_col_word": "項目",
        "memory_stats_col_count": "件数",
        "memory_stats_decisions_total": "判断（合計）",
        "memory_stats_checkpoints_total": "チェックポイント（合計）",
        "memory_stats_entities": "プロジェクト数",
        "memory_check_title": "点検",
        "memory_check_run": "点検する",
        "memory_check_col_integrity": "整合性",
        "memory_check_col_version": "形式",
        "memory_check_col_decisions": "判断",
        "memory_check_col_checkpoints": "チェックポイント",
        "memory_backup_run": "バックアップ",
        "memory_backup_tip": "選んだ新しいファイルに複写します。元の"
                             "ファイルは読むだけです。",
        "memory_backup_done": "保存しました（整合性 {integrity}、判断 {d} "
                              "件、チェックポイント {c} 件）。",
        "memory_backup_title": "バックアップの保存先",
        "memory_export_run": "Markdown に書き出す",
        "memory_export_proposed_cb": "提案中も含める",
        "memory_export_tip": "選んだ新しいフォルダに書き出します。中身の"
                             "ある既存フォルダは拒まれます。",
        "memory_export_done": "判断 {d} 件・チェックポイント {c} 件を {n} "
                              "個のファイルに書き出しました。",
        "memory_export_title": "Markdown の書き出し先",
        "memory_done_confirm": "{n} 件の判断を確認済みにしました。",
        "memory_done_confirm_all": "{entity} の提案中の判断をすべて"
                                   "確認済みにしました。",
        "memory_done_delete": "{n} 件の判断を削除しました。",
        "memory_done_cp_confirm": "チェックポイント #{id} を確認済みに"
                                  "しました。",
        "memory_done_cp_status": "チェックポイント #{id} を {status} に"
                                 "しました。",
        "memory_done_cp_delete": "チェックポイント #{id} を削除しました。",
        # 2.54.0: 診断の 5 種類（キーはエンジンの DOCTOR_KINDS の綴り。
        # 完全性の試験が語彙をたどる）、引き継ぎの履歴の数、管理の
        # タブの操作の文とダイアログ
        "memory_doctor_proposed_backlog": "提案中の記録がたまっています",
        "memory_doctor_open_checkpoints": "開いたままの到達点が"
                                          "多すぎます",
        "memory_doctor_duplicate_decision": "同じ文の判断が"
                                            "重複しています",
        "memory_doctor_note_modified": "紐づけたノートが"
                                       "書き変わっています",
        "memory_doctor_note_missing": "紐づけたノートがありません",
        "memory_handoff_history": "履歴",
        "memory_handoff_history_tip": "本文に折り込む過去のセッションの"
                                      "数（0〜10）。",
        "memory_doctor_title": "診断",
        "memory_doctor_run": "診断する",
        "memory_doctor_caption": "診断が見つけたこと",
        "memory_doctor_col_kind": "種類",
        "memory_doctor_col_entity": "プロジェクト",
        "memory_doctor_col_detail": "件数・id",
        "memory_doctor_done": "見つかったことはありません。",
        "memory_dump_run": "全記録を書き出す",
        "memory_dump_tip": "選んだ場所に新しいダンプファイルを 1 つ"
                           "書きます。既存のファイルは上書きしません。",
        "memory_dump_title": "ダンプの書き出し先",
        "memory_dump_done": "{path} に判断 {d} 件と到達点 {c} 件を"
                            "書き出しました。",
        "memory_import_run": "取り込む...",
        "memory_import_title": "取り込むダンプファイル",
        "memory_import_keep_review_cb": "元の確認の状態を保つ",
        "memory_import_keep_review_tip": "別の場所から来た記録を、"
                                         "確認済みのまま取り込みます。",
        "memory_import_dialog_title": "ダンプの取り込み",
        "memory_import_dialog_text": "ダンプの記録をすべて、この記憶の"
                                     "ファイルに取り込みます。",
        "memory_import_done": "判断 {ad} 件と到達点 {ac} 件を追加しました"
                              "（スキップ：判断 {sd} 件・到達点 {sc} 件。"
                              "マスク {r} 件）。",
        "memory_rename_run": "プロジェクト名を変える",
        "memory_rename_old": "変わる前",
        "memory_rename_new": "変わった後",
        "memory_rename_done": "{old} を {new} に変えました"
                              "（判断 {d} 件・到達点 {c} 件）。",
        "memory_forget_run": "プロジェクトを削除する",
        "memory_forget_dialog_title": "プロジェクトを削除",
        "memory_forget_dialog_text": "{entity} の記録をすべて削除します。"
                                     "確認のために、プロジェクトの名前を"
                                     "入力してください。",
        "memory_forget_done": "{entity} を削除しました"
                              "（判断 {d} 件・到達点 {c} 件）。",
        "memory_prune_date": "この日より前",
        "memory_prune_date_placeholder": "YYYY-MM-DD",
        "memory_prune_run": "試走する",
        "memory_prune_apply": "実行する",
        "memory_prune_caption": "試走が見つけた削除の候補",
        "memory_prune_col_kind": "種類",
        "memory_prune_col_count": "件数",
        "memory_prune_col_ids": "id",
        "memory_prune_kind_decisions": "置き換えられた判断",
        "memory_prune_kind_checkpoints": "閉じた到達点",
        "memory_prune_dialog_title": "古い記録を整理",
        "memory_prune_dialog_text": "試走が見つけた判断 {d} 件と"
                                    "到達点 {c} 件を削除します。",
        "memory_prune_done": "判断 {d} 件と到達点 {c} 件を整理しました。",
        "memory_prune_trial_empty": "試走が見つけた削除の候補は"
                                    "ありません。",
        # 2.57.0: ノートのずれを直す 2 つの操作（動いたノートの付け替えと、
        # 編集したノートの受け入れ。試走の答えを先に見せ、対話の承諾で
        # 実行する。ノートのフォルダは設定に覚えたものに従う）
        "memory_relink_run": "試走する",
        "memory_relink_apply": "実行する",
        "memory_relink_caption": "試走が見つけた付け替え",
        "memory_relink_moves_caption": "付け替え先が 1 つに決まったもの",
        "memory_relink_unmatched_caption": "決まらないもの",
        "memory_relink_col_from": "元のパス",
        "memory_relink_col_to": "新しいパス",
        "memory_relink_col_path": "パス",
        "memory_relink_col_candidates": "候補の数",
        "memory_relink_col_decisions": "判断",
        "memory_relink_col_checkpoints": "到達点",
        "memory_relink_after_caption": "適用後の 5 つの状態の件数",
        "memory_relink_empty": "試走が見つけた付け替えはありません。",
        "memory_relink_dialog_title": "動いたノートを付け替える",
        "memory_relink_dialog_text": "試走が見つけた付け替え {n} 件を"
                                     "適用します。",
        "memory_relink_done": "{n} 件を付け替えました。",
        "memory_refresh_note": "ノートのパス",
        "memory_refresh_note_placeholder": "b.md",
        "memory_refresh_run": "試走する",
        "memory_refresh_apply": "実行する",
        "memory_refresh_caption": "試走が見つけた受け入れ",
        "memory_refresh_col_note": "ノート",
        "memory_refresh_col_decisions": "判断",
        "memory_refresh_col_checkpoints": "到達点",
        "memory_refresh_after_caption": "受け入れ後の 5 つの状態の件数",
        "memory_refresh_empty": "このノートには受け入れる編集が"
                                "ありません。",
        "memory_refresh_dialog_title": "編集したノートを受け入れる",
        "memory_refresh_dialog_text": "ノート {n} の現在の内容を、"
                                      "判断 {d} 件と到達点 {c} 件の"
                                      "新しい基準にします。",
        "memory_refresh_done": "ノート {n} を受け入れました。",
        # 2.55.0: 図のタブ（エンジンの答えをバイト一致で表示し、描画は
        # 図の表示と同じ部品を使う。コピーと保存は引き継ぎタブの流儀）
        "memory_diagram_tab": "図",
        "memory_diagram_desc": "選んだプロジェクトの記録を Mermaid の"
                               "テキストで見ます。エンジンの答えをそのまま"
                               "（バイト一致で）表示し、描画は図の表示と"
                               "同じ部品を使います。この操作は記憶を"
                               "読むだけで、書きません。",
        "memory_diagram_entity": "プロジェクト",
        "memory_diagram_kind": "種類",
        "memory_diagram_kind_flow": "流れ図",
        "memory_diagram_kind_timeline": "年表",
        "memory_diagram_confirmed": "確認済みだけ",
        "memory_diagram_limit": "件数の上限",
        "memory_diagram_limit_tip": "それぞれの新しいほうから取る件数"
                                    "（1〜100。初期値はエンジンの既定 "
                                    "40）。",
        "memory_diagram_show": "図のテキスト",
        "memory_diagram_draw": "描いて見る",
        "memory_diagram_copy": "コピー",
        "memory_diagram_decisions": "判断",
        "memory_diagram_checkpoints": "チェックポイント",
        "memory_diagram_edges": "線",
        "memory_diagram_dates": "日付",
        "memory_diagram_truncated": "件数の上限を超えた記録があり、"
                                    "新しいほうから表示しています。",
        "memory_diagram_pick_project": "先にプロジェクトを"
                                       "選んでください。",
        "memory_diagram_copied": "図のテキストをコピーしました。",
        "memory_diagram_save": "保存...",
        "memory_diagram_save_tip": "mermaid の囲みで包んで新しい .md "
                                   "ファイル 1 つに保存します。既存の"
                                   "ファイルは上書きしません。",
        "memory_diagram_save_title": "図のテキストの保存先",
        "memory_diagram_exists": "そのファイルは既にあります。上書きして"
                                 "いません。",
        "memory_diagram_saved": "{path} に保存しました。",
        # 2.56.0: 現状と変更のタブ（エンジンの値とエンジンのマークダウンを
        # バイト一致で見せる。読むだけで書かない）
        "memory_overview_tab": "現状",
        "memory_overview_desc": "プロジェクトごとに 1 行ずつ：判断の件数、"
                                "開いたままの到達点と、そのセッションの"
                                "行き先。行を選ぶと、一覧と引き継ぎがその"
                                "プロジェクトに絞り込まれます。",
        "memory_overview_refresh": "更新",
        "memory_overview_col_entity": "プロジェクト",
        "memory_overview_col_decisions": "判断",
        "memory_overview_col_proposed": "提案中",
        "memory_overview_col_open": "開いた到達点",
        "memory_overview_col_label": "最新の到達点",
        "memory_overview_col_next": "次の作業",
        "memory_overview_truncated": "プロジェクトの上限を超えたため、"
                                     "先頭の {n} 件を表示しています。",
        "memory_overview_none": "記憶にはまだプロジェクトがありません。",
        "memory_overview_handed": "一覧と引き継ぎを {entity} に"
                                  "絞り込みました。",
        "memory_changes_tab": "変更",
        "memory_changes_desc": "ある日付や到達点から動いたもの：エンジンの"
                               "マークダウンをそのまま（バイト一致で）"
                               "表示します。この操作は記憶を読むだけで、"
                               "書きません。",
        "memory_changes_entity": "プロジェクト",
        "memory_changes_entity_all": "すべて",
        "memory_changes_since": "起点",
        "memory_changes_since_date": "日付",
        "memory_changes_since_checkpoint": "到達点",
        "memory_changes_limit": "件数の上限",
        "memory_changes_limit_tip": "答えが運ぶ変更の件数（1〜200。初期値は"
                                    "エンジンの既定 100）。",
        "memory_changes_show": "変更を見る",
        "memory_changes_copy": "コピー",
        "memory_changes_copied": "変更のテキストをコピーしました。",
        "memory_changes_save": "保存...",
        "memory_changes_save_tip": "新しい .md ファイル 1 つに保存します。"
                                   "既存のファイルは上書きしません。",
        "memory_changes_save_title": "変更のテキストの保存先",
        "memory_changes_exists": "そのファイルは既にあります。上書きして"
                                 "いません。",
        "memory_changes_saved": "{path} に保存しました。",
        "memory_changes_pick": "先に日付か到達点を選んでください。",
        "memory_changes_decisions": "判断",
        "memory_changes_checkpoints": "チェックポイント",
        "memory_changes_truncated": "件数の上限を超えた変更があり、"
                                    "新しいほうから表示しています。",
        "memory_handoff_budget": "文字数の上限",
        "memory_handoff_budget_tip": "エンジンが保つ文字数（100〜20000。"
                                     "空 = 上限なし）。",
        "memory_handoff_budget_too_long": "必須の部分が上限に収まりません。"
                                          "上限を上げるか、空にして"
                                          "ください。",
        # 2.53.0: the engine's own words, named at run time (the keys
        # spell the word; the values name it in this language).  The
        # completeness test walks the engine's ERROR_WORDS,
        # REVIEW_STATES, DECISION_CATEGORIES, DRIFT_STATES and
        # CHECKPOINT_STATUSES and fails on a missing or empty name or
        # on a name that is the word itself.
        "memory_error_invalid_category": "カテゴリが、エンジンの 5 語の"
                                         "どれでもありません。",
        "memory_error_invalid_review": "確認の状態が、エンジンの 2 語の"
                                       "どれでもありません。",
        "memory_error_invalid_status": "チェックポイントの状態が open でも"
                                       " closed でもありません。",
        "memory_error_invalid_entity": "プロジェクト名が、エンジンの名前の"
                                       "規則に従っていません。",
        "memory_error_invalid_actor": "操作の主体が、人でも AI の"
                                      "クライアントでもありません。",
        "memory_error_invalid_option": "指定が正しくありません。",
        "memory_error_empty_text": "必須の文が空です。",
        "memory_error_too_long": "文が、エンジンの上限より長いです。",
        "memory_error_path_not_allowed": "その場所は指定できません"
                                         "（記憶のファイル自身やその隣"
                                         "など）。",
        "memory_error_target_not_found": "対象の記録が、記憶の中に"
                                         "ありません。",
        "memory_error_receipt_not_found": "記録が指すレシートが"
                                          "ありません。",
        "memory_error_invalid_digest": "ダイジェストの形が、エンジンの"
                                       "規則に従っていません。",
        "memory_error_supersede_conflict": "その記録は、すでに別の記録に"
                                           "置き換えられています。",
        "memory_error_human_only": "この操作は人だけが行えます。AI の"
                                   "クライアントは行えません。",
        "memory_error_db_inside_root": "記憶のファイルは、ノートの"
                                       "フォルダの中に置けません。",
        "memory_error_db_unusable": "記憶のファイルを、データベースとして"
                                    "読めません。",
        "memory_error_db_version_unsupported": "記憶のファイルの形式が、"
                                               "このエンジンが読めるものより"
                                               "新しいです。",
        "memory_error_not_found": "画面が求めた記録がありません。",
        "memory_error_out_exists": "保存先がすでにあるため、何も"
                                   "書きませんでした。",
        "memory_error_invalid_dump": "ダンプファイルの形が、エンジンの"
                                     "規則に従っていません。",
        "memory_error_dump_version_unsupported": "ダンプファイルの形式が、"
                                                 "このエンジンが読めるものより"
                                                 "新しいです。",
        "memory_error_entity_exists": "そのプロジェクト名には、すでに"
                                      "記録があります。",
        "memory_error_confirm_mismatch": "確認のための名前が、消す相手の"
                                         "プロジェクト名と一致しません。",
        "memory_error_invalid_history": "履歴の数が、エンジンの 0〜10 の"
                                        "範囲の外です。",
        "memory_error_invalid_date": "日付が、エンジンの YYYY-MM-DD の"
                                     "形に従っていません。",
        "memory_review_proposed": "提案中",
        "memory_review_confirmed": "確認済み",
        "memory_category_goal": "目的",
        "memory_category_context": "文脈",
        "memory_category_implementation": "実装",
        "memory_category_caveat": "注意",
        "memory_category_learning": "学び",
        "memory_drift_fresh": "そのまま",
        "memory_drift_modified": "書き換え済み",
        "memory_drift_missing": "見つからない",
        "memory_drift_unlinked": "結びつきなし",
        "memory_drift_unverified": "未確認",
        "memory_status_open": "開いたまま",
        "memory_status_closed": "閉じた",
        "gate_tip": "フォルダの中身を、人に渡してよい形に整えて書き出します。",
        "crowd_tip": "表の中の、個人を特定できる情報を、置き換えて"
                     "分からなくします。",
        "doc_tip": "フォルダの文書に、人には見えない文字が隠れていないか"
                   "調べます。",
        "cohort_tip": "複数の人の提出物を比べて、似すぎる部分を見つけます。",
        "text_tip": "二つの文章を比べて、似ている部分を報告します。",
        "code_tip": "二つのプログラムを比べて、似ている部分を報告します。",
        "audit_tip": "『すべて』『必ず』のような言い切りの文を、一覧にして"
                     "確認します。",
        "table_diff_tip": "二つの CSV の表を、指定したキーの列で"
                          "突き合わせて比べます。",
        "rename_tip": "フォルダのファイル名を、決めた規則で付け直す案を"
                      "作ります（すぐには変えません）。",
        "clean_tip": "作成者・日時・位置情報などの付帯情報（メタデータ）を、"
                     "取り除きます。",
        "normalize_tip": "テキストや JSON / CSV の文字コードと改行を、"
                         "そろった形に整えます。",
        "manifest_tip": "フォルダのファイルの一覧と、確かめ用の照合コードを"
                        "作ります。",
        "draw_tip": "名簿の順番を決めて、あとから確かめられる形で"
                    "班分けします。",
        "history_tip": "これまでの走査の記録を見直します。",
        "sanitize_history_tip": "マスキング（氏名などの伏せ字）処理の記録を"
                                "見直します。",
        # -----------------------------------------------------------------
        # v2.7.0（ノートを見るページ）: Sieve Notes の vault を読み取り専用で
        # 観察する。閉じた語は表示文字列に載せる（日英の表示名＋かっこに元の
        # 語）。語の集合そのものはデータとして複製しない - 呼び出し時に
        # sieve_notes モジュールから読む（NO-T09）。
        # -----------------------------------------------------------------
        "grp_notes_tab": "ノート",
        "grp_notes_tip": "ノートの vault を読み取り専用で観察します。",
        "notes_tab": "ノートを見る",
        # 2.8.0（エディタ画面）: カードの説明から内部の語を
        # なくす。利用者が持っているのはノートのフォルダ。
        "notes_tip": "ノートのフォルダを読み取り専用で観察します。概要・所見・"
                     "リンク図・タグ・整理の計画。",
        "notes_input_label": "vault のフォルダ",
        "notes_input_placeholder": "ノートの vault フォルダを選んでください",
        "notes_input_tooltip": "vault のフォルダは読むだけです。観察は何も "
                               "書き込みません。",
        "notes_hidden_cb": "隠しフォルダも含める",
        "notes_hidden_tooltip": "エンジンが既定で外すフォルダ（.obsidian、"
                                ".trash、logseq、.git）も読みます。",
        "notes_run_button": "観察",
        "notes_run_tooltip": "概要・所見・タグの観察を窓の外で走らせます。"
                             "リンク図と整理の計画にはそれぞれのボタンが "
                             "あります。",
        "notes_overview_tab": "概要",
        "notes_findings_tab": "所見",
        "notes_graph_tab": "リンク図",
        "notes_tags_tab": "タグ",
        "notes_plan_tab": "整理の計画",
        "notes_col_note": "ノート",
        "notes_col_item": "項目",
        "notes_col_value": "値",
        "notes_total": "ノート数",
        "notes_link_type_wikilink": "ウィキリンク (wikilink)",
        "notes_link_type_embed": "埋め込み (embed)",
        "notes_link_type_markdown_link": "マークダウンリンク (markdown_link)",
        "notes_link_type_block_ref": "ブロック参照 (block_ref)",
        "notes_link_state_resolved": "解決 (resolved)",
        "notes_link_state_broken": "壊れ (broken)",
        "notes_link_state_ambiguous": "曖昧 (ambiguous)",
        "notes_link_state_fragment_missing": "断片なし (fragment_missing)",
        "notes_orphan": "孤立ノート",
        "notes_excluded_dirs": "除外したフォルダ",
        "notes_skip_symlink_skipped": "シンボリックリンク回避 (symlink_skipped)",
        "notes_skip_too_large": "大きすぎる (too_large)",
        "notes_skip_unreadable": "読めない (unreadable)",
        "notes_skip_unsupported_encoding": "対応しない文字コード "
                                           "(unsupported_encoding)",
        "notes_skip_file_limit": "ファイル数上限 (file_limit)",
        "notes_col_path": "ノート",
        "notes_h_resolved": "解決",
        "notes_h_broken": "壊れ",
        "notes_h_ambiguous": "曖昧",
        "notes_h_fragment_missing": "断片なし",
        "notes_h_wikilink": "ウィキリンク",
        "notes_h_embed": "埋め込み",
        "notes_h_markdown_link": "マークダウンリンク",
        "notes_h_block_ref": "ブロック参照",
        "notes_col_backlinks": "被リンク",
        "notes_col_collapsed": "折りたたみ",
        "notes_col_comments": "コメント",
        "notes_col_math_blocks": "数式ブロック",
        "notes_col_math_inline": "数式（行内）",
        "notes_findings_counts_title": "種類ごとの件数",
        "notes_col_kind": "種類",
        "notes_col_count": "件数",
        "notes_col_line": "行",
        "notes_col_name": "名前",
        "notes_col_candidates": "候補",
        "notes_kind_broken_link": "壊れたリンク (broken_link)",
        "notes_kind_ambiguous_link": "曖昧なリンク (ambiguous_link)",
        "notes_kind_fragment_missing": "見つからない断片 (fragment_missing)",
        "notes_kind_orphan_note": "孤立ノート (orphan_note)",
        "notes_kind_duplicate_name": "重複する名前 (duplicate_name)",
        "notes_kind_empty_note": "空のノート (empty_note)",
        "notes_kind_skipped_file": "読み飛ばしたファイル (skipped_file)",
        "notes_kind_fence_no_language": "言語指定のないコードフェンス (fence_no_language)",
        "notes_kind_heading_jump": "見出しレベルの飛び (heading_jump)",
        "notes_kind_missing_front_key": "欠落した frontmatter キー (missing_front_key)",
        "notes_kind_unreferenced_attachment": "参照のない添付 (unreferenced_attachment)",
        "notes_kind_duplicate_note_content": "重複するノート本文 (duplicate_note_content)",
        "notes_kind_property_missing_required": "必須のプロパティキーがない (property_missing_required)",
        "notes_kind_property_type_mismatch": "プロパティの型が違う (property_type_mismatch)",
        "notes_kind_property_value_not_allowed": "プロパティの値が選択肢にない (property_value_not_allowed)",
        "notes_kind_property_key_variant": "プロパティキーの表記ゆれ (property_key_variant)",
        "notes_kind_search_invalid": "読めない検索 (search_invalid)",
        "notes_kind_search_empty": "0 件の検索 (search_empty)",
        "notes_kind_view_invalid": "読めない表 (view_invalid)",
        "notes_kind_view_empty": "0 件の表 (view_empty)",
        "notes_kind_canvas_invalid": "読めないキャンバス (canvas_invalid)",
        "notes_kind_canvas_file_missing": "見つからないファイルを指す"
                                          "キャンバス "
                                          "(canvas_file_missing)",
        "search_error_bad_json": "定義ファイルが読めない (bad_json)",
        "search_error_bad_schema": "定義ファイルの書式が違う (bad_schema)",
        "search_error_bad_name": "名前の書き方が違う (bad_name)",
        "search_error_duplicate_name": "同じ名前が重複 (duplicate_name)",
        "search_error_bad_where": "条件の形が違う (bad_where)",
        "search_error_bad_predicate": "条件が読めない (bad_predicate)",
        "search_error_too_many": "数が上限を超える (too_many)",
        "search_error_name_not_found": "その名前の検索はない (name_not_found)",
        "search_reason_bad_syntax": "書き方が違う (bad_syntax)",
        "search_reason_unknown_predicate": "対応していない条件 (unknown_predicate)",
        "search_reason_bad_glob": "パターンが読めない (bad_glob)",
        "notes_graph_view_label": "図の種類",
        "notes_graph_format_label": "形式",
        "notes_graph_draw": "図を描く",
        "notes_graph_draw_tooltip": "選んだ図の種類と形式で、リンク図の観察を"
                                    "窓の外で走らせます。",
        "notes_graph_save": "保存...",
        "notes_graph_save_tooltip": "エンジンの出力文字列をファイルにそのまま"
                                    "書きます。",
        "notes_graph_placeholder": "図を描くと、ここに入ります。",
        # 2.47.0: リンク図を絞る項目（中心のノート・深さ・保存済みの
        # 検索・色分け・孤立の印。語はエンジンの定数に乗る）
        "notes_graph_focus_label": "中心のノート",
        "notes_graph_focus_whole": "(全体)",
        "notes_graph_focus_tooltip": "選んだノートの周りだけを描きます。"
                                     "選択を外すと全体に戻ります。",
        "notes_graph_focus_pick": "一覧の選択を入れる",
        "notes_graph_focus_pick_tooltip": "概要の表で選んでいるノートを"
                                          "中心の欄に入れます。",
        "notes_graph_depth_label": "深さ",
        "notes_graph_depth_tooltip": "中心のノートから、何ステップまでを"
                                     "残すか。",
        "notes_graph_search_label": "絞り込み",
        "notes_graph_search_none": "(絞り込みなし)",
        "notes_graph_search_tooltip": "選んだ保存済みの検索に当たるノート"
                                      "だけを描きます。一覧は保存済みの"
                                      "検索の画面と同じです。",
        "notes_graph_search_reload": "読み直す",
        "notes_graph_search_reload_tooltip": "保存済みの検索の一覧を、"
                                             "もう一度読みます。",
        "notes_graph_search_broken": "定義ファイルが読めない: {word}",
        "notes_graph_color_label": "色分け",
        "notes_graph_color_tooltip": "ノートを色分けし、結果の脇に凡例を"
                                     "出します。",
        "notes_graph_color_none": "なし",
        "notes_graph_color_tag": "タグ",
        "notes_graph_color_folder": "フォルダ",
        "notes_graph_orphans": "孤立ノートに印",
        "notes_graph_orphans_tooltip": "リンクのないノートを破線で"
                                       "描きます。",
        "notes_graph_svg_only": "見た目と孤立の印は、svg の形式のときだけ"
                                "効きます。",
        "notes_graph_legend_title": "凡例",
        "notes_graph_legend_name": "名前",
        "notes_graph_legend_color": "色",
        "notes_graph_legend_count": "件数",
        "notes_graph_error_focus_not_found": "中心のノートが vault にない "
                                             "(focus_not_found)",
        "notes_graph_error_graph_empty": "絞り込みで 0 件になった "
                                         "(graph_empty)",
        # 2.45.0: キャンバスのタブ（一覧と状態、行の図。語は
        # エンジンの返す値に乗る）
        "notes_canvas_tab": "キャンバス",
        "notes_canvas_run": "一覧を作る",
        "notes_canvas_run_tooltip": "vault の .canvas の一覧を、数と"
                                   "状態つきで、窓の外で作ります。",
        "notes_canvas_totals": "{count} 件のキャンバス",
        "notes_canvas_col_path": "パス",
        "notes_canvas_col_nodes": "ノード",
        "notes_canvas_col_edges": "矢印",
        "notes_canvas_col_files": "ファイル",
        "notes_canvas_col_missing": "見つからない",
        "notes_canvas_col_status": "状態",
        "notes_canvas_placeholder": "行を開くと、キャンバスの図を出します。",
        "notes_canvas_detail_item": "{name}（{piece}）",
        # 2.50.0: the calendar tab (the month box's choices ride the
        # vault's own dated months, the week start the engine's own
        # CALENDAR_WEEK_STARTS, the words the engine's own returns)
        "notes_calendar_tab": "カレンダー",
        "notes_calendar_month_label": "月",
        "notes_calendar_month_placeholder": "YYYY-MM",
        "notes_calendar_month_tooltip": "描く月を YYYY-MM で選びます。"
                                        "最初は vault の日付のあるノート"
                                        "の最も新しい月が入ります。"
                                        "別の月を書けばその月を描きます。",
        "notes_calendar_pick_month": "月を選んでください。この vault には"
                                     "日付のあるノートがありません。",
        # 2.52.0：年の表示は同じタブに乗ります（既定は月。画面と動作は
        # 2.51.0 のままです）。
        "notes_calendar_period_label": "月か年",
        "notes_calendar_period_tooltip": "描く期間を選びます。月は既定で"
                                         "2.51.0 と同じ画面、年は"
                                         "エンジンの年間カレンダーを"
                                         "描きます。",
        "notes_calendar_period_month": "月",
        "notes_calendar_period_year": "年",
        "notes_calendar_year_label": "年",
        "notes_calendar_year_tooltip": "描く年を YYYY で入れます。最初は"
                                       "vault の最も新しい年が入ります。"
                                       "別の年を入れるとその年を描きます。",
        "notes_calendar_pick_year": "年を選んでください。この vault には"
                                    "日付のあるノートがありません。",
        "notes_calendar_year_placeholder": "YYYY",
        "notes_calendar_summary_year": "合計 {total}、ノートのある月 "
                                       "{months}",
        "notes_calendar_week_start_label": "週の始まり",
        "notes_calendar_week_start_mon": "月曜",
        "notes_calendar_week_start_sun": "日曜",
        "notes_calendar_week_start_tooltip": "1 週の始まりの曜日"
                                             "（エンジンの選択肢のまま）。",
        "notes_calendar_overlay_cb": "期限のタスクを重ねる",
        "notes_calendar_overlay_tooltip": "日付のあるノートに、月内の"
                                          "期限のタスクの件数を重ねます"
                                          "（件数は別々に数えます）。",
        "notes_calendar_draw": "描く",
        "notes_calendar_draw_tooltip": "月間カレンダーを窓の外で描きます。"
                                       "下に日ごとの件数の表が付きます。",
        "notes_calendar_format_label": "形式",
        "notes_calendar_save": "保存...",
        "notes_calendar_save_tooltip": "選んだ形式のエンジンの出力そのもの"
                                       "を、選んだ保存先に書きます。"
                                       "既存のファイルには書きません。",
        "notes_calendar_placeholder": "描くとここにカレンダーが出ます。",
        "notes_calendar_col_day": "日",
        "notes_calendar_col_count": "ノートの件数",
        "notes_calendar_col_tasks": "期限のタスク",
        "notes_calendar_summary": "合計 {total} 件",
        "notes_calendar_summary_tasks": "合計 {total} 件・"
                                        "期限のタスク {tasks_total} 件",
        "notes_calendar_saved": "保存しました：{path}",
        "notes_calendar_saved_html": "保存しました：{path}。"
                                     "html にはノートの見出しとリンクが"
                                     "入ります（エンジンの出力のまま）。",
        "notes_verbatim_label": "sieve_notes の戻り値（そのまま）:",
        "notes_tags_col_name": "タグ",
        "notes_tags_col_notes": "ノート数",
        "notes_tags_col_occurrences": "出現数",
        "notes_tags_col_inline": "本文",
        "notes_tags_col_frontmatter": "frontmatter",
        "notes_tags_total_notes": "ノート数",
        "notes_tags_with_notes": "タグのあるノート",
        "notes_tags_distinct": "タグの種類",
        "notes_tags_occurrences": "タグの出現",
        "notes_tags_frontmatter_ignored": "無視した frontmatter",
        "notes_tags_excluded_dirs": "除外したフォルダ",
        "notes_plan_mode_rules": "規則",
        "notes_plan_mode_order": "並べ方",
        "notes_plan_rules_label": "規則",
        "notes_plan_rules_placeholder": "1 行に 1 規則",
        "notes_plan_rules_tooltip": "規則の文は打ったままエンジンに渡ります。"
                                    "整理は実行せず、観察だけです。",
        "notes_plan_order_label": "並べ方",
        "notes_plan_order_tooltip": "選んだ並べ方をそのままエンジンに"
                                    "渡します。",
        "notes_plan_run": "計画を見る",
        "notes_plan_run_tooltip": "計画の観察を窓の外で走らせます。規則と並べ方"
                                  "はエンジンで排他です - ページはどちらか "
                                  "一方を渡します。",
        "notes_plan_empty": "規則か並べ方を選んで計画を見ると、ここに入ります。",
        "notes_plan_state_move": "移動 (move)",
        "notes_plan_state_stay": "そのまま (stay)",
        "notes_plan_state_unmatched": "規則なし (unmatched)",
        "notes_plan_state_blocked_collision": "衝突で中止 (blocked_collision)",
        # 2.12.0: Markdown の検査とタスク（観察のページ）。2.18.0: 診断の
        # 検査はエンジンの DIAGNOSE_CHECKS の語ごとに 1 つのチェック。
        "notes_check_markdown": "Markdown の検査",
        "notes_check_markdown_tooltip": "診断に見出しの飛び・フェンス・"
                                  "必須キーの検査を加えます。",
        "notes_check_attachments": "使われていない添付を調べる",
        "notes_check_attachments_tooltip": "診断に、どのノートからも"
                                  "参照されていない添付の検査を加えます"
                                  "（unreferenced_attachment）。",
        "notes_check_duplicates": "中身が同じノートを調べる",
        "notes_check_duplicates_tooltip": "診断に、中身が同じノートの"
                                  "グループの検査を加えます"
                                  "（duplicate_note_content）。",
        "notes_alias_resolved": "別名で解決 (alias_resolved)",
        "aliases_resolve_cb": "別名（aliases）でリンクを解決する",
        "aliases_resolve_tooltip": "別名（frontmatter の aliases）を"
                                   "名指すリンクも、その別名をもつ"
                                   "ノートへ解決します。",
        "notes_require_keys_label": "必須のキー",
        "notes_require_keys_placeholder": "カンマ区切り・空欄なら使わない",
        "notes_require_keys_tooltip": "frontmatter に無いキーがあるノートを"
                                      "1 件ずつ報告します。",
        "notes_tasks_tab": "タスク",
        "notes_tasks_totals_title": "合計",
        "notes_tasks_total_notes": "ノート数",
        "notes_tasks_total_with": "タスクのあるノート",
        "notes_tasks_total_open": "未完",
        "notes_tasks_total_done": "完了",
        "notes_tasks_total_other": "その他",
        "notes_tasks_col_open": "未完",
        "notes_tasks_col_done": "完了",
        "notes_tasks_col_other": "その他",
        # 2.50.0: the tasks tab's due month (the words the request
        # pins: due reads 期限が月内, bad_due reads 読めなかった期限;
        # no 期限切れ anywhere - the engine never reads the clock)
        "notes_tasks_due_label": "期限の月",
        "notes_tasks_due_placeholder": "YYYY-MM・空欄なら普段の集計",
        "notes_tasks_due_tooltip": "月を入れると、合計の表に期限の 5 行が"
                                   "足され、ノートごとの表に月内の期限の"
                                   "列が足されます。",
        "notes_tasks_total_due": "期限が月内",
        "notes_tasks_total_due_open": "期限が月内（未完）",
        "notes_tasks_total_due_done": "期限が月内（完了）",
        "notes_tasks_total_due_other": "期限が月内（その他）",
        "notes_tasks_total_bad_due": "読めなかった期限",
        "notes_tasks_col_due": "期限",
        # 2.54.0: タスクのタブのかんばんとサンキー図のテキスト（エンジンの
        # 公開関数が返す文字列を、そのまま表示する）
        "notes_tasks_kanban_btn": "かんばんのテキスト",
        "notes_tasks_flow_btn": "サンキー図のテキスト",
        # 2.56.0: タスクの予定（ガントと年表）のテキストが
        # 隣に加わる
        "notes_tasks_gantt_btn": "予定（ガント）",
        "notes_tasks_timeline_btn": "予定（年表）",
        "notes_tasks_text_copy": "コピー",
        "notes_tasks_text_save": "保存...",
        "notes_tasks_text_save_tip": "```mermaid の囲みで包んで、"
                                     "新しい .md に 1 つ保存します。"
                                     "既存のファイルは上書きしません。",
        "notes_tasks_text_save_title": "保存先",
        "notes_tasks_text_copied": "クリップボードにコピーしました。",
        "notes_tasks_text_saved": "{path} に保存しました。",
        "notes_tasks_text_exists": "保存先がすでにあるため、何も"
                                   "書きませんでした。",
        "notes_tasks_text_truncated": "出力がエンジンの上限を超えたため、"
                                      "文字を切り詰めています。",
        "notes_tasks_text_placeholder": "ボタンを選ぶと、ここに板や流れの"
                                        "文が入ります。",
        "notes_plan_total_notes": "ノート数",
        "notes_plan_col_path": "ノート",
        "notes_plan_col_state": "状態",
        "notes_plan_col_destination": "移動先",
        "notes_plan_col_rule": "規則",
        "notes_plan_transitions": "リンクの状態移り",
        "notes_plan_changed_title": "変わるリンク",
        "notes_plan_col_changed_note": "ノート",
        "notes_plan_col_changed_line": "行",
        "notes_plan_col_changed_type": "リンクの種類",
        "notes_plan_col_changed_from": "移り前",
        "notes_plan_col_changed_to": "移り先",
        "notes_plan_links_before": "移り前のリンク",
        "notes_plan_links_after": "移り後のリンク",
        "notes_plan_order_col_folder": "フォルダ",
        "notes_plan_order_col_rank": "順位",
        "notes_plan_order_col_value": "値",
        "notes_plan_unresolved": "未解決の行",
        # -----------------------------------------------------------------
        # 2.11.0（材料のページ）: ノートの vault から AI に渡す材料の
        # 文面を作り、返ってきた返答を点検する画面。画面は一般の言葉
        # （材料、返答、コピー、保存）を保ち、エンジンの閉じた語
        # （検査の語・エラーの語・返答の段階と状態・確認の原因語）は
        # 表示文字列に載せる（2.7.0 の notes 画面と同じ形）- 集合そのもの
        # は呼び出し時に sieve_notes から読む。エラーの語に対応する
        # 短い案内文の対応表は、この i18n の 1 か所だけに置く。
        # -----------------------------------------------------------------
        "pack_tab": "材料をつくる",
        "pack_tip": "ノートから AI に渡す材料の文面をつくり、検査と"
                    "再現確認をします。",
        "pack_vault_label": "ノートのフォルダ",
        "pack_vault_placeholder": "ノートの vault フォルダを選んでください",
        "pack_vault_tooltip": "vault のフォルダは読むだけです。材料づくりは"
                              "何も書き込みません。",
        "pack_roots_label": "起点のノート（1 行に 1 つ）",
        "pack_roots_placeholder": "1 行に 1 つのノートのパス。例: はじめに.md",
        "pack_hops_label": "ホップ数",
        "pack_hops_tooltip": "選択がたどるリンクの段数。",
        "pack_direction_label": "方向",
        "pack_granularity_label": "粒度",
        "pack_template_label": "テンプレート",
        "pack_template_none": "なし",
        "pack_template_tooltip": "材料をテンプレートで包みます。テンプレートの"
                                 "空欄は下の入力欄に並びます。",
        "pack_asks_label": "テンプレートの空欄",
        "pack_asks_empty": "空欄のあるテンプレートを選ぶと、入力欄が並びます。",
        "pack_goal_label": "目的",
        "pack_goal_placeholder": "材料を何に使うか",
        "pack_constraints_label": "制約",
        "pack_constraints_placeholder": "返答に守らせる規則",
        "pack_budget_label": "予算トークン（0 で指定なし）",
        "pack_diet_cb": "diet（ノートを短くしてから作る）",
        "pack_run_button": "つくる",
        "pack_run_tooltip": "材料づくりを窓の外で走らせ、結果を下に示します。",
        "pack_copy_button": "コピー",
        "pack_copy_tooltip": "材料の文面をクリップボードへ写します。このボタンを"
                             "押したときだけです。",
        "pack_save_button": "ファイルに保存",
        "pack_save_tooltip": "材料の文面と receipt のファイルを書きます。"
                             "このボタンを押したときだけです。",
        "pack_verify_button": "再現確認",
        "pack_verify_tooltip": "保存した材料を receipt で確かめます。"
                               "同じ文面かどうか。",
        "pack_preview_placeholder": "「つくる」を押すと、材料の文面がここに"
                                    "出ます。",
        "pack_saved_status": "材料と receipt のファイルを保存しました。",
        "pack_copy_done": "材料の文面をクリップボードに写しました。",
        "pack_verify_pick": "receipt のファイルを選ぶ",
        "pack_verify_not_json": "そのファイルは receipt のファイルでは"
                                "ありません。",
        "pack_section_preview": "材料の本文",
        "pack_section_notes": "材料のノート",
        "pack_section_totals": "合計",
        "pack_section_inspection": "検査",
        "pack_col_path": "パス",
        "pack_col_granularity": "粒度",
        "pack_col_tokens": "トークン",
        "pack_col_word": "語",
        "pack_col_count": "件数",
        "pack_col_detail": "該当箇所",
        "pack_total_notes": "ノート",
        "pack_total_chars": "文字数",
        "pack_total_lines": "行数",
        "pack_total_bytes": "バイト数",
        "pack_total_tokens": "トークン（目安）",
        "pack_inspection_outside_reference": "材料の外への参照",
        "pack_inspection_broken_link": "切れたリンク",
        "pack_inspection_placeholder_unfilled": "埋まっていない空欄",
        "pack_inspection_over_budget": "予算を超えたノート",
        "pack_error_no_sections": "見出しで分けられるノートがありません。"
                                  "粒度を full にして作ってください。",
        "pack_error_unknown_template": "そのテンプレートの名前はありません。"
                                       "一覧から選んでください。",
        "pack_error_unknown_placeholder": "テンプレートに埋められない空欄が"
                                          "あります。テンプレートの本文を"
                                          "確かめてください。",
        "pack_error_ask_missing": "テンプレートの空欄がまだ空です。テンプレート"
                                  "の欄の下の入力欄をすべて埋めてください。",
        "pack_error_bad_selection": "条件に合うノートがありません。起点の"
                                    "ノートとホップ数を確かめてください。",
        "pack_error_output_exists": "出力先のファイルがすでにあります。"
                                    "別の名前を選んでください。",
        "pack_error_output_inside_vault": "保存先がノートのフォルダの中です。"
                                          "フォルダの外を選んでください。",
        "pack_verify_result": "結果",
        "pack_verify_word_reproduced": "再現しました。保存したファイルは同じ"
                                       "材料の文面です。",
        "pack_verify_word_changed": "変わっています。保存のあとにノートか"
                                    "入力が動きました。",
        "pack_verify_cause_note_changed": "ノートの内容が変わっています",
        "pack_verify_cause_note_missing": "ノートが見つかりません",
        "pack_verify_cause_template_changed": "テンプレートが変わっています",
        "pack_verify_cause_buffer_not_verifiable": "この文面は確かめられません",
        "reply_check_tab": "返答の裏取り",
        "reply_check_tip": "貼り付けた返答の引用とリンクを、直前の材料の"
                           "ノートで裏取ります。",
        "reply_context_none": "先に材料をつくってください。返答の裏取りは"
                              "直前に作った材料の receipt を使います。",
        "reply_context_ready": "直前の材料で裏取ります: {vault}"
                               "（ノート {n} 件）",
        "reply_input_label": "AI の返答",
        "reply_input_placeholder": "返答を貼り付けてください。この欄にある"
                                   "だけで、ファイルには書きません。",
        "reply_run_button": "裏を取る",
        "reply_run_tooltip": "貼り付けた返答の点検を窓の外で走らせます。",
        "reply_quotes_title": "引用",
        "reply_math_title": "数式",
        "reply_links_title": "リンク",
        "reply_totals_title": "合計",
        "reply_col_lines": "返答の行",
        "reply_col_level": "段階",
        "reply_col_chars": "文字数",
        "reply_col_matches": "一致",
        "reply_col_target": "宛先",
        "reply_col_state": "状態",
        "reply_col_reason": "理由",
        "reply_col_scope": "範囲",
        "reply_scope_yes": "材料の中",
        "reply_scope_no": "材料の外",
        "pack_level_exact": "一致（そのまま）",
        "pack_level_spacing": "空白の違いだけ",
        "pack_level_absent": "見つからない",
        "pack_level_short": "短すぎて確かめられない",
        "pack_link_state_resolved": "つながる",
        "pack_link_state_broken": "切れている",
        "pack_link_state_ambiguous": "名前が曖昧",
        "pack_link_state_fragment_missing": "見出しがない",
        "pack_totals_quotes": "引用",
        "pack_totals_math": "数式",
        "pack_totals_links": "リンク",
        "pack_totals_links_in_scope": "材料の中のリンク",
        # -----------------------------------------------------------------
        # 2.8.0（エディタ画面）: sieve_notes の保存の芯を通してノートを
        # 書く。画面は一般の言葉（ノート、保存、元に戻す）を保ち、内部の
        # 語（vault、ブロック構造、受領書、インデックス）を出さない。
        # 閉じた語の集合は表示文字列に載せる（2.7.0 の notes 画面と同じ
        # 形）- 集合そのものは呼び出し時に sieve_notes から読む。
        # -----------------------------------------------------------------
        "editor_tab": "ノートを書く",
        "editor_tip": "選んだノートのフォルダにノートを書きます。保存するまで"
                      "元のファイルは変わりません。",
        "editor_first_hint": "ノートのあるフォルダを選ぶか、同梱のサンプルを"
                             "開いてください。",
        "editor_first_vault_button": "ノートのフォルダを選ぶ",
        "editor_first_sample_button": "サンプルを開く",
        "editor_preparing": "準備中...",
        "editor_vault_dialog_title": "ノートのフォルダを選択する",
        "editor_vault_label": "ノートのフォルダ",
        "editor_vault_missing": "ノートのフォルダが見つかりません。もう一度"
                                "選んでください。",
        "editor_sample_missing": "同梱のサンプルが見つかりません。",
        "editor_index_error": "索引を作れませんでした（{error}）。",
        "editor_search_placeholder": "ノートを探す",
        "editor_new_note_button": "新規ノート",
        "editor_tree_empty": "まだノートがありません。",
        "editor_attachment_tip": "添付はここでは開けません。",
        "editor_read_only_band": "このノートは読み取り専用です。",
        "editor_read_only_reason_symlink": "シンボリックリンクのため編集できません。",
        "editor_read_only_reason_outside_vault": "ノートのフォルダの外のため編集できません。",
        "editor_read_only_reason_too_large": "大きすぎるため編集できません。",
        "editor_read_only_reason_unsupported_encoding": "対応していない文字コードのため編集できません。",
        "editor_read_only_reason_mixed_newline": "改行が混在しているため編集できません。",
        "editor_read_only_reason_unreadable": "読み取れないため編集できません。",
        "editor_status_metrics": "{n}文字 ｜ {lines}行 ｜ {size} ｜ 約{tokens}トークン（目安）",
        "editor_status_selection_prefix": "[選択中] ",
        "editor_status_unencodable_size": "保存できない文字があります",
        "editor_token_tooltip": "※実際の消費トークン数は、使用するAIモデルや"
                                "言語処理の仕様により前後します。",
        "editor_enc_utf_8": "UTF-8",
        "editor_enc_cp932": "CP932",
        "editor_enc_bom_suffix": "（BOM）",
        "editor_newline_lf": "LF",
        "editor_newline_crlf": "CRLF",
        "editor_newline_none": "改行なし",
        "editor_newline_mixed": "混在 (mixed)",
        "editor_menu_file": "ファイル",
        "editor_menu_edit": "編集",
        "editor_menu_view": "表示",
        "editor_menu_new_note": "新規ノート",
        "editor_menu_open_folder": "ノートのフォルダを開く...",
        "editor_menu_open_file": "ファイルを開く...",
        "editor_open_file_filter": "Markdown (*.md)",
        "editor_open_file_missing": "そのファイルは開けませんでした。",
        "editor_open_window_button": "別窓で開く",
        "editor_window_title": "ノートを書く — {folder}",
        "notes_open_window_button": "別窓で開く",
        "notes_window_title": "ノートを見る — {folder}",
        "notes_choose_file_button": "ファイルを選ぶ...",
        "notes_choose_file_dialog": "ノートのファイルを選択",
        "folder_entries_title": "項目の多いフォルダ",
        "folder_entries_confirm": "このフォルダは項目が多いため、読み込みに"
                                  "時間がかかるかもしれません。続けますか",
        "editor_menu_save": "保存",
        "editor_menu_save_as": "別名で保存...",
        # 2.57.0: 差分の対話の閉じるボタン（表示の名前が表になく、
        # 名前の文字がそのまま出ていた）
        "editor_find_close": "閉じる",
        "editor_menu_close_tab": "タブを閉じる",
        "editor_menu_undo": "元に戻す",
        "editor_menu_redo": "やり直し",
        "editor_menu_find": "検索...",
        "editor_menu_replace": "置換...",
        "editor_menu_side_panel": "右側の表示",
        "editor_menu_wrap": "折り返し",
        "editor_menu_font_bigger": "文字を大きく",
        "editor_menu_font_smaller": "文字を小さく",
        "editor_menu_font_reset": "既定のサイズ",
        "editor_menu_line_numbers": "行番号",
        "editor_menu_current_line": "現在行を強調",
        "editor_menu_bracket_jump": "対応する括弧へ移動",
        "editor_menu_invisible_chars": "空白と改行の記号を表示",
        "editor_menu_list_continue": "リストを続ける",
        "editor_menu_auto_bracket": "括弧を自動で閉じる",
        "editor_outline_title": "アウトライン",
        "editor_menu_fold_all": "すべて折りたたむ",
        "editor_menu_expand_all": "すべて展開する",
        "editor_menu_split": "画面を左右に分割",
        "editor_menu_unsplit": "分割を解除",
        "editor_split_sync": "スクロールを同期する",
        "editor_menu_duplicate_line": "行を複製",
        "editor_menu_move_line_up": "行を上へ移動",
        "editor_menu_move_line_down": "行を下へ移動",
        "editor_menu_delete_line": "行を削除",
        # 2.26.0: the bookmarks, the snippets and the word completion
        "editor_menu_bookmark_toggle": "栞を付け外し",
        "editor_menu_bookmark_next": "次の栞",
        "editor_menu_bookmark_prev": "前の栞",
        "editor_menu_snippets": "スニペット…",
        "editor_menu_word_complete": "単語補完",
        "editor_menu_code_scratch": "コードブロックを試し実行で開く",
        "editor_snippet_title": "スニペット",
        "editor_snippet_filter": "絞り込み",
        "editor_snippet_insert": "挿入",
        "editor_snippet_add": "追加…",
        "editor_snippet_delete": "削除",
        "editor_snippet_add_title": "スニペットを追加",
        "editor_snippet_name_label": "名前",
        "editor_snippet_body_label": "本文",
        "editor_snippet_symbols_hint": "本文には {{cursor}}（挿入後のカーソルの位置）と "
                                      "{{date}}・{{time}} が使えます。そのほかの "
                                      "{{...}} はそのままの文字で入ります。",
        "editor_snippet_name_needed": "名前を入れてください。",
        "editor_snippet_duplicate": "同じ名前のスニペットがすでにあります。",
        "editor_snippet_name_date": "日付",
        "editor_snippet_name_time": "時刻",
        "editor_snippet_name_heading": "見出し",
        "editor_snippet_name_table": "表",
        "editor_snippet_name_callout": "コールアウト",
        "editor_snippet_name_code_block": "コードブロック",
        "editor_snippet_name_footnote": "脚注",
        "editor_snippet_name_math_block": "数式ブロック",
        "editor_pending_suffix": "（次の保存で変更）",
        "editor_tab_modified_marker": "●",
        "editor_close_title": "未保存の変更",
        "editor_close_text": "未保存の変更があります。どうしますか？",
        "editor_close_save": "保存",
        "editor_close_discard": "破棄",
        "editor_close_cancel": "取り消し",
        "editor_save_status": "保存しました。",
        "editor_save_as_title": "別名で保存",
        "editor_save_as_name_label": "ノートの名前（フォルダ付きも可）",
        "editor_save_as_exists": "同じ名前のノートがすでにあります。",
        "editor_external_title": "ディスクのファイルが変わっています",
        "editor_external_text": "開いたあとに、ディスク上のファイルが別の内容に"
                                "変わっています。どうしますか？",
        "editor_external_reload": "ディスクの内容を読み込み直す",
        "editor_external_reload_confirm": "編集内容を捨てて、ディスクの内容を"
                                          "読み込み直しますか？",
        "editor_external_save_as": "別名で保存...",
        "editor_external_overwrite": "それでも上書き",
        "editor_external_overwrite_confirm": "ディスクのファイルを、この内容で"
                                             "上書きしますか？",
        "editor_unencodable_title": "保存できません",
        "editor_unencodable_status": "{line}行{column}桁の文字は、このファイルの"
                                     "文字コード（{encoding}）で保存できません。",
        "editor_write_failed_title": "保存できませんでした",
        "editor_write_failed_permission": "保存できませんでした（permission："
                                          "書き込みの許可がない）。ほかで"
                                          "開いている場合は閉じてから、もう一度"
                                          "保存してください。",
        "editor_write_failed_locked": "同期ソフトなどが使っている可能性があります。"
                                      "少し待ってもう一度保存してください。",
        "editor_write_failed_no_space": "ディスクの空きが足りません。空きを"
                                        "増やしてから、もう一度保存してください。",
        "editor_write_failed_other": "保存できませんでした（other）。ノートは"
                                     "未保存のままです。",
        "editor_save_read_only_result": "読み取り専用のため保存できません。",
        "editor_new_note_title": "新規ノート",
        "editor_new_note_name_label": "ノートの名前（フォルダ付きも可）",
        "editor_new_note_name_hint": "フォルダ付きも書けます。拡張子がなければ「.md」を付けます。",
        "editor_new_note_template_label": "ノートの雛形",
        "editor_new_note_create": "作成",
        "editor_template_empty": "空",
        "editor_template_dev_doc": "開発ドキュメント・設計メモ",
        "editor_template_personal": "個人メモ",
        "editor_template_release": "リリースノート・変更履歴",
        "editor_template_writing": "執筆・解説原稿",
        "editor_template_rules": "ルール・チェックリスト・運用手順",
        "editor_template_latex_basic": "LaTeX 数式の基本",
        "editor_template_latex_reference": "LaTeX 数式リファレンス",
        "editor_template_latex_equations": "方程式・連立方程式",
        "editor_template_latex_matrix": "行列・ベクトル",
        "editor_template_latex_statistics": "統計・確率",
        "editor_template_latex_logic": "論理式・集合論",
        "editor_name_error_empty": "ノートの名前を入力してください。",
        "editor_name_error_reserved_char": "使えない文字が含まれています",
        "editor_name_error_reserved_name": "この名前は予約されていて使えません",
        "editor_name_error_trailing_dot_or_space": "名前の末尾をピリオドや空白には"
                                                   "できません",
        "editor_name_error_too_long": "名前が長すぎます",
        "editor_new_note_exists": "同じ名前のノートがあります",
        "editor_preview_menu": "プレビュー",
        "editor_preview_off": "オフ",
        "editor_preview_side": "右に並べる",
        "editor_preview_tab": "切り替える",
        "editor_preview_render_math": "数式を描画する",
        "editor_preview_title": "プレビュー",
        "editor_preview_update": "更新",
        "editor_preview_back": "本文へ",
        "editor_preview_show": "プレビューへ",
        "editor_preview_manual_notice": "文書が大きいため、手動で更新します",
        "editor_preview_error": "プレビューを作れませんでした: {error}",
        "editor_goto_link": "リンク先へ移動",
        "editor_create_missing": "新しいノートとして作る",
        "editor_choose_note_title": "ノートを選ぶ",
        "editor_choose_note_text": "同じ名前のノートが複数あります。開くものを選んでください。",
        "editor_link_target_missing": "リンク先がこのフォルダにありません: {target}",
        "editor_fragment_missing": "見出しがこのノートにありません: {name}",
        "editor_new_note_template_missing": "この配布物にノートの雛形が入っていないため、作成しませんでした。",
        "editor_ask_title": "雛形の入力",
        "editor_ask_label": "{prompt}",
        "editor_ask_hint": "空のままで作成もできます。",
        "editor_recovery_title": "保存前の内容が残っています",
        "editor_recovery_text": "次のノートに、保存前の内容が残っています。"
                                "復元するか、捨ててください。",
        "editor_recovery_base_changed": "元のファイルが変わっています",
        "editor_recovery_restore": "復元する",
        "editor_recovery_discard": "捨てる",
        "editor_recovery_restored": "復元しました（未保存）。保存すると、通常の"
                                    "保存の手順を通ります。",
        "editor_recovery_disabled": "復旧を無効にしました（保存先がノートの"
                                    "フォルダの中のため）。",
        "editor_find_placeholder": "検索",
        "editor_find_replace_placeholder": "置換後",
        "editor_find_case": "大文字小文字を区別",
        "editor_find_regex": "正規表現",
        "editor_find_next": "次へ",
        "editor_find_prev": "前へ",
        "editor_find_replace_one": "置換",
        "editor_find_replace_all": "全置換",
        "editor_find_no_match": "見つかりません。",
        "editor_find_count": "{n} 件ヒット",
        "editor_replace_done": "{n} 件置換しました。",
        "editor_regex_error": "正しくない正規表現です。",
        "editor_highlight_off": "大きいノートのため色分けを切っています",
        "editor_open_error": "開けませんでした（{error}）。",
        "editor_headings_title": "見出し",
        "editor_outlinks_title": "出リンク",
        "editor_backlinks_title": "被リンク",
        "editor_side_panel_title": "詳細",
        "editor_refresh_button": "更新",
        "editor_headings_none": "見出しはありません。",
        "editor_outlinks_none": "出リンクはありません。",
        "editor_backlinks_count": "被リンク {n} 件",
        "editor_backlinks_none": "被リンクはありません。",
        "editor_outlink_candidates": "候補: {cands}",
        "editor_link_state_resolved": "解決 (resolved)",
        "editor_link_state_broken": "切れ (broken)",
        "editor_link_state_ambiguous": "曖昧 (ambiguous)",
        "editor_link_state_fragment_missing": "見出しなし (fragment_missing)",
        "editor_reason_no_such_note": "そのノートはない (no_such_note)",
        "editor_reason_no_such_attachment": "その添付はない (no_such_attachment)",
        "editor_reason_empty_target": "宛先が空 (empty_target)",
        "editor_reason_no_such_block_id": "そのブロックIDはない (no_such_block_id)",
        "editor_reason_heading_missing": "見出しがない (heading_missing)",
        "editor_reason_block_id_missing": "ブロックIDがない (block_id_missing)",
        "editor_reason_several_notes": "候補が複数ある (several_notes)",
        "editor_reason_several_attachments": "添付の候補が複数ある (several_attachments)",
        "editor_reason_several_block_owners": "ブロックの所有が複数ある (several_block_owners)",
        # 2.12.0: 名前の変更と取り消し、HTML への書き出し（エディタのページ）。
        # 拒否語と名前の理由はエンジンの定数に合わせる。
        "editor_rename_button": "名前を変更",
        "editor_rename_tooltip": "リンクはすべて同じ行き先を指したまま"
                                 "変わります。プレビューでは何も書きません。",
        "editor_rename_name_label": "新しい名前",
        "editor_rename_name_placeholder": "現在の名前（.md の拡張子は除く）",
        "editor_rename_preview_button": "プレビュー",
        "editor_rename_execute_button": "実行",
        "editor_rename_undo_button": "直前の名前の変更を戻す",
        "editor_rename_plan_title": "計画（まだ何も書いていません）",
        "editor_rename_col_from": "元",
        "editor_rename_col_to": "先",
        "editor_rename_status_planned": "まだ何も書いていません。"
                                        "実行で書き込みます。",
        "editor_rename_status_executed": "名前を変更しました。"
                                         "ファイル一覧を更新しました。",
        "editor_rename_unsaved_block": "未保存の変更があるノートが、この"
                                       "名前の変更の対象です。保存してから"
                                       "実行してください。",
        "editor_rename_no_log": "まだ戻せる名前の変更がありません。",
        "editor_rename_undo_status": "元に戻しました。ファイル一覧を"
                                     "更新しました。",
        "rename_plan_total_moves": "移動",
        "rename_plan_total_rewrites": "書き換えるリンク",
        "rename_plan_total_ambiguous": "そのままの曖昧リンク",
        "rename_error_not_found": "その名前のノートはこのボールトに"
                                  "ありません。",
        "rename_error_case_only": "大文字と小文字だけの変更は、2 段階で"
                                  "行ってください。",
        "rename_error_target_exists": "同じ名前のノートや添付がすでに"
                                      "あります。",
        "rename_error_invalid_name": "その名前は使えません（{reason}）。",
        "rename_error_invalid_option": "名前の変更の指定が正しくありません。",
        "rename_reason_empty": "名前が空です",
        "rename_reason_reserved_char": "使えない文字が含まれています",
        "rename_reason_reserved_name": "その名前は予約されています",
        "rename_reason_trailing_dot_or_space": "末尾にドットや空白があります",
        "rename_reason_too_long": "名前が長すぎます",
        "rename_undo_word_dry_run": "試し (dry_run)",
        "rename_undo_word_executed": "実行済み (executed)",
        "rename_undo_word_undone": "戻しました (undone)",
        "rename_undo_word_already_undone": "すでに戻っています "
                                           "(already_undone)",
        "rename_undo_word_blocked": "中止 (blocked)",
        "rename_undo_total_moves": "移動したノート",
        "rename_undo_total_links": "書き換えたリンク",
        "rename_undo_total_notes": "書き換えたノート",
        "rename_undo_total_blocked": "中止した項目",
        "editor_html_button": "HTML として書き出す",
        "editor_html_tooltip": "開いているノートを、選んだフォルダへ"
                               "1 つの HTML ファイルに書き出します。",
        "editor_html_folder_label": "書き出し先のフォルダ",
        "editor_html_alias_cb": "同じ名前があれば連番で書く",
        "editor_html_export_button": "書き出す",
        "editor_html_open_button": "開く",
        "editor_html_open_tooltip": "書き出したファイルを既定のアプリで"
                                    "開きます。",
        "editor_html_status_exported": "{name} を書き出しました。",
        "editor_html_unsaved_hint": "未保存の編集があります。保存済みの"
                                    "内容が書き出されます。",
        "editor_html_math_cb": "数式を描画する（MathML）",
        "editor_html_toc_cb": "目次を付ける",
        "editor_html_embeds_cb": "ノートの埋め込みを展開する",
        "editor_html_browser_button": "ブラウザで確認",
        "editor_html_browser_tooltip": "保存済みの内容を数式を描画した HTML で"
                                       "既定のブラウザに開きます。"
                                       "押したときだけです。",
        "export_error_input_not_found": "書き出すノートがボールトに"
                                        "ありません。",
        "export_error_not_a_directory": "書き出し先がフォルダでは"
                                        "ありません。",
        "export_error_output_exists": "同じ名前のファイルが書き出し先に"
                                      "あります。連番をオンにするか、"
                                      "別のフォルダを選んでください。",
        "export_error_output_inside_vault": "書き出し先はボールトの外に"
                                            "してください。",
        "export_error_invalid_option": "書き出しの指定が正しくありません。",
        # 2.15.0: 書き出しの返り値の数式の件数（エディタの状態文と
        # 書き出しページの表）。理由の語はエンジンの閉じた語彙に乗る。
        "math_rendered": "数式の描画",
        "math_not_rendered": "数式の未対応",
        "math_reason_unsupported_command": "未対応の語（unsupported_command）",
        "math_reason_unsupported_environment":
            "未対応の環境（unsupported_environment）",
        "math_reason_unbalanced": "区切りが対応しない（unbalanced）",
        "math_reason_empty": "空の数式（empty）",
        # v2.16.0: the embed expansion states (the export site lane's
        # result table, and the editor's status when the engine return
        # carries them).  The generic prefix rides both lanes.
        "embed_expand_expanded": "展開された埋め込み (expanded)",
        "embed_expand_cycle": "循環した埋め込み (cycle)",
        "embed_expand_depth_limit": "深さ制限を超えた埋め込み "
                                    "(depth_limit)",
        "embed_expand_fragment_missing": "先のない埋め込み "
                                         "(fragment_missing)",
        # v2.23.0: 脚注を描く選択（エディタの書き出し行、書き出し
        # ページのサイトと電子書籍、スライドページ）と、書き出しの
        # 返り値の脚注の件数。件数の名前はすべての書き出しで同じ
        # 1 組で、括弧の中の語はエンジンの返り値の名前そのもの。
        "footnotes_draw_cb": "脚注を描く",
        "footnotes_draw_tooltip":
            "書き出しに脚注 [^id] を描きます。参照された定義は番号付きで"
            "ファイルの末尾に集まり、件数が結果に乗ります。",
        "footnote_rendered": "描いた脚注 (rendered)",
        "footnote_undefined": "定義のない参照 (undefined)",
        "footnote_unused": "参照のない定義 (unused)",
        # v2.27.0（書き出しの選択）: 書き出しのページ（サイトと電子書籍）、
        # スライドのページ、編集画面の書き出しパネルに加わる色分け・
        # 用紙・向きの選び方、電子書籍の著者・説明・表紙、そして
        # 返り値の色分けと表紙の行。選び方の語はエンジンの
        # EXPORT_HIGHLIGHT / EXPORT_PAPER / EXPORT_ORIENTATION の
        # とおりで、下の語ごとのキーはその語一式に揃えてある。結果の行の
        # 言語の語は、返り値の語をそのまま見せる。
        "export_highlight_label": "色分け",
        "export_highlight_tooltip": "書き出すページのコードブロックを"
                                    "色分けします（エンジンの語の"
                                    "とおり）。",
        "export_highlight_none": "色分けしない",
        "export_highlight_syntax": "構文ごとに色分け",
        "export_paper_label": "用紙",
        "export_paper_tooltip": "書き出すページの印刷の用紙の"
                                "サイズです。",
        "export_paper_unspecified": "未指定",
        "export_paper_a4": "A4",
        "export_paper_a5": "A5",
        "export_paper_b5": "B5",
        "export_paper_letter": "レター",
        "export_orientation_label": "向き",
        "export_orientation_tooltip": "書き出すページの印刷の向きです。",
        "export_orientation_unspecified": "未指定",
        "export_orientation_portrait": "縦",
        "export_orientation_landscape": "横",
        "export_margin_label": "余白",
        "export_margin_tooltip": "書き出すページの印刷の余白です。",
        "export_margin_unspecified": "未指定",
        "export_margin_narrow": "狭い",
        "export_margin_normal": "標準",
        "export_margin_wide": "広い",
        "export_epub_author_label": "著者",
        "export_epub_author_placeholder": "空欄なら著者を渡しません",
        "export_epub_author_tooltip": "電子書籍の著者です。空欄のときは、"
                                      "著者を渡しません（エンジンの"
                                      "既定のまま）。",
        "export_epub_description_label": "説明",
        "export_epub_description_placeholder": "空欄なら説明を渡しません",
        "export_epub_description_tooltip": "電子書籍の説明です。空欄の"
                                           "ときは、説明を渡しません"
                                           "（エンジンの既定のまま）。",
        "export_epub_publisher_label": "出版者",
        "export_epub_publisher_placeholder": "空欄なら出版者を渡しません",
        "export_epub_publisher_tooltip": "電子書籍の出版者です。空欄の"
                                         "ときは、出版者を渡しません"
                                         "（エンジンの既定のまま）。",
        "export_epub_rights_label": "権利",
        "export_epub_rights_placeholder": "空欄なら権利を渡しません",
        "export_epub_rights_tooltip": "電子書籍の権利の表記です。空欄の"
                                      "ときは、権利を渡しません"
                                      "（エンジンの既定のまま）。",
        "export_epub_cover_label": "表紙",
        "export_epub_cover_tooltip": "電子書籍の表紙の画像です。vault の"
                                     "中の png / jpg / jpeg / gif から"
                                     "選びます。",
        "export_epub_cover_none": "なし",
        "highlight_blocks": "色分け",
        "highlight_blocks_value": "{n} ブロック（{langs}）",
        "highlight_plain": "色分けなし",
        "epub_cover": "表紙",
        "epub_cover_value": "{path}（{n} バイト）",
        "epub_cover_page_value": "{path}（{n} バイト）、表紙ページあり",

        # 2.13.0: エディタの変換（文書 ⇔ アウトライン）
        "editor_convert_button": "変換",
        "editor_convert_tooltip": "開いているノートを文書とアウトラインの"
                                  "形の間で変換します。",
        "editor_convert_to_outline_button": "アウトラインに変換",
        "editor_convert_to_document_button": "文書に変換",
        "editor_convert_shape_value": "現在の形: {shape}",
        "editor_convert_direction_value": "方向: {frm} から {to} へ",
        "editor_convert_section_kept_shape": "そのまま残るものと、"
                                             "形が変わるもの",
        "editor_convert_output_label": "変換後のテキスト",
        "editor_convert_output_placeholder": "変換後のテキストが出ます。"
                                             "元のノートは変わりません。",
        "editor_convert_roundtrip_value": "往復の確認: {verdict}",
        "editor_convert_save_name_label": "新しいノートの名前",
        "editor_convert_save_button": "新しいノートとして保存",
        "editor_convert_save_tooltip": "変換後のテキストを新しいノートに"
                                       "書きます。元のノートは変わりません。",
        "editor_convert_open_new_cb": "保存したあと、新しいノートを開く",
        "dialect_document": "文書 (document)",
        "dialect_outline": "アウトライン (outline)",
        "convert_kept_kept_as_text_fold_state": "折りたたみの状態 "
                                                "(kept_as_text_fold_state)",
        "convert_kept_kept_as_text_block_id": "ブロックの id "
                                              "(kept_as_text_block_id)",
        "convert_kept_kept_as_text_properties": "プロパティ "
                                                "(kept_as_text_properties)",
        "convert_kept_kept_as_text_frontmatter": "フロントマター "
                                                 "(kept_as_text_frontmatter)",
        "convert_kept_kept_as_text_unsupported": "対応外の部分 "
                                                 "(kept_as_text_unsupported)",
        "convert_shape_list_became_paragraphs": "リストが段落になりました "
                                                "(list_became_paragraphs)",
        "convert_shape_ordered_list_became_bullets": "番号つきリストが"
                                                     "箇条書きになりました "
                                                     "(ordered_list_became_bullets)",
        "convert_shape_lists_merged": "リストが連結しました (lists_merged)",
        "round_trip_same": "元と同じ (same)",
        "round_trip_differs": "元と違う (differs)",
        "convert_save_saved": "{name} として保存しました。",
        "convert_save_exists": "同じ名前のノートがすでにあります。"
                               "何も書かれていません。",
        "convert_save_invalid_name": "その名前はノートの名前に使えません"
                                     "（{reason}）。",
        "convert_error_input_not_found": "ノートが vault にありません。",
        "convert_error_not_a_directory": "指定がフォルダではありません。",
        "convert_error_output_exists": "同じ名前のノートがすでにあります。"
                                       "何も書かれていません。",
        "convert_error_dialect_mismatch": "そのテキストはすでにその形です。",
        "convert_error_already_in_target": "そのテキストはすでに先の形です。",
        "convert_error_read_failed": "テキストを読めません。",
        # 2.13.0: 書き出しのページ（vault → 静的 HTML）
        "export_site_tab": "書き出し",
        "export_site_tip": "ノートをリンクの通じる静的な HTML に書き出します。",
        "export_site_vault_label": "ノートのフォルダ",
        "export_site_vault_placeholder": "書き出すノートのフォルダ",
        "export_site_vault_tooltip": "サイトのもとになるノートのフォルダです。",
        "export_site_scope_all": "vault 全体",
        "export_site_scope_roots": "起点からたどる",
        "export_site_roots_label": "起点のノート（1 行に 1 つ）",
        "export_site_roots_placeholder": "はじめに",
        "export_site_hops_label": "ホップ数",
        "export_site_hops_tooltip": "選択がリンクをいくつたどるかです。",
        "export_site_direction_label": "方向",
        "export_site_direction_tooltip": "選択がたどる方向です。",
        "export_site_lang_label": "言語",
        "export_site_lang_tooltip": "サイト内の案内の言葉です。",
        "export_site_frontmatter_cb": "フロントマターも出す",
        "export_site_attachments_cb": "添付をコピーする",
        "selection_component_cb": "連結成分だけに絞る",
        "selection_component_tooltip": "ルートからリンクで届くノートだけを"
                                       "残します。",
        "selection_where_label": "条件（1 行に 1 つ）",
        "selection_where_placeholder": "tag:t",
        "selection_where_tooltip": "1 行に 1 つの述語を書きます。"
                                   "エンジンの書式のまま書いてください。",
        "selection_where_hint": "使える語: {words}。",
        "selection_exclude_label": "除外（1 行に 1 つの相対パス）",
        "selection_exclude_placeholder": "dup1.md",
        "selection_exclude_tooltip": "1 行に 1 つの相対パスを書きます。"
                                     "書いたノートは選択から外れます。",
        "export_site_confirm_button": "確認",
        "export_site_confirm_tooltip": "一時フォルダで書き出しを実行して"
                                       "件数を表に出し、一時フォルダを"
                                       "消します。何も残りません。",
        "export_site_section_result": "書き出しの件数",
        "export_site_total_pages": "ページ数",
        "export_site_total_attachments": "添付の数",
        "export_site_total_files": "ファイルの数",
        "export_site_manifest": "manifest_sha256",
        "export_site_link_resolved": "解決したリンク (resolved)",
        "export_site_link_outside": "選択の外へのリンク (outside)",
        "export_site_link_broken": "壊れたリンク (broken)",
        "export_site_link_ambiguous": "曖昧なリンク (ambiguous)",
        "export_site_link_fragment_missing": "先の見出しがないリンク "
                                             "(fragment_missing)",
        "export_site_embed_attached": "添付がある埋め込み (attached)",
        "export_site_embed_unresolved": "未解決の埋め込み (unresolved)",
        "export_site_status_preview_done": "確認は一時フォルダで実行され、"
                                           "一時フォルダは消えました。"
                                           "何も残っていません。",
        "export_site_outdir_label": "書き出し先",
        "export_site_outdir_placeholder": "vault の外のフォルダ",
        "export_site_overwrite_cb": "同じ名前のファイルを上書きする",
        "export_site_math_cb": "数式を描画する（MathML）",
        "export_site_toc_cb": "目次を付ける",
        "export_site_embeds_cb": "ノートの埋め込みを展開する",
        # v2.18.0: テーマの表示名は書き出しの 3 か所で共通。タグ・日付の
        # ページの種類は書き出しのページだけ
        "export_theme_label": "テーマ",
        "export_theme_tooltip": "書き出すページの見た目のテーマ"
                                "（エンジンの語のとおり）。",
        "export_theme_default": "標準",
        "export_theme_dark": "暗い",
        "export_theme_print": "印刷向け",
        "export_site_tag_pages_cb": "タグのページを作る",
        "export_site_tag_pages_tooltip": "タグごとに、そのタグをもつ"
                                         "ノートの一覧のページを"
                                         "書き出します。",
        "export_site_date_pages_cb": "日付のページを作る",
        "export_site_date_pages_tooltip": "日付ごとに、その日のノートの"
                                          "一覧のページを書き出します。",
        "export_site_tag_pages": "タグのページ",
        "export_site_date_pages": "日付のページ",
        "export_site_preview_stale": "選択が変わりました。書き出しの前に、"
                                     "もう一度「確認」を行ってください。",
        "export_site_run_button": "書き出す",
        "export_site_run_tooltip": "書き出し先のフォルダにサイトを書きます。"
                                   "このボタンを押したときだけです。",
        "export_site_open_out_button": "書き出し先を開く",
        "export_site_open_out_tooltip": "書き出し先のフォルダを既定の"
                                        "アプリで開きます。押したとき"
                                        "だけです。",
        "export_site_open_sitemap_button": "サイトマップを開く",
        "export_site_open_sitemap_tooltip": "sitemap.html を既定のアプリで"
                                            "開きます。押したときだけです。",
        "export_site_error_input_not_found": "ノートのフォルダがありません。",
        "export_site_error_not_a_directory": "書き出し先がフォルダでは"
                                             "ありません。",
        "export_site_error_output_exists": "書き出し先に同じ名前のファイルが"
                                           "すでにあります。何も書かれて"
                                           "いません。上書きをオンにするか、"
                                           "別のフォルダを選んでください。",
        "export_site_error_output_inside_vault": "書き出し先はノートの"
                                                 "フォルダ（vault）の外に"
                                                 "してください。",
        "export_site_error_output_collision": "複数のページが同じ名前に"
                                              "なります。何も書かれて"
                                              "いません。",
        "export_site_error_invalid_arguments": "書き出しの指定が正しく"
                                               "ありません。",
        "export_site_error_invalid_option": "書き出しの指定が正しく"
                                            "ありません。",
        # v2.48.0（リンク図の項目）: Sieve Notes 0.38.0 の追加項目 —
        # 各ページの被リンク、近傍のリンク図と深さ、サイト全体の
        # リンク図のページ、グラフの色分け。色の語の名前はリンク図
        # タブのキーと同じ（同じ語は同じ名前）。結果の通知は結果の
        # 上に名前で出ます。下のキーはエンジンの EXPORT_SITE_NOTICE
        # _WORDS の全語を賄います。
        "export_site_backlinks_cb": "各ページに被リンクを載せる",
        "export_site_backlinks_tooltip": "そのページにリンクを張った"
                                         "ノートの一覧を、ページの下に"
                                         "載せる。",
        "export_site_localgraph_cb": "各ページに近傍のリンク図を載せる",
        "export_site_localgraph_tooltip": "そのページの近くのノートだけを"
                                          "描いた小さなリンク図を、ページ"
                                          "に載せる。",
        "export_site_localdepth_label": "深さ",
        "export_site_localdepth_tooltip": "近傍をたどるリンクの段数"
                                          "（1〜3）。近傍のリンク図を"
                                          "載せるときだけ選べます。",
        "export_site_graphpage_cb": "サイト全体のリンク図のページを書く",
        "export_site_graphpage_tooltip": "サイトのノート全体を描いた"
                                         " graph.html を一つ書く。",
        "export_site_graphcolor_label": "グラフの色分け",
        "export_site_graphcolor_tooltip": "図のノートをタグやフォルダの"
                                          "色で分ける。リンク図を書く"
                                          "項目が一つオンのときだけ"
                                          "選べます。",
        # 2.51.0（カレンダーの項目）: Sieve Notes 0.41.0 の書き出しの
        # 追加項目。月間カレンダーは「日付のページ」がオンのときだけ、
        # 期限のタスクは「月間カレンダー」がオンのときだけ選べる。
        # 選べないときは、その理由が項目の下の 1 行に出る（エンジンの
        # invalid_option を画面で作らせない）。
        "export_site_calendar_cb": "月間カレンダーを日付のページに出す",
        "export_site_calendar_tooltip": "日付のページに、その月のノートの"
                                        "月間カレンダーを一枚載せます。",
        "export_site_tasks_cb": "期限のタスクを重ねる",
        "export_site_tasks_tooltip": "カレンダーの日に、その日に期限に"
                                     "なるタスクを重ねて示します。",
        "export_site_calendar_rule": "月間カレンダーは、日付のページが"
                                     "オンのときだけ出せます。",
        "export_site_tasks_rule": "期限のタスクは、月間カレンダーが"
                                  "オンのときだけ重ねられます。",
        "export_site_notice_graph_empty": "ノートが 0 件のため "
                                          "graph.html は書かれません"
                                          "でした (graph_empty)",
        "export_site_manifest_same": "書き出しました。manifest_sha256 は"
                                     "確認と同じです。",
        "export_site_manifest_differs": "書き出しましたが、manifest_sha256 が"
                                        "確認と違います。",
        "export_site_hint_vault_changed": "考えられる理由: vault が確認の"
                                          "あとに変わりました。",
        # v2.19.0（書き出しの形式）: ページはサイトと電子書籍の 2 つの
        # 形式を書けます。vault・選択・言語・フロントマター・数式・
        # 別名の解決はサイトと共通で、下のキーは書式の行、書名、
        # 保存先のファイル、電子書籍の結果の行と拒否の案内だけ。
        "export_format_label": "書式",
        "export_format_tooltip": "このページが書くもの: リンクの通じる"
                                 "HTML のサイトか、電子書籍（EPUB）の"
                                 "ファイル 1 つ。",
        "export_format_site": "サイト（HTML）",
        "export_format_epub": "電子書籍（EPUB）",
        "export_epub_title_label": "書名",
        "export_epub_title_placeholder": "空欄ならエンジンの既定の書名",
        "export_epub_title_tooltip": "電子書籍の書名です。空欄のときは、"
                                     "書名を渡しません（エンジンの既定の"
                                     "まま）。",
        "export_epub_outfile_label": "保存先のファイル",
        "export_epub_outfile_placeholder": "notes.epub",
        "export_epub_browse_file": "保存ファイルを選択...",
        "export_epub_chapters": "章の数",
        "export_epub_attachments": "本に入った添付の数",
        "export_epub_attachments_skipped": "本に入らなかった添付の数",
        "export_epub_link_resolved": "解決したリンク (resolved)",
        "export_epub_link_outside": "選択の外へのリンク (outside)",
        "export_epub_link_broken": "壊れたリンク (broken)",
        "export_epub_link_ambiguous": "曖昧なリンク (ambiguous)",
        "export_epub_link_fragment_missing": "先の見出しがないリンク "
                                             "(fragment_missing)",
        "export_epub_embed_attached": "添付がある埋め込み (attached)",
        "export_epub_embed_unresolved": "未解決の埋め込み (unresolved)",
        "export_epub_sha256": "sha256",
        "export_epub_sha_same": "書き出しました。sha256 は確認と"
                                "同じです。",
        "export_epub_sha_differs": "書き出しましたが、sha256 が確認と"
                                   "違います。",
        "export_epub_error_input_not_found": "ノートのフォルダが"
                                             "ありません。",
        "export_epub_error_not_a_directory": "書き出す vault が"
                                             "フォルダではありません。",
        "export_epub_error_output_exists": "保存先のファイルがすでに"
                                           "あります。何も書かれて"
                                           "いません。上書きをオンに"
                                           "するか、別の名前を選んで"
                                           "ください。",
        "export_epub_error_output_inside_vault": "保存先のファイルは"
                                                 "ノートのフォルダ"
                                                 "（vault）の外に"
                                                 "してください。",
        "export_epub_error_output_collision": "複数の章が同じ名前に"
                                              "なります。何も書かれて"
                                              "いません。",
        "export_epub_error_invalid_arguments": "書き出しの指定が正しく"
                                               "ありません。",
        "export_epub_error_invalid_option": "書き出しの指定が正しく"
                                            "ありません。",
        # v2.16.0（スライドのページ）: スライド書き出しの語はエンジンの
        # 返り値に乗る。下のキーはページ自身の表示文と拒否の案内だけ。
        "slides_tab": "スライド",
        "slides_tip": "ノート 1 つをスライドにして、ブラウザで開きます。",
        "slides_vault_label": "Vault",
        "slides_vault_placeholder": "ノートのフォルダを選んでください",
        "slides_vault_tooltip": "スライドにするノートがある vault です。",
        "slides_note_label": "ノート",
        "slides_note_placeholder": "スライドにするノート（例: deck や "
                                   "ideas/plan）",
        "slides_note_tooltip": "vault 内の相対パスで 1 つ指定します"
                               "（.md は省けます）。",
        "slides_split_label": "区切り",
        "slides_split_tooltip": "ノートをスライドに分ける基準: 水平線・"
                                "見出し 1・見出し 2。",
        "slides_lang_label": "言語",
        "slides_lang_tooltip": "スライドの表示の言語です。",
        "slides_attachments_cb": "添付をコピーする",
        "slides_browser_button": "ブラウザで確認",
        "slides_browser_tooltip": "Tray の保存領域にスライドを書き出し、"
                                  "既定のブラウザで開きます。押したときだけ"
                                  "です。",
        "slides_section_result": "結果",
        "slides_outdir_label": "書き出し先",
        "slides_outdir_placeholder": "vault の外のフォルダ",
        "slides_alias_cb": "同じ名前のファイルを別名にする",
        "slides_run_button": "書き出す",
        "slides_run_tooltip": "書き出し先のフォルダにスライドを書きます。"
                              "このボタンを押したときだけです。",
        "slides_open_out_button": "書き出し先を開く",
        "slides_open_out_tooltip": "書き出し先のフォルダを既定のアプリで"
                                   "開きます。押したときだけです。",
        "slides_open_slides_button": "スライドを開く",
        "slides_open_slides_tooltip": "書き出したスライドを既定のアプリで"
                                      "開きます。押したときだけです。",
        "slides_status_browser_done": "スライドをブラウザで開きました。",
        "slides_status_exported": "書き出しました。",
        "slides_count": "スライドの枚数",
        "slides_split": "区切り",
        "slides_attachments": "添付の数",
        "slides_link_resolved": "解決したリンク (resolved)",
        "slides_link_outside": "vault の外へのリンク (outside)",
        "slides_link_broken": "壊れたリンク (broken)",
        "slides_link_ambiguous": "曖昧なリンク (ambiguous)",
        "slides_link_fragment_missing": "先の見出しがないリンク "
                                        "(fragment_missing)",
        "slides_embed_attached": "添付がある埋め込み (attached)",
        "slides_embed_unresolved": "未解決の埋め込み (unresolved)",
        "slides_path": "ファイル",
        "slides_sha256": "sha256",
        # v2.18.0: 発表者ノートの語はエンジンの EXPORT_SLIDES_SPEAKER_NOTES
        # のとおり。結果の行は返り値が値をもつときだけ出る
        "slides_speaker_label": "発表者ノート",
        "slides_speaker_tooltip": "スライドの発表者コールアウトの扱い: "
                                  "残す（スライドに残る）・隠す"
                                  "（スライドから外す）・分けて書き出す"
                                  "（スライドと発表者ノートの 2 つの"
                                  "ファイル）。",
        "slides_speaker_keep": "残す",
        "slides_speaker_hide": "隠す",
        "slides_speaker_split": "分けて書き出す",
        "slides_speaker_with_notes": "発表者ノートのあるスライド",
        "slides_speaker_notes": "発表者ノート",
        "slides_notes_path": "発表者ノートのファイル",
        "slides_notes_sha256": "発表者ノートの sha256",
        "slides_open_notes_button": "発表者ノートを開く",
        "slides_open_notes_tooltip": "書き出した発表者ノートのファイルを"
                                     "既定のアプリで開きます。押した"
                                     "ときだけです。",
        "slides_error_input_not_found": "ノートのフォルダまたはノートが"
                                        "ありません。",
        "slides_error_not_a_directory": "書き出し先がフォルダではありません。",
        "slides_error_output_inside_vault": "書き出し先はノートのフォルダ"
                                            "（vault）の外にしてください。",
        "slides_error_output_exists": "書き出し先に同じ名前のファイルが"
                                      "すでにあります。何も書かれていません。"
                                      "別名にするか、別のフォルダを"
                                      "選んでください。",
        "slides_error_empty_note": "ノートにスライドに分ける内容が"
                                   "ありません。",
        "slides_error_invalid_option": "書き出しの指定が正しくありません。",
        # 2.49.0: エンジン 0.40.0 が出すカレンダー道具の語（日付のついた
        # ノートの月間カレンダー）。tray はまだカレンダーのレーンを
        # 持たない。名前は道具のレーンの接頭辞に乗り、語彙の試験は
        # エンジンが床の後に加えた系を引き続き覆う。
        "calendar_error_bad_month": "月の書き方が正しくありません。",
        "calendar_error_input_not_found": "入力のボールトがありません。",
        "calendar_error_not_a_directory": "入力のパスがフォルダでは"
                                          "ありません。",
        "calendar_error_bad_year": "年の書き方が正しくありません。",
        "calendar_error_output_exists": "出力先のファイルがすでに"
                                        "あります。",
        "calendar_error_invalid_option": "カレンダーの指定が正しく"
                                         "ありません。",
        # 2.14.0 (the attachments page): the observation's words ride
        # the engine's own return values (the state words, the command
        # word); the keys below carry the page's own display strings
        # and the refusal guidance only.
        "attachments_tab": "添付",
        "attachments_tip": "どのノートがどの添付を使っているか、使われていない"
                           "ものはどれか、同じ中身の重複はどれかを一覧で見ます。",
        "attachments_vault_label": "Vault",
        "attachments_vault_placeholder": "観測するノートのフォルダを選択して"
                                         "ください",
        "attachments_vault_tooltip": "添付を観測する vault です。観測以外は"
                                     "何も読みません。",
        "attachments_run_button": "観測",
        "attachments_run_tooltip": "添付の観測を 1 回実行します（オプションは"
                                   "エンジンの既定のまま）。",
        "attachments_summary_title": "要約",
        "attachments_filter_label": "表示:",
        "attachments_filter_all": "すべて",
        "attachments_filter_unreferenced": "使われていない",
        "attachments_filter_referenced": "使われている",
        "attachments_filter_duplicates": "重複のあるもの",
        "attachments_col_path": "パス",
        "attachments_col_bytes": "バイト",
        "attachments_col_refs": "参照元の数",
        "attachments_col_state": "状態",
        "attachments_col_sha256": "sha256",
        "attachments_total": "添付の数",
        "attachments_used": "使われている数",
        "attachments_unused": "使われていない数",
        "attachments_bytes": "合計バイト",
        "attachments_dup_groups": "重複のグループ数",
        "attachments_dup_files": "重複のファイル数",
        "attachments_empty": "この vault に添付はありません。",
        "attachments_copy_button": "パスをコピー",
        "attachments_copy_tooltip": "選択した行の vault 相対パスをコピーします。",
        "attachments_copy_done": "コピーしました。",
        "attachments_show_folder_button": "フォルダで表示",
        "attachments_show_folder_tooltip": "選択した行のフォルダを開きます（押した"
                                           "ときだけ）。",
        "attachments_save_button": "結果を保存",
        "attachments_save_tooltip": "エンジンの返り値を 1 つの JSON ファイルとして"
                                    "保存します（パス・数・ハッシュ）。",
        "attachments_saved_status": "結果の JSON を保存しました。",
        "attachments_error_input_not_found": "フォルダが存在しません。vault の"
                                             "入力を確認してください。",
        "attachments_error_not_a_directory": "入力はファイルです。ノートの"
                                             "フォルダ自体を選択してください。",
        "editor_attachments_button": "この vault の添付を見る",
        "editor_attachments_tooltip": "添付のページへ移り、この vault を入力欄に"
                                      "入れます。観測は向こうのボタンを押した"
                                      "ときに走ります。",
        "probe_tab": "応答分布を測る",
        "probe_tip": "観測ファイルを読み、宣言した参照との近さを表で見ます。",
        "probe_desc": "観測ファイルを選ぶと、集まった 1 語回答の分布が宣言した"
                      "参照の分布にどれだけ近いかを表で読めます。このページは"
                      "読むだけで、何も書きません。収集もしません。",
        "probe_obs_label": "観測ファイル",
        "probe_obs_tooltip": "1 行に 1 つのファイル。比べる・ゆらぎ・未観測は"
                             "最初の 1 つを、時系列は上から順にすべてを"
                             "使います。",
        "probe_obs_pick": "ファイルを選ぶ...",
        "probe_obs_clear": "空にする",
        "probe_refs_label": "参照ファイル",
        "probe_refs_tooltip": "1 行に 1 つ。「名前=ファイル」か、名前を省いて"
                              "ファイルだけ（名前はファイルの語幹）。名前が"
                              "重複すると実行できません。",
        "probe_refs_pick": "ファイルを選ぶ...",
        "probe_refs_clear": "空にする",
        "probe_declare_label": "宣言する参照",
        "probe_declare_tooltip": "比べる・時系列で、近さを測る相手として"
                                 "宣言する参照の名前。",
        "probe_min_samples_label": "min_samples",
        "probe_min_samples_tooltip": "空欄ならエンジンの既定（引数を渡しません）。",
        "probe_min_cells_label": "min_cells",
        "probe_min_cells_tooltip": "空欄ならエンジンの既定（引数を渡しません）。",
        "probe_top_label": "top",
        "probe_top_tooltip": "比べるのみ。宣言した参照との距離が大きいセルを"
                             "上からこの数だけ出します。空欄なら渡しません。",
        "probe_gaps_cb": "余裕と変化を付ける",
        "probe_gaps_tooltip": "時系列のみ。行に余裕（room）とその変化"
                              "（room_change）の列を加えます。",
        "probe_run_compare": "比べる",
        "probe_run_compare_tooltip": "観測の分布を参照ごとに比べ、最近傍と"
                                     "余裕を表で出します。",
        "probe_run_stability": "ゆらぎ",
        "probe_run_stability_tooltip": "参照なしで、セルごとの回答のゆらぎを"
                                       "測ります。",
        "probe_run_coverage": "未観測の回答",
        "probe_run_coverage_tooltip": "参照の回答のうち、観測で一度も出なかった"
                                      "割合を見ます。",
        "probe_run_series": "時系列",
        "probe_run_series_tooltip": "複数の観測を順に並べ、行ごとに距離と余裕を"
                                    "見ます。",
        "probe_run_status": "{command}: 終了符号 {n}",
        "probe_notice_too_few": "サンプルの数が足りず、測れていません。"
                                "min_samples・min_cells を下げると測れる"
                                "ことがあります。",
        "probe_need_observation": "観測ファイルを 1 つ以上選んでください。",
        "probe_need_declare": "宣言する参照を選んでください。",
        "probe_need_series": "時系列は観測ファイルを 2 つ以上使います。",
        "probe_usage_error": "呼び出しの形が正しくありません。入力を"
                             "確かめてください。",
        "probe_summary_status": "状態",
        "probe_summary_nearest": "最近傍",
        "probe_summary_margin": "余裕の語",
        "probe_summary_margin_value": "余裕の値",
        "probe_summary_next": "次点の参照",
        "probe_summary_next_distance": "次点との距離",
        "probe_summary_s_obs": "s_obs",
        "probe_summary_common_cells": "共通のセル数",
        "probe_summary_noise": "ゆらぎ",
        "probe_table_references": "参照ごと",
        "probe_table_per_cell": "セルごと",
        "probe_table_top_cells": "距離が大きいセル",
        "probe_table_rows": "時系列の行",
        "probe_col_item": "項目",
        "probe_col_value": "値",
        "probe_col_name": "名前",
        "probe_col_rank": "順位",
        "probe_col_distance": "距離",
        "probe_col_s_ref": "s_ref",
        "probe_col_cell": "セル",
        "probe_col_noise_obs": "noise_obs",
        "probe_col_contribution": "寄与",
        "probe_col_samples": "サンプル数",
        "probe_col_distinct": "違う回答の数",
        "probe_col_mode_share": "最頻の割合",
        "probe_col_noise": "ゆらぎ",
        "probe_col_unseen_samples": "未観測の回答数",
        "probe_col_unseen_share": "未観測の割合",
        "probe_col_unseen": "未観測",
        "probe_col_share": "割合",
        "probe_col_index": "番号",
        "probe_col_file": "ファイル",
        "probe_col_label": "ラベル",
        "probe_col_collected_on": "収集日",
        "probe_col_status": "状態",
        "probe_col_nearest": "最近傍",
        "probe_col_margin": "余裕の語",
        "probe_col_margin_value": "余裕の値",
        "probe_col_s_obs": "s_obs",
        "probe_col_room": "余裕",
        "probe_col_room_change": "余裕の変化",
        "probe_status_within_noise_allowance": "ゆらぎの範囲内",
        "probe_status_beyond_noise_allowance": "ゆらぎの範囲を超える",
        "probe_status_measured": "測れた",
        "probe_status_too_few_samples": "サンプルが足りない",
        "probe_nearest_nearest_is_declared": "宣言した参照が最近傍",
        "probe_nearest_nearest_is_other": "別の参照が最近傍",
        "probe_margin_declared_separated": "宣言した参照と余裕がある",
        "probe_margin_confusable": "混同のおそれ",
        "probe_margin_other_separated": "別の参照と余裕がある",
        "probe_error_unreadable_file": "ファイルを読めませんでした。パスを"
                                       "確かめてください。",
        "probe_error_not_json": "JSON ではありません。ファイルの形式を"
                                "確かめてください。",
        "probe_error_not_object": "JSON の形が違います（オブジェクトでは"
                                  "ありません）。",
        "probe_error_probe_version_mismatch": "ファイルの probe_obs_version "
                                              "が一致しません。",
        "probe_error_unknown_top_key": "使えない一番上の項目があります。",
        "probe_error_missing_top_key": "必要な一番上の項目がありません。",
        "probe_error_meta_not_object": "meta がオブジェクトではありません。",
        "probe_error_unknown_meta_key": "meta に使えない項目があります。",
        "probe_error_meta_value_not_string": "meta の値が文字列では"
                                             "ありません。",
        "probe_error_samples_not_list": "samples が配列ではありません。",
        "probe_error_sample_entry_not_object": "samples の 1 件が"
                                               "オブジェクトではありません。",
        "probe_error_unknown_sample_key": "samples の 1 件に使えない項目が"
                                          "あります。",
        "probe_error_cell_not_string": "セルの名前が文字列ではありません。",
        "probe_error_sample_not_integer": "sample が整数ではありません。",
        "probe_error_answer_not_string": "answer が文字列ではありません。",
        "probe_error_sample_sequence_duplicate": "sample の番号が"
                                                 "重複しています。",
        "probe_error_sample_sequence_gap": "sample の番号に抜けが"
                                           "あります。",
        "probe_error_missing_reference": "参照ファイルがありません。"
                                         "1 行以上書いてください。",
        "probe_error_duplicate_reference_name": "参照の名前が重複しています。"
                                                "名前を変えてください。",
        "probe_error_invalid_reference_spec": "参照の行の形が違います"
                                              "（名前=ファイル）。",
        "probe_error_declared_not_in_references": "宣言した名前が参照に"
                                                  "ありません。",
        "probe_error_invalid_threshold": "閾値の値が正しくありません。",
        # 2.29.0（PDF を整えるページ）：PDF の分割・結合・回転。
        # 拒否の語は pdf モジュール自身の定数に乗る
        # （word_display_key の対応表がこのキーを作る）。完全性の
        # 試験が、同じ定数を土台に日英の両面を確かめる。
        "pdf_tab": "PDF を整える",
        "pdf_tip": "PDF を選んだフォルダへ、分割・結合・回転します。",
        "pdf_desc": "PDF ファイルと出力フォルダを選びます。分割はページ範囲"
                    "ごとかページ数ごとに 1 ファイル、結合は並べた順に 1 つへ、"
                    "回転は選んだページを 90・180・270 度に回します。原本は"
                    "変更せず、出力名が既にあるときは何も書きません。",
        "pdf_op_label": "操作",
        "pdf_op_split": "分割",
        "pdf_op_merge": "結合",
        "pdf_op_rotate": "回転",
        "pdf_input_label": "PDF ファイル",
        "pdf_input_tooltip": "操作が読むファイルです。原本は変更しません。",
        "pdf_input_pick": "PDF を選ぶ...",
        "pdf_input_clear": "空にする",
        "pdf_input_filter": "PDF ファイル (*.pdf)",
        "pdf_output_label": "出力フォルダ",
        "pdf_output_tooltip": "書いたファイルはすべてここに入ります。",
        "pdf_output_pick": "フォルダを選ぶ...",
        "pdf_split_mode_label": "区切り方",
        "pdf_split_mode_ranges": "ページ範囲",
        "pdf_split_mode_n": "1 ファイルのページ数",
        "pdf_ranges_label": "ページ範囲",
        "pdf_ranges_tooltip": "範囲ごとに 1 つのファイル。1-2,3-5 なら "
                              "2 つのファイル。",
        "pdf_n_label": "1 ファイルのページ数",
        "pdf_n_tooltip": "このページ数ごとに 1 ファイル。最後は短くなる"
                         "ことがあります。",
        "pdf_merge_files_label": "PDF ファイル（この順に）",
        "pdf_merge_files_tooltip": "上から下へ、並んでいる順に 1 つに"
                                   "結合します。",
        "pdf_merge_pick": "PDF を追加...",
        "pdf_merge_up": "上へ",
        "pdf_merge_down": "下へ",
        "pdf_merge_remove": "取り除く",
        "pdf_merge_clear": "空にする",
        "pdf_merge_name_label": "出力名",
        "pdf_merge_name_tooltip": "結合 1 ファイルの名前。.pdf がなければ"
                                  "付けます。",
        "pdf_rotate_pages_label": "ページ",
        "pdf_rotate_pages_tooltip": "回すページ。1-3,5 の形。空欄は全部の"
                                    "ページ。",
        "pdf_angle_label": "角度",
        "pdf_angle_value": "{n}°",
        "pdf_run": "実行",
        "pdf_run_tooltip": "選んだフォルダへ、出力をまとめて書きます。",
        "pdf_status_wrote": "{n} 個のファイルを書きました。",
        "pdf_need_input": "PDF ファイルを選んでください。",
        "pdf_need_output": "出力フォルダを選んでください。",
        "pdf_need_merge_files": "結合する PDF を追加してください。",
        "pdf_need_name": "出力名を書いてください。",
        "pdf_col_file": "ファイル",
        "pdf_col_pages": "ページ数",
        "pdf_col_sha256": "sha256",
        "pdf_error_encrypted": "PDF が暗号化されています。暗号化された"
                               "ファイルは扱いません。",
        "pdf_error_unreadable": "PDF を読めませんでした。",
        "pdf_error_range_syntax": "ページ範囲の形が正しくありません。"
                                  "1-2,3-5 の形で書いてください。",
        "pdf_error_range_out_of_bounds": "ファイルのページの範囲外の番号が"
                                         "あります。",
        "pdf_error_range_empty": "ページ範囲が空です。",
        "pdf_error_exists": "出力と同じ名前のファイルが既にあります。"
                            "何も書いていません。",
        # 2.30.0（試し実行ページ）: 4 つの実行環境、閉じた結果の語と
        # 画面上部の 1 行。この 1 行がページの約束のすべて: コードは
        # 利用者の権限で動き、何も保存しない。それ以上の約束の語は
        # ページに載せない。
        "scratch_tab": "試し実行",
        "scratch_tip": "自分のコードの断片を、選んだ言語で試し実行します。",
        "scratch_desc": "コードを貼り、言語とタイムアウトを選んで実行します。"
                        "実行の履歴は残りません。実行の内容（コードそのものも）"
                        "は何も保存しません。",
        "scratch_guard": "あなたの権限で動きます。自分のコードだけを実行して"
                         "ください。",
        "scratch_lang_python": "Python",
        "scratch_lang_node": "JavaScript (Node.js)",
        "scratch_lang_c": "C",
        "scratch_lang_c++": "C++",
        "scratch_lang_label": "言語",
        "scratch_timeout_label": "タイムアウト",
        "scratch_timeout_value": "{n} 秒",
        "scratch_run": "実行",
        "scratch_run_tooltip": "新しい一時フォルダで 1 回だけ実行します。"
                               "終わると（成功・失敗・タイムアウトを問わず）"
                               "フォルダは消えます。",
        "scratch_stop": "停止",
        "scratch_stop_tooltip": "実行中のプロセスと、その子プロセスも止めます。",
        "scratch_code_label": "コード",
        "scratch_stdin_label": "標準入力",
        "scratch_stdout_label": "標準出力",
        "scratch_stderr_label": "標準エラー",
        "scratch_word_ok": "成功",
        "scratch_word_exit_nonzero": "終了コード 0 以外",
        "scratch_word_timeout": "タイムアウト",
        "scratch_word_compile_failed": "コンパイル失敗",
        "scratch_word_runtime_missing": "実行環境なし",
        "scratch_reason_missing": "見つかりません",
        "scratch_result_exit_code": "終了コード {n}",
        "scratch_result_bundled": "アプリ同梱の Python（システムの Python が"
                                  "見つからないとき）",
        "scratch_result_dropped_out": "捨てたバイト数: 標準出力 {n} バイト",
        "scratch_result_dropped_err": "捨てたバイト数: 標準エラー {n} バイト",
        # 2.31.0（ページ画像と OCR のページ）：2 つの操作、閉じた拒否の語と
        # 経路の語。拒否の語は ocr モジュール自身の定数に乗り（対応表は
        # word_display_key が作る）、ページ範囲の語は上の pdf モジュールの
        # 見出し語に乗る。認識の文は精度を約束しない：結果は観測です。
        "ocr_tab": "ページ画像と OCR",
        "ocr_tip": "PDF のページを PNG 画像にし、ページと画像の文字を "
                   "OS 標準の文字認識で読み取ります。",
        "ocr_desc": "入力ファイルと出力フォルダを選びます。ページを画像にするは"
                    "書いたページごとに 1 枚の PNG（75・150・200・300 dpi）を書き、"
                    "文字にする（OCR）は OS 標準の文字認識でページごとに 1 つの "
                    "UTF-8 テキストファイルを書きます。認識の結果は観測です。"
                    "OS の版やその OS が持つ言語で変わることがあり、精度は約束しません。"
                    "原本は変えず、出力名が既にあるときは何も書きません。",
        "ocr_op_label": "操作",
        "ocr_op_raster": "ページを画像にする",
        "ocr_op_text": "文字にする（OCR）",
        "ocr_input_label": "入力ファイル",
        "ocr_input_tooltip": "操作が読む PDF か画像です。原本はそのまま残ります。",
        "ocr_input_pick": "ファイルを選ぶ...",
        "ocr_input_clear": "クリア",
        "ocr_filter_pdf": "PDF ファイル (*.pdf)",
        "ocr_filter_any": "PDF と画像ファイル (*.pdf *.png *.jpg *.jpeg)",
        "ocr_output_label": "出力フォルダ",
        "ocr_output_tooltip": "書いたファイルはすべてここに入ります。",
        "ocr_output_pick": "フォルダを選ぶ...",
        "ocr_ranges_label": "ページ範囲",
        "ocr_ranges_tooltip": "読むページ: 1-2,3。書いたページごとに 1 つの出力。"
                              "画像の入力はページ範囲を読みません。",
        "ocr_dpi_label": "解像度",
        "ocr_dpi_value": "{n} dpi",
        "ocr_dpi_tooltip": "ページ画像のピクセルの密度。既定は 150 dpi です。",
        "ocr_lang_label": "言語",
        "ocr_lang_tooltip": "その OS が実際に使える文字認識の言語一覧。",
        "ocr_lang_refresh": "一覧を更新",
        "ocr_lang_refresh_tooltip": "OS から言語一覧をもう一度読みます。言語機能を"
                                    "追加した後に使います。",
        "ocr_run": "実行",
        "ocr_run_tooltip": "出力をまとめて選んだフォルダに書きます。",
        "ocr_stop": "停止",
        "ocr_stop_tooltip": "実行中のプロセスと、その子プロセスも止めます。",
        "ocr_need_input": "入力ファイルを選んでください。",
        "ocr_need_output": "出力フォルダを選んでください。",
        "ocr_need_language": "言語を選んでください。先に一覧を更新してください。",
        "ocr_col_page": "ページ",
        "ocr_col_dims": "寸法",
        "ocr_col_chars": "文字数",
        "ocr_col_sha256": "sha256",
        "ocr_word_os_unsupported": "この OS ではこのページは使えません。",
        "ocr_word_runtime_missing": "このマシンでは OS の文字認識の機能が"
                                    "使えません。",
        "ocr_word_language_missing": "選んだ言語は OS の文字認識の言語一覧に"
                                     "ありません。",
        "ocr_word_image_too_large": "画像が OS の文字認識の上限"
                                    "（Windows では 10000 ピクセル）を"
                                    "超えています。",
        "ocr_word_encrypted": "PDF が暗号化されています。暗号化されたファイルは"
                              "扱いません。",
        "ocr_word_unreadable": "PDF を読めませんでした。",
        "ocr_word_exists": "出力と同じ名前のファイルが既にあります。"
                           "何も書いていません。",
        "ocr_word_failed": "実行が失敗したか、停止されました。何も書いていません。",
        "ocr_route_vision_swift": "vision-swift",
        "ocr_route_vision_jxa": "vision-jxa",
        "ocr_route_winrt": "winrt",
        "ocr_notice_os_unsupported": "この OS では使えません。OS 標準の"
                                     "ラスター化と文字認識の経路がありません。",
        "ocr_notice_language_missing": "日本語が OS の文字認識の言語一覧にないため、"
                                       "選べません。",
        "ocr_notice_windows_ja": "Windows の設定で日本語の OCR 機能を追加すると"
                                 "使えます。",
        # 2.32.0 (the manual page)
        "manual_tab": "マニュアル",
        "manual_tip": "各画面で何ができるか、結果の読み方を、アプリの中で"
                      "インターネットなしで読めます。",
        "manual_search_placeholder": "章を絞り込む",
        "manual_search_empty": "一致する章がありません。",
        "manual_lang_notice": "マニュアルは日本語で表示されます。",
        "manual_jump_tip": "このページのマニュアルを開きます",
        "manual_load_failed": "マニュアルの章を読み込めませんでした。",
        # 2.34.0（クイックジャンプ）
        "palette_menu_action": "クイックジャンプ...",
        "palette_title": "クイックジャンプ",
        "palette_placeholder": "ページ・マニュアルの章・ノートを探す",
        "palette_kind_page": "ページ",
        "palette_kind_chapter": "マニュアル",
        "palette_kind_note": "ノート",
        "palette_not_found": "一致する項目はありません",
        # 2.36.0（ヘルプ）
        "help_tab": "ヘルプ",
        "help_tip": "やりたいことのカードと質問の文で、画面とマニュアルの"
                    "節を探します。",
        "help_intents_caption": "やりたいことから探す",
        "help_search_placeholder": "やりたいことを入れて Enter",
        "help_search_button": "探す",
        "help_results_caption": "マニュアルから見つけた節",
        "help_not_found": "見つかりませんでした。下のカードか、マニュアルの"
                          "目次から探してください。",
        "help_open_chapter": "この章を開く",
        "help_open_page": "このページへ移動",
        # 2.39.0（版の比較）：文書の新旧 2 つの版を並べ、変わった文に
        # エンジンが返したタグを付けます。文の本文は画面と保存した
        # JSON だけに出し、記録には件数と 2 つのハッシュだけを載せます。
        "compare_versions_tab": "版の比較",
        "compare_versions_tip": "文書の新旧 2 つの版を並べ、変わった文と"
                                "その種類を見ます。",
        "compare_versions_desc": "旧の版と新の版（.txt・.md・Word の"
                                 ".docx・ODT の .odt のファイル、"
                                 "またはフォルダ）を選んで実行します。"
                                 "タグはエンジンの観測で、判定では"
                                 "ありません。",
        "compare_versions_old_label": "旧の版",
        "compare_versions_new_label": "新の版",
        "compare_versions_old_tooltip": "旧の版です。.txt・.md・.docx・"
                                        ".odt のファイル、"
                                        "またはフォルダを 1 つ選びます。",
        "compare_versions_new_tooltip": "新の版です。.txt・.md・.docx・"
                                        ".odt のファイル、"
                                        "またはフォルダを 1 つ選びます。",
        "compare_versions_pick_file": "ファイルを選ぶ...",
        "compare_versions_pick_folder": "フォルダを選ぶ...",
        "compare_versions_lang_label": "言語",
        "compare_versions_lang_auto": "自動",
        "compare_versions_lang_ja": "日本語",
        "compare_versions_lang_en": "English",
        "compare_versions_lang_tooltip": "エンジンの言語の指定です。自動の"
                                         "ときは、本文から決定論的に決めます。",
        "compare_versions_order_label": "並び順",
        "compare_versions_order_position": "新の文書の位置順",
        "compare_versions_order_density": "タグの多い順",
        "compare_versions_order_tooltip": "確認の一覧の並び順です。既定は"
                                          "新の文書の位置順です。",
        "compare_versions_run": "実行",
        "compare_versions_run_tooltip": "2 つの版を比べます。",
        "compare_versions_status_placeholder": "旧の版と新の版を選んで、"
                                               "実行します。",
        "compare_versions_done": "実行しました。",
        "compare_versions_count_caption": "件数",
        "compare_versions_count_replaced": "置き換え",
        "compare_versions_count_added": "追加",
        "compare_versions_count_removed": "削除",
        "compare_versions_count_moved": "移動",
        "compare_versions_count_unchanged": "変更なし",
        "compare_versions_count_files_added": "追加されたファイル",
        "compare_versions_count_files_removed": "削除されたファイル",
        "compare_versions_kind_replaced": "置き換え",
        "compare_versions_kind_added": "追加",
        "compare_versions_kind_removed": "削除",
        "compare_versions_kind_moved": "移動",
        "compare_versions_tag_number_changed": "数値が変わった",
        "compare_versions_tag_date_changed": "日付が変わった",
        "compare_versions_tag_polarity_flipped": "肯定と否定が入れ替わった",
        "compare_versions_tag_quantifier_changed": "「すべて」「必ず」などの"
                                                   "語が変わった",
        "compare_versions_tag_citation_changed": "引用・参照が変わった",
        "compare_versions_tag_parenthetical_changed": "かっこの中が変わった",
        "compare_versions_tag_heading_changed": "見出しが変わった",
        "compare_versions_tag_normalization_only": "体裁だけの違い（全角・"
                                                   "半角・空白）",
        "compare_versions_tag_added_sentence": "追加された文",
        "compare_versions_tag_removed_sentence": "削除された文",
        "compare_versions_queue_caption": "確認の一覧",
        "compare_versions_queue_empty": "確認する変更はありませんでした。",
        "compare_versions_col_seq": "番号",
        "compare_versions_col_kind": "種類",
        "compare_versions_col_tags": "タグ",
        "compare_versions_col_old": "旧の文",
        "compare_versions_col_new": "新の文",
        "compare_versions_col_status": "状態",
        "compare_versions_status_pending": "未確認",
        "compare_versions_status_checked": "確認済み",
        "compare_versions_details_caption": "詳細",
        "compare_versions_detail_old": "旧",
        "compare_versions_detail_new": "新",
        "compare_versions_detail_removed": "消えた値",
        "compare_versions_detail_added": "加わった値",
        "compare_versions_review_caption": "選んだ変更の確認",
        "compare_versions_memo_label": "メモ",
        "compare_versions_memo_placeholder": "メモは文のハッシュと一緒に、"
                                             "次の比較にも引き継がれます。",
        "compare_versions_review_saved": "確認の状態を保存しました。",
        "compare_versions_load_review": "確認の記録を読み込む...",
        "compare_versions_load_review_tooltip": "確認の状態のファイルか、"
                                                "確認の記録のファイルを読み"
                                                "込みます。読み込んだ文は、"
                                                "記録どおりの状態になります。",
        "compare_versions_review_loaded": "%d 件の確認の記録を読み込みました。",
        "compare_versions_review_filter": "確認の記録 (*.json)",
        "compare_versions_export": "JSON を保存...",
        "compare_versions_export_tooltip": "エンジンの JSON（本文つき）を"
                                           "保存します。",
        "compare_versions_export_filter": "JSON ファイル (*.json)",
        "compare_versions_saved": "保存しました: %s",
        "compare_versions_missing_input": "旧の版と新の版を選んでください。",
        "compare_versions_note": "タグがないことは、変化がないことでは"
                                 "ありません。",
        # 2.46.0（文書の入力と HTML の書き出し）：Word・ODT のファイルは
        # エンジンの取り出しに乗ります。取り出さなかった要素の種類と
        # 文書の誤りの語は、エンジンの閉じた語彙で、全語に名前を持ち
        # ます。HTML の書き出しは、エンジンの --html-file と同じ
        # 自己完結の 1 ファイルです。
        "compare_versions_file_filter": "文書 (*.txt *.md *.docx *.odt)",
        "compare_versions_doc_skipped_label": "取り出さなかった要素",
        "compare_versions_doc_skip_images": "画像",
        "compare_versions_doc_skip_math": "数式",
        "compare_versions_doc_skip_headers_footers": "ヘッダーとフッター",
        "compare_versions_doc_skip_footnotes": "脚注",
        "compare_versions_doc_skip_comments": "コメント",
        "compare_versions_doc_skip_tracked_deletions": "変更履歴の削除",
        "compare_versions_doc_error_not_zip": "Word・ODT のファイル"
                                              "ではありません",
        "compare_versions_doc_error_no_body_xml": "文書の本文の部分が"
                                                  "ありません",
        "compare_versions_doc_error_bad_xml": "文書の本文が読めません",
        "compare_versions_doc_error_too_large": "文書が大きすぎます",
        "compare_versions_html": "HTML を保存...",
        "compare_versions_html_tooltip": "エンジンの自己完結の HTML"
                                         "（外部の読み込みなし）を"
                                         "保存します。",
        "compare_versions_html_filter": "HTML ファイル (*.html)",
        "compare_versions_html_exists": "出力と同じ名前のファイルが"
                                        "既にあります。何も書きません。",
        "compare_versions_html_failed": "HTML を書けませんでした。",
        # 2.40.0（プロパティの機能）：エディタのプロパティ欄は、ノートの
        # 先頭のメタデータを型に合わせた入力で出します。「ノートを探す」
        # はフォルダのキー・値・タグを観察し、一括の変更は適用の前に
        # エンジンの予定を見せます。値は画面にだけ出し、履歴にはキーの
        # 名前と操作の種類と件数だけを残します。
        "props_pane_title": "プロパティ",
        "props_pane_no_note": "ノートを開くとプロパティが出ます。",
        "props_pane_empty": "このノートにはプロパティがまだありません。",
        "props_add_caption": "プロパティを足す",
        "props_add_key_placeholder": "キー名",
        "props_add_type_label": "型",
        "props_add_button": "足す",
        "props_remove_button": "消す",
        "props_remove_tooltip": "このキーをノートから消します"
                                "（取り消し 1 回ぶん）。",
        "props_required_mark": "必須",
        "props_read_only_note": "この形は、画面では編集できません。"
                                "本文のエディタで直せます",
        "props_menu_action": "プロパティ欄",
        "props_menu_action_tooltip": "ノートのプロパティをエディタの隣に"
                                     "出します。",
        "props_diff_button": "プロパティの差分を見る",
        "props_diff_caption": "プロパティの差分",
        "props_diff_none": "プロパティの領域に差分はありません。",
        "props_diff_before": "変更前",
        "props_diff_after": "変更後",
        "props_finding_property_missing_required": "必須のキー {name} が"
                                                   "ありません。",
        "props_finding_property_type_mismatch": "{name} の型が定義と"
                                                "違います。",
        "props_finding_property_value_not_allowed": "{name} の値が、"
                                                    "許す値の中にありません。",
        "props_finding_property_key_variant": "{name} に表記ゆれが"
                                              "あります。",
        "props_reject_not_editable": "このキーはここでは編集できません。",
        "props_reject_type_mismatch": "値がこのキーの形に合いません。",
        "props_reject_no_properties": "ノートにプロパティの領域がありません。",
        "props_reject_key_exists": "同じ名前のキーがすでにあります。",
        "props_reject_key_missing": "そのキーはこのノートにありません。",
        "props_reject_invalid_option": "値が選んだ型に合いません。",
        "editor_template_props_memo": "メモ",
        "editor_template_props_meeting": "会議",
        "editor_template_props_reading": "読書",
        "editor_template_props_daily": "日報",
        "explore_notes_tab": "ノートを探す",
        "explore_notes_tip": "ノートのファイル・プロパティ・タグを探し、"
                             "プロパティを一括で変えます。",
        "explore_notes_desc": "ノートのフォルダを選んでください。"
                              "「ファイル」はパス・タグ・プロパティで"
                              "絞り込み、「プロパティ」はキーと値の"
                              "一覧、「タグ」はタグの一覧を出します。"
                              "ノートはダブルクリックで「ノートを書く」が"
                              "開きます。",
        "explore_vault_label": "ノートのフォルダ",
        "explore_pick_folder": "フォルダを選ぶ...",
        "explore_reload": "再読み込み",
        "explore_empty_vault": "ノートのフォルダを選んでください。",
        "explore_files_tab": "ファイル",
        "explore_properties_tab": "プロパティ",
        "explore_tags_tab": "タグ",
        "explore_search_placeholder": "パス・ファイル名",
        "explore_tag_filter_label": "タグ",
        "explore_property_filter_label": "プロパティ（キー=値）",
        "explore_filter_apply": "絞り込む",
        "explore_filter_clear": "解除",
        "explore_tree_empty": "該当するノートはありません。",
        "explore_filter_bad": "条件の形が違います: {reason}",
        "explore_open_note_tooltip": "ダブルクリックで「ノートを書く」が"
                                     "開きます。",
        "explore_keys_caption": "キー",
        "explore_col_key": "キー",
        "explore_col_notes": "ノート数",
        "explore_col_types": "型",
        "explore_col_variant": "表記ゆれ",
        "explore_col_description": "説明",
        "explore_variant_mark": "表記ゆれ",
        "explore_values_caption": "{key_name} の値",
        "explore_col_value": "値",
        "explore_values_more": "その他 · {count}",
        "explore_values_expand": "すべて表示",
        "explore_matched_caption": "この値を持つノート",
        "explore_variant_caption": "表記の組: {names}",
        "explore_pick_key_first": "先にキーを選んでください。",
        "explore_tags_caption": "タグ",
        "explore_col_tag": "タグ",
        "explore_col_occurrences": "使用数",
        "explore_tag_variants_caption": "タグの表記ゆれ",
        "explore_no_tags": "このフォルダにはタグがありません。",
        "explore_bulk_caption": "一括管理",
        "explore_bulk_action_label": "操作",
        "explore_bulk_action_rename_key": "キーの名前を変える",
        "explore_bulk_action_replace_value": "値を別の値に置き換える",
        "explore_bulk_action_remove_key": "このキーを消す",
        "explore_bulk_action_list_add": "リストに値を足す",
        "explore_bulk_action_list_remove": "リストから値を外す",
        "explore_bulk_value_label": "値",
        "explore_bulk_new_key_label": "新しいキー",
        "explore_bulk_new_value_label": "新しい値",
        "explore_bulk_targets_caption": "対象のノート（既定は該当する"
                                        "全ノート）",
        "explore_bulk_plan": "予定を見る",
        "explore_bulk_apply": "適用",
        "explore_bulk_undo": "元に戻す",
        "explore_bulk_plan_caption": "予定",
        "explore_plan_changed": "変わる",
        "explore_plan_unchanged": "変わらない",
        "explore_plan_rejected": "拒否",
        "explore_plan_counts": "変わる {changed} / 変わらない {unchanged}"
                               " / 拒否 {rejected}",
        "explore_plan_col_path": "ノート",
        "explore_plan_col_before": "変更前",
        "explore_plan_col_after": "変更後",
        "explore_plan_col_state": "状態",
        "explore_reject_not_editable": "編集できません",
        "explore_reject_type_mismatch": "型が合いません",
        "explore_reject_no_properties": "プロパティがありません",
        "explore_reject_key_exists": "新しいキーがすでにあります",
        "explore_reject_key_missing": "キーがありません",
        "explore_reject_invalid_option": "条件の形が違います",
        "explore_reject_unsupported_encoding": "読めない文字コード",
        "explore_reject_too_large": "大きすぎます",
        "explore_reject_unreadable": "読めません",
        "explore_reject_unencodable": "この文字コードで書けません",
        "explore_reject_source_changed": "予定の後にファイルが"
                                         "変わりました",
        "explore_reject_write_failed": "書き込みに失敗しました",
        "explore_reject_file_limit": "ファイル数の上限を超えました",
        "explore_bulk_confirm": "適用しますか？ 変わる {changed} 件・"
                                "変わらない {unchanged} 件・拒否 "
                                "{rejected} 件。",
        "explore_bulk_applied": "適用しました。元に戻す記録はアプリの"
                                "データの場所に残ります。",
        "explore_bulk_undone": "元に戻しました。",
        "explore_bulk_no_plan": "先に予定を見てください。",
        "explore_bulk_blocked": "適用は止まりました: {reason}",
        "explore_undo_none": "元に戻せる操作はありません。",
        # 2.43.0 の保存した検索（エンジン 0.32.0 の経路を使う）
        "explore_searches_tab": "保存した検索",
        "explore_search_col_name": "名前",
        "explore_search_col_count": "件数",
        "explore_search_col_description": "説明",
        "explore_search_new": "新しい検索",
        "explore_search_edit": "編集",
        "explore_search_remove": "削除",
        "explore_search_reload": "再読み込み",
        "explore_search_result_caption": "検索：{name}（{count}）",
        "explore_search_broken": "定義ファイルが読めません：{word}",
        "explore_search_broken_at": "定義ファイルが読めません：{word}"
                                    "（検索 {search}）",
        "explore_search_save_condition": "この条件を保存...",
        "explore_search_save_caption": "条件を保存",
        "explore_search_name_label": "名前",
        "explore_search_description_label": "説明（200 文字まで）",
        "explore_search_predicates_label": "条件（1 行に 1 つ。"
                                           "複数行は AND）",
        "explore_search_empty_name": "名前を入れてください。",
        "explore_search_replace_confirm": "同じ名前の検索があります。"
                                          "置き換えますか？",
        "explore_search_save_preview": "増える {added}・変わる {changed}"
                                       "・減る {removed}",
        "explore_search_saved": "保存しました。",
        "explore_search_renamed": "名前を変更しました。",
        "explore_search_edit_caption": "検索を編集",
        "explore_search_line_bad": "{line} 行目：{reason}",
        "explore_search_condition_bad": "条件に誤りがあります。"
                                         "保存はできません。",
        "explore_search_remove_confirm": "この検索を削除しますか？"
                                         "取り消しの記録は作りません。"
                                         "同じ条件で保存し直せば"
                                         "元に戻ります。",
        "explore_search_removed": "削除しました。",
        "explore_bulk_targets_mode_condition": "いま絞り込んでいる条件",
        "explore_bulk_targets_mode_search": "保存した検索",
        "explore_bulk_search_label": "検索",
        "explore_search_pick": "検索を選んでください。",
        "explore_bulk_action_search_save": "保存した検索を保存",
        "explore_bulk_action_search_edit": "保存した検索を編集",
        "explore_bulk_action_search_remove": "保存した検索を削除",
        "explore_bulk_action_search_rename": "保存した検索の名前を変更",
        # the 2.44.0 note tables (the engine 0.33.0's own view lanes)
        "explore_tables_tab": "ノートの表",
        "explore_table_col_name": "名前",
        "explore_table_col_rows": "行数",
        "explore_table_col_columns": "列",
        "explore_table_col_description": "説明",
        "explore_table_new": "新しい表",
        "explore_table_edit": "編集",
        "explore_table_remove": "削除",
        "explore_table_export": "書き出す...",
        "explore_table_reload": "再読み込み",
        "explore_table_caption": "表：{name}（{count} 行）",
        "explore_table_truncated": "行が 5000 を超えています。"
                                   "先頭の 5000 行を出します。",
        "explore_table_broken": "定義ファイルが読めません：{word}",
        "explore_table_broken_at": "定義ファイルが読めません：{word}"
                                   "（表 {view}）",
        "explore_table_pick": "表を選んでください。",
        "explore_table_edit_caption": "表を編集",
        "explore_table_name_label": "名前",
        "explore_table_description_label": "説明（200 文字まで）",
        "explore_table_source_label": "元になる検索",
        "explore_table_source_none": "すべてのノート",
        "explore_table_columns_label": "列",
        "explore_table_column_add": "足す",
        "explore_table_column_up": "上へ",
        "explore_table_column_down": "下へ",
        "explore_table_column_out": "外す",
        "explore_table_sort_label": "並び順",
        "explore_table_sort_none": "なし",
        "explore_table_sort_asc": "昇順",
        "explore_table_sort_desc": "降順",
        "explore_table_replace_confirm": "同じ名前の表があります。"
                                         "置き換えますか？",
        "explore_table_saved": "保存しました。",
        "explore_table_renamed": "名前を変更しました。",
        "explore_table_removed": "削除しました。",
        "explore_table_remove_confirm": "この表を削除しますか？"
                                        "取り消しの記録は作りません。"
                                        "同じ内容で保存し直せば"
                                        "元に戻ります。",
        "explore_table_export_caption": "表を書き出す",
        "explore_table_format_label": "形式",
        "explore_table_path_label": "保存先",
        "explore_table_browse": "選ぶ...",
        "explore_table_exported": "{count} 行を書き出しました。",
        "explore_search_to_table": "表にする...",
        "explore_table_default_name": "{name}の表",
        # the engine 0.33.0 view words (the listing's cells and the
        # dialogs read the engine's own VIEW_ERROR_WORDS)
        "view_error_bad_json": "定義ファイルが読めない (bad_json)",
        "view_error_bad_schema": "定義ファイルの書式が違う (bad_schema)",
        "view_error_bad_name": "名前の書き方が違う (bad_name)",
        "view_error_duplicate_name": "同じ名前が重複 (duplicate_name)",
        "view_error_bad_columns": "列の形が違う (bad_columns)",
        "view_error_bad_column": "読めない列がある (bad_column)",
        "view_error_bad_sort": "並び順が読めない (bad_sort)",
        "view_error_bad_where": "条件の形が違う (bad_where)",
        "view_error_bad_predicate": "条件が読めない (bad_predicate)",
        "view_error_unknown_search": "その名前の検索はない "
                                     "(unknown_search)",
        "view_error_too_many": "数が上限を超える (too_many)",
        "view_error_name_not_found": "その名前の表はない (name_not_found)",
        # the engine 0.33.0 view column forms (the dialogs read the
        # engine's own VIEW_COLUMN_FORMS; a property column names the
        # key with the screen's own template)
        "view_column_name": "名前",
        "view_column_path": "パス",
        "view_column_tags": "タグ",
        "view_column_links_out": "リンク（出）",
        "view_column_links_in": "リンク（入）",
        "view_column_property": "プロパティ：{name}",
        "notes_check_views": "ノートの表の点検",
        "notes_check_views_tooltip": "診断に、ノートの表の定義の誤りと、"
                                     "0 件の表を加えます。",
        "explore_def_edit": "定義を編集...",
        "explore_def_caption": "キーの定義",
        "explore_def_col_key": "キー",
        "explore_def_col_type": "型",
        "explore_def_col_required": "必須",
        "explore_def_col_description": "説明",
        "explore_def_col_example": "入力例",
        "explore_def_col_values": "選択肢（カンマ区切り）",
        "explore_def_add_row": "キーを足す",
        "explore_def_remove_row": "選んだキーを消す",
        "explore_def_save": "保存",
        "explore_def_bad": "定義がエンジンの点検を通りません: "
                           "{key_name} {reason}",
        "explore_def_reason_unreadable": "読めません",
        "explore_def_reason_bad_json": "JSON の形が違います",
        "explore_def_reason_bad_schema": "スキーマが違います",
        "explore_def_reason_unknown_key": "知らない属性があります",
        "explore_def_reason_bad_type": "型が違います",
        "explore_def_reason_bad_values": "選択肢が違います",
        "explore_def_reason_bad_required": "必須の値は true か false です",
        "explore_def_reason_bad_text": "説明・入力例は文章で書きます",
        "explore_def_diff_caption": "書くファイル",
        "explore_def_diff_new": "ファイルはまだありません。全体が"
                                "新しくなります。",
        "explore_def_saved": "定義のファイルを保存しました。",
        "props_history_caption": "プロパティの操作",
        "props_history_col_ts": "日時",
        "props_history_col_vault": "フォルダ",
        "props_history_col_action": "操作",
        "props_history_col_key": "キー",
        "props_history_col_changed": "件数",
        "props_history_col_undo": "元に戻せる",
        "props_history_undoable": "元に戻せる",
        "props_history_undone": "元に戻した",
        "props_history_none": "-",
        # 2.41.0（図と数式）：プレビューは mermaid の囲みをエンジンの
        # SVG で描きます。文字の色は画面の配色に合わせ、大きさは画面の
        # 倍率に従います。変換できる数式は、その文字のまま出ます。
        # 図の下の注記の行は、種類の呼び名とノートの行番号だけを持ち、
        # 図のコードも式の本文も一覧にも記録にも入りません。
        "editor_menu_insert": "挿入",
        "editor_menu_insert_diagram": "図（フローチャート）",
        "editor_menu_insert_state": "状態遷移図",
        "editor_menu_insert_chart": "グラフ",
        "editor_menu_insert_gantt": "ガントチャート",
        "editor_menu_insert_er": "ER図",
        # 2.45.0: エンジン 0.34.0 が描く 3 つの囲みと、vault の
        # キャンバスの埋め込み（選ぶのは .canvas のパスだけ）
        "editor_menu_insert_sequence": "シーケンス図",
        "editor_menu_insert_mindmap": "マインドマップ",
        "editor_menu_insert_timeline": "年表",
        "editor_menu_insert_class": "クラス図",
        "editor_menu_insert_journey": "ジャーニー図",
        "editor_menu_insert_quadrant": "4象限図",
        "editor_menu_insert_git": "履歴図",
        "editor_menu_insert_kanban": "かんばん",
        "editor_menu_insert_sankey": "サンキー図",
        "editor_menu_insert_xychart": "XY グラフ",
        # 2.55.0: エンジン 0.47.0 が描くパケット図とブロック図の囲みが
        # メニューに加わる
        "editor_menu_insert_packet": "パケット図",
        "editor_menu_insert_block": "ブロック図",
        # 2.57.0: エンジン 0.49.0 が描くレーダー図の囲みが
        # メニューに加わる
        "editor_menu_insert_radar": "レーダー図",
        # 2.58.0: エンジン 0.50.0〜0.52.0 が描く 3 つの囲みが
        # メニューに加わる
        "editor_menu_insert_treemap": "ツリーマップ",
        "editor_menu_insert_ishikawa": "特性要因図",
        "editor_menu_insert_treeview": "ツリー表示",
        "editor_menu_insert_canvas": "キャンバスの埋め込み",
        "canvas_pick_title": "キャンバスを選ぶ",
        "canvas_pick_label": "vault の .canvas:",
        "canvas_pick_empty": "vault に .canvas がありません。",
        "diagram_insert_start": "開始",
        "diagram_insert_end": "終了",
        "diagram_save_svg": "SVG を保存",
        "diagram_save_failed": "その場所に SVG を保存できませんでした。",
        "diagram_preview_failed": "この図は描けません：{word}"
                                  "（{line} 行目）",
        "diagram_list_title": "描いていない行の一覧",
        "math_list_title": "コードのまま出る式",
        "diagram_list_item": "{word}（{line} 行目）",
        "diagram_list_close": "閉じる",
        "math_export_note": "{count} 個の式は、書き出しでは"
                            "コードのまま出ます",
        "diagram_notice_unsupported_subgraph": "グループ（subgraph）は"
                                               "枠なしで描きました",
        "diagram_notice_unsupported_style": "色や形の指定は"
                                            "使っていません",
        "diagram_notice_unsupported_click": "クリックの指定は"
                                            "使っていません",
        "diagram_notice_unsupported_shape": "対応していない形は"
                                            "四角にしました",
        "diagram_notice_unsupported_link_type": "対応していない線は"
                                                "実線の矢印にしました",
        "diagram_notice_unsupported_directive": "設定の行は"
                                                "使っていません",
        "diagram_notice_unsupported_label_markup": "ラベルのタグは"
                                                   "文字のままです",
        "diagram_notice_self_loop_skipped": "自分自身へ戻る線は"
                                            "描いていません",
        # エンジン 0.31.0 の注記の語（グラフ、ガント、ER 図の
        # 3 つの描画の語の並び）
        "diagram_notice_unsupported_key": "対応していないキーは"
                                          "使っていません",
        "diagram_notice_duplicate_key": "同じキーが 2 回あります。"
                                        "後の値を使います",
        "diagram_notice_unsupported_tag": "タグの指定は使っていません",
        "diagram_notice_unsupported_attribute_comment": "属性のコメントは"
                                                        "使っていません",
        "diagram_error_missing_header": "先頭に図の種類（flowchart など）"
                                        "がありません",
        "diagram_error_bad_direction": "向きの指定が正しくありません",
        "diagram_error_unclosed_label": "括弧が閉じていません",
        "diagram_error_bad_edge": "線の書き方が正しくありません",
        "diagram_error_bad_node": "ノードの名前が正しくありません",
        "diagram_error_too_large": "図が大きすぎます",
        "diagram_error_unsupported_diagram_type": "この種類の図には"
                                                  "対応していません",
        # エンジン 0.30.0 の円グラフの語（同じ描画の語の並びに加わった
        # 2 つを、画面も同じ名前で示す）
        "diagram_error_bad_slice": "円グラフの行の書き方が"
                                   "正しくありません",
        "diagram_error_bad_value": "円グラフの値が正しくありません",
        # エンジン 0.31.0 の語（グラフの囲み、ガント、ER 図の 3 つの
        # 描画が加わりました。4 つの語の並びが持つ語を、画面も同じ
        # 名前で示します）
        "diagram_error_missing_type": "最初の行にグラフの種類が"
                                      "ありません",
        "diagram_error_bad_type": "グラフの種類の書き方が"
                                  "正しくありません",
        "diagram_error_missing_labels": "ラベルの行がありません",
        "diagram_error_missing_values": "値の行がありません",
        "diagram_error_length_mismatch": "ラベルと値の数が"
                                         "合っていません",
        "diagram_error_bad_number": "数値の書き方が正しくありません",
        "diagram_error_bad_line": "行の書き方が正しくありません",
        "diagram_error_unclosed_list": "角括弧が閉じていません",
        "diagram_error_mixed_values_and_series": "values と series の行は"
                                                 "いっしょに使えません",
        "diagram_error_unsupported_date_format": "この日付の形式には"
                                                 "対応していません",
        "diagram_error_render_failed": "図の描画が失敗しました",
        "diagram_error_bad_task": "課題の行の書き方が正しくありません",
        "diagram_error_bad_date": "日付の書き方が正しくありません",
        "diagram_error_bad_duration": "期間の書き方が正しくありません",
        "diagram_error_unknown_id": "ない番号（id）を指しています",
        "diagram_error_duplicate_id": "同じ番号（id）が 2 つあります",
        "diagram_error_no_tasks": "課題が 1 つもありません",
        "diagram_error_bad_entity": "実体の名前の書き方が"
                                    "正しくありません",
        "diagram_error_bad_relation": "関係の行の書き方が"
                                      "正しくありません",
        "diagram_error_bad_cardinality": "対応の記号の書き方が"
                                         "正しくありません",
        "diagram_error_unclosed_block": "属性のブロックが閉じていません",
        "diagram_error_bad_attribute": "属性の行の書き方が"
                                       "正しくありません",
        # エンジン 0.34.0 と 0.35.0 の語（シーケンス図・マインドマップ・
        # 年表・キャンバスの 4 つの描画が同じ描画に加わりました。
        # 4 つの語の並びが持つ語を、画面も同じ名前で示します）
        "diagram_error_bad_participant": "参加者の行の書き方が"
                                         "正しくありません",
        "diagram_error_bad_message": "メッセージの行の書き方が"
                                     "正しくありません",
        "diagram_notice_unsupported_arrow": "対応していない矢印は"
                                            "実線の矢印で描きました",
        "diagram_error_bad_indent": "行の字下げが正しくありません",
        "diagram_error_multiple_roots": "根（root）が 2 つ以上あります",
        "diagram_error_bad_period": "時期の行の書き方が"
                                    "正しくありません",
        "diagram_error_bad_event": "出来事の行の書き方が"
                                   "正しくありません",
        "diagram_error_bad_section": "節の行の書き方が"
                                     "正しくありません",
        "diagram_error_bad_json": "キャンバスのファイルが読めません",
        "diagram_error_bad_schema": "キャンバスの形が正しくありません",
        "diagram_error_unknown_node": "ないノード（id）を指しています",
        "diagram_error_bad_color": "色の指定がキャンバスの色に"
                                   "ありません",
        "diagram_error_no_nodes": "ノードが 1 つもありません",
        "diagram_notice_file_missing": "ノードが指すファイルが"
                                       "フォルダにありません",
        # エンジン 0.36.0 の語（クラス図の系が同じ描画に加わる。画面は
        # クラス図の語彙の全語に名前を持つ）
        "diagram_error_class_none": "クラスが 1 つもありません",
        "diagram_error_bad_member": "メンバーの行の書き方が"
                                    "正しくありません",
        "diagram_notice_unsupported_syntax": "描かないクラスの行は"
                                             "使っていません",
        # エンジン 0.39.0 の語（ジャーニー図と 4 象限図の系が同じ描画に
        # 加わる。画面は 2 つの語彙の全語に名前を持つ）
        "diagram_error_journey_none": "ジャーニーの課題が 1 つもありません",
        "diagram_error_bad_score": "課題の点数が正しくありません",
        "diagram_error_chart_none": "点が 1 つもありません",
        "diagram_error_bad_axis": "軸の行の形が読めません",
        "diagram_error_bad_point": "点の行の書き方が正しくありません",
        "diagram_error_point_out_of_range": "点の位置が範囲の外です",
        # エンジン 0.42.0 の語（Git の履歴図の系が同じ描画に加わる。
        # 画面は Git の履歴図の語彙の全語に名前を持つ）
        "diagram_error_git_none": "コミットが 1 つもありません",
        "diagram_error_bad_command": "コマンドの行の書き方が"
                                     "正しくありません",
        "diagram_error_bad_commit": "コミットの行の書き方が"
                                    "正しくありません",
        "diagram_error_unknown_branch": "ないブランチを指しています",
        "diagram_error_duplicate_branch": "同じ名前のブランチが"
                                          "2 回あります",
        "diagram_error_merge_self": "自分自身をマージしようとしています",
        # エンジン 0.44.0・0.45.0 の語（かんばんとサンキーの系が同じ
        # 描画に加わる。画面は両系の語彙の全語に名前を持つ）
        "diagram_error_kanban_none": "列が 1 つもありません",
        "diagram_error_bad_column": "列の行の書き方が正しくありません",
        "diagram_error_bad_card": "カードの行の書き方が正しくありません",
        "diagram_error_bad_meta": "カードのメタの書き方が"
                                  "正しくありません",
        "diagram_error_sankey_none": "流れが 1 つもありません",
        # 2.56.0: エンジン 0.48.0 が加えるタスクの予定の語（タスクの
        # 系の none の語が、かんばんと流れの語の隣に乗る）
        "diagram_error_gantt_none": "期限つきのタスクが"
                                    "1 つもありません",
        "diagram_error_timeline_none": "期限つきのタスクが"
                                       "1 つもありません",
        "diagram_error_bad_row": "流れの行の書き方が正しくありません",
        "diagram_error_self_link": "自分自身への流れがあります",
        "diagram_error_cycle": "流れが輪になっています",
        "diagram_error_duplicate_link": "同じ流れが 2 回あります",
        # エンジン 0.46.0 の語（XY グラフの系が同じ描画に加わる。画面は
        # XY グラフの語彙の全語に名前を持つ）
        "diagram_error_missing_x_axis": "x 軸の行がありません",
        "diagram_error_missing_series": "棒も折れ線もありません",
        # 2.57.0: 範囲の語は XY グラフとレーダー図の両方に当てはまる
        # 文に変わる（レーダー図は最大が最小を超えないときに答える）
        "diagram_error_bad_range": "範囲の指定が正しくありません",
        "diagram_error_value_out_of_range": "値が y 軸の範囲の外です",
        # エンジン 0.49.0 の語（レーダー図の系が同じ描画に加わる。画面は
        # レーダー図の語彙の全語に名前を持つ）
        "diagram_error_missing_axis": "レーダー図の軸の行がありません",
        "diagram_error_missing_curve": "レーダー図の曲線の行がありません",
        "diagram_error_bad_curve": "曲線の行の形が読めません",
        "diagram_error_bad_option": "設定の値が正しくありません",
        "diagram_notice_value_clipped": "範囲の外の値は、範囲の端に"
                                        "合わせて描かれます",
        # エンジン 0.47.0 の語（パケット図とブロック図の系が同じ描画に
        # 加わる。画面は 2 つの系の語彙の全語に名前を持つ）
        "diagram_error_missing_field": "パケットの欄が 1 つもありません",
        "diagram_error_bad_field": "欄の行の書き方が正しくありません",
        "diagram_error_not_contiguous": "欄がビット 0 から始まらないか、"
                                        "隙間や重なりがあります",
        "diagram_error_missing_block": "ブロックが 1 つもありません",
        "diagram_error_bad_block": "ブロックの書き方が正しくないか、"
                                   "id が重複しています",
        "diagram_error_bad_columns": "columns の行が 1〜12 の整数で"
                                     "ないか、2 回目か、ブロックの"
                                     "後ろにあります",
        "diagram_error_bad_span": "幅が 1 未満か、columns より"
                                  "大きいです",
        "diagram_notice_label_wide": "欄のラベルが枠より広いため、"
                                     "欄は描かれます",
        # エンジン 0.50.0 のツリーマップ語（不足分のみ）
        "diagram_error_missing_node": "ツリーマップのノードがありません",
        "diagram_error_bad_depth": "階層の深さが上限を超えています",
        "diagram_notice_label_hidden": "一部のラベルは省略されています",
        # 2.58.0: エンジン 0.51.0 が描く特性要因図の語（不足分のみ。
        # ほかの特性要因図の語と、ツリー表示の語は、すべて既存の
        # 名前の表に乗る）
        "diagram_error_missing_event": "特性要因図の結果の行が"
                                       "ありません",
        "diagram_error_missing_cause": "特性要因図の分類の行が"
                                       "ありません",
        "math_reason_unsupported_command": "対応していないコマンド",
        "math_reason_unsupported_environment": "対応していない環境",
        "math_reason_unbalanced": "括弧が閉じていません",
        "math_reason_macro_recursion": "マクロが自分自身を呼んでいます",
        "math_reason_empty": "式が空です",
        "math_reason_command": "{name}（{command}）",
        # 書き出しの選択（エディタ・サイト・電子書籍の 3 つの行。スライド
        # の行は、理由を 1 行つけて無効で示す）と、ノートを見るの点検に
        # 加わる 2 つの種類（エンジンの DIAGNOSE_CHECKS の語）と件数の行。
        "diagram_export_cb": "図を絵にして入れる",
        "diagram_export_tooltip": "オンで、mermaid の囲みを描いた SVG の"
                                  "図に入れて書き出します。オフは、囲みを"
                                  "コードのまま書き出します。",
        "diagrams_slides_unavailable": "スライドの書き出しは、図を絵にして"
                                       "入れられません（スライドの書き出しが"
                                       "図に対応していません）。",
        "diagram_failed": "描けなかった図",
        "notes_check_mermaid": "図の点検",
        "notes_check_mermaid_tooltip": "図の書き方の誤りと、対応していない"
                                       "構文を探します。",
        "notes_check_math": "数式の点検",
        "notes_check_math_tooltip": "書き出しでコードのまま出る式を探します。",
        # エンジン 0.30.0 の点検の語（点検の一覧は実行時にエンジンの
        # DIAGNOSE_CHECKS に従う）
        "notes_check_chart": "グラフの点検",
        "notes_check_chart_tooltip": "グラフの囲みの書き方の誤りと、"
                                     "対応していないキーを探します。",
        "notes_check_searches": "保存した検索の点検",
        "notes_check_searches_tooltip": "診断に、保存した検索の定義の誤りと"
                                        "0 件の検索を出します。",
        # エンジン 0.35.0 のキャンバスの点検（点検の一覧は実行時に
        # エンジンの DIAGNOSE_CHECKS に従う）
        "notes_check_canvas": "キャンバスの点検",
        "notes_check_canvas_tooltip": "診断に、キャンバスのファイルの"
                                      "書き方の誤りと、見つからない"
                                      "ファイルを指す参照を加えます。",
        "notes_kind_mermaid_syntax_error": "図の書き方の誤り "
                                           "(mermaid_syntax_error)",
        "notes_kind_mermaid_unsupported": "対応していない図の構文 "
                                          "(mermaid_unsupported)",
        "notes_kind_math_not_rendered": "書き出しでコードのまま出る式 "
                                        "(math_not_rendered)",
        # エンジン 0.30.0 の点検の種類（件数と検出の一覧はエンジンの
        # FINDING_KINDS に従う）
        "notes_kind_chart_syntax_error": "グラフの書き方の誤り "
                                         "(chart_syntax_error)",
        "notes_kind_chart_unsupported": "対応していないグラフの構文 "
                                        "(chart_unsupported)",
    },
}

# Human-readable labels for the H1-H7 (or H1-H4) observation axes.
# Different engines use different axis counts/meanings, so each gets
# its own label set, per language.

DOC_AXIS_LABELS = {
    "en": {
        "H1": "Parseability",
        "H2": "Zero-Width Density",
        "H3": "Bidi Controls",
        "H4": "Format Concealment",
        "H5": "Out-of-Band Channel",
        "H6": "Script Mixing",
        "H7": "Contiguous Payload",
    },
    "ja": {
        "H1": "Parseability（解析可能性）",
        "H2": "Zero-Width Density（ゼロ幅文字の密度）",
        "H3": "Bidi Controls（双方向制御文字）",
        "H4": "Format Concealment（書式による隠蔽）",
        "H5": "Out-of-Band Channel（帯域外チャンネル）",
        "H6": "Script Mixing（文字体系の混在）",
        "H7": "Contiguous Payload（連続するペイロード）",
    },
}

CODE_AXIS_LABELS = {
    "en": {
        "H1": "Parseability",
        "H2": "AST Skeleton Match",
        "H3": "Identifier Similarity",
        "H4": "Cluster Safety",
        "H5": "g_POS (Structural Order Hash)",
        "H6": "g_CONST (Constant Set Match)",
        "H7": "g_FREQ (Bi-gram Frequency)",
    },
    "ja": {
        "H1": "Parseability（構文解析可能性）",
        "H2": "AST Skeleton（AST構造の完全一致）",
        "H3": "Identifier Similarity（識別子の類似度）",
        "H4": "Cluster Safety（クラスタ内での昇格）",
        "H5": "g_POS（順序構造ハッシュの一致）",
        "H6": "g_CONST（定数集合の一致）",
        "H7": "g_FREQ（Bi-gram頻度の類似度）",
    },
}

TEXT_AXIS_LABELS = {
    "en": {
        "H1": "Structural Density (character-composition uniqueness)",
        "H2": "Structure Similarity (shared structural template)",
        "H3": "Content Similarity (paraphrase / content overlap)",
        "H4": "Cluster Membership (group of 3+ similar documents)",
    },
    "ja": {
        "H1": "Structural Density（文字構成の独自性）",
        "H2": "Structure Similarity（構造テンプレートの一致）",
        "H3": "Content Similarity（内容・パラフレーズの重複）",
        "H4": "Cluster Membership（3件以上のクラスタ所属）",
    },
}

# 2.37.0: the office evidence kinds' own explanations, one entry per
# word of the engine's closed OFFICE_EVIDENCE_KINDS vocabulary (the
# words themselves are read from the engine at run time - this table
# only carries the two languages' explanations, and a word without an
# entry here shows on its own).
OFFICE_KIND_LABELS = {
    "en": {
        "docx_comment": "Comment in a Word document",
        "docx_insertion": "Tracked insertion in a Word document",
        "docx_field": "Field in a Word document",
        "docx_property": "Property of a Word document",
        "xlsx_hidden_sheet": "Hidden sheet in a workbook",
        "xlsx_hidden_row": "Hidden row in a sheet",
        "xlsx_hidden_col": "Hidden column in a sheet",
        "xlsx_comment": "Cell note in a sheet",
        "xlsx_defined_name": "Defined name in a workbook",
        "xlsx_property": "Property of a workbook",
        "pptx_note": "Slide note",
        "pptx_hidden_slide": "Hidden slide",
        "pptx_shape_out_of_bounds": "Shape outside the slide",
        "pptx_comment": "Comment on a slide",
        "pptx_property": "Property of a presentation",
    },
    "ja": {
        "docx_comment": "Word 文書のコメント",
        "docx_insertion": "Word 文書の変更履歴の挿入",
        "docx_field": "Word 文書のフィールド",
        "docx_property": "Word 文書のプロパティ",
        "xlsx_hidden_sheet": "ブックの非表示シート",
        "xlsx_hidden_row": "シートの非表示行",
        "xlsx_hidden_col": "シートの非表示列",
        "xlsx_comment": "シートのセルのメモ",
        "xlsx_defined_name": "ブックの定義名",
        "xlsx_property": "ブックのプロパティ",
        "pptx_note": "スライドのノート",
        "pptx_hidden_slide": "非表示スライド",
        "pptx_shape_out_of_bounds": "スライドの外の図形",
        "pptx_comment": "スライドのコメント",
        "pptx_property": "プレゼンテーションのプロパティ",
    },
}


def office_kind_label(word: str, lang: str) -> str:
    """The one-cell text of an office-kind row: the engine's own word,
    with the language's explanation when the table carries it."""
    explanation = OFFICE_KIND_LABELS.get(normalize_language(lang),
                                         {}).get(str(word))
    if explanation:
        return "%s (%s)" % (word, explanation)
    return str(word)


def normalize_language(lang: str) -> str:
    return lang if lang in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def tr(lang: str, key: str, **kwargs) -> str:
    lang = normalize_language(lang)
    template = STRINGS[lang].get(key) or STRINGS[DEFAULT_LANGUAGE].get(key, key)
    return template.format(**kwargs) if kwargs else template


def neutral_unobserved_text(text: str, lang: str) -> str:
    """v1.2.0 (design doc §3.5-1): the user-facing form of a Lens null
    observation.

    Lens reports both a missing optional extractor and a truly unknown
    suffix as the same null observation ("Unsupported format: <suffix>",
    measured on Lens 0.21.1 - there is no distinguishing signal), so the
    raw engine text would read as if the format itself were broken.
    The display wording is neutral instead: "This format was not
    observed." / 「この形式は観測できませんでした。」 The classification
    (engine_unavailable) and the closed 8-item vocabulary are unchanged.
    Any other text passes through unchanged.
    """
    if isinstance(text, str) and text.startswith("Unsupported format:"):
        return tr(lang, "unobserved_format_neutral")
    return text
