"""
Sieve Tray GUI - Desktop front-end for sieve_tray.

Phase 1: pick a folder, run the scan in the background, show results
in tables.
Phase 2: local history (sqlite3) + Settings dialog (export folder,
history retention).
Phase 3: sortable/filterable result tables + a detail dialog showing
the per-axis (H1-H7) observation states and evidence/scores behind a
flag.
Phase 4: a third result category - Text Similarity, powered by
Sieve-Referee's pairwise paraphrase/plagiarism screening for plain-text
documents (.txt/.md) - plus a full English/Japanese UI switch (English
by default) via sieve_tray_i18n.
Phase 5 (this revision): an app icon (window/taskbar/dock icon, plus
the .ico/.icns used when packaging with PyInstaller) and a Help > About
dialog with version info and links to the other Sieve engines.
"""

import re
import shutil
import sys
import unicodedata
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from multiprocessing import freeze_support
import json
import os
import secrets
import tempfile

from PySide6.QtCore import (Qt, QThread, Signal, Slot, QObject, QByteArray,
                            QTimer, QRegularExpression, QRect, QUrl, QDate)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTableWidget, QTableWidgetItem,
    QTabWidget, QPlainTextEdit, QFileDialog, QMessageBox, QHeaderView,
    QDialog, QFormLayout, QGridLayout, QSpinBox, QDialogButtonBox, QCheckBox,
    QComboBox, QListWidget, QListWidgetItem, QScrollArea, QSizePolicy,
    QStackedWidget, QProgressBar, QGroupBox, QAbstractItemView, QRadioButton,
    QTreeWidget, QTreeWidgetItem, QSplitter, QMenuBar, QFrame,
    QTextBrowser, QMenu, QTextEdit, QToolButton, QDateEdit, QCompleter,
)
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtGui import (QColor, QIcon, QAction, QActionGroup, QPainter,
                           QPixmap, QFontDatabase, QShortcut, QKeySequence,
                           QPalette, QFont, QTextCursor, QTextDocument,
                           QTextCharFormat, QSyntaxHighlighter,
                           QTextOption, QGuiApplication)

from PySide6 import QtCore

from sieve_tray import (
    run_scan,
    render,
    render_text,
    sanitize_file,
    sanitize_tree,
    mask_folder_rows,
    ScanResult,
    classify_observation,
    TEXT_EXTS,
    __version__,
    make_region_spec,
    validate_region_spec,
    build_region_config,
    validate_rect,
    # 2.5.0 (§3.1): the registration table references the engine-side
    # extension constants directly - the pages never carry a copy
    # (NV-T07's no-duplicate rule).
    CODE_EXTS,
    DOC_EXTS,
    GATE_DOC_EXTS,
    COHORT_GENERIC_EXTENSIONS,
    # 2.37.0: the office evidence rows of one observation, shaped for
    # the detail dialog's kind table (the kind words ride the engine's
    # own closed vocabulary).
    office_rows,
)
from sieve_canon import CN_CLEAN_EXTS, CN_TEXT_EXTS
# 2.32.0 (the manual page): the bundled chapters' loader and the pure
# display helpers.  The chapter files travel as package data (manual/ja)
# in the wheel and the frozen build, so the page reads them offline.
import sieve_tray_manual
# 2.36.0 (the help page): the purpose cards' registration and the pure
# question search.  The answers are the bundled manual's own sections,
# so the same chapters the manual page reads are the only source.
import sieve_tray_help
# 2.39.0 (the Compare Versions page): the pure layer that reads the two
# inputs, calls the Sieve Referee diff lane once, and shapes the rows,
# the filter, the order and the review state.  The tags are the engine's
# own closed vocabulary - Tray never adds one.
import sieve_tray_compare as compare_model
# 2.40.0 (the property features): the pure layer that turns the engine's
# property lanes into the panel's rows, the typed editors' ops, the
# completion, the bulk plan and the definition document.  The note text
# is written only by the engine's apply_property_ops / props_apply_vault.
import sieve_tray_properties as properties_model
# 2.34.0 (the icon layer): the one-place icon definitions.  The SVGs
# travel as strings inside the module, so the wheel and the frozen
# build render them without reading an external file.
import sieve_tray_icons as icons
# v2.7.0 (the Notes page): the observation engine and the pure row
# builders of its return values.  The closed vocabularies (the finding
# kinds, the link reasons/states/types, the skip reasons, the plan
# states/order keys, the graph views/formats) are read from the engine
# module - Tray never carries a copy (NO-T09).
import sieve_notes
from sieve_tray_notes import (
    notes_check_words,
    notes_finding_name_cell,
    notes_findings_model,
    notes_graph_output,
    notes_overview_note_rows,
    notes_overview_totals_rows,
    notes_plan_model,
    notes_tag_model,
    notes_tasks_model,
)
# 2.12.0 (the editor page's rename and export): the pure row builders
# of the rename plan, the undo result and the export status.  The
# refusal words and the name reasons ride the engine's own constants.
import sieve_tray_rename as rename_model
import sieve_tray_convert as convert_model
import sieve_tray_export_site as export_site_model
import sieve_tray_export_slides as slides_model
import sieve_tray_export_epub as epub_model
# 2.41.0: the diagram lane (the preview's figure records, the save's
# SVG bytes and the export's failed-diagram rows).  The engine words
# and the fixed note words ride the module, Tray carries no copy.
import sieve_tray_diagrams as diagrams_model
# v2.15.0 (the math render and the table of contents): the two
# checkboxes' engine arguments, the math count rows and the browser
# check folder.  The reason words ride the engine's own constant.
import sieve_tray_export_html as export_html_model
# 2.14.0 (the attachments page): the pure row builders of the
# attachments observation.  The state words ride the engine's own
# return values - Tray carries no copy.
import sieve_tray_attachments as attachments_model
# 2.11.0 (the pack pages): the pure row builders of the pack lane's
# return values.  The closed vocabularies (the inspection words, the
# error words, the verify words and causes) are read from the engine
# module at call time - Tray never carries a copy (the NO-T09 rule).
import sieve_tray_pack as pack_model
# 2.20.0 (the shared selection parts): the connected component, the
# where predicates and the exclude paths - the same parts the export
# site lane, the export epub lane and the pack page use.  The
# predicate words ride the engine's own PLAN_PREDICATES at call time.
import sieve_tray_selection as selection_model
# 2.22.0 (the Probe page): the argument building, the in-process
# engine call and the JSON-to-table shaping of the read-only
# observation reader.  The closed words (the status, the nearest, the
# margin, the format reasons and the usage reasons) ride the probe
# module's own constants at call time - Tray never carries a copy.
import sieve_tray_probe as probe_model
# 2.29.0 (the Tidy PDF page): the page-range parser and the three
# file operations (the split, the merge and the rotate) on pypdf.
# The refusal words ride the pdf module's own constants at call
# time - Tray never carries a copy.
import sieve_tray_pdf as pdf_model
from sieve_tray_pdf import PDF_FILE_EXTS
# 2.30.0 (the Scratch Run page): the language registry, the run-only
# process and the display decisions.  The closed result words ride the
# scratch module's own constants at call time - Tray never carries a
# copy.  The runs write into one fresh temp folder and remove it when
# the run ends; nothing about a run is stored.
import sieve_tray_scratch as scratch_model
# 2.31.0 (the Page Images & OCR page): the OS route decisions, the
# output naming and the per-page runner over the OS's own raster and
# text-recognition features.  The closed refusal words and the route
# words ride the ocr module's own constants at call time - Tray never
# carries a copy.  The runs write into one fresh temp folder and
# remove it when the run ends; the originals are only read and the
# outputs land all at once or not at all.
import sieve_tray_ocr as ocr_model
from sieve_tray_ocr import OCR_FILE_EXTS
# 2.8.0 (the editor page): the pure decision layer of the writing
# screen.  The writes go through the sieve_notes save core only
# (save_note / save_note_as / create_note) and the recovery drafts
# through write_recovery, outside the vault; the tray never opens a
# file for writing itself.  The page decides nothing about
# encodings, newlines, external changes or recovery timing on its own:
# every verdict is the engine's return value, and the recovery timing
# is the engine's pure function handed the tray's counters.
import sieve_tray_editor as editor
from sieve_tray_editor import (
    EDITOR_HIGHLIGHT_LIMIT,
    STATUS_DEBOUNCE_MS,
    FOLD_MARK_WIDTH,
    PREVIEW_AUTO_LIMIT_CHARS,
    PREVIEW_DEBOUNCE_MS,
    STATE_RESOLVED,
    STATE_BROKEN,
    STATE_AMBIGUOUS,
)
from sieve_tray_storage import Storage, RunSummary
from sieve_tray_i18n import (
    tr, normalize_language, SUPPORTED_LANGUAGES, LANGUAGE_NAMES,
    DOC_AXIS_LABELS, CODE_AXIS_LABELS, TEXT_AXIS_LABELS,
    neutral_unobserved_text,
    # 2.37.0: the office kinds' two-language explanations for the
    # detail dialog's kind table.
    office_kind_label,
)

from sieve_tray import (
    crowd_anonymize,
    crowd_dry_run,
    crowd_inspect,
    crowd_parse_config,
    crowd_read_table,
    crowd_refusal_message,
    crowd_scan_open,
    save_scan_html,
    remove_scan_temp_file,
    sweep_scan_temp_files,
    unobserved_stage,
    # 2.37.0: the Word document masking's engine call and the receipt's
    # display rows (the docx block's own words, nothing recomputed).
    mask_docx_run,
    docx_receipt_rows,
    # 2.37.0: the external-table matching's display rows (the
    # findings' own keys, nothing recomputed).
    crowd_link_rows,
)
from sieve_crowd import ConfigError, InputError, Role, parse_key
from sieve_crowd.hints import hint as crowd_hint
from sieve_crowd.tableio import detect_format, _EXTENSIONS as CROWD_TABLE_EXTS


def resource_path(relative: str) -> Path:
    """Resolve a bundled resource (e.g. an icon) both when running from
    source and when frozen into a PyInstaller executable, where files
    added via --add-data are extracted under sys._MEIPASS at runtime."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    return base / relative


FLAGGED_BG = QColor("#fff5f5")
# v1.1.0: neutral third-state color - neither the green of clean nor the
# emphasis of flagged (design doc §2-3). The exact look is the user's decision;
# this gray is the minimal default, alternatives go into the report.
# v1.4.0 (design §3.2): the row background now follows the three stages
# (remedy / environment / excluded); UNOBSERVED_BG stays as the
# environment-stage color (engine_unavailable), so that row keeps its
# v1.3.0 look. The reason text stays in the row in every case.
UNOBSERVED_BG = QColor("#f0f0f0")
UNOBSERVED_STAGE_BG = {
    "remedy": QColor("#fff4d6"),
    "environment": QColor("#f0f0f0"),
    "excluded": QColor("#f8f8f8"),
}
SIGNAL_BG = {
    "RED": QColor("#ffe0e0"),
    "YELLOW": QColor("#fff4cc"),
}
# v0.9.0: signal-colored text for the Signal column so the row is
# identifiable even on a calibrated monitor where the pastel background
# alone may be too subtle. RED/YELLOW get distinct hues for foreground.
SIGNAL_FG = {
    "RED": QColor("#b00000"),
    "YELLOW": QColor("#8a5a00"),
}


# ===========================================================================
# 2.5.0 (the 迷わない画面 request §3.1): the ONE registration table of
# the sidebar.  Every sidebar row - the five headings and the sixteen
# pages - is defined here and nowhere else; the sidebar, the はじめに
# cards, Ctrl/Cmd+1..9 and the last_page restore are built from it.
# Fields:
#   kind           "page" (selectable) or "head" (the non-selectable
#                  heading row).
#   key            the stable identifier (last_page stores it).
#   name_key/tip_key  the i18n keys of the display name and the
#                  one-sentence tooltip.
#   folder_input   a FOLDER drop matches the page (the page walks
#                  folders); folder_delivers - the folder then lands
#                  in the page's input (False for the scan pages, whose
#                  input row is absent and whose operation is the scan
#                  itself: those open only).
#   file_exts      the extensions a FILE drop matches - ALWAYS a
#                  reference to the engine-side constant, never a copy.
#                  None (rename / manifest) means the page handles no
#                  extension by name, so per the 2026-11-23 ruling it
#                  leaves the file-drop candidates entirely.
#                  table_diff carries {".csv"}: the engine import
#                  (sieve_canon.run_table_diff) has no extension
#                  constant - it reads comma-CSV - so the registered
#                  type is the one the import actually accepts.
#   file_delivers  a matched file then lands in the page's input
#                  (crowd and clean; the rest open only).
# Pages without any drop field (start, draw - the roster is a helper
# field, §2-5 ruling -, history, sanitize_history) never join the
# drop candidates.
# ===========================================================================

PAGE_DEFS = (
    {"kind": "page", "key": "start", "icon": "start", "name_key": "start_tab",
     "tip_key": "start_tip"},
    {"kind": "head", "key": "grp_before_ai", "name_key": "grp_before_ai_tab",
     "tip_key": "grp_before_ai_tip"},
    {"kind": "page", "key": "gate", "icon": "gate", "name_key": "gate_tab",
     "tip_key": "gate_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": GATE_DOC_EXTS, "file_delivers": False},
    {"kind": "page", "key": "crowd", "icon": "crowd", "name_key": "crowd_tab",
     "tip_key": "crowd_tip",
     "folder_input": False,
     "file_exts": frozenset(CROWD_TABLE_EXTS), "file_delivers": True},
    # 2.9.0 (the masking page): the two masking operations leave the
    # scan row and gain their own page, after crowd and before doc.
    # The folder drop fills the page's own folder field (the
    # gate / cohort / notes shape); the file lane carries {".png"} -
    # the engine's image lane reads PNG only (the image-editor ruling),
    # and a matched PNG enters the image masking flow (file_delivers).
    {"kind": "page", "key": "mask", "icon": "mask", "name_key": "mask_tab",
     "tip_key": "mask_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".png"}), "file_delivers": True},
    {"kind": "page", "key": "doc", "icon": "doc", "name_key": "doc_tab",
     "tip_key": "doc_tip",
     "folder_input": True, "folder_delivers": False,
     "file_exts": DOC_EXTS, "file_delivers": False},
    {"kind": "head", "key": "grp_compare", "name_key": "grp_compare_tab",
     "tip_key": "grp_compare_tip"},
    {"kind": "page", "key": "cohort", "icon": "cohort", "name_key": "cohort_tab",
     "tip_key": "cohort_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset(GATE_DOC_EXTS) | frozenset(CODE_EXTS)
                  | frozenset(COHORT_GENERIC_EXTENSIONS),
     "file_delivers": False},
    {"kind": "page", "key": "text", "icon": "text", "name_key": "text_tab",
     "tip_key": "text_tip",
     "folder_input": True, "folder_delivers": False,
     "file_exts": TEXT_EXTS, "file_delivers": False},
    {"kind": "page", "key": "code", "icon": "code", "name_key": "code_tab",
     "tip_key": "code_tip",
     "folder_input": True, "folder_delivers": False,
     "file_exts": CODE_EXTS, "file_delivers": False},
    {"kind": "page", "key": "audit", "icon": "audit", "name_key": "audit_tab",
     "tip_key": "audit_tip",
     "folder_input": True, "folder_delivers": False,
     "file_exts": TEXT_EXTS, "file_delivers": False},
    {"kind": "page", "key": "table_diff", "icon": "table_diff", "name_key": "table_diff_tab",
     "tip_key": "table_diff_tip",
     "folder_input": False,
     "file_exts": frozenset({".csv"}), "file_delivers": False},
    # 2.39.0 (the Compare Versions page): the two versions line up -
    # one file or a folder each, the engine's diff lane reads both
    # shapes.  The folder drop fills the page's old-version field (the
    # gate / cohort shape); the file lane carries TEXT_EXTS - the same
    # extensions the engine's diff lane reads - and a matched file only
    # opens the page (the notes ruling): the two versions are a pair,
    # so the page fills its own fields through its own buttons and its
    # own drop handler.
    {"kind": "page", "key": "compare_versions", "icon": "compare_versions",
     "name_key": "compare_versions_tab", "tip_key": "compare_versions_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": TEXT_EXTS, "file_delivers": False},
    {"kind": "head", "key": "grp_tidy", "name_key": "grp_tidy_tab",
     "tip_key": "grp_tidy_tip"},
    {"kind": "page", "key": "rename", "icon": "rename", "name_key": "rename_tab",
     "tip_key": "rename_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": None, "file_delivers": False},
    {"kind": "page", "key": "clean", "icon": "clean", "name_key": "clean_tab",
     "tip_key": "clean_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset(CN_CLEAN_EXTS), "file_delivers": True},
    {"kind": "page", "key": "normalize", "icon": "normalize", "name_key": "normalize_tab",
     "tip_key": "normalize_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": CN_TEXT_EXTS, "file_delivers": False},
    # 2.29.0 (the Tidy PDF page): the file operations read the picked
    # PDF files themselves, so the folder drop does not match (the
    # probe shape).  The file lane carries {".pdf"} - the extension
    # rides the pdf module's own constant - and a matched file only
    # opens the page (the notes ruling): the page fills its own
    # fields through its own buttons.
    {"kind": "page", "key": "pdf", "icon": "pdf", "name_key": "pdf_tab",
     "tip_key": "pdf_tip",
     "folder_input": False,
     "file_exts": PDF_FILE_EXTS, "file_delivers": False},
    # 2.31.0 (the Page Images & OCR page): the page rasters and the OS
    # text recognition read the picked file itself, so the folder drop
    # does not match (the pdf shape).  The file lane carries the ocr
    # module's own constant - the PDFs raster and the PNG/JPEG images
    # OCR - and a matched file only opens the page (the notes ruling):
    # the page fills its own fields through its own buttons.
    {"kind": "page", "key": "ocr", "icon": "ocr", "name_key": "ocr_tab",
     "tip_key": "ocr_tip",
     "folder_input": False,
     "file_exts": OCR_FILE_EXTS, "file_delivers": False},
    # v2.7.0 (the Notes page): the notes observation walks a vault
    # folder, so the folder drop delivers (the gate / cohort shape).
    # The file lane carries {".md"}: sieve_notes reads notes ending
    # .md only and has no engine-side extension constant, so the
    # registered type is the one the import actually accepts (the
    # table_diff ruling) - a matched file only opens the page.
    {"kind": "head", "key": "grp_notes", "name_key": "grp_notes_tab",
     "tip_key": "grp_notes_tip"},
    # 2.8.0 (the editor page): the writing screen joins ahead of the
    # read-only browse page - 24 rows, 18 pages.
    # The folder drop opens that folder (folder_delivers is true, the
    # gate / cohort / notes shape); the file lane carries {".md"} like
    # notes - a matched file only opens the page, it never lands in a
    # text field (the 2.7.0 notes ruling).
    {"kind": "page", "key": "editor", "icon": "editor", "name_key": "editor_tab",
     "tip_key": "editor_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    {"kind": "page", "key": "notes", "icon": "notes", "name_key": "notes_tab",
     "tip_key": "notes_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    # 2.40.0 (the Explore notes page): the vault's files, properties
    # and tags in one screen - the folder drop delivers like the notes
    # observation's, and a matched .md file only opens the page
    {"kind": "page", "key": "explore_notes", "icon": "explore_notes",
     "name_key": "explore_notes_tab", "tip_key": "explore_notes_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    # 2.11.0 (the pack pages): the materials build walks the vault
    # folder, so the folder drop delivers (the notes shape); the file
    # lane carries {".md"} like notes - a matched file only opens the
    # page.  The reply check has no input lane of its own: its receipt
    # and its vault ride from the materials page's last build.
    {"kind": "page", "key": "pack", "icon": "pack", "name_key": "pack_tab",
     "tip_key": "pack_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    {"kind": "page", "key": "reply_check", "icon": "reply_check", "name_key": "reply_check_tab",
     "tip_key": "reply_check_tip"},
    # 2.13.0 (the export page): the site export walks the vault folder,
    # so the folder drop delivers (the notes shape); the file lane
    # carries {".md"} like notes - a matched file only opens the page.
    {"kind": "page", "key": "export_site", "icon": "export_site", "name_key": "export_site_tab",
     "tip_key": "export_site_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    # v2.16.0 (the slides page): the one-note slide deck walks the vault
    # folder, so the folder drop delivers (the notes shape); the file
    # lane carries {".md"} - a matched note fills the page's note input
    # (the one-note selection, the same relative-path writing the
    # materials page's starting notes use).
    {"kind": "page", "key": "slides", "icon": "slides", "name_key": "slides_tab",
     "tip_key": "slides_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": True},
    # 2.14.0 (the attachments page): the attachments observation walks
    # the vault folder, so the folder drop delivers (the notes shape);
    # the file lane carries {".md"} like notes - a matched file only
    # opens the page.
    {"kind": "page", "key": "attachments", "icon": "attachments", "name_key": "attachments_tab",
     "tip_key": "attachments_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": frozenset({".md"}), "file_delivers": False},
    # 2.30.0 (the Scratch Run page): the run takes no file input - the
    # code comes from the page's own editor pane (the note flow fills
    # it through its own action), so no drop lane exists (the draw /
    # history shape: the page never joins the drop candidates).
    {"kind": "page", "key": "scratch", "icon": "scratch", "name_key": "scratch_tab",
     "tip_key": "scratch_tip"},
    {"kind": "head", "key": "grp_records", "name_key": "grp_records_tab",
     "tip_key": "grp_records_tip"},
    {"kind": "page", "key": "manifest", "icon": "manifest", "name_key": "manifest_tab",
     "tip_key": "manifest_tip",
     "folder_input": True, "folder_delivers": True,
     "file_exts": None, "file_delivers": False},
    {"kind": "page", "key": "draw", "icon": "draw", "name_key": "draw_tab",
     "tip_key": "draw_tip"},
    # 2.22.0 (the Probe page): the read-only observation reader walks
    # no folder - the inputs are the observation and reference files
    # themselves, so the folder drop does not match.  The file lane
    # carries {".json"} - the observation files are JSON files and the
    # engine has no extension constant (the table_diff ruling: the
    # registered type is what the files actually are) - and a matched
    # file only opens the page (the notes ruling): the page fills its
    # own fields through its own buttons.
    {"kind": "page", "key": "probe", "icon": "probe", "name_key": "probe_tab",
     "tip_key": "probe_tip",
     "folder_input": False,
     "file_exts": frozenset({".json"}), "file_delivers": False},
    {"kind": "head", "key": "grp_history", "name_key": "grp_history_tab",
     "tip_key": "grp_history_tip"},
    {"kind": "page", "key": "history", "icon": "history", "name_key": "history_tab",
     "tip_key": "history_tip"},
    {"kind": "page", "key": "sanitize_history", "icon": "sanitize_history",
     "name_key": "sanitize_history_tab", "tip_key": "sanitize_history_tip"},
    # 2.32.0 (the manual page): the bundled manual reads offline in the
    # app - the chapters travel as package data and no input lane of
    # its own exists (the draw / history shape: the page never joins
    # the drop candidates).
    {"kind": "page", "key": "manual", "icon": "manual", "name_key": "manual_tab",
     "tip_key": "manual_tip"},
    # 2.36.0 (the help page): the find-a-screen page - the purpose
    # cards and the typed question read the bundled manual only, so no
    # input lane of its own exists either (the manual shape: the page
    # never joins the drop candidates).
    {"kind": "page", "key": "help", "icon": "search", "name_key": "help_tab",
     "tip_key": "help_tip"},
)

# the counted display (the (n) suffix) rides the six measured pages
# only - the §3.2 clause-table correction of 2026-11-22.
_COUNTED_PAGES = frozenset(
    {"doc", "code", "text", "audit", "history", "sanitize_history"})

# 2.34.0: the sidebar's icon ink - the row text is the fixed #1a2029
# on the fixed light #f5f6f8 strip (2.5.0), so the icons draw in the
# same fixed ink instead of the changing palette colour.
_SIDEBAR_INK = "#1a2029"

# the はじめに cards (§3.3): the title key and the pages of the card,
# in the registration-table order.  The cards carry no history.
START_CARDS = (
    # 2.9.0: the masking page joins the before-AI card between crowd
    # and doc.
    ("start_card_before_ai", ("gate", "crowd", "mask", "doc")),
    ("start_card_compare",
     ("cohort", "text", "code", "audit", "table_diff",
      "compare_versions")),
    # 2.29.0: the tidy-PDF page joins the tidy card after normalize.
    # 2.31.0: the page-images-and-OCR page rides after it - the two
    # pages share the tidy lane's own pick-file-then-write-folder
    # shape.
    ("start_card_tidy", ("rename", "clean", "normalize", "pdf", "ocr")),
    # 2.8.0: the notes card carries the editor page ahead of the
    # browse page.  2.11.0: the pack pages join after them.  2.13.0:
    # the export page rides after the pack pages.  2.14.0: the
    # attachments page rides after the export page.  v2.16.0: the
    # slides page rides between the export page and the attachments
    # page.  2.30.0: the scratch run page closes the card (the run is
    # the note flow's own next step - the code block at the caret
    # opens there).
    ("start_card_notes", ("editor", "notes", "explore_notes", "pack",
                          "reply_check", "export_site", "slides",
                          "attachments", "scratch")),
    ("start_card_records", ("manifest", "draw", "probe")),
)


def drop_candidates(paths, pages=None):
    """The drop-candidate classifier of the はじめに page (§3.3).

    Pure and mechanical: only ``is_dir()`` and the name suffix are
    read - never a file's contents (the NV-T05 detection pins this by
    monkeypatching every content reader).  Returns the sidebar-ordered
    ``(key, mode, accepted)`` triples:
      mode     "input" when the page can receive the matched input,
               "open" when the page only opens;
      accepted "all" when the page matches every dropped path, "some"
               when it matches only part of the drop (a folder-and-file
               mix puts the folder-only pages - rename, manifest - in
               the "some" group, the 2026-11-23 ruling).
    The headings, start itself and the pages without an input lane
    (draw / history / sanitize_history) never appear.  The candidate
    order is the sidebar page order.
    """
    if pages is None:
        pages = PAGE_DEFS
    paths = [Path(p) for p in paths]
    folders = [p for p in paths if p.is_dir()]
    files = [p for p in paths if not p.is_dir()]
    out = []
    for d in pages:
        if d.get("kind") != "page":
            continue
        exts = d.get("file_exts")
        hits_any = False
        hits_all = True
        if folders:
            if d.get("folder_input"):
                hits_any = True
            else:
                hits_all = False
        for f in files:
            if exts and f.suffix.lower() in exts:
                hits_any = True
            else:
                hits_all = False
        if not hits_any:
            continue
        if folders and d.get("folder_delivers"):
            mode = "input"
        elif files and d.get("file_delivers"):
            mode = "input"
        else:
            mode = "open"
        out.append((d["key"], mode, "all" if hits_all else "some"))
    return out


def _palette_fold(text: str) -> str:
    """The palette's match key: the word folds both the letter case
    and the full/half-width shapes away (NFKC, then casefold), so the
    same input matches the same rows every time."""
    return unicodedata.normalize("NFKC", text).casefold()


def palette_rows(query, pages, chapters, recent_notes, bookmarked_notes,
                 not_found_label):
    """The quick-jump palette's rows (the 2.34.0 pure display).

    The arguments carry everything: ``pages`` is the
    ``((key, name, tip), ...)`` of the registration table's page rows,
    ``chapters`` the bundled manual's chapters (the loader's dicts),
    ``recent_notes`` the opened-note relative paths newest first and
    ``bookmarked_notes`` the paths whose tab holds bookmarks - both
    tuples, the caller reads them off the existing records.  The
    ``not_found_label`` is the one row that stands in for the empty
    list when the query matches nothing.

    Returns the row tuples ``(kind, payload, label, detail)`` in one
    fixed order: an empty query answers the recent items first (the
    newest note, then the bookmarked notes, then every page, then
    every chapter), a query narrows to the matching pages (name or
    description), chapters (the manual's own ``search_chapters``) and
    notes (the path) in that same order.  The match folds the letter
    case and the full/half-width shapes away, the order never depends
    on anything but the inputs, and the same query builds the same
    rows.  ``kind`` reads "page" / "chapter" / "note"; the
    not-found row reads "none" and carries the label alone."""
    # the display rows the tables share: pages in the sidebar order,
    # chapters in the bundled order, notes in the existing records'
    # order (recent first, then the bookmarked ones not already there)
    page_rows = tuple(
        ("page", key, name, tip) for key, name, tip in pages)
    chapter_rows = tuple(
        ("chapter", chapter["chapter_id"], chapter["title"],
         chapter["summary"])
        for chapter in (chapters or ()))
    note_order = list(dict.fromkeys(
        list(recent_notes or ()) + list(bookmarked_notes or ())))
    note_rows = tuple(
        ("note", relpath, relpath, "") for relpath in note_order)
    if not str(query).strip():
        return note_rows + page_rows + chapter_rows
    needle = _palette_fold(str(query)).strip()
    if not needle:
        return note_rows + page_rows + chapter_rows
    picked_pages = tuple(
        row for row in page_rows
        if needle in _palette_fold(row[2])
        or needle in _palette_fold(row[3]))
    picked_chapters = tuple(
        ("chapter", chapter["chapter_id"], chapter["title"],
         chapter["summary"])
        for chapter in sieve_tray_manual.search_chapters(chapters, needle))
    picked_notes = tuple(
        row for row in note_rows
        if needle in _palette_fold(row[1]))
    rows = picked_pages + picked_chapters + picked_notes
    if not rows:
        return (("none", "", not_found_label, ""),)
    return rows


class ScanWorker(QObject):
    """Runs run_scan() on a background thread so the UI stays responsive."""

    progress = Signal(str)
    finished = Signal(object)   # ScanResult
    failed = Signal(str)

    def __init__(self, input_dir: Path, audit_modifier_vocab: str = "",
                 groups=None):
        super().__init__()
        self.input_dir = input_dir
        # v0.8.0: optional override path for the audit lane's modifier
        # vocab. Empty string = use the bundled default (audit_documents
        # falls back to sieve_referee.DEFAULT_MODIFIER_VOCAB).
        self.audit_modifier_vocab = audit_modifier_vocab
        # v0.9.0: optional explicit groups list (file-selection mode).
        # When set, run_scan skips scan(input_dir) and uses these groups
        # directly. None = folder mode (unchanged from v0.8.0).
        self.groups = groups

    def run(self):
        try:
            result = run_scan(
                self.input_dir,
                progress=self.progress.emit,
                audit_modifier_vocab=self.audit_modifier_vocab or None,
                groups=self.groups,
            )
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class SanitizeWorker(QObject):
    """Runs sanitize_tree() on a background thread (same pattern as
    ScanWorker) so the UI stays responsive on large folders."""

    progress = Signal(str)
    finished = Signal(object)   # sanitize_tree summary dict
    failed = Signal(str)

    def __init__(self, input_dir: Path, config_path: Path, out_root: Path):
        super().__init__()
        self.input_dir = input_dir
        self.config_path = config_path
        self.out_root = out_root

    def run(self):
        try:
            summary = sanitize_tree(self.input_dir, self.config_path,
                                    self.out_root, progress=self.progress.emit)
            self.finished.emit(summary)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class MaskFolderWorker(QObject):
    """Runs the 2.33.0 whole-folder masking on a background thread (the
    SanitizeWorker pattern): one engine call for the whole folder, the
    engine's own receipt back for the display rows.  The 2.37.0 docx
    lane rides the same worker with the two keep choices."""

    progress = Signal(str)
    finished = Signal(object)   # mask_folder_run result dict
    failed = Signal(str)

    def __init__(self, input_dir: Path, config_path: Path, out_root: Path,
                 keep_properties=False, keep_comments=False):
        super().__init__()
        self.input_dir = input_dir
        self.config_path = config_path
        self.out_root = out_root
        self.keep_properties = bool(keep_properties)
        self.keep_comments = bool(keep_comments)

    def run(self):
        try:
            from sieve_tray import mask_folder_run
            result = mask_folder_run(self.input_dir, self.config_path,
                                     self.out_root,
                                     keep_properties=self.keep_properties,
                                     keep_comments=self.keep_comments)
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")

CROWD_OK_BG = QColor("#e2f6e2")
CROWD_OK_FG = QColor("#1a6b1a")


def crowd_default_output(input_path: Path) -> Path:
    """Default crowd output path: <stem>_anonymized.<ext> next to the
    input file. The input itself is never the default.

    v1.3.0: an .xlsx input defaults to a .csv output - the engine
    writes csv/json/xml only.
    """
    ext = input_path.suffix
    if ext.lower() == ".xlsx":
        ext = ".csv"
    return input_path.with_name(
        input_path.stem + "_anonymized" + ext)


class CrowdWorker(QObject):
    """Runs crowd_dry_run()/crowd_anonymize() on a background thread
    (same pattern as ScanWorker / SanitizeWorker) so the UI stays
    responsive on large tables.

    v2.33.0: the "verify" mode runs the engine's final check on the
    table file the verify target names (read through the same input
    layer, checked with the same config the measure/run lanes parse) -
    the worker reads none of the widgets.

    2.37.0: the "link" mode runs the engine's external-table matching
    on the two table files the section names (the same input layer, the
    same config text the page's own editor carries) - the engine's own
    findings come back unchanged, a refusal as its one-line sentence."""

    progress = Signal(str)
    finished = Signal(object)   # crowd summary dict
    failed = Signal(str)

    def __init__(self, mode: str, header, rows, cfg, *, io=None,
                 output_path=None, lang="en", verify_path=None,
                 link_public=None, link_external=None, link_on=None,
                 link_config_text=None):
        super().__init__()
        self.mode = mode    # "dry_run" | "run" | "verify" | "link"
        self.header = header
        self.rows = rows
        self.cfg = cfg
        self.io = io
        self.output_path = output_path
        self.lang = lang
        self.verify_path = verify_path
        self.link_public = link_public
        self.link_external = link_external
        self.link_on = link_on
        self.link_config_text = link_config_text

    def run(self):
        try:
            if self.mode == "dry_run":
                summary = crowd_dry_run(self.header, self.rows, self.cfg,
                                        lang=self.lang)
            elif self.mode == "verify":
                from sieve_tray import crowd_read_table, crowd_verify
                header, rows, _notices = crowd_read_table(
                    Path(self.verify_path))
                summary = crowd_verify(header, rows, self.cfg)
            elif self.mode == "link":
                from sieve_tray import crowd_link_findings
                summary = crowd_link_findings(
                    self.link_public, self.link_external, self.link_on,
                    self.link_config_text)
            else:
                summary = crowd_anonymize(self.header, self.rows, self.cfg,
                                          io=self.io,
                                          output_path=self.output_path,
                                          lang=self.lang)
            self.finished.emit(summary)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")

class CohortWorker(QObject):
    """Runs run_cohort() on a background thread (the same pattern as
    ScanWorker / SanitizeWorker / CrowdWorker; the §3.9 ruling: the
    Cohort run leaves the UI thread, so a big comparison never freezes
    the window).  The run's arguments are captured at start - the
    worker reads none of the widgets."""

    progress = Signal(str)
    finished = Signal(object)   # cohort receipt dict
    failed = Signal(str)

    def __init__(self, input_dir: Path, output_dir: Path, *,
                 base_paths=None, exclude_quotes: bool = False,
                 exclude_bibliography: bool = False,
                 include_paths: bool = True,
                 include_input_hashes: bool = True,
                 storage_path=None, lang: str = "en"):
        super().__init__()
        self.input_dir = input_dir
        self.output_dir = output_dir
        self.base_paths = list(base_paths or [])
        self.exclude_quotes = exclude_quotes
        self.exclude_bibliography = exclude_bibliography
        self.include_paths = include_paths
        self.include_input_hashes = include_input_hashes
        self.storage_path = storage_path
        self.lang = lang

    def run(self):
        try:
            from sieve_tray import run_cohort
            receipt = run_cohort(
                Path(self.input_dir), Path(self.output_dir),
                base_paths=[Path(p) for p in self.base_paths] or None,
                exclude_quotes=self.exclude_quotes,
                exclude_bibliography=self.exclude_bibliography,
                include_paths=self.include_paths,
                include_input_hashes=self.include_input_hashes,
                storage_path=self.storage_path,
                lang=self.lang,
                progress=self.progress.emit)
            self.finished.emit(receipt)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


def normalize_rect(x1, y1, x2, y2):
    """Normalize two drag endpoints into an x/y/w/h dict (direction-
    agnostic)."""
    return {"x": min(x1, x2), "y": min(y1, y2),
            "w": abs(x2 - x1), "h": abs(y2 - y1)}


def clamp_point(x, y, img_w, img_h):
    """Clamp a pixel coordinate into the 0..img_w-1 / 0..img_h-1 bounds."""
    return (max(0, min(x, img_w - 1)), max(0, min(y, img_h - 1)))


def image_output_paths(image_path, export_dir):
    """Build the auto config and output paths for one PNG sanitize run."""
    src = Path(image_path)
    return (Path(export_dir) / (src.stem + "_regions.txt"),
            Path(export_dir) / (src.stem + "_sanitized.png"))


def masking_summary_text(summary, tr_fn):
    """The summary message of one masking run - the same shape the
    scan-row flow has always shown.  The 2.9.0 masking page calls this
    too, so the moved operation shows the same words and the same
    numbers wherever it runs from."""
    if summary.get("config_error"):
        return tr_fn("sanitize_config_error", err=summary["config_error"])
    if summary["skipped"]:
        return tr_fn("sanitize_skipped")
    integrity_bad = summary["integrity_bad_count"]
    if integrity_bad:
        integrity = tr_fn("sanitize_integrity_fail", k=integrity_bad)
    else:
        integrity = tr_fn("sanitize_integrity_ok")
    message = tr_fn("sanitize_done_label", n=summary["n_files"],
                    ok=summary["ok_count"],
                    masked=summary["masked_total"], integrity=integrity)
    if summary["failed"]:
        listing = "\n".join(str(rel) for rel, _ in summary["failed"])
        message += tr_fn("sanitize_failed_files", files=listing)
    if summary.get("excluded"):
        listing = "\n".join("%s (%s)" % (rel, reason)
                            for rel, reason in summary["excluded"])
        message += tr_fn("sanitize_excluded_files", files=listing)
    return message


class NotesWorker(QObject):
    """Runs the sieve-notes observations on a background thread (the
    same pattern as ScanWorker / SanitizeWorker / CrowdWorker /
    CohortWorker; the same §3.9 reasoning the Cohort page carries:
    the observations take up to seconds per call - 0.2-11 s measured
    on a 2,000-note vault in the 2.7.0 pre-work report - so the notes
    page never runs them on the UI thread).  The arguments are
    captured at start - the worker reads none of the widgets and
    writes nothing to disk (the page is read-only)."""

    progress = Signal(str)
    finished = Signal(object)   # (job, result dict)
    failed = Signal(str)

    def __init__(self, vault: Path, job: str, *, include_hidden_dirs=False,
                 view="links", fmt="svg", rules_text=None, order=None,
                 checks=(), require_keys=(), aliases=False):
        super().__init__()
        self.vault = vault
        self.job = job                # "observe" | "graph" | "plan"
        self.include_hidden_dirs = include_hidden_dirs
        self.view = view
        self.fmt = fmt
        self.rules_text = rules_text
        self.order = order
        # 2.12.0: the markdown checks ride the page's own checkbox
        self.checks = tuple(checks)
        self.require_keys = tuple(require_keys)
        # v2.18.0: the aliases resolution rides the page's own checkbox
        self.aliases = bool(aliases)

    def run(self):
        try:
            # v2.18.0: the aliases resolution rides the page's own
            # checkbox - off hands no argument at all (the engine's own
            # default keeps the plain run)
            alias_kwargs = {"aliases": True} if self.aliases else {}
            if self.job == "observe":
                # one explain=True call serves the overview and the
                # candidates join: its totals/notes equal the plain
                # call's (measured on the published 0.5.0 wheel) and
                # the broken-links rows carry reason/candidates
                index = sieve_notes.index_vault(
                    self.vault, explain=True,
                    include_hidden_dirs=self.include_hidden_dirs,
                    **alias_kwargs)
                self.progress.emit("index")
                diagnose = sieve_notes.diagnose_vault(
                    self.vault,
                    include_hidden_dirs=self.include_hidden_dirs,
                    checks=self.checks, require_keys=self.require_keys,
                    **alias_kwargs)
                self.progress.emit("diagnose")
                tags = sieve_notes.tags_vault(
                    self.vault,
                    include_hidden_dirs=self.include_hidden_dirs)
                self.progress.emit("tags")
                # 2.12.0: the task counts (the text never leaves the
                # engine; the result carries counts and lines only)
                tasks = sieve_notes.tasks_vault(
                    self.vault,
                    include_hidden_dirs=self.include_hidden_dirs)
                self.progress.emit("tasks")
                self.finished.emit(("observe", {
                    "index": index,
                    "diagnose": diagnose,
                    "tags": tags,
                    "tasks": tasks}))
            elif self.job == "graph":
                result = sieve_notes.graph_vault(
                    self.vault, view=self.view, fmt=self.fmt,
                    include_hidden_dirs=self.include_hidden_dirs,
                    **alias_kwargs)
                self.finished.emit(("graph", result))
            elif self.job == "plan":
                if self.rules_text is not None and self.order is None:
                    result = sieve_notes.plan_vault(
                        self.vault, rules_text=self.rules_text,
                        include_hidden_dirs=self.include_hidden_dirs)
                elif self.order is not None and self.rules_text is None:
                    result = sieve_notes.plan_vault(
                        self.vault, order=self.order,
                        include_hidden_dirs=self.include_hidden_dirs)
                else:
                    # neither (or both) - the engine answers
                    # invalid_option itself; the page shows it as-is
                    result = sieve_notes.plan_vault(
                        self.vault, rules_text=self.rules_text,
                        order=self.order,
                        include_hidden_dirs=self.include_hidden_dirs)
                self.finished.emit(("plan", result))
            else:
                raise ValueError(f"unknown notes job: {self.job}")
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class PackWorker(QObject):
    """Runs the pack lane's engine calls on a background thread (the
    NotesWorker pattern: the calls can take up to seconds on a large
    vault, so the pages never run them on the UI thread).  The
    arguments are captured at start - the worker reads none of the
    widgets.  The pack job builds the materials (pack_vault), the
    reply job resolves the receipt's note paths and checks the pasted
    reply (paths_from_receipt + reply_check) and the verify job checks
    a saved receipt against the vault (pack_verify).  Nothing here
    writes to disk."""

    progress = Signal(str)
    finished = Signal(object)   # (job, result object)
    failed = Signal(str)

    def __init__(self, vault, job, *, roots=None, hops=0, direction="out",
                 granularity="full", template=None, values=None,
                 goal=None, constraints=None, budget_tokens=None,
                 diet=False, reply=None, receipt=None, aliases=False,
                 component=False, where=(), exclude=()):
        super().__init__()
        self.vault = vault
        self.job = job                # "pack" | "reply" | "verify"
        self.roots = roots
        self.hops = hops
        self.direction = direction
        self.granularity = granularity
        self.template = template
        self.values = values
        self.goal = goal
        self.constraints = constraints
        self.budget_tokens = budget_tokens
        self.diet = diet
        self.reply = reply
        self.receipt = receipt
        # v2.18.0: the aliases resolution rides the page's own checkbox
        self.aliases = bool(aliases)
        # v2.20.0: the shared selection parts (the connected component,
        # the where predicates and the exclude paths) - the same parts
        # the export lanes use, assembled by the shared selection layer
        self.selection_kwargs = pack_model.call_args(
            bool(component), list(where), list(exclude))

    def run(self):
        try:
            if self.job == "pack":
                # v2.18.0: the aliases resolution rides the checkbox -
                # off hands no argument at all (the engine's own
                # default); the return's receipt carries the selection
                # as the engine wrote it and Tray copies it unchanged.
                # v2.20.0: the selection parts ride the same rule -
                # every off or empty choice hands no argument at all
                alias_kwargs = {"aliases": True} if self.aliases else {}
                result = sieve_notes.pack_vault(
                    self.vault,
                    roots=self.roots or [],
                    hops=self.hops,
                    direction=self.direction,
                    default_granularity=self.granularity,
                    template=self.template,
                    values=self.values,
                    goal=self.goal,
                    constraints=self.constraints,
                    budget_tokens=self.budget_tokens,
                    diet=self.diet,
                    **alias_kwargs,
                    **self.selection_kwargs)
                self.progress.emit("pack")
                self.finished.emit(("pack", result))
            elif self.job == "reply":
                paths = sieve_notes.paths_from_receipt(self.receipt)
                result = sieve_notes.reply_check(
                    self.vault, self.reply, paths=paths)
                self.progress.emit("reply")
                self.finished.emit(("reply",
                                    {"paths": list(paths),
                                     "check": result}))
            elif self.job == "verify":
                result = sieve_notes.pack_verify(self.vault, self.receipt)
                self.progress.emit("verify")
                self.finished.emit(("verify", result))
            else:
                raise ValueError(f"unknown pack job: {self.job}")
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class ImageCanvas(QLabel):
    """1:1 image view with translucent region overlays and drag-to-select.

    Canvas coordinates are pixel coordinates (the 1:1 display removes
    coordinate mapping from the risk surface). A completed drag emits
    region_selected(x, y, w, h); zero-area drags are ignored because the
    engine rejects zero-area regions (exit code 2). Overlay geometry is
    clamped to the image bounds.
    """

    OVERLAY_FILL = QColor(255, 0, 0, 128)

    region_selected = Signal(int, int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self._regions = []
        self._drag_origin = None
        self._drag_current = None

    def set_image(self, pixmap):
        self._pixmap = pixmap
        self.setPixmap(pixmap)
        self._regions = []
        self._drag_origin = None
        self._drag_current = None
        self.setFixedSize(pixmap.size())
        self.update()

    def set_regions(self, regions):
        self._regions = list(regions)
        self.update()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton and self._pixmap:
            pos = ev.position().toPoint()
            self._drag_origin = clamp_point(pos.x(), pos.y(),
                                            self._pixmap.width(),
                                            self._pixmap.height())
            self._drag_current = self._drag_origin
            self.update()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._drag_origin is not None and self._pixmap:
            pos = ev.position().toPoint()
            self._drag_current = clamp_point(pos.x(), pos.y(),
                                             self._pixmap.width(),
                                             self._pixmap.height())
            self.update()
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if (ev.button() == Qt.MouseButton.LeftButton
                and self._drag_origin is not None and self._pixmap):
            pos = ev.position().toPoint()
            cur = clamp_point(pos.x(), pos.y(), self._pixmap.width(),
                              self._pixmap.height())
            rect = normalize_rect(self._drag_origin[0], self._drag_origin[1],
                                  cur[0], cur[1])
            self._drag_origin = None
            self._drag_current = None
            self.update()
            if rect["w"] > 0 and rect["h"] > 0:
                self.region_selected.emit(rect["x"], rect["y"],
                                          rect["w"], rect["h"])
        super().mouseReleaseEvent(ev)

    def paintEvent(self, ev):
        super().paintEvent(ev)
        if not self._pixmap:
            return
        p = QPainter(self)
        for r in self._regions:
            p.fillRect(r["x"], r["y"], r["w"], r["h"], self.OVERLAY_FILL)
        if self._drag_origin is not None and self._drag_current is not None:
            rect = normalize_rect(self._drag_origin[0], self._drag_origin[1],
                                  self._drag_current[0],
                                  self._drag_current[1])
            if rect["w"] > 0 and rect["h"] > 0:
                p.fillRect(rect["x"], rect["y"], rect["w"], rect["h"],
                           self.OVERLAY_FILL)
        p.end()

class ImageRegionEditorDialog(QDialog):
    """Drag regions on the source PNG, list them, and export a config.

    Region addition validates through the tray core helpers (engine
    grammar via validate_region_spec, bounds via validate_rect), so
    invalid regions are rejected before any engine run. The preview is
    a synchronous real engine run into a temp output (no hand-drawn
    imitation) and reports the receipt verdict honestly: pixel
    integrity is the measured value; byte integrity is not applicable
    to PNG re-encoding.
    """

    def __init__(self, image_path, lang, parent=None):
        super().__init__(parent)
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self._input_path = Path(image_path)
        from PIL import Image as PILImage

        with PILImage.open(self._input_path) as im:
            self._img_w, self._img_h = im.size
        self._specs = []
        self._rects = []
        self._preview_result = None
        self._saved_config_path = None

        self.setWindowTitle(self._("image_editor_title"))

        self.canvas = ImageCanvas()
        self.canvas.set_image(QPixmap(str(self._input_path)))
        self.canvas.region_selected.connect(self._on_region_selected)
        scroll = QScrollArea()
        scroll.setWidget(self.canvas)
        scroll.setMaximumHeight(480)
        self.canvas_scroll = scroll

        import sieve_redact

        self.mode_combo = QComboBox()
        for mode in sieve_redact.REGION_MODES:
            self.mode_combo.addItem(mode)
        self.mode_combo.currentTextChanged.connect(self._on_mode_changed)

        self.arg_edit = QLineEdit()
        self.arg_edit.setEnabled(False)

        self.spec_list = QListWidget()

        delete_btn = QPushButton(self._("image_delete_button"))
        icons.attach(delete_btn, "delete")
        delete_btn.clicked.connect(self.delete_selected_region)
        save_btn = QPushButton(self._("image_save_config_button"))
        icons.attach(save_btn, "save")
        save_btn.clicked.connect(self.save_config)
        preview_btn = QPushButton(self._("image_preview_button"))
        icons.attach(preview_btn, "preview")
        preview_btn.clicked.connect(self.run_preview)

        self.integrity_label = QLabel("")
        self.preview_label = QLabel()
        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidget(self.preview_label)
        self.preview_scroll.setMaximumHeight(240)

        form = QFormLayout()
        form.addRow(self._("image_mode_label"), self.mode_combo)
        form.addRow(self._("image_arg_label"), self.arg_edit)
        right = QVBoxLayout()
        right.addLayout(form)
        right.addWidget(self.spec_list)
        right.addWidget(delete_btn)
        right.addWidget(save_btn)
        right.addWidget(preview_btn)
        right.addWidget(self.integrity_label)
        right.addWidget(self.preview_scroll)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(self._("ok_button"))
        buttons.button(QDialogButtonBox.Cancel).setText(
            self._("cancel_button"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        cols = QHBoxLayout()
        cols.addWidget(scroll, stretch=3)
        cols.addLayout(right, stretch=2)
        outer = QVBoxLayout(self)
        outer.addLayout(cols)
        outer.addWidget(buttons)

        self.resize(960, 640)
        self.setSizeGripEnabled(True)

    def _on_mode_changed(self, mode):
        self.arg_edit.setEnabled(mode not in ("delete", "noise"))

    def _on_region_selected(self, x, y, w, h):
        mode = self.mode_combo.currentText()
        arg = self.arg_edit.text().strip()
        try:
            self.add_region(x, y, w, h, mode, arg or None)
        except ValueError as exc:
            QMessageBox.warning(self, self._("image_invalid_arg"), str(exc))

    def add_region(self, x, y, w, h, mode, arg=None):
        spec = make_region_spec(x, y, w, h, mode, arg)
        rect = validate_region_spec(spec)
        if not validate_rect(rect, self._img_w, self._img_h):
            raise ValueError("region outside the image bounds: %s" % spec)
        self._specs.append(spec)
        self._rects.append(rect)
        self._refresh()
        return spec

    def regions(self):
        return list(self._specs)

    def config_text(self):
        return build_region_config(self._specs)

    def delete_selected_region(self):
        row = self.spec_list.currentRow()
        if 0 <= row < len(self._specs):
            del self._specs[row]
            del self._rects[row]
            self._refresh()

    def save_config(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self._("image_save_config_button"), "",
            "Redact config (*.txt)")
        if not path:
            return
        Path(path).write_text(self.config_text(), encoding="utf-8")
        self._saved_config_path = Path(path)

    def run_preview(self):
        import tempfile

        import sieve_tray as core

        if not self._specs:
            self._preview_result = None
            self.preview_label.setPixmap(QPixmap())
            self.integrity_label.setText("")
            return
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / "regions.txt"
            cfg_path.write_text(self.config_text(), encoding="utf-8")
            out_path = Path(td) / "preview.png"
            result = core.sanitize_file(self._input_path, cfg_path,
                                        out_path)
            preview_pm = QPixmap(str(out_path)) if result["ok"] else None
        self._preview_result = result
        if result["ok"] and result["integrity_verified"] and preview_pm:
            self.preview_label.setPixmap(preview_pm)
            self.integrity_label.setText(
                self._("image_integrity_measured") + " / "
                + self._("image_byte_not_applicable"))
        else:
            self.preview_label.setPixmap(QPixmap())
            self.integrity_label.setText(
                self._("image_preview_failed", rc=result["rc"]))

    def preview_result(self):
        return self._preview_result

    def saved_config_path(self):
        return self._saved_config_path

    def _refresh(self):
        self.spec_list.clear()
        self.spec_list.addItems(self._specs)
        self.canvas.set_regions(self._rects)


def _dark_palette():
    """The 2.24.0 dark palette (the Fusion-style dark set the Qt docs
    recommend - the one color scheme every platform renders the same
    way)."""
    palette = QPalette()
    text = QColor(215, 221, 229)
    window = QColor(53, 53, 53)
    base = QColor(42, 46, 54)
    button = QColor(53, 58, 66)
    palette.setColor(QPalette.ColorRole.Window, window)
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, base)
    palette.setColor(QPalette.ColorRole.AlternateBase, button)
    palette.setColor(QPalette.ColorRole.ToolTipBase, base)
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.Button, button)
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 90, 90))
    palette.setColor(QPalette.ColorRole.Link, QColor(127, 179, 232))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(59, 90, 128))
    palette.setColor(QPalette.ColorRole.HighlightedText,
                     QColor(255, 255, 255))
    disabled = QColor(120, 128, 138)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.WindowText, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.Text, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.ButtonText, disabled)
    return palette


def apply_appearance(app, choice):
    """The 2.24.0 appearance of the whole application.  Light and dark
    ride the Fusion style with an explicit palette (the one style Qt
    colors identically everywhere, so the words stay honest); システム
    に合わせる puts the startup style and palette back.  Returns the
    word the caller reads ("light" / "dark" / "system" as handed in)."""
    if app is None:
        return choice or "system"
    if getattr(app, "_sieve_startup_style", None) is None:
        app._sieve_startup_style = app.style().objectName()
        app._sieve_startup_palette = QGuiApplication.palette()
    scheme = editor.effective_scheme(choice)
    if scheme == "dark":
        app.setStyle("Fusion")
        app.setPalette(_dark_palette())
    elif scheme == "light":
        app.setStyle("Fusion")
        app.setPalette(_light_palette())
    else:
        app.setStyle(app._sieve_startup_style)
        QGuiApplication.setPalette(app._sieve_startup_palette)
    return choice or "system"


def _light_palette():
    """The explicit light palette (the same roles the dark set names)."""
    palette = QPalette()
    text = QColor(26, 32, 41)
    window = QColor(245, 246, 248)
    base = QColor(255, 255, 255)
    palette.setColor(QPalette.ColorRole.Window, window)
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, base)
    palette.setColor(QPalette.ColorRole.AlternateBase,
                     QColor(240, 241, 243))
    palette.setColor(QPalette.ColorRole.ToolTipBase, base)
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.Button, window)
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Link, QColor(43, 90, 140))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(51, 68, 85))
    palette.setColor(QPalette.ColorRole.HighlightedText,
                     QColor(255, 255, 255))
    disabled = QColor(130, 137, 143)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.WindowText, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.Text, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled,
                     QPalette.ColorRole.ButtonText, disabled)
    return palette


class SettingsDialog(QDialog):
    """Default export folder, history retention, UI language, and the
    2.24.0 appearance (system / light / dark)."""

    def __init__(self, storage: Storage, lang: str, parent=None):
        super().__init__(parent)
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setWindowTitle(self._("settings_title"))

        self.export_dir_edit = QLineEdit(storage.get_setting("export_dir"))
        browse_btn = QPushButton(self._("settings_browse"))
        browse_btn.clicked.connect(self._browse_export_dir)
        export_row = QHBoxLayout()
        export_row.addWidget(self.export_dir_edit, stretch=1)
        export_row.addWidget(browse_btn)

        self.retention_spin = QSpinBox()
        self.retention_spin.setRange(0, 10000)
        self.retention_spin.setSpecialValueText(
            self._("settings_retention_unlimited"))
        try:
            current = int(storage.get_setting("history_retention"))
        except ValueError:
            current = 50
        self.retention_spin.setValue(current)

        self.language_combo = QComboBox()
        for code in SUPPORTED_LANGUAGES:
            self.language_combo.addItem(LANGUAGE_NAMES[code], userData=code)
        current_lang = normalize_language(storage.get_setting("language"))
        self.language_combo.setCurrentIndex(SUPPORTED_LANGUAGES.index(current_lang))

        # 2.24.0: the appearance (the tray's own three words; missing
        # reads as the system)
        self.appearance_combo = QComboBox()
        for word, label_key in (("system", "appearance_system"),
                                ("light", "appearance_light"),
                                ("dark", "appearance_dark")):
            self.appearance_combo.addItem(self._(label_key), userData=word)
        current_appearance = storage.get_setting("appearance") or "system"
        found = self.appearance_combo.findData(current_appearance)
        self.appearance_combo.setCurrentIndex(max(0, found))

        # v0.8.0: optional override path for the audit lane's modifier
        # vocab. Empty = use the bundled default
        # (sieve_tray.DEFAULT_MODIFIER_VOCAB_PATH).
        self.audit_vocab_edit = QLineEdit(
            storage.get_setting("audit_modifier_vocab_path"))
        audit_browse_btn = QPushButton(self._("settings_audit_vocab_browse"))
        audit_browse_btn.clicked.connect(self._browse_audit_vocab)
        audit_row = QHBoxLayout()
        audit_row.addWidget(self.audit_vocab_edit, stretch=1)
        audit_row.addWidget(audit_browse_btn)

        form = QFormLayout()
        form.addRow(self._("settings_export_dir"), export_row)
        form.addRow(self._("settings_retention"), self.retention_spin)
        form.addRow(
            f"{self._('settings_language')} {self._('settings_language_note')}",
            self.language_combo)
        form.addRow(self._("settings_appearance"), self.appearance_combo)
        form.addRow(self._("settings_audit_vocab"), audit_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(self._("ok_button"))
        buttons.button(QDialogButtonBox.Cancel).setText(self._("cancel_button"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _browse_export_dir(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("settings_browse_dialog_title"),
            self.export_dir_edit.text())
        if path:
            self.export_dir_edit.setText(path)

    def _browse_audit_vocab(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self._("settings_audit_vocab_dialog_title"),
            self.audit_vocab_edit.text(),
            "Text files (*.txt);;All files (*)")
        if path:
            self.audit_vocab_edit.setText(path)

    def selected_language(self) -> str:
        return self.language_combo.currentData()

    def selected_appearance(self) -> str:
        return self.appearance_combo.currentData() or "system"

    def save(self):
        self.storage.set_setting("export_dir", self.export_dir_edit.text())
        self.storage.set_setting(
            "history_retention", str(self.retention_spin.value()))
        self.storage.set_setting("language", self.selected_language())
        self.storage.set_setting("appearance", self.selected_appearance())
        # v0.8.0: persist the audit-vocab override path (empty = default).
        self.storage.set_setting(
            "audit_modifier_vocab_path", self.audit_vocab_edit.text().strip())
        self.storage.prune_history()


class DetailDialog(QDialog):
    """Shows why a document, code pair, or text pair was flagged: the
    H1-H7 (or H1-H4) states plus whatever evidence/scores/reason the
    engine recorded for them.

    This is deliberately just a reader (no interpretation added on
    top) - it surfaces exactly what the underlying Sieve engine
    observed, consistent with those engines' own "observation, not
    judgment" stance.

    v0.8.0: an optional `certainty` dict adds a separate "Certainty
    Markers" section for the quantifier audit lane, surfacing the
    modifier-vocab sha256, vocab count, and the per-sentence
    certainty markers (or "no markers" when the sentence had none).
    Pass None for non-audit dialogs and the section is omitted.
    """

    def __init__(self, title: str, h_states: dict, labels: dict, lang: str,
                 evidence: dict | None = None, scores: dict | None = None,
                 reason: str | None = None, certainty: dict | None = None,
                 parent=None):
        super().__init__(parent)
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setWindowTitle(title)
        self.resize(560, 560)

        layout = QVBoxLayout(self)

        axis_table = QTableWidget(len(labels), 2)
        axis_table.setHorizontalHeaderLabels(
            [self._("detail_axis_header"), self._("detail_result_header")])
        axis_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        axis_table.setEditTriggers(QTableWidget.NoEditTriggers)
        for row, key in enumerate(labels):
            axis_table.setItem(row, 0, QTableWidgetItem(f"{key}: {labels[key]}"))
            state = h_states.get(key, 0)
            result_item = QTableWidgetItem(
                self._("detail_detected") if state
                else self._("detail_not_detected"))
            if state:
                result_item.setBackground(FLAGGED_BG)
            axis_table.setItem(row, 1, result_item)
        layout.addWidget(axis_table)

        # 2.37.0: the office evidence rides its own kind table - one
        # row per kind, the engine's kind word with the language's own
        # explanation, the positions in the row order and the count.
        # The rows stay the engine's own words: a row carries the
        # engine's hash or state word and never the body text.
        office_items = office_rows((evidence or {}).get("office")) \
            if evidence else []
        if office_items:
            layout.addWidget(QLabel(self._("detail_office_section")))
            office_table = QTableWidget(len(office_items), 3)
            office_table.setHorizontalHeaderLabels([
                self._("office_kind_header"),
                self._("office_position_header"),
                self._("office_count_header"),
            ])
            # 2.39.0: the count column stays inside the dialog - the
            # count column keeps the content width, the position
            # column takes the rest and wraps, and the kind column
            # keeps the content width while the room allows it.  The
            # CI fix: on a scaled Windows session the font metrics are
            # wide, and the kind column's content width alone can pass
            # the dialog's edge - so the kind column yields then (it
            # wraps), and the count column stays inside.  The cap
            # rides the viewport's resize events, so it follows the
            # show, the dialog resize and the vertical scrollbar.
            office_table.setWordWrap(True)
            office_table.horizontalHeader().setSectionResizeMode(
                0, QHeaderView.Interactive)
            office_table.horizontalHeader().setSectionResizeMode(
                1, QHeaderView.Stretch)
            office_table.horizontalHeader().setSectionResizeMode(
                2, QHeaderView.ResizeToContents)
            office_table.setEditTriggers(QTableWidget.NoEditTriggers)
            office_table.setSelectionBehavior(QTableWidget.SelectRows)
            office_table.setMaximumHeight(160)
            for row, item in enumerate(office_items):
                office_table.setItem(row, 0, QTableWidgetItem(
                    office_kind_label(item["kind"], lang)))
                office_table.setItem(row, 1, QTableWidgetItem(
                    ", ".join(item["positions"])))
                office_table.setItem(row, 2, QTableWidgetItem(
                    str(item["count"])))
            layout.addWidget(office_table)
            self._office_table = office_table
            # the viewport is the one place every layout change (the
            # show, the dialog resize, the vertical scrollbar) reports
            office_table.viewport().installEventFilter(self)
            self._fit_office_kind_column()

        lines: list[str] = []
        if evidence:
            for key in labels:
                items = [x for x in evidence.get(key, []) if x and x != "none"]
                if items:
                    lines.append(f"[{key}] {labels[key]}")
                    for it in items:
                        # v1.2.0 (design doc §3.5-1): a Lens null observation
                        # ("Unsupported format: <suffix>") cannot distinguish a
                        # missing optional extractor from a truly unknown suffix,
                        # so the display wording is neutral (i18n, en/ja
                        # symmetric). The classification is unchanged.
                        lines.append(
                            f"  - {neutral_unobserved_text(it, lang)}")
        if reason:
            lines.append(self._("detail_reason_label"))
            lines.append(f"  {reason}")
        if scores:
            lines.append(self._("detail_scores_label"))
            for k, v in scores.items():
                lines.append(
                    f"  {k}: {v:.3f}" if isinstance(v, float) else f"  {k}: {v}")

        detail_view = QPlainTextEdit()
        detail_view.setReadOnly(True)
        detail_view.setPlainText(
            "\n".join(lines) if lines else self._("detail_no_extra_info"))
        layout.addWidget(QLabel(self._("detail_section_label")))
        layout.addWidget(detail_view)

        # v0.8.0: separate Certainty Markers section for audit-sentence
        # details. Omitted entirely when `certainty` is None (non-audit
        # dialogs). When present, shows the modifier-vocab provenance
        # (sha256 + count) and the per-sentence certainty markers (or
        # a "no markers" line when the sentence had none).
        if certainty is not None:
            layout.addWidget(QLabel(self._("detail_certainty_section")))
            cert_view = QPlainTextEdit()
            cert_view.setReadOnly(True)
            cert_lines: list[str] = []
            sha = certainty.get("modifier_vocab_sha256")
            count = int(certainty.get("modifier_vocab_count", 0))
            if sha:
                cert_lines.append(
                    self._("detail_certainty_vocab_label", sha=sha))
            cert_lines.append(self._("detail_certainty_count_label", n=count))
            flagged = certainty.get("certainty_flagged")
            if flagged is not None:
                cert_lines.append(
                    self._("detail_certainty_flagged_label", n=int(flagged)))
            markers = certainty.get("certainty_markers", [])
            if markers:
                cert_lines.append("")
                for m in markers:
                    cert_lines.append(f"  - {m}")
            else:
                cert_lines.append("")
                cert_lines.append(self._("detail_certainty_none"))
            cert_view.setPlainText("\n".join(cert_lines))
            layout.addWidget(cert_view)

        close_btn = QPushButton(self._("close_button"))
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    def _fit_office_kind_column(self):
        """The kind column's cap (2.39.0): the content width while the
        room allows, the leftover room once wide font metrics would
        push the count column past the dialog's edge - the kind text
        wraps instead, and the count column stays inside."""
        table = getattr(self, "_office_table", None)
        if table is None:
            return
        viewport = table.viewport().width()
        if viewport <= 0:
            return
        header = table.horizontalHeader()
        room = max(viewport - header.sectionSize(2)
                   - header.minimumSectionSize(), 40)
        width = min(table.sizeHintForColumn(0), room)
        if table.columnWidth(0) != width:
            table.setColumnWidth(0, width)

    def eventFilter(self, watched, event):
        table = getattr(self, "_office_table", None)
        if table is not None and watched is table.viewport() \
                and event.type() == QtCore.QEvent.Type.Resize:
            self._fit_office_kind_column()
        return super().eventFilter(watched, event)


class AboutDialog(QDialog):
    """Version, engine credits, and license - opened from Help > About."""

    ENGINE_LINKS = [
        ("Sieve Lens", "https://github.com/neguseatama/sieve-lens"),
        ("Sieve Scope", "https://github.com/neguseatama/sieve-scope"),
        ("Sieve Referee", "https://github.com/neguseatama/sieve-referee"),
        ("Sieve Order", "https://github.com/neguseatama/sieve-order"),
        ("Sieve Redact", "https://github.com/neguseatama/sieve-redact"),
        ("Sieve Crowd", "https://github.com/neguseatama/sieve-crowd"),
    ]

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setWindowTitle(self._("about_title"))
        self.setFixedWidth(360)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_path = resource_path("assets/icon.png")
        if icon_path.exists():
            icon_label.setPixmap(QIcon(str(icon_path)).pixmap(64, 64))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        title_label = QLabel(f"<b>Sieve Tray</b>")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        version_label = QLabel(self._("about_version", version=__version__))
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)

        tagline_label = QLabel(self._("about_tagline"))
        tagline_label.setAlignment(Qt.AlignCenter)
        tagline_label.setWordWrap(True)
        layout.addWidget(tagline_label)

        layout.addWidget(QLabel(self._("about_engines_label")))
        links_html = "<br>".join(
            f'<a href="{url}">{name}</a>' for name, url in self.ENGINE_LINKS)
        links_label = QLabel(links_html)
        links_label.setOpenExternalLinks(True)
        layout.addWidget(links_label)

        license_label = QLabel(self._("about_license"))
        license_label.setAlignment(Qt.AlignCenter)
        license_label.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(license_label)

        close_btn = QPushButton(self._("close_button"))
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)



class _GeoRect:
    """A plain rectangle (no Qt types) for the pure geometry function."""

    def __init__(self, x=0, y=0, width=0, height=0):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class WindowGeometry:
    """The pure decision result: the client origin and the size."""

    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


def compute_window_geometry(available_rects, saved=None, *,
                            max_size=(1100, 720),
                            min_size=(880, 560)):
    """The addendum §3.1 window geometry - a pure function (no Qt
    types): the initial window is 80% of the primary screen's
    available geometry, capped at max_size, raised to min_size, and a
    screen smaller than the minimum gets the screen size (fit-exactly);
    the position is centered with odd remainders to the left/top.

    A saved geometry is restored only when it is valid: it overlaps at
    least 50% of the window area with some screen's available geometry
    AND both sides are at least half the minimum (a WM that returns a
    slightly different frame must not defeat the restore, but a clearly
    broken value - below half the minimum or off every screen - falls
    back to the initial decision).
    """
    rects = []
    for r in available_rects or []:
        def _val(obj, name):
            v = getattr(obj, name, 0)
            if callable(v):
                try:
                    v = v()
                except Exception:
                    v = 0
            return v or 0
        rects.append(_GeoRect(_val(r, "x"), _val(r, "y"),
                              _val(r, "width"), _val(r, "height")))
    if not rects or rects[0].width <= 0 or rects[0].height <= 0:
        primary = _GeoRect(0, 0, 1280, 800)
        rects = [primary]
    primary = rects[0]

    def _initial():
        w = min(int(primary.width * 8 // 10), max_size[0])
        h = min(int(primary.height * 8 // 10), max_size[1])
        if primary.width < min_size[0] or primary.height < min_size[1]:
            w = primary.width
            h = primary.height
        else:
            w = max(w, min_size[0])
            h = max(h, min_size[1])
        x = primary.x + (primary.width - w) // 2
        y = primary.y + (primary.height - h) // 2
        return WindowGeometry(x, y, w, h)

    if saved is None:
        return _initial()
    try:
        sw = int(saved["width"])
        sh = int(saved["height"])
        sx = int(saved.get("x", 0))
        sy = int(saved.get("y", 0))
    except (TypeError, ValueError, KeyError):
        return _initial()
    if sw <= 0 or sh <= 0:
        return _initial()
    # validity: overlap >= 50% of the window area with some screen, and
    # both sides at least half the minimum
    if sw < min_size[0] // 2 or sh < min_size[1] // 2:
        return _initial()
    area = sw * sh
    window = _GeoRect(sx, sy, sw, sh)
    ok = False
    for r in rects:
        ox = max(0, min(window.x + window.width, r.x + r.width)
                 - max(window.x, r.x))
        oy = max(0, min(window.y + window.height, r.y + r.height)
                 - max(window.y, r.y))
        if ox * oy * 2 >= area:
            ok = True
            break
    if not ok:
        return _initial()
    return WindowGeometry(sx, sy, sw, sh)


class GatePage(QScrollArea):
    """The v2.0.0 Gate tab (request §3.6): pick an input folder and an
    output folder, run the Gate, open the report / the handoff folder,
    verify a receipt, run the self-check.  The texts describe the
    actual behavior (sequential per-occurrence labels)."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        # v2.1.0 (addendum §3.1 ruling ③b): the page itself is a scroll
        # area so the layout's minimum height drops (the M1 tests keep
        # their direct attribute access on the page object).
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        # addendum 2 §1.2: the page gets narrower by the sidebar's width,
        # so the layout must be able to shrink the scroll area and let
        # the content overflow into scrollbars instead
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("gate_input_label")), 0, 0)
        self.gate_input_edit = QLineEdit()
        self.gate_input_edit.setReadOnly(True)
        # v2.1.0 (addendum §3.3): the tooltips say what happens and
        # where it goes; the four must-have points ride verbatim.
        self.gate_input_edit.setToolTip(self._("gate_input_tooltip"))
        gate_browse = QPushButton(self._("browse_folder"))
        icons.attach(gate_browse, "open")
        gate_browse.clicked.connect(self.choose_input)
        grid.addWidget(self.gate_input_edit, 0, 1)
        grid.addWidget(gate_browse, 0, 2)
        grid.addWidget(QLabel(self._("gate_output_label")), 1, 0)
        self.gate_output_edit = QLineEdit()
        self.gate_output_edit.setReadOnly(True)
        self.gate_output_edit.setToolTip(self._("gate_output_tooltip"))
        gate_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(gate_browse_out, "open")
        gate_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.gate_output_edit, 1, 1)
        grid.addWidget(gate_browse_out, 1, 2)
        layout.addLayout(grid)

        self.redact_label = QLabel(self._("gate_redact_label"))
        self.redact_label.setWordWrap(True)
        layout.addWidget(self.redact_label)
        self.gate_no_redact_cb = QCheckBox(self._("gate_no_redact"))
        self.gate_no_redact_cb.setToolTip(self._("gate_no_redact_tooltip"))
        self.gate_no_paths_cb = QCheckBox(self._("gate_no_paths"))
        self.gate_no_paths_cb.setToolTip(self._("gate_no_paths_tooltip"))
        self.gate_no_input_hashes_cb = QCheckBox(
            self._("gate_no_input_hashes"))
        self.gate_no_input_hashes_cb.setToolTip(
            self._("gate_no_input_hashes_tooltip"))
        self.gate_same_value_cb = QCheckBox(self._("gate_same_value"))
        self.gate_same_value_cb.setObjectName("gate_same_value")
        self.gate_same_value_cb.setToolTip(
            self._("gate_same_value_tooltip"))
        for cb in (self.gate_no_redact_cb, self.gate_no_paths_cb,
                   self.gate_no_input_hashes_cb, self.gate_same_value_cb):
            layout.addWidget(cb)

        row = QGridLayout()
        self.gate_run_button = QPushButton(self._("gate_run_button"))
        icons.attach(self.gate_run_button, "run")
        self.gate_run_button.setToolTip(self._("gate_run_tooltip"))
        self.gate_run_button.clicked.connect(self.run_gate)
        self.gate_open_report_button = QPushButton(
            self._("gate_open_report_button"))
        self.gate_open_report_button.setToolTip(self._("gate_report_tooltip"))
        self.gate_open_report_button.clicked.connect(self.open_report)
        self.gate_open_handoff_button = QPushButton(
            self._("gate_open_handoff_button"))
        self.gate_open_handoff_button.setToolTip(
            self._("gate_receipt_tooltip"))
        self.gate_open_handoff_button.clicked.connect(self.open_handoff)
        self.gate_verify_button = QPushButton(
            self._("gate_verify_button"))
        self.gate_verify_button.setToolTip(self._("gate_verify_tooltip"))
        self.gate_verify_button.clicked.connect(self.verify_receipt)
        self.gate_selfcheck_button = QPushButton(
            self._("gate_selfcheck_button"))
        self.gate_selfcheck_button.setToolTip(
            self._("gate_selfcheck_tooltip"))
        self.gate_selfcheck_button.clicked.connect(self.run_self_check)
        # v2.1.0 (addendum 2 §1.2): the page is narrower by the
        # sidebar's width, so the five buttons wrap into a 2x3 grid -
        # the button row must not overflow horizontally at the minimum
        # size (measured 2026-11-10: the one-row layout overflowed the
        # 682px page viewport by 38px)
        row.addWidget(self.gate_run_button, 0, 0)
        row.addWidget(self.gate_open_report_button, 0, 1)
        row.addWidget(self.gate_open_handoff_button, 0, 2)
        row.addWidget(self.gate_verify_button, 1, 0)
        row.addWidget(self.gate_selfcheck_button, 1, 1)
        layout.addLayout(row)

        # v2.1.1 (GU-T06): the empty state carries the §3.4 placeholder,
        # the same shape as the Cohort page (the 2026-11-11 acceptance
        # found the Gate side missing it); the run results keep flowing
        # to the log below
        self.summary_label = QLabel(self._("gate_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        # the §3.4 placeholder colour rides the palette's own
        # placeholder role, so it stays readable under an OS dark
        # palette too (the same rule as the Cohort page's)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.gate_log = QPlainTextEdit()
        self.gate_log.setReadOnly(True)
        layout.addWidget(self.gate_log, stretch=1)
        self._gate_out = None
        self.setWidget(content)

    def choose_input(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self,
                                             self._("gate_input_label"))
        if d:
            self.gate_input_edit.setText(d)

    def choose_output(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self,
                                             self._("gate_output_label"))
        if d:
            self.gate_output_edit.setText(d)

    def run_gate(self):
        from sieve_tray import run_gate
        inp = self.gate_input_edit.text()
        out = self.gate_output_edit.text()
        if not inp or not out:
            return
        try:
            gate_kwargs = dict(
                progress=lambda m: self.gate_log.appendPlainText(m),
                no_redact=self.gate_no_redact_cb.isChecked(),
                include_paths=not self.gate_no_paths_cb.isChecked(),
                include_input_hashes=(not
                                      self.gate_no_input_hashes_cb
                                      .isChecked()))
            if self.gate_same_value_cb.isChecked():
                gate_kwargs["redact_mode"] = "same-value"
            receipt = run_gate(Path(inp), Path(out), **gate_kwargs)
            self.gate_log.appendPlainText(self._(
                "gate_done", items=receipt["summary"]["items"],
                produced=receipt["summary"]["produced"],
                not_produced=receipt["summary"]["not_produced"]))
            # the receipt is named on the screen (addendum §3.2: 受領書
            # is the 書き出し記録)
            self.gate_log.appendPlainText(self._(
                "gate_receipt_label") + ": handoff/gate-receipt.json")
            self._gate_out = Path(out)
        except Exception as e:  # noqa: BLE001
            self.gate_log.appendPlainText(
                f"{type(e).__name__}: {e}")

    def open_report(self):
        if self._gate_out is None:
            return
        from sieve_tray import open_report_gate
        open_report_gate(self._gate_out / "local" / "gate-report.html")

    def open_handoff(self):
        if self._gate_out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._gate_out / "handoff")))

    def verify_receipt(self):
        from sieve_tray import verify_gate
        if self._gate_out is None:
            return
        try:
            result = verify_gate(
                self._gate_out / "handoff" / "gate-receipt.json",
                input_dir=(Path(self.gate_input_edit.text())
                           if self.gate_input_edit.text() else None))
            self.gate_log.appendPlainText(self._(
                "gate_verify_done", overall=result["overall"],
                scope=result["scope"]))
        except Exception as e:  # noqa: BLE001
            self.gate_log.appendPlainText(
                f"{type(e).__name__}: {e}")

    def run_self_check(self):
        from sieve_tray import gate_self_check
        result = gate_self_check()
        self.show_selfcheck_result(result)

    def show_selfcheck_result(self, result: dict) -> None:
        if "error" in result:
            self.gate_log.appendPlainText(self._(
                "gate_selfcheck_unavailable", detail=result["detail"]))
            return
        self.gate_log.appendPlainText(self._(
            "gate_selfcheck_done", matching=result["matching"],
            expected=result["expected"]))
        for d in result.get("differences", []):
            self.gate_log.appendPlainText(
                "  {file}: {field} expected={expected!r} "
                "actual={actual!r}".format(**d))


class CohortPage(QScrollArea):
    """The v2.1.0 Cohort tab (request §3.9): pick a submissions folder,
    an output folder and optional base documents, choose the
    exclusions, run the comparison outside the UI thread with a
    progress display, then open the report / the record folder, verify
    the comparison record, run the self-check.  The texts speak the
    operation (addendum §3.2) and every control carries a tooltip
    (§3.3); the empty result area shows the §3.4 placeholder until the
    first run replaces it."""

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.storage = storage
        # the same page shape as GatePage (§3.1 ruling ③b + addendum 2
        # §1.2): the page itself is a scroll area with the Ignored
        # policy so the layout's minimum height stays at/under 560 and
        # the sidebar's width can be reclaimed by the page.
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("cohort_input_label")), 0, 0)
        self.cohort_input_edit = QLineEdit()
        self.cohort_input_edit.setReadOnly(True)
        self.cohort_input_edit.setPlaceholderText(
            self._("cohort_input_placeholder"))
        self.cohort_input_edit.setToolTip(self._("cohort_input_tooltip"))
        cohort_browse = QPushButton(self._("browse_folder"))
        icons.attach(cohort_browse, "open")
        cohort_browse.clicked.connect(self.choose_input)
        grid.addWidget(self.cohort_input_edit, 0, 1)
        grid.addWidget(cohort_browse, 0, 2)
        grid.addWidget(QLabel(self._("cohort_output_label")), 1, 0)
        self.cohort_output_edit = QLineEdit()
        self.cohort_output_edit.setReadOnly(True)
        self.cohort_output_edit.setToolTip(self._("cohort_output_tooltip"))
        cohort_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(cohort_browse_out, "open")
        cohort_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.cohort_output_edit, 1, 1)
        grid.addWidget(cohort_browse_out, 1, 2)
        grid.addWidget(QLabel(self._("cohort_base_label")), 2, 0)
        self.cohort_base_edit = QLineEdit()
        self.cohort_base_edit.setReadOnly(True)
        self.cohort_base_edit.setToolTip(self._("cohort_base_tooltip"))
        # v2.1.1 (GU-T18): this picks files (the multi-file picker),
        # not a folder - the wording says files, and the picker lives
        # on the page so the acceptance can reach it
        self.cohort_browse_base = QPushButton(self._("cohort_base_pick"))
        icons.attach(self.cohort_browse_base, "open")
        self.cohort_browse_base.clicked.connect(self.choose_base)
        grid.addWidget(self.cohort_base_edit, 2, 1)
        grid.addWidget(self.cohort_browse_base, 2, 2)
        layout.addLayout(grid)

        self.cohort_quotes_cb = QCheckBox(self._("cohort_quotes_cb"))
        self.cohort_quotes_cb.setToolTip(self._("cohort_quotes_tooltip"))
        self.cohort_bib_cb = QCheckBox(self._("cohort_bib_cb"))
        self.cohort_bib_cb.setToolTip(self._("cohort_bib_tooltip"))
        layout.addWidget(self.cohort_quotes_cb)
        layout.addWidget(self.cohort_bib_cb)

        row = QGridLayout()
        self.cohort_run_button = QPushButton(self._("cohort_run_button"))
        icons.attach(self.cohort_run_button, "run")
        self.cohort_run_button.setToolTip(self._("cohort_run_tooltip"))
        self.cohort_run_button.clicked.connect(self.run_cohort)
        self.cohort_open_report_button = QPushButton(
            self._("cohort_open_report_button"))
        self.cohort_open_report_button.setToolTip(
            self._("cohort_report_tooltip"))
        self.cohort_open_report_button.clicked.connect(self.open_report)
        self.cohort_open_local_button = QPushButton(
            self._("cohort_open_local_button"))
        self.cohort_open_local_button.setToolTip(
            self._("cohort_local_tooltip"))
        self.cohort_open_local_button.clicked.connect(self.open_local)
        self.cohort_verify_button = QPushButton(
            self._("cohort_verify_button"))
        self.cohort_verify_button.setToolTip(self._("cohort_verify_tooltip"))
        self.cohort_verify_button.clicked.connect(self.verify_record)
        self.cohort_selfcheck_button = QPushButton(
            self._("cohort_selfcheck_button"))
        self.cohort_selfcheck_button.setToolTip(
            self._("cohort_selfcheck_tooltip"))
        self.cohort_selfcheck_button.clicked.connect(self.run_self_check)
        # the same 2x3 wrap as the Gate page (addendum 2 §1.2: no
        # horizontal overflow at the minimum size)
        row.addWidget(self.cohort_run_button, 0, 0)
        row.addWidget(self.cohort_open_report_button, 0, 1)
        row.addWidget(self.cohort_open_local_button, 0, 2)
        row.addWidget(self.cohort_verify_button, 1, 0)
        row.addWidget(self.cohort_selfcheck_button, 1, 1)
        layout.addLayout(row)

        # the progress display (the §3.9 ruling): a busy bar plus the
        # live messages - the engine reports the item count up front
        # and the phases as they happen, and no percentage is invented
        self.cohort_progress = QProgressBar()
        self.cohort_progress.setRange(0, 0)  # busy: the engine gives no %
        self.cohort_progress.setVisible(False)
        layout.addWidget(self.cohort_progress)

        self.summary_label = QLabel(self._("cohort_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        # the §3.4 placeholder colour rides the palette's own
        # placeholder role, so it stays readable under an OS dark
        # palette too (the same rule as the sidebar's fixed colours)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.cohort_log = QPlainTextEdit()
        self.cohort_log.setReadOnly(True)
        layout.addWidget(self.cohort_log, stretch=1)

        self._cohort_out = None
        self._cohort_base_paths = []
        self._cohort_thread: QThread | None = None
        self._cohort_worker: CohortWorker | None = None
        self.setWidget(content)

    # -- folder pickers ------------------------------------------------

    def choose_input(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("cohort_input_label"))
        if d:
            self.cohort_input_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("cohort_output_label"))
        if d:
            self.cohort_output_edit.setText(d)

    def choose_base(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, self._("cohort_base_label"))
        if files:
            self._cohort_base_paths = files
            self.cohort_base_edit.setText(", ".join(
                str(Path(f).name) for f in files))

    # -- the run (outside the UI thread, §3.9 ruling) -------------------

    def run_cohort(self):
        inp = self.cohort_input_edit.text()
        out = self.cohort_output_edit.text()
        if not inp or not out:
            return
        if self._cohort_thread is not None and \
                self._cohort_thread.isRunning():
            return
        self._cohort_set_running(True)
        self._cohort_thread = QThread(self)
        self._cohort_worker = CohortWorker(
            Path(inp), Path(out),
            base_paths=self._cohort_base_paths,
            exclude_quotes=self.cohort_quotes_cb.isChecked(),
            exclude_bibliography=self.cohort_bib_cb.isChecked(),
            include_paths=False, include_input_hashes=True,
            storage_path=(self.storage.db_path
                          if self.storage is not None else None),
            lang=self.lang)
        self._cohort_worker.moveToThread(self._cohort_thread)
        self._cohort_thread.started.connect(self._cohort_worker.run)
        self._cohort_worker.progress.connect(
            self.cohort_log.appendPlainText)
        self._cohort_worker.finished.connect(
            self._on_cohort_finished)
        self._cohort_worker.failed.connect(self._on_cohort_failed)
        self._cohort_worker.finished.connect(self._cohort_thread.quit)
        self._cohort_worker.failed.connect(self._cohort_thread.quit)
        self._cohort_thread.finished.connect(self._cohort_thread.deleteLater)
        self._cohort_thread.start()

    def _cohort_set_running(self, running: bool):
        self.cohort_run_button.setEnabled(not running)
        self.cohort_progress.setVisible(running)

    def _on_cohort_finished(self, receipt: dict):
        self._cohort_set_running(False)
        s = receipt.get("summary") or {}
        self.cohort_log.appendPlainText(self._(
            "cohort_record_label") + ": handoff/cohort-receipt.json")
        self.cohort_log.appendPlainText(self._(
            "cohort_done", items=s.get("items", 0),
            compared=s.get("compared", 0),
            not_compared=s.get("not_compared", 0),
            flagged=s.get("flagged", 0)))
        self.summary_label.setText(self._(
            "cohort_done", items=s.get("items", 0),
            compared=s.get("compared", 0),
            not_compared=s.get("not_compared", 0),
            flagged=s.get("flagged", 0)))
        self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
        self._cohort_out = Path(self.cohort_output_edit.text())

    def _on_cohort_failed(self, message: str):
        self._cohort_set_running(False)
        self.cohort_log.appendPlainText(message)

    def shutdown_thread(self):
        """closeEvent help: wind the background comparison down before
        the window tears the thread reference apart (the same pattern
        as the scan / sanitize / crowd threads)."""
        if self._cohort_thread is not None and \
                self._cohort_thread.isRunning():
            self._cohort_thread.quit()
            self._cohort_thread.wait(5000)

    # -- the results ---------------------------------------------------

    def open_report(self):
        if self._cohort_out is None:
            return
        from sieve_tray import open_report_gate
        open_report_gate(self._cohort_out / "local" / "cohort-report.html")

    def open_local(self):
        if self._cohort_out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._cohort_out / "local")))

    def verify_record(self):
        from sieve_tray import verify_gate
        if self._cohort_out is None:
            return
        try:
            result = verify_gate(
                self._cohort_out / "handoff" / "cohort-receipt.json",
                input_dir=(Path(self.cohort_input_edit.text())
                           if self.cohort_input_edit.text() else None),
                base_paths=self._cohort_base_paths or None)
            self.cohort_log.appendPlainText(self._(
                "cohort_verify_done", overall=result["overall"],
                scope=result["scope"]))
        except Exception as e:  # noqa: BLE001
            self.cohort_log.appendPlainText(
                f"{type(e).__name__}: {e}")

    def run_self_check(self):
        from sieve_tray import cohort_self_check
        result = cohort_self_check()
        self.show_selfcheck_result(result)

    def show_selfcheck_result(self, result: dict) -> None:
        if "error" in result:
            self.cohort_log.appendPlainText(self._(
                "cohort_selfcheck_unavailable", detail=result["detail"]))
            return
        self.cohort_log.appendPlainText(self._(
            "cohort_selfcheck_done", matching=result["matching"],
            expected=result["expected"]))
        for d in result.get("differences", []):
            self.cohort_log.appendPlainText(
                "  {file}: {field} expected={expected!r} "
                "actual={actual!r}".format(**d))


class CleanPage(QScrollArea):
    """The Canon 2.3 metadata clean page (request §3.7): pick the
    folder (or file), pick the output folder, run the clean.  The
    originals are never written; the report alone carries the removed
    values.  The texts describe the actual behavior.

    2.4.0 (the PDF request §3.3): the input accepts PDFs too, and the
    page carries all four entry paths the request lists - the folder
    walk, the file selection (the dialog filter derives from the clean
    extensions), the drop of files and folders, and the CLI.  The drop
    fills the input field only; nothing runs without the button."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("clean_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("clean_input_label")), 0, 0)
        self.clean_input_edit = QLineEdit()
        self.clean_input_edit.setReadOnly(True)
        self.clean_input_edit.setToolTip(self._("clean_input_tooltip"))
        clean_browse = QPushButton(self._("browse_folder"))
        icons.attach(clean_browse, "open")
        clean_browse.setToolTip(self._("clean_input_tooltip"))
        clean_browse.clicked.connect(self.choose_input)
        clean_browse_file = QPushButton(self._("browse_file"))
        icons.attach(clean_browse_file, "open")
        clean_browse_file.setToolTip(self._("clean_input_tooltip"))
        clean_browse_file.clicked.connect(self.choose_input_file)
        grid.addWidget(self.clean_input_edit, 0, 1)
        grid.addWidget(clean_browse, 0, 2)
        grid.addWidget(clean_browse_file, 0, 3)
        grid.addWidget(QLabel(self._("clean_output_label")), 1, 0)
        self.clean_output_edit = QLineEdit()
        self.clean_output_edit.setReadOnly(True)
        self.clean_output_edit.setToolTip(self._("clean_output_tooltip"))
        clean_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(clean_browse_out, "open")
        clean_browse_out.setToolTip(self._("clean_output_tooltip"))
        clean_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.clean_output_edit, 1, 1)
        grid.addWidget(clean_browse_out, 1, 2)
        self.clean_nopaths_check = QCheckBox(self._("clean_nopaths"))
        self.clean_nopaths_check.setToolTip(self._("clean_nopaths_tooltip"))
        grid.addWidget(self.clean_nopaths_check, 2, 1)
        layout.addLayout(grid)

        row = QHBoxLayout()
        self.clean_run_button = QPushButton(self._("clean_run_button"))
        icons.attach(self.clean_run_button, "run")
        self.clean_run_button.setToolTip(self._("clean_run_tooltip"))
        self.clean_run_button.clicked.connect(self.run_clean)
        self.clean_open_local_button = QPushButton(
            self._("clean_open_local_button"))
        self.clean_open_local_button.setToolTip(
            self._("clean_open_local_tooltip"))
        self.clean_open_local_button.clicked.connect(self.open_local)
        row.addWidget(self.clean_run_button)
        row.addWidget(self.clean_open_local_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(self._("clean_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.clean_log = QPlainTextEdit()
        self.clean_log.setReadOnly(True)
        self.clean_log.setToolTip(self._("clean_log_tooltip"))
        layout.addWidget(self.clean_log, stretch=1)
        self._out = None
        self.setWidget(content)
        # the drop entry (2.4.0 request §3.3): files and folders land
        # in the input field, the run itself stays behind the button
        self.setAcceptDrops(True)
        content.setAcceptDrops(True)

    @staticmethod
    def _clean_file_filter() -> str:
        """The dialog filter derived from the clean extensions (the
        closed set lives in sieve_canon; PDF joined in 2.4.0)."""
        from sieve_canon import CN_CLEAN_EXTS
        known = sorted(set(CN_CLEAN_EXTS))
        pattern = " ".join("*%s" % ext for ext in known)
        return "Metadata files (%s);;All files (*)" % pattern

    def choose_input(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("clean_input_label"))
        if d:
            self.clean_input_edit.setText(d)

    def choose_input_file(self):
        f, _filter = QFileDialog.getOpenFileName(
            self, self._("clean_input_label"), "",
            self._clean_file_filter())
        if f:
            self.clean_input_edit.setText(f)

    def dragEnterEvent(self, event):  # noqa: N802 - Qt naming
        for url in event.mimeData().urls():
            if url.isLocalFile():
                event.acceptProposedAction()
                return

    def dropEvent(self, event):  # noqa: N802 - Qt naming
        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue
            path = Path(url.toLocalFile())
            self.clean_input_edit.setText(str(path))
            break
        event.acceptProposedAction()

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("clean_output_label"))
        if d:
            self.clean_output_edit.setText(d)

    def run_clean(self):
        from sieve_canon import run_clean
        inp = self.clean_input_edit.text()
        out = self.clean_output_edit.text()
        if not inp or not out:
            return
        try:
            receipt = run_clean(
                Path(inp), Path(out),
                no_paths=self.clean_nopaths_check.isChecked(),
                progress=lambda m: self.clean_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            self.summary_label.setText(self._(
                "clean_done", cleaned=s.get("cleaned", 0),
                refused=s.get("refused", 0),
                not_applicable=s.get("not_applicable", 0)))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
            self._out = Path(out)
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.clean_log.appendPlainText(f"{type(e).__name__}: {e}")

    def open_local(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "local")))


class NormalizePage(QScrollArea):
    """The Canon 2.3 normalization page (request §3.7): pick the input
    and the output, optionally name the character code, and turn the
    files into UTF-8 with even line endings.  The code is never
    guessed - the refused files speak with the record's closed words."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("normalize_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("normalize_input_label")), 0, 0)
        self.normalize_input_edit = QLineEdit()
        self.normalize_input_edit.setReadOnly(True)
        self.normalize_input_edit.setToolTip(
            self._("normalize_input_tooltip"))
        norm_browse = QPushButton(self._("browse_folder"))
        icons.attach(norm_browse, "open")
        norm_browse.setToolTip(self._("normalize_input_tooltip"))
        norm_browse.clicked.connect(self.choose_input)
        grid.addWidget(self.normalize_input_edit, 0, 1)
        grid.addWidget(norm_browse, 0, 2)
        grid.addWidget(QLabel(self._("normalize_output_label")), 1, 0)
        self.normalize_output_edit = QLineEdit()
        self.normalize_output_edit.setReadOnly(True)
        self.normalize_output_edit.setToolTip(
            self._("normalize_output_tooltip"))
        norm_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(norm_browse_out, "open")
        norm_browse_out.setToolTip(self._("normalize_output_tooltip"))
        norm_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.normalize_output_edit, 1, 1)
        grid.addWidget(norm_browse_out, 1, 2)
        grid.addWidget(QLabel(self._("normalize_encoding_label")), 2, 0)
        self.normalize_encoding_edit = QLineEdit()
        self.normalize_encoding_edit.setPlaceholderText(
            self._("normalize_encoding_placeholder"))
        self.normalize_encoding_edit.setToolTip(
            self._("normalize_encoding_tooltip"))
        grid.addWidget(self.normalize_encoding_edit, 2, 1, 1, 2)
        grid.addWidget(QLabel(self._("normalize_newline_label")), 3, 0)
        self.normalize_newline_combo = QComboBox()
        self.normalize_newline_combo.addItem("LF", "lf")
        self.normalize_newline_combo.addItem("CRLF", "crlf")
        self.normalize_newline_combo.setToolTip(
            self._("normalize_newline_tooltip"))
        grid.addWidget(self.normalize_newline_combo, 3, 1, 1, 2)
        self.normalize_nfc_check = QCheckBox(self._("normalize_nfc"))
        self.normalize_nfc_check.setToolTip(
            self._("normalize_nfc_tooltip"))
        grid.addWidget(self.normalize_nfc_check, 4, 1)
        self.normalize_check_check = QCheckBox(self._("normalize_check"))
        self.normalize_check_check.setToolTip(
            self._("normalize_check_tooltip"))
        grid.addWidget(self.normalize_check_check, 5, 1)
        layout.addLayout(grid)

        row = QHBoxLayout()
        self.normalize_run_button = QPushButton(
            self._("normalize_run_button"))
        self.normalize_run_button.setToolTip(
            self._("normalize_run_tooltip"))
        self.normalize_run_button.clicked.connect(self.run_normalize)
        self.normalize_open_output_button = QPushButton(
            self._("normalize_open_output_button"))
        self.normalize_open_output_button.setToolTip(
            self._("normalize_open_output_tooltip"))
        self.normalize_open_output_button.clicked.connect(self.open_out)
        row.addWidget(self.normalize_run_button)
        row.addWidget(self.normalize_open_output_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(
            self._("normalize_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.normalize_log = QPlainTextEdit()
        self.normalize_log.setReadOnly(True)
        self.normalize_log.setToolTip(self._("normalize_log_tooltip"))
        layout.addWidget(self.normalize_log, stretch=1)
        self._out = None
        self.setWidget(content)

    def choose_input(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("normalize_input_label"))
        if d:
            self.normalize_input_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("normalize_output_label"))
        if d:
            self.normalize_output_edit.setText(d)

    def run_normalize(self):
        from sieve_canon import run_normalize
        inp = self.normalize_input_edit.text()
        out = self.normalize_output_edit.text()
        if not inp or not out:
            return
        try:
            receipt = run_normalize(
                Path(inp), Path(out),
                from_encoding=(self.normalize_encoding_edit.text().strip()
                               or None),
                newline=self.normalize_newline_combo.currentData(),
                nfc=self.normalize_nfc_check.isChecked(),
                check=self.normalize_check_check.isChecked(),
                progress=lambda m: self.normalize_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            for it in receipt.get("items", []):
                if it.get("status") == "refused":
                    self.normalize_log.appendPlainText(
                        "Refused: %s (%s)" % (it.get("path"),
                                              it.get("reason")))
            self.summary_label.setText(self._(
                "normalize_done", produced=s.get("produced", 0),
                refused=s.get("refused", 0),
                observed=s.get("observed", 0)))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
            self._out = Path(out)
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.normalize_log.appendPlainText(f"{type(e).__name__}: {e}")

    def open_out(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "handoff")))


class TableDiffPage(QScrollArea):
    """The Canon 2.3 table comparison page (request §3.7): pick the
    two CSV files and the key columns; the row detail stays in the
    report, the record carries the counts only."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("table_diff_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("table_diff_a_label")), 0, 0)
        self.table_diff_a_edit = QLineEdit()
        self.table_diff_a_edit.setReadOnly(True)
        self.table_diff_a_edit.setToolTip(self._("table_diff_a_tooltip"))
        td_a = QPushButton(self._("browse_folder"))
        icons.attach(td_a, "open")
        td_a.setToolTip(self._("table_diff_a_tooltip"))
        td_a.clicked.connect(self.choose_a)
        grid.addWidget(self.table_diff_a_edit, 0, 1)
        grid.addWidget(td_a, 0, 2)
        grid.addWidget(QLabel(self._("table_diff_b_label")), 1, 0)
        self.table_diff_b_edit = QLineEdit()
        self.table_diff_b_edit.setReadOnly(True)
        self.table_diff_b_edit.setToolTip(self._("table_diff_b_tooltip"))
        td_b = QPushButton(self._("browse_folder"))
        icons.attach(td_b, "open")
        td_b.setToolTip(self._("table_diff_b_tooltip"))
        td_b.clicked.connect(self.choose_b)
        grid.addWidget(self.table_diff_b_edit, 1, 1)
        grid.addWidget(td_b, 1, 2)
        grid.addWidget(QLabel(self._("table_diff_key_label")), 2, 0)
        self.table_diff_key_edit = QLineEdit()
        self.table_diff_key_edit.setPlaceholderText(
            self._("table_diff_key_placeholder"))
        self.table_diff_key_edit.setToolTip(
            self._("table_diff_key_tooltip"))
        grid.addWidget(self.table_diff_key_edit, 2, 1, 1, 2)
        grid.addWidget(QLabel(self._("table_diff_output_label")), 3, 0)
        self.table_diff_output_edit = QLineEdit()
        self.table_diff_output_edit.setReadOnly(True)
        self.table_diff_output_edit.setToolTip(
            self._("table_diff_output_tooltip"))
        td_out = QPushButton(self._("browse_folder"))
        icons.attach(td_out, "open")
        td_out.setToolTip(self._("table_diff_output_tooltip"))
        td_out.clicked.connect(self.choose_output)
        grid.addWidget(self.table_diff_output_edit, 3, 1)
        grid.addWidget(td_out, 3, 2)
        layout.addLayout(grid)

        row = QHBoxLayout()
        self.table_diff_run_button = QPushButton(
            self._("table_diff_run_button"))
        self.table_diff_run_button.setToolTip(
            self._("table_diff_run_tooltip"))
        self.table_diff_run_button.clicked.connect(self.run_diff)
        self.table_diff_open_local_button = QPushButton(
            self._("table_diff_open_local_button"))
        self.table_diff_open_local_button.setToolTip(
            self._("table_diff_open_local_tooltip"))
        self.table_diff_open_local_button.clicked.connect(self.open_local)
        row.addWidget(self.table_diff_run_button)
        row.addWidget(self.table_diff_open_local_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(
            self._("table_diff_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.table_diff_log = QPlainTextEdit()
        self.table_diff_log.setReadOnly(True)
        self.table_diff_log.setToolTip(self._("table_diff_log_tooltip"))
        layout.addWidget(self.table_diff_log, stretch=1)
        self._out = None
        self.setWidget(content)

    def choose_a(self):
        d, _filter = QFileDialog.getOpenFileName(
            self, self._("table_diff_a_label"))
        if d:
            self.table_diff_a_edit.setText(d)

    def choose_b(self):
        d, _filter = QFileDialog.getOpenFileName(
            self, self._("table_diff_b_label"))
        if d:
            self.table_diff_b_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("table_diff_output_label"))
        if d:
            self.table_diff_output_edit.setText(d)

    def run_diff(self):
        from sieve_canon import run_table_diff
        a = self.table_diff_a_edit.text()
        b = self.table_diff_b_edit.text()
        out = self.table_diff_output_edit.text()
        key = self.table_diff_key_edit.text().strip()
        if not a or not b or not out or not key:
            return
        try:
            receipt = run_table_diff(
                Path(a), Path(b),
                tuple(k.strip() for k in key.split(",") if k.strip()),
                Path(out),
                progress=lambda m: self.table_diff_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            self.summary_label.setText(self._(
                "table_diff_done", same=s.get("rows_same", 0),
                changed=s.get("rows_changed", 0),
                removed=s.get("rows_removed", 0),
                added=s.get("rows_added", 0),
                duplicate_keys=s.get("duplicate_keys", 0)))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
            self._out = Path(out)
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.table_diff_log.appendPlainText(f"{type(e).__name__}: {e}")

    def open_local(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "local")))


class CompareWorker(QObject):
    """Runs one version comparison on a background thread (the notes
    pattern: the engine call can take up to seconds, so the page never
    runs it on the UI thread).  The inputs, the language and the review
    state are captured at start - the worker reads none of the widgets.
    The result is the pure layer's own dict (the payload, the new
    version's review state and the two sentence counts); nothing here
    writes to disk, and the originals are only read."""

    progress = Signal(str)
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, old_path, new_path, lang, review_entries):
        super().__init__()
        self.old_path = str(old_path)
        self.new_path = str(new_path)
        self.lang = str(lang)
        self.review_entries = review_entries

    def run(self):
        try:
            result = compare_model.run_compare(
                self.old_path, self.new_path, lang=self.lang,
                review_entries=self.review_entries)
            self.progress.emit("done")
            self.finished.emit(result)
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


# 2.39.0: the review list's kind words and the chips' tag words ride
# the engine's own closed vocabularies - one i18n key per word, and no
# word the engine does not return ever shows up.
_COMPARE_KIND_KEYS = {
    "REPLACED": "compare_versions_kind_replaced",
    "ADDED": "compare_versions_kind_added",
    "REMOVED": "compare_versions_kind_removed",
    "MOVED": "compare_versions_kind_moved",
}

_COMPARE_TAG_KEYS = {
    "NUMBER_CHANGED": "compare_versions_tag_number_changed",
    "DATE_CHANGED": "compare_versions_tag_date_changed",
    "POLARITY_FLIPPED": "compare_versions_tag_polarity_flipped",
    "QUANTIFIER_CHANGED": "compare_versions_tag_quantifier_changed",
    "CITATION_CHANGED": "compare_versions_tag_citation_changed",
    "PARENTHETICAL_CHANGED": "compare_versions_tag_parenthetical_changed",
    "HEADING_CHANGED": "compare_versions_tag_heading_changed",
    "NORMALIZATION_ONLY": "compare_versions_tag_normalization_only",
    "ADDED_SENTENCE": "compare_versions_tag_added_sentence",
    "REMOVED_SENTENCE": "compare_versions_tag_removed_sentence",
}


class CompareVersionsPage(QScrollArea):
    """The 2.39.0 Compare Versions page: the old and the new version
    line up, and every changed sentence shows the kind and the tags
    the Sieve Referee diff lane returned.

    The sentence texts stay on this screen and in the JSON the save
    action writes; the record keeps the counts, the per-tag counts,
    the two files' SHA-256 and the review-status counts.  The review
    state travels keyed by the sentence hash - a sentence marked
    checked stays checked in the next comparison that carries it, and
    a review-record file loads back through the engine's own readers.
    """

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self._storage = storage
        self._result = None        # the pure layer's result dict
        self._active_tag = None    # the chip filter, a tag word or None
        self._thread = None
        self._worker = None
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("compare_versions_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        # -- the two inputs: one .txt/.md file or one folder each.
        # The picks fill the page's own fields; the page's own drop
        # handler fills the empty field first, the second drop fills
        # the other one.
        grid = QGridLayout()
        for row, (label_key, tooltip_key, attr) in enumerate((
                ("compare_versions_old_label",
                 "compare_versions_old_tooltip",
                 "compare_versions_old_edit"),
                ("compare_versions_new_label",
                 "compare_versions_new_tooltip",
                 "compare_versions_new_edit"))):
            grid.addWidget(QLabel(self._(label_key)), row, 0)
            edit = QLineEdit()
            edit.setReadOnly(True)
            edit.setToolTip(self._(tooltip_key))
            edit.setAccessibleName(self._(label_key))
            setattr(self, attr, edit)
            grid.addWidget(edit, row, 1)
            file_btn = QPushButton(self._("compare_versions_pick_file"))
            icons.attach(file_btn, "open")
            file_btn.setToolTip(self._(tooltip_key))
            file_btn.clicked.connect(
                self.choose_old if row == 0 else self.choose_new)
            grid.addWidget(file_btn, row, 2)
            folder_btn = QPushButton(self._("compare_versions_pick_folder"))
            icons.attach(folder_btn, "open")
            folder_btn.setToolTip(self._(tooltip_key))
            folder_btn.clicked.connect(
                self.choose_old_folder if row == 0
                else self.choose_new_folder)
            grid.addWidget(folder_btn, row, 3)
        opts_row = QHBoxLayout()
        opts_row.addWidget(QLabel(self._("compare_versions_lang_label")))
        self.compare_lang_combo = QComboBox()
        for key in ("compare_versions_lang_auto", "compare_versions_lang_ja",
                    "compare_versions_lang_en"):
            self.compare_lang_combo.addItem(self._(key))
        self.compare_lang_combo.setToolTip(self._(
            "compare_versions_lang_tooltip"))
        opts_row.addWidget(self.compare_lang_combo)
        opts_row.addWidget(QLabel(self._("compare_versions_order_label")))
        self.compare_order_combo = QComboBox()
        for key in ("compare_versions_order_position",
                    "compare_versions_order_density"):
            self.compare_order_combo.addItem(self._(key))
        self.compare_order_combo.setToolTip(self._(
            "compare_versions_order_tooltip"))
        self.compare_order_combo.currentIndexChanged.connect(
            self._refresh_rows)
        opts_row.addWidget(self.compare_order_combo)
        opts_row.addStretch(1)
        grid.addLayout(opts_row, 2, 0, 1, 4)
        layout.addLayout(grid)

        run_row = QHBoxLayout()
        self.compare_run_button = QPushButton(self._("compare_versions_run"))
        icons.attach(self.compare_run_button, "run")
        self.compare_run_button.setToolTip(self._(
            "compare_versions_run_tooltip"))
        self.compare_run_button.clicked.connect(self.run_compare)
        run_row.addWidget(self.compare_run_button)
        self.compare_export_button = QPushButton(
            self._("compare_versions_export"))
        icons.attach(self.compare_export_button, "save")
        self.compare_export_button.setToolTip(self._(
            "compare_versions_export_tooltip"))
        self.compare_export_button.setEnabled(False)
        self.compare_export_button.clicked.connect(self.save_json)
        run_row.addWidget(self.compare_export_button)
        self.compare_load_review_button = QPushButton(
            self._("compare_versions_load_review"))
        icons.attach(self.compare_load_review_button, "open")
        self.compare_load_review_button.setToolTip(self._(
            "compare_versions_load_review_tooltip"))
        self.compare_load_review_button.clicked.connect(self.load_review)
        run_row.addWidget(self.compare_load_review_button)
        self.compare_status_label = QLabel(
            self._("compare_versions_status_placeholder"))
        self.compare_status_label.setWordWrap(True)
        self.compare_status_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        run_row.addWidget(self.compare_status_label, stretch=1)
        self.compare_busy = QProgressBar()
        self.compare_busy.setRange(0, 0)
        self.compare_busy.setVisible(False)
        run_row.addWidget(self.compare_busy)
        layout.addLayout(run_row)

        # -- the counts row and the tag chips: the chips are checkable,
        # one active at a time, and the counts stay the engine's own.
        counts_row = QHBoxLayout()
        counts_row.addWidget(QLabel(self._("compare_versions_count_caption")))
        self.compare_counts_label = QLabel("")
        self.compare_counts_label.setWordWrap(True)
        counts_row.addWidget(self.compare_counts_label, stretch=1)
        layout.addLayout(counts_row)
        self.compare_chips_layout = QHBoxLayout()
        layout.addLayout(self.compare_chips_layout)

        # -- the review list: the engine's queue (number, kind, tags,
        # the old sentence, the new sentence, the state).  One row per
        # change, the whole engine row riding the first cell for the
        # details panel.
        self.compare_queue_caption = QLabel(
            self._("compare_versions_queue_caption"))
        layout.addWidget(self.compare_queue_caption)
        self.compare_queue_table = QTableWidget(0, 6)
        self.compare_queue_table.setHorizontalHeaderLabels([
            self._("compare_versions_col_seq"),
            self._("compare_versions_col_kind"),
            self._("compare_versions_col_tags"),
            self._("compare_versions_col_old"),
            self._("compare_versions_col_new"),
            self._("compare_versions_col_status"),
        ])
        self.compare_queue_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Interactive)
        self.compare_queue_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.compare_queue_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.compare_queue_table.setSortingEnabled(False)
        self.compare_queue_table.itemSelectionChanged.connect(
            self._on_selection_changed)
        layout.addWidget(self.compare_queue_table, stretch=2)

        # -- the details: the old and the new sentence one above the
        # other, the engine's value pairs under them, and the review
        # controls for the selected change.
        details_label = QLabel(self._("compare_versions_details_caption"))
        layout.addWidget(details_label)
        details_grid = QGridLayout()
        details_grid.addWidget(QLabel(self._("compare_versions_detail_old")),
                               0, 0)
        self.compare_detail_old = QLabel("")
        self.compare_detail_old.setWordWrap(True)
        self.compare_detail_old.setTextInteractionFlags(
            Qt.TextSelectableByMouse)
        details_grid.addWidget(self.compare_detail_old, 0, 1)
        details_grid.addWidget(QLabel(self._("compare_versions_detail_new")),
                               1, 0)
        self.compare_detail_new = QLabel("")
        self.compare_detail_new.setWordWrap(True)
        self.compare_detail_new.setTextInteractionFlags(
            Qt.TextSelectableByMouse)
        details_grid.addWidget(self.compare_detail_new, 1, 1)
        self.compare_detail_values = QLabel("")
        self.compare_detail_values.setWordWrap(True)
        details_grid.addWidget(self.compare_detail_values, 2, 0, 1, 2)
        layout.addLayout(details_grid)
        review_row = QHBoxLayout()
        review_row.addWidget(QLabel(self._("compare_versions_review_caption")))
        self.compare_review_check = QCheckBox(
            self._("compare_versions_status_checked"))
        self.compare_review_check.setToolTip(self._(
            "compare_versions_review_caption"))
        self.compare_review_check.setEnabled(False)
        self.compare_review_check.toggled.connect(self._on_review_toggled)
        review_row.addWidget(self.compare_review_check)
        review_row.addWidget(QLabel(self._("compare_versions_memo_label")))
        self.compare_memo_edit = QLineEdit()
        self.compare_memo_edit.setPlaceholderText(self._(
            "compare_versions_memo_placeholder"))
        self.compare_memo_edit.setEnabled(False)
        self.compare_memo_edit.editingFinished.connect(
            self._on_memo_committed)
        review_row.addWidget(self.compare_memo_edit, stretch=1)
        self.compare_review_saved_label = QLabel("")
        self.compare_review_saved_label.setWordWrap(True)
        review_row.addWidget(self.compare_review_saved_label)
        layout.addLayout(review_row)

        # -- the one-line note that never leaves the page: the tags are
        # observations, and their absence is not a clean bill.
        self.compare_note_label = QLabel(self._("compare_versions_note"))
        self.compare_note_label.setWordWrap(True)
        layout.addWidget(self.compare_note_label)

        self.setWidget(content)

    # ------------------------------------------------------------------
    # the inputs
    # ------------------------------------------------------------------

    def choose_old(self):
        path, _f = QFileDialog.getOpenFileName(
            self, self._("compare_versions_old_label"))
        if path:
            self.compare_versions_old_edit.setText(path)

    def choose_new(self):
        path, _f = QFileDialog.getOpenFileName(
            self, self._("compare_versions_new_label"))
        if path:
            self.compare_versions_new_edit.setText(path)

    def choose_old_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("compare_versions_old_label"))
        if path:
            self.compare_versions_old_edit.setText(path)

    def choose_new_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("compare_versions_new_label"))
        if path:
            self.compare_versions_new_edit.setText(path)

    def dragEnterEvent(self, event):  # noqa: N802 - Qt naming
        for url in event.mimeData().urls():
            if url.isLocalFile():
                event.acceptProposedAction()
                return

    def dropEvent(self, event):  # noqa: N802 - Qt naming
        """One dropped path fills the empty field first, the second one
        fills the other field; the further paths stay out.  A file or a
        folder both land as they are - the engine reads both shapes."""
        fields = [self.compare_versions_old_edit,
                  self.compare_versions_new_edit]
        for url in event.mimeData().urls():
            if not url.isLocalFile() or not fields:
                continue
            path = url.toLocalFile()
            target = fields[0]
            for edit in fields:
                if not edit.text():
                    target = edit
                    break
            target.setText(path)
            fields.remove(target)
        event.acceptProposedAction()

    # ------------------------------------------------------------------
    # the run
    # ------------------------------------------------------------------

    def run_compare(self):
        old_path = self.compare_versions_old_edit.text().strip()
        new_path = self.compare_versions_new_edit.text().strip()
        if not old_path or not new_path:
            self.compare_status_label.setText(
                self._("compare_versions_missing_input"))
            self.compare_status_label.setForegroundRole(
                QPalette.ColorRole.Text)
            return
        lang = ("auto", "ja", "en")[self.compare_lang_combo.currentIndex()]
        review_entries = self._load_review_entries()
        self._start_worker(old_path, new_path, lang, review_entries)

    def _load_review_entries(self):
        """The carry-over state, read once per run: the engine inherits
        the checked sentences from it.  A broken store never fails the
        run (the cohort shape)."""
        if self._storage is None:
            return None
        try:
            return self._storage.load_compare_review()
        except Exception:  # noqa: BLE001 - the run goes on
            return None

    def _start_worker(self, old_path, new_path, lang, review_entries):
        try:
            running = self._thread is not None \
                and self._thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            self._thread.quit()
            if not self._thread.wait(5000):
                return
        self._set_running(True)
        self._thread = QThread(self)
        self._worker = CompareWorker(old_path, new_path, lang,
                                     review_entries)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _set_running(self, running: bool):
        self.compare_run_button.setEnabled(not running)
        self.compare_busy.setVisible(running)

    def _on_progress(self, _step: str):
        pass  # the call carries no intermediate steps

    def _on_failed(self, message: str):
        self._set_running(False)
        self.compare_status_label.setText(message)
        self.compare_status_label.setForegroundRole(QPalette.ColorRole.Text)

    def _on_finished(self, result):
        self._set_running(False)
        self._result = result
        payload = result["payload"]
        counts = compare_model.summary_counts(payload)
        parts = []
        for key, label_key in (
                ("replaced", "compare_versions_count_replaced"),
                ("added", "compare_versions_count_added"),
                ("removed", "compare_versions_count_removed"),
                ("moved", "compare_versions_count_moved"),
                ("unchanged", "compare_versions_count_unchanged")):
            parts.append("%s %d" % (self._(label_key), counts[key]))
        if isinstance(payload.get("old_sha256"), dict):
            parts.append("%s %d" % (
                self._("compare_versions_count_files_added"),
                counts["files_added"]))
            parts.append("%s %d" % (
                self._("compare_versions_count_files_removed"),
                counts["files_removed"]))
        joiner = "・" if self.lang == "ja" else ", "
        self.compare_counts_label.setText(joiner.join(parts))
        self._build_chips()
        self._refresh_rows()
        self.compare_status_label.setText(self._("compare_versions_done"))
        self.compare_status_label.setForegroundRole(QPalette.ColorRole.Text)
        self.compare_export_button.setEnabled(True)
        self._record_run(payload)

    def _record_run(self, payload):
        """One allowlisted history row: the counts, the per-tag counts,
        the two files' SHA-256 and the review-status counts.  A broken
        store never fails the run (the cohort shape)."""
        if self._storage is None:
            return
        from datetime import datetime, timezone
        rows = compare_model.queue_rows(payload)
        counts = compare_model.summary_counts(payload)
        statuses = compare_model.status_counts(rows)
        record = {
            "ts_utc": datetime.now(timezone.utc).isoformat(
                timespec="seconds"),
            "lang": str(payload.get("lang") or ""),
            "old_sha256": payload.get("old_sha256"),
            "new_sha256": payload.get("new_sha256"),
            "replaced": counts["replaced"],
            "added": counts["added"],
            "removed": counts["removed"],
            "moved": counts["moved"],
            "unchanged": counts["unchanged"],
            "files_added": counts["files_added"],
            "files_removed": counts["files_removed"],
            "tags": compare_model.tag_counts(payload),
            "checked": statuses["checked"],
            "pending": statuses["pending"],
        }
        try:
            self._storage.record_compare_run(record)
        except Exception:  # noqa: BLE001 - the run goes on
            pass

    # ------------------------------------------------------------------
    # the chips and the review list
    # ------------------------------------------------------------------

    def _build_chips(self):
        """One checkable chip per tag the engine returned (a zero count
        never shows a chip).  Pressing one keeps that kind only;
        pressing it again brings every row back."""
        while self.compare_chips_layout.count():
            item = self.compare_chips_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._active_tag = None
        if self._result is None:
            return
        tag_counts = compare_model.tag_counts(self._result["payload"])
        for tag, count in tag_counts.items():
            if not count:
                continue
            chip = QPushButton("%s %d" % (self._tag_label(tag), count))
            chip.setCheckable(True)
            chip.setToolTip(self._tag_label(tag))
            chip.setProperty("cv_tag", tag)
            chip.clicked.connect(
                lambda checked=False, t=tag: self._on_chip_clicked(t))
            self.compare_chips_layout.addWidget(chip)

    def _tag_label(self, tag: str) -> str:
        key = _COMPARE_TAG_KEYS.get(tag)
        return self._(key) if key else tag

    def _kind_label(self, kind: str) -> str:
        key = _COMPARE_KIND_KEYS.get(kind)
        return self._(key) if key else kind

    def _on_chip_clicked(self, tag: str):
        """One active chip at a time: pressing the active chip again
        brings every row back."""
        self._active_tag = None if self._active_tag == tag else tag
        for index in range(self.compare_chips_layout.count()):
            chip = self.compare_chips_layout.itemAt(index).widget()
            if chip is not None and chip.isCheckable():
                chip.setChecked(chip.property("cv_tag") == self._active_tag)
        self._refresh_rows()

    def _refresh_rows(self):
        """Rebuild the review list from the held result: the chips'
        filter first, then the order combo.  Nothing here re-runs the
        engine - one result feeds every view."""
        order = ("position", "density")[
            self.compare_order_combo.currentIndex()]
        rows = compare_model.queue_rows(
            self._result["payload"]) if self._result else []
        rows = compare_model.filter_rows(rows, self._active_tag)
        rows = compare_model.sort_rows(rows, order)
        table = self.compare_queue_table
        table.clearContents()
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            seq_item = QTableWidgetItem(str(row.get("seq", "")))
            seq_item.setData(Qt.UserRole, row)
            table.setItem(r, 0, seq_item)
            table.setItem(r, 1, QTableWidgetItem(
                self._kind_label(row.get("kind", ""))))
            tags = row.get("tags") or []
            joiner = "・" if self.lang == "ja" else ", "
            table.setItem(r, 2, QTableWidgetItem(
                joiner.join(self._tag_label(t) for t in tags)))
            old = row.get("old") or {}
            new = row.get("new") or {}
            table.setItem(r, 3, QTableWidgetItem(
                (old.get("text") or "").strip()))
            table.setItem(r, 4, QTableWidgetItem(
                (new.get("text") or "").strip()))
            table.setItem(r, 5, QTableWidgetItem(self._status_label(
                row.get("status") or compare_model.STATUS_PENDING)))
        self._on_selection_changed()

    def _status_label(self, status: str) -> str:
        key = ("compare_versions_status_checked" if status
               == compare_model.STATUS_CHECKED
               else "compare_versions_status_pending")
        return self._(key)

    # ------------------------------------------------------------------
    # the details and the review state
    # ------------------------------------------------------------------

    def _on_selection_changed(self):
        row = self._selected_row()
        if row is None:
            self.compare_detail_old.setText("")
            self.compare_detail_new.setText("")
            self.compare_detail_values.setText("")
            self.compare_review_check.blockSignals(True)
            self.compare_review_check.setChecked(False)
            self.compare_review_check.blockSignals(False)
            self.compare_review_check.setEnabled(False)
            self.compare_memo_edit.blockSignals(True)
            self.compare_memo_edit.setText("")
            self.compare_memo_edit.blockSignals(False)
            self.compare_memo_edit.setEnabled(False)
            return
        old = row.get("old") or {}
        new = row.get("new") or {}
        self.compare_detail_old.setText((old.get("text") or "").strip())
        self.compare_detail_new.setText((new.get("text") or "").strip())
        self.compare_detail_values.setText(
            self._detail_text(row))
        sha = (new or old).get("sentence_sha256")
        self.compare_review_check.blockSignals(True)
        self.compare_review_check.setChecked(
            row.get("status") == compare_model.STATUS_CHECKED)
        self.compare_review_check.blockSignals(False)
        self.compare_review_check.setEnabled(sha is not None)
        self.compare_memo_edit.blockSignals(True)
        self.compare_memo_edit.setText(self._memo_of(sha))
        self.compare_memo_edit.blockSignals(False)
        self.compare_memo_edit.setEnabled(sha is not None)

    def _selected_row(self):
        items = self.compare_queue_table.selectedItems()
        if not items:
            return None
        return items[0].data(Qt.UserRole)

    def _detail_text(self, row) -> str:
        """The engine's value pairs, the display form: the values that
        left and the ones that arrived, and the engine's own word for
        an empty side.  The engine's other shapes carry the sorted
        key/value pairs as they are."""
        parts = []
        for entry in compare_model.detail_entries(row):
            label = self._tag_label(entry["tag"])
            if "removed" in entry:
                removed = ", ".join(entry["removed"]) if entry["removed"] \
                    else "(none)"
                added = ", ".join(entry["added"]) if entry["added"] \
                    else "(none)"
                parts.append("%s: %s %s / %s %s" % (
                    label, self._("compare_versions_detail_removed"),
                    removed, self._("compare_versions_detail_added"),
                    added))
            else:
                flat = "; ".join("%s: %s" % (key, value)
                                 for key, value in entry.get("flat") or ())
                parts.append("%s %s" % (label, flat))
        return " | ".join(parts)

    def _memo_of(self, sha):
        if sha is None or self._storage is None:
            return ""
        try:
            entry = self._storage.load_compare_review().get(sha) or {}
            return entry.get("note") or ""
        except Exception:  # noqa: BLE001 - the memo is optional
            return ""

    def _on_review_toggled(self, checked: bool):
        row = self._selected_row()
        if row is None:
            return
        sha = (row.get("new") or row.get("old")).get("sentence_sha256")
        if sha is None:
            return
        status = (compare_model.STATUS_CHECKED if checked
                  else compare_model.STATUS_PENDING)
        self._save_review_entry(sha, status, self.compare_memo_edit.text())
        row["status"] = status
        r = self.compare_queue_table.currentRow()
        if r >= 0:
            self.compare_queue_table.item(r, 5).setText(
                self._status_label(status))

    def _on_memo_committed(self):
        row = self._selected_row()
        if row is None:
            return
        sha = (row.get("new") or row.get("old")).get("sentence_sha256")
        if sha is None:
            return
        status = (compare_model.STATUS_CHECKED
                  if self.compare_review_check.isChecked()
                  else compare_model.STATUS_PENDING)
        self._save_review_entry(sha, status, self.compare_memo_edit.text())

    def _save_review_entry(self, sha, status, note):
        """One sentence's state lands in the carry-over store, keyed by
        the sentence hash.  The sentence text stays out; a broken store
        keeps the screen alive (the cohort shape)."""
        if self._storage is None:
            return
        try:
            self._storage.record_compare_review_entry(sha, status,
                                                      note or None)
            self.compare_review_saved_label.setText(
                self._("compare_versions_review_saved"))
        except Exception as e:  # noqa: BLE001 - the screen stays alive
            self.compare_review_saved_label.setText(
                f"{type(e).__name__}: {e}")

    def load_review(self):
        """One review-record file loads into the carry-over store: the
        engine's own readers validate the two shapes, and the loaded
        values win on the same hash."""
        path, _f = QFileDialog.getOpenFileName(
            self, self._("compare_versions_load_review"), "",
            self._("compare_versions_review_filter"))
        if not path:
            return
        try:
            entries = compare_model.load_review_state(path)
        except Exception as e:  # noqa: BLE001 - the notice carries it
            self.compare_review_saved_label.setText(
                f"{type(e).__name__}: {e}")
            return
        if self._storage is not None:
            try:
                self._storage.merge_compare_review(entries)
            except Exception as e:  # noqa: BLE001 - the notice carries it
                self.compare_review_saved_label.setText(
                    f"{type(e).__name__}: {e}")
                return
        self.compare_review_saved_label.setText(
            self._("compare_versions_review_loaded", n=len(entries)))

    def save_json(self):
        """The engine's JSON, the sentence texts included, rides the
        save dialog - the same bytes the engine's ``--json-file``
        writes."""
        if self._result is None:
            return
        default_dir = ""
        if self._storage is not None:
            try:
                default_dir = self._storage.get_setting("export_dir")
            except Exception:  # noqa: BLE001 - the default stays empty
                default_dir = ""
        default_path = str(Path(default_dir) / "compare-versions.json") \
            if default_dir else "compare-versions.json"
        path, _f = QFileDialog.getSaveFileName(
            self, self._("compare_versions_export"), default_path,
            self._("compare_versions_export_filter"))
        if not path:
            return
        Path(path).write_text(
            compare_model.export_json_text(self._result["payload"]),
            encoding="utf-8")
        self.compare_status_label.setText(
            self._("compare_versions_saved", path=path))
        self.compare_status_label.setForegroundRole(QPalette.ColorRole.Text)

    def shutdown_thread(self):
        """closeEvent help: wind the comparison down before the window
        tears the thread reference apart (the notes pattern)."""
        try:
            running = self._thread is not None \
                and self._thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._thread.quit()
            self._thread.wait(5000)


class ManifestPage(QScrollArea):
    """The v2.2.0 file-list page (request §3.7): pick an input folder
    and an output folder, optionally a key file and the browser check
    page, write the file list, open the handoff / local folder.  The
    texts describe the actual behavior (addendum §3.2) and every part
    carries a tooltip (§3.3); the result field carries the §3.4
    placeholder."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("manifest_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("manifest_input_label")), 0, 0)
        self.manifest_input_edit = QLineEdit()
        self.manifest_input_edit.setReadOnly(True)
        self.manifest_input_edit.setToolTip(self._("manifest_input_tooltip"))
        manifest_browse_in = QPushButton(self._("browse_folder"))
        icons.attach(manifest_browse_in, "open")
        manifest_browse_in.setToolTip(self._("manifest_input_tooltip"))
        manifest_browse_in.clicked.connect(self.choose_input)
        grid.addWidget(self.manifest_input_edit, 0, 1)
        grid.addWidget(manifest_browse_in, 0, 2)
        grid.addWidget(QLabel(self._("manifest_output_label")), 1, 0)
        self.manifest_output_edit = QLineEdit()
        self.manifest_output_edit.setReadOnly(True)
        self.manifest_output_edit.setToolTip(
            self._("manifest_output_tooltip"))
        manifest_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(manifest_browse_out, "open")
        manifest_browse_out.setToolTip(self._("manifest_output_tooltip"))
        manifest_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.manifest_output_edit, 1, 1)
        grid.addWidget(manifest_browse_out, 1, 2)
        grid.addWidget(QLabel(self._("manifest_key_label")), 2, 0)
        self.manifest_key_edit = QLineEdit()
        self.manifest_key_edit.setReadOnly(True)
        self.manifest_key_edit.setPlaceholderText(
            self._("manifest_key_placeholder"))
        self.manifest_key_edit.setToolTip(self._("manifest_key_tooltip"))
        manifest_browse_key = QPushButton(self._("browse_folder"))
        icons.attach(manifest_browse_key, "open")
        manifest_browse_key.setToolTip(self._("manifest_key_tooltip"))
        manifest_browse_key.clicked.connect(self.choose_key)
        grid.addWidget(self.manifest_key_edit, 2, 1)
        grid.addWidget(manifest_browse_key, 2, 2)
        layout.addLayout(grid)

        self.manifest_verify_page_cb = QCheckBox(
            self._("manifest_verify_page_cb"))
        self.manifest_verify_page_cb.setToolTip(
            self._("manifest_verify_page_tooltip"))
        layout.addWidget(self.manifest_verify_page_cb)

        row = QHBoxLayout()
        self.manifest_run_button = QPushButton(self._("manifest_run_button"))
        icons.attach(self.manifest_run_button, "run")
        self.manifest_run_button.setToolTip(self._("manifest_run_tooltip"))
        self.manifest_run_button.clicked.connect(self.run_manifest)
        self.manifest_open_handoff_button = QPushButton(
            self._("manifest_open_handoff_button"))
        self.manifest_open_handoff_button.setToolTip(
            self._("manifest_open_handoff_tooltip"))
        self.manifest_open_handoff_button.clicked.connect(self.open_handoff)
        self.manifest_open_local_button = QPushButton(
            self._("manifest_open_local_button"))
        self.manifest_open_local_button.setToolTip(
            self._("manifest_open_local_tooltip"))
        self.manifest_open_local_button.clicked.connect(self.open_local)
        row.addWidget(self.manifest_run_button)
        row.addWidget(self.manifest_open_handoff_button)
        row.addWidget(self.manifest_open_local_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(self._("manifest_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.manifest_log = QPlainTextEdit()
        self.manifest_log.setReadOnly(True)
        self.manifest_log.setToolTip(self._("manifest_log_tooltip"))
        layout.addWidget(self.manifest_log, stretch=1)
        self._out = None
        self.setWidget(content)

    def choose_input(self):
        d = QFileDialog.getExistingDirectory(self,
                                             self._("manifest_input_label"))
        if d:
            self.manifest_input_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("manifest_output_label"))
        if d:
            self.manifest_output_edit.setText(d)

    def choose_key(self):
        d, _filter = QFileDialog.getOpenFileName(
            self, self._("manifest_key_label"))
        if d:
            self.manifest_key_edit.setText(d)

    def run_manifest(self):
        from sieve_tray import run_manifest
        inp = self.manifest_input_edit.text()
        out = self.manifest_output_edit.text()
        if not inp or not out:
            return
        try:
            receipt = run_manifest(
                Path(inp), Path(out),
                key_file=(Path(self.manifest_key_edit.text())
                          if self.manifest_key_edit.text() else None),
                verify_page=self.manifest_verify_page_cb.isChecked(),
                progress=lambda m: self.manifest_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            self.summary_label.setText(self._(
                "manifest_done", items=s.get("items", 0),
                skipped=s.get("skipped", 0),
                overall=s.get("overall_sha256", "")))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
            self.manifest_log.appendPlainText(self._(
                "manifest_receipt_label")
                + ": handoff/manifest-receipt.json")
            self._out = Path(out)
        except Exception as e:  # noqa: BLE001
            self.manifest_log.appendPlainText(
                f"{type(e).__name__}: {e}")

    def open_handoff(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "handoff")))

    def open_local(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "local")))


class RenamePage(QScrollArea):
    """The v2.2.0 rename page (request §3.7): pick an input folder, an
    output folder and one rule; the default draws up the plan only,
    Apply builds the renamed copies.  The texts describe the actual
    behavior and every part carries a tooltip."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("rename_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("rename_input_label")), 0, 0)
        self.rename_input_edit = QLineEdit()
        self.rename_input_edit.setReadOnly(True)
        self.rename_input_edit.setToolTip(self._("rename_input_tooltip"))
        rename_browse_in = QPushButton(self._("browse_folder"))
        icons.attach(rename_browse_in, "open")
        rename_browse_in.setToolTip(self._("rename_input_tooltip"))
        rename_browse_in.clicked.connect(self.choose_input)
        grid.addWidget(self.rename_input_edit, 0, 1)
        grid.addWidget(rename_browse_in, 0, 2)
        grid.addWidget(QLabel(self._("rename_output_label")), 1, 0)
        self.rename_output_edit = QLineEdit()
        self.rename_output_edit.setReadOnly(True)
        self.rename_output_edit.setToolTip(self._("rename_output_tooltip"))
        rename_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(rename_browse_out, "open")
        rename_browse_out.setToolTip(self._("rename_output_tooltip"))
        rename_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.rename_output_edit, 1, 1)
        grid.addWidget(rename_browse_out, 1, 2)
        grid.addWidget(QLabel(self._("rename_pattern_label")), 2, 0)
        self.rename_pattern_edit = QLineEdit()
        self.rename_pattern_edit.setPlaceholderText(
            self._("rename_pattern_placeholder"))
        self.rename_pattern_edit.setToolTip(self._("rename_pattern_tooltip"))
        grid.addWidget(self.rename_pattern_edit, 2, 1, 1, 2)
        layout.addLayout(grid)

        self.rename_apply_cb = QCheckBox(self._("rename_apply_cb"))
        self.rename_apply_cb.setToolTip(self._("rename_apply_tooltip"))
        layout.addWidget(self.rename_apply_cb)
        self.rename_no_paths_cb = QCheckBox(self._("rename_no_paths_cb"))
        self.rename_no_paths_cb.setToolTip(self._("rename_no_paths_tooltip"))
        layout.addWidget(self.rename_no_paths_cb)

        row = QHBoxLayout()
        self.rename_run_button = QPushButton(self._("rename_run_button"))
        icons.attach(self.rename_run_button, "run")
        self.rename_run_button.setToolTip(self._("rename_run_tooltip"))
        self.rename_run_button.clicked.connect(self.run_rename)
        row.addWidget(self.rename_run_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(self._("rename_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.rename_log = QPlainTextEdit()
        self.rename_log.setReadOnly(True)
        self.rename_log.setToolTip(self._("rename_log_tooltip"))
        layout.addWidget(self.rename_log, stretch=1)
        self.setWidget(content)

    def choose_input(self):
        d = QFileDialog.getExistingDirectory(self,
                                             self._("rename_input_label"))
        if d:
            self.rename_input_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("rename_output_label"))
        if d:
            self.rename_output_edit.setText(d)

    def run_rename(self):
        from sieve_tray import run_rename
        inp = self.rename_input_edit.text()
        out = self.rename_output_edit.text()
        pattern = self.rename_pattern_edit.text()
        if not inp or not out or not pattern:
            return
        try:
            receipt = run_rename(
                Path(inp), Path(out), pattern,
                apply=self.rename_apply_cb.isChecked(),
                no_paths=self.rename_no_paths_cb.isChecked(),
                progress=lambda m: self.rename_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            self.summary_label.setText(self._(
                "rename_done", files=s.get("files", 0),
                collisions=s.get("collisions", 0)))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
        except Exception as e:  # noqa: BLE001
            self.rename_log.appendPlainText(
                f"{type(e).__name__}: {e}")


class DrawPage(QScrollArea):
    """The v2.2.0 draw page (request §3.7): pick a roster file, enter
    the seed and either the number of groups or the members per group,
    deal the roster.  The names stay in the local folder; the record
    in the handoff folder carries the checksums and the seed only.
    The texts describe the actual behavior."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("draw_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        grid = QGridLayout()
        grid.addWidget(QLabel(self._("draw_roster_label")), 0, 0)
        self.draw_roster_edit = QLineEdit()
        self.draw_roster_edit.setReadOnly(True)
        self.draw_roster_edit.setToolTip(self._("draw_roster_tooltip"))
        draw_browse = QPushButton(self._("browse_folder"))
        icons.attach(draw_browse, "open")
        draw_browse.setToolTip(self._("draw_roster_tooltip"))
        draw_browse.clicked.connect(self.choose_roster)
        grid.addWidget(self.draw_roster_edit, 0, 1)
        grid.addWidget(draw_browse, 0, 2)
        grid.addWidget(QLabel(self._("draw_seed_label")), 1, 0)
        self.draw_seed_edit = QLineEdit()
        self.draw_seed_edit.setToolTip(self._("draw_seed_tooltip"))
        grid.addWidget(self.draw_seed_edit, 1, 1, 1, 2)
        grid.addWidget(QLabel(self._("draw_groups_label")), 2, 0)
        self.draw_groups_spin = QSpinBox()
        self.draw_groups_spin.setRange(0, 999)
        self.draw_groups_spin.setToolTip(self._("draw_groups_tooltip"))
        grid.addWidget(self.draw_groups_spin, 2, 1)
        grid.addWidget(QLabel(self._("draw_size_label")), 3, 0)
        self.draw_size_spin = QSpinBox()
        self.draw_size_spin.setRange(0, 999)
        self.draw_size_spin.setToolTip(self._("draw_size_tooltip"))
        grid.addWidget(self.draw_size_spin, 3, 1)
        grid.addWidget(QLabel(self._("draw_output_label")), 4, 0)
        self.draw_output_edit = QLineEdit()
        self.draw_output_edit.setReadOnly(True)
        self.draw_output_edit.setToolTip(self._("draw_output_tooltip"))
        draw_browse_out = QPushButton(self._("browse_folder"))
        icons.attach(draw_browse_out, "open")
        draw_browse_out.setToolTip(self._("draw_output_tooltip"))
        draw_browse_out.clicked.connect(self.choose_output)
        grid.addWidget(self.draw_output_edit, 4, 1)
        grid.addWidget(draw_browse_out, 4, 2)
        layout.addLayout(grid)

        row = QHBoxLayout()
        self.draw_run_button = QPushButton(self._("draw_run_button"))
        icons.attach(self.draw_run_button, "run")
        self.draw_run_button.setToolTip(self._("draw_run_tooltip"))
        self.draw_run_button.clicked.connect(self.run_draw)
        self.draw_open_local_button = QPushButton(
            self._("draw_open_local_button"))
        self.draw_open_local_button.setToolTip(
            self._("draw_open_local_tooltip"))
        self.draw_open_local_button.clicked.connect(self.open_local)
        row.addWidget(self.draw_run_button)
        row.addWidget(self.draw_open_local_button)
        row.addStretch(1)
        layout.addLayout(row)

        self.summary_label = QLabel(self._("draw_summary_placeholder"))
        self.summary_label.setWordWrap(True)
        self.summary_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.summary_label)

        self.draw_log = QPlainTextEdit()
        self.draw_log.setReadOnly(True)
        self.draw_log.setToolTip(self._("draw_log_tooltip"))
        layout.addWidget(self.draw_log, stretch=1)
        self._out = None
        self.setWidget(content)

    def choose_roster(self):
        d, _filter = QFileDialog.getOpenFileName(
            self, self._("draw_roster_label"))
        if d:
            self.draw_roster_edit.setText(d)

    def choose_output(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("draw_output_label"))
        if d:
            self.draw_output_edit.setText(d)

    def run_draw(self):
        from sieve_tray import run_draw
        roster = self.draw_roster_edit.text()
        out = self.draw_output_edit.text()
        seed = self.draw_seed_edit.text()
        if not roster or not out or not seed:
            return
        groups = self.draw_groups_spin.value() or None
        size = self.draw_size_spin.value() or None
        try:
            receipt = run_draw(
                Path(roster), seed, Path(out),
                groups=groups, size=size,
                progress=lambda m: self.draw_log.appendPlainText(m))
            s = receipt.get("summary") or {}
            self.summary_label.setText(self._(
                "draw_done", items=s.get("items", 0),
                groups=s.get("groups", 0)))
            self.summary_label.setForegroundRole(QPalette.ColorRole.Text)
            self._out = Path(out)
        except Exception as e:  # noqa: BLE001
            self.draw_log.appendPlainText(
                f"{type(e).__name__}: {e}")

    def open_local(self):
        if self._out is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._out / "local")))


class NotesPage(QScrollArea):
    """The 2.7.0 Notes page (request §3): a read-only observation of a
    Sieve Notes vault.  Five tabs - 概要, 所見, リンク図, タグ, 整理の
    計画 - and every value shown is a verbatim piece of a sieve_notes
    public return value: the page computes nothing, adds no word to the
    engine's closed vocabularies and fills no gap (§0-3 / §8-1 - an
    engine error dict, too_many_nodes or invalid_option, is displayed
    as-is).  The observations leave the UI thread (the same pattern as
    the Cohort page) and the observation writes nothing to disk; the
    one save button writes the engine's own output string byte for
    byte."""

    # 2.9.0: the 別窓で開く hook (the container opens the window).
    open_window_requested = Signal()
    # 2.12.0: the findings and task rows open the note in the editor
    # (the same jump the editor's own tree gives) - the container
    # switches to the editor page and opens the path at the line; the
    # vault rides along for the editor with none set yet
    open_note_requested = Signal(str, str, int)

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        # the same page shape as CohortPage (§3.1 ruling ③b): a scroll
        # area with the Ignored policy so the layout's minimum height
        # stays at/under 560 and the sidebar's width can be reclaimed.
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the 別窓で開く row (2.9.0): the same page in its own
        # top-level window; there is nothing unsaved here, so the
        # standalone windows need no exclusivity.
        window_row = QHBoxLayout()
        window_row.addStretch(1)
        self.open_window_button = QPushButton(
            self._("notes_open_window_button"))
        self.open_window_button.clicked.connect(
            self.open_window_requested.emit)
        window_row.addWidget(self.open_window_button)
        layout.addLayout(window_row)

        # -- the vault input row (the Cohort page's shape: the drop
        # delivery fills notes_input_edit through _FOLDER_INPUT_FIELDS)
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("notes_input_label")), 0, 0)
        self.notes_input_edit = QLineEdit()
        self.notes_input_edit.setReadOnly(True)
        self.notes_input_edit.setPlaceholderText(
            self._("notes_input_placeholder"))
        self.notes_input_edit.setToolTip(self._("notes_input_tooltip"))
        notes_browse = QPushButton(self._("browse_folder"))
        icons.attach(notes_browse, "open")
        notes_browse.clicked.connect(self.choose_vault)
        # 2.9.0: the ファイルを選ぶ lane - the picked note file's
        # parent folder becomes the observation target.
        notes_choose_file = QPushButton(self._("notes_choose_file_button"))
        icons.attach(notes_choose_file, "open")
        notes_choose_file.clicked.connect(self.choose_note_file)
        grid.addWidget(self.notes_input_edit, 0, 1)
        grid.addWidget(notes_browse, 0, 2)
        grid.addWidget(notes_choose_file, 0, 3)
        layout.addLayout(grid)

        self.notes_hidden_cb = QCheckBox(self._("notes_hidden_cb"))
        self.notes_hidden_cb.setToolTip(self._("notes_hidden_tooltip"))
        layout.addWidget(self.notes_hidden_cb)

        # 2.12.0: the markdown checks (default off) and the required
        # frontmatter keys - both ride the engine's own parameters, so
        # the plain run stays the plain run (the seven findings rows).
        # v2.18.0: the diagnose checks ride one checkbox per engine
        # word (the engine's own DIAGNOSE_CHECKS list): the words the
        # runs carry are read off the same list at run time - Tray
        # carries no copy of them - and the choices ride the settings
        # (the editor page's way; the 2.12.0 first check keeps the
        # attribute the 2.12.0 tests click).
        checks_row = QHBoxLayout()
        self._notes_check_cbs = {}
        for word in sieve_notes.DIAGNOSE_CHECKS:
            if self._notes_check_cbs:
                cb = QCheckBox(self._("notes_check_" + word))
                cb.setToolTip(self._("notes_check_" + word
                                     + "_tooltip"))
            else:
                cb = QCheckBox(self._("notes_check_markdown"))
                cb.setToolTip(self._("notes_check_markdown_tooltip"))
                self.notes_markdown_cb = cb
            setting = "notes_check_" + word
            cb.setChecked(self._stored_flag(setting))
            cb.toggled.connect(
                lambda on, key=setting: self._store_flag(key, on))
            checks_row.addWidget(cb)
            self._notes_check_cbs[word] = cb
        # v2.18.0: the aliases resolution (default off) - the argument
        # rides the observe and the graph runs alike
        self.notes_aliases_cb = QCheckBox(self._("aliases_resolve_cb"))
        self.notes_aliases_cb.setToolTip(self._("aliases_resolve_tooltip"))
        self.notes_aliases_cb.setChecked(
            self._stored_flag("notes_aliases"))
        self.notes_aliases_cb.toggled.connect(
            lambda on: self._store_flag("notes_aliases", on))
        checks_row.addWidget(self.notes_aliases_cb)
        checks_row.addWidget(QLabel(self._("notes_require_keys_label")))
        self.notes_require_keys_edit = QLineEdit()
        self.notes_require_keys_edit.setPlaceholderText(
            self._("notes_require_keys_placeholder"))
        self.notes_require_keys_edit.setToolTip(
            self._("notes_require_keys_tooltip"))
        checks_row.addWidget(self.notes_require_keys_edit, stretch=1)
        layout.addLayout(checks_row)

        run_row = QHBoxLayout()
        self.notes_run_button = QPushButton(self._("notes_run_button"))
        icons.attach(self.notes_run_button, "run")
        self.notes_run_button.setToolTip(self._("notes_run_tooltip"))
        self.notes_run_button.clicked.connect(self.run_observe)
        self.notes_status_label = QLabel("")
        run_row.addWidget(self.notes_run_button)
        run_row.addWidget(self.notes_status_label, stretch=1)
        layout.addLayout(run_row)

        self.notes_progress = QProgressBar()
        self.notes_progress.setRange(0, 0)  # busy: the engine gives no %
        self.notes_progress.setVisible(False)
        layout.addWidget(self.notes_progress)

        # -- the six tabs (2.12.0 adds タスク)
        self.notes_tabs = QTabWidget()
        layout.addWidget(self.notes_tabs, stretch=1)
        self._build_overview_tab()
        self._build_findings_tab()
        self._build_tasks_tab()
        self._build_graph_tab()
        self._build_tags_tab()
        self._build_plan_tab()

        self._notes_thread: QThread | None = None
        self._notes_worker: NotesWorker | None = None
        self._notes_graph_output_text = None
        self._notes_graph_error = None
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the stored choices (the editor page's way: "1" / "0"; a missing
    # key reads as off - the defaults stay the engine's own)
    # ------------------------------------------------------------------

    def _stored_flag(self, key):
        if self.storage is None:
            return False
        try:
            return self.storage.get_setting(key) == "1"
        except Exception:
            return False

    def _store_flag(self, key, on):
        if self.storage is not None:
            self.storage.set_setting(key, "1" if on else "0")

    # ------------------------------------------------------------------
    # the tab builders
    # ------------------------------------------------------------------

    @staticmethod
    def _make_pairs_table() -> QTableWidget:
        """The two-column (item / value) table the totals and the
        counts ride.  Sorting stays off: the row order is the engine's
        own layout."""
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        return table

    def _fill_pairs_table(self, table: QTableWidget, rows) -> None:
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            item_cell.setFlags(item_cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
            value_cell.setFlags(value_cell.flags()
                                & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    def _build_overview_tab(self) -> None:
        overview = QWidget()
        overview_layout = QVBoxLayout(overview)
        self.notes_totals_table = self._make_pairs_table()
        overview_layout.addWidget(self.notes_totals_table)
        headers = [self._("notes_col_path")] + \
            [self._("notes_h_" + w) for w in sieve_notes.LINK_STATES] + \
            [self._("notes_h_" + w) for w in sieve_notes.LINK_TYPES] + \
            [self._("notes_col_backlinks"), self._("notes_col_collapsed"),
             self._("notes_col_comments"), self._("notes_col_math_blocks"),
             self._("notes_col_math_inline")]
        self.notes_note_table = QTableWidget(0, len(headers))
        self.notes_note_table.setHorizontalHeaderLabels(headers)
        self.notes_note_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        self.notes_note_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.notes_note_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_note_table.setSortingEnabled(True)
        overview_layout.addWidget(self.notes_note_table, stretch=1)
        self.notes_tabs.addTab(overview, self._("notes_overview_tab"))

    def _build_findings_tab(self) -> None:
        findings = QWidget()
        findings_layout = QVBoxLayout(findings)
        findings_layout.addWidget(
            QLabel(self._("notes_findings_counts_title")))
        self.notes_counts_table = self._make_pairs_table()
        findings_layout.addWidget(self.notes_counts_table)
        self.notes_findings_table = QTableWidget(0, 5)
        self.notes_findings_table.setHorizontalHeaderLabels([
            self._("notes_col_note"), self._("notes_col_line"),
            self._("notes_col_kind"), self._("notes_col_name"),
            self._("notes_col_candidates")])
        self.notes_findings_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_findings_table.setEditTriggers(
            QTableWidget.NoEditTriggers)
        self.notes_findings_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_findings_table.setSortingEnabled(True)
        findings_layout.addWidget(self.notes_findings_table, stretch=1)
        # 2.12.0: the findings rows open the note in the editor (the
        # tree's own double-click path)
        self.notes_findings_table.itemDoubleClicked.connect(
            self._on_finding_open)
        self.notes_tabs.addTab(findings, self._("notes_findings_tab"))

    def _build_tasks_tab(self) -> None:
        """The タスク tab (2.12.0): the totals and the per-note counts
        of tasks_vault.  The table carries counts and line numbers
        only - the task text never leaves the engine."""
        tasks = QWidget()
        tasks_layout = QVBoxLayout(tasks)
        tasks_layout.addWidget(QLabel(self._("notes_tasks_totals_title")))
        self.notes_tasks_totals_table = self._make_pairs_table()
        tasks_layout.addWidget(self.notes_tasks_totals_table)
        self.notes_tasks_table = QTableWidget(0, 5)
        self.notes_tasks_table.setHorizontalHeaderLabels(
            [self._("notes_col_note")]
            + [self._("notes_tasks_col_" + kind)
               for kind in sieve_notes.TASK_KINDS]
            + [self._("notes_col_line")])
        self.notes_tasks_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_tasks_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.notes_tasks_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_tasks_table.setSortingEnabled(True)
        tasks_layout.addWidget(self.notes_tasks_table, stretch=1)
        self.notes_tasks_table.itemDoubleClicked.connect(
            self._on_task_open)
        self.notes_tabs.addTab(tasks, self._("notes_tasks_tab"))

    def _build_graph_tab(self) -> None:
        graph = QWidget()
        graph_layout = QVBoxLayout(graph)
        graph_row = QHBoxLayout()
        graph_row.addWidget(QLabel(self._("notes_graph_view_label")))
        # the choices ride the engine's own constants - Tray adds no
        # word and raises no cap (§3.2-3: max_nodes stays the default)
        self.notes_view_combo = QComboBox()
        self.notes_view_combo.addItems(list(sieve_notes.GRAPH_VIEWS))
        graph_row.addWidget(self.notes_view_combo)
        graph_row.addWidget(QLabel(self._("notes_graph_format_label")))
        self.notes_fmt_combo = QComboBox()
        self.notes_fmt_combo.addItems(list(sieve_notes.GRAPH_FORMATS))
        self.notes_fmt_combo.currentTextChanged.connect(
            self._on_graph_format_changed)
        graph_row.addWidget(self.notes_fmt_combo)
        self.notes_draw_button = QPushButton(self._("notes_graph_draw"))
        icons.attach(self.notes_draw_button, "run")
        self.notes_draw_button.setToolTip(self._("notes_graph_draw_tooltip"))
        self.notes_draw_button.clicked.connect(self.run_graph)
        graph_row.addWidget(self.notes_draw_button)
        self.notes_graph_save_button = QPushButton(
            self._("notes_graph_save"))
        self.notes_graph_save_button.setToolTip(
            self._("notes_graph_save_tooltip"))
        self.notes_graph_save_button.setEnabled(False)
        self.notes_graph_save_button.clicked.connect(self.save_graph)
        graph_row.addWidget(self.notes_graph_save_button)
        graph_row.addStretch(1)
        graph_layout.addLayout(graph_row)

        self.notes_graph_stack = QStackedWidget()
        self.notes_svg_widget = QSvgWidget()
        self.notes_graph_text = QPlainTextEdit()
        self.notes_graph_text.setReadOnly(True)
        self.notes_graph_text.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.notes_graph_text.setPlaceholderText(
            self._("notes_graph_placeholder"))
        self.notes_graph_stack.addWidget(self.notes_svg_widget)
        self.notes_graph_stack.addWidget(self.notes_graph_text)
        self.notes_graph_stack.setCurrentWidget(self.notes_svg_widget)
        graph_layout.addWidget(self.notes_graph_stack, stretch=1)
        self.notes_tabs.addTab(graph, self._("notes_graph_tab"))

    def _build_tags_tab(self) -> None:
        tags = QWidget()
        tags_layout = QVBoxLayout(tags)
        self.notes_tags_table = QTableWidget(0, 5)
        self.notes_tags_table.setHorizontalHeaderLabels([
            self._("notes_tags_col_name"), self._("notes_tags_col_notes"),
            self._("notes_tags_col_occurrences"),
            self._("notes_tags_col_inline"),
            self._("notes_tags_col_frontmatter")])
        self.notes_tags_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_tags_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.notes_tags_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_tags_table.setSortingEnabled(True)
        tags_layout.addWidget(self.notes_tags_table, stretch=1)
        self.notes_tag_totals_table = self._make_pairs_table()
        tags_layout.addWidget(self.notes_tag_totals_table)
        self.notes_tabs.addTab(tags, self._("notes_tags_tab"))

    def _build_plan_tab(self) -> None:
        plan = QWidget()
        plan_layout = QVBoxLayout(plan)
        mode_row = QHBoxLayout()
        self.notes_rules_radio = QRadioButton(self._("notes_plan_mode_rules"))
        self.notes_rules_radio.setChecked(True)
        self.notes_order_radio = QRadioButton(self._("notes_plan_mode_order"))
        mode_row.addWidget(self.notes_rules_radio)
        mode_row.addWidget(self.notes_order_radio)
        mode_row.addStretch(1)
        plan_layout.addLayout(mode_row)

        rules_row = QHBoxLayout()
        rules_row.addWidget(QLabel(self._("notes_plan_rules_label")))
        self.notes_rules_edit = QPlainTextEdit()
        self.notes_rules_edit.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.notes_rules_edit.setPlaceholderText(
            self._("notes_plan_rules_placeholder"))
        self.notes_rules_edit.setToolTip(self._("notes_plan_rules_tooltip"))
        self.notes_rules_edit.setMaximumHeight(96)
        rules_row.addWidget(self.notes_rules_edit, stretch=1)
        plan_layout.addLayout(rules_row)

        order_row = QHBoxLayout()
        order_row.addWidget(QLabel(self._("notes_plan_order_label")))
        self.notes_order_combo = QComboBox()
        # the keys ride the engine's own constant (no copy, NO-T09)
        self.notes_order_combo.addItems(list(sieve_notes.PLAN_ORDER_KEYS))
        self.notes_order_combo.setToolTip(self._("notes_plan_order_tooltip"))
        order_row.addWidget(self.notes_order_combo)
        self.notes_plan_run_button = QPushButton(self._("notes_plan_run"))
        icons.attach(self.notes_plan_run_button, "run")
        self.notes_plan_run_button.setToolTip(self._("notes_plan_run_tooltip"))
        self.notes_plan_run_button.clicked.connect(self.run_plan)
        order_row.addWidget(self.notes_plan_run_button)
        order_row.addStretch(1)
        plan_layout.addLayout(order_row)

        self.notes_plan_status = QLabel(self._("notes_plan_empty"))
        self.notes_plan_status.setWordWrap(True)
        self.notes_plan_status.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        plan_layout.addWidget(self.notes_plan_status)

        # the rules-mode results (visible after a rules run)
        self.notes_plan_rules_results = QWidget()
        rules_results_layout = QVBoxLayout(self.notes_plan_rules_results)
        rules_results_layout.setContentsMargins(0, 0, 0, 0)
        self.notes_plan_totals_table = self._make_pairs_table()
        rules_results_layout.addWidget(self.notes_plan_totals_table)
        self.notes_plan_table = QTableWidget(0, 4)
        self.notes_plan_table.setHorizontalHeaderLabels([
            self._("notes_plan_col_path"), self._("notes_plan_col_state"),
            self._("notes_plan_col_destination"),
            self._("notes_plan_col_rule")])
        self.notes_plan_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_plan_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.notes_plan_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_plan_table.setSortingEnabled(True)
        rules_results_layout.addWidget(self.notes_plan_table, stretch=1)
        self.notes_plan_transitions_title = QLabel(
            self._("notes_plan_transitions"))
        rules_results_layout.addWidget(self.notes_plan_transitions_title)
        self.notes_plan_transitions_table = self._make_pairs_table()
        rules_results_layout.addWidget(self.notes_plan_transitions_table)
        rules_results_layout.addWidget(
            QLabel(self._("notes_plan_changed_title")))
        self.notes_plan_changed_table = QTableWidget(0, 5)
        self.notes_plan_changed_table.setHorizontalHeaderLabels([
            self._("notes_plan_col_changed_note"),
            self._("notes_plan_col_changed_line"),
            self._("notes_plan_col_changed_type"),
            self._("notes_plan_col_changed_from"),
            self._("notes_plan_col_changed_to")])
        self.notes_plan_changed_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_plan_changed_table.setEditTriggers(
            QTableWidget.NoEditTriggers)
        self.notes_plan_changed_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        rules_results_layout.addWidget(self.notes_plan_changed_table)
        links_row = QHBoxLayout()
        links_row.addWidget(QLabel(self._("notes_plan_links_before")))
        self.notes_plan_links_before_table = self._make_pairs_table()
        links_row.addWidget(self.notes_plan_links_before_table)
        links_row.addWidget(QLabel(self._("notes_plan_links_after")))
        self.notes_plan_links_after_table = self._make_pairs_table()
        links_row.addWidget(self.notes_plan_links_after_table)
        rules_results_layout.addLayout(links_row)
        plan_layout.addWidget(self.notes_plan_rules_results, stretch=1)

        # the order-mode results (visible after an order run)
        self.notes_plan_order_results = QWidget()
        order_results_layout = QVBoxLayout(self.notes_plan_order_results)
        order_results_layout.setContentsMargins(0, 0, 0, 0)
        self.notes_plan_order_table = QTableWidget(0, 4)
        self.notes_plan_order_table.setHorizontalHeaderLabels([
            self._("notes_plan_order_col_folder"),
            self._("notes_plan_order_col_rank"),
            self._("notes_col_path"),
            self._("notes_plan_order_col_value")])
        self.notes_plan_order_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.notes_plan_order_table.setEditTriggers(
            QTableWidget.NoEditTriggers)
        self.notes_plan_order_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.notes_plan_order_table.setSortingEnabled(True)
        order_results_layout.addWidget(self.notes_plan_order_table, stretch=1)
        self.notes_plan_unresolved_label = QLabel("")
        order_results_layout.addWidget(self.notes_plan_unresolved_label)
        plan_layout.addWidget(self.notes_plan_order_results, stretch=1)

        # the verbatim display of an engine error dict (invalid_option)
        self.notes_plan_raw = QPlainTextEdit()
        self.notes_plan_raw.setReadOnly(True)
        self.notes_plan_raw.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        plan_layout.addWidget(self.notes_plan_raw, stretch=1)
        self.notes_plan_raw.setVisible(False)

        self.notes_plan_rules_results.setVisible(True)
        self.notes_plan_order_results.setVisible(False)
        self.notes_tabs.addTab(plan, self._("notes_plan_tab"))

    # ------------------------------------------------------------------
    # the folder picker + the runs (outside the UI thread, the Cohort
    # page's pattern)
    # ------------------------------------------------------------------

    def choose_vault(self):
        d = QFileDialog.getExistingDirectory(
            self, self._("notes_input_label"))
        if d:
            self.notes_input_edit.setText(d)

    def choose_note_file(self):
        """2.9.0: the ファイルを選ぶ lane - the picked note file's
        parent folder becomes the observation target (the observation
        itself still waits for the run button).  A folder that holds
        more entries than the cap asks once first; a decline changes
        nothing."""
        path, _ = QFileDialog.getOpenFileName(
            self, self._("notes_choose_file_dialog"), "",
            self._("editor_open_file_filter"))
        if not path:
            return
        path = Path(path)
        if not path.is_file():
            return
        parent = path.parent
        _counted, exceeded = editor.count_entries_capped(parent)
        if exceeded and not self._ask_continue(
                self._("folder_entries_title"),
                self._("folder_entries_confirm")):
            return
        self.notes_input_edit.setText(str(parent))

    def _ask_continue(self, title, text):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Ok
                               | QMessageBox.StandardButton.Cancel)
        box.exec()
        return box.result() == QMessageBox.StandardButton.Ok

    def _start_notes_worker(self, worker: NotesWorker):
        """The common thread wiring (the Cohort page's run_cohort
        shape): one observation at a time, the page never blocks.  The
        run buttons come back while the previous thread is still
        winding down (the quit delivery is queued behind the fill), so
        a run that starts inside that window stops the leaving thread
        and waits for it instead of silently dropping the run."""
        try:
            running = self._notes_thread is not None and \
                self._notes_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            # the buttons are disabled while a run is in flight, so
            # from the page this window is the ms-scale teardown only;
            # the cap is a safety net for a worker stuck mid-engine
            self._notes_thread.quit()
            if not self._notes_thread.wait(5000):
                return
        self._set_running(True)
        self._notes_thread = QThread(self)
        self._notes_worker = worker
        worker.moveToThread(self._notes_thread)
        self._notes_thread.started.connect(worker.run)
        worker.progress.connect(self._on_notes_progress)
        worker.finished.connect(self._on_notes_finished)
        worker.failed.connect(self._on_notes_failed)
        worker.finished.connect(self._notes_thread.quit)
        worker.failed.connect(self._notes_thread.quit)
        self._notes_thread.finished.connect(self._notes_thread.deleteLater)
        self._notes_thread.start()

    def _set_running(self, running: bool):
        self.notes_run_button.setEnabled(not running)
        self.notes_draw_button.setEnabled(not running)
        self.notes_plan_run_button.setEnabled(not running)
        self.notes_progress.setVisible(running)

    def run_observe(self):
        vault = self.notes_input_edit.text()
        if not vault:
            return
        # 2.12.0: the diagnose checks ride the checkboxes (default off
        # keeps the plain run); the words ride the engine's own
        # DIAGNOSE_CHECKS list at call time (no word copy in Tray).
        # v2.18.0: the aliases resolution rides its own checkbox.  The
        # keys list is the typed text split on commas, empty items
        # dropped
        checks = notes_check_words({
            word: cb.isChecked()
            for word, cb in self._notes_check_cbs.items()})
        require_keys = tuple(
            part.strip() for part in
            self.notes_require_keys_edit.text().split(",")
            if part.strip())
        self._start_notes_worker(NotesWorker(
            Path(vault), "observe",
            include_hidden_dirs=self.notes_hidden_cb.isChecked(),
            checks=checks, require_keys=require_keys,
            aliases=self.notes_aliases_cb.isChecked()))

    def run_graph(self):
        vault = self.notes_input_edit.text()
        if not vault:
            return
        self.notes_graph_save_button.setEnabled(False)
        self._start_notes_worker(NotesWorker(
            Path(vault), "graph",
            include_hidden_dirs=self.notes_hidden_cb.isChecked(),
            view=self.notes_view_combo.currentText(),
            fmt=self.notes_fmt_combo.currentText(),
            aliases=self.notes_aliases_cb.isChecked()))

    def run_plan(self):
        vault = self.notes_input_edit.text()
        if not vault:
            return
        if self.notes_order_radio.isChecked():
            rules_text = None
            order = self.notes_order_combo.currentText()
        else:
            # the rules text goes to the engine as it is typed - an
            # empty editor is the engine's verdict (invalid_option),
            # not a page decision
            rules_text = self.notes_rules_edit.toPlainText()
            order = None
        self._start_notes_worker(NotesWorker(
            Path(vault), "plan",
            include_hidden_dirs=self.notes_hidden_cb.isChecked(),
            rules_text=rules_text, order=order))

    def _on_notes_progress(self, step: str):
        # the engine's own command words, as-is
        self.notes_status_label.setText(step)

    def _on_notes_failed(self, message: str):
        self._set_running(False)
        self.notes_status_label.setText(message)

    def _on_notes_finished(self, payload):
        job, result = payload
        self._set_running(False)
        self.notes_status_label.setText("")
        if job == "observe":
            self._fill_observe(result)
        elif job == "graph":
            self._fill_graph(result)
        elif job == "plan":
            self._fill_plan(result)

    # ------------------------------------------------------------------
    # the fills (every value a verbatim piece of the engine's return)
    # ------------------------------------------------------------------

    def _fill_observe(self, result: dict):
        index = result["index"]
        self._fill_pairs_table(
            self.notes_totals_table,
            notes_overview_totals_rows(index))
        rows = notes_overview_note_rows(index)
        self.notes_note_table.setSortingEnabled(False)
        self.notes_note_table.setRowCount(len(rows))
        keys = ["path"] + ["state_" + w for w in sieve_notes.LINK_STATES] + \
            ["type_" + w for w in sieve_notes.LINK_TYPES] + \
            ["backlinks", "collapsed_blocks", "comments",
             "math_blocks", "math_inline"]
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                cell = QTableWidgetItem(str(row[key]))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_note_table.setItem(r, c, cell)
        self.notes_note_table.setSortingEnabled(True)

        findings = notes_findings_model(
            result["diagnose"], index)
        counts = findings["counts"]
        # of the engine's own kinds, only the words this diagnose call
        # reports: a kind the call does not examine must not read as a
        # checked zero (the markdown kinds come back when the call
        # passes the markdown checks)
        self._fill_pairs_table(
            self.notes_counts_table,
            [("notes_kind_" + w, counts[w])
             for w in sieve_notes.FINDING_KINDS if w in counts])
        frows = findings["rows"]
        self.notes_findings_table.setSortingEnabled(False)
        self.notes_findings_table.setRowCount(len(frows))
        for r, row in enumerate(frows):
            values = [row["note"], str(row["line"] if row["line"]
                                       is not None else ""),
                      row["kind"],
                      notes_finding_name_cell(row) or "",
                      ", ".join(row["candidates"])
                      if row["candidates"] else ""]
            for c, value in enumerate(values):
                cell = QTableWidgetItem("" if value is None else str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_findings_table.setItem(r, c, cell)
            if row["note"]:
                # the double-click jump rides the row's own data: the
                # note path and the line (a line of 0 means the top)
                self.notes_findings_table.item(r, 0).setData(
                    Qt.ItemDataRole.UserRole,
                    (row["note"], max(1, int(row["line"] or 0))))
        self.notes_findings_table.setSortingEnabled(True)
        self._fill_tasks(result["tasks"])

        tags = notes_tag_model(result["tags"])
        trows = tags["rows"]
        self.notes_tags_table.setSortingEnabled(False)
        self.notes_tags_table.setRowCount(len(trows))
        tkeys = ["name", "notes", "occurrences", "inline", "frontmatter"]
        for r, row in enumerate(trows):
            for c, key in enumerate(tkeys):
                cell = QTableWidgetItem(str(row[key]))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_tags_table.setItem(r, c, cell)
        self.notes_tags_table.setSortingEnabled(True)
        self._fill_pairs_table(self.notes_tag_totals_table, tags["totals"])
        self._fill_tasks(result["tasks"])

    def _fill_tasks(self, tasks_result: dict):
        """The タスク tab (2.12.0): the totals and the per-note rows of
        tasks_vault through the model - counts and line numbers only."""
        tasks = notes_tasks_model(tasks_result)
        if tasks.get("error") is not None:
            self._fill_pairs_table(self.notes_tasks_totals_table, [])
            self.notes_tasks_table.setRowCount(0)
            return
        self._fill_pairs_table(self.notes_tasks_totals_table,
                               tasks["totals"])
        rows = tasks["rows"]
        self.notes_tasks_table.setSortingEnabled(False)
        self.notes_tasks_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [row["note"], row["open"], row["done"],
                      row["other"], row["lines"]]
            for c, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_tasks_table.setItem(r, c, cell)
            if row["note"]:
                self.notes_tasks_table.item(r, 0).setData(
                    Qt.ItemDataRole.UserRole, (row["note"], 1))
        self.notes_tasks_table.setSortingEnabled(True)

    def _emit_open_note(self, data):
        vault = self.notes_input_edit.text().strip()
        self.open_note_requested.emit(vault, str(data[0]), int(data[1]))

    def _on_finding_open(self, item):
        # QTableWidget's itemDoubleClicked carries the item only; the
        # jump data rides the row's first cell
        if item is None:
            return
        first = self.notes_findings_table.item(item.row(), 0)
        data = first.data(Qt.ItemDataRole.UserRole) if first else None
        if data:
            self._emit_open_note(data)

    def _on_task_open(self, item):
        if item is None:
            return
        first = self.notes_tasks_table.item(item.row(), 0)
        data = first.data(Qt.ItemDataRole.UserRole) if first else None
        if data:
            self._emit_open_note(data)

    def _on_graph_format_changed(self, fmt: str):
        # svg renders in the svg widget; the text formats (json / dot /
        # mermaid) show the output string as-is
        self.notes_graph_stack.setCurrentWidget(
            self.notes_svg_widget if fmt == "svg"
            else self.notes_graph_text)

    def _fill_graph(self, result: dict):
        out = notes_graph_output(result)
        self._notes_graph_output_text = None
        self._notes_graph_error = None
        if "error" in out:
            # the engine error dict (too_many_nodes), as-is
            self._notes_graph_error = out["error"]
            self.notes_graph_stack.setCurrentWidget(self.notes_graph_text)
            self.notes_graph_text.setPlainText(
                json.dumps(out["error"], ensure_ascii=False, indent=2))
            return
        text = out["output_text"] or ""
        self._notes_graph_output_text = text
        if self.notes_fmt_combo.currentText() == "svg":
            self.notes_graph_stack.setCurrentWidget(self.notes_svg_widget)
            self.notes_svg_widget.load(QByteArray(text.encode("utf-8")))
        else:
            self.notes_graph_stack.setCurrentWidget(self.notes_graph_text)
            self.notes_graph_text.setPlainText(text)
        self.notes_graph_save_button.setEnabled(True)

    def save_graph(self):
        if self._notes_graph_output_text is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, self._("notes_graph_save"))
        if not path:
            return
        # the engine's output string, byte for byte
        Path(path).write_bytes(
            self._notes_graph_output_text.encode("utf-8"))

    def _fill_plan(self, result: dict):
        model = notes_plan_model(result)
        self.notes_plan_raw.setVisible(False)
        self.notes_plan_status.setVisible(True)
        self.notes_plan_rules_results.setVisible(False)
        self.notes_plan_order_results.setVisible(False)
        if model["mode"] == "error":
            self.notes_plan_status.setText(self._("notes_verbatim_label"))
            self.notes_plan_raw.setPlainText(
                json.dumps(model["error"], ensure_ascii=False, indent=2))
            self.notes_plan_raw.setVisible(True)
            return
        if model["mode"] == "order":
            self.notes_plan_status.setVisible(False)
            self.notes_plan_order_results.setVisible(True)
            rows = model["rows"]
            self.notes_plan_order_table.setSortingEnabled(False)
            self.notes_plan_order_table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                values = [row["folder"], str(row["rank"]), row["path"],
                          str(row["value"])]
                for c, value in enumerate(values):
                    cell = QTableWidgetItem(str(value))
                    cell.setFlags(cell.flags()
                                  & ~Qt.ItemFlag.ItemIsEditable)
                    self.notes_plan_order_table.setItem(r, c, cell)
            self.notes_plan_order_table.setSortingEnabled(True)
            self.notes_plan_unresolved_label.setText(
                self._("notes_plan_unresolved")
                + f": {model['unresolved_lines']}")
            return
        # rules mode
        self.notes_plan_status.setVisible(False)
        self.notes_plan_rules_results.setVisible(True)
        self._fill_pairs_table(self.notes_plan_totals_table,
                               model["totals"])
        rows = model["rows"]
        self.notes_plan_table.setSortingEnabled(False)
        self.notes_plan_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [row["path"], row["state"], row["destination"] or "",
                      row["rule"] or ""]
            for c, value in enumerate(values):
                cell = QTableWidgetItem("" if value is None else str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_plan_table.setItem(r, c, cell)
        self.notes_plan_table.setSortingEnabled(True)
        transitions = model["transitions"]
        self._fill_pairs_table(
            self.notes_plan_transitions_table,
            [(word, transitions[word]) for word in transitions])
        changed = model["changed_rows"]
        self.notes_plan_changed_table.setRowCount(len(changed))
        for r, row in enumerate(changed):
            values = [row["note"], str(row["line"]), row["link_type"],
                      row["from"] or "", row["to"] or ""]
            for c, value in enumerate(values):
                cell = QTableWidgetItem("" if value is None else str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.notes_plan_changed_table.setItem(r, c, cell)
        # the before/after link-state counts ride the engine's
        # LINK_STATES words
        for table, key in ((self.notes_plan_links_before_table,
                            "links_before"),
                           (self.notes_plan_links_after_table,
                            "links_after")):
            counts = model[key]
            self._fill_pairs_table(
                table,
                [(("notes_link_state_" + w) if w in counts else w,
                  counts[w]) for w in sieve_notes.LINK_STATES])

    def shutdown_thread(self):
        """closeEvent help: wind the background observation down before
        the window tears the thread reference apart (the same pattern
        as the scan / sanitize / crowd / cohort threads)."""
        try:
            running = self._notes_thread is not None and \
                self._notes_thread.isRunning()
        except RuntimeError:
            return  # the wrapper's object is already gone
        if running:
            self._notes_thread.quit()
            self._notes_thread.wait(5000)


# ===========================================================================
# 2.8.0 (the editor page): write a note, save it, never lose it.
# The writes ride the sieve_notes save core only; the recovery drafts
# ride write_recovery outside the vault; the tray never opens a file
# for writing itself.  The undo history, the IME and the find
# ride the Qt standard features - nothing is rebuilt
# here, and no WYSIWYG view exists.
# ===========================================================================


class EditorIndexWorker(QObject):
    """build_vault_index / rebuild on a worker thread (the request
    ): the screen shows 準備中 and stays responsive while
    the index is prepared or rebuilt.  The worker reads no widget and
    writes nothing to disk."""

    progress = Signal(str)
    finished = Signal(object)   # (job, VaultIndex)
    failed = Signal(str)

    def __init__(self, vault, job="build", index=None):
        super().__init__()
        self.vault = vault
        self.job = job            # "build" | "rebuild"
        self.index = index

    def run(self):
        try:
            self.progress.emit(self.job)
            if self.job == "build":
                index = sieve_notes.build_vault_index(self.vault)
            elif self.job == "rebuild":
                self.index.rebuild()
                index = self.index
            else:
                raise ValueError(f"unknown editor job: {self.job}")
            self.finished.emit((self.job, index))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class PropsCompletionWorker(QObject):
    """The property panel's completion lane (2.40.0): the vault's
    property inventory and the definition file, read on a worker
    thread and handed back as the completion model the rows draw
    with.  Nothing is written."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, vault):
        super().__init__()
        self.vault = vault

    def run(self):
        try:
            inventory = properties_model.read_inventory(self.vault)
            definition, _error = properties_model.read_definition(self.vault)
            self.finished.emit(
                properties_model.completion_model(inventory, definition))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class PropsFindingsWorker(QObject):
    """The property panel's findings lane (2.40.0): the engine's
    property findings over the vault (the definition file rides the
    same read), narrowed to the note the panel shows.  Nothing is
    written."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, vault, relpath):
        super().__init__()
        self.vault = vault
        self.relpath = relpath

    def run(self):
        try:
            result = sieve_notes.diagnose_vault(self.vault,
                                                properties=True)
            findings = [f for f in result.get("findings") or []
                        if f.get("note") == self.relpath
                        and str(f.get("kind", "")).startswith("property_")]
            self.finished.emit(findings)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class PropsPanelWorker(QObject):
    """The property panel's one lane (2.41.0, run 51352633350): the
    vault's inventory + definition (the completion job) and the open
    note's property findings (the findings job) run on this single
    worker, one job at a time.  The page used to ride two lanes here -
    the completion lane and the findings lane beside the index lane -
    and the three-thread page died on the ubuntu runner with a native
    crash pages after the property panel's own test (exit -11, the
    faulting thread inside the interpreter's attribute machinery on a
    lane's thread; this tree reproduces the same bus error when a test
    repeats the three-lane page, and the one- and two-lane shapes run
    clean).  The page therefore keeps the index lane's own thread count:
    one index lane, one property lane, the jobs queued on the lane."""

    finished = Signal(object)   # {"job": ..., "payload"/"error"}
    failed = Signal(object)

    def __init__(self, vault, job, relpath=None):
        super().__init__()
        self.vault = vault
        self.job = job            # "completion" | "findings"
        self.relpath = relpath

    def run(self):
        try:
            if self.job == "completion":
                inventory = properties_model.read_inventory(self.vault)
                definition, _error = properties_model.read_definition(
                    self.vault)
                payload = properties_model.completion_model(
                    inventory, definition)
                self.finished.emit({"job": self.job,
                                    "payload": payload})
            elif self.job == "findings":
                result = sieve_notes.diagnose_vault(self.vault,
                                                    properties=True)
                findings = [f for f in result.get("findings") or []
                            if f.get("note") == self.relpath
                            and str(f.get("kind", ""))
                            .startswith("property_")]
                self.finished.emit({"job": self.job, "payload": findings})
            else:
                raise ValueError(f"unknown property job: {self.job}")
        except Exception as e:
            self.failed.emit({"job": self.job,
                              "error": f"{type(e).__name__}: {e}"})


def _write_svg_file(path, svg):
    """One figure's SVG to the picked place (2.41.0's save line): the
    utf-8 text outside every vault.  True when the file landed, False
    when the place refused - the caller carries the quiet wording."""
    try:
        Path(path).write_text(svg, encoding="utf-8")
        return True
    except OSError:
        return False


def _attach_diagram_counts(extra, vault, result, epub_path=None):
    """The 2.41.0 failed-diagram counts of one export run: the covered
    notes come off the return value alone (the one note's path, the
    site's file list, the book's own chapter listing), the counts ride
    the engine's own diagnose findings (the mermaid check) filtered to
    them.  A call without the diagrams choice, a refused run and a
    scan failure all leave the return untouched (the rows stay out).
    Runs on the worker thread only - the scan reads the vault and the
    engine, never a widget."""
    try:
        if not isinstance(extra, dict) or not extra.get("diagrams"):
            return
        if not isinstance(result, dict) or result.get("error") is not None:
            return
        covered = diagrams_model.covered_note_rels(vault, result,
                                                   epub_path=epub_path)
        if not covered:
            return
        counts = diagrams_model.diagram_export_counts(vault, covered)
        if counts is not None:
            result["diagram_counts"] = counts
    except Exception:
        pass


class PreviewWorker(QObject):
    """render_preview on a worker thread (2.10.0): the screen never
    waits on the rendering, the pane keeps its last document until the
    new one lands.  The worker touches no widget and writes nothing to
    disk - the render is the pure function, the link states arrive
    already resolved, and the payload carries the thread it ran in so
    the structure stays checkable."""

    progress = Signal(str)
    finished = Signal(object)   # (relpath, text, result, thread ident)
    failed = Signal(str)

    def __init__(self, relpath, text, link_states, *, math=False,
                 footnotes=False, theme=None, lang="ja", scale=1.0,
                 math_unicode_only=False):
        super().__init__()
        self.relpath = relpath
        self.text = text
        self.link_states = link_states
        self.math = bool(math)
        # v2.23.0: the footnote draw choice - the pane shows the
        # engine's own footnote HTML, verbatim
        self.footnotes = bool(footnotes)
        # v2.24.0: the preview theme - the engine's own word (dark when
        # the application draws dark), None keeps the light bytes
        self.theme = theme
        # v2.41.0: the screen's own language (the engine's fixed words
        # ride it) and the screen's own scale (the figure images carry
        # the canvas size through it)
        self.lang = lang
        self.scale = float(scale)
        # v2.41.0: the surface's own math mode - the MathML-less
        # surface keeps the Unicode pass only (the verbatim elements
        # stay verbatim)
        self.math_unicode_only = bool(math_unicode_only)

    def run(self):
        try:
            self.progress.emit("preview")
            out = editor.render_preview(self.text, self.link_states,
                                        math=self.math,
                                        footnotes=self.footnotes,
                                        theme=self.theme,
                                        lang=self.lang,
                                        scale=self.scale,
                                        math_unicode_only=self.math_unicode_only)
            self.finished.emit((self.relpath, self.text, out,
                                threading.get_ident()))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class RenameWorker(QObject):
    """The note rename (plan / execute), the undo, the HTML export and
    the browser check on a worker thread (2.12.0; the NotesWorker
    pattern: the engine calls can take up to seconds on a large vault,
    so the editor page never runs them on the UI thread).  The
    arguments are captured at start - the worker reads none of the
    widgets.  The writes are the engine's own: the rename splices the
    note bytes and writes the undo log at the path the page hands over
    (the tray's store folder, outside every vault), the export writes
    the engine's own HTML file, and the browser check writes the
    engine's own MathML HTML file into the tray's store folder the
    page hands over."""

    progress = Signal(str)
    finished = Signal(object)   # (job, engine return dict)
    failed = Signal(str)

    def __init__(self, vault, job, *, path=None, new_name=None,
                 undo_log_path=None, log_path=None, note=None,
                 out_dir=None, on_exists="error", extra=None):
        super().__init__()
        self.vault = vault
        self.job = job  # "preview" | "execute" | "undo" | "export" |
        #                 "browser_check"
        self.path = path
        self.new_name = new_name
        self.undo_log_path = undo_log_path
        self.log_path = log_path
        self.note = note
        self.out_dir = out_dir
        self.on_exists = on_exists
        self.extra = dict(extra) if extra else {}

    def run(self):
        try:
            self.progress.emit(self.job)
            if self.job == "preview":
                result = sieve_notes.rename_vault(
                    self.vault, self.path, self.new_name, execute=False)
            elif self.job == "execute":
                result = sieve_notes.rename_vault(
                    self.vault, self.path, self.new_name, execute=True,
                    undo_log_path=self.undo_log_path)
            elif self.job == "undo":
                result = sieve_notes.undo_apply_log(self.log_path)
            elif self.job in ("export", "browser_check"):
                result = sieve_notes.export_html(
                    self.vault, self.note, self.out_dir,
                    on_exists=self.on_exists, **self.extra)
                _attach_diagram_counts(self.extra, self.vault, result)
            else:
                raise ValueError(f"unknown editor job: {self.job}")
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class ExportWorker(QObject):
    """The 2.13.0 vault export on a worker thread (the PackWorker
    pattern: export_vault walks the vault and writes the site, which
    can take seconds, so the page never runs it on the UI thread).
    The arguments are captured at start - the worker reads none of the
    widgets.  The writes are the engine's own: the preview writes into
    the temporary folder the page hands over, the export writes into
    the folder the page picked.  The whole-vault selection hands the
    engine no roots (the engine's own default hop and direction)."""

    progress = Signal(str)
    finished = Signal(object)   # (job, engine return dict)
    failed = Signal(str)

    def __init__(self, vault, job, *, out_dir=None, roots=None, hops=1,
                 direction="out", lang="ja", include_frontmatter=False,
                 copy_attachments=True, on_exists="error", extra=None):
        super().__init__()
        self.vault = vault
        self.job = job  # "preview" | "export"
        self.out_dir = out_dir
        self.roots = roots
        self.hops = hops
        self.direction = direction
        self.lang = lang
        self.include_frontmatter = include_frontmatter
        self.copy_attachments = copy_attachments
        self.on_exists = on_exists
        # v2.15.0: the two checkboxes' engine arguments, assembled by
        # the pure layer (both off hands no argument at all)
        self.extra = dict(extra) if extra else {}

    def run(self):
        try:
            self.progress.emit(self.job)
            if self.roots is None:
                result = sieve_notes.export_vault(
                    self.vault, self.out_dir, lang=self.lang,
                    include_frontmatter=self.include_frontmatter,
                    copy_attachments=self.copy_attachments,
                    on_exists=self.on_exists, **self.extra)
            else:
                result = sieve_notes.export_vault(
                    self.vault, self.out_dir, roots=self.roots,
                    hops=self.hops, direction=self.direction,
                    lang=self.lang,
                    include_frontmatter=self.include_frontmatter,
                    copy_attachments=self.copy_attachments,
                    on_exists=self.on_exists, **self.extra)
            _attach_diagram_counts(self.extra, self.vault, result)
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class SlidesWorker(QObject):
    """The 2.16.0 slide-deck export on a worker thread (the ExportWorker
    pattern: export_slides renders one note as a slide deck, which can
    take a moment, so the page never runs it on the UI thread).  The
    arguments are captured at start - the worker reads none of the
    widgets.  The writes are the engine's own: the browser check writes
    into the tray's own store folder, the export writes into the folder
    the page picked."""

    progress = Signal(str)
    finished = Signal(object)   # (job, engine return dict)
    failed = Signal(str)

    def __init__(self, vault, job, *, note, out_dir,
                 split="hr", lang="ja", copy_attachments=True,
                 on_exists="error", extra=None):
        super().__init__()
        self.vault = vault
        self.job = job  # "browser_check" | "export"
        self.note = note
        self.out_dir = out_dir
        self.split = split
        self.lang = lang
        self.copy_attachments = copy_attachments
        self.on_exists = on_exists
        # v2.18.0: the theme / aliases / speaker-notes arguments,
        # assembled by the pure layer (the defaults hand no argument)
        self.extra = dict(extra) if extra else {}

    def run(self):
        try:
            self.progress.emit(self.job)
            result = sieve_notes.export_slides(
                self.vault, self.note, self.out_dir,
                split=self.split, lang=self.lang,
                copy_attachments=self.copy_attachments,
                on_exists=self.on_exists, **self.extra)
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class EpubWorker(QObject):
    """The 2.19.0 electronic book export on a worker thread (the
    ExportWorker pattern: export_epub renders the selection into one
    .epub book, which can take seconds, so the page never runs it on
    the UI thread).  The arguments are captured at start - the worker
    reads none of the widgets.  The writes are the engine's own: the
    check writes into the temporary folder the page hands over, the
    export writes into the file the page picked.  The whole-vault
    selection hands the engine no roots (the engine's own default hop
    and direction)."""

    progress = Signal(str)
    finished = Signal(object)   # (job, engine return dict)
    failed = Signal(str)

    def __init__(self, vault, job, *, out_path, roots=None, hops=1,
                 direction="both", lang="ja",
                 include_frontmatter=False, on_exists="error",
                 extra=None):
        super().__init__()
        self.vault = vault
        self.job = job  # "epub_preview" | "epub_export"
        self.out_path = out_path
        self.roots = roots
        self.hops = hops
        self.direction = direction
        self.lang = lang
        self.include_frontmatter = include_frontmatter
        self.on_exists = on_exists
        # v2.19.0: the book's own choices (the math render, the alias
        # resolution, the title), assembled by the pure layer - every
        # off or empty choice hands no argument, the site-only choices
        # never ride the book call
        self.extra = dict(extra) if extra else {}

    def run(self):
        try:
            self.progress.emit(self.job)
            if self.roots is None:
                result = sieve_notes.export_epub(
                    self.vault, self.out_path, lang=self.lang,
                    include_frontmatter=self.include_frontmatter,
                    on_exists=self.on_exists, **self.extra)
            else:
                result = sieve_notes.export_epub(
                    self.vault, self.out_path, roots=self.roots,
                    hops=self.hops, direction=self.direction,
                    lang=self.lang,
                    include_frontmatter=self.include_frontmatter,
                    on_exists=self.on_exists, **self.extra)
            _attach_diagram_counts(self.extra, self.vault, result,
                                   epub_path=self.out_path)
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class AttachmentsWorker(QObject):
    """The 2.14.0 attachments observation on a worker thread (the
    NotesWorker pattern: attachments_vault walks the vault and hashes
    every attachment, which can take seconds, so the page never runs it
    on the UI thread).  The argument is captured at start - the worker
    reads none of the widgets, the engine's own defaults ride the call
    (the request pins them), and nothing here writes to disk."""

    progress = Signal(str)
    finished = Signal(object)   # (job, engine return dict)
    failed = Signal(str)

    def __init__(self, vault, job="observe"):
        super().__init__()
        self.vault = vault
        self.job = job

    def run(self):
        try:
            self.progress.emit(self.job)
            result = sieve_notes.attachments_vault(self.vault)
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class ConvertWorker(QObject):
    """The 2.13.0 editor conversion on a worker thread: the pure text
    conversion can take a moment on a large note, so the page never
    runs it on the UI thread.  The text is captured at start - the
    worker reads none of the widgets, and nothing here writes to disk.
    The round-trip check rides the same worker: the result converts
    back with the engine's other direction, the equal-value verdict
    keeps the engine's own ROUND_TRIP_RESULTS word."""

    progress = Signal(str)
    finished = Signal(object)   # the engine return dict + the verdict
    failed = Signal(str)

    def __init__(self, text, to):
        super().__init__()
        self.text = text
        self.to = to

    def run(self):
        try:
            self.progress.emit(self.to)
            result = sieve_notes.convert_text(self.text, self.to)
            if result.get("error") is None:
                back = sieve_notes.convert_text(
                    result.get("output_text") or "",
                    convert_model.reverse_dialect(self.to))
                matches = back.get("output_text") == self.text
                result = dict(result)
                result["round_trip"] = \
                    convert_model.round_trip_word(matches)
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class _InvisibleMarker(QSyntaxHighlighter):
    """The 2.24.0 full-width-space marks.  Qt's own space and tab
    symbols do not cover U+3000 (measured on PySide6 6.12.1), so the
    marker paints the full-width cells with a light wash while the
    choice is on - a display-only wash over the buffer's own
    characters, the text never moves."""

    def __init__(self, document):
        super().__init__(document)
        self.marked_on = False
        self._color = "#aab2bd"

    def set_marked(self, on):
        self.marked_on = bool(on)
        self.rehighlight()

    def set_color(self, color):
        self._color = color
        if self.marked_on:
            self.rehighlight()

    def highlightBlock(self, text):  # noqa: N802 - Qt naming
        if not self.marked_on:
            return
        fmt = QTextCharFormat()
        fmt.setBackground(QColor(self._color))
        start = 0
        while True:
            i = text.find("\u3000", start)
            if i < 0:
                return
            self.setFormat(i, 1, fmt)
            start = i + 1


class _FoldGutter(QWidget):
    """The 2.25.0 fold marks: a narrow column beside the line numbers
    that shows a mark on every heading line - ▸ above a section that
    can fold, ▾ above a folded one.  A click on the mark folds or
    unfolds that section; the display only, the note's own characters
    never move."""

    def __init__(self, editor_widget):
        super().__init__(editor_widget)
        self._editor = editor_widget
        self.setFixedWidth(FOLD_MARK_WIDTH)

    def mousePressEvent(self, event):  # noqa: N802 - Qt naming
        if event.button() == Qt.MouseButton.LeftButton:
            self._editor.toggle_fold_at(event.position().y())

    def paintEvent(self, event):  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor("#f5f6f8"))
        sections = self._editor.fold_sections
        if not sections:
            return
        own = {line for line, _end in sections}
        folded = self._editor.folded_lines
        editor_widget = self._editor
        block = editor_widget.firstVisibleBlock()
        top = round(editor_widget.blockBoundingGeometry(block)
                    .translated(editor_widget.contentOffset()).top())
        while block.isValid() and top <= event.rect().bottom():
            height = round(editor_widget.blockBoundingRect(block).height())
            if block.isVisible() and block.blockNumber() in own:
                mark = "\u25be" if block.blockNumber() in folded \
                    else "\u25b8"
                painter.drawText(0, top, self.width(), height,
                                 Qt.AlignmentFlag.AlignCenter, mark)
            block = block.next()
            top += height


class _BookmarkGutter(QWidget):
    """The 2.26.0 bookmark marks: a narrow column left of the line
    numbers that shows a filled round mark on every bookmarked line.
    The marks live in the tab's own state (never saved, gone when the
    tab closes or the note reopens), the column exists while the tab
    holds marks and the note's characters never move."""

    def __init__(self, editor_widget):
        super().__init__(editor_widget)
        self._editor = editor_widget
        self.setFixedWidth(editor.BOOKMARK_MARK_WIDTH)

    def paintEvent(self, event):  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor("#f5f6f8"))
        marks = self._editor.bookmarks
        if not marks:
            return
        color = editor.editor_theme_colors(
            self._editor.editor_scheme)["bookmark_mark"]
        painter.setPen(QColor(color))
        editor_widget = self._editor
        block = editor_widget.firstVisibleBlock()
        top = round(editor_widget.blockBoundingGeometry(block)
                    .translated(editor_widget.contentOffset()).top())
        while block.isValid() and top <= event.rect().bottom():
            height = round(editor_widget.blockBoundingRect(block).height())
            if block.isVisible() and (block.blockNumber() + 1) in marks:
                painter.drawText(0, top, self.width(), height,
                                 Qt.AlignmentFlag.AlignCenter, "\u25cf")
            block = block.next()
            top += height


class _SplitEditor(QPlainTextEdit):
    """The split pane's editor: the very document the chosen tab holds
    (the typing lands in both panes, the undo stack stays one), its
    own cursor and its own scroll.  The composing flag keeps the
    2.25.0 line operations out of the way during an IME conversion -
    the same gate the tab editors carry."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.composing = False
        self.page = None

    def inputMethodEvent(self, event):  # noqa: N802 - Qt naming
        self.composing = bool(event.preeditString())
        super().inputMethodEvent(event)


class _NoteEditor(QPlainTextEdit):
    """One tab's editor: the standard QPlainTextEdit (undo, redo, IME,
    find all ride the Qt standard features) plus the optional
    line-number area and the per-tab bookkeeping the page needs (the
    opened dict verbatim, the sha256 the saves compare against, the
    change counter the recovery decision hands to the engine)."""

    def __init__(self, relpath, opened, parent=None):
        super().__init__(parent)
        self.relpath = relpath
        self.opened = opened          # the open_note return, verbatim
        self.sha256 = opened.get("sha256")
        self.change_count = 0         # since the last recovery write
        self.last_change_monotonic = 0.0
        self.line_numbers_on = False
        # 2.24.0: the editor basics (the page wires the stored choices
        # in; the defaults keep the previous behavior exactly)
        self.current_line_on = True   # the caret line's band
        self.invisible_marks_on = False   # the space / newline symbols
        self.list_continue_on = True  # the Enter continuation
        self.auto_bracket_on = False  # the auto-close pairs
        self.editor_scheme = "light"  # the colors the widget draws with
        self.pending_save = {}        # the save choices waiting for the save
        # 2.10.0: the page wires its completion controller and itself
        # in (the keys, the Ctrl+click and the context menu ride them);
        # the link states cache the page refreshes on every change
        self.page = None
        self.page_completion = None
        self.composing = False        # an IME conversion is in flight
        self.link_states = None       # the resolve_note result, verbatim
        # 2.25.0: the heading folds (the display only - the sections
        # ride the pure layer, the folded set holds the heading lines,
        # and a reopened note starts fully expanded)
        self.fold_sections = []       # [(line, end_line)] of the headings
        self.folded_lines = set()     # the folded headings' own lines
        self._fold_gutter = _FoldGutter(self)
        self._fold_gutter.setVisible(False)
        # 2.26.0: the bookmarks (the tab's own display state - an
        # ascending tuple of 1-based line numbers, never saved, and a
        # reopened note starts without them; the column shows a mark
        # per marked line while the set is not empty)
        self.bookmarks = ()
        self._bookmark_prev_text = None   # the line-shift diff reads it
        self._bookmark_gutter = _BookmarkGutter(self)
        self._bookmark_gutter.setVisible(False)
        self._ln_area = QWidget(self)
        self.blockCountChanged.connect(self._update_ln_width)
        self.updateRequest.connect(self._update_ln_area)
        self.updateRequest.connect(self._update_fold_area)
        self.updateRequest.connect(self._update_bookmark_area)
        self._update_ln_width(0)
        # 2.24.0: the caret band and the bracket pair ride
        # ExtraSelection; the full-width spaces ride their own marker
        self._invisible_marker = _InvisibleMarker(self.document())
        self.cursorPositionChanged.connect(self._refresh_extra_selections)
        self.textChanged.connect(self._refresh_extra_selections)

    # -- the line-number area (the Qt standard recipe) ------------------

    def _ln_area_width(self):
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 8 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_ln_width(self, _count):
        """The left margins ride one calculation: the line numbers, the
        2.25.0 fold gutter and the 2.26.0 bookmark column share the
        viewport's left edge."""
        ln = self._ln_area_width() if self.line_numbers_on else 0
        fold = FOLD_MARK_WIDTH if self.fold_sections else 0
        bm = editor.BOOKMARK_MARK_WIDTH if self.bookmarks else 0
        self.setViewportMargins(ln + fold + bm, 0, 0, 0)

    def _update_ln_area(self, rect, dy):
        if self.line_numbers_on:
            if dy:
                self._ln_area.scroll(0, dy)
            else:
                self._ln_area.update(0, rect.y(), self._ln_area.width(),
                                     rect.height())
            if rect.contains(self.viewport().rect()):
                self._update_ln_width(0)

    def _update_fold_area(self, rect, dy):
        """The fold marks follow the scroll the same way the line
        numbers do (no marks when the note has no headings)."""
        if self.fold_sections:
            if dy:
                self._fold_gutter.scroll(0, dy)
            else:
                self._fold_gutter.update(
                    0, rect.y(), self._fold_gutter.width(), rect.height())

    def _update_bookmark_area(self, rect, dy):
        """The bookmark marks follow the scroll the same way the line
        numbers and the fold marks do (no marks, no column)."""
        if self.bookmarks:
            if dy:
                self._bookmark_gutter.scroll(0, dy)
            else:
                self._bookmark_gutter.update(
                    0, rect.y(), self._bookmark_gutter.width(),
                    rect.height())

    def _sync_fold_gutter(self):
        """The gutter's geometry and visibility follow the sections and
        the line numbers (the gutter sits beside the numbers, right of
        the 2.26.0 bookmark column, at the viewport's left edge when
        both are empty)."""
        cr = self.contentsRect()
        bm = editor.BOOKMARK_MARK_WIDTH if self.bookmarks else 0
        ln = self._ln_area_width() if self.line_numbers_on else 0
        has = bool(self.fold_sections)
        self._fold_gutter.setVisible(has)
        self._fold_gutter.setGeometry(
            cr.left() + bm + ln, cr.top(), FOLD_MARK_WIDTH, cr.height())
        self._update_ln_width(0)

    def _sync_bookmark_gutter(self):
        """The bookmark column's geometry and visibility follow the
        tab's marks: the column sits left of the line numbers (which
        shift right while the column is on) and an empty set leaves
        the layout exactly as it was."""
        has = bool(self.bookmarks)
        self._bookmark_gutter.setVisible(has)
        cr = self.contentsRect()
        bm = editor.BOOKMARK_MARK_WIDTH if has else 0
        self._bookmark_gutter.setGeometry(
            cr.left(), cr.top(), editor.BOOKMARK_MARK_WIDTH, cr.height())
        ln = self._ln_area_width() if self.line_numbers_on else 0
        self._ln_area.setGeometry(
            cr.left() + bm, cr.top(), ln, cr.height())
        self._sync_fold_gutter()
        self._update_ln_width(0)

    def toggle_fold_at(self, y):
        """A click on the mark: fold or unfold the section the mark's
        line owns (the heading's line stays; the body to the end_line
        hides or shows)."""
        block = self._block_at(y)
        if block is None:
            return
        no = block.blockNumber()
        if any(line == no for line, _end in self.fold_sections):
            if no in self.folded_lines:
                self.folded_lines.discard(no)
            else:
                self.folded_lines.add(no)
            if self.page is not None:
                self.page._apply_folds(self)

    def _block_at(self, y):
        """The block that owns the viewport-relative ``y``, or None."""
        block = self.firstVisibleBlock()
        top = round(self.blockBoundingGeometry(block)
                    .translated(self.contentOffset()).top())
        while block.isValid() and top <= y:
            height = round(self.blockBoundingRect(block).height())
            if block.isVisible() and top <= y < top + height:
                return block
            block = block.next()
            top += height
        return None

    def resizeEvent(self, event):  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        cr = self.contentsRect()
        bm = editor.BOOKMARK_MARK_WIDTH if self.bookmarks else 0
        ln = self._ln_area_width() if self.line_numbers_on else 0
        self._ln_area.setGeometry(
            cr.left() + bm, cr.top(),
            ln if self.line_numbers_on else 0, cr.height())
        self._sync_fold_gutter()

    def paint_ln_area(self, event):
        painter = QPainter(self._ln_area)
        painter.fillRect(event.rect(), QColor("#f5f6f8"))
        block = self.firstVisibleBlock()
        no = block.blockNumber()
        top = round(self.blockBoundingGeometry(block)
                    .translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.drawText(0, top, self._ln_area.width() - 4,
                                 self.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight,
                                 str(no + 1))
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            no += 1

    @property
    def read_only_note(self):
        return self.opened.get("mode") == "read_only"

    # ------------------------------------------------------------------
    # 2.10.0: the completion context, the IME gate, the link clicks and
    # the link actions of the context menu.  The keys, the mouse and the
    # menu keep the Qt standard behavior whenever no link work applies.
    # ------------------------------------------------------------------

    def inputMethodEvent(self, event):  # noqa: N802 - Qt naming
        """The IME gate: the completion stays closed while a conversion
        is in flight and reopens after the commit - the preedit string
        tells the two states apart, and the popup closes the moment
        the conversion starts.  The 2.24.0 commit aid: a finished
        conversion that committed exactly one bracket character still
        closes the pair (the composing guard covers the in-flight
        keys; a commit is the conversion's end)."""
        self.composing = bool(event.preeditString())
        if self.composing:
            if self.page_completion is not None:
                self.page_completion.hide(self)
            word_completion = getattr(self, "page_word_completion", None)
            if word_completion is not None:
                word_completion.hide(self)
        super().inputMethodEvent(event)
        if not self.composing and self.auto_bracket_on:
            commit = event.commitString()
            if len(commit) == 1:
                self._aid_committed_bracket(commit)

    def link_context(self):
        """The completion context at the caret: ``None`` when the caret
        is not inside an unclosed ``[[`` (or sits in inline code or in
        an unclosed code fence), else ``{"bracket_pos", "note_query",
        "heading_query"}`` - ``heading_query`` is ``None`` in the note
        mode, the text after ``#`` in the heading mode.  Line-scoped:
        the walk never crosses a line break."""
        cursor = self.textCursor()
        block_text = cursor.block().text()
        if block_text.lstrip().startswith("```"):
            return None
        # an unclosed fence above the caret keeps the completion off
        fences = 0
        walk = self.document().firstBlock()
        while walk.isValid() and walk.blockNumber() < cursor.blockNumber():
            if walk.text().lstrip().startswith("```"):
                fences += 1
            walk = walk.next()
        if fences % 2 == 1:
            return None
        col = cursor.columnNumber()
        prefix = block_text[:col]
        if prefix.count("`") % 2 == 1:
            return None  # inside an open inline code span
        idx = prefix.rfind("[[")
        while idx >= 0:
            if "]]" not in prefix[idx + 2:]:
                break
            idx = prefix.rfind("[[", 0, idx)
        if idx < 0:
            return None
        if prefix[idx:].count("`") % 2 == 1:
            return None
        query = prefix[idx + 2:]
        note_query, _sep, heading_query = query.partition("#")
        return {"bracket_pos": cursor.position() - len(query),
                "note_query": note_query,
                "heading_query": heading_query if _sep else None}

    def completion_rect(self):
        """The caret's bottom-left corner in the editor's own
        coordinates (the popup anchors there)."""
        rect = self.cursorRect()
        return self.viewport().mapToParent(rect.bottomLeft())

    def keyPressEvent(self, event):  # noqa: N802 - Qt naming
        if self.composing:
            # the IME owns the keys while a conversion is in flight -
            # the 2.24.0 aids stay out of the way entirely
            super().keyPressEvent(event)
            return
        word_completion = getattr(self, "page_word_completion", None)
        if word_completion is not None \
                and word_completion.handle_key(self, event):
            return
        if self.page_completion is not None \
                and self.page_completion.handle_key(self, event):
            return
        if self._input_aid_key(event):
            return
        super().keyPressEvent(event)

    # ------------------------------------------------------------------
    # 2.24.0: the typing aids and the caret decorations.  The decisions
    # ride the pure layer; the keys and the events only carry them, and
    # every aid edit is one undo step (beginEditBlock / endEditBlock).
    # ------------------------------------------------------------------

    def _input_aid_key(self, event):
        """One key against the two aids: the Enter continuation and the
        auto-close pairs.  True when an aid took the key, False keeps
        the Qt standard behavior."""
        key = event.key()
        modifiers = event.modifiers()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.list_continue_on \
                    and not (modifiers & Qt.KeyboardModifier.ShiftModifier) \
                    and not self.textCursor().hasSelection():
                return self._continue_list_at_caret()
            return False
        if not self.auto_bracket_on:
            return False
        text = event.text()
        if not text or len(text) != 1:
            return False
        cursor = self.textCursor()
        selected = cursor.selectedText().replace("\u2029", "\n") \
            if cursor.hasSelection() else ""
        after = ""
        if not cursor.hasSelection():
            col = cursor.positionInBlock()
            block_text = cursor.block().text()
            after = block_text[col] if col < len(block_text) else ""
        action = editor.auto_bracket_action(text, selected=selected,
                                            after=after)
        if action is None:
            return False
        kind = action[0]
        if kind == "insert":
            cursor.beginEditBlock()
            cursor.insertText(action[1])
            cursor.endEditBlock()
            back = self.textCursor()
            back.setPosition(back.position() - 1)
            self.setTextCursor(back)   # the caret lands between the pair
            return True
        if kind == "overtype":
            cursor.movePosition(QTextCursor.MoveOperation.Right,
                                QTextCursor.MoveMode.MoveAnchor)
            self.setTextCursor(cursor)   # over the standing closer
            return True
        # the wrap: the selection gains the pair, the inner text stays
        # selected (one undo step)
        opener, closer = action[1], action[2]
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        cursor.beginEditBlock()
        cursor.clearSelection()
        cursor.setPosition(end)
        cursor.insertText(closer)
        cursor.setPosition(start)
        cursor.insertText(opener)
        cursor.endEditBlock()
        inner = self.textCursor()
        inner.setPosition(start + len(opener))
        inner.setPosition(end + len(opener),
                          QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(inner)
        return True

    def _continue_list_at_caret(self):
        """The Enter continuation: the pure decision rides, the edit is
        one undo step.  An empty item loses its mark and breaks the
        line; anything else keeps the Qt newline."""
        cursor = self.textCursor()
        decision = editor.continue_list(cursor.block().text(),
                                        cursor.positionInBlock())
        if decision is None:
            return False
        cursor.beginEditBlock()
        if decision[0] == "insert":
            cursor.insertText(decision[1])
        else:
            start, end = decision[1]
            block_start = cursor.block().position()
            cursor.setPosition(block_start + start)
            cursor.setPosition(block_start + end,
                               QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            cursor.insertText("\n")
        cursor.endEditBlock()
        return True

    def _aid_committed_bracket(self, ch):
        """The committed one-character bracket of a finished IME
        conversion: the same pair decision rides after the commit (the
        conversion is over - the composing guard never applies).  The
        closer lands with the caret between, the way the key aid
        lands it."""
        cursor = self.textCursor()
        if ch in editor.BRACKET_PAIRS:
            cursor.beginEditBlock()
            cursor.insertText(editor.BRACKET_PAIRS[ch])
            cursor.endEditBlock()
            back = self.textCursor()
            back.setPosition(back.position() - 1)
            self.setTextCursor(back)
            return
        for _opener, closer in editor.BRACKET_PAIRS.items():
            if closer == ch:
                col = cursor.positionInBlock()
                block_text = cursor.block().text()
                if col < len(block_text) and block_text[col] == ch:
                    # the committed closer sits before the standing one
                    # - the pair never doubles (one undo step)
                    cursor.beginEditBlock()
                    cursor.movePosition(QTextCursor.MoveOperation.Left,
                                        QTextCursor.MoveMode.KeepAnchor)
                    cursor.removeSelectedText()
                    cursor.movePosition(QTextCursor.MoveOperation.Right,
                                        QTextCursor.MoveMode.MoveAnchor)
                    cursor.endEditBlock()
                    self.setTextCursor(cursor)
                return

    def _refresh_extra_selections(self):
        """The 2.24.0 caret band and the bracket pair - both ride
        ExtraSelection, both read the colors of the widget's own
        scheme."""
        colors = editor.editor_theme_colors(self.editor_scheme)
        sels = []
        if self.current_line_on:
            sel = QTextEdit.ExtraSelection()
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            sel.format.setBackground(QColor(colors["current_line"]))
            sel.format.setProperty(
                QTextCharFormat.Property.FullWidthSelection, True)
            sels.append(sel)
        pair = editor.match_bracket(self.toPlainText(),
                                    self.textCursor().position())
        if pair:
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(colors["bracket_fg"]))
            fmt.setBackground(QColor(colors["bracket_bg"]))
            for pos in pair:
                sel = QTextEdit.ExtraSelection()
                cur = self.textCursor()
                cur.setPosition(pos)
                cur.setPosition(pos + 1, QTextCursor.MoveMode.KeepAnchor)
                sel.cursor = cur
                sel.format = fmt
                sels.append(sel)
        self.setExtraSelections(sels)

    def apply_invisible_marks(self, on):
        """The 2.24.0 space and newline symbols: the document's own
        text option carries Qt's two flags, the full-width spaces ride
        the marker highlighter (the flags do not draw them, measured).
        The buffer's characters never move."""
        self.invisible_marks_on = bool(on)
        opt = self.document().defaultTextOption()
        show = (QTextOption.Flag.ShowTabsAndSpaces
                | QTextOption.Flag.ShowLineAndParagraphSeparators)
        opt.setFlags(opt.flags() | show if on else opt.flags() & ~show)
        self.document().setDefaultTextOption(opt)
        self._invisible_marker.set_marked(on)

    def set_editor_scheme(self, scheme):
        """The colors follow the appearance choice: the band, the
        bracket pair, the marks and the color coding repaint."""
        self.editor_scheme = scheme
        colors = editor.editor_theme_colors(scheme)
        self._invisible_marker.set_color(colors["invisible_mark"])
        highlighter = getattr(self, "highlighter", None)
        if highlighter is not None:
            highlighter.set_scheme(scheme)
        self._refresh_extra_selections()

    def mousePressEvent(self, ev):  # noqa: N802 - Qt naming
        # the Ctrl/Cmd+click on a link moves to its note; every other
        # click keeps the standard behavior
        if ev.button() == Qt.MouseButton.LeftButton \
                and ev.modifiers() & Qt.KeyboardModifier.ControlModifier \
                and self.page is not None:
            position = (ev.position().toPoint()
                        if hasattr(ev, "position") else ev.pos())
            if self.page.open_link_at(
                    self, self.cursorForPosition(position)):
                return
        super().mousePressEvent(ev)

    def contextMenuEvent(self, event):  # noqa: N802 - Qt naming
        """The standard context menu, with the link actions on top when
        the cursor sits on a ``[[link]]`` (the standard entries and the
        wording stay exactly as they were)."""
        menu = self.createStandardContextMenu(event.globalPos())
        if self.page is not None:
            cursor = self.cursorForPosition(event.pos())
            first = menu.actions()[0] if menu.actions() else None
            for action in reversed(self.page.link_menu_actions(self,
                                                              cursor)):
                if first is None:
                    menu.addAction(action)
                else:
                    menu.insertAction(first, action)
        menu.exec(event.globalPos())


class _EditorHighlighter(QSyntaxHighlighter):
    """The five-kind color coding from the engine's block tree
: the coloring of one line is a pure function of the kind
    the engine gave that line - the same body colors the same way,
    with no clock and no randomness."""

    KIND_STYLES = {
        # kind -> (foreground, bold, italic, background)
        "heading": (None, True, False, None),
        "code": ("#44506a", False, False, "#f3f4f6"),
        "quote": ("#5c6673", False, True, None),
        "list_item": ("#33517a", False, False, None),
        "frontmatter": ("#8a9099", False, False, None),
    }

    def __init__(self, document):
        super().__init__(document)
        self._spans = []          # [(start, end, kind)] 1-based inclusive
        self._formats = {}
        for kind, (fg, bold, italic, bg) in self.KIND_STYLES.items():
            fmt = QTextCharFormat()
            if fg:
                fmt.setForeground(QColor(fg))
            if bg:
                fmt.setBackground(QColor(bg))
            if bold:
                fmt.setFontWeight(QFont.Weight.Bold)
            if italic:
                fmt.setFontItalic(True)
            self._formats[kind] = fmt

    def set_spans(self, spans):
        self._spans = list(spans)
        self.rehighlight()

    def set_scheme(self, scheme):
        """The 2.24.0 colors of one scheme: the five kinds rebuild
        their formats from the pure color set and the blocks repaint."""
        colors = editor.editor_theme_colors(scheme)["kinds"]
        self._formats = {}
        for kind, (fg, bold, italic, bg) in colors.items():
            fmt = QTextCharFormat()
            if fg:
                fmt.setForeground(QColor(fg))
            if bg:
                fmt.setBackground(QColor(bg))
            if bold:
                fmt.setFontWeight(QFont.Weight.Bold)
            if italic:
                fmt.setFontItalic(True)
            self._formats[kind] = fmt
        self.rehighlight()

    def kind_of_line(self, line_no):
        for start, end, kind in self._spans:
            if start <= line_no <= end:
                return kind
        return None

    def highlightBlock(self, text):  # noqa: N802 - Qt naming
        no = self.currentBlock().blockNumber() + 1
        kind = self.kind_of_line(no)
        if kind:
            self.setFormat(0, len(text), self._formats[kind])


class _RecoveryDialog(QDialog):
    """The page-open recovery dialog: the leftover
    drafts, each with its note name and the base_unchanged mark; the
    choices are 復元する and 捨てる (the checked rows).  Closing the
    dialog keeps the drafts for the next open."""

    def __init__(self, rows, tr_fn, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr_fn("editor_recovery_title"))
        layout = QVBoxLayout(self)
        text = QLabel(tr_fn("editor_recovery_text"))
        text.setWordWrap(True)
        layout.addWidget(text)
        self._checks = []
        for row in rows:
            box = QCheckBox(row["relpath"])
            box.setChecked(True)
            if not row.get("base_unchanged", False):
                box.setText(box.text() + " - "
                            + tr_fn("editor_recovery_base_changed"))
            layout.addWidget(box)
            self._checks.append((box, row))
        buttons = QHBoxLayout()
        restore_btn = QPushButton(tr_fn("editor_recovery_restore"))
        restore_btn.clicked.connect(self.accept)
        discard_btn = QPushButton(tr_fn("editor_recovery_discard"))
        discard_btn.clicked.connect(self._discard)
        buttons.addStretch(1)
        buttons.addWidget(restore_btn)
        buttons.addWidget(discard_btn)
        layout.addLayout(buttons)
        self.chosen_rows = []

    def accept(self):  # noqa: N802 - Qt naming
        if getattr(self, "_mode", None) is None:
            self._mode = "restore"
        self.chosen_rows = [row for box, row in self._checks
                            if box.isChecked()]
        super().accept()

    def _discard(self):
        self._mode = "discard"
        self.chosen_rows = [row for box, row in self._checks
                            if box.isChecked()]
        super().accept()

    @property
    def mode(self):
        return getattr(self, "_mode", "restore")


class _NewNoteDialog(QDialog):
    """The 新規ノート dialog: the note name (a
    folder-prefixed path is fine), the bundled template choice and the
    template's own ask fields.  The verdict words come back from
    create_note; the dialog displays the matching line and keeps the
    entry open."""

    def __init__(self, template_specs, tr_fn, parent=None):
        super().__init__(parent)
        self._tr = tr_fn
        self.setWindowTitle(tr_fn("editor_new_note_title"))
        self.result_row = None
        form = QFormLayout(self)
        self.name_edit = QLineEdit()
        form.addRow(tr_fn("editor_new_note_name_label"), self.name_edit)
        name_hint = QLabel(tr_fn("editor_new_note_name_hint"))
        name_hint.setWordWrap(True)
        name_hint.setStyleSheet("color: #6b7480;")
        form.addRow(name_hint)
        self.template_combo = QComboBox()
        for filename, title_key in template_specs:
            self.template_combo.addItem(tr_fn(title_key), filename)
        form.addRow(tr_fn("editor_new_note_template_label"),
                    self.template_combo)
        # the ask fields of the chosen template (shown/hidden on change)
        self._ask_holder = QWidget()
        self._ask_layout = QFormLayout(self._ask_holder)
        self._ask_layout.setContentsMargins(0, 0, 0, 0)
        self._ask_edits = {}
        form.addRow(self._ask_holder)
        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)
        form.addRow(self.message_label)
        buttons = QDialogButtonBox()
        create_btn = buttons.addButton(
            tr_fn("editor_new_note_create"), QDialogButtonBox.AcceptRole)
        buttons.addButton(QDialogButtonBox.Cancel)
        create_btn.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.template_combo.currentIndexChanged.connect(
            self._sync_ask_fields)
        self._sync_ask_fields()

    def _sync_ask_fields(self, _index=0):
        while self._ask_layout.count():
            item = self._ask_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._ask_edits = {}
        filename = self.template_combo.currentData()
        if not filename:
            return
        template = self._templates.get(filename) \
            if hasattr(self, "_templates") else None
        if template is None:
            return
        for inner, _placeholder in editor.template_asks(template):
            label = QLabel(self._tr("editor_ask_label", prompt=inner))
            edit = QLineEdit()
            hint = QLabel(self._tr("editor_ask_hint"))
            hint.setStyleSheet("color: #6b7480;")
            self._ask_layout.addRow(label, edit)
            self._ask_layout.addRow(hint)
            self._ask_edits[inner] = edit

    def attach_templates(self, templates: dict):
        """The bundled template texts by filename (read once by the
        page; the dialog never touches the disk)."""
        self._templates = templates
        self._sync_ask_fields()

    def name_text(self):
        return self.name_edit.text().strip()

    def template_filename(self):
        return self.template_combo.currentData()

    def ask_answers(self):
        return {inner: edit.text() for inner, edit in
                self._ask_edits.items()}


class _SnippetAddDialog(QDialog):
    """The 2.26.0 add-a-snippet form: the name and the body (the name
    joins the list only when it is new - a name the built-ins or the
    user's own snippets already carry is refused and the form stays
    open)."""

    def __init__(self, taken_names, tr_fn, parent=None):
        super().__init__(parent)
        self._tr = tr_fn
        self._taken = set(taken_names)
        self.setWindowTitle(tr_fn("editor_snippet_add_title"))
        form = QFormLayout(self)
        self.name_edit = QLineEdit()
        form.addRow(tr_fn("editor_snippet_name_label"), self.name_edit)
        self.body_edit = QPlainTextEdit()
        form.addRow(tr_fn("editor_snippet_body_label"), self.body_edit)
        hint = QLabel(tr_fn("editor_snippet_symbols_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #6b7480;")
        form.addRow(hint)
        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)
        self.message_label.setStyleSheet("color: #a03030;")
        form.addRow(self.message_label)
        buttons = QDialogButtonBox()
        ok_btn = buttons.addButton(QDialogButtonBox.Ok)
        buttons.addButton(QDialogButtonBox.Cancel)
        ok_btn.setDefault(True)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def _on_accept(self):
        name = self.name_edit.text().strip()
        if not name:
            self.message_label.setText(self._tr("editor_snippet_name_needed"))
            return
        if name in self._taken:
            self.message_label.setText(self._tr("editor_snippet_duplicate"))
            return
        self.accept()

    def values(self):
        return {"name": self.name_edit.text().strip(),
                "body": self.body_edit.toPlainText()}


class _SnippetDialog(QDialog):
    """The 2.26.0 snippet list: the built-ins first, then the user's
    own (name and body pairs in the settings store), the filter box
    keeps the partial case-insensitive matches in the list's own
    order, and the chosen snippet inserts at the caret.  The add and
    the delete ride this dialog; the built-ins never leave."""

    def __init__(self, page, parent=None):
        super().__init__(parent)
        self._page = page
        self.setWindowTitle(page._("editor_snippet_title"))
        self.chosen_body = None
        layout = QVBoxLayout(self)
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(
            page._("editor_snippet_filter"))
        self.filter_edit.setClearButtonEnabled(True)
        layout.addWidget(self.filter_edit)
        self.list = QListWidget(self)
        self.list.itemDoubleClicked.connect(
            lambda _item: self._accept_choice())
        layout.addWidget(self.list, 1)
        self.message_label = QLabel("")
        self.message_label.setStyleSheet("color: #a03030;")
        layout.addWidget(self.message_label)
        buttons = QDialogButtonBox()
        self.add_btn = buttons.addButton(page._("editor_snippet_add"),
                                         QDialogButtonBox.ActionRole)
        self.delete_btn = buttons.addButton(page._("editor_snippet_delete"),
                                            QDialogButtonBox.ActionRole)
        insert_btn = buttons.addButton(page._("editor_snippet_insert"),
                                       QDialogButtonBox.AcceptRole)
        buttons.addButton(QDialogButtonBox.Close)
        insert_btn.setDefault(True)
        buttons.accepted.connect(self._accept_choice)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.add_btn.clicked.connect(self._add_snippet)
        self.delete_btn.clicked.connect(self._delete_snippet)
        self.filter_edit.textChanged.connect(lambda _t: self._fill_list())
        self.list.itemSelectionChanged.connect(self._sync_buttons)
        self._fill_list()

    # -- the rows -------------------------------------------------------

    def _all_rows(self):
        """``[(display_name, body, is_user)]`` in the list's own order:
        the built-ins in their preset order, then the user's own in
        the stored order."""
        rows = []
        for key, body in editor.SNIPPET_PRESETS:
            rows.append((self._page._("editor_snippet_name_" + key),
                         body, False))
        for row in self._page._user_snippets:
            rows.append((row["name"], row["body"], True))
        return rows

    def _fill_list(self):
        query = self.filter_edit.text()
        rows = self._all_rows()
        kept = editor.filter_snippets([r[0] for r in rows], query)
        self.list.clear()
        for name, body, is_user in rows:
            if name not in kept:
                continue
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, body)
            item.setData(Qt.ItemDataRole.UserRole + 1, is_user)
            preview = body.split("\n")[0]
            if len(preview) > 120:
                preview = preview[:120] + "..."
            item.setToolTip(preview)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
        self._sync_buttons()

    def _sync_buttons(self):
        item = self.list.currentItem()
        self.delete_btn.setEnabled(
            item is not None
            and item.data(Qt.ItemDataRole.UserRole + 1) is True)

    def _accept_choice(self):
        item = self.list.currentItem()
        if item is None:
            return
        self.chosen_body = item.data(Qt.ItemDataRole.UserRole)
        self.accept()

    # -- the add and the delete (the user's own rows only) --------------

    def _add_snippet(self):
        taken = {name for name, _body, is_user in self._all_rows()
                 if not is_user}
        taken |= {row["name"] for row in self._page._user_snippets}
        dialog = _SnippetAddDialog(taken, self._page._, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self._page._user_snippets.append(dialog.values())
        self._page._save_user_snippets()
        self._fill_list()

    def _delete_snippet(self):
        item = self.list.currentItem()
        if item is None \
                or item.data(Qt.ItemDataRole.UserRole + 1) is not True:
            return
        name = item.text()
        self._page._user_snippets = [
            row for row in self._page._user_snippets
            if row["name"] != name]
        self._page._save_user_snippets()
        self._fill_list()


class _CompletionPopup(QWidget):
    """The completion candidate list: a frameless child of the editor
    that never takes the focus, so the keys keep flowing into the
    buffer and the controller routes the selection (Up / Down choose,
    Enter confirms, Esc closes).  The mouse chooses too, without
    moving the caret."""

    def __init__(self, editor_widget):
        super().__init__(editor_widget)
        self._editor = editor_widget
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        self.list = QListWidget(self)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        layout.addWidget(self.list)
        self.hide()

    def show_candidates(self, rows, top_left):
        """The rows (``[(display, payload)]``, already ordered) at the
        caret's corner; hidden again when nothing matches."""
        self.list.clear()
        for display, payload in rows:
            item = QListWidgetItem(display)
            item.setData(Qt.ItemDataRole.UserRole, payload)
            item.setToolTip(display)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
            row_height = max(1, self.list.sizeHintForRow(0))
            height = min(self.list.count() * row_height + 12, 220)
            self.setGeometry(top_left.x(), top_left.y() + 2,
                             max(220, min(420, self._editor.width() // 2)),
                             height)
            self.show()
            self.raise_()
        else:
            self.hide()


class _LinkCompletion:
    """The ``[[`` completion controller (2.10.0): the state rides the
    caret - the note-name candidates before ``#``, the target note's
    headings after it.  The popup opens on the buffer's text changes,
    stays closed while an IME conversion is in flight, and the confirm
    replaces the typed query with the link text through the buffer's
    own cursor (an ordinary edit, nothing written to disk)."""

    def __init__(self, page):
        self._page = page
        self._popups = {}

    def popup_for(self, editor_widget):
        popup = self._popups.get(editor_widget)
        if popup is None:
            popup = _CompletionPopup(editor_widget)
            popup.list.itemClicked.connect(
                lambda _item, w=editor_widget: self.confirm(w))
            self._popups[editor_widget] = popup
        return popup

    def hide(self, editor_widget=None):
        if editor_widget is not None:
            popup = self._popups.get(editor_widget)
            if popup is not None:
                popup.hide()
            return
        for popup in self._popups.values():
            popup.hide()

    def refresh(self, editor_widget):
        popup = self.popup_for(editor_widget)
        if editor_widget.read_only_note \
                or editor_widget.composing \
                or self._page._index is None:
            popup.hide()
            return
        context = editor_widget.link_context()
        if context is None:
            popup.hide()
            return
        rows = self._rows_for(editor_widget, context)
        if not rows:
            popup.hide()
            return
        popup.show_candidates(rows, editor_widget.completion_rect())

    def _rows_for(self, editor_widget, context):
        """``[(display, payload)]`` for the caret's context - the
        payload is the text the confirm inserts (without the leading
        ``[[``, which stays in the buffer)."""
        note_paths = self._page._index.note_paths()
        note_query = context["note_query"]
        heading_query = context["heading_query"]
        if heading_query is None:
            rows = []
            for path in editor.link_candidates(note_query, note_paths):
                text = editor.link_text_for(path, note_paths)
                rows.append((text, text + "]]"))
            return rows
        path, _ambiguous = editor.resolve_link_target(note_query,
                                                      note_paths)
        if path is None:
            return []
        text = self._page._note_text_for_headings(path)
        rows = []
        for _line, display in editor.heading_rows(text):
            if heading_query in display:
                rows.append((display,
                             editor.link_text_for(path, note_paths)
                             + "#" + display + "]]"))
        return rows

    def confirm(self, editor_widget):
        popup = self._popups.get(editor_widget)
        if popup is None or not popup.isVisible():
            return
        item = popup.list.currentItem()
        popup.hide()
        if item is None:
            return
        payload = item.data(Qt.ItemDataRole.UserRole)
        context = editor_widget.link_context()
        if context is None or not payload:
            return
        start = context["bracket_pos"]
        cursor = editor_widget.textCursor()
        cursor.setPosition(start, cursor.MoveMode.MoveAnchor)
        cursor.setPosition(editor_widget.textCursor().position(),
                           cursor.MoveMode.KeepAnchor)
        cursor.insertText(payload)

    def handle_key(self, editor_widget, event):
        popup = self._popups.get(editor_widget)
        if popup is None or not popup.isVisible():
            return False
        key = event.key()
        if key == Qt.Key.Key_Down:
            row = min(popup.list.currentRow() + 1,
                      popup.list.count() - 1)
            popup.list.setCurrentRow(row)
            return True
        if key == Qt.Key.Key_Up:
            row = max(popup.list.currentRow() - 1, 0)
            popup.list.setCurrentRow(row)
            return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.confirm(editor_widget)
            return True
        if key == Qt.Key.Key_Escape:
            popup.hide()
            return True
        return False


class _WordCompletion:
    """The 2.26.0 word completion: the Ctrl/Cmd+Space action opens the
    note's own word candidates at the caret (the list never opens on
    its own), the keys choose, Enter replaces the typed fragment with
    the word and Esc closes.  The candidates ride the pure layer; the
    typing goes on while the list is open and the list follows it."""

    def __init__(self, page):
        self._page = page
        self._popups = {}

    def popup_for(self, editor_widget):
        popup = self._popups.get(editor_widget)
        if popup is None:
            popup = _CompletionPopup(editor_widget)
            popup.list.itemClicked.connect(
                lambda _item, w=editor_widget: self.confirm(w))
            self._popups[editor_widget] = popup
        return popup

    def hide(self, editor_widget=None):
        if editor_widget is not None:
            popup = self._popups.get(editor_widget)
            if popup is not None:
                popup.hide()
            return
        for popup in self._popups.values():
            popup.hide()

    def open(self, editor_widget):
        """The action's own open: the candidates of the fragment the
        caret sits at (a read-only note, a conversion in flight or no
        candidates keep the list closed; the link list never stays
        open beside it)."""
        if editor_widget.read_only_note or editor_widget.composing:
            return
        self._page._completion.hide(editor_widget)
        popup = self.popup_for(editor_widget)
        rows = self._rows_for(editor_widget)
        if not rows:
            popup.hide()
            return
        popup.show_candidates(rows, editor_widget.completion_rect())

    def refresh(self, editor_widget):
        """The list follows the typing: the caret's fragment narrows
        the candidates (nothing left closes the list)."""
        popup = self._popups.get(editor_widget)
        if popup is None or not popup.isVisible():
            return
        rows = self._rows_for(editor_widget)
        if not rows:
            popup.hide()
            return
        popup.show_candidates(rows, editor_widget.completion_rect())

    def _rows_for(self, editor_widget):
        """``[(word, word)]`` for the fragment the caret sits at - the
        payload is the text the confirm writes over the fragment."""
        cursor = editor_widget.textCursor()
        prefix = editor.word_prefix_at(cursor.block().text(),
                                       cursor.columnNumber())
        if len(prefix) < 2:
            return []
        return [(w, w) for w in
                editor.word_candidates(editor_widget.toPlainText(), prefix)]

    def confirm(self, editor_widget):
        popup = self._popups.get(editor_widget)
        if popup is None or not popup.isVisible():
            return
        item = popup.list.currentItem()
        popup.hide()
        if item is None:
            return
        word = item.data(Qt.ItemDataRole.UserRole)
        cursor = editor_widget.textCursor()
        take = len(editor.word_prefix_at(cursor.block().text(),
                                         cursor.columnNumber()))
        if not take or not word:
            return
        caret = cursor.position()
        cursor.setPosition(caret - take, cursor.MoveMode.MoveAnchor)
        cursor.setPosition(caret, cursor.MoveMode.KeepAnchor)
        cursor.insertText(word)

    def handle_key(self, editor_widget, event):
        popup = self._popups.get(editor_widget)
        if popup is None or not popup.isVisible():
            return False
        key = event.key()
        if key == Qt.Key.Key_Down:
            row = min(popup.list.currentRow() + 1,
                      popup.list.count() - 1)
            popup.list.setCurrentRow(row)
            return True
        if key == Qt.Key.Key_Up:
            row = max(popup.list.currentRow() - 1, 0)
            popup.list.setCurrentRow(row)
            return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.confirm(editor_widget)
            return True
        if key == Qt.Key.Key_Escape:
            popup.hide()
            return True
        return False


class _PreviewListDialog(QDialog):
    """The one list a preview note row opens (2.41.0): the kinds' own
    names and the note lines, one row per item, no body text and no
    formula bodies - a click moves the editor to the line and closes
    the list."""

    item_picked = Signal(int)

    def __init__(self, title, rows, tr_fn, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(False)
        layout = QVBoxLayout(self)
        self.list = QListWidget(self)
        for name, line in rows:
            item = QListWidgetItem(tr_fn("diagram_list_item", word=name,
                                         line=int(line)))
            item.setData(Qt.ItemDataRole.UserRole, int(line))
            self.list.addItem(item)
        self.list.itemClicked.connect(
            lambda item: self._pick(int(item.data(Qt.ItemDataRole.UserRole))))
        layout.addWidget(self.list)
        close_row = QHBoxLayout()
        close_row.addStretch(1)
        close = QPushButton(tr_fn("diagram_list_close"))
        close.clicked.connect(self.close)
        close_row.addWidget(close)
        layout.addLayout(close_row)

    def _pick(self, line):
        self.item_picked.emit(line)
        self.close()


class _PreviewPane(QWidget):
    """The read-only preview pane (2.10.0; the math renders since
    2.17.0): the header (the title, the one-line notice, the update
    button, the back button in the switch mode) and the display
    surface.  The surface is the offline viewer when QtWebEngine works
    here, and it is built on the first render - the application startup
    builds nothing.  Without QtWebEngine the surface is the previous
    QTextBrowser and the scroll rides over the same way.  The surface
    loads nothing on its own: the rendered html never carries an image
    or an outside address, and a resolved link reports itself with the
    link's own entry (the ambiguous and the broken states are no
    anchors)."""

    link_activated = Signal(dict)
    refresh_requested = Signal()
    back_requested = Signal()
    # 2.41.0: the preview's own note rows (a figure's quiet list, the
    # save line and the math note) - the kind names the list, the index
    # the figure it rides (the math note carries 0)
    list_requested = Signal(str, int)

    # the offline viewer's own scheme name; the link target rides the
    # url's path (and the fragment), percent-decoded by the QUrl parse
    _VIEWER_SCHEME = "sieve-viewer"

    def __init__(self, tr_fn, parent=None, *, title_key="editor_preview_title",
                 show_buttons=True):
        super().__init__(parent)
        self._tr = tr_fn
        self._links = []
        # 2.41.0: the render's own diagram records, images and math
        # note rows (the note lists and the save read them)
        self._diagrams = []
        self._images = {}
        self._math_notes = []
        self._surface = None   # the display widget, on the first show
        self._viewer = None    # the offline viewer (QtWebEngine here)
        self.browser = None    # the QTextBrowser fallback
        # the splitter can collapse a fresh pane to zero width; the
        # preview keeps a readable floor (the header needs one too)
        self.setMinimumWidth(280)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        # 2.32.0: the header title carries the caller's key (or none, so
        # the caller drives the text); the default stays the editor's own
        self.title_label = QLabel(tr_fn(title_key) if title_key else "")
        header.addWidget(self.title_label)
        self.notice = QLabel("")
        self.notice.setStyleSheet("color: #7a5c00;")
        header.addWidget(self.notice, stretch=1)
        # the buttons stay attributes in every mode (the editor's tests
        # reach them); the manual page builds without them and hides both
        self.update_button = QPushButton(tr_fn("editor_preview_update"))
        self.update_button.clicked.connect(
            lambda: self.refresh_requested.emit())
        self.back_button = QPushButton(tr_fn("editor_preview_back"))
        self.back_button.clicked.connect(
            lambda: self.back_requested.emit())
        if not show_buttons:
            self.update_button.setVisible(False)
            self.back_button.setVisible(False)
        header.addWidget(self.update_button)
        header.addWidget(self.back_button)
        layout.addLayout(header)

    def set_title(self, text):
        """The header's title text (the manual page shows the chapter's
        title; the editor keeps its own)."""
        self.title_label.setText(text)

    def showEvent(self, event):
        """The pane's first display builds the display surface - the
        application startup builds nothing."""
        super().showEvent(event)
        self._build_surface()

    def _build_surface(self):
        """The display surface, built on the first show (never at
        startup): the offline viewer when QtWebEngine works here, the
        QTextBrowser it never reaches otherwise."""
        if self._surface is not None:
            return
        import sieve_tray_viewer
        if sieve_tray_viewer.available():
            self._viewer = sieve_tray_viewer.OfflineViewer(self)
            self._viewer.link_activated.connect(self._on_viewer_link)
            self._surface = self._viewer
        else:
            self.browser = QTextBrowser(self)
            self.browser.setOpenLinks(False)
            self.browser.setOpenExternalLinks(False)
            self.browser.anchorClicked.connect(self._on_anchor)
            self._surface = self.browser
        self.layout().addWidget(self._surface, 1)

    def set_result(self, out, fragment=None):
        self._links = list(out.get("links") or [])
        self._diagrams = list(out.get("diagrams") or [])
        self._images = dict(out.get("images") or {})
        self._math_notes = list(out.get("math_notes") or [])
        self._build_surface()
        html = out.get("html") or ""
        if self._viewer is not None:
            # 2.41.0: the figures ride data URLs (the CSP's img-src
            # allows them, the request blocker sees no request at all)
            self._viewer.set_html(
                diagrams_model.inline_images(html, self._images),
                fragment=fragment)
            return
        self._attach_browser_images()
        if fragment:
            # the anchor brings its own position up - the kept scroll
            # offset has no part in this render
            self.browser.setHtml(html)
            self.browser.scrollToAnchor(str(fragment))
            return
        bar = self.browser.verticalScrollBar()
        keep = bar.value()
        self.browser.setHtml(html)
        bar.setValue(keep)

    def _attach_browser_images(self):
        """The QTextBrowser's own image resources for the figures: the
        SVG rasterizes once per render at the size the markup names
        (the same pixels the attributes carry), the document scales
        nothing on its own."""
        from PySide6.QtCore import QByteArray, QRectF, QUrl
        from PySide6.QtGui import QImage, QPainter
        try:
            from PySide6.QtSvg import QSvgRenderer
        except Exception:
            return
        for name in sorted(self._images):
            record = next((r for r in self._diagrams
                           if r.get("name") == name), None)
            width = int((record or {}).get("width") or 0)
            height = int((record or {}).get("height") or 0)
            if width <= 0 or height <= 0:
                continue
            renderer = QSvgRenderer(
                QByteArray(self._images[name].encode("utf-8")))
            if not renderer.isValid():
                continue
            image = QImage(width, height,
                           QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            renderer.render(painter, QRectF(0.0, 0.0, float(width),
                                            float(height)))
            painter.end()
            self.browser.document().addResource(
                QTextDocument.ResourceType.ImageResource,
                QUrl(name), image)

    def diagram_svg(self, index):
        """The colored SVG text of one figure (the bytes the save
        writes), or an empty string when the figure carries none."""
        return str(self._images.get(
            diagrams_model.figure_name(int(index))) or "")

    def renders_math(self):
        """True when this render carries the engine's MathML: the math
        renders on the offline viewer only - the QTextBrowser fallback
        shows the formulas verbatim."""
        import sieve_tray_viewer
        return sieve_tray_viewer.available()

    def set_notice(self, text):
        self.notice.setText(text)

    def set_tab_mode(self, tab_mode):
        self.back_button.setVisible(bool(tab_mode))

    def _route_target(self, target):
        """The preview's own note rows (the figure's list, the save and
        the math note) leave before the link list reads - their kind
        and figure land on ``list_requested``.  True when the target
        was one of them."""
        if not target.startswith("preview-list/"):
            return False
        rest = target[len("preview-list/"):]
        kind, _sep, query = rest.partition("?")
        index = 0
        for part in query.split("&"):
            name, _s2, value = part.partition("=")
            if name == "index":
                try:
                    index = int(value)
                except ValueError:
                    index = 0
        self.list_requested.emit(kind, index)
        return True

    def _on_anchor(self, url):
        target = url.toString()
        if target.startswith(self._VIEWER_SCHEME + "://"):
            parsed = QUrl(target)
            target = parsed.path()
            if target.startswith("/"):
                target = target[1:]
            if parsed.query():
                target = target + "?" + parsed.query()
            if parsed.fragment():
                target = target + "#" + parsed.fragment()
        if self._route_target(target):
            return
        for link in self._links:
            if link.get("target") == target \
                    and link.get("state") == STATE_RESOLVED:
                self.link_activated.emit(dict(link))
                return
        # an anchor the link list does not hold is not navigable

    def _on_viewer_link(self, url_text):
        """The offline viewer's link signal: the scheme rides off and
        the percent-encoding is decoded (the Japanese names and the #
        fragments ride the target; the browser may canonicalize the
        viewer's own load path into the host form, the QUrl parse reads
        both), then the target matches the rendered link list - one
        resolved match emits the same entry the anchor path emits,
        anything else stays."""
        url = QUrl(url_text)
        if url.scheme() != self._VIEWER_SCHEME:
            return
        target = url.path()
        if target.startswith("/"):
            target = target[1:]
        if url.query():
            target = target + "?" + url.query()
        if url.fragment():
            target = target + "#" + url.fragment()
        if self._route_target(target):
            return
        for link in self._links:
            if link.get("target") == target \
                    and link.get("state") == STATE_RESOLVED:
                self.link_activated.emit(dict(link))
                return
        # a target the link list does not hold is not navigable


class PackPage(QScrollArea):
    """The 2.11.0 materials page: builds the materials text a note
    vault yields for an AI request (sieve_notes.pack_vault), shows the
    body, the per-note list, the totals and the four-word inspection,
    and saves the text plus the receipt on the explicit save click
    only.  The reproduce check re-runs pack_verify on the saved
    receipt.  The vault is only read; the automatic lanes (clipboard,
    files) never run on their own - every write rides one pressed
    button."""

    # the last build's receipt, for the reply check page (2.11.0: the
    # reply check reads the receipt of the pack made just before it)
    receipt_ready = Signal(str, object)

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        # the same page shape as NotesPage: a scroll area with the
        # Ignored policy so the layout can shrink with the sidebar
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the vault input row (the notes shape: the drop delivery
        # fills pack_vault_edit through _FOLDER_INPUT_FIELDS)
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("pack_vault_label")), 0, 0)
        self.pack_vault_edit = QLineEdit()
        self.pack_vault_edit.setReadOnly(True)
        self.pack_vault_edit.setPlaceholderText(
            self._("pack_vault_placeholder"))
        self.pack_vault_edit.setToolTip(self._("pack_vault_tooltip"))
        pack_browse = QPushButton(self._("browse_folder"))
        icons.attach(pack_browse, "open")
        pack_browse.clicked.connect(self.choose_vault)
        grid.addWidget(self.pack_vault_edit, 0, 1)
        grid.addWidget(pack_browse, 0, 2)
        layout.addLayout(grid)

        # -- the starting notes (one per line)
        layout.addWidget(QLabel(self._("pack_roots_label")))
        self.pack_roots_edit = QPlainTextEdit()
        self.pack_roots_edit.setPlaceholderText(
            self._("pack_roots_placeholder"))
        self.pack_roots_edit.setMaximumHeight(72)
        layout.addWidget(self.pack_roots_edit)

        # -- the selection parameters (the choices ride the engine's
        # own constants - Tray adds no word)
        params = QGridLayout()
        params.addWidget(QLabel(self._("pack_hops_label")), 0, 0)
        self.pack_hops_spin = QSpinBox()
        self.pack_hops_spin.setRange(0, 99)
        self.pack_hops_spin.setToolTip(self._("pack_hops_tooltip"))
        params.addWidget(self.pack_hops_spin, 0, 1)
        params.addWidget(QLabel(self._("pack_direction_label")), 0, 2)
        self.pack_direction_combo = QComboBox()
        self.pack_direction_combo.addItems(
            list(sieve_notes.PACK_DIRECTIONS))
        params.addWidget(self.pack_direction_combo, 0, 3)
        params.addWidget(QLabel(self._("pack_granularity_label")), 0, 4)
        self.pack_granularity_combo = QComboBox()
        self.pack_granularity_combo.addItems(
            list(sieve_notes.PACK_GRANULARITIES))
        params.addWidget(self.pack_granularity_combo, 0, 5)
        params.addWidget(QLabel(self._("pack_template_label")), 1, 0)
        self.pack_template_combo = QComboBox()
        # the template list is the engine's own (list_templates, the
        # names only; the None entry is the page's own "no template")
        self.pack_template_combo.addItem(self._("pack_template_none"), "")
        for tpl in sieve_notes.list_templates():
            self.pack_template_combo.addItem(str(tpl.get("name")),
                                             str(tpl.get("name")))
        self.pack_template_combo.setToolTip(self._("pack_template_tooltip"))
        self.pack_template_combo.currentIndexChanged.connect(
            self._on_template_changed)
        params.addWidget(self.pack_template_combo, 1, 1, 1, 2)
        params.addWidget(QLabel(self._("pack_budget_label")), 1, 3)
        self.pack_budget_spin = QSpinBox()
        self.pack_budget_spin.setRange(0, 1000000)
        params.addWidget(self.pack_budget_spin, 1, 4)
        params.addWidget(QLabel(self._("pack_goal_label")), 2, 0)
        self.pack_goal_edit = QLineEdit()
        self.pack_goal_edit.setPlaceholderText(
            self._("pack_goal_placeholder"))
        params.addWidget(self.pack_goal_edit, 2, 1, 1, 2)
        params.addWidget(QLabel(self._("pack_constraints_label")), 2, 3)
        self.pack_constraints_edit = QLineEdit()
        self.pack_constraints_edit.setPlaceholderText(
            self._("pack_constraints_placeholder"))
        params.addWidget(self.pack_constraints_edit, 2, 4, 1, 2)
        self.pack_diet_cb = QCheckBox(self._("pack_diet_cb"))
        params.addWidget(self.pack_diet_cb, 3, 0, 1, 3)
        # v2.18.0: the aliases resolution (default off) - the argument
        # rides the build only
        self.pack_aliases_cb = QCheckBox(self._("aliases_resolve_cb"))
        self.pack_aliases_cb.setToolTip(self._("aliases_resolve_tooltip"))
        params.addWidget(self.pack_aliases_cb, 3, 3, 1, 3)
        params.setColumnStretch(5, 1)
        layout.addLayout(params)

        # -- v2.20.0: the shared selection parts (the connected
        # component, the where predicates and the exclude paths) - the
        # same parts the export page uses.  The choices ride the
        # settings (the pack page's own keys, separate from the export
        # page's).  The where hint carries the engine's own
        # PLAN_PREDICATES word list in one sentence.
        self.pack_component_cb = QCheckBox(
            self._("selection_component_cb"))
        self.pack_component_cb.setToolTip(
            self._("selection_component_tooltip"))
        layout.addWidget(self.pack_component_cb)
        layout.addWidget(QLabel(self._("selection_where_label")))
        self.pack_where_edit = QPlainTextEdit()
        self.pack_where_edit.setPlaceholderText(
            self._("selection_where_placeholder"))
        self.pack_where_edit.setToolTip(self._("selection_where_tooltip"))
        self.pack_where_edit.setMaximumHeight(72)
        layout.addWidget(self.pack_where_edit)
        self.pack_where_hint_label = QLabel(
            self._("selection_where_hint",
                   words=", ".join(selection_model.predicate_words())))
        self.pack_where_hint_label.setWordWrap(True)
        self.pack_where_hint_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.pack_where_hint_label)
        layout.addWidget(QLabel(self._("selection_exclude_label")))
        self.pack_exclude_edit = QPlainTextEdit()
        self.pack_exclude_edit.setPlaceholderText(
            self._("selection_exclude_placeholder"))
        self.pack_exclude_edit.setToolTip(
            self._("selection_exclude_tooltip"))
        self.pack_exclude_edit.setMaximumHeight(72)
        layout.addWidget(self.pack_exclude_edit)
        self._restore_flag(self.pack_component_cb, "pack_component")
        self._restore_text(self.pack_where_edit, "pack_where")
        self._restore_text(self.pack_exclude_edit, "pack_exclude")
        self.pack_component_cb.toggled.connect(
            lambda on: self._store_flag("pack_component", on))
        self.pack_where_edit.textChanged.connect(
            lambda: self._store_text("pack_where", self.pack_where_edit))
        self.pack_exclude_edit.textChanged.connect(
            lambda: self._store_text("pack_exclude", self.pack_exclude_edit))

        # -- the template blanks (rebuilt on every template choice)
        layout.addWidget(QLabel(self._("pack_asks_label")))
        self.pack_asks_area = QWidget()
        self.pack_asks_layout = QFormLayout(self.pack_asks_area)
        self.pack_asks_layout.setContentsMargins(0, 0, 0, 0)
        self._ask_edits: dict = {}
        self.pack_asks_empty_label = QLabel(self._("pack_asks_empty"))
        self.pack_asks_empty_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.pack_asks_empty_label)
        layout.addWidget(self.pack_asks_area)
        self.pack_asks_area.setVisible(False)
        self._on_template_changed(0)

        # -- the run row
        run_row = QHBoxLayout()
        self.pack_run_button = QPushButton(self._("pack_run_button"))
        icons.attach(self.pack_run_button, "run")
        self.pack_run_button.setToolTip(self._("pack_run_tooltip"))
        self.pack_run_button.clicked.connect(self.run_build)
        self.pack_status_label = QLabel("")
        self.pack_status_label.setWordWrap(True)
        run_row.addWidget(self.pack_run_button)
        run_row.addWidget(self.pack_status_label, stretch=1)
        layout.addLayout(run_row)
        self.pack_progress = QProgressBar()
        self.pack_progress.setRange(0, 0)  # busy: the engine gives no %
        self.pack_progress.setVisible(False)
        layout.addWidget(self.pack_progress)

        # -- the results
        layout.addWidget(QLabel(self._("pack_section_preview")))
        self.pack_preview = QPlainTextEdit()
        self.pack_preview.setReadOnly(True)
        self.pack_preview.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.pack_preview.setPlaceholderText(
            self._("pack_preview_placeholder"))
        self.pack_preview.setMaximumHeight(160)
        layout.addWidget(self.pack_preview)

        actions = QHBoxLayout()
        self.pack_copy_button = QPushButton(self._("pack_copy_button"))
        self.pack_copy_button.setToolTip(self._("pack_copy_tooltip"))
        self.pack_copy_button.setEnabled(False)
        self.pack_copy_button.clicked.connect(self.copy_material)
        self.pack_save_button = QPushButton(self._("pack_save_button"))
        icons.attach(self.pack_save_button, "save")
        self.pack_save_button.setToolTip(self._("pack_save_tooltip"))
        self.pack_save_button.setEnabled(False)
        self.pack_save_button.clicked.connect(self.save_material)
        self.pack_verify_button = QPushButton(
            self._("pack_verify_button"))
        self.pack_verify_button.setToolTip(self._("pack_verify_tooltip"))
        self.pack_verify_button.setEnabled(False)
        self.pack_verify_button.clicked.connect(self.verify_material)
        actions.addWidget(self.pack_copy_button)
        actions.addWidget(self.pack_save_button)
        actions.addWidget(self.pack_verify_button)
        actions.addStretch(1)
        layout.addLayout(actions)
        self.pack_verify_label = QLabel("")
        self.pack_verify_label.setWordWrap(True)
        layout.addWidget(self.pack_verify_label)

        layout.addWidget(QLabel(self._("pack_section_notes")))
        self.pack_note_table = self._make_table([
            self._("pack_col_path"), self._("pack_col_granularity"),
            self._("pack_col_tokens")])
        layout.addWidget(self.pack_note_table, stretch=2)

        layout.addWidget(QLabel(self._("pack_section_totals")))
        self.pack_totals_table = self._make_pairs_table()
        layout.addWidget(self.pack_totals_table)

        layout.addWidget(QLabel(self._("pack_section_inspection")))
        self.pack_inspection_table = self._make_table([
            self._("pack_col_word"), self._("pack_col_count"),
            self._("pack_col_detail")])
        layout.addWidget(self.pack_inspection_table, stretch=1)

        self._last_result: dict | None = None
        self._last_receipt: dict | None = None
        self._last_receipt_path: str | None = None
        self._pack_thread: QThread | None = None
        self._pack_worker: PackWorker | None = None
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the widget helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_pairs_table() -> QTableWidget:
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    def _fill_pairs_table(self, table: QTableWidget, rows) -> None:
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            for cell in (item_cell, value_cell):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    def choose_vault(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(
            self, self._("pack_vault_label"))
        if d:
            self.pack_vault_edit.setText(d)

    # ------------------------------------------------------------------
    # the stored choices (the 2.20.0 selection parts ride the same
    # settings store the export page uses - the pack page's own keys)
    # ------------------------------------------------------------------

    def _restore_flag(self, cb, key):
        if self.storage is None:
            return
        try:
            cb.setChecked(self.storage.get_setting(key) == "1")
        except Exception:
            pass

    def _store_flag(self, key, on):
        if self.storage is not None:
            self.storage.set_setting(key, "1" if on else "0")

    def _restore_text(self, edit, key):
        if self.storage is None:
            return
        try:
            text = self.storage.get_setting(key) or ""
        except Exception:
            text = ""
        if text:
            edit.setPlainText(text)

    def _store_text(self, key, edit):
        if self.storage is not None:
            self.storage.set_setting(key, edit.toPlainText())

    # ------------------------------------------------------------------
    # the template blanks
    # ------------------------------------------------------------------

    def _on_template_changed(self, index: int) -> None:
        """Rebuild the blank fields from the chosen template body (the
        labels ride the engine's own {{ask:...}} format, read through
        load_template + the pure label builder)."""
        while self.pack_asks_layout.count():
            item = self.pack_asks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._ask_edits = {}
        name = self.pack_template_combo.itemData(index)
        body = None
        if name:
            body = sieve_notes.load_template(str(name))
        labels = pack_model.pack_ask_labels(body or "")
        for label in labels:
            edit = QLineEdit()
            self._ask_edits[label] = edit
            self.pack_asks_layout.addRow(QLabel(label), edit)
        has_asks = bool(labels)
        self.pack_asks_area.setVisible(has_asks)
        self.pack_asks_empty_label.setVisible(not has_asks)

    def _ask_values(self) -> dict:
        """The filled blanks only: an empty blank stays out of the
        values, so the engine's own ask_missing verdict is the answer
        (measured on the published 0.9.0 wheel: the values keys are the
        labels alone)."""
        return {label: edit.text() for label, edit in
                self._ask_edits.items() if edit.text()}

    # ------------------------------------------------------------------
    # the build run
    # ------------------------------------------------------------------

    def run_build(self):
        vault = self.pack_vault_edit.text()
        if not vault:
            return
        roots = [line.strip() for line in
                 self.pack_roots_edit.toPlainText().splitlines()
                 if line.strip()]
        where_lines = selection_model.lines_to_list(
            self.pack_where_edit.toPlainText())
        exclude_lines = selection_model.lines_to_list(
            self.pack_exclude_edit.toPlainText())
        budget = self.pack_budget_spin.value()
        template = self.pack_template_combo.currentData() or None
        self._start_worker(PackWorker(
            Path(vault), "pack",
            roots=roots,
            hops=self.pack_hops_spin.value(),
            direction=self.pack_direction_combo.currentText(),
            granularity=self.pack_granularity_combo.currentText(),
            template=template,
            values=self._ask_values() or None,
            goal=self.pack_goal_edit.text().strip() or None,
            constraints=self.pack_constraints_edit.text().strip() or None,
            budget_tokens=budget or None,
            diet=self.pack_diet_cb.isChecked(),
            aliases=self.pack_aliases_cb.isChecked(),
            component=self.pack_component_cb.isChecked(),
            where=where_lines,
            exclude=exclude_lines))

    def _start_worker(self, worker: PackWorker):
        """The common thread wiring (the notes page's shape): one run
        at a time, the page never blocks."""
        try:
            running = self._pack_thread is not None and \
                self._pack_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._pack_thread.quit()
            if not self._pack_thread.wait(5000):
                return
        self._set_running(True)
        self._pack_thread = QThread(self)
        self._pack_worker = worker
        worker.moveToThread(self._pack_thread)
        self._pack_thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._pack_thread.quit)
        worker.failed.connect(self._pack_thread.quit)
        self._pack_thread.finished.connect(self._pack_thread.deleteLater)
        self._pack_thread.start()

    def _set_running(self, running: bool):
        self.pack_run_button.setEnabled(not running)
        self.pack_progress.setVisible(running)

    def _on_progress(self, step: str):
        self.pack_status_label.setText(step)

    def _on_failed(self, message: str):
        self._set_running(False)
        self.pack_status_label.setText(message)

    def _on_finished(self, payload):
        job, result = payload
        self._set_running(False)
        self.pack_status_label.setText("")
        if job == "pack":
            self._fill_pack(result)
        elif job == "verify":
            self._fill_verify(result)

    # ------------------------------------------------------------------
    # the fills (every value a verbatim piece of the engine's return)
    # ------------------------------------------------------------------

    def _clear_results(self):
        self.pack_preview.setPlainText("")
        self.pack_note_table.setRowCount(0)
        self.pack_totals_table.setRowCount(0)
        self.pack_inspection_table.setRowCount(0)
        self.pack_verify_label.setText("")

    def _fill_pack(self, result: dict):
        if result.get("error"):
            # a closed-vocabulary error: the one guidance string the
            # word maps to (the mapping lives in the i18n layer) - the
            # word itself is never reworded here
            self._clear_results()
            self._last_result = None
            self._last_receipt = None
            self._last_receipt_path = None
            self.pack_copy_button.setEnabled(False)
            self.pack_save_button.setEnabled(False)
            self.pack_verify_button.setEnabled(False)
            self.pack_status_label.setText(self._(
                pack_model.pack_error_guidance_key(result["error"])))
            return
        self._last_result = result
        self._last_receipt = result.get("receipt")
        self._last_receipt_path = None
        self.pack_preview.setPlainText(result["text"])
        rows = pack_model.pack_note_rows(result)
        self.pack_note_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, key in enumerate(("path", "granularity", "tokens")):
                cell = QTableWidgetItem(str(row[key]))
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
                self.pack_note_table.setItem(r, c, cell)
        self._fill_pairs_table(self.pack_totals_table,
                               pack_model.pack_totals_rows(result))
        ins_rows = pack_model.pack_inspection_rows(result["inspection"])
        self.pack_inspection_table.setRowCount(len(ins_rows))
        for r, (key, count, detail) in enumerate(ins_rows):
            word_cell = QTableWidgetItem(self._(key))
            count_cell = QTableWidgetItem(str(count))
            detail_cell = QTableWidgetItem(
                ", ".join(str(d) for d in detail))
            for cell in (word_cell, count_cell, detail_cell):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            self.pack_inspection_table.setItem(r, 0, word_cell)
            self.pack_inspection_table.setItem(r, 1, count_cell)
            self.pack_inspection_table.setItem(r, 2, detail_cell)
        self.pack_copy_button.setEnabled(True)
        self.pack_save_button.setEnabled(True)
        self.pack_verify_button.setEnabled(True)
        self.pack_verify_label.setText("")
        if self._last_receipt is not None:
            self.receipt_ready.emit(
                self.pack_vault_edit.text(), self._last_receipt)

    # ------------------------------------------------------------------
    # the explicit lanes: copy, save, reproduce check
    # ------------------------------------------------------------------

    def copy_material(self):
        """The clipboard write runs on this click only - the build and
        the fills never touch the clipboard."""
        if not self._last_result:
            return
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self._last_result["text"])
        self.pack_status_label.setText(self._("pack_copy_done"))

    def _inside_vault(self, target) -> bool:
        vault = self.pack_vault_edit.text().strip()
        if not vault:
            return False
        vroot = Path(vault).resolve()
        tpath = Path(target).resolve()
        return tpath == vroot or vroot in tpath.parents

    def save_material(self):
        """The save runs on this click only: the materials text plus
        the receipt file next to it (the canonical bytes the reproduce
        check reads back).  A target inside the vault writes nothing
        and shows the engine word's own guidance."""
        if not self._last_result:
            return
        from PySide6.QtWidgets import QFileDialog
        path, _f = QFileDialog.getSaveFileName(
            self, self._("pack_save_button"), "materials.md")
        if not path:
            return
        target = Path(path)
        if self._inside_vault(target):
            self.pack_status_label.setText(self._(
                pack_model.pack_error_guidance_key(
                    "output_inside_vault")))
            return
        # the exact bytes of the built text, on every OS: a text-mode
        # write would translate LF to the platform newline on Windows
        target.write_bytes(self._last_result["text"].encode("utf-8"))
        receipt_path = Path(str(target) +
                            pack_model.RECEIPT_SUFFIX)
        receipt_path.write_bytes(
            pack_model.receipt_to_bytes(self._last_receipt or {}))
        self._last_receipt_path = str(receipt_path)
        self.pack_status_label.setText(self._("pack_saved_status"))

    def verify_material(self):
        """The reproduce check: the receipt of the last save (or a
        picked receipt file) goes through pack_verify."""
        vault = self.pack_vault_edit.text()
        if not vault:
            return
        path = self._last_receipt_path
        if not path:
            from PySide6.QtWidgets import QFileDialog
            path, _f = QFileDialog.getOpenFileName(
                self, self._("pack_verify_pick"))
            if not path:
                return
        try:
            receipt = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.pack_verify_label.setText(
                self._("pack_verify_not_json"))
            return
        if not isinstance(receipt, dict):
            self.pack_verify_label.setText(
                self._("pack_verify_not_json"))
            return
        self._start_worker(PackWorker(Path(vault), "verify",
                                      receipt=receipt))

    def _fill_verify(self, result: dict):
        """The verify result: the result word's own sentence plus the
        cause words that apply (the presence rows of the model)."""
        rows = pack_model.pack_verify_rows(result)
        word = result.get("result")
        parts = []
        if word:
            parts.append(self._("pack_verify_word_" + str(word)))
        for key, count in rows[1:]:
            if count:
                parts.append(self._(key))
        self.pack_verify_label.setText(" / ".join(parts))

    def shutdown_thread(self):
        """closeEvent help: wind the background build down before the
        window tears the thread reference apart (the notes pattern)."""
        try:
            running = self._pack_thread is not None and \
                self._pack_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._pack_thread.quit()
            self._pack_thread.wait(5000)


class ExportSitePage(QScrollArea):
    """The 2.13.0 export page: turns the notes folder into the
    interlinked static HTML site (sieve_notes.export_vault) - the whole
    vault, or a selection that follows from the starting notes with the
    same parts the materials page uses.  The check (確認) runs the
    export into a temporary folder inside the tray's own store, shows
    the counts and the manifest digest, and always removes the folder
    afterwards - on a failure too.  The export (書き出す) runs on its
    own click only, after a check ran, into the folder the page picked,
    and the written digest is compared against the check's.  The table
    carries the counts, the paths and the digest only - no note body
    ever shows on the screen.

    v2.19.0: the format choice at the top picks what the page writes -
    the site, or one electronic book (sieve_notes.export_epub) saved
    to a single .epub file.  The book shares the vault, the selection,
    the language, the frontmatter, the math render and the alias
    resolution with the site, takes a book title of its own, and the
    site-only choices gray out while the book is chosen (their values
    stay and come back with the site).  The check writes the book into
    a temporary folder and the export into the file the page picked;
    the written book's sha256 is compared against the check's."""

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        # the same page shape as PackPage: a scroll area with the
        # Ignored policy so the layout can shrink with the sidebar
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        # the tray's own store: the check's temporary folder lives
        # here, outside every vault (the rename-log store's shape)
        try:
            db_path = getattr(storage, "db_path", None)
        except Exception:
            db_path = None
        self._settings_dir = (Path(db_path).resolve().parent
                              if db_path is not None
                              else Path.home() / ".sieve_tray")
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- v2.19.0: the format row.  The combo's items carry the
        # format words as data ("site" / "epub") with the display
        # names; the choice rides the settings and the page's shape
        # follows it (_apply_export_format)
        fmt_row = QHBoxLayout()
        fmt_row.addWidget(QLabel(self._("export_format_label")))
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItem(
            self._("export_format_site"), "site")
        self.export_format_combo.addItem(
            self._("export_format_epub"), "epub")
        self.export_format_combo.setToolTip(
            self._("export_format_tooltip"))
        fmt_row.addWidget(self.export_format_combo)
        fmt_row.addStretch(1)
        layout.addLayout(fmt_row)

        # -- the vault input row (the notes shape: the drop delivery
        # fills export_site_vault_edit through _FOLDER_INPUT_FIELDS)
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("export_site_vault_label")), 0, 0)
        self.export_site_vault_edit = QLineEdit()
        self.export_site_vault_edit.setReadOnly(True)
        self.export_site_vault_edit.setPlaceholderText(
            self._("export_site_vault_placeholder"))
        self.export_site_vault_edit.setToolTip(
            self._("export_site_vault_tooltip"))
        vault_browse = QPushButton(self._("browse_folder"))
        icons.attach(vault_browse, "open")
        vault_browse.clicked.connect(self.choose_vault)
        grid.addWidget(self.export_site_vault_edit, 0, 1)
        grid.addWidget(vault_browse, 0, 2)
        layout.addLayout(grid)

        # -- the selection: the whole vault or the walk from the
        # starting notes (the roots / hops / direction parts ride the
        # materials page's shape; the direction words are the engine's
        # own constants - Tray adds no word)
        self.scope_all_radio = QRadioButton(self._("export_site_scope_all"))
        self.scope_roots_radio = QRadioButton(
            self._("export_site_scope_roots"))
        self.scope_all_radio.setChecked(True)
        self.scope_all_radio.toggled.connect(self._update_scope_enabled)
        self.scope_roots_radio.toggled.connect(self._update_scope_enabled)
        scope_row = QHBoxLayout()
        scope_row.addWidget(self.scope_all_radio)
        scope_row.addWidget(self.scope_roots_radio)
        scope_row.addStretch(1)
        layout.addLayout(scope_row)

        layout.addWidget(QLabel(self._("export_site_roots_label")))
        self.export_site_roots_edit = QPlainTextEdit()
        self.export_site_roots_edit.setPlaceholderText(
            self._("export_site_roots_placeholder"))
        self.export_site_roots_edit.setMaximumHeight(72)
        self.export_site_roots_edit.setEnabled(False)
        layout.addWidget(self.export_site_roots_edit)

        params = QGridLayout()
        params.addWidget(QLabel(self._("export_site_hops_label")), 0, 0)
        self.export_site_hops_spin = QSpinBox()
        self.export_site_hops_spin.setRange(0, 99)
        self.export_site_hops_spin.setValue(1)
        self.export_site_hops_spin.setToolTip(
            self._("export_site_hops_tooltip"))
        self.export_site_hops_spin.setEnabled(False)
        params.addWidget(self.export_site_hops_spin, 0, 1)
        params.addWidget(QLabel(self._("export_site_direction_label")), 0, 2)
        self.export_site_direction_combo = QComboBox()
        self.export_site_direction_combo.addItems(
            list(sieve_notes.PACK_DIRECTIONS))
        self.export_site_direction_combo.setToolTip(
            self._("export_site_direction_tooltip"))
        self.export_site_direction_combo.setEnabled(False)
        params.addWidget(self.export_site_direction_combo, 0, 3)
        params.addWidget(QLabel(self._("export_site_lang_label")), 0, 4)
        self.export_site_lang_combo = QComboBox()
        # the languages are the tray's own supported set (ja / en) -
        # the engine renders the site's own labels in the chosen one;
        # the default rides the interface language (the Chapter 5
        # values are pinned on the ja site)
        self.export_site_lang_combo.addItems(list(SUPPORTED_LANGUAGES))
        self.export_site_lang_combo.setCurrentText(
            normalize_language(lang))
        self.export_site_lang_combo.setToolTip(
            self._("export_site_lang_tooltip"))
        params.addWidget(self.export_site_lang_combo, 0, 5)
        self.export_site_frontmatter_cb = QCheckBox(
            self._("export_site_frontmatter_cb"))
        params.addWidget(self.export_site_frontmatter_cb, 1, 0, 1, 3)
        self.export_site_attachments_cb = QCheckBox(
            self._("export_site_attachments_cb"))
        self.export_site_attachments_cb.setChecked(True)
        params.addWidget(self.export_site_attachments_cb, 1, 3, 1, 3)
        # v2.15.0: the two math/toc choices (both default off - the
        # engine's own defaults keep the output byte-identical), and a
        # changed choice voids the check until the next one
        self.export_site_math_cb = QCheckBox(
            self._("export_site_math_cb"))
        params.addWidget(self.export_site_math_cb, 2, 0, 1, 3)
        self.export_site_toc_cb = QCheckBox(
            self._("export_site_toc_cb"))
        params.addWidget(self.export_site_toc_cb, 2, 3, 1, 3)
        self.export_site_math_cb.toggled.connect(self._invalidate_preview)
        self.export_site_toc_cb.toggled.connect(self._invalidate_preview)
        # v2.16.0: the note-embed expansion (default off - the engine's
        # own default keeps the output byte-identical; on carries
        # embeds='expand' and the return gains the expand-state counts)
        self.export_site_embeds_cb = QCheckBox(
            self._("export_site_embeds_cb"))
        params.addWidget(self.export_site_embeds_cb, 3, 0, 1, 6)
        self.export_site_embeds_cb.toggled.connect(self._invalidate_preview)
        # v2.18.0: the theme and the alias resolution ride the same
        # choices the editor's HTML export offers (the theme words ride
        # the engine's own EXPORT_THEMES, the display names the
        # per-word keys; both start on the engine's own default and a
        # changed choice voids the check), and the two new page kinds
        # join the export page alone.  All four ride the settings.
        self.export_site_theme_combo = QComboBox()
        for w in export_html_model.theme_words():
            self.export_site_theme_combo.addItem(
                self._(export_html_model.theme_key(w)), w)
        self.export_site_aliases_cb = QCheckBox(
            self._("aliases_resolve_cb"))
        self.export_site_aliases_cb.setToolTip(
            self._("aliases_resolve_tooltip"))
        self.export_site_tag_pages_cb = QCheckBox(
            self._("export_site_tag_pages_cb"))
        self.export_site_tag_pages_cb.setToolTip(
            self._("export_site_tag_pages_tooltip"))
        self.export_site_date_pages_cb = QCheckBox(
            self._("export_site_date_pages_cb"))
        self.export_site_date_pages_cb.setToolTip(
            self._("export_site_date_pages_tooltip"))
        # v2.23.0: the footnote draw choice - one saved value shared by
        # the site lane and the book lane (the checkbox stays the same
        # across the format switch; the engine's default, the off
        # choice, hands no argument at all)
        self.export_site_footnotes_cb = QCheckBox(
            self._("footnotes_draw_cb"))
        self.export_site_footnotes_cb.setToolTip(
            self._("footnotes_draw_tooltip"))
        params.addWidget(QLabel(self._("export_theme_label")), 4, 0)
        params.addWidget(self.export_site_theme_combo, 4, 1)
        params.addWidget(self.export_site_aliases_cb, 4, 2, 1, 2)
        params.addWidget(self.export_site_tag_pages_cb, 4, 4, 1, 2)
        params.addWidget(self.export_site_date_pages_cb, 5, 0, 1, 3)
        params.addWidget(self.export_site_footnotes_cb, 5, 3, 1, 3)
        # v2.41.0: the diagram draw choice - one saved value shared by
        # the site lane and the book lane (the checkbox stays the same
        # across the format switch).  The choice starts on (the
        # request's own default): an ON choice carries diagrams=True,
        # an OFF choice hands no argument at all - the engine's own
        # default keeps the plain run's bytes.  A changed choice voids
        # the check like every other choice.
        self.export_site_diagrams_cb = QCheckBox(
            self._("diagram_export_cb"))
        self.export_site_diagrams_cb.setToolTip(
            self._("diagram_export_tooltip"))
        params.addWidget(self.export_site_diagrams_cb, 7, 0, 1, 3)
        self._restore_theme_combo(self.export_site_theme_combo,
                                  "export_site_theme")
        self._restore_flag(self.export_site_aliases_cb,
                           "export_site_aliases")
        self._restore_flag(self.export_site_tag_pages_cb,
                           "export_site_tag_pages")
        self._restore_flag(self.export_site_date_pages_cb,
                           "export_site_date_pages")
        self._restore_flag(self.export_site_footnotes_cb,
                           "export_footnotes")
        self._restore_flag_on(self.export_site_diagrams_cb,
                              "export_site_diagrams")
        # v2.27.0: the color-coding, the paper and the orientation
        # choices.  The color-coding words ride the engine's own
        # EXPORT_HIGHLIGHT (the combo starts on the engine's own
        # default - the plain run); the paper and the orientation words
        # ride the engine's own EXPORT_PAPER and EXPORT_ORIENTATION,
        # each combo starting on its unspecified entry (the first item,
        # which hands the engine no argument at all).  The paper and
        # the orientation are the site lane's own choices - the book
        # lane takes none of them (they gray out with the other
        # site-only choices); the color-coding choice rides the book
        # lane too, so its combo stays enabled in the book mode.  All
        # three ride the settings, and a changed choice voids the check
        # like every other choice.
        self.export_site_highlight_combo = QComboBox()
        for w in export_html_model.highlight_words():
            self.export_site_highlight_combo.addItem(
                self._(export_html_model.highlight_key(w)), w)
        self.export_site_paper_combo = QComboBox()
        self.export_site_paper_combo.addItem(
            self._("export_paper_unspecified"), None)
        for w in export_html_model.paper_words():
            self.export_site_paper_combo.addItem(
                self._(export_html_model.paper_key(w)), w)
        self.export_site_orientation_combo = QComboBox()
        self.export_site_orientation_combo.addItem(
            self._("export_orientation_unspecified"), None)
        for w in export_html_model.orientation_words():
            self.export_site_orientation_combo.addItem(
                self._(export_html_model.orientation_key(w)), w)
        self.export_site_margin_combo = QComboBox()
        self.export_site_margin_combo.addItem(
            self._("export_margin_unspecified"), None)
        for w in export_html_model.margin_words():
            self.export_site_margin_combo.addItem(
                self._(export_html_model.margin_key(w)), w)
        params.addWidget(QLabel(self._("export_highlight_label")), 6, 0)
        params.addWidget(self.export_site_highlight_combo, 6, 1)
        params.addWidget(QLabel(self._("export_paper_label")), 6, 2)
        params.addWidget(self.export_site_paper_combo, 6, 3)
        params.addWidget(QLabel(self._("export_orientation_label")), 6, 4)
        params.addWidget(self.export_site_orientation_combo, 6, 5)
        params.addWidget(QLabel(self._("export_margin_label")), 6, 6)
        params.addWidget(self.export_site_margin_combo, 6, 7)
        self._restore_word_combo(self.export_site_highlight_combo,
                                 "export_site_highlight",
                                 export_html_model.highlight_default_word())
        self._restore_optional_combo(self.export_site_paper_combo,
                                     "export_site_paper")
        self._restore_optional_combo(self.export_site_orientation_combo,
                                     "export_site_orientation")
        self._restore_optional_combo(self.export_site_margin_combo,
                                     "export_site_margin")
        self.export_site_highlight_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        self.export_site_highlight_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(
                self.export_site_highlight_combo,
                "export_site_highlight"))
        self.export_site_paper_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        self.export_site_orientation_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        self.export_site_margin_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        self.export_site_paper_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(
                self.export_site_paper_combo, "export_site_paper"))
        self.export_site_orientation_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(
                self.export_site_orientation_combo,
                "export_site_orientation"))
        self.export_site_margin_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(
                self.export_site_margin_combo, "export_site_margin"))
        for cb, key in (
                (self.export_site_aliases_cb, "export_site_aliases"),
                (self.export_site_tag_pages_cb, "export_site_tag_pages"),
                (self.export_site_date_pages_cb,
                 "export_site_date_pages"),
                (self.export_site_footnotes_cb, "export_footnotes"),
                (self.export_site_diagrams_cb, "export_site_diagrams")):
            cb.toggled.connect(self._invalidate_preview)
            cb.toggled.connect(lambda on, k=key: self._store_flag(k, on))
        self.export_site_theme_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        self.export_site_theme_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(
                self.export_site_theme_combo, "export_site_theme"))
        params.setColumnStretch(7, 1)
        layout.addLayout(params)

        # -- v2.20.0: the shared selection parts (the connected
        # component, the where predicates and the exclude paths) - the
        # same parts the pack page uses.  The component checkbox rides
        # the params row shape; the where and exclude inputs are
        # multi-line (one predicate or one relative path per line).
        # The choices ride the settings (the export site and the export
        # epub share the same keys and widgets), and a changed choice
        # voids the check like every other choice.  The where hint
        # carries the engine's own PLAN_PREDICATES word list in one
        # sentence - Tray carries no copy of the words.
        self.export_site_component_cb = QCheckBox(
            self._("selection_component_cb"))
        self.export_site_component_cb.setToolTip(
            self._("selection_component_tooltip"))
        layout.addWidget(self.export_site_component_cb)
        layout.addWidget(QLabel(self._("selection_where_label")))
        self.export_site_where_edit = QPlainTextEdit()
        self.export_site_where_edit.setPlaceholderText(
            self._("selection_where_placeholder"))
        self.export_site_where_edit.setToolTip(
            self._("selection_where_tooltip"))
        self.export_site_where_edit.setMaximumHeight(72)
        layout.addWidget(self.export_site_where_edit)
        self.export_site_where_hint_label = QLabel(
            self._("selection_where_hint",
                   words=", ".join(selection_model.predicate_words())))
        self.export_site_where_hint_label.setWordWrap(True)
        self.export_site_where_hint_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.export_site_where_hint_label)
        layout.addWidget(QLabel(self._("selection_exclude_label")))
        self.export_site_exclude_edit = QPlainTextEdit()
        self.export_site_exclude_edit.setPlaceholderText(
            self._("selection_exclude_placeholder"))
        self.export_site_exclude_edit.setToolTip(
            self._("selection_exclude_tooltip"))
        self.export_site_exclude_edit.setMaximumHeight(72)
        layout.addWidget(self.export_site_exclude_edit)
        self._restore_flag(self.export_site_component_cb,
                           "export_site_component")
        self._restore_text(self.export_site_where_edit,
                           "export_site_where")
        self._restore_text(self.export_site_exclude_edit,
                           "export_site_exclude")
        self.export_site_component_cb.toggled.connect(
            self._invalidate_preview)
        self.export_site_component_cb.toggled.connect(
            lambda on: self._store_flag("export_site_component", on))
        self.export_site_where_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_site_where_edit.textChanged.connect(
            lambda: self._store_text("export_site_where",
                                     self.export_site_where_edit))
        self.export_site_exclude_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_site_exclude_edit.textChanged.connect(
            lambda: self._store_text("export_site_exclude",
                                     self.export_site_exclude_edit))

        # -- v2.19.0: the book title row (the book's own choice, shown
        # in the book mode only).  An empty field hands the engine no
        # title, and a changed title voids the check like every other
        # choice
        self.export_epub_title_label = QLabel(
            self._("export_epub_title_label"))
        self.export_epub_title_edit = QLineEdit()
        self.export_epub_title_edit.setPlaceholderText(
            self._("export_epub_title_placeholder"))
        self.export_epub_title_edit.setToolTip(
            self._("export_epub_title_tooltip"))
        title_row = QHBoxLayout()
        title_row.addWidget(self.export_epub_title_label)
        title_row.addWidget(self.export_epub_title_edit, stretch=1)
        layout.addLayout(title_row)
        self.export_epub_title_edit.textChanged.connect(
            self._invalidate_preview)

        # -- v2.27.0: the book's own rows (shown in the book mode only,
        # the title row's way): the author, the description and the
        # cover.  An empty field hands the engine no value at all (the
        # title's rule).  The cover combo offers the vault's own images
        # (the pure layer's listing) with the none entry first - the
        # none entry hands the engine no cover, and a chosen entry
        # carries the image's vault-relative path.  A changed choice
        # voids the check like every other choice.
        self.export_epub_author_label = QLabel(
            self._("export_epub_author_label"))
        self.export_epub_author_edit = QLineEdit()
        self.export_epub_author_edit.setPlaceholderText(
            self._("export_epub_author_placeholder"))
        self.export_epub_author_edit.setToolTip(
            self._("export_epub_author_tooltip"))
        author_row = QHBoxLayout()
        author_row.addWidget(self.export_epub_author_label)
        author_row.addWidget(self.export_epub_author_edit, stretch=1)
        layout.addLayout(author_row)
        self.export_epub_description_label = QLabel(
            self._("export_epub_description_label"))
        self.export_epub_description_edit = QLineEdit()
        self.export_epub_description_edit.setPlaceholderText(
            self._("export_epub_description_placeholder"))
        self.export_epub_description_edit.setToolTip(
            self._("export_epub_description_tooltip"))
        description_row = QHBoxLayout()
        description_row.addWidget(self.export_epub_description_label)
        description_row.addWidget(self.export_epub_description_edit,
                                  stretch=1)
        layout.addLayout(description_row)
        self.export_epub_publisher_label = QLabel(
            self._("export_epub_publisher_label"))
        self.export_epub_publisher_edit = QLineEdit()
        self.export_epub_publisher_edit.setPlaceholderText(
            self._("export_epub_publisher_placeholder"))
        self.export_epub_publisher_edit.setToolTip(
            self._("export_epub_publisher_tooltip"))
        publisher_row = QHBoxLayout()
        publisher_row.addWidget(self.export_epub_publisher_label)
        publisher_row.addWidget(self.export_epub_publisher_edit, stretch=1)
        layout.addLayout(publisher_row)
        self.export_epub_rights_label = QLabel(
            self._("export_epub_rights_label"))
        self.export_epub_rights_edit = QLineEdit()
        self.export_epub_rights_edit.setPlaceholderText(
            self._("export_epub_rights_placeholder"))
        self.export_epub_rights_edit.setToolTip(
            self._("export_epub_rights_tooltip"))
        rights_row = QHBoxLayout()
        rights_row.addWidget(self.export_epub_rights_label)
        rights_row.addWidget(self.export_epub_rights_edit, stretch=1)
        layout.addLayout(rights_row)
        self.export_epub_cover_label = QLabel(
            self._("export_epub_cover_label"))
        self.export_epub_cover_label.setToolTip(
            self._("export_epub_cover_tooltip"))
        self.export_epub_cover_combo = QComboBox()
        self.export_epub_cover_combo.setToolTip(
            self._("export_epub_cover_tooltip"))
        self.export_epub_cover_combo.addItem(
            self._("export_epub_cover_none"), None)
        cover_row = QHBoxLayout()
        cover_row.addWidget(self.export_epub_cover_label)
        cover_row.addWidget(self.export_epub_cover_combo)
        cover_row.addStretch(1)
        layout.addLayout(cover_row)
        self.export_epub_author_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_epub_description_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_epub_publisher_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_epub_rights_edit.textChanged.connect(
            self._invalidate_preview)
        self.export_epub_cover_combo.currentIndexChanged.connect(
            self._invalidate_preview)
        # the cover combo's listing follows the vault input - the drop
        # delivery and the browse button both land here (the text
        # changed signal carries both)
        self.export_site_vault_edit.textChanged.connect(
            self._refresh_cover_choices)

        # -- the check row: the preview runs on this click only
        run_row = QHBoxLayout()
        self.export_site_confirm_button = QPushButton(
            self._("export_site_confirm_button"))
        self.export_site_confirm_button.setToolTip(
            self._("export_site_confirm_tooltip"))
        self.export_site_confirm_button.clicked.connect(self.run_preview)
        self.export_site_status_label = QLabel("")
        self.export_site_status_label.setWordWrap(True)
        run_row.addWidget(self.export_site_confirm_button)
        run_row.addWidget(self.export_site_status_label, stretch=1)
        layout.addLayout(run_row)
        self.export_site_progress = QProgressBar()
        self.export_site_progress.setRange(0, 0)  # busy: no percent
        self.export_site_progress.setVisible(False)
        layout.addWidget(self.export_site_progress)

        # -- the result table (the counts and the digest only)
        layout.addWidget(QLabel(self._("export_site_section_result")))
        self.export_site_result_table = self._make_pairs_table()
        layout.addWidget(self.export_site_result_table)

        # -- the export row: the destination, the overwrite choice and
        # the write button (the export runs after a check ran, on its
        # own click only)
        out_row = QHBoxLayout()
        self.export_site_outdir_label = QLabel(
            self._("export_site_outdir_label"))
        out_row.addWidget(self.export_site_outdir_label)
        self.export_site_outdir_edit = QLineEdit()
        self.export_site_outdir_edit.setReadOnly(True)
        self.export_site_outdir_edit.setPlaceholderText(
            self._("export_site_outdir_placeholder"))
        out_row.addWidget(self.export_site_outdir_edit, stretch=1)
        self.export_site_outdir_button = QPushButton(self._("browse_folder"))
        icons.attach(self.export_site_outdir_button, "open")
        self.export_site_outdir_button.clicked.connect(self.choose_out_dir)
        out_row.addWidget(self.export_site_outdir_button)
        self.export_site_overwrite_cb = QCheckBox(
            self._("export_site_overwrite_cb"))
        out_row.addWidget(self.export_site_overwrite_cb)
        layout.addLayout(out_row)

        actions = QHBoxLayout()
        self.export_site_run_button = QPushButton(
            self._("export_site_run_button"))
        self.export_site_run_button.setToolTip(
            self._("export_site_run_tooltip"))
        self.export_site_run_button.setEnabled(False)
        self.export_site_run_button.clicked.connect(self.run_export)
        self.export_site_open_out_button = QPushButton(
            self._("export_site_open_out_button"))
        self.export_site_open_out_button.setToolTip(
            self._("export_site_open_out_tooltip"))
        self.export_site_open_out_button.setEnabled(False)
        self.export_site_open_out_button.clicked.connect(self.open_out_dir)
        self.export_site_open_sitemap_button = QPushButton(
            self._("export_site_open_sitemap_button"))
        self.export_site_open_sitemap_button.setToolTip(
            self._("export_site_open_sitemap_tooltip"))
        self.export_site_open_sitemap_button.setEnabled(False)
        self.export_site_open_sitemap_button.clicked.connect(
            self.open_sitemap)
        actions.addWidget(self.export_site_run_button)
        actions.addWidget(self.export_site_open_out_button)
        actions.addWidget(self.export_site_open_sitemap_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self._preview_sha256: str | None = None
        self._last_out_dir: Path | None = None
        self._last_export_was_site = False
        self._preview_temp: Path | None = None
        self._export_thread: QThread | None = None
        self._export_worker: ExportWorker | None = None
        # v2.19.0: the format choice rides the settings (a missing key
        # reads as the site); the shape follows before the signal is
        # connected, so the restore fires no voiding
        fmt = "site"
        if self.storage is not None:
            try:
                if self.storage.get_setting("export_format") == "epub":
                    fmt = "epub"
            except Exception:
                pass
        self.export_format_combo.setCurrentIndex(
            1 if fmt == "epub" else 0)
        self._apply_export_format(fmt)
        self.export_format_combo.currentIndexChanged.connect(
            self._on_format_changed)
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the widget helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_pairs_table() -> QTableWidget:
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    # ------------------------------------------------------------------
    # the stored choices (the editor page's way: "1" / "0" for the
    # flags, the engine's own word for the theme; a missing key reads
    # as the engine's own default - the defaults stay the plain runs)
    # ------------------------------------------------------------------

    def _restore_flag(self, cb, key):
        if self.storage is None:
            return
        try:
            cb.setChecked(self.storage.get_setting(key) == "1")
        except Exception:
            pass

    def _store_flag(self, key, on):
        if self.storage is not None:
            self.storage.set_setting(key, "1" if on else "0")

    def _restore_flag_on(self, cb, key):
        """The flag whose own default is on (a missing key reads on -
        the 2.41.0 diagram choice's own shape)."""
        if self.storage is None:
            return
        try:
            cb.setChecked(self.storage.get_setting(key) != "0")
        except Exception:
            pass

    def _restore_theme_combo(self, combo, key):
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = export_html_model.theme_default_word()
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _store_combo_word(self, combo, key):
        if self.storage is not None:
            word = combo.currentData()
            if word is not None:
                self.storage.set_setting(key, str(word))

    def _restore_text(self, edit, key):
        """The multi-line text choices (the 2.20.0 where and exclude
        inputs) ride the same settings store as the flags - a missing
        key reads as the empty text (the engine gets no argument)."""
        if self.storage is None:
            return
        try:
            text = self.storage.get_setting(key) or ""
        except Exception:
            text = ""
        if text:
            edit.setPlainText(text)

    def _store_text(self, key, edit):
        if self.storage is not None:
            self.storage.set_setting(key, edit.toPlainText())

    def _restore_word_combo(self, combo, key, default_word):
        """The combo whose items all carry the engine's own words: the
        stored word rides back when it is one of the items, the
        engine's own default word otherwise (the plain run)."""
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = default_word
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _restore_optional_combo(self, combo, key):
        """The combo whose first item is the unspecified entry (the
        data None): the stored word rides back when it is one of the
        items, the unspecified entry otherwise."""
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _store_optional_combo(self, combo, key):
        """The unspecified entry stores as the empty value (a missing
        key reads the same way) - the choice rides the settings only
        when a word is picked."""
        if self.storage is not None:
            word = combo.currentData()
            self.storage.set_setting(key, str(word) if word else "")

    def _refresh_cover_choices(self):
        """The cover combo's items: the vault's own images (the pure
        layer's listing) with the none entry first.  The vault's path
        rides the page's input; an empty or missing vault leaves the
        none entry alone.  A chosen image that is still listed stays
        chosen, one that is gone falls back to the none entry."""
        combo = self.export_epub_cover_combo
        chosen = combo.currentData()
        while combo.count() > 1:
            combo.removeItem(combo.count() - 1)
        vault = self.export_site_vault_edit.text().strip()
        if vault:
            for choice in epub_model.cover_choices(vault):
                combo.addItem(choice, choice)
        if chosen is not None:
            words = [combo.itemData(i) for i in range(combo.count())]
            combo.setCurrentIndex(words.index(chosen)
                                  if chosen in words else 0)

    def _fill_pairs(self, rows) -> None:
        table = self.export_site_result_table
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            for cell in (item_cell, value_cell):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    def choose_vault(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(
            self, self._("export_site_vault_label"))
        if d:
            self.export_site_vault_edit.setText(d)

    def choose_out_dir(self):
        from PySide6.QtWidgets import QFileDialog
        if self._epub_mode():
            # v2.19.0: the book saves to one .epub file - a save
            # dialog with the default name
            f, _ = QFileDialog.getSaveFileName(
                self, self._("export_epub_outfile_label"),
                "notes.epub", "EPUB (*.epub)")
            if f:
                self.export_site_outdir_edit.setText(f)
                self._update_run_enabled()
            return
        d = QFileDialog.getExistingDirectory(
            self, self._("export_site_outdir_label"))
        if d:
            self.export_site_outdir_edit.setText(d)
            self._update_run_enabled()

    # ------------------------------------------------------------------
    # the selection
    # ------------------------------------------------------------------

    def _update_scope_enabled(self):
        roots_mode = self.scope_roots_radio.isChecked()
        self.export_site_roots_edit.setEnabled(roots_mode)
        self.export_site_hops_spin.setEnabled(roots_mode)
        self.export_site_direction_combo.setEnabled(roots_mode)

    def _selection_args(self):
        """The selection the engine receives: the whole vault hands no
        roots (the engine's own default hop and direction); the roots
        mode carries the typed starting notes, the hop count and the
        direction - the same meaning the materials page's parts have."""
        vault = self.export_site_vault_edit.text()
        if not vault:
            return None
        if self.scope_all_radio.isChecked():
            return (Path(vault), None)
        roots = [line.strip() for line in
                 self.export_site_roots_edit.toPlainText().splitlines()
                 if line.strip()]
        return (Path(vault), roots)

    # ------------------------------------------------------------------
    # the run (the check and the export ride one worker lane at a time)
    # ------------------------------------------------------------------

    def _selection_extra(self):
        """The 2.20.0 selection parts' parsed values (the connected
        component flag, the where predicate list and the exclude path
        list) - read off the widgets once, shared by the check and the
        export and by the site and the book lanes."""
        return (self.export_site_component_cb.isChecked(),
                selection_model.lines_to_list(
                    self.export_site_where_edit.toPlainText()),
                selection_model.lines_to_list(
                    self.export_site_exclude_edit.toPlainText()))

    def run_preview(self):
        """The check: the site lane runs export_vault into a temporary
        folder, the book lane runs export_epub into a temporary .epub
        file - both inside the tray's own store (outside every vault).
        The result fills the table, and the temporary place is removed
        afterwards - on a failure too.  Nothing lands in the vault or
        in any chosen destination.  The math and the table of contents
        ride the checkboxes' own choice; the book carries its own
        title, math render and alias resolution only.  The 2.20.0
        selection parts (the connected component, the where predicates
        and the exclude paths) ride both lanes through the shared
        selection layer."""
        sel = self._selection_args()
        if sel is None:
            return
        vault, roots = sel
        component, where_lines, exclude_lines = self._selection_extra()
        if self._epub_mode():
            if self._preview_temp is None:
                self._preview_temp = Path(tempfile.mkdtemp(
                    prefix="export-preview-", dir=self._settings_dir))
            self._start_worker(EpubWorker(
                vault, "epub_preview",
                out_path=str(self._preview_temp / "notes.epub"),
                roots=roots,
                hops=self.export_site_hops_spin.value(),
                direction=self.export_site_direction_combo.currentText(),
                lang=self.export_site_lang_combo.currentText(),
                include_frontmatter=(
                    self.export_site_frontmatter_cb.isChecked()),
                extra=epub_model.call_args(
                    self.export_site_math_cb.isChecked(),
                    self.export_site_aliases_cb.isChecked(),
                    self.export_epub_title_edit.text(),
                    footnotes=self.export_site_footnotes_cb.isChecked(),
                    diagrams_on=self.export_site_diagrams_cb.isChecked(),
                    highlight=self.export_site_highlight_combo.currentData(),
                    author=self.export_epub_author_edit.text(),
                    description=self.export_epub_description_edit.text(),
                    publisher=self.export_epub_publisher_edit.text(),
                    rights=self.export_epub_rights_edit.text(),
                    cover=self.export_epub_cover_combo.currentData(),
                    component=component,
                    where_lines=where_lines,
                    exclude_lines=exclude_lines)))
            return
        if self._preview_temp is None:
            self._preview_temp = Path(tempfile.mkdtemp(
                prefix="export-preview-", dir=self._settings_dir))
        self._start_worker(ExportWorker(
            vault, "preview", out_dir=str(self._preview_temp),
            roots=roots,
            hops=self.export_site_hops_spin.value(),
            direction=self.export_site_direction_combo.currentText(),
            lang=self.export_site_lang_combo.currentText(),
            include_frontmatter=self.export_site_frontmatter_cb.isChecked(),
            copy_attachments=self.export_site_attachments_cb.isChecked(),
            extra=export_html_model.call_args(
                self.export_site_math_cb.isChecked(),
                self.export_site_toc_cb.isChecked(),
                self.export_site_embeds_cb.isChecked(),
                theme=self.export_site_theme_combo.currentData(),
                aliases=self.export_site_aliases_cb.isChecked(),
                tag_pages=self.export_site_tag_pages_cb.isChecked(),
                date_pages=self.export_site_date_pages_cb.isChecked(),
                footnotes=self.export_site_footnotes_cb.isChecked(),
                diagrams_on=self.export_site_diagrams_cb.isChecked(),
                highlight=self.export_site_highlight_combo.currentData(),
                paper=self.export_site_paper_combo.currentData(),
                orientation=self.export_site_orientation_combo.currentData(),
                margin=self.export_site_margin_combo.currentData(),
                component=component,
                where_lines=where_lines,
                exclude_lines=exclude_lines)))

    def _start_worker(self, worker: ExportWorker):
        """The common thread wiring (the pack page's shape): one run at
        a time, the page never blocks."""
        try:
            running = self._export_thread is not None \
                and self._export_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._export_thread.quit()
            if not self._export_thread.wait(5000):
                return False
        self._set_running(True)
        self._export_thread = QThread(self)
        self._export_worker = worker
        worker.moveToThread(self._export_thread)
        self._export_thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._export_thread.quit)
        worker.failed.connect(self._export_thread.quit)
        self._export_thread.finished.connect(
            self._export_thread.deleteLater)
        self._export_thread.start()
        return True

    def _set_running(self, running: bool):
        self.export_site_confirm_button.setEnabled(not running)
        self.export_site_progress.setVisible(running)

    def _on_progress(self, step: str):
        self.export_site_status_label.setText(step)

    def _on_failed(self, message: str):
        """A broken run: the temporary folder goes too."""
        self._set_running(False)
        self._remove_preview_temp()
        self.export_site_status_label.setText(message)

    def _on_finished(self, payload):
        job, result = payload
        self._set_running(False)
        self._remove_preview_temp()
        if result.get("error"):
            # a closed-vocabulary refusal: the one guidance string the
            # word maps to (the mapping lives in the i18n layer, the
            # book's table maps the book's words).  A refused check
            # leaves nothing to export on; a refused export keeps the
            # check's digest, so the retry after a changed destination
            # or a turned-on overwrite can compare.
            if job in ("preview", "epub_preview"):
                self._preview_sha256 = None
                self._fill_pairs([])
            self._update_run_enabled()
            if job.startswith("epub"):
                self.export_site_status_label.setText(self._(
                    epub_model.error_key(result["error"])))
            else:
                self.export_site_status_label.setText(self._(
                    export_site_model.error_key(result["error"])))
            return
        if job == "preview":
            self._on_preview_done(result)
        elif job == "epub_preview":
            self._on_epub_preview_done(result)
        elif job == "epub_export":
            self._on_epub_export_done(result)
        else:
            self._on_export_done(result)

    def _on_epub_preview_done(self, result: dict):
        self._preview_sha256 = result.get("sha256")
        self._fill_pairs(epub_model.result_rows(result, tr_fn=self._))
        self.export_site_status_label.setText(
            self._("export_site_status_preview_done"))
        self._update_run_enabled()

    def _on_epub_export_done(self, result: dict):
        matches = epub_model.sha_matches(
            self._preview_sha256, result.get("sha256"))
        if matches:
            self.export_site_status_label.setText(
                self._("export_epub_sha_same"))
        else:
            self.export_site_status_label.setText(
                self._("export_epub_sha_differs") + " "
                + self._("export_site_hint_vault_changed"))
        self._last_out_dir = Path(
            self.export_site_outdir_edit.text().strip()).parent
        self.export_site_open_out_button.setEnabled(True)
        self._last_export_was_site = False

    def _on_preview_done(self, result: dict):
        self._preview_sha256 = result.get("manifest_sha256")
        self._fill_pairs(export_site_model.result_rows(result, tr_fn=self._))
        self.export_site_status_label.setText(
            self._("export_site_status_preview_done"))
        self._update_run_enabled()

    def _on_export_done(self, result: dict):
        matches = export_site_model.manifest_matches(
            self._preview_sha256, result.get("manifest_sha256"))
        if matches:
            self.export_site_status_label.setText(
                self._("export_site_manifest_same"))
        else:
            self.export_site_status_label.setText(
                self._("export_site_manifest_differs") + " "
                + self._("export_site_hint_vault_changed"))
        self._last_out_dir = Path(self.export_site_outdir_edit.text())
        self.export_site_open_out_button.setEnabled(True)
        self.export_site_open_sitemap_button.setEnabled(True)
        self._last_export_was_site = True

    def _remove_preview_temp(self):
        """The check's temporary folder is always removed - after the
        run and on a failure too (the request's own rule)."""
        if self._preview_temp is not None:
            shutil.rmtree(self._preview_temp, ignore_errors=True)
            self._preview_temp = None

    def _update_run_enabled(self):
        """The export button: a check ran and a destination is picked."""
        self.export_site_run_button.setEnabled(
            self._preview_sha256 is not None
            and bool(self.export_site_outdir_edit.text().strip()))

    def _invalidate_preview(self):
        """A changed math/toc choice voids the check: the digest no
        longer matches the selection, so the table empties, the export
        waits for the next check, and one line says so (the
        re-confirmation rule).  The shown rows are a check's result on
        their own, so a table with rows is voided even when the digest
        slot is already empty - the rows claim the old selection and
        must not outlive it (the empty page before the first check
        still skips the line)."""
        if self._preview_sha256 is None \
                and self.export_site_result_table.rowCount() == 0:
            return
        self._preview_sha256 = None
        self.export_site_result_table.setRowCount(0)
        self.export_site_status_label.setText(
            self._("export_site_preview_stale"))
        self._update_run_enabled()

    # ------------------------------------------------------------------
    # v2.19.0: the format choice
    # ------------------------------------------------------------------

    def _epub_mode(self):
        """Whether the page currently writes the electronic book."""
        return self.export_format_combo.currentData() == "epub"

    def _on_format_changed(self):
        """A changed format: the choice rides the settings, the shown
        check result dies with it (the rows belong to the other lane's
        check), and the destination row starts empty again - a folder
        and a book file are different kinds of place."""
        fmt = self.export_format_combo.currentData()
        if self.storage is not None:
            try:
                self.storage.set_setting("export_format", str(fmt))
            except Exception:
                pass
        self.export_site_outdir_edit.clear()
        self._apply_export_format(fmt)
        self._invalidate_preview()

    def _apply_export_format(self, fmt):
        """The page's shape follows the format: the site-only choices
        gray out for the book (their values stay as they are and come
        back with the site), the book's title row shows for the book,
        the destination row switches between the folder and the file
        wordings, and the sitemap opens for the site only."""
        epub = (fmt == "epub")
        for widget in (self.export_site_theme_combo,
                       self.export_site_embeds_cb,
                       self.export_site_toc_cb,
                       self.export_site_tag_pages_cb,
                       self.export_site_date_pages_cb,
                       self.export_site_attachments_cb,
                       self.export_site_paper_combo,
                       self.export_site_orientation_combo,
                       self.export_site_margin_combo):
            widget.setEnabled(not epub)
        self.export_epub_title_label.setVisible(epub)
        self.export_epub_title_edit.setVisible(epub)
        self.export_epub_author_label.setVisible(epub)
        self.export_epub_author_edit.setVisible(epub)
        self.export_epub_description_label.setVisible(epub)
        self.export_epub_description_edit.setVisible(epub)
        self.export_epub_publisher_label.setVisible(epub)
        self.export_epub_publisher_edit.setVisible(epub)
        self.export_epub_rights_label.setVisible(epub)
        self.export_epub_rights_edit.setVisible(epub)
        self.export_epub_cover_label.setVisible(epub)
        self.export_epub_cover_combo.setVisible(epub)
        if epub:
            self._refresh_cover_choices()
            self.export_site_outdir_label.setText(
                self._("export_epub_outfile_label"))
            self.export_site_outdir_edit.setPlaceholderText(
                self._("export_epub_outfile_placeholder"))
            self.export_site_outdir_button.setText(
                self._("export_epub_browse_file"))
        else:
            self.export_site_outdir_label.setText(
                self._("export_site_outdir_label"))
            self.export_site_outdir_edit.setPlaceholderText(
                self._("export_site_outdir_placeholder"))
            self.export_site_outdir_button.setText(
                self._("browse_folder"))
        self.export_site_open_sitemap_button.setEnabled(
            not epub and self._last_export_was_site)

    # ------------------------------------------------------------------
    # the explicit write and the two opens
    # ------------------------------------------------------------------

    def run_export(self):
        """The export runs on this click only, after a check ran: the
        site writes into the picked folder and the written manifest
        digest is compared against the check's, the book writes into
        the picked file and the written sha256 is compared the same
        way - a mismatch warns that the vault changed after the check.
        The choices ride the same values the check ran with."""
        if self._preview_sha256 is None:
            return
        out_place = self.export_site_outdir_edit.text().strip()
        if not out_place:
            return
        sel = self._selection_args()
        if sel is None:
            return
        vault, roots = sel
        component, where_lines, exclude_lines = self._selection_extra()
        on_exists = ("overwrite"
                     if self.export_site_overwrite_cb.isChecked()
                     else "error")
        if self._epub_mode():
            self._start_worker(EpubWorker(
                vault, "epub_export", out_path=out_place, roots=roots,
                hops=self.export_site_hops_spin.value(),
                direction=self.export_site_direction_combo.currentText(),
                lang=self.export_site_lang_combo.currentText(),
                include_frontmatter=(
                    self.export_site_frontmatter_cb.isChecked()),
                extra=epub_model.call_args(
                    self.export_site_math_cb.isChecked(),
                    self.export_site_aliases_cb.isChecked(),
                    self.export_epub_title_edit.text(),
                    footnotes=self.export_site_footnotes_cb.isChecked(),
                    diagrams_on=self.export_site_diagrams_cb.isChecked(),
                    highlight=self.export_site_highlight_combo.currentData(),
                    author=self.export_epub_author_edit.text(),
                    description=self.export_epub_description_edit.text(),
                    publisher=self.export_epub_publisher_edit.text(),
                    rights=self.export_epub_rights_edit.text(),
                    cover=self.export_epub_cover_combo.currentData(),
                    component=component,
                    where_lines=where_lines,
                    exclude_lines=exclude_lines),
                on_exists=on_exists))
            return
        self._start_worker(ExportWorker(
            vault, "export", out_dir=out_place, roots=roots,
            hops=self.export_site_hops_spin.value(),
            direction=self.export_site_direction_combo.currentText(),
            lang=self.export_site_lang_combo.currentText(),
            include_frontmatter=self.export_site_frontmatter_cb.isChecked(),
            copy_attachments=self.export_site_attachments_cb.isChecked(),
            extra=export_html_model.call_args(
                self.export_site_math_cb.isChecked(),
                self.export_site_toc_cb.isChecked(),
                self.export_site_embeds_cb.isChecked(),
                theme=self.export_site_theme_combo.currentData(),
                aliases=self.export_site_aliases_cb.isChecked(),
                tag_pages=self.export_site_tag_pages_cb.isChecked(),
                date_pages=self.export_site_date_pages_cb.isChecked(),
                footnotes=self.export_site_footnotes_cb.isChecked(),
                diagrams_on=self.export_site_diagrams_cb.isChecked(),
                highlight=self.export_site_highlight_combo.currentData(),
                paper=self.export_site_paper_combo.currentData(),
                orientation=self.export_site_orientation_combo.currentData(),
                margin=self.export_site_margin_combo.currentData(),
                component=component,
                where_lines=where_lines,
                exclude_lines=exclude_lines),
            on_exists=on_exists))

    def open_out_dir(self):
        """Open the destination folder with the default app - on this
        click only, never on the export itself."""
        if self._last_out_dir is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self._last_out_dir)))

    def open_sitemap(self):
        """Open sitemap.html with the default app - on this click
        only, never on the export itself."""
        if self._last_out_dir is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(
            str(self._last_out_dir / "sitemap.html")))

    def shutdown_thread(self):
        """closeEvent help: wind the background run down before the
        window tears the thread reference apart (the pack pattern)."""
        try:
            running = self._export_thread is not None \
                and self._export_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._export_thread.quit()
            self._export_thread.wait(5000)
        self._remove_preview_temp()


class SlidesPage(QScrollArea):
    """The 2.16.0 slides page: one note as a browser-presented slide
    deck (sieve_notes.export_slides).  The vault folder and the one
    note ride the same relative-path writing the materials page's
    starting notes use; the split mode, the language and the
    attachment-copy flag ride the engine's own constants.  The browser
    check writes into the tray's own store (one fixed place per note,
    swept at startup) and opens the default browser, on its own click
    only.  The export writes into the folder you pick, on its own click
    only.  The tables carry the counts and the digest only - no note
    body leaves the screen."""

    def __init__(self, lang: str, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        try:
            db_path = getattr(storage, "db_path", None)
        except Exception:
            db_path = None
        self._settings_dir = (Path(db_path).resolve().parent
                              if db_path is not None
                              else Path.home() / ".sieve_tray")
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the vault input row (the notes shape: the drop delivery
        # fills slides_vault_edit through _FOLDER_INPUT_FIELDS)
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("slides_vault_label")), 0, 0)
        self.slides_vault_edit = QLineEdit()
        self.slides_vault_edit.setReadOnly(True)
        self.slides_vault_edit.setPlaceholderText(
            self._("slides_vault_placeholder"))
        self.slides_vault_edit.setToolTip(
            self._("slides_vault_tooltip"))
        vault_browse = QPushButton(self._("browse_folder"))
        icons.attach(vault_browse, "open")
        vault_browse.clicked.connect(self.choose_vault)
        grid.addWidget(self.slides_vault_edit, 0, 1)
        grid.addWidget(vault_browse, 0, 2)
        layout.addLayout(grid)

        # -- the note input row (one note, the same relative-path
        # writing the materials page's starting notes use)
        grid2 = QGridLayout()
        grid2.addWidget(QLabel(self._("slides_note_label")), 0, 0)
        self.slides_note_edit = QLineEdit()
        self.slides_note_edit.setPlaceholderText(
            self._("slides_note_placeholder"))
        self.slides_note_edit.setToolTip(
            self._("slides_note_tooltip"))
        grid2.addWidget(self.slides_note_edit, 0, 1)
        layout.addLayout(grid2)

        # -- the parameters: the split mode, the language and the
        # attachment-copy flag (the engine's own constants - Tray adds
        # no word)
        params = QGridLayout()
        params.addWidget(QLabel(self._("slides_split_label")), 0, 0)
        self.slides_split_combo = QComboBox()
        self.slides_split_combo.addItems(list(slides_model.split_words()))
        self.slides_split_combo.setToolTip(self._("slides_split_tooltip"))
        params.addWidget(self.slides_split_combo, 0, 1)
        params.addWidget(QLabel(self._("slides_lang_label")), 0, 2)
        self.slides_lang_combo = QComboBox()
        self.slides_lang_combo.addItems(list(SUPPORTED_LANGUAGES))
        self.slides_lang_combo.setCurrentText(normalize_language(lang))
        self.slides_lang_combo.setToolTip(self._("slides_lang_tooltip"))
        params.addWidget(self.slides_lang_combo, 0, 3)
        self.slides_attachments_cb = QCheckBox(
            self._("slides_attachments_cb"))
        self.slides_attachments_cb.setChecked(True)
        params.addWidget(self.slides_attachments_cb, 0, 4)
        params.setColumnStretch(5, 1)
        # v2.18.0: the theme, the alias resolution and the speaker-notes
        # handling (the words ride the engine's own EXPORT_THEMES and
        # EXPORT_SLIDES_SPEAKER_NOTES, the display names the per-word
        # keys; all start on the engine's own default).  All three ride
        # the settings, and the browser check carries the same choices
        # the export does.
        self.slides_theme_combo = QComboBox()
        for w in export_html_model.theme_words():
            self.slides_theme_combo.addItem(
                self._(export_html_model.theme_key(w)), w)
        self.slides_aliases_cb = QCheckBox(self._("aliases_resolve_cb"))
        self.slides_aliases_cb.setToolTip(self._("aliases_resolve_tooltip"))
        self.slides_speaker_combo = QComboBox()
        for w in export_html_model.speaker_notes_words():
            self.slides_speaker_combo.addItem(
                self._(export_html_model.speaker_notes_key(w)), w)
        params.addWidget(QLabel(self._("export_theme_label")), 1, 0)
        params.addWidget(self.slides_theme_combo, 1, 1)
        params.addWidget(self.slides_aliases_cb, 1, 2)
        params.addWidget(QLabel(self._("slides_speaker_label")), 1, 3)
        params.addWidget(self.slides_speaker_combo, 1, 4)
        # v2.23.0: the footnote draw choice (default off - the engine's
        # own default keeps the output byte-identical; on carries the
        # engine's own draw word, read from the engine's
        # EXPORT_FOOTNOTES, to the browser check and the export).  The
        # choice rides the settings.
        self.slides_footnotes_cb = QCheckBox(self._("footnotes_draw_cb"))
        self.slides_footnotes_cb.setToolTip(self._("footnotes_draw_tooltip"))
        params.addWidget(self.slides_footnotes_cb, 2, 0, 1, 2)
        # v2.27.0: the color-coding choice (the engine's own
        # EXPORT_HIGHLIGHT words; the combo starts on the engine's own
        # default - the plain run).  The choice rides the settings and
        # carries to the browser check and the export.
        self.slides_highlight_combo = QComboBox()
        for w in export_html_model.highlight_words():
            self.slides_highlight_combo.addItem(
                self._(export_html_model.highlight_key(w)), w)
        params.addWidget(QLabel(self._("export_highlight_label")), 2, 2)
        params.addWidget(self.slides_highlight_combo, 2, 3)
        self.slides_theme_combo.setToolTip(
            self._("export_theme_tooltip"))
        self.slides_speaker_combo.setToolTip(
            self._("slides_speaker_tooltip"))
        # v2.41.0: the diagram draw choice has no part in the slide
        # deck (the engine's slides lane takes no diagrams argument) -
        # the item shows disabled with its one-line reason
        self.slides_diagrams_cb = QCheckBox(self._("diagram_export_cb"))
        self.slides_diagrams_cb.setEnabled(False)
        params.addWidget(self.slides_diagrams_cb, 3, 0)
        self.slides_diagrams_note = QLabel(
            self._("diagrams_slides_unavailable"))
        self.slides_diagrams_note.setWordWrap(True)
        self.slides_diagrams_note.setStyleSheet("color: #82898f;")
        params.addWidget(self.slides_diagrams_note, 3, 1, 1, 3)
        layout.addLayout(params)
        self._restore_theme_combo(self.slides_theme_combo, "slides_theme")
        self.slides_aliases_cb.setChecked(self._stored_flag("slides_aliases"))
        self._restore_speaker_combo()
        self.slides_footnotes_cb.setChecked(
            self._stored_flag("slides_footnotes"))
        self._restore_word_combo(self.slides_highlight_combo,
                                 "slides_highlight",
                                 export_html_model.highlight_default_word())
        self.slides_theme_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(self.slides_theme_combo,
                                              "slides_theme"))
        self.slides_aliases_cb.toggled.connect(
            lambda on: self._store_flag("slides_aliases", on))
        self.slides_speaker_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(self.slides_speaker_combo,
                                              "slides_speaker_notes"))
        self.slides_footnotes_cb.toggled.connect(
            lambda on: self._store_flag("slides_footnotes", on))
        self.slides_highlight_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(self.slides_highlight_combo,
                                              "slides_highlight"))

        # -- the browser check row: the preview opens the default
        # browser, on this click only
        check_row = QHBoxLayout()
        self.slides_browser_button = QPushButton(
            self._("slides_browser_button"))
        self.slides_browser_button.setToolTip(
            self._("slides_browser_tooltip"))
        self.slides_browser_button.clicked.connect(self.run_browser_check)
        check_row.addWidget(self.slides_browser_button)
        self.slides_status_label = QLabel("")
        self.slides_status_label.setWordWrap(True)
        check_row.addWidget(self.slides_status_label, stretch=1)
        layout.addLayout(check_row)
        self.slides_progress = QProgressBar()
        self.slides_progress.setRange(0, 0)  # busy: no percent
        self.slides_progress.setVisible(False)
        layout.addWidget(self.slides_progress)

        # -- the result table (the counts and the digest only)
        layout.addWidget(QLabel(self._("slides_section_result")))
        self.slides_result_table = self._make_pairs_table()
        layout.addWidget(self.slides_result_table)

        # -- the export row: the destination, the alias choice and the
        # write button (the export runs on its own click only)
        out_row = QHBoxLayout()
        out_row.addWidget(QLabel(self._("slides_outdir_label")))
        self.slides_outdir_edit = QLineEdit()
        self.slides_outdir_edit.setReadOnly(True)
        self.slides_outdir_edit.setPlaceholderText(
            self._("slides_outdir_placeholder"))
        out_row.addWidget(self.slides_outdir_edit, stretch=1)
        self.slides_outdir_button = QPushButton(self._("browse_folder"))
        icons.attach(self.slides_outdir_button, "open")
        self.slides_outdir_button.clicked.connect(self.choose_out_dir)
        out_row.addWidget(self.slides_outdir_button)
        self.slides_alias_cb = QCheckBox(self._("slides_alias_cb"))
        out_row.addWidget(self.slides_alias_cb)
        layout.addLayout(out_row)

        actions = QHBoxLayout()
        self.slides_run_button = QPushButton(
            self._("slides_run_button"))
        self.slides_run_button.setToolTip(self._("slides_run_tooltip"))
        self.slides_run_button.setEnabled(False)
        self.slides_run_button.clicked.connect(self.run_export)
        self.slides_open_out_button = QPushButton(
            self._("slides_open_out_button"))
        self.slides_open_out_button.setToolTip(
            self._("slides_open_out_tooltip"))
        self.slides_open_out_button.setEnabled(False)
        self.slides_open_out_button.clicked.connect(self.open_out_dir)
        self.slides_open_slides_button = QPushButton(
            self._("slides_open_slides_button"))
        self.slides_open_slides_button.setToolTip(
            self._("slides_open_slides_tooltip"))
        self.slides_open_slides_button.setEnabled(False)
        self.slides_open_slides_button.clicked.connect(self.open_slides)
        # v2.18.0: the speaker-notes open - the same on-its-own-click
        # shape the two opens above ride; it lights when the last
        # export's return carries the notes file (the split choice's)
        self.slides_open_notes_button = QPushButton(
            self._("slides_open_notes_button"))
        self.slides_open_notes_button.setToolTip(
            self._("slides_open_notes_tooltip"))
        self.slides_open_notes_button.setEnabled(False)
        self.slides_open_notes_button.clicked.connect(
            self.open_speaker_notes)
        actions.addWidget(self.slides_run_button)
        actions.addWidget(self.slides_open_out_button)
        actions.addWidget(self.slides_open_slides_button)
        actions.addWidget(self.slides_open_notes_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self._last_out_dir: Path | None = None
        self._last_slides_path: Path | None = None
        self._last_notes_path: Path | None = None
        self._browser_check_out: Path | None = None
        self._slides_thread: QThread | None = None
        self._slides_worker: SlidesWorker | None = None
        # the export button lights when vault, note and out-dir are set
        self.slides_note_edit.textChanged.connect(self._update_run_enabled)
        self.slides_outdir_edit.textChanged.connect(self._update_run_enabled)
        self.slides_vault_edit.textChanged.connect(self._update_run_enabled)
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the widget helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_pairs_table() -> QTableWidget:
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    def _fill_pairs(self, rows) -> None:
        table = self.slides_result_table
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            for cell in (item_cell, value_cell):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    # ------------------------------------------------------------------
    # the stored choices (the editor page's way: "1" / "0" for the
    # flags, the engine's own word for the combos; a missing key reads
    # as the engine's own default - the defaults stay the plain runs)
    # ------------------------------------------------------------------

    def _stored_flag(self, key):
        if self.storage is None:
            return False
        try:
            return self.storage.get_setting(key) == "1"
        except Exception:
            return False

    def _store_flag(self, key, on):
        if self.storage is not None:
            self.storage.set_setting(key, "1" if on else "0")

    def _restore_theme_combo(self, combo, key):
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = export_html_model.theme_default_word()
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _restore_speaker_combo(self):
        combo = self.slides_speaker_combo
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting("slides_speaker_notes") or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = export_html_model.speaker_notes_default_word()
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _restore_word_combo(self, combo, key, default_word):
        """The combo whose items all carry the engine's own words: the
        stored word rides back when it is one of the items, the
        engine's own default word otherwise (the plain run)."""
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = default_word
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _store_combo_word(self, combo, key):
        if self.storage is not None:
            word = combo.currentData()
            if word is not None:
                self.storage.set_setting(key, str(word))

    # ------------------------------------------------------------------
    # the input rows
    # ------------------------------------------------------------------

    def choose_vault(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(
            self, self._("slides_vault_label"))
        if d:
            self.slides_vault_edit.setText(d)

    def choose_out_dir(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(
            self, self._("slides_outdir_label"))
        if d:
            self.slides_outdir_edit.setText(d)
            self._update_run_enabled()

    def fill_note_from_path(self, path):
        """A dropped .md note fills the note input with the note's
        relative path - the path relative to the vault when the vault
        is set, the full path otherwise (the same relative-path
        writing the materials page's starting notes use)."""
        vault = self.slides_vault_edit.text().strip()
        try:
            rel = Path(path).relative_to(vault)
            note = rel.as_posix()
        except (ValueError, OSError):
            note = str(path)
        # the engine accepts the note path with or without the .md
        # suffix; strip it for the display (the materials page's
        # convention)
        if note.endswith(".md"):
            note = note[:-3]
        self.slides_note_edit.setText(note)

    # ------------------------------------------------------------------
    # the run (the browser check and the export ride one worker lane)
    # ------------------------------------------------------------------

    def _vault_path(self):
        text = self.slides_vault_edit.text().strip()
        return Path(text) if text else None

    def _note_text(self):
        return self.slides_note_edit.text().strip()

    def _note_for_engine(self):
        """The note path the engine receives: the relative path with
        the ``.md`` suffix (the engine looks for the file by the path
        as written; the page's input carries the path without the
        suffix - the same convention the materials page's starting
        notes use - so the suffix rides the call here)."""
        note = self._note_text()
        if note and not note.endswith(".md"):
            note = note + ".md"
        return note

    def _update_run_enabled(self):
        self.slides_run_button.setEnabled(
            bool(self.slides_vault_edit.text().strip())
            and bool(self.slides_note_edit.text().strip())
            and bool(self.slides_outdir_edit.text().strip()))

    def _speaker_extra(self):
        """The engine call arguments of the theme, the alias resolution,
        the speaker-notes handling, the footnote draw choice and the
        color-coding choice - one assembly for the browser check and
        the export (the pure layer suppresses the engine's own
        defaults)."""
        return export_html_model.call_args(
            math_on=False, toc_on=False,
            theme=self.slides_theme_combo.currentData(),
            aliases=self.slides_aliases_cb.isChecked(),
            speaker_notes=self.slides_speaker_combo.currentData(),
            footnotes=self.slides_footnotes_cb.isChecked(),
            highlight=self.slides_highlight_combo.currentData())

    def run_browser_check(self):
        """The browser check: the note renders to one slide-deck HTML
        file in the tray's own store (one fixed folder per note,
        reused with overwrite, the vault never written) and the
        default browser opens it - on this click only, never
        automatically."""
        vault = self._vault_path()
        note = self._note_for_engine()
        if vault is None or not note:
            return
        self.slides_browser_button.setEnabled(False)
        check_out = slides_model.browser_check_note_dir(
            self._settings_dir, self._note_text())
        self._browser_check_out = check_out
        started = self._start_worker(SlidesWorker(
            vault, "browser_check", note=note,
            out_dir=str(check_out),
            split=self.slides_split_combo.currentText(),
            lang=self.slides_lang_combo.currentText(),
            copy_attachments=self.slides_attachments_cb.isChecked(),
            on_exists="overwrite", extra=self._speaker_extra()))
        if not started:
            self.slides_browser_button.setEnabled(True)

    def run_export(self):
        """The export writes the slide deck into the picked folder, on
        this click only - the result fills the table on success, the
        refusal guidance shows on a failure."""
        vault = self._vault_path()
        note = self._note_for_engine()
        out_dir = self.slides_outdir_edit.text().strip()
        if vault is None or not note or not out_dir:
            return
        on_exists = ("alias" if self.slides_alias_cb.isChecked()
                     else "error")
        self._start_worker(SlidesWorker(
            vault, "export", note=note, out_dir=out_dir,
            split=self.slides_split_combo.currentText(),
            lang=self.slides_lang_combo.currentText(),
            copy_attachments=self.slides_attachments_cb.isChecked(),
            on_exists=on_exists, extra=self._speaker_extra()))

    def _start_worker(self, worker: SlidesWorker):
        try:
            running = self._slides_thread is not None \
                and self._slides_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._slides_thread.quit()
            if not self._slides_thread.wait(5000):
                return False
        self._set_running(True)
        self._slides_thread = QThread(self)
        self._slides_worker = worker
        worker.moveToThread(self._slides_thread)
        self._slides_thread.started.connect(worker.run)
        worker.progress.connect(self._on_progress)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        worker.finished.connect(self._slides_thread.quit)
        worker.failed.connect(self._slides_thread.quit)
        self._slides_thread.finished.connect(
            self._slides_thread.deleteLater)
        self._slides_thread.start()
        return True

    def _set_running(self, running: bool):
        self.slides_browser_button.setEnabled(not running)
        self.slides_run_button.setEnabled(not running)
        self.slides_progress.setVisible(running)

    def _on_progress(self, step: str):
        self.slides_status_label.setText(step)

    def _on_failed(self, message: str):
        self._set_running(False)
        self.slides_status_label.setText(message)

    def _on_finished(self, payload):
        job, result = payload
        self._set_running(False)
        if result.get("error"):
            self._fill_pairs([])
            self.slides_status_label.setText(self._(
                slides_model.error_key(result["error"])))
            return
        self._fill_pairs(slides_model.result_rows(result, tr_fn=self._))
        if job == "browser_check":
            self.slides_status_label.setText(
                self._("slides_status_browser_done"))
            if self._browser_check_out:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(
                    str(self._browser_check_out / result["path"])))
            return
        self.slides_status_label.setText(self._("slides_status_exported"))
        out_dir = Path(self.slides_outdir_edit.text())
        self._last_out_dir = out_dir
        self._last_slides_path = out_dir / result["path"]
        self.slides_open_out_button.setEnabled(True)
        self.slides_open_slides_button.setEnabled(True)
        # v2.18.0: the speaker-notes file lights its own open button -
        # only when the return carries one (the split choice's)
        notes_path = result.get("notes_path")
        if notes_path:
            self._last_notes_path = out_dir / notes_path
            self.slides_open_notes_button.setEnabled(True)
        else:
            self._last_notes_path = None
            self.slides_open_notes_button.setEnabled(False)

    # ------------------------------------------------------------------
    # the two opens
    # ------------------------------------------------------------------

    def open_out_dir(self):
        if self._last_out_dir is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self._last_out_dir)))

    def open_slides(self):
        if self._last_slides_path is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self._last_slides_path)))

    def open_speaker_notes(self):
        """Open the written speaker notes file with the default app -
        on this click only, never on the export itself."""
        if self._last_notes_path is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self._last_notes_path)))

    def shutdown_thread(self):
        try:
            running = self._slides_thread is not None \
                and self._slides_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._slides_thread.quit()
            self._slides_thread.wait(5000)


class AttachmentsPage(QScrollArea):
    """The 2.14.0 attachments page: a read-only look at a vault's
    attachments (sieve_notes.attachments_vault) - which notes use each
    one, which are unused, which share the same bytes.  One 観測 click
    runs the engine once with its own defaults; the filter choice only
    reshapes the visible rows and never runs the engine again; the row
    click lights up the row's duplicate companions; the two row
    actions (the path copy, the folder reveal) and the save ride their
    own clicks only.  The page is a look only - it carries no delete,
    move or merge control and never touches a file."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the vault input row (the notes shape: the drop delivery
        # fills attachments_vault_edit through _FOLDER_INPUT_FIELDS)
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("attachments_vault_label")), 0, 0)
        self.attachments_vault_edit = QLineEdit()
        self.attachments_vault_edit.setReadOnly(True)
        self.attachments_vault_edit.setPlaceholderText(
            self._("attachments_vault_placeholder"))
        self.attachments_vault_edit.setToolTip(
            self._("attachments_vault_tooltip"))
        vault_browse = QPushButton(self._("browse_folder"))
        icons.attach(vault_browse, "open")
        vault_browse.clicked.connect(self.choose_vault)
        grid.addWidget(self.attachments_vault_edit, 0, 1)
        grid.addWidget(vault_browse, 0, 2)
        layout.addLayout(grid)

        # -- the run row: the observation runs on this click only
        run_row = QHBoxLayout()
        self.attachments_run_button = QPushButton(
            self._("attachments_run_button"))
        self.attachments_run_button.setToolTip(
            self._("attachments_run_tooltip"))
        self.attachments_run_button.clicked.connect(self.run_observe)
        self.attachments_status_label = QLabel("")
        self.attachments_status_label.setWordWrap(True)
        run_row.addWidget(self.attachments_run_button)
        run_row.addWidget(self.attachments_status_label, stretch=1)
        layout.addLayout(run_row)
        self.attachments_progress = QProgressBar()
        self.attachments_progress.setRange(0, 0)  # busy: no percent
        self.attachments_progress.setVisible(False)
        layout.addWidget(self.attachments_progress)

        # -- the summary table (the engine's own totals, verbatim)
        layout.addWidget(QLabel(self._("attachments_summary_title")))
        self.attachments_summary_table = self._make_pairs_table()
        layout.addWidget(self.attachments_summary_table)

        # -- the filter row: the display-only choice, the engine never
        # runs again on a change
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel(self._("attachments_filter_label")))
        self.attachments_filter_combo = QComboBox()
        # the four choices: all, the engine's own two state words
        # (referenced, unreferenced) and the duplicate choice - Tray
        # adds no word beyond the two display-only keys (all,
        # duplicates)
        self.attachments_filter_combo.addItem(
            self._("attachments_filter_all"), "all")
        self.attachments_filter_combo.addItem(
            self._("attachments_filter_unreferenced"), "unreferenced")
        self.attachments_filter_combo.addItem(
            self._("attachments_filter_referenced"), "referenced")
        self.attachments_filter_combo.addItem(
            self._("attachments_filter_duplicates"), "duplicates")
        self.attachments_filter_combo.currentIndexChanged.connect(
            self._refill_list)
        self.attachments_filter_combo.setEnabled(False)
        filter_row.addWidget(self.attachments_filter_combo)
        filter_row.addStretch(1)
        layout.addLayout(filter_row)

        # -- the list table: the engine's own rows, the state word and
        # the full sha256 verbatim; the row click lights the row's
        # duplicate companions; a double click on the hash cell copies
        # it (the only cell the request names as copyable in full)
        self.attachments_table = QTableWidget(0, 5)
        self.attachments_table.setHorizontalHeaderLabels([
            self._("attachments_col_path"),
            self._("attachments_col_bytes"),
            self._("attachments_col_refs"),
            self._("attachments_col_state"),
            self._("attachments_col_sha256")])
        self.attachments_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        self.attachments_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.attachments_table.setSelectionBehavior(QTableWidget.SelectRows)
        # the list keeps the engine's own order (the request's own rule:
        # "attachments を、返り値の並びのまま") - sorting stays off
        self.attachments_table.setSortingEnabled(False)
        self.attachments_table.itemSelectionChanged.connect(
            self._update_row_actions)
        self.attachments_table.itemDoubleClicked.connect(
            self._on_hash_double_click)
        layout.addWidget(self.attachments_table, stretch=1)

        # -- the row actions: the copy and the reveal ride their own
        # clicks (the opens never fire by themselves); no delete, no
        # move - the page is a look only
        actions = QHBoxLayout()
        self.attachments_copy_button = QPushButton(
            self._("attachments_copy_button"))
        self.attachments_copy_button.setToolTip(
            self._("attachments_copy_tooltip"))
        self.attachments_copy_button.setEnabled(False)
        self.attachments_copy_button.clicked.connect(self.copy_path)
        self.attachments_show_folder_button = QPushButton(
            self._("attachments_show_folder_button"))
        self.attachments_show_folder_button.setToolTip(
            self._("attachments_show_folder_tooltip"))
        self.attachments_show_folder_button.setEnabled(False)
        self.attachments_show_folder_button.clicked.connect(
            self.show_folder)
        self.attachments_save_button = QPushButton(
            self._("attachments_save_button"))
        self.attachments_save_button.setToolTip(
            self._("attachments_save_tooltip"))
        self.attachments_save_button.setEnabled(False)
        self.attachments_save_button.clicked.connect(self.save_result)
        actions.addWidget(self.attachments_copy_button)
        actions.addWidget(self.attachments_show_folder_button)
        actions.addWidget(self.attachments_save_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self._last_result = None      # the engine's return, verbatim
        self._attachments_thread: QThread | None = None
        self._attachments_worker: AttachmentsWorker | None = None
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the widget helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_pairs_table() -> QTableWidget:
        """The two-column (item / value) table the totals ride (the
        notes page's shape).  Sorting stays off: the row order is the
        engine's own layout."""
        table = QTableWidget(0, 2)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        return table

    def _fill_pairs_table(self, table: QTableWidget, rows) -> None:
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            item_cell.setFlags(item_cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
            value_cell.setFlags(value_cell.flags()
                                & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    def choose_vault(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(
            self, self._("attachments_vault_label"))
        if d:
            self.attachments_vault_edit.setText(d)

    # ------------------------------------------------------------------
    # the run (one observation at a time, the notes pattern)
    # ------------------------------------------------------------------

    def run_observe(self):
        """The observation runs on this click only: attachments_vault
        with the engine's own defaults, once."""
        vault = self.attachments_vault_edit.text()
        if not vault:
            return
        try:
            running = self._attachments_thread is not None \
                and self._attachments_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._attachments_thread.quit()
            if not self._attachments_thread.wait(5000):
                return
        self._set_running(True)
        self._attachments_thread = QThread(self)
        self._attachments_worker = AttachmentsWorker(Path(vault))
        self._attachments_worker.moveToThread(self._attachments_thread)
        self._attachments_thread.started.connect(
            self._attachments_worker.run)
        self._attachments_worker.progress.connect(self._on_progress)
        self._attachments_worker.finished.connect(self._on_finished)
        self._attachments_worker.failed.connect(self._on_failed)
        self._attachments_worker.finished.connect(
            self._attachments_thread.quit)
        self._attachments_worker.failed.connect(
            self._attachments_thread.quit)
        self._attachments_thread.finished.connect(
            self._attachments_thread.deleteLater)
        self._attachments_thread.start()

    def _set_running(self, running: bool):
        self.attachments_run_button.setEnabled(not running)
        self.attachments_progress.setVisible(running)

    def _on_progress(self, step: str):
        # the engine's own command word, as-is
        self.attachments_status_label.setText(step)

    def _on_failed(self, message: str):
        self._set_running(False)
        self.attachments_status_label.setText(message)

    def _on_finished(self, payload):
        job, result = payload
        self._set_running(False)
        self.attachments_status_label.setText("")
        if result.get("error"):
            # a closed-vocabulary refusal: the one guidance string the
            # word maps to (the mapping lives in the i18n layer)
            self._last_result = None
            self._fill_summary([])
            self._refill_list()
            self.attachments_status_label.setText(self._(
                attachments_model.error_key(result["error"])))
            return
        self._last_result = result
        self._fill_summary(attachments_model.summary_rows(result))
        self._refill_list()
        if not result.get("attachments"):
            # an empty vault is not an error: the tables stay empty and
            # one line says so
            self.attachments_status_label.setText(
                self._("attachments_empty"))
        self.attachments_save_button.setEnabled(bool(result.get("attachments")))

    def _fill_summary(self, rows) -> None:
        self._fill_pairs_table(self.attachments_summary_table, rows)

    # ------------------------------------------------------------------
    # the display-only filter and the list fill
    # ------------------------------------------------------------------

    def _refill_list(self):
        """The list refill: the engine's own rows through the display
        filter - the engine never runs again here."""
        if self._last_result is None:
            rows = []
        else:
            rows = attachments_model.filter_rows(
                attachments_model.attachment_rows(self._last_result),
                self.attachments_filter_combo.currentData(),
                self._last_result.get("duplicates") or ())
        self._fill_list(rows)
        self.attachments_filter_combo.setEnabled(
            self._last_result is not None)

    def _fill_list(self, rows) -> None:
        table = self.attachments_table
        # the engine's own order, kept on every refill - no sorting
        # anywhere on this table
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [row.get("path"), row.get("bytes"),
                      row.get("referenced_by"), row.get("state"),
                      row.get("sha256")]
            for c, value in enumerate(values):
                cell = QTableWidgetItem("" if value is None else str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                # the state word and the hash carry their own data, so
                # the row actions and the double-click copy read the
                # engine's own values, never the rendered text
                if c == 0:
                    cell.setData(Qt.ItemDataRole.UserRole,
                                 row.get("path"))
                elif c == 4:
                    cell.setData(Qt.ItemDataRole.UserRole,
                                 row.get("sha256"))
                table.setItem(r, c, cell)

    def _selected_row(self):
        """The selected row of the list (the engine's own dict), or
        None."""
        items = self.attachments_table.selectedItems()
        if not items:
            return None
        r = items[0].row()
        path_item = self.attachments_table.item(r, 0)
        if path_item is None or self._last_result is None:
            return None
        path = path_item.data(Qt.ItemDataRole.UserRole)
        for row in attachments_model.attachment_rows(self._last_result):
            if row.get("path") == path:
                return row
        return None

    # ------------------------------------------------------------------
    # the duplicate companions (the row click's own highlight)
    # ------------------------------------------------------------------

    def _update_row_actions(self):
        """The row click: the two row actions follow the selection, and
        a row inside a duplicate group lights its companions up (the
        engine's own duplicates entry, verbatim paths)."""
        row = self._selected_row()
        has = row is not None
        self.attachments_copy_button.setEnabled(has)
        self.attachments_show_folder_button.setEnabled(has)
        self._clear_list_highlight()
        if not has:
            return
        group = attachments_model.duplicate_group(
            self._last_result, row.get("path"))
        if not group:
            return
        group_set = set(group)
        for r in range(self.attachments_table.rowCount()):
            item = self.attachments_table.item(r, 0)
            if item is not None and item.data(
                    Qt.ItemDataRole.UserRole) in group_set:
                for c in range(self.attachments_table.columnCount()):
                    cell = self.attachments_table.item(r, c)
                    if cell is not None:
                        cell.setBackground(FLAGGED_BG)

    def _clear_list_highlight(self):
        for r in range(self.attachments_table.rowCount()):
            for c in range(self.attachments_table.columnCount()):
                cell = self.attachments_table.item(r, c)
                if cell is not None:
                    cell.setBackground(QColor())

    # ------------------------------------------------------------------
    # the explicit lanes: the copy, the reveal, the save, the hash copy
    # ------------------------------------------------------------------

    def _on_hash_double_click(self, item):
        """A double click on the hash cell copies the full sha256 - on
        this click only, and only the hash column."""
        if item.column() != 4:
            return
        sha = item.data(Qt.ItemDataRole.UserRole)
        if not sha:
            return
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(str(sha))
        self.attachments_status_label.setText(
            self._("attachments_copy_done"))

    def copy_path(self):
        """The clipboard write runs on this click only - the fill and
        the selection never touch the clipboard.  The copied text is
        the row's vault-relative path, the engine's own value."""
        row = self._selected_row()
        if row is None:
            return
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(str(row.get("path")))
        self.attachments_status_label.setText(
            self._("attachments_copy_done"))

    def show_folder(self):
        """Open the row's folder with the default app - on this click
        only, never on the fill.  The folder is the vault joined with
        the row's own relative path's parent."""
        row = self._selected_row()
        if row is None:
            return
        vault = self.attachments_vault_edit.text().strip()
        if not vault:
            return
        rel = str(row.get("path") or "")
        folder = vault if "/" not in rel else \
            str(Path(vault, *rel.split("/")[:-1]))
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def save_result(self):
        """The save runs on this click only: the engine's own return
        value as one JSON text (the paths, the counts and the hashes -
        no note body rides it), LF bytes on every OS."""
        if self._last_result is None:
            return
        from PySide6.QtWidgets import QFileDialog
        path, _f = QFileDialog.getSaveFileName(
            self, self._("attachments_save_button"), "attachments.json")
        if not path:
            return
        Path(path).write_bytes(
            attachments_model.result_to_bytes(self._last_result))
        self.attachments_status_label.setText(
            self._("attachments_saved_status"))

    def shutdown_thread(self):
        """closeEvent help: wind the background run down before the
        window tears the thread reference apart (the notes pattern)."""
        try:
            running = self._attachments_thread is not None \
                and self._attachments_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._attachments_thread.quit()
            self._attachments_thread.wait(5000)


class ProbeWorker(QObject):
    """Runs one probe command on a background thread (the notes
    pattern: the call can take up to seconds, so the page never runs
    it on the UI thread).  The argument list is captured at start -
    the worker reads none of the widgets.  The call is the engine's
    own command line entry, run in this process, with both output
    channels captured; the result is the pure layer's own dict (the
    exit code, the two channel texts, the parsed JSON and the closed
    error word).  Nothing here writes to disk, and the raw JSON never
    leaves the worker: the page renders the shaped tables only."""

    progress = Signal(str)
    finished = Signal(object)   # (job, result dict)
    failed = Signal(str)

    def __init__(self, job, argv):
        super().__init__()
        self.job = job
        self.argv = list(argv)

    def run(self):
        try:
            result = probe_model.call_probe(self.argv)
            self.progress.emit(self.job)
            self.finished.emit((self.job, result))
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


class ProbePage(QScrollArea):
    """The 2.22.0 Probe page: a read-only look at collected one-word
    answer files - how close the observation's distribution stays to
    the declared reference distributions, as tables.  Four runs (the
    compare, the stability, the coverage and the series) ride the
    engine's own command line entry, called in this process on a
    background thread.  Every value shown is a verbatim piece of the
    engine's JSON: numbers arrive as strings and stay strings, a
    ``null`` becomes the empty cell, and the page computes nothing,
    rounds nothing and writes nothing to disk.  The answer strings
    never reach the page - the engine's JSON carries counts and closed
    words only, and the raw JSON is never shown or saved.  The error
    results show the reason word's own guide sentence; the closed
    words ride the probe module's constants (Tray carries no copy)."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("probe_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        # -- the two file inputs: the ordered observation files (one
        # file per line) and the reference rows (name=file, or a bare
        # path whose name is the file's stem).  The picks append; the
        # clear empties; both fields are the page's own and share
        # nothing with the other pages' inputs.
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("probe_obs_label")), 0, 0,
                       QtCore.Qt.AlignmentFlag.AlignTop)
        self.probe_obs_edit = QPlainTextEdit()
        self.probe_obs_edit.setReadOnly(True)
        self.probe_obs_edit.setPlaceholderText(self._("probe_obs_label"))
        self.probe_obs_edit.setToolTip(self._("probe_obs_tooltip"))
        self.probe_obs_edit.setMaximumHeight(72)
        grid.addWidget(self.probe_obs_edit, 0, 1)
        grid.addLayout(self._pick_buttons("probe_obs_pick",
                                          "probe_obs_clear",
                                          self.choose_obs_files,
                                          self.clear_obs_files,
                                          "probe_obs_pick_button"), 0, 2)
        grid.addWidget(QLabel(self._("probe_refs_label")), 1, 0,
                       QtCore.Qt.AlignmentFlag.AlignTop)
        self.probe_refs_edit = QPlainTextEdit()
        self.probe_refs_edit.setPlaceholderText(self._("probe_refs_label"))
        self.probe_refs_edit.setToolTip(self._("probe_refs_tooltip"))
        self.probe_refs_edit.setMaximumHeight(72)
        # the declared-reference combo rides the reference rows: a
        # name edit or a pick refreshes the choices, keeping the
        # current one when it survives
        self.probe_refs_edit.textChanged.connect(self._refresh_declare)
        grid.addWidget(self.probe_refs_edit, 1, 1)
        grid.addLayout(self._pick_buttons("probe_refs_pick",
                                          "probe_refs_clear",
                                          self.choose_ref_files,
                                          self.clear_ref_files,
                                          "probe_refs_pick_button"), 1, 2)
        grid.addWidget(QLabel(self._("probe_declare_label")), 2, 0)
        self.probe_declare_combo = QComboBox()
        self.probe_declare_combo.setToolTip(self._("probe_declare_tooltip"))
        grid.addWidget(self.probe_declare_combo, 2, 1)
        thr_row = QHBoxLayout()
        self.probe_min_samples_edit = QLineEdit()
        self.probe_min_samples_edit.setToolTip(
            self._("probe_min_samples_tooltip"))
        self.probe_min_cells_edit = QLineEdit()
        self.probe_min_cells_edit.setToolTip(self._("probe_min_cells_tooltip"))
        self.probe_top_edit = QLineEdit()
        self.probe_top_edit.setToolTip(self._("probe_top_tooltip"))
        thr_row.addWidget(QLabel(self._("probe_min_samples_label")))
        thr_row.addWidget(self.probe_min_samples_edit)
        thr_row.addWidget(QLabel(self._("probe_min_cells_label")))
        thr_row.addWidget(self.probe_min_cells_edit)
        thr_row.addWidget(QLabel(self._("probe_top_label")))
        thr_row.addWidget(self.probe_top_edit)
        self.probe_gaps_cb = QCheckBox(self._("probe_gaps_cb"))
        self.probe_gaps_cb.setToolTip(self._("probe_gaps_tooltip"))
        thr_row.addWidget(self.probe_gaps_cb)
        thr_row.addStretch(1)
        grid.addLayout(thr_row, 3, 1)
        layout.addLayout(grid)

        run_row = QHBoxLayout()
        self.probe_run_compare_button = QPushButton(
            self._("probe_run_compare"))
        self.probe_run_compare_button.setToolTip(
            self._("probe_run_compare_tooltip"))
        self.probe_run_compare_button.clicked.connect(self.run_compare)
        self.probe_run_stability_button = QPushButton(
            self._("probe_run_stability"))
        self.probe_run_stability_button.setToolTip(
            self._("probe_run_stability_tooltip"))
        self.probe_run_stability_button.clicked.connect(self.run_stability)
        self.probe_run_coverage_button = QPushButton(
            self._("probe_run_coverage"))
        self.probe_run_coverage_button.setToolTip(
            self._("probe_run_coverage_tooltip"))
        self.probe_run_coverage_button.clicked.connect(self.run_coverage)
        self.probe_run_series_button = QPushButton(self._("probe_run_series"))
        icons.attach(self.probe_run_series_button, "run")
        self.probe_run_series_button.setToolTip(
            self._("probe_run_series_tooltip"))
        self.probe_run_series_button.clicked.connect(self.run_series)
        self.probe_status_label = QLabel("")
        for button in (self.probe_run_compare_button,
                       self.probe_run_stability_button,
                       self.probe_run_coverage_button,
                       self.probe_run_series_button):
            run_row.addWidget(button)
        run_row.addWidget(self.probe_status_label, stretch=1)
        layout.addLayout(run_row)

        self.probe_progress = QProgressBar()
        self.probe_progress.setRange(0, 0)  # busy: the engine gives no %
        self.probe_progress.setVisible(False)
        layout.addWidget(self.probe_progress)

        self.probe_notice_label = QLabel("")
        self.probe_notice_label.setWordWrap(True)
        layout.addWidget(self.probe_notice_label)

        # -- the results area: rebuilt per run - the summary table
        # first, then one table per engine table, in the engine's own
        # order.  The widgets carry no object names: the tests read
        # the page's own list (probe_result_tables).
        self.probe_results_area = QWidget(self)
        self._results_layout = QVBoxLayout(self.probe_results_area)
        self._results_layout.setContentsMargins(0, 0, 0, 0)
        self.probe_result_tables = []
        layout.addWidget(self.probe_results_area)
        layout.addStretch(1)

        self._probe_thread: QThread | None = None
        self._probe_worker: ProbeWorker | None = None
        self.setWidget(content)

    # ------------------------------------------------------------------
    # the small builders and the display
    # ------------------------------------------------------------------

    def _pick_buttons(self, pick_key, clear_key, pick_slot, clear_slot,
                      attr):
        """The pick and the clear column of one file input.  The pick
        button stays on the page under ``attr`` (the tests click it
        for real)."""
        box = QVBoxLayout()
        pick = QPushButton(self._(pick_key))
        pick.clicked.connect(pick_slot)
        clear = QPushButton(self._(clear_key))
        clear.clicked.connect(clear_slot)
        setattr(self, attr, pick)
        box.addWidget(pick)
        box.addWidget(clear)
        box.addStretch(1)
        return box

    @staticmethod
    def _result_table(headers):
        """One read-only table with the engine's own column order."""
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        return table

    def _display(self, cell):
        """One table cell: a ``key`` cell resolves through i18n (the
        closed words ride their own keys), a ``text`` cell shows as it
        arrived."""
        kind, value = cell
        if kind == "key":
            return self._(value)
        return value

    # ------------------------------------------------------------------
    # the inputs
    # ------------------------------------------------------------------

    def choose_obs_files(self):
        files, _filter = QFileDialog.getOpenFileNames(
            self, self._("probe_obs_label"))
        if not files:
            return
        lines = [line for line in self.probe_obs_edit.toPlainText()
                 .splitlines() if line.strip()]
        self.probe_obs_edit.setPlainText("\n".join(lines + list(files)))

    def clear_obs_files(self):
        self.probe_obs_edit.setPlainText("")

    def choose_ref_files(self):
        files, _filter = QFileDialog.getOpenFileNames(
            self, self._("probe_refs_label"))
        if not files:
            return
        lines = [line for line in self.probe_refs_edit.toPlainText()
                 .splitlines() if line.strip()]
        self.probe_refs_edit.setPlainText("\n".join(lines + list(files)))

    def clear_ref_files(self):
        self.probe_refs_edit.setPlainText("")

    def _refresh_declare(self):
        """The declared-reference choices ride the reference rows (the
        duplicate names never reach the combo - the parse hands the
        error back before any row is kept)."""
        refs, _error = probe_model.parse_reference_lines(
            self.probe_refs_edit.toPlainText())
        names = [name for name, _path in refs]
        current = self.probe_declare_combo.currentText()
        self.probe_declare_combo.clear()
        self.probe_declare_combo.addItems(names)
        if current in names:
            self.probe_declare_combo.setCurrentText(current)

    def _obs_paths(self):
        return probe_model.obs_paths(self.probe_obs_edit.toPlainText())

    def _threshold(self, name):
        """One threshold as typed (stripped); an empty value hands
        ``None`` back, so the call carries no argument at all."""
        edit = getattr(self, "probe_" + name + "_edit")
        text = edit.text().strip()
        return text or None

    # ------------------------------------------------------------------
    # the runs (one call at a time, the page never blocks)
    # ------------------------------------------------------------------

    def _prepare(self, *, need_refs=False, need_declare=False,
                 series=False):
        """The shared pre-checks of the four runs: the observation
        files, the reference rows and the declared name.  A refused
        run shows its own guide and hands ``None`` back (no call)."""
        paths = self._obs_paths()
        if not paths:
            self.probe_notice_label.setText(
                self._("probe_need_observation"))
            return None
        if series and len(paths) < 2:
            self.probe_notice_label.setText(self._("probe_need_series"))
            return None
        refs, error = probe_model.parse_reference_lines(
            self.probe_refs_edit.toPlainText())
        if error:
            self.probe_notice_label.setText(
                self._guide_for_word(error))
            return None
        if need_refs and not refs:
            self.probe_notice_label.setText(
                self._guide_for_word(
                    probe_model.missing_reference_word()))
            return None
        declare = self.probe_declare_combo.currentText().strip()
        if need_declare and not declare:
            self.probe_notice_label.setText(self._("probe_need_declare"))
            return None
        self.probe_notice_label.setText("")
        return paths, refs, declare

    def _guide_for_word(self, word):
        """One closed reason word's own guide sentence, read off the
        probe module's word map; a word outside the map (a future
        engine's) keeps the generic guide."""
        key = probe_model.word_display_key(word)
        return self._(key) if key else self._("probe_usage_error")

    def run_compare(self):
        got = self._prepare(need_refs=True, need_declare=True)
        if not got:
            return
        paths, refs, declare = got
        argv = probe_model.compare_argv(
            paths[0], refs, declare,
            self._threshold("min_samples"), self._threshold("min_cells"),
            self._threshold("top"))
        self._start_probe_worker("compare", argv)

    def run_stability(self):
        got = self._prepare()
        if not got:
            return
        paths, _refs, _declare = got
        argv = probe_model.stability_argv(
            paths[0], self._threshold("min_samples"),
            self._threshold("min_cells"))
        self._start_probe_worker("stability", argv)

    def run_coverage(self):
        got = self._prepare(need_refs=True)
        if not got:
            return
        paths, refs, _declare = got
        argv = probe_model.coverage_argv(paths[0], refs)
        self._start_probe_worker("coverage", argv)

    def run_series(self):
        got = self._prepare(need_refs=True, need_declare=True, series=True)
        if not got:
            return
        paths, refs, declare = got
        argv = probe_model.series_argv(
            paths, refs, declare, self._threshold("min_samples"),
            self._threshold("min_cells"), self.probe_gaps_cb.isChecked())
        self._start_probe_worker("series", argv)

    def _start_probe_worker(self, job, argv):
        """The common thread wiring (the notes shape): one call at a
        time, the page never blocks."""
        try:
            running = self._probe_thread is not None \
                and self._probe_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            self._probe_thread.quit()
            if not self._probe_thread.wait(5000):
                return
        self._set_running(True)
        self._probe_thread = QThread(self)
        self._probe_worker = ProbeWorker(job, argv)
        self._probe_worker.moveToThread(self._probe_thread)
        self._probe_thread.started.connect(self._probe_worker.run)
        self._probe_worker.progress.connect(self._on_probe_progress)
        self._probe_worker.finished.connect(self._on_probe_finished)
        self._probe_worker.failed.connect(self._on_probe_failed)
        self._probe_worker.finished.connect(self._probe_thread.quit)
        self._probe_worker.failed.connect(self._probe_thread.quit)
        self._probe_thread.finished.connect(self._probe_thread.deleteLater)
        self._probe_thread.start()

    def _set_running(self, running: bool):
        for button in (self.probe_run_compare_button,
                       self.probe_run_stability_button,
                       self.probe_run_coverage_button,
                       self.probe_run_series_button):
            button.setEnabled(not running)
        self.probe_progress.setVisible(running)

    def _on_probe_progress(self, _step: str):
        pass  # the call carries no intermediate steps

    def _on_probe_failed(self, message: str):
        self._set_running(False)
        self.probe_notice_label.setText(message)

    def _on_probe_finished(self, payload):
        job, result = payload
        self._set_running(False)
        self.probe_status_label.setText(self._(
            "probe_run_status", command=self._("probe_run_" + job),
            n=result.get("exit_code")))
        doc = result.get("json")
        if doc is None:
            # an error result: the reason word's own guide (or the
            # generic one), and the old tables stay cleared
            self._clear_results()
            self.probe_notice_label.setText(
                self._guide_for_word(result.get("error_word")))
            return
        self.probe_notice_label.setText("")
        view = probe_model.view(doc, job)
        if view is None:
            self._clear_results()
            return
        self._fill_view(view)
        # the too-few result keeps its tables and adds its own guide
        if view.get("status_word") == probe_model.too_few_word():
            self.probe_notice_label.setText(self._("probe_notice_too_few"))

    # ------------------------------------------------------------------
    # the fills (every value a verbatim piece of the engine's JSON)
    # ------------------------------------------------------------------

    def _clear_results(self):
        while self._results_layout.count():
            item = self._results_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            inner = item.layout()
            if inner is not None:
                self._drop_layout(inner)
        self.probe_result_tables = []

    def _drop_layout(self, inner):
        """The nested layouts (none today) would leave child widgets
        behind - the helper exists so the clear stays complete."""
        while inner.count():
            item = inner.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _fill_view(self, view):
        self._clear_results()
        if view.get("summary"):
            table = self._result_table([self._("probe_col_item"),
                                        self._("probe_col_value")])
            rows = view["summary"]
            table.setRowCount(len(rows))
            for r, (label_key, cell) in enumerate(rows):
                table.setItem(r, 0, QTableWidgetItem(self._(label_key)))
                table.setItem(r, 1, QTableWidgetItem(self._display(cell)))
            self._fit_height(table)
            self._results_layout.addWidget(table)
            self.probe_result_tables.append(table)
        for t in view.get("tables") or []:
            title = QLabel(self._display(t["title"]))
            self._results_layout.addWidget(title)
            headers = [self._display(h) for h in t["headers"]]
            table = self._result_table(headers)
            rows = t["rows"]
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for c, cell in enumerate(row):
                    table.setItem(r, c, QTableWidgetItem(self._display(cell)))
            self._fit_height(table)
            self._results_layout.addWidget(table)
            self.probe_result_tables.append(table)

    def _fit_height(self, table):
        """One result table rides its own rows: a short table shows
        whole (no inner scrollbar), a long one keeps a bounded
        viewport of its own."""
        body = table.verticalHeader().length()
        header = table.horizontalHeader().height()
        table.setFixedHeight(min(max(body + header + 16, 72), 460))

    def shutdown_thread(self):
        """closeEvent help: wind the background call down before the
        window tears the thread reference apart (the notes pattern)."""
        try:
            running = self._probe_thread is not None \
                and self._probe_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._probe_thread.quit()
            self._probe_thread.wait(5000)


class PdfWorker(QObject):
    """Runs one tidy-PDF operation on a background thread (the notes
    pattern): the job dict is captured at start - the worker reads
    none of the widgets.  The call is the pure pdf layer's own run
    function; the result is its dict (the result rows or the closed
    error word).  The pure layer renders every output in memory and
    writes the folder all at once or not at all."""

    progress = Signal(str)
    finished = Signal(object)   # (job, result dict)
    failed = Signal(str)

    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        try:
            op = self.job["op"]
            if op == "split":
                result = pdf_model.run_split(self.job["src"],
                                             self.job["out_dir"],
                                             self.job["text"],
                                             self.job["per_file"])
            elif op == "merge":
                result = pdf_model.run_merge(self.job["srcs"],
                                             self.job["out_dir"],
                                             self.job["name"])
            else:
                result = pdf_model.run_rotate(self.job["src"],
                                              self.job["out_dir"],
                                              self.job["text"],
                                              self.job["angle"])
            self.progress.emit(op)
            self.finished.emit((self.job, result))
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


class PdfPage(QScrollArea):
    """The 2.29.0 Tidy PDF page: the split, the merge and the rotate
    of PDF files into the folder the page picks.  The operation rides
    the pure pdf layer on a background thread (the notes pattern);
    the originals are only read, the outputs carry decided names
    written all at once or not at all, and the result table carries
    the file name, the page count and the sha256 digest only - the
    files' bodies never leave the disk."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.pdf_desc_label = QLabel(self._("pdf_desc"))
        self.pdf_desc_label.setWordWrap(True)
        layout.addWidget(self.pdf_desc_label)

        # -- the operation choice: the three panels share the output
        # folder row; the split and the rotate read the one source
        # file, the merge reads its own ordered list.
        op_row = QHBoxLayout()
        op_row.addWidget(QLabel(self._("pdf_op_label")))
        self.pdf_op_combo = QComboBox()
        for key in ("pdf_op_split", "pdf_op_merge", "pdf_op_rotate"):
            self.pdf_op_combo.addItem(self._(key), key[len("pdf_op_"):])
        op_row.addWidget(self.pdf_op_combo)
        op_row.addStretch(1)
        layout.addLayout(op_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel(self._("pdf_output_label")))
        self.pdf_output_edit = QLineEdit()
        self.pdf_output_edit.setReadOnly(True)
        self.pdf_output_edit.setPlaceholderText(
            self._("pdf_output_label"))
        self.pdf_output_edit.setToolTip(self._("pdf_output_tooltip"))
        out_row.addWidget(self.pdf_output_edit, stretch=1)
        self.pdf_output_pick_button = QPushButton(
            self._("pdf_output_pick"))
        self.pdf_output_pick_button.clicked.connect(self.choose_output)
        out_row.addWidget(self.pdf_output_pick_button)
        layout.addLayout(out_row)

        src_row = QHBoxLayout()
        src_row.addWidget(QLabel(self._("pdf_input_label")))
        self.pdf_input_edit = QLineEdit()
        self.pdf_input_edit.setReadOnly(True)
        self.pdf_input_edit.setPlaceholderText(self._("pdf_input_label"))
        self.pdf_input_edit.setToolTip(self._("pdf_input_tooltip"))
        src_row.addWidget(self.pdf_input_edit, stretch=1)
        self.pdf_input_pick_button = QPushButton(self._("pdf_input_pick"))
        icons.attach(self.pdf_input_pick_button, "open")
        self.pdf_input_pick_button.clicked.connect(self.choose_input)
        src_row.addWidget(self.pdf_input_pick_button)
        self.pdf_input_clear_button = QPushButton(
            self._("pdf_input_clear"))
        self.pdf_input_clear_button.clicked.connect(self.clear_input)
        src_row.addWidget(self.pdf_input_clear_button)
        self._src_row = src_row
        layout.addLayout(src_row)

        self.pdf_panels = QStackedWidget()
        self.pdf_panels.addWidget(self._build_split_panel())
        self.pdf_panels.addWidget(self._build_merge_panel())
        self.pdf_panels.addWidget(self._build_rotate_panel())
        layout.addWidget(self.pdf_panels)

        run_row = QHBoxLayout()
        self.pdf_run_button = QPushButton(self._("pdf_run"))
        icons.attach(self.pdf_run_button, "run")
        self.pdf_run_button.setToolTip(self._("pdf_run_tooltip"))
        self.pdf_run_button.clicked.connect(self.run_operation)
        run_row.addWidget(self.pdf_run_button)
        self.pdf_status_label = QLabel("")
        run_row.addWidget(self.pdf_status_label, stretch=1)
        layout.addLayout(run_row)

        self.pdf_progress = QProgressBar()
        self.pdf_progress.setRange(0, 0)  # busy: the writes are quick
        self.pdf_progress.setVisible(False)
        layout.addWidget(self.pdf_progress)

        self.pdf_notice_label = QLabel("")
        self.pdf_notice_label.setWordWrap(True)
        layout.addWidget(self.pdf_notice_label)

        # -- the results: one row per written file, the page count and
        # the digest only.  The table empties when an input changes:
        # the shown rows are the last run's result on their own.
        self.pdf_result_table = QTableWidget(0, 3)
        self.pdf_result_table.setHorizontalHeaderLabels([
            self._("pdf_col_file"), self._("pdf_col_pages"),
            self._("pdf_col_sha256")])
        self.pdf_result_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        self.pdf_result_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.pdf_result_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.pdf_result_table)
        layout.addStretch(1)

        self.pdf_op_combo.currentIndexChanged.connect(self._sync_op)
        self.pdf_split_mode_combo.currentIndexChanged.connect(
            self._sync_split_mode)

        self._pdf_thread: QThread | None = None
        self._pdf_worker: PdfWorker | None = None
        self.setWidget(content)

    def _build_split_panel(self):
        panel = QWidget(self)
        grid = QGridLayout(panel)
        grid.addWidget(QLabel(self._("pdf_split_mode_label")), 0, 0)
        self.pdf_split_mode_combo = QComboBox()
        self.pdf_split_mode_combo.addItem(
            self._("pdf_split_mode_ranges"), "ranges")
        self.pdf_split_mode_combo.addItem(
            self._("pdf_split_mode_n"), "n")
        grid.addWidget(self.pdf_split_mode_combo, 0, 1)
        self.pdf_ranges_edit = QLineEdit()
        self.pdf_ranges_edit.setPlaceholderText(
            self._("pdf_ranges_label"))
        self.pdf_ranges_edit.setToolTip(self._("pdf_ranges_tooltip"))
        grid.addWidget(QLabel(self._("pdf_ranges_label")), 1, 0)
        grid.addWidget(self.pdf_ranges_edit, 1, 1)
        self.pdf_n_spin = QSpinBox()
        self.pdf_n_spin.setRange(1, 9999)
        self.pdf_n_spin.setValue(1)
        self.pdf_n_spin.setToolTip(self._("pdf_n_tooltip"))
        grid.addWidget(QLabel(self._("pdf_n_label")), 2, 0)
        grid.addWidget(self.pdf_n_spin, 2, 1)
        grid.setColumnStretch(1, 1)
        self._sync_split_mode()
        return panel

    def _build_merge_panel(self):
        panel = QWidget(self)
        layout = QVBoxLayout(panel)
        label = QLabel(self._("pdf_merge_files_label"))
        label.setToolTip(self._("pdf_merge_files_tooltip"))
        layout.addWidget(label)
        self.pdf_merge_list = QListWidget()
        self.pdf_merge_list.setToolTip(self._("pdf_merge_files_tooltip"))
        layout.addWidget(self.pdf_merge_list)
        buttons = QHBoxLayout()
        self.pdf_merge_pick_button = QPushButton(self._("pdf_merge_pick"))
        icons.attach(self.pdf_merge_pick_button, "open")
        self.pdf_merge_pick_button.clicked.connect(self.add_merge_pdfs)
        buttons.addWidget(self.pdf_merge_pick_button)
        self.pdf_merge_up_button = QPushButton(self._("pdf_merge_up"))
        self.pdf_merge_up_button.clicked.connect(self.move_merge_up)
        buttons.addWidget(self.pdf_merge_up_button)
        self.pdf_merge_down_button = QPushButton(self._("pdf_merge_down"))
        self.pdf_merge_down_button.clicked.connect(self.move_merge_down)
        buttons.addWidget(self.pdf_merge_down_button)
        self.pdf_merge_remove_button = QPushButton(
            self._("pdf_merge_remove"))
        self.pdf_merge_remove_button.clicked.connect(
            self.remove_merge_selected)
        buttons.addWidget(self.pdf_merge_remove_button)
        self.pdf_merge_clear_button = QPushButton(
            self._("pdf_merge_clear"))
        self.pdf_merge_clear_button.clicked.connect(self.clear_merge_list)
        buttons.addWidget(self.pdf_merge_clear_button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel(self._("pdf_merge_name_label")))
        self.pdf_merge_name_edit = QLineEdit("merged.pdf")
        self.pdf_merge_name_edit.setToolTip(
            self._("pdf_merge_name_tooltip"))
        name_row.addWidget(self.pdf_merge_name_edit, stretch=1)
        layout.addLayout(name_row)
        return panel

    def _build_rotate_panel(self):
        panel = QWidget(self)
        grid = QGridLayout(panel)
        self.pdf_rotate_pages_edit = QLineEdit()
        self.pdf_rotate_pages_edit.setPlaceholderText(
            self._("pdf_rotate_pages_label"))
        self.pdf_rotate_pages_edit.setToolTip(
            self._("pdf_rotate_pages_tooltip"))
        grid.addWidget(QLabel(self._("pdf_rotate_pages_label")), 0, 0)
        grid.addWidget(self.pdf_rotate_pages_edit, 0, 1)
        self.pdf_angle_combo = QComboBox()
        for angle in pdf_model.ANGLE_CHOICES:
            self.pdf_angle_combo.addItem(
                self._("pdf_angle_value", n=angle), angle)
        grid.addWidget(QLabel(self._("pdf_angle_label")), 1, 0)
        grid.addWidget(self.pdf_angle_combo, 1, 1)
        grid.setColumnStretch(1, 1)
        return panel

    def _sync_op(self):
        self.pdf_panels.setCurrentIndex(self.pdf_op_combo.currentIndex())
        merge = (self.pdf_op_combo.currentData() == "merge")
        for index in range(self._src_row.count()):
            item = self._src_row.itemAt(index)
            if item.widget() is not None:
                item.widget().setVisible(not merge)
        self.clear_results()

    def _sync_split_mode(self):
        by_ranges = (self.pdf_split_mode_combo.currentData() == "ranges")
        self.pdf_ranges_edit.setVisible(by_ranges)
        self.pdf_n_spin.setVisible(not by_ranges)

    def choose_input(self):
        path, _filter = QFileDialog.getOpenFileName(
            self, self._("pdf_input_label"), "",
            self._("pdf_input_filter"))
        if path:
            self.pdf_input_edit.setText(path)
        self.clear_results()

    def clear_input(self):
        self.pdf_input_edit.setText("")
        self.clear_results()

    def choose_output(self):
        folder = QFileDialog.getExistingDirectory(
            self, self._("pdf_output_label"))
        if folder:
            self.pdf_output_edit.setText(folder)
        self.clear_results()

    def add_merge_pdfs(self):
        files, _filter = QFileDialog.getOpenFileNames(
            self, self._("pdf_merge_files_label"), "",
            self._("pdf_input_filter"))
        if not files:
            return
        for path in files:
            self.pdf_merge_list.addItem(path)
        self.clear_results()

    def move_merge_up(self):
        row = self.pdf_merge_list.currentRow()
        if row <= 0:
            return
        item = self.pdf_merge_list.takeItem(row)
        self.pdf_merge_list.insertItem(row - 1, item)
        self.pdf_merge_list.setCurrentRow(row - 1)
        self.clear_results()

    def move_merge_down(self):
        row = self.pdf_merge_list.currentRow()
        if row < 0 or row >= self.pdf_merge_list.count() - 1:
            return
        item = self.pdf_merge_list.takeItem(row)
        self.pdf_merge_list.insertItem(row + 1, item)
        self.pdf_merge_list.setCurrentRow(row + 1)
        self.clear_results()

    def remove_merge_selected(self):
        row = self.pdf_merge_list.currentRow()
        if row >= 0:
            self.pdf_merge_list.takeItem(row)
        self.clear_results()

    def clear_merge_list(self):
        self.pdf_merge_list.clear()
        self.clear_results()

    def clear_results(self):
        self.pdf_result_table.setRowCount(0)
        self.pdf_status_label.setText("")
        self.pdf_notice_label.setText("")

    def run_operation(self):
        op = self.pdf_op_combo.currentData()
        out_dir = self.pdf_output_edit.text().strip()
        if not out_dir:
            self.clear_results()
            self.pdf_notice_label.setText(self._("pdf_need_output"))
            return
        job = {"op": op, "out_dir": out_dir}
        if op == "merge":
            srcs = [self.pdf_merge_list.item(i).text()
                    for i in range(self.pdf_merge_list.count())]
            if not srcs:
                self.clear_results()
                self.pdf_notice_label.setText(
                    self._("pdf_need_merge_files"))
                return
            name = self.pdf_merge_name_edit.text().strip()
            if not name:
                self.clear_results()
                self.pdf_notice_label.setText(self._("pdf_need_name"))
                return
            job["srcs"] = srcs
            job["name"] = name
        else:
            src = self.pdf_input_edit.text().strip()
            if not src:
                self.clear_results()
                self.pdf_notice_label.setText(self._("pdf_need_input"))
                return
            job["src"] = src
            if op == "split":
                if self.pdf_split_mode_combo.currentData() == "ranges":
                    job["text"] = self.pdf_ranges_edit.text()
                    job["per_file"] = None
                else:
                    job["text"] = ""
                    job["per_file"] = self.pdf_n_spin.value()
            else:
                job["text"] = self.pdf_rotate_pages_edit.text()
                job["angle"] = self.pdf_angle_combo.currentData()
        self.clear_results()
        self._start_pdf_worker(job)

    def _start_pdf_worker(self, job):
        """The common thread wiring (the notes shape): one call at a
        time, the page never blocks."""
        try:
            running = self._pdf_thread is not None \
                and self._pdf_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            self._pdf_thread.quit()
            if not self._pdf_thread.wait(5000):
                return
        self.pdf_run_button.setEnabled(False)
        self.pdf_status_label.setText("")
        self.pdf_notice_label.setText("")
        self.pdf_progress.setVisible(True)
        self._pdf_thread = QThread(self)
        self._pdf_worker = PdfWorker(job)
        self._pdf_worker.moveToThread(self._pdf_thread)
        self._pdf_thread.started.connect(self._pdf_worker.run)
        self._pdf_worker.progress.connect(self._on_pdf_progress)
        self._pdf_worker.finished.connect(self._on_pdf_finished)
        self._pdf_worker.failed.connect(self._on_pdf_failed)
        self._pdf_worker.finished.connect(self._pdf_thread.quit)
        self._pdf_worker.failed.connect(self._pdf_thread.quit)
        self._pdf_thread.finished.connect(self._pdf_thread.deleteLater)
        self._pdf_thread.start()

    def _on_pdf_progress(self, _step: str):
        pass  # the operation carries no intermediate steps

    def _on_pdf_failed(self, message: str):
        self.pdf_progress.setVisible(False)
        self.pdf_run_button.setEnabled(True)
        self.pdf_notice_label.setText(message)

    def _on_pdf_finished(self, payload):
        _job, result = payload
        self.pdf_progress.setVisible(False)
        self.pdf_run_button.setEnabled(True)
        if "error" in result:
            self.pdf_result_table.setRowCount(0)
            self.pdf_status_label.setText("")
            word = result["error"]
            key = pdf_model.word_display_key(word)
            self.pdf_notice_label.setText(
                self._(key) if key else word)
            return
        rows = result.get("rows") or []
        self.pdf_result_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.pdf_result_table.setItem(
                r, 0, QTableWidgetItem(row["file"]))
            self.pdf_result_table.setItem(
                r, 1, QTableWidgetItem(str(row["pages"])))
            self.pdf_result_table.setItem(
                r, 2, QTableWidgetItem(row["sha256"]))
        self.pdf_notice_label.setText("")
        self.pdf_status_label.setText(
            self._("pdf_status_wrote", n=len(rows)))


class _ScratchLnArea(QWidget):
    """The code pane's line-number column: the Qt standard gutter
    recipe, drawn by the widget's own paintEvent (the column paints
    the numbers itself, no extra wiring)."""

    def __init__(self, editor_widget):
        super().__init__(editor_widget)
        self._editor = editor_widget

    def paintEvent(self, event):  # noqa: N802 - Qt naming
        editor_widget = self._editor
        painter = QPainter(self)
        painter.fillRect(event.rect(), QColor("#f0f1f4"))
        block = editor_widget.firstVisibleBlock()
        number = block.blockNumber()
        top = round(editor_widget.blockBoundingGeometry(block).translated(
            editor_widget.contentOffset()).top())
        bottom = top + round(
            editor_widget.blockBoundingRect(block).height())
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.setPen(QColor("#7a828a"))
                painter.drawText(0, top, self.width() - 4,
                                 editor_widget.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight,
                                 str(number + 1))
            block = block.next()
            top = bottom
            bottom = top + round(
                editor_widget.blockBoundingRect(block).height())
            number += 1


class _ScratchEditor(QPlainTextEdit):
    """The code pane of the Scratch Run page: the standard
    QPlainTextEdit plus the editor page's two reusable pieces - the
    line-number area (the Qt standard gutter recipe) and the caret
    band (the 2.24.0 ExtraSelection shape).  The pieces the note
    editor carries beyond them (the folds, the bookmarks, the
    markdown kinds, the completion) belong to notes, not to a snippet
    pane, so they stay there."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._ln_area = _ScratchLnArea(self)
        self.blockCountChanged.connect(self._update_ln_width)
        self.updateRequest.connect(self._update_ln_area)
        self.cursorPositionChanged.connect(self._refresh_caret_band)
        self._update_ln_width(0)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)

    def _ln_area_width(self):
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 8 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_ln_width(self, _count):
        self.setViewportMargins(self._ln_area_width(), 0, 0, 0)

    def _update_ln_area(self, rect, dy):
        if dy:
            self._ln_area.scroll(0, dy)
        else:
            self._ln_area.update(0, rect.y(), self._ln_area.width(),
                                 rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_ln_width(0)

    def resizeEvent(self, event):  # noqa: N802 - Qt naming
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._ln_area.setGeometry(
            cr.left(), cr.top(), self._ln_area_width(), cr.height())

    def _refresh_caret_band(self):
        sel = QTextEdit.ExtraSelection()
        sel.cursor = self.textCursor()
        sel.cursor.clearSelection()
        sel.format.setBackground(QColor("#fff3c4"))
        sel.format.setProperty(
            QTextCharFormat.Property.FullWidthSelection, True)
        self.setExtraSelections([sel])


class ScratchWorker(QObject):
    """Runs one snippet on a background thread (the notes pattern):
    the runner is built on the page's thread and handed over - the
    stop button calls its kill() while run() blocks here.  The result
    is the runner's own dictionary (the closed word, the streams and
    the discarded byte counts)."""

    finished = Signal(object)   # (worker, result dict)
    failed = Signal(str)

    def __init__(self, runner):
        super().__init__()
        self.runner = runner

    @Slot()
    def run(self):
        try:
            result = self.runner.run()
            self.finished.emit((self, result))
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


class ScratchPage(QScrollArea):
    """The 2.30.0 Scratch Run page: the user's own snippet runs once,
    under the user's own permissions, in a fresh temp folder that is
    removed when the run ends.  Nothing about a run is stored - the
    code may carry secrets - and the page promises no containment of
    any kind: the one-line notice at the top is the page's whole
    promise.  The three panes (code / stdin / output) ride one worker
    thread; the stop button kills the run's whole process tree."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the one notice: the page's whole promise
        self.scratch_guard_label = QLabel(self._("scratch_guard"))
        self.scratch_guard_label.setWordWrap(True)
        layout.addWidget(self.scratch_guard_label)

        self.scratch_desc_label = QLabel(self._("scratch_desc"))
        self.scratch_desc_label.setWordWrap(True)
        layout.addWidget(self.scratch_desc_label)

        # -- the controls: the language (the registry order), the
        # timeout (the closed choices) and the two buttons
        controls = QHBoxLayout()
        controls.addWidget(QLabel(self._("scratch_lang_label")))
        self.scratch_lang_combo = QComboBox()
        for lang_id in scratch_model.LANGUAGE_IDS:
            self.scratch_lang_combo.addItem(
                self._("scratch_lang_" + lang_id), lang_id)
        controls.addWidget(self.scratch_lang_combo)
        controls.addWidget(QLabel(self._("scratch_timeout_label")))
        self.scratch_timeout_combo = QComboBox()
        for seconds in scratch_model.TIMEOUT_CHOICES:
            self.scratch_timeout_combo.addItem(
                self._("scratch_timeout_value", n=seconds), seconds)
        self.scratch_timeout_combo.setCurrentIndex(
            scratch_model.TIMEOUT_CHOICES.index(
                scratch_model.DEFAULT_TIMEOUT_S))
        controls.addWidget(self.scratch_timeout_combo)
        self.scratch_run_button = QPushButton(self._("scratch_run"))
        icons.attach(self.scratch_run_button, "run")
        self.scratch_run_button.setToolTip(self._("scratch_run_tooltip"))
        self.scratch_run_button.clicked.connect(self.run_code)
        controls.addWidget(self.scratch_run_button)
        self.scratch_stop_button = QPushButton(self._("scratch_stop"))
        icons.attach(self.scratch_stop_button, "stop")
        self.scratch_stop_button.setToolTip(self._("scratch_stop_tooltip"))
        self.scratch_stop_button.setEnabled(False)
        self.scratch_stop_button.clicked.connect(self.stop_run)
        controls.addWidget(self.scratch_stop_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        # -- the three panes: the code, the stdin and the two output
        # streams.  The panes split vertically; the outputs split the
        # two streams apart under their own headings.
        self.scratch_split = QSplitter(Qt.Orientation.Vertical)
        self.scratch_code_edit = _ScratchEditor()
        self.scratch_code_edit.setPlaceholderText(
            self._("scratch_code_label"))
        self.scratch_split.addWidget(self.scratch_code_edit)
        stdin_box = QWidget()
        stdin_layout = QVBoxLayout(stdin_box)
        stdin_layout.setContentsMargins(0, 0, 0, 0)
        stdin_layout.addWidget(QLabel(self._("scratch_stdin_label")))
        self.scratch_stdin_edit = QPlainTextEdit()
        stdin_layout.addWidget(self.scratch_stdin_edit)
        self.scratch_split.addWidget(stdin_box)
        out_box = QWidget()
        out_layout = QHBoxLayout(out_box)
        out_layout.setContentsMargins(0, 0, 0, 0)
        out_left = QVBoxLayout()
        out_left.addWidget(QLabel(self._("scratch_stdout_label")))
        self.scratch_stdout_edit = QPlainTextEdit()
        self.scratch_stdout_edit.setReadOnly(True)
        out_left.addWidget(self.scratch_stdout_edit)
        out_layout.addLayout(out_left)
        out_right = QVBoxLayout()
        out_right.addWidget(QLabel(self._("scratch_stderr_label")))
        self.scratch_stderr_edit = QPlainTextEdit()
        self.scratch_stderr_edit.setReadOnly(True)
        out_right.addWidget(self.scratch_stderr_edit)
        out_layout.addLayout(out_right)
        self.scratch_split.addWidget(out_box)
        self.scratch_split.setStretchFactor(0, 6)
        self.scratch_split.setStretchFactor(1, 2)
        self.scratch_split.setStretchFactor(2, 4)
        layout.addWidget(self.scratch_split, stretch=1)

        # -- the result line: the word, the exit code, the executable
        # with its version and the discarded bytes (when any)
        self.scratch_result_label = QLabel("")
        self.scratch_result_label.setWordWrap(True)
        layout.addWidget(self.scratch_result_label)

        self._scratch_thread: QThread | None = None
        self._scratch_worker: ScratchWorker | None = None
        self.setWidget(content)

    # -- the note flow: the editor page's action fills the pane; the
    # note itself never changes

    def set_code(self, code, lang_id=None):
        self.scratch_code_edit.setPlainText(code)
        if lang_id is not None:
            index = self.scratch_lang_combo.findData(lang_id)
            if index >= 0:
                self.scratch_lang_combo.setCurrentIndex(index)

    def set_running(self, running):
        self.scratch_run_button.setEnabled(not running)
        self.scratch_stop_button.setEnabled(running)

    def run_code(self):
        code = self.scratch_code_edit.toPlainText()
        lang_id = self.scratch_lang_combo.currentData()
        timeout_s = self.scratch_timeout_combo.currentData()
        stdin_text = self.scratch_stdin_edit.toPlainText()
        runner = scratch_model.ScratchRunner(
            code, stdin_text, lang_id, timeout_s=timeout_s)
        self.scratch_stdout_edit.setPlainText("")
        self.scratch_stderr_edit.setPlainText("")
        self.scratch_result_label.setText("")
        self.set_running(True)
        self._start_worker(runner)

    def _start_worker(self, runner):
        try:
            running = self._scratch_thread is not None \
                and self._scratch_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            return  # one run at a time; the button is disabled anyway
        self._scratch_thread = QThread(self)
        self._scratch_worker = ScratchWorker(runner)
        self._scratch_worker.moveToThread(self._scratch_thread)
        self._scratch_thread.started.connect(self._scratch_worker.run)
        self._scratch_worker.finished.connect(self._on_scratch_finished)
        self._scratch_worker.failed.connect(self._on_scratch_failed)
        self._scratch_worker.finished.connect(self._scratch_thread.quit)
        self._scratch_worker.failed.connect(self._scratch_thread.quit)
        self._scratch_thread.finished.connect(
            self._scratch_thread.deleteLater)
        self._scratch_thread.start()

    def stop_run(self):
        """The stop: the run's whole process tree dies (the runner's
        kill rides the same shapes the timeout uses)."""
        if self._scratch_worker is not None:
            self._scratch_worker.runner.kill()
        self.scratch_stop_button.setEnabled(False)

    def _on_scratch_finished(self, payload):
        _worker, result = payload
        self.set_running(False)
        self.scratch_stdout_edit.setPlainText(result.get("stdout", ""))
        self.scratch_stderr_edit.setPlainText(result.get("stderr", ""))
        self.scratch_result_label.setText(
            scratch_model.format_result(result, self._))

    def _on_scratch_failed(self, message: str):
        self.set_running(False)
        self.scratch_result_label.setText(message)


class OcrLangsWorker(QObject):
    """Lists the recognizer languages on a background thread (the pdf
    pattern): the job carries the system string - the worker reads
    none of the widgets - and the result is the pure layer's own
    list_languages dictionary (the tags, the route and the Windows
    image limit)."""

    finished = Signal(object)   # (worker, result dict)
    failed = Signal(str)

    def __init__(self, system, env_base=None):
        super().__init__()
        self.system = system
        self.env_base = env_base

    def run(self):
        try:
            result = ocr_model.list_languages(self.system,
                                              env_base=self.env_base)
            self.finished.emit((self, result))
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


class OcrWorker(QObject):
    """Runs one page-raster or OCR job on a background thread (the
    scratch pattern): the runner is built on the page's thread and
    handed over - the stop button calls its kill() while run() blocks
    here.  The result is the runner's own dictionary (the closed word,
    the route, the OS version, the language and the rows)."""

    finished = Signal(object)   # (worker, result dict)
    failed = Signal(str)

    def __init__(self, runner):
        super().__init__()
        self.runner = runner

    @Slot()
    def run(self):
        try:
            result = self.runner.run()
            self.finished.emit((self, result))
        except Exception as e:  # noqa: BLE001 - the page never crashes
            self.failed.emit(f"{type(e).__name__}: {e}")


class OcrPage(QScrollArea):
    """The 2.31.0 Page Images & OCR page: a PDF page becomes a PNG and
    a PDF page or a PNG/JPEG image becomes text, through the OS's own
    features only (macOS PDFKit + Vision, Windows WinRT; Linux has no
    standard route and the page says so).  The recognition results are
    observations - the page promises no accuracy - and the recognized
    text never shows: the result table carries the page number, the
    char count or the pixel dimensions and the sha256 of the written
    file only.  The runs leave the UI thread (the scratch pattern);
    one call dies with its whole process tree on the 120 s budget or
    on the stop button; the originals are only read and the outputs
    land all at once or not at all."""

    def __init__(self, lang: str, parent=None, system=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.system = system if system is not None \
            else ocr_model.current_system()
        self.route = ocr_model.ocr_support(self.system)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.ocr_desc_label = QLabel(self._("ocr_desc"))
        self.ocr_desc_label.setWordWrap(True)
        layout.addWidget(self.ocr_desc_label)

        # -- the operation choice: the two panels share the output
        # folder row and the input row; the raster reads the PDF and
        # the OCR reads the PDF or one PNG/JPEG image.
        op_row = QHBoxLayout()
        op_row.addWidget(QLabel(self._("ocr_op_label")))
        self.ocr_op_combo = QComboBox()
        for key in ("ocr_op_raster", "ocr_op_text"):
            self.ocr_op_combo.addItem(self._(key), key[len("ocr_op_"):])
        op_row.addWidget(self.ocr_op_combo)
        op_row.addStretch(1)
        layout.addLayout(op_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel(self._("ocr_output_label")))
        self.ocr_output_edit = QLineEdit()
        self.ocr_output_edit.setReadOnly(True)
        self.ocr_output_edit.setPlaceholderText(
            self._("ocr_output_label"))
        self.ocr_output_edit.setToolTip(self._("ocr_output_tooltip"))
        out_row.addWidget(self.ocr_output_edit, stretch=1)
        self.ocr_output_pick_button = QPushButton(
            self._("ocr_output_pick"))
        self.ocr_output_pick_button.clicked.connect(self.choose_output)
        out_row.addWidget(self.ocr_output_pick_button)
        layout.addLayout(out_row)

        src_row = QHBoxLayout()
        src_row.addWidget(QLabel(self._("ocr_input_label")))
        self.ocr_input_edit = QLineEdit()
        self.ocr_input_edit.setReadOnly(True)
        self.ocr_input_edit.setPlaceholderText(self._("ocr_input_label"))
        self.ocr_input_edit.setToolTip(self._("ocr_input_tooltip"))
        src_row.addWidget(self.ocr_input_edit, stretch=1)
        self.ocr_input_pick_button = QPushButton(self._("ocr_input_pick"))
        icons.attach(self.ocr_input_pick_button, "open")
        self.ocr_input_pick_button.clicked.connect(self.choose_input)
        src_row.addWidget(self.ocr_input_pick_button)
        self.ocr_input_clear_button = QPushButton(
            self._("ocr_input_clear"))
        self.ocr_input_clear_button.clicked.connect(self.clear_input)
        src_row.addWidget(self.ocr_input_clear_button)
        layout.addLayout(src_row)

        # -- the page ranges: one shared row for both operations (the
        # raster writes one image per written page, the OCR reads the
        # written pages of the PDF; an image input never reads it)
        ranges_row = QHBoxLayout()
        ranges_row.addWidget(QLabel(self._("ocr_ranges_label")))
        self.ocr_ranges_edit = QLineEdit()
        self.ocr_ranges_edit.setPlaceholderText(
            self._("ocr_ranges_label"))
        self.ocr_ranges_edit.setToolTip(self._("ocr_ranges_tooltip"))
        ranges_row.addWidget(self.ocr_ranges_edit, stretch=1)
        layout.addLayout(ranges_row)

        self.ocr_panels = QStackedWidget()
        self.ocr_panels.addWidget(self._build_raster_panel())
        self.ocr_panels.addWidget(self._build_ocr_panel())
        layout.addWidget(self.ocr_panels)

        run_row = QHBoxLayout()
        self.ocr_run_button = QPushButton(self._("ocr_run"))
        icons.attach(self.ocr_run_button, "run")
        self.ocr_run_button.setToolTip(self._("ocr_run_tooltip"))
        self.ocr_run_button.clicked.connect(self.run_operation)
        run_row.addWidget(self.ocr_run_button)
        self.ocr_stop_button = QPushButton(self._("ocr_stop"))
        icons.attach(self.ocr_stop_button, "stop")
        self.ocr_stop_button.setToolTip(self._("ocr_stop_tooltip"))
        self.ocr_stop_button.setEnabled(False)
        self.ocr_stop_button.clicked.connect(self.stop_run)
        run_row.addWidget(self.ocr_stop_button)
        self.ocr_status_label = QLabel("")
        run_row.addWidget(self.ocr_status_label, stretch=1)
        layout.addLayout(run_row)

        self.ocr_progress = QProgressBar()
        self.ocr_progress.setRange(0, 0)  # busy: one call per page
        self.ocr_progress.setVisible(False)
        layout.addWidget(self.ocr_progress)

        self.ocr_notice_label = QLabel("")
        self.ocr_notice_label.setWordWrap(True)
        layout.addWidget(self.ocr_notice_label)

        # -- the results: one row per written file - the page number,
        # the char count or the pixel dimensions and the digest only.
        # The table empties when an input changes: the shown rows are
        # the last run's result on their own.
        self.ocr_result_table = QTableWidget(0, 3)
        self.ocr_result_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        self.ocr_result_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.ocr_result_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.ocr_result_table)
        layout.addStretch(1)

        self.ocr_op_combo.currentIndexChanged.connect(self._sync_op)
        self._sync_op()

        if self.route == "os_unsupported":
            self._set_unsupported()

        self._ocr_thread: QThread | None = None
        self._ocr_worker: OcrWorker | None = None
        self._langs_thread: QThread | None = None
        self._langs_worker: OcrLangsWorker | None = None
        self.setWidget(content)

    def _build_raster_panel(self):
        panel = QWidget(self)
        grid = QGridLayout(panel)
        grid.addWidget(QLabel(self._("ocr_dpi_label")), 0, 0)
        self.ocr_dpi_combo = QComboBox()
        self.ocr_dpi_combo.setToolTip(self._("ocr_dpi_tooltip"))
        for dpi in ocr_model.DPI_CHOICES:
            self.ocr_dpi_combo.addItem(
                self._("ocr_dpi_value", n=dpi), dpi)
        self.ocr_dpi_combo.setCurrentIndex(
            ocr_model.DPI_CHOICES.index(ocr_model.DEFAULT_DPI))
        grid.addWidget(self.ocr_dpi_combo, 0, 1)
        grid.setColumnStretch(1, 1)
        return panel

    def _build_ocr_panel(self):
        panel = QWidget(self)
        grid = QGridLayout(panel)
        grid.addWidget(QLabel(self._("ocr_lang_label")), 0, 0)
        self.ocr_lang_combo = QComboBox()
        self.ocr_lang_combo.setToolTip(self._("ocr_lang_tooltip"))
        grid.addWidget(self.ocr_lang_combo, 0, 1)
        self.ocr_lang_refresh_button = QPushButton(
            self._("ocr_lang_refresh"))
        self.ocr_lang_refresh_button.setToolTip(
            self._("ocr_lang_refresh_tooltip"))
        self.ocr_lang_refresh_button.clicked.connect(
            self.refresh_languages)
        grid.addWidget(self.ocr_lang_refresh_button, 0, 2)
        grid.setColumnStretch(1, 1)
        return panel

    def _set_unsupported(self):
        """The Linux shape: the page itself shows and says the OS has
        no standard route; every control stays disabled."""
        for widget in (self.ocr_op_combo, self.ocr_output_edit,
                       self.ocr_output_pick_button, self.ocr_input_edit,
                       self.ocr_input_pick_button,
                       self.ocr_input_clear_button, self.ocr_ranges_edit,
                       self.ocr_dpi_combo, self.ocr_lang_combo,
                       self.ocr_lang_refresh_button, self.ocr_run_button):
            widget.setEnabled(False)
        self.ocr_notice_label.setText(self._("ocr_notice_os_unsupported"))

    def _sync_op(self):
        self.ocr_panels.setCurrentIndex(self.ocr_op_combo.currentIndex())
        count_key = "ocr_col_dims" \
            if self.ocr_op_combo.currentData() == "raster" \
            else "ocr_col_chars"
        self.ocr_result_table.setHorizontalHeaderLabels([
            self._("ocr_col_page"), self._(count_key),
            self._("ocr_col_sha256")])
        self.clear_results()

    def choose_input(self):
        op = self.ocr_op_combo.currentData()
        name = "ocr_filter_pdf" if op == "raster" else "ocr_filter_any"
        path, _filter = QFileDialog.getOpenFileName(
            self, self._("ocr_input_label"), "", self._(name))
        if path:
            self.ocr_input_edit.setText(path)
        self.clear_results()

    def clear_input(self):
        self.ocr_input_edit.setText("")
        self.clear_results()

    def choose_output(self):
        folder = QFileDialog.getExistingDirectory(
            self, self._("ocr_output_label"))
        if folder:
            self.ocr_output_edit.setText(folder)
        self.clear_results()

    def clear_results(self):
        self.ocr_result_table.setRowCount(0)
        self.ocr_status_label.setText("")
        self.ocr_notice_label.setText("")
        if self.route == "os_unsupported":
            self.ocr_notice_label.setText(
                self._("ocr_notice_os_unsupported"))

    # -- the language list: the tags the OS itself carries, fetched on
    # the first OCR-panel visit and on the refresh button

    def refresh_languages(self):
        if self.route == "os_unsupported":
            return
        try:
            running = self._langs_thread is not None \
                and self._langs_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            return
        self.ocr_lang_refresh_button.setEnabled(False)
        self._langs_thread = QThread(self)
        self._langs_worker = OcrLangsWorker(self.system)
        self._langs_worker.moveToThread(self._langs_thread)
        self._langs_thread.started.connect(self._langs_worker.run)
        self._langs_worker.finished.connect(self._on_langs_finished)
        self._langs_worker.failed.connect(self._on_langs_failed)
        self._langs_worker.finished.connect(self._langs_thread.quit)
        self._langs_worker.failed.connect(self._langs_thread.quit)
        self._langs_thread.finished.connect(
            self._langs_thread.deleteLater)
        self._langs_thread.start()

    def _on_langs_finished(self, payload):
        _worker, result = payload
        self.ocr_lang_refresh_button.setEnabled(True)
        if not result.get("ok"):
            self.ocr_notice_label.setText(self._(
                ocr_model.word_display_key(result.get("error"))
                or "ocr_word_failed"))
            return
        tags = result.get("languages") or []
        self.ocr_lang_combo.clear()
        for tag in tags:
            self.ocr_lang_combo.addItem(tag, tag)
        # the UI's own language leads the preselection (the tray's ja
        # UI picks ja-JP when the OS carries it)
        wanted = ocr_model.pick_language(
            "ja" if self.lang == "ja" else "en", tags)
        if wanted == ocr_model.LANGUAGE_MISSING:
            wanted = tags[0] if tags else None
        if wanted is not None:
            index = self.ocr_lang_combo.findData(wanted)
            if index >= 0:
                self.ocr_lang_combo.setCurrentIndex(index)
        # the Japanese pick's own notice: the reason the pick cannot
        # happen, and the Windows one-line guidance with it
        if ocr_model.pick_language("ja", tags) \
                == ocr_model.LANGUAGE_MISSING:
            notice = self._("ocr_notice_language_missing")
            if self.route == "winrt":
                notice += "\n" + self._("ocr_notice_windows_ja")
            self.ocr_notice_label.setText(notice)
        else:
            self.ocr_notice_label.setText("")

    def _on_langs_failed(self, message: str):
        self.ocr_lang_refresh_button.setEnabled(True)
        self.ocr_notice_label.setText(message)

    # -- the run: the scratch shape, one runner per job

    def set_running(self, running):
        self.ocr_run_button.setEnabled(not running)
        self.ocr_stop_button.setEnabled(running)

    def run_operation(self):
        op = self.ocr_op_combo.currentData()
        out_dir = self.ocr_output_edit.text().strip()
        if not out_dir:
            self.clear_results()
            self.ocr_notice_label.setText(self._("ocr_need_output"))
            return
        src = self.ocr_input_edit.text().strip()
        if not src:
            self.clear_results()
            self.ocr_notice_label.setText(self._("ocr_need_input"))
            return
        job = {"op": op, "src": src, "out_dir": out_dir,
               "ranges_text": self.ocr_ranges_edit.text()}
        if op == "raster":
            job["dpi"] = self.ocr_dpi_combo.currentData()
        else:
            if self.ocr_lang_combo.count() == 0:
                self.clear_results()
                self.ocr_notice_label.setText(
                    self._("ocr_need_language"))
                return
            job["language"] = self.ocr_lang_combo.currentData()
        self.clear_results()
        self._start_worker(ocr_model.OcrRunner(job, system=self.system))

    def _start_worker(self, runner):
        try:
            running = self._ocr_thread is not None \
                and self._ocr_thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            return  # one run at a time; the button is disabled anyway
        self.ocr_run_button.setEnabled(False)
        self.ocr_progress.setVisible(True)
        self._ocr_thread = QThread(self)
        self._ocr_worker = OcrWorker(runner)
        self._ocr_worker.moveToThread(self._ocr_thread)
        self._ocr_thread.started.connect(self._ocr_worker.run)
        self._ocr_worker.finished.connect(self._on_ocr_finished)
        self._ocr_worker.failed.connect(self._on_ocr_failed)
        self._ocr_worker.finished.connect(self._ocr_thread.quit)
        self._ocr_worker.failed.connect(self._ocr_thread.quit)
        self._ocr_thread.finished.connect(self._ocr_thread.deleteLater)
        self._ocr_thread.start()
        self.set_running(True)

    def stop_run(self):
        """The stop: the running call's whole process tree dies (the
        runner's kill rides the same shapes the budget uses)."""
        if self._ocr_worker is not None:
            self._ocr_worker.runner.kill()
        self.ocr_stop_button.setEnabled(False)

    def _on_ocr_finished(self, payload):
        _worker, result = payload
        self.set_running(False)
        self.ocr_progress.setVisible(False)
        word = result.get("word")
        if word:
            self.ocr_result_table.setRowCount(0)
            self.ocr_status_label.setText("")
            key = ocr_model.word_display_key(word) \
                or pdf_model.word_display_key(word)
            self.ocr_notice_label.setText(
                self._(key) if key else word)
            return
        rows = result.get("rows") or []
        self.ocr_result_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            page = row.get("page")
            self.ocr_result_table.setItem(
                r, 0, QTableWidgetItem(
                    "-" if page is None else str(page)))
            if "chars" in row:
                count = str(row["chars"])
            else:
                dims = row.get("dims") or [0, 0]
                count = f"{dims[0]}×{dims[1]}"
            self.ocr_result_table.setItem(r, 1, QTableWidgetItem(count))
            self.ocr_result_table.setItem(
                r, 2, QTableWidgetItem(row["sha256"]))
        self.ocr_notice_label.setText("")
        self.ocr_status_label.setText(
            ocr_model.format_status(result, self._))

    def _on_ocr_failed(self, message: str):
        self.set_running(False)
        self.ocr_progress.setVisible(False)
        self.ocr_notice_label.setText(message)

    def shutdown_thread(self):
        """The close-time wind-down (the Cohort/Notes pattern): the
        running call's tree dies first (the stop's own kill, so a real
        run answers inside the wait), then both background threads
        quit and join.  A QThread the window's destruction meets
        mid-run aborts the process - the teardown flush that deletes
        this page must never race a live thread."""
        thread = self._ocr_thread
        if thread is not None:
            try:
                running = thread.isRunning()
            except RuntimeError:
                running = False  # the wrapper's object is already gone
            if running:
                if self._ocr_worker is not None:
                    try:
                        self._ocr_worker.runner.kill()
                    except RuntimeError:
                        pass
                thread.quit()
                thread.wait(5000)
        thread = self._langs_thread
        if thread is not None:
            try:
                running = thread.isRunning()
            except RuntimeError:
                running = False
            if running:
                thread.quit()
                thread.wait(5000)


class ReplyPage(QScrollArea):
    """The 2.11.0 reply-check page: takes the receipt of the pack made
    just before it and a pasted reply, resolves the receipt's note
    paths (paths_from_receipt) and checks the reply's quotes, math and
    links against those notes (reply_check).  The reply body lives in
    the paste field only - the page logs nothing, stores nothing and
    writes nothing: the reply never reaches a file, the settings or
    the history."""

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.reply_context_label = QLabel(self._("reply_context_none"))
        self.reply_context_label.setWordWrap(True)
        self.reply_context_label.setForegroundRole(
            QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.reply_context_label)

        layout.addWidget(QLabel(self._("reply_input_label")))
        self.reply_edit = QPlainTextEdit()
        self.reply_edit.setPlaceholderText(
            self._("reply_input_placeholder"))
        layout.addWidget(self.reply_edit, stretch=1)

        run_row = QHBoxLayout()
        self.reply_run_button = QPushButton(self._("reply_run_button"))
        icons.attach(self.reply_run_button, "run")
        self.reply_run_button.setToolTip(self._("reply_run_tooltip"))
        self.reply_run_button.setEnabled(False)
        self.reply_run_button.clicked.connect(self.run_check)
        self.reply_status_label = QLabel("")
        self.reply_status_label.setWordWrap(True)
        run_row.addWidget(self.reply_run_button)
        run_row.addWidget(self.reply_status_label, stretch=1)
        layout.addLayout(run_row)
        self.reply_progress = QProgressBar()
        self.reply_progress.setRange(0, 0)
        self.reply_progress.setVisible(False)
        layout.addWidget(self.reply_progress)

        layout.addWidget(QLabel(self._("reply_quotes_title")))
        self.reply_quotes_table = self._make_block_table()
        layout.addWidget(self.reply_quotes_table, stretch=1)

        layout.addWidget(QLabel(self._("reply_math_title")))
        self.reply_math_table = self._make_block_table()
        layout.addWidget(self.reply_math_table)

        layout.addWidget(QLabel(self._("reply_links_title")))
        self.reply_links_table = QTableWidget(0, 5)
        self.reply_links_table.setHorizontalHeaderLabels([
            self._("reply_col_lines"), self._("reply_col_target"),
            self._("reply_col_state"), self._("reply_col_reason"),
            self._("reply_col_scope")])
        self.reply_links_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        self.reply_links_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.reply_links_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        layout.addWidget(self.reply_links_table, stretch=1)

        layout.addWidget(QLabel(self._("reply_totals_title")))
        self.reply_totals_table = QTableWidget(0, 2)
        self.reply_totals_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.reply_totals_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.reply_totals_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        layout.addWidget(self.reply_totals_table)

        self._vault: str | None = None
        self._receipt: dict | None = None
        self._reply_thread: QThread | None = None
        self._reply_worker: PackWorker | None = None
        self.setWidget(content)

    @staticmethod
    def _make_block_table() -> QTableWidget:
        """The four-column table the quotes and the math share (one
        engine shape): the reply lines, the level, the chars, the
        match."""
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels([])
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        return table

    # ------------------------------------------------------------------
    # the context (the last build's receipt)
    # ------------------------------------------------------------------

    def set_pack_context(self, vault: str, receipt) -> None:
        """The materials page's last build: the vault plus the receipt
        the check runs against.  Only the count rides the display -
        the note bodies are not in a receipt (the engine's own
        contract)."""
        paths = sieve_notes.paths_from_receipt(receipt)
        self._vault = vault
        self._receipt = receipt
        self.reply_context_label.setForegroundRole(
            QPalette.ColorRole.WindowText)
        self.reply_context_label.setText(self._(
            "reply_context_ready", vault=vault, n=len(list(paths))))
        self.reply_run_button.setEnabled(True)

    # ------------------------------------------------------------------
    # the check run
    # ------------------------------------------------------------------

    def run_check(self):
        if not self._vault or self._receipt is None:
            return
        reply = self.reply_edit.toPlainText()
        if not reply.strip():
            return
        try:
            running = self._reply_thread is not None and \
                self._reply_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._reply_thread.quit()
            if not self._reply_thread.wait(5000):
                return
        self._set_running(True)
        self._reply_thread = QThread(self)
        self._reply_worker = PackWorker(
            Path(self._vault), "reply",
            reply=reply, receipt=self._receipt)
        self._reply_worker.moveToThread(self._reply_thread)
        self._reply_thread.started.connect(self._reply_worker.run)
        self._reply_worker.progress.connect(self._on_progress)
        self._reply_worker.finished.connect(self._on_finished)
        self._reply_worker.failed.connect(self._on_failed)
        self._reply_worker.finished.connect(self._reply_thread.quit)
        self._reply_worker.failed.connect(self._reply_thread.quit)
        self._reply_thread.finished.connect(
            self._reply_thread.deleteLater)
        self._reply_thread.start()

    def _set_running(self, running: bool):
        self.reply_run_button.setEnabled(
            not running and self._receipt is not None)
        self.reply_progress.setVisible(running)

    def _on_progress(self, step: str):
        self.reply_status_label.setText(step)

    def _on_failed(self, message: str):
        self._set_running(False)
        self.reply_status_label.setText(message)

    def _on_finished(self, payload):
        _job, result = payload
        self._set_running(False)
        self.reply_status_label.setText("")
        self._fill_check(result["check"])

    def _fill_check(self, check: dict):
        """Every cell a verbatim piece of the engine's return (the
        display words ride the i18n layer through the model's keys)."""
        headers = [self._("reply_col_lines"), self._("reply_col_level"),
                   self._("reply_col_chars"), self._("reply_col_matches")]
        for table, rows in (
                (self.reply_quotes_table,
                 pack_model.reply_quote_rows(check)),
                (self.reply_math_table,
                 pack_model.reply_math_rows(check))):
            table.setHorizontalHeaderLabels(headers)
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                values = (row["lines"],
                          self._(row["level_key"]),
                          str(row["chars"]),
                          row["matches"] or "")
                for c, value in enumerate(values):
                    cell = QTableWidgetItem(str(value))
                    cell.setFlags(cell.flags()
                                  & ~Qt.ItemFlag.ItemIsEditable)
                    table.setItem(r, c, cell)
        rows = pack_model.reply_link_rows(check)
        self.reply_links_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = (row["lines"], row["target"],
                      self._(row["state_key"]), row["reason"] or "",
                      self._(pack_model.reply_scope_key(
                          row["in_scope"])))
            for c, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
                self.reply_links_table.setItem(r, c, cell)
        pairs = pack_model.reply_totals_rows(check)
        self.reply_totals_table.setRowCount(len(pairs))
        for r, (key, value) in enumerate(pairs):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            for cell in (item_cell, value_cell):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            self.reply_totals_table.setItem(r, 0, item_cell)
            self.reply_totals_table.setItem(r, 1, value_cell)

    def shutdown_thread(self):
        """closeEvent help (the notes pattern)."""
        try:
            running = self._reply_thread is not None and \
                self._reply_thread.isRunning()
        except RuntimeError:
            return
        if running:
            self._reply_thread.quit()
            self._reply_thread.wait(5000)


class _TagListEditor(QWidget):
    """One list key's editor (2.40.0): the items as rows with a remove
    mark and an input whose Enter adds one item.  Every add and every
    remove is one op (one undo step) - the editor itself writes
    nothing."""

    add_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, items, value_completer=None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        self._rows = QWidget(self)
        self._rows_layout = QVBoxLayout(self._rows)
        self._rows_layout.setContentsMargins(0, 0, 0, 0)
        self._rows_layout.setSpacing(2)
        layout.addWidget(self._rows)
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("")
        if value_completer is not None:
            self.input_edit.setCompleter(value_completer)
        self.input_edit.returnPressed.connect(self._on_return)
        layout.addWidget(self.input_edit)
        for item in items:
            self._add_row(item)

    def _add_row(self, item):
        row = QWidget(self._rows)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(str(item))
        label.setToolTip(str(item))
        row_layout.addWidget(label, stretch=1)
        button = QPushButton("×")
        button.setFlat(True)
        button.setFixedWidth(24)
        button.setToolTip(str(item))
        button.clicked.connect(lambda _c, item=str(item):
                               self.remove_requested.emit(item))
        row_layout.addWidget(button)
        self._rows_layout.addWidget(row)

    def _on_return(self):
        text = self.input_edit.text().strip()
        if not text:
            return
        self.add_requested.emit(text)
        self.input_edit.clear()


class _PropsPane(QScrollArea):
    """The editor page's property panel (2.40.0): the note's leading
    properties as typed inputs, one row per key - the string and the
    empty key as a one-line input, the number as a number field, the
    boolean as a check box, the date as a date choice (the datetime
    shapes stay a one-line input with the engine's own format check),
    the list as the tag input, and the `other` shape read-only with
    the fixed notice line.  The rows hand every change back as one
    engine op; this pane writes nothing and re-decides nothing."""

    op_requested = Signal(object)
    diff_requested = Signal()

    def __init__(self, lang, translator, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = translator
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setMinimumWidth(220)
        self._completion = {}
        self._note_rel = None
        content = QWidget(self)
        self._layout = QVBoxLayout(content)
        self._layout.setContentsMargins(8, 8, 8, 8)
        self._layout.setSpacing(6)
        self.title_label = QLabel(self._("props_pane_title"))
        self._layout.addWidget(self.title_label)
        self.state_label = QLabel("")
        self.state_label.setWordWrap(True)
        self._layout.addWidget(self.state_label)
        self.rows_holder = QWidget(content)
        self.rows_layout = QVBoxLayout(self.rows_holder)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(6)
        self._layout.addWidget(self.rows_holder)
        self.read_only_notice = QLabel(self._("props_read_only_note"))
        self.read_only_notice.setWordWrap(True)
        self.read_only_notice.setStyleSheet("color: #7a5c00;")
        self.read_only_notice.setVisible(False)
        self._layout.addWidget(self.read_only_notice)
        self.findings_holder = QWidget(content)
        self.findings_layout = QVBoxLayout(self.findings_holder)
        self.findings_layout.setContentsMargins(0, 0, 0, 0)
        self.findings_layout.setSpacing(2)
        self._layout.addWidget(self.findings_holder)
        self._layout.addStretch(1)
        self.add_caption = QLabel(self._("props_add_caption"))
        self._layout.addWidget(self.add_caption)
        add_row = QHBoxLayout()
        self.add_key_edit = QLineEdit()
        self.add_key_edit.setPlaceholderText(self._("props_add_key_placeholder"))
        add_row.addWidget(self.add_key_edit, stretch=1)
        self.add_type_combo = QComboBox()
        for kind in properties_model.ADD_TYPES:
            self.add_type_combo.addItem(kind, kind)
        add_row.addWidget(self.add_type_combo)
        self.add_button = QPushButton(self._("props_add_button"))
        self.add_button.clicked.connect(self._on_add_clicked)
        add_row.addWidget(self.add_button)
        self._layout.addLayout(add_row)
        self.diff_button = QPushButton(self._("props_diff_button"))
        self.diff_button.clicked.connect(self.diff_requested.emit)
        self._layout.addWidget(self.diff_button)
        self.setWidget(content)
        self.show_entries([], "", None)

    # -- the rows -------------------------------------------------------

    def set_completion(self, completion):
        """The completion candidates the page's worker gathered (the
        vault inventory and the definition); the next refresh draws
        with them."""
        self._completion = completion or {}

    def clear(self):
        self.show_entries([], "", None)

    def show_entries(self, entries, note_text, note_rel):
        """One note's rows: the engine's entries verbatim, reshaped
        into the typed editors.  The add row joins with the key
        completion; the definition's description rides the row's
        tooltip and its choices ride the value combo."""
        self._note_rel = note_rel
        for _i in range(self.rows_layout.count()):
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        if self._note_rel is None:
            self.state_label.setText(self._("props_pane_no_note"))
            self.add_key_edit.setEnabled(False)
            self.add_type_combo.setEnabled(False)
            self.add_button.setEnabled(False)
            self.diff_button.setEnabled(False)
        else:
            self.state_label.setText(self._("props_pane_empty")
                                     if not entries else "")
            self.add_key_edit.setEnabled(True)
            self.add_type_combo.setEnabled(True)
            self.add_button.setEnabled(True)
            self.diff_button.setEnabled(True)
        keys_completer = QCompleter(
            [name for name, _n in (self._completion.get("keys") or [])],
            self.add_key_edit)
        keys_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.add_key_edit.setCompleter(keys_completer)
        has_read_only = False
        lines = (note_text or "").split("\n")
        for entry in entries:
            info = (self._completion.get("definition") or {}).get(
                entry["key"])
            kind, value = properties_model.typed_editor_kind(entry, info)
            if kind == "read_only":
                has_read_only = True
            self.rows_layout.addWidget(
                self._build_row(entry, kind, value, info, lines))
        self.read_only_notice.setVisible(has_read_only)

    def show_findings(self, findings):
        """The engine's property findings of the open note, one quiet
        line per finding (the save never stops on them)."""
        for _i in range(self.findings_layout.count()):
            item = self.findings_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for finding in findings:
            key = "props_finding_" + str(finding.get("kind"))
            if self._has_word(key):
                label = QLabel(self._(key, name=str(finding.get("name"))))
            else:
                label = QLabel(str(finding.get("kind")))
            label.setWordWrap(True)
            label.setStyleSheet("color: #7a5c00;")
            self.findings_layout.addWidget(label)

    def _has_word(self, key):
        from sieve_tray_i18n import STRINGS  # the screens' own words
        return key in STRINGS.get(self.lang, {})

    def _build_row(self, entry, kind, value, info, lines):
        row = QWidget(self.rows_holder)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        label_text = str(entry["key"])
        if info is not None and info.get("required"):
            label_text += " (" + self._("props_required_mark") + ")"
        label = QLabel(label_text)
        if info is not None and info.get("description"):
            label.setToolTip(str(info["description"]))
        layout.addWidget(label, stretch=0)
        editor = self._build_editor(entry, kind, value, info, lines)
        layout.addWidget(editor, stretch=1)
        if kind != "read_only":
            remove = QPushButton(self._("props_remove_button"))
            remove.setToolTip(self._("props_remove_tooltip"))
            remove.clicked.connect(
                lambda _c, key=str(entry["key"]): self.op_requested.emit(
                    properties_model.remove_op(key)))
            layout.addWidget(remove)
        return row

    def _build_editor(self, entry, kind, value, info, lines):
        key = str(entry["key"])
        if kind == "read_only":
            text = "\n".join(lines[entry["start"]:entry["end"] + 1])
            label = QLabel(text)
            label.setWordWrap(True)
            return label
        if kind == "checkbox":
            box = QCheckBox()
            box.setChecked(bool(value))
            box.toggled.connect(
                lambda on, key=key: self.op_requested.emit(
                    properties_model.set_op(key, "boolean",
                                            "true" if on else "false")))
            return box
        if kind in ("number", "line", "date_line"):
            choices = properties_model.value_choices(key, str(value),
                                                      self._completion) \
                if info is not None and info.get("choices") else None
            if choices:
                editor = QComboBox()
                editor.addItems(choices)
                current = str(value)
                index = editor.findText(current)
                if index >= 0:
                    editor.setCurrentIndex(index)
                if info is not None and info.get("description"):
                    editor.setToolTip(str(info["description"]))
                editor.activated.connect(
                    lambda _i, editor=editor, key=key, kind=kind:
                    self.op_requested.emit(properties_model.set_op(
                        key, kind, editor.currentText())))
                return editor
            edit = QLineEdit(str(value))
            if info is not None and info.get("description"):
                edit.setToolTip(str(info["description"]))
            completer = self._value_completer(key, info)
            if completer is not None:
                edit.setCompleter(completer)
            edit.editingFinished.connect(
                lambda edit=edit, key=key, kind=kind:
                self._on_line_committed(edit, key, kind))
            return edit
        if kind == "date_pick":
            edit = QDateEdit()
            edit.setCalendarPopup(True)
            edit.setDisplayFormat("yyyy-MM-dd")
            date_value = QDate.fromString(str(value), "yyyy-MM-dd")
            if date_value.isValid():
                edit.setDate(date_value)
            if info is not None and info.get("description"):
                edit.setToolTip(str(info["description"]))
            edit.editingFinished.connect(
                lambda edit=edit, key=key:
                self._on_date_committed(edit, key))
            return edit
        # the tag list: the items one op at a time; the input's
        # completion rides the inventory's observed values
        completer = self._value_completer(key, info)
        editor = _TagListEditor(value or [], completer)
        editor.add_requested.connect(
            lambda item, key=key: self.op_requested.emit(
                properties_model.list_add_op(key, item)))
        editor.remove_requested.connect(
            lambda item, key=key: self.op_requested.emit(
                properties_model.list_remove_op(key, item)))
        return editor

    def _value_completer(self, key, info):
        if info is not None and info.get("choices"):
            model = list(info["choices"])
        else:
            model = list((self._completion.get("values") or {}).get(key)
                         or [])
        if not model:
            return None
        completer = QCompleter(model, self)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        return completer

    def _on_line_committed(self, edit, key, kind):
        text = edit.text()
        op = properties_model.set_op(key, kind, text)
        self.op_requested.emit(op)

    def _on_date_committed(self, edit, key):
        self.op_requested.emit(properties_model.set_op(
            key, "date", edit.date().toString("yyyy-MM-dd")))

    def _on_add_clicked(self):
        key = self.add_key_edit.text().strip()
        if not key:
            return
        kind = self.add_type_combo.currentData()
        self.op_requested.emit(properties_model.add_property_op(key, kind))
        self.add_key_edit.clear()


class ExploreWorker(QObject):
    """The Explore notes page's engine lanes (2.40.0): the observation
    (the inventory, the tags, the index and the definition), the find,
    the bulk plan, the bulk apply and the undo run off the UI thread.
    The worker reads no widget; the writes ride only the apply and the
    undo lanes (the engine's own)."""

    finished = Signal(object)   # (job, result)
    failed = Signal(str)

    def __init__(self, job, vault, **kwargs):
        super().__init__()
        self.job = job
        self.vault = vault
        self.kwargs = kwargs

    def run(self):
        try:
            if self.job == "observe":
                result = {
                    "inventory": properties_model.read_inventory(self.vault),
                    "tags": properties_model.read_tags(self.vault),
                    "definition": properties_model.read_definition(
                        self.vault),
                    "index": sieve_notes.build_vault_index(self.vault),
                }
            elif self.job == "find":
                result = {"find": properties_model.find_notes(
                    self.vault,
                    tag_text=self.kwargs.get("tag_text", ""),
                    property_text=self.kwargs.get("property_text", ""))}
            elif self.job == "plan":
                result = {"plan": properties_model.plan_bulk(
                    self.vault, self.kwargs["ops"],
                    notes=self.kwargs.get("notes") or ())}
            elif self.job == "apply":
                result = {"apply": properties_model.apply_bulk(
                    self.vault, self.kwargs["ops"],
                    self.kwargs["notes"], self.kwargs["undo_log_path"])}
            elif self.job == "undo":
                result = {"undo": properties_model.undo_last(
                    self.kwargs["log_path"])}
            else:
                raise ValueError(f"unknown explore job: {self.job}")
            self.finished.emit((self.job, result))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class DefinitionDialog(QDialog):
    """The key definitions' editor (2.40.0): one table row per key,
    the engine's attribute set in the columns; the save runs the
    engine's own loader over the built text first and shows the diff
    (a new file shows the whole content) before anything is written.
    The file lands at the vault's ``.sieve-notes/properties.json`` -
    two-space indent, LF, one trailing newline."""

    def __init__(self, vault, definition, lang, translator, parent=None):
        super().__init__(parent)
        self.vault = Path(vault)
        self.lang = lang
        self._ = translator
        self.setWindowTitle(self._("explore_def_caption"))
        self.definition_path = self.vault / \
            properties_model.PROPERTIES_DEFINITION_RELPATH
        self.current_text = None
        if self.definition_path.exists():
            try:
                self.current_text = self.definition_path.read_text(
                    encoding="utf-8")
            except OSError:
                self.current_text = None
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 6, self)
        self.table.setHorizontalHeaderLabels([
            self._("explore_def_col_key"),
            self._("explore_def_col_type"),
            self._("explore_def_col_required"),
            self._("explore_def_col_description"),
            self._("explore_def_col_example"),
            self._("explore_def_col_values"),
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive)
        layout.addWidget(self.table, stretch=1)
        type_row = QHBoxLayout()
        self.type_combo = QComboBox()
        for kind in properties_model.PROP_DEF_TYPES:
            self.type_combo.addItem(kind, kind)
        self.type_combo.setCurrentIndex(0)
        type_row.addWidget(QLabel(self._("explore_def_col_type")))
        type_row.addWidget(self.type_combo)
        self.new_key_edit = QLineEdit()
        self.new_key_edit.setPlaceholderText(
            self._("explore_def_col_key"))
        type_row.addWidget(self.new_key_edit, stretch=1)
        self.add_row_button = QPushButton(self._("explore_def_add_row"))
        self.add_row_button.clicked.connect(self._on_add_row)
        type_row.addWidget(self.add_row_button)
        self.remove_row_button = QPushButton(
            self._("explore_def_remove_row"))
        self.remove_row_button.clicked.connect(self._on_remove_row)
        type_row.addWidget(self.remove_row_button)
        layout.addLayout(type_row)
        self.diff_label = QLabel("")
        self.diff_label.setWordWrap(True)
        layout.addWidget(self.diff_label)
        self.diff_box = QPlainTextEdit()
        self.diff_box.setReadOnly(True)
        self.diff_box.setMaximumHeight(160)
        self.diff_box.setVisible(False)
        layout.addWidget(self.diff_box)
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            self._("explore_def_save"))
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        rows = properties_model.definition_rows(definition)
        for row in rows:
            self._append_row(row)
        self.resize(640, 420)

    def _append_row(self, row):
        r = self.table.rowCount()
        self.table.insertRow(r)
        self.table.setItem(r, 0, QTableWidgetItem(str(row["key"])))
        type_cell = QTableWidgetItem(str(row["type"]))
        self.table.setItem(r, 1, type_cell)
        required_item = QTableWidgetItem()
        required_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable
                               | Qt.ItemFlag.ItemIsEnabled
                               | Qt.ItemFlag.ItemIsSelectable)
        required_item.setCheckState(Qt.CheckState.Checked
                                    if row["required"]
                                    else Qt.CheckState.Unchecked)
        self.table.setItem(r, 2, required_item)
        self.table.setItem(r, 3, QTableWidgetItem(str(row["description"])))
        self.table.setItem(r, 4, QTableWidgetItem(str(row["example"])))
        self.table.setItem(r, 5,
                           QTableWidgetItem(", ".join(row["values"])))

    def _on_add_row(self):
        name = self.new_key_edit.text().strip()
        if not name:
            return
        self._append_row({"key": name,
                          "type": self.type_combo.currentData(),
                          "required": False, "description": "",
                          "example": "", "values": []})
        self.new_key_edit.clear()

    def _on_remove_row(self):
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def _collect_spec(self) -> dict:
        """The table's rows as the definition's key spec (the values
        split on commas; empty optional attributes stay out)."""
        spec = {}
        for r in range(self.table.rowCount()):
            name = (self.table.item(r, 0).text() or "").strip() \
                if self.table.item(r, 0) is not None else ""
            if not name:
                continue
            entry = {}
            type_text = (self.table.item(r, 1).text() or "").strip() \
                if self.table.item(r, 1) is not None else ""
            if type_text:
                # an unknown type rides the spec so the engine's own
                # check refuses the save with its word
                entry["type"] = type_text
            required = self.table.item(r, 2) is not None \
                and self.table.item(r, 2).checkState() \
                == Qt.CheckState.Checked
            if required:
                entry["required"] = True
            for column, attr in ((3, "description"), (4, "example")):
                text = (self.table.item(r, column).text() or "").strip() \
                    if self.table.item(r, column) is not None else ""
                if text:
                    entry[attr] = text
            values_text = (self.table.item(r, 5).text() or "").strip() \
                if self.table.item(r, 5) is not None else ""
            if values_text:
                values = [part.strip() for part in values_text.split(",")
                          if part.strip()]
                if values:
                    entry["values"] = values
            spec[name] = entry
        return spec

    def _on_save(self):
        text = properties_model.definition_document(self._collect_spec())
        checked = properties_model.validate_definition_text(text)
        if checked["error"] is not None:
            reason_key = "explore_def_reason_" \
                + str(checked["error"]["reason"])
            reason = self._(reason_key) if reason_key in STRINGS_KEYS() \
                else str(checked["error"]["reason"])
            self.status_label.setText(self._(
                "explore_def_bad", key_name=str(checked["error"]["key"]),
                reason=reason))
            return
        # the diff (a new file shows the whole content) before the
        # write; the write itself is the user's explicit save
        if self.current_text is None:
            self.diff_label.setText(self._("explore_def_diff_new"))
        else:
            self.diff_label.setText("")
        self.diff_box.setVisible(True)
        self.diff_box.setPlainText(text)
        confirm = QMessageBox(self)
        confirm.setWindowTitle(self._("explore_def_caption"))
        confirm.setText(self._("explore_def_save") + "?")
        confirm.setStandardButtons(QMessageBox.StandardButton.Yes
                                   | QMessageBox.StandardButton.No)
        if confirm.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            self.definition_path.parent.mkdir(parents=True, exist_ok=True)
            self.definition_path.write_bytes(text.encode("utf-8"))
        except OSError:
            self.status_label.setText(self._("explore_reject_write_failed"))
            return
        self.new_text = text
        self.accept()


def STRINGS_KEYS():
    """The i18n key set the dialog's reason words ride (the ja block
    holds every key the parity test pins)."""
    from sieve_tray_i18n import STRINGS
    return STRINGS["ja"]


class ExploreNotesPage(QScrollArea):
    """The 2.40.0 Explore notes page: the vault's files, properties
    and tags in one screen.  The Files tab reuses the editor tree's
    own part (the same QTreeWidget build from the engine's index),
    narrowed by path, tag or property through the engine's find lane.
    The Properties tab lists the keys and their values (the top 10
    and the rest behind one expand), the tag tab lists the tags and
    the engine's ``tag_variants``; a double-click opens the note in
    the write screen.  The bulk changes run the engine's plan first -
    the apply is the user's explicit step after it, the undo log
    lands in the tray's own store outside the vault, and the history
    keeps the key names, the operation kinds and the counts only.
    The values and the key texts stay on the screens."""

    open_note_requested = Signal(str, str, int)
    # 2.40.0: the history table refreshes after an apply or an undo
    # (the container reads the storage's own rows)
    history_changed = Signal()

    def __init__(self, lang, storage=None, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._storage = storage
        self._ = lambda label, **kw: tr(lang, label, **kw)
        self._vault = None
        self._index = None
        self._inventory = None
        self._tags = None
        self._definition = None
        self._completion = {}
        self._selected_key = None
        self._selected_value = None
        self._selected_variant = None
        self._values_expanded = False
        self._matched_paths = None
        self._last_plan = None
        self._last_apply = None
        self._pending_log_name = None
        self._thread = None
        self._worker = None

        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        self.desc_label = QLabel(self._("explore_notes_desc"))
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        vault_row = QHBoxLayout()
        self.explore_vault_label = QLabel(self._("explore_vault_label"))
        vault_row.addWidget(self.explore_vault_label)
        self.explore_vault_edit = QLineEdit()
        self.explore_vault_edit.setPlaceholderText(
            self._("explore_pick_folder"))
        vault_row.addWidget(self.explore_vault_edit, stretch=1)
        self.explore_browse_button = QPushButton(self._("explore_pick_folder"))
        self.explore_browse_button.clicked.connect(self.choose_vault)
        vault_row.addWidget(self.explore_browse_button)
        self.explore_reload_button = QPushButton(self._("explore_reload"))
        self.explore_reload_button.clicked.connect(self._reload)
        vault_row.addWidget(self.explore_reload_button)
        layout.addLayout(vault_row)

        run_row = QHBoxLayout()
        self.explore_status_label = QLabel("")
        self.explore_status_label.setWordWrap(True)
        run_row.addWidget(self.explore_status_label, stretch=1)
        self.explore_progress = QProgressBar()
        self.explore_progress.setRange(0, 1)
        self.explore_progress.setValue(0)
        self.explore_progress.setTextVisible(False)
        self.explore_progress.setVisible(False)
        run_row.addWidget(self.explore_progress)
        layout.addLayout(run_row)

        self.explore_tabs = QTabWidget()
        layout.addWidget(self.explore_tabs, stretch=1)

        self._build_files_tab()
        self._build_properties_tab()
        self._build_tags_tab()

        self.setWidget(content)

    # ------------------------------------------------------------------
    # the Files tab
    # ------------------------------------------------------------------

    def _build_files_tab(self):
        files = QWidget()
        layout = QVBoxLayout(files)
        filter_row = QHBoxLayout()
        self.explore_search_edit = QLineEdit()
        self.explore_search_edit.setPlaceholderText(
            self._("explore_search_placeholder"))
        self.explore_search_edit.setClearButtonEnabled(True)
        self.explore_search_edit.textChanged.connect(
            lambda _t: self._fill_tree())
        filter_row.addWidget(self.explore_search_edit, stretch=1)
        self.explore_tag_edit = QLineEdit()
        self.explore_tag_edit.setPlaceholderText(
            self._("explore_tag_filter_label"))
        filter_row.addWidget(self.explore_tag_edit)
        self.explore_property_edit = QLineEdit()
        self.explore_property_edit.setPlaceholderText(
            self._("explore_property_filter_label"))
        filter_row.addWidget(self.explore_property_edit)
        self.explore_narrow_button = QPushButton(
            self._("explore_filter_apply"))
        self.explore_narrow_button.clicked.connect(self._run_find)
        filter_row.addWidget(self.explore_narrow_button)
        self.explore_clear_button = QPushButton(self._("explore_filter_clear"))
        self.explore_clear_button.clicked.connect(self._clear_filters)
        filter_row.addWidget(self.explore_clear_button)
        layout.addLayout(filter_row)
        self.explore_tree = QTreeWidget()
        self.explore_tree.setHeaderHidden(True)
        self.explore_tree.itemDoubleClicked.connect(
            self._on_tree_open)
        layout.addWidget(self.explore_tree, stretch=1)
        hint = QLabel(self._("explore_open_note_tooltip"))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.explore_tabs.addTab(files, self._("explore_files_tab"))

    def _fill_tree(self):
        self.explore_tree.clear()
        paths = self._matched_paths
        if paths is None and self._index is not None:
            paths = list(self._index.note_paths())
        needle = self.explore_search_edit.text().lower()
        folder_items = {}
        for path in sorted(paths or []):
            if needle and needle not in path.lower():
                continue
            parent = None
            parts = path.split("/")
            key = ""
            for part in parts[:-1]:
                key = (key + "/" + part) if key else part
                if key not in folder_items:
                    holder = QTreeWidgetItem([part])
                    holder.setFlags(holder.flags()
                                    & ~Qt.ItemFlag.ItemIsSelectable)
                    if parent is None:
                        self.explore_tree.addTopLevelItem(holder)
                    else:
                        parent.addChild(holder)
                    folder_items[key] = holder
                parent = folder_items[key]
            item = QTreeWidgetItem([parts[-1]])
            item.setData(0, Qt.ItemDataRole.UserRole, path)
            if parent is None:
                self.explore_tree.addTopLevelItem(item)
            else:
                parent.addChild(item)
        if not (paths or []):
            empty = QTreeWidgetItem([self._("explore_tree_empty")])
            empty.setFlags(empty.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            self.explore_tree.addTopLevelItem(empty)

    def _on_tree_open(self, item, _column):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and self._vault is not None:
            self.open_note_requested.emit(str(self._vault), path, 1)

    def _run_find(self):
        """The narrowing rides the engine's find lane (the tag and the
        KEY=VALUE property condition join with AND)."""
        if self._vault is None:
            self._set_status(self._("explore_empty_vault"))
            return
        self._start_worker("find", self._vault,
                           tag_text=self.explore_tag_edit.text(),
                           property_text=self.explore_property_edit.text())

    def _clear_filters(self):
        self.explore_tag_edit.clear()
        self.explore_property_edit.clear()
        self._matched_paths = None
        self._fill_tree()

    # ------------------------------------------------------------------
    # the Properties tab
    # ------------------------------------------------------------------

    def _build_properties_tab(self):
        props = QWidget()
        layout = QVBoxLayout(props)
        keys_caption_row = QHBoxLayout()
        keys_caption_row.addWidget(QLabel(self._("explore_keys_caption")))
        keys_caption_row.addStretch(1)
        self.explore_def_edit_button = QPushButton(
            self._("explore_def_edit"))
        self.explore_def_edit_button.clicked.connect(
            self._open_definition_dialog)
        keys_caption_row.addWidget(self.explore_def_edit_button)
        layout.addLayout(keys_caption_row)
        body = QHBoxLayout()
        self.explore_keys_table = self._make_table([
            self._("explore_col_key"), self._("explore_col_notes"),
            self._("explore_col_types"), self._("explore_col_variant"),
            self._("explore_col_description"),
        ])
        self.explore_keys_table.setMaximumWidth(340)
        self.explore_keys_table.itemSelectionChanged.connect(
            self._on_key_selected)
        self.explore_keys_table.cellClicked.connect(
            self._on_keys_cell_clicked)
        body.addWidget(self.explore_keys_table, stretch=2)
        right = QVBoxLayout()
        self.explore_values_caption = QLabel("")
        right.addWidget(self.explore_values_caption)
        self.explore_values_table = self._make_table([
            self._("explore_col_value"), self._("explore_col_notes"),
        ])
        self.explore_values_table.setMaximumHeight(180)
        self.explore_values_table.itemSelectionChanged.connect(
            self._on_value_selected)
        right.addWidget(self.explore_values_table)
        self.explore_expand_button = QPushButton(
            self._("explore_values_expand"))
        self.explore_expand_button.setVisible(False)
        self.explore_expand_button.clicked.connect(self._expand_values)
        right.addWidget(self.explore_expand_button)
        self.explore_matched_caption = QLabel("")
        right.addWidget(self.explore_matched_caption)
        self.explore_matched_list = QListWidget()
        self.explore_matched_list.setMaximumHeight(160)
        self.explore_matched_list.itemDoubleClicked.connect(
            self._on_matched_open)
        right.addWidget(self.explore_matched_list)
        body.addLayout(right, stretch=3)
        layout.addLayout(body, stretch=1)

        # -- the bulk management (the plan first, then the explicit
        # apply; the undo rides the log the apply leaves behind)
        self.explore_bulk_caption = QLabel(self._("explore_bulk_caption"))
        layout.addWidget(self.explore_bulk_caption)
        bulk_row = QHBoxLayout()
        bulk_row.addWidget(QLabel(self._("explore_bulk_action_label")))
        self.explore_bulk_action_combo = QComboBox()
        for action, key in (
                ("rename_key", "explore_bulk_action_rename_key"),
                ("replace_value", "explore_bulk_action_replace_value"),
                ("remove_key", "explore_bulk_action_remove_key"),
                ("list_add", "explore_bulk_action_list_add"),
                ("list_remove", "explore_bulk_action_list_remove")):
            self.explore_bulk_action_combo.addItem(self._(key), action)
        self.explore_bulk_action_combo.currentIndexChanged.connect(
            lambda _i: self._sync_bulk_fields())
        bulk_row.addWidget(self.explore_bulk_action_combo)
        self.explore_bulk_key_label = QLabel("")
        bulk_row.addWidget(self.explore_bulk_key_label, stretch=1)
        layout.addLayout(bulk_row)
        bulk_value_row = QHBoxLayout()
        self.explore_bulk_value_label = QLabel(
            self._("explore_bulk_value_label"))
        bulk_value_row.addWidget(self.explore_bulk_value_label)
        self.explore_bulk_value_edit = QLineEdit()
        bulk_value_row.addWidget(self.explore_bulk_value_edit, stretch=1)
        self.explore_bulk_new_value_label = QLabel(
            self._("explore_bulk_new_value_label"))
        bulk_value_row.addWidget(self.explore_bulk_new_value_label)
        self.explore_bulk_new_value_edit = QLineEdit()
        bulk_value_row.addWidget(self.explore_bulk_new_value_edit, stretch=1)
        self.explore_bulk_new_key_label = QLabel(
            self._("explore_bulk_new_key_label"))
        bulk_value_row.addWidget(self.explore_bulk_new_key_label)
        self.explore_bulk_new_key_edit = QLineEdit()
        bulk_value_row.addWidget(self.explore_bulk_new_key_edit, stretch=1)
        layout.addLayout(bulk_value_row)
        targets_row = QHBoxLayout()
        targets_row.addWidget(QLabel(self._("explore_bulk_targets_caption")))
        targets_row.addStretch(1)
        layout.addLayout(targets_row)
        self.explore_targets_list = QListWidget()
        self.explore_targets_list.setMaximumHeight(120)
        layout.addWidget(self.explore_targets_list)
        bulk_run_row = QHBoxLayout()
        self.explore_plan_button = QPushButton(self._("explore_bulk_plan"))
        self.explore_plan_button.clicked.connect(self._run_plan)
        bulk_run_row.addWidget(self.explore_plan_button)
        self.explore_apply_button = QPushButton(self._("explore_bulk_apply"))
        self.explore_apply_button.setEnabled(False)
        self.explore_apply_button.clicked.connect(self._run_apply)
        bulk_run_row.addWidget(self.explore_apply_button)
        self.explore_undo_button = QPushButton(self._("explore_bulk_undo"))
        self.explore_undo_button.setEnabled(False)
        self.explore_undo_button.clicked.connect(self._run_undo)
        bulk_run_row.addWidget(self.explore_undo_button)
        self.explore_bulk_status = QLabel("")
        self.explore_bulk_status.setWordWrap(True)
        bulk_run_row.addWidget(self.explore_bulk_status, stretch=1)
        layout.addLayout(bulk_run_row)
        self.explore_plan_counts_label = QLabel("")
        layout.addWidget(self.explore_plan_counts_label)
        self.explore_plan_table = self._make_table([
            self._("explore_plan_col_path"),
            self._("explore_plan_col_before"),
            self._("explore_plan_col_after"),
            self._("explore_plan_col_state"),
        ])
        self.explore_plan_table.setMaximumHeight(180)
        layout.addWidget(self.explore_plan_table)
        self.explore_tabs.addTab(props, self._("explore_properties_tab"))

    def _make_table(self, headers) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSortingEnabled(False)
        return table

    def _fill_keys_table(self):
        rows = (self._inventory or {}).get("keys") or []
        described = (self._completion or {}).get("definition") or {}
        variant_keys = set()
        for group in (self._inventory or {}).get("key_variants") or []:
            for name in group:
                variant_keys.add(name)
        self.explore_keys_table.setSortingEnabled(False)
        self.explore_keys_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            info = described.get(row["key"])
            cells = [
                str(row["key"]),
                str(row["notes"]),
                ", ".join(row.get("types") or []),
                self._("explore_variant_mark")
                if row["key"] in variant_keys else "",
                str(info.get("description")) if info else "",
            ]
            for c, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
                self.explore_keys_table.setItem(r, c, item)
            self.explore_keys_table.item(r, 0).setData(
                Qt.ItemDataRole.UserRole, row)
        # the engine's own key order stays (the note count desc, ties
        # in the name's order) - sorting never re-applies here

    def _on_keys_cell_clicked(self, row, column):
        """The variant mark's click answers with the spelling group
        and the notes the group's keys carry."""
        if column != 3 or self.explore_keys_table.item(row, 0) is None:
            return
        row_data = self.explore_keys_table.item(row, 0).data(
            Qt.ItemDataRole.UserRole)
        if not row_data:
            return
        key = row_data["key"]
        for group in (self._inventory or {}).get("key_variants") or []:
            if key in group:
                self._show_variant_group(list(group))
                return

    def _show_variant_group(self, group):
        """The variant spellings' combined paths (the engine's row
        order, deduplicated)."""
        paths = []
        for row in (self._inventory or {}).get("keys") or []:
            if row["key"] in group:
                for path in row.get("paths") or []:
                    if path not in paths:
                        paths.append(path)
        self._selected_variant = list(group)
        self._selected_value = None
        self.explore_values_caption.setText(self._(
            "explore_variant_caption", names=", ".join(group)))
        self.explore_values_table.setRowCount(0)
        self.explore_expand_button.setVisible(False)
        self.explore_matched_caption.setText(
            self._("explore_matched_caption"))
        self._fill_matched_list(paths)

    def _on_key_selected(self):
        items = self.explore_keys_table.selectedItems()
        if not items:
            return
        row = items[0].row()
        row_item = self.explore_keys_table.item(row, 0)
        if row_item is None:
            return
        row_data = row_item.data(Qt.ItemDataRole.UserRole)
        if not row_data:
            return
        self._selected_key = row_data["key"]
        self._selected_variant = None
        self._selected_value = None
        self._values_expanded = False
        self.explore_bulk_key_label.setText(self._selected_key)
        self._fill_values()

    def _fill_values(self):
        values = self._selected_values_rows()
        self.explore_values_caption.setText(self._(
            "explore_values_caption", key_name=self._selected_key or ""))
        # the engine's own value order stays (the usage count desc, the
        # top 10 first) - sorting never re-applies here
        self.explore_values_table.setRowCount(len(values))
        for r, value_row in enumerate(values):
            value_item = QTableWidgetItem(str(value_row["value"]))
            count_item = QTableWidgetItem(str(value_row["count"]))
            for cell in (value_item, count_item):
                cell.setFlags(cell.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
            self.explore_values_table.setItem(r, 0, value_item)
            self.explore_values_table.setItem(r, 1, count_item)
            self.explore_values_table.item(r, 0).setData(
                Qt.ItemDataRole.UserRole, value_row)
        # the top 10 ride the screen, the rest behind one expand
        if len(values) > 10:
            self.explore_values_table.setRowCount(10)
            self.explore_expand_button.setVisible(True)
            self.explore_expand_button.setText(self._(
                "explore_values_more",
                count=len(values) - 10))
        else:
            self.explore_expand_button.setVisible(False)

    def _selected_values_rows(self) -> list:
        for row in (self._inventory or {}).get("keys") or []:
            if row["key"] == self._selected_key:
                return list(row.get("values") or [])
        return []

    def _expand_values(self):
        self._values_expanded = True
        self._fill_values()

    def _on_value_selected(self):
        items = self.explore_values_table.selectedItems()
        if not items:
            return
        value_item = self.explore_values_table.item(items[0].row(), 0)
        if value_item is None:
            return
        value_row = value_item.data(Qt.ItemDataRole.UserRole)
        if not value_row:
            return
        self._selected_value = value_row["value"]
        self.explore_bulk_value_edit.setText(str(self._selected_value))
        self.explore_matched_caption.setText(
            self._("explore_matched_caption"))
        self._fill_matched_list(list(value_row.get("paths") or []))

    def _fill_matched_list(self, paths):
        self.explore_matched_list.clear()
        for path in paths or []:
            self.explore_matched_list.addItem(QListWidgetItem(str(path)))

    def _on_matched_open(self, item):
        if self._vault is not None:
            self.open_note_requested.emit(str(self._vault), item.text(), 1)

    # ------------------------------------------------------------------
    # the Tags tab
    # ------------------------------------------------------------------

    def _build_tags_tab(self):
        tags = QWidget()
        layout = QVBoxLayout(tags)
        layout.addWidget(QLabel(self._("explore_tags_caption")))
        self.explore_tags_table = self._make_table([
            self._("explore_col_tag"), self._("explore_col_notes"),
            self._("explore_col_occurrences"),
        ])
        self.explore_tags_table.itemSelectionChanged.connect(
            self._on_tag_selected)
        layout.addWidget(self.explore_tags_table, stretch=2)
        self.explore_tag_variants_caption = QLabel(
            self._("explore_tag_variants_caption"))
        layout.addWidget(self.explore_tag_variants_caption)
        self.explore_tag_variants_list = QListWidget()
        self.explore_tag_variants_list.setMaximumHeight(120)
        self.explore_tag_variants_list.itemDoubleClicked.connect(
            self._on_variant_notes_open)
        layout.addWidget(self.explore_tag_variants_list)
        self.explore_tag_matched_caption = QLabel("")
        layout.addWidget(self.explore_tag_matched_caption)
        self.explore_tag_matched_list = QListWidget()
        self.explore_tag_matched_list.setMaximumHeight(160)
        self.explore_tag_matched_list.itemDoubleClicked.connect(
            self._on_matched_open)
        layout.addWidget(self.explore_tag_matched_list)
        self.explore_tabs.addTab(tags, self._("explore_tags_tab"))
        self._tag_variant_paths = {}

    def _fill_tags_table(self):
        rows = (self._tags or {}).get("tags") or []
        self.explore_tags_table.setSortingEnabled(False)
        self.explore_tags_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, text in enumerate((str(row["name"]),
                                      str(row["notes"]),
                                      str(row["occurrences"]))):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
                self.explore_tags_table.setItem(r, c, item)
            self.explore_tags_table.item(r, 0).setData(
                Qt.ItemDataRole.UserRole, row["name"])
        self.explore_tags_table.setSortingEnabled(True)
        self.explore_tag_variants_list.clear()
        self._tag_variant_paths = {}
        for group in (self._tags or {}).get("tag_variants") or []:
            item = QListWidgetItem(", ".join(group.get("names") or []))
            item.setData(Qt.ItemDataRole.UserRole,
                         list(group.get("paths") or []))
            self.explore_tag_variants_list.addItem(item)

    def _on_tag_selected(self):
        items = self.explore_tags_table.selectedItems()
        if not items:
            return
        name = self.explore_tags_table.item(items[0].row(), 0).text()
        self._start_worker("find", self._vault, tag_text=name,
                           property_text="",
                           job_key="tag_notes")

    def _on_variant_notes_open(self, item):
        paths = item.data(Qt.ItemDataRole.UserRole) or []
        self.explore_tag_matched_caption.setText(
            self._("explore_matched_caption"))
        self._fill_tag_matched_list(paths)

    def _fill_tag_matched_list(self, paths):
        self.explore_tag_matched_list.clear()
        for path in paths or []:
            self.explore_tag_matched_list.addItem(QListWidgetItem(str(path)))

    # ------------------------------------------------------------------
    # the bulk lanes (plan -> apply -> undo)
    # ------------------------------------------------------------------

    def _sync_bulk_fields(self):
        action = self.explore_bulk_action_combo.currentData()
        self.explore_bulk_value_edit.setVisible(
            action in ("list_add", "list_remove", "replace_value"))
        self.explore_bulk_value_label.setVisible(
            action in ("list_add", "list_remove", "replace_value"))
        self.explore_bulk_new_value_edit.setVisible(
            action == "replace_value")
        self.explore_bulk_new_value_label.setVisible(
            action == "replace_value")
        self.explore_bulk_new_key_edit.setVisible(action == "rename_key")
        self.explore_bulk_new_key_label.setVisible(action == "rename_key")

    def _bulk_ops(self):
        """The op list one action builds (the engine's own op shapes);
        the replace resolves the key's type from the definition first,
        then the single observed type, then string."""
        action = self.explore_bulk_action_combo.currentData()
        key = self._selected_key
        if key is None:
            return None
        if action == "rename_key":
            new_key = self.explore_bulk_new_key_edit.text().strip()
            if not new_key:
                return None
            return properties_model.bulk_ops(action, key, new_key=new_key)
        if action == "replace_value":
            value_type = self._key_value_type(key)
            new_value = self.explore_bulk_new_value_edit.text()
            return properties_model.bulk_ops(action, key,
                                             value_type=value_type,
                                             new_value=new_value)
        value = self.explore_bulk_value_edit.text()
        if not value:
            return None
        return properties_model.bulk_ops(action, key, value=value)

    def _key_value_type(self, key) -> str:
        info = (self._completion or {}).get("definition", {}).get(key)
        if info and info.get("type"):
            return str(info["type"])
        for row in (self._inventory or {}).get("keys") or []:
            if row["key"] == key:
                types = row.get("types") or []
                if len(types) == 1:
                    return str(types[0])
        return "string"

    def _bulk_target_paths(self) -> list:
        """The notes the action matches: a replace rides the old
        value's own paths (the set op is unconditional, so the notes
        that carry the value are the only safe targets); the other
        actions ride the key's paths (or the variant group's)."""
        action = self.explore_bulk_action_combo.currentData()
        if action == "replace_value":
            old_value = self.explore_bulk_value_edit.text()
            for row in (self._inventory or {}).get("keys") or []:
                if row["key"] == self._selected_key:
                    for value_row in row.get("values") or []:
                        if str(value_row["value"]) == old_value:
                            return list(value_row.get("paths") or [])
            return []
        if self._selected_value is not None:
            for row in (self._inventory or {}).get("keys") or []:
                if row["key"] == self._selected_key:
                    for value_row in row.get("values") or []:
                        if value_row["value"] == self._selected_value:
                            return list(value_row.get("paths") or [])
        for row in (self._inventory or {}).get("keys") or []:
            if row["key"] == self._selected_key:
                return list(row.get("paths") or [])
        return []

    def _bulk_targets(self) -> list:
        """The checked targets: the matching notes default to checked
        (the value's or the key's own paths, the engine's order)."""
        if not self.explore_targets_list.count():
            return self._bulk_target_paths()
        checked = []
        for r in range(self.explore_targets_list.count()):
            item = self.explore_targets_list.item(r)
            if item.checkState() == Qt.CheckState.Checked:
                checked.append(item.text())
        return checked

    def _fill_targets(self, paths):
        self.explore_targets_list.clear()
        for path in paths or []:
            item = QListWidgetItem(str(path))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self.explore_targets_list.addItem(item)

    def _run_plan(self):
        if self._vault is None:
            self._set_status(self._("explore_empty_vault"))
            return
        if self._selected_key is None:
            self._set_status(self._("explore_pick_key_first"))
            return
        ops = self._bulk_ops()
        if ops is None:
            self._set_status(self._("explore_pick_key_first"))
            return
        notes = self._bulk_target_paths()
        self._fill_targets(notes)
        self._start_worker("plan", self._vault, ops=ops, notes=notes)

    def _on_plan_ready(self, plan):
        self._last_plan = plan
        if plan.get("error") is not None:
            error = plan["error"]
            word = str(error.get("reason") or error.get("error") or "")
            self._set_status(self._("explore_filter_bad", reason=word))
            return
        self._fill_plan_table(plan)
        self.explore_plan_counts_label.setText(self._(
            "explore_plan_counts", changed=plan["changed"],
            unchanged=plan["unchanged"], rejected=plan["rejected"]))
        self.explore_apply_button.setEnabled(plan["changed"] > 0
                                             or plan["rejected"] > 0)

    def _fill_plan_table(self, plan):
        rows = (plan.get("plan") or {}).get("notes") or []
        self.explore_plan_table.setRowCount(0)
        self.explore_plan_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            state = self._("explore_plan_changed")
            before = "\n".join(c["before"] for c in row.get("changes") or [])
            after = "\n".join(c["after"] for c in row.get("changes") or [])
            if row.get("rejects"):
                reject = row["rejects"][0]
                word = str(reject.get("word") or "")
                reject_key = "explore_reject_" + word
                state = self._(reject_key) if self._has_key(reject_key) \
                    else word
                before = ""
                after = ""
            for c, text in enumerate((str(row.get("path")), before,
                                      after, state)):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags()
                              & ~Qt.ItemFlag.ItemIsEditable)
                self.explore_plan_table.setItem(r, c, item)

    def _run_apply(self):
        """The explicit apply after the plan: the confirmation names
        the counts; the engine's source gate stops the run when a
        note changed under the plan."""
        if self._last_plan is None or self._last_plan.get("error") is not None:
            self._set_status(self._("explore_bulk_no_plan"))
            return
        if self._vault is None or self._selected_key is None:
            self._set_status(self._("explore_pick_key_first"))
            return
        ops = self._bulk_ops()
        if ops is None:
            self._set_status(self._("explore_pick_key_first"))
            return
        plan = self._last_plan
        answer = QMessageBox.question(
            self, self._("explore_bulk_caption"),
            self._("explore_bulk_confirm", changed=plan["changed"],
                   unchanged=plan["unchanged"],
                   rejected=plan["rejected"]),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        undo_dir = properties_model.undo_log_dir(self._settings_dir())
        undo_dir.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime()) \
            + ("%06d" % (datetime.now().microsecond))
        log_name = properties_model.undo_log_name(stamp)
        log_path = undo_dir / log_name
        self._last_apply = None
        self._pending_log_name = log_name
        self._start_worker("apply", self._vault, ops=ops,
                           notes=self._bulk_targets(),
                           undo_log_path=str(log_path),
                           log_name=log_name)

    def _on_apply_ready(self, result):
        result = result.get("apply") or {}
        if result.get("command") != "props-apply":
            word = str(result.get("error") or "")
            self._set_status(self._("explore_bulk_blocked", reason=word))
            return
        if result.get("action") != "executed":
            blocked = result.get("blocked") or []
            word = str((blocked[0] or {}).get("word") or "") if blocked \
                else str(result.get("action") or "")
            reject_key = "explore_reject_" + word
            reason = self._(reject_key) if self._has_key(reject_key) else word
            self._set_status(self._("explore_bulk_blocked", reason=reason))
            self._record_run(result, applied=False)
            return
        log_name = self._pending_log_name or ""
        self._last_apply = {"log_name": log_name}
        self._record_run(result, applied=True, log_name=log_name)
        self._set_status(self._("explore_bulk_applied"))
        self.explore_undo_button.setEnabled(True)
        self._reload()

    def _record_run(self, result, applied, log_name=None):
        """One allowlisted history row: the action, the key names, the
        counts and the log's file name - never a property value."""
        if self._storage is None:
            return
        plan = self._last_plan or {}
        try:
            self._storage.record_property_run({
                "ts_utc": datetime.now(timezone.utc).isoformat(
                    timespec="seconds"),
                "vault": str(self._vault),
                "action": self.explore_bulk_action_combo.currentData(),
                "key": self._selected_key or "",
                "new_key": self.explore_bulk_new_key_edit.text().strip(),
                "changed": int((result.get("totals") or {})
                               .get("changed") or 0),
                "unchanged": int(plan.get("unchanged") or 0),
                "rejected": int((result.get("totals") or {})
                                .get("rejected") or 0),
                "undo_log": log_name or "",
                "undone": 0,
            })
        except Exception:
            pass
        self.history_changed.emit()

    def _run_undo(self):
        if not self._last_apply:
            self._set_status(self._("explore_undo_none"))
            return
        log_dir = properties_model.undo_log_dir(self._settings_dir())
        log_path = log_dir / self._last_apply["log_name"]
        self._start_worker("undo", self._vault,
                           log_path=str(log_path),
                           log_name=self._last_apply["log_name"])

    def _on_undo_ready(self, result):
        result = result.get("undo") or {}
        if result.get("action") != "undone":
            blocked = result.get("blocked") or []
            word = str((blocked[0] or {}).get("word") or "") if blocked \
                else str(result.get("action") or "")
            reject_key = "explore_reject_" + word
            reason = self._(reject_key) if self._has_key(reject_key) else word
            self._set_status(self._("explore_bulk_blocked", reason=reason))
            return
        if self._storage is not None and self._last_apply:
            try:
                self._storage.mark_property_run_undone(
                    self._last_apply["log_name"])
            except Exception:
                pass
        self._last_apply = None
        self.explore_undo_button.setEnabled(False)
        self._set_status(self._("explore_bulk_undone"))
        self.history_changed.emit()
        self._reload()

    # ------------------------------------------------------------------
    # the definition editor
    # ------------------------------------------------------------------

    def _open_definition_dialog(self):
        if self._vault is None:
            self._set_status(self._("explore_empty_vault"))
            return
        dialog = DefinitionDialog(self._vault, self._definition,
                                  self.lang, self._, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._reload()

    # ------------------------------------------------------------------
    # the vault + the workers
    # ------------------------------------------------------------------

    def choose_vault(self):
        start = str(self._vault) if self._vault else ""
        path = QFileDialog.getExistingDirectory(
            self, self._("explore_vault_label"), start)
        if path:
            self._set_vault(Path(path))

    def _reload(self):
        if self._vault is not None:
            self._set_vault(self._vault)

    def _set_vault(self, path):
        self._vault = path
        self._index = None
        self._inventory = None
        self._tags = None
        self._definition = None
        self._completion = {}
        self._selected_key = None
        self._selected_value = None
        self._selected_variant = None
        self._matched_paths = None
        self._last_plan = None
        self.explore_values_caption.setText("")
        self.explore_values_table.setRowCount(0)
        self.explore_keys_table.setRowCount(0)
        self.explore_tags_table.setRowCount(0)
        self.explore_matched_list.clear()
        self.explore_plan_table.setRowCount(0)
        self.explore_plan_counts_label.setText("")
        self.explore_targets_list.clear()
        self.explore_apply_button.setEnabled(False)
        # the undo rides the last apply (the reload keeps it undoable)
        self.explore_undo_button.setEnabled(self._last_apply is not None)
        self._fill_tree()
        self._set_status(self._("editor_preparing"))
        self._start_worker("observe", path)

    def _settings_dir(self):
        try:
            db_path = getattr(self._storage, "db_path", None)
        except Exception:
            db_path = None
        if db_path is not None:
            return Path(db_path).resolve().parent
        return Path.home() / ".sieve_tray"

    def _has_key(self, key):
        return tr(self.lang, key) != key

    def _set_status(self, text):
        self.explore_status_label.setText(text)
        self.explore_bulk_status.setText(text)

    def _start_worker(self, job, vault, job_key=None, **kwargs):
        try:
            running = self._thread is not None and self._thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            return
        self.explore_progress.setVisible(True)
        self.explore_progress.setRange(0, 0)
        self._thread = QThread(self)
        self._worker = ExploreWorker(job, vault, **kwargs)
        self._worker._job_key = job_key
        worker = self._worker
        worker.moveToThread(self._thread)
        self._thread.started.connect(worker.run)
        worker.finished.connect(self._on_worker_finished)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._thread.quit)
        worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_worker_failed(self, message):
        self.explore_progress.setVisible(False)
        self._set_status(message)

    def _on_worker_finished(self, payload):
        job, result = payload
        job_key = getattr(self._worker, "_job_key", None)
        self.explore_progress.setVisible(False)
        if job == "observe":
            self._inventory = result["inventory"]
            self._tags = result["tags"]
            self._definition = result["definition"][0]
            self._index = result["index"]
            self._completion = properties_model.completion_model(
                self._inventory, self._definition)
            self._matched_paths = None
            self._fill_tree()
            self._fill_keys_table()
            self._fill_tags_table()
            self._set_status("")
        elif job == "find":
            find = result["find"]
            if find is None:
                self._matched_paths = None
            elif find.get("error") is not None:
                self._set_status(self._(
                    "explore_filter_bad",
                    reason=str(find.get("reason") or find["error"])))
                return
            else:
                self._matched_paths = [row["path"]
                                       for row in find.get("notes") or []]
            self._fill_tree()
            self._set_status("")
            if job_key == "tag_notes":
                self.explore_tag_matched_caption.setText(
                    self._("explore_matched_caption"))
                self._fill_tag_matched_list(self._matched_paths or [])
        elif job == "plan":
            self._on_plan_ready(result["plan"])
        elif job == "apply":
            self._on_apply_ready(result)
        elif job == "undo":
            self._on_undo_ready(result)

    def shutdown_thread(self):
        try:
            running = self._thread is not None and self._thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._thread.quit()
            self._thread.wait(5000)


class EditorPage(QScrollArea):
    """The 2.9.0 editor page: a notes folder, the
    note tree on the left, the tabbed editors in the middle, the
    detail panel on the right and the status line at the bottom.

    The page never re-decides an engine verdict:
    the encoding, the newline, the BOM, the external-change verdict,
    the unencodable position, the write failure causes and the
    read-only reasons are all shown exactly as the sieve_notes return
    values name them.  A save happens on the user's explicit command
    only - the note itself has no autosave."""

    # 2.9.0: the standalone-window hooks - the 別窓で開く button only
    # emits, the container (the main window) decides what opens; the
    # folder switch tells the standalone window to sync its title.
    open_window_requested = Signal()
    vault_changed = Signal(str)
    # 2.14.0: the この vault の添付を見る button only emits with the
    # current folder - the container (the main window) moves the page
    # and fills the input; the observation runs on its own click there.
    show_attachments_requested = Signal(str)
    # 2.30.0: the code-block action only emits with the block at the
    # caret - the container moves the scratch run page and fills the
    # code pane; the note itself never changes.  The enabled state
    # follows the caret (the block reader is the scratch module's own
    # pure function).
    open_code_in_scratch = Signal(str, str)
    # 2.40.0: the property panel's lanes report back on the page's own
    # slots (the worker never touches a widget)
    props_completion_ready = Signal(object)
    props_findings_ready = Signal(object)

    def __init__(self, lang, storage, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        # 2.41.0: the screen's own language word (the preview's engine
        # words and the note rows ride it)
        self._lang = lang
        self._vault = None
        self._index = None
        self._thread = None
        self._worker = None
        # 2.9.0: the standalone-window wiring - set by the container
        # (the main window or the standalone window itself).  With no
        # registry the page behaves exactly as before.
        self.window_owner = None
        self.note_registry = None
        self.focus_request = None
        self._recovery_enabled = True
        self._recovery_disabled_shown = False
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._on_status_timeout)
        self._last_text_ms = 0
        # 2.10.0: the preview's debounced refresh (the pure judgment
        # rides the same shape the status line uses) and its worker
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._on_preview_timeout)
        self._preview_last_ms = 0
        self._preview_mode = "off"
        # 2.17.0: the preview's math rendering (the check, default on;
        # the value rides the settings in _load_settings)
        self._preview_math = True
        # 2.24.0: the editor basics (the defaults keep the previous
        # behavior; _load_settings reads the stored choices)
        self._current_line_on = True
        self._invisible_marks_on = False
        self._list_continue_on = True
        self._auto_bracket_on = False
        self._scheme = "light"
        self._preview_thread = None
        self._preview_worker = None
        self._heading_cache = {}
        self._completion = _LinkCompletion(self)
        # 2.26.0: the word completion (the Ctrl/Cmd+Space action's own
        # controller; the list never opens on its own) and the user's
        # own snippets (empty until _load_settings reads the store)
        self._word_completion = _WordCompletion(self)
        self._user_snippets = []
        self._recovery_timer = QTimer(self)
        self._recovery_timer.timeout.connect(self._on_recovery_tick)
        self._recovery_timer.start(1000)
        self._settings_dir = self._settings_store_dir()
        # 2.40.0: the property panel's own worker pair (the vault
        # inventory + the definition feed the completion and the
        # findings; the lane dies with the page's close)
        self._props_thread = None
        self._props_worker = None
        self._props_completion = {}
        # 2.41.0 (run 51352633350): one property lane carries both jobs
        # (the completion and the findings) - the second lane's thread
        # rode beside the index lane and the three-thread page died on
        # the ubuntu runner (the merged lane's comment lives on the
        # PropsPanelWorker class)
        self._props_pending_job = None
        # 2.40.0: the panel's lanes stop with the page's close - the
        # timers never start a worker past the shutdown
        self._props_active = True
        self._props_timer = QTimer(self)
        self._props_timer.setSingleShot(True)
        self._props_timer.timeout.connect(self._refresh_props_pane)
        # v2.15.0: the browser check folder of the last session goes at
        # startup - the sweep rides the tray's own store, outside every
        # vault, and the tray starts with the folder empty
        export_html_model.clear_browser_checks(self._settings_dir)
        # v2.16.0: the slides browser check folder rides the same sweep
        slides_model.clear_browser_checks(self._settings_dir)

        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        outer = QWidget(self)
        page_layout = QVBoxLayout(outer)

        # -- the in-page menu bar: the window's own
        # menu bar stays untouched; the shortcuts ride the OS standard
        # key sequences and are active while this page is on screen
        # only (WidgetWithChildren).
        menu_bar = QMenuBar(outer)
        menu_bar.setNativeMenuBar(False)
        self._build_menus(menu_bar)
        page_layout.addWidget(menu_bar)

        # -- the 別窓で開く row (2.9.0): the same page in its own
        # top-level window; the button only emits, the container opens.
        window_row = QHBoxLayout()
        window_row.addStretch(1)
        self.open_window_button = QPushButton(
            self._("editor_open_window_button"))
        self.open_window_button.clicked.connect(
            self.open_window_requested.emit)
        window_row.addWidget(self.open_window_button)
        # 2.10.0: the back-to-preview button of the switch mode - the
        # pane itself carries the way back to the editor
        self.preview_show_button = QPushButton(self._("editor_preview_show"))
        icons.attach(self.preview_show_button, "preview")
        self.preview_show_button.clicked.connect(self._show_preview_pane)
        self.preview_show_button.setVisible(False)
        window_row.addWidget(self.preview_show_button)
        page_layout.addLayout(window_row)

        # -- the read-only band (one line, the reason's display name)
        self.read_only_band = QLabel("")
        self.read_only_band.setObjectName("editor_read_only_band")
        self.read_only_band.setStyleSheet(
            "QLabel#editor_read_only_band { background: #fdf3d7;"
            " color: #7a5c00; padding: 4px 8px; }")
        self.read_only_band.setWordWrap(False)
        self.read_only_band.setVisible(False)
        page_layout.addWidget(self.read_only_band)

        # -- the body: left tree, center tabs, right side panel
        self.body_split = QSplitter(Qt.Orientation.Horizontal, outer)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(self._("editor_search_placeholder"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(lambda _t: self._fill_tree())
        left_layout.addWidget(self.search_edit)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemDoubleClicked.connect(self._on_tree_open)
        left_layout.addWidget(self.tree, stretch=1)
        # 2.9.0: the ファイルを開く button - the same name as the menu
        # action, one .md file at a time.
        self.open_file_button = QPushButton(self._("editor_menu_open_file"))
        self.open_file_button.clicked.connect(self.open_note_file)
        left_layout.addWidget(self.open_file_button)
        self.new_note_button = QPushButton(self._("editor_new_note_button"))
        self.new_note_button.clicked.connect(self.new_note)
        left_layout.addWidget(self.new_note_button)
        # 2.12.0: the rename and the export open their own panels on
        # the click; both act on the open note only
        self.rename_button = QPushButton(self._("editor_rename_button"))
        self.rename_button.setToolTip(self._("editor_rename_tooltip"))
        self.rename_button.clicked.connect(self._toggle_rename_panel)
        self.rename_button.setEnabled(False)
        left_layout.addWidget(self.rename_button)
        self.html_button = QPushButton(self._("editor_html_button"))
        self.html_button.setToolTip(self._("editor_html_tooltip"))
        self.html_button.clicked.connect(self._toggle_export_panel)
        self.html_button.setEnabled(False)
        left_layout.addWidget(self.html_button)
        # 2.13.0: the conversion opens its own panel on the click; it
        # acts on the open note only
        self.convert_button = QPushButton(self._("editor_convert_button"))
        self.convert_button.setToolTip(self._("editor_convert_tooltip"))
        self.convert_button.clicked.connect(self._toggle_convert_panel)
        self.convert_button.setEnabled(False)
        left_layout.addWidget(self.convert_button)
        # 2.14.0: the この vault の添付を見る button - it only emits the
        # current folder; the container moves the attachments page and
        # fills its input, and the observation runs on its own click
        # there.  A folder on the page makes it available.
        self.attachments_button = QPushButton(
            self._("editor_attachments_button"))
        self.attachments_button.setToolTip(
            self._("editor_attachments_tooltip"))
        self.attachments_button.setEnabled(False)
        self.attachments_button.clicked.connect(self._emit_attachments)
        left_layout.addWidget(self.attachments_button)
        self.body_split.addWidget(left)

        # -- the first-run pane: two choices, no internal words
        self.first_run_pane = QWidget()
        first_layout = QVBoxLayout(self.first_run_pane)
        hint = QLabel(self._("editor_first_hint"))
        hint.setWordWrap(True)
        first_layout.addStretch(1)
        first_layout.addWidget(hint)
        self.first_vault_button = QPushButton(
            self._("editor_first_vault_button"))
        self.first_vault_button.clicked.connect(self.choose_vault)
        first_layout.addWidget(self.first_vault_button)
        self.first_sample_button = QPushButton(
            self._("editor_first_sample_button"))
        self.first_sample_button.clicked.connect(self.open_sample)
        first_layout.addWidget(self.first_sample_button)
        first_layout.addStretch(1)

        # -- the tabs (the modified tab carries the
        # ● marker; the same note never opens twice)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self._on_close_tab)
        self.tabs.currentChanged.connect(lambda _i: self._on_tab_changed())
        # 2.12.0: the rename and the export panels ride above the tabs
        # in one pane - both show on their button only, both act on the
        # note the current tab holds
        self.editor_pane = QWidget()
        editor_pane_layout = QVBoxLayout(self.editor_pane)
        editor_pane_layout.setContentsMargins(0, 0, 0, 0)
        editor_pane_layout.addWidget(self._build_rename_panel())
        editor_pane_layout.addWidget(self._build_export_panel())
        editor_pane_layout.addWidget(self._build_convert_panel())
        editor_pane_layout.addWidget(self.tabs, stretch=1)
        self.editor_stack = QStackedWidget()
        self.editor_stack.addWidget(self.first_run_pane)
        self.editor_stack.addWidget(self.editor_pane)
        self.body_split.addWidget(self.editor_stack)
        self.editor_stack.setCurrentWidget(self.first_run_pane)

        # -- the preview pane (2.10.0): the read-only rendering of the
        # current buffer; hidden until a preview mode asks for it (off
        # keeps the body exactly as it was)
        self.preview_pane = _PreviewPane(self._)
        self.preview_pane.link_activated.connect(self._on_preview_link)
        # 2.41.0: the note rows' own lists and the save ride the pane's
        # signal (the dialog reads the pane's records, the jump rides
        # the editor's own reveal)
        self.preview_pane.list_requested.connect(
            self._on_preview_list_requested)
        self.preview_pane.refresh_requested.connect(
            self._on_preview_manual_refresh)
        self.preview_pane.back_requested.connect(self._show_editor_pane)
        self.preview_pane.setVisible(False)
        self.body_split.addWidget(self.preview_pane)

        # -- the split pane (2.25.0): one open tab's document beside
        # the editor - the same note shares the very QTextDocument, so
        # both panes show and take the same words while the scroll and
        # the caret stay separate.  The pane carries the tab combo and
        # the scroll-sync check; the split itself is never saved.
        self.split_pane = QWidget()
        split_layout = QVBoxLayout(self.split_pane)
        split_layout.setContentsMargins(0, 0, 0, 0)
        split_row = QHBoxLayout()
        self.split_combo = QComboBox()
        self.split_combo.currentIndexChanged.connect(
            self._on_split_combo_changed)
        split_row.addWidget(self.split_combo, stretch=1)
        self.split_sync_cb = QCheckBox(self._("editor_split_sync"))
        split_row.addWidget(self.split_sync_cb)
        split_layout.addLayout(split_row)
        self.split_editor = _SplitEditor()
        self.split_editor.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.split_editor.setReadOnly(True)
        split_layout.addWidget(self.split_editor, stretch=1)
        self.split_pane.setVisible(False)
        self.body_split.insertWidget(2, self.split_pane)
        self._split_scroll_lock = False
        self.split_editor.verticalScrollBar().valueChanged.connect(
            self._on_split_scroll_moved)

        # -- the right side panel: the headings, the
        # outgoing links of the buffer, the backlinks count; shown and
        # hidden from the view menu.
        self.side_panel = QWidget()
        side_layout = QVBoxLayout(self.side_panel)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_top = QHBoxLayout()
        side_title = QLabel(self._("editor_side_panel_title"))
        side_top.addWidget(side_title)
        self.highlight_notice = QLabel("")
        self.highlight_notice.setStyleSheet("color: #7a5c00;")
        side_top.addWidget(self.highlight_notice, stretch=1)
        self.refresh_button = QPushButton(self._("editor_refresh_button"))
        self.refresh_button.clicked.connect(self.rebuild_index)
        side_top.addWidget(self.refresh_button)
        side_layout.addLayout(side_top)
        # 2.25.0: the outline rides the same panel, ahead of the flat
        # headings list - the headings' nested tree, a click moves the
        # caret, the section under the caret carries the highlight
        side_layout.addWidget(QLabel(self._("editor_outline_title")))
        self.outline_tree = QTreeWidget()
        self.outline_tree.setHeaderHidden(True)
        self.outline_tree.itemClicked.connect(self._on_outline_clicked)
        side_layout.addWidget(self.outline_tree, stretch=2)
        side_layout.addWidget(QLabel(self._("editor_headings_title")))
        self.headings_list = QListWidget()
        self.headings_list.itemDoubleClicked.connect(
            self._on_heading_clicked)
        side_layout.addWidget(self.headings_list, stretch=1)
        side_layout.addWidget(QLabel(self._("editor_outlinks_title")))
        self.outlinks_list = QListWidget()
        self.outlinks_list.itemDoubleClicked.connect(
            self._on_outlink_clicked)
        side_layout.addWidget(self.outlinks_list, stretch=1)
        side_layout.addWidget(QLabel(self._("editor_backlinks_title")))
        self.backlinks_label = QLabel("")
        side_layout.addWidget(self.backlinks_label)
        self.body_split.addWidget(self.side_panel)

        # -- 2.40.0: the property panel - the note's leading properties
        # as typed inputs, one row per key; hidden until the 表示 menu
        # asks for it (the same pane pattern the side panel rides)
        self.props_pane = _PropsPane(self.lang, self._)
        self.props_pane.op_requested.connect(self._apply_property_op)
        self.props_pane.diff_requested.connect(self._show_props_diff)
        self.props_pane.setVisible(False)
        self.body_split.addWidget(self.props_pane)

        self.body_split.setStretchFactor(0, 1)
        self.body_split.setStretchFactor(1, 3)
        # 2.25.0: the split pane joins between the editor and the
        # preview (hidden until the 表示 menu asks for it)
        self.body_split.setStretchFactor(2, 2)
        self.body_split.setStretchFactor(3, 1)
        self.body_split.setStretchFactor(4, 1)
        # 2.40.0: the property panel joins as the last pane
        self.body_split.setStretchFactor(5, 1)
        page_layout.addWidget(self.body_split, stretch=1)

        # -- the in-page find bar (below the body, above the status)
        self._build_find_bar(page_layout)

        # -- the status line: the engine's own
        # numbers, the selection ahead of the whole buffer, then the
        # encoding and the newline as the open_note values name them -
        # and, since 2.24.0, each of the two words is a click that
        # opens its choice menu (a choice waits for the next save;
        # picking alone never writes a byte).
        self.status_label = QLabel("")
        self.status_label.setToolTip(self._("editor_token_tooltip"))
        flat_button_style = (
            "QPushButton { border: none; background: transparent; }")
        self.enc_button = QPushButton("")
        self.enc_button.setFlat(True)
        self.enc_button.setStyleSheet(flat_button_style)
        self.enc_button.clicked.connect(self._show_encoding_menu)
        self.newline_button = QPushButton("")
        self.newline_button.setFlat(True)
        self.newline_button.setStyleSheet(flat_button_style)
        self.newline_button.clicked.connect(self._show_newline_menu)
        status_row = QHBoxLayout()
        status_row.addWidget(self.status_label, stretch=1)
        status_row.addWidget(self.enc_button)
        status_row.addWidget(self.newline_button)
        page_layout.addLayout(status_row)

        self.setWidget(outer)
        self._load_settings()
        vault = self.storage.get_setting("editor_vault") \
            if self.storage is not None else None
        if vault:
            self._set_vault(Path(vault), from_settings=True)

    # ------------------------------------------------------------------
    # the settings keys (the editor_vault, the font,
    # the wrap, the side panel; the tabs are never restored)
    # ------------------------------------------------------------------

    def _settings_store_dir(self):
        try:
            db_path = getattr(self.storage, "db_path", None)
        except Exception:
            db_path = None
        if db_path is not None:
            return Path(db_path).resolve().parent
        return Path.home() / ".sieve_tray"

    def _load_settings(self):
        family = self.storage.get_setting("editor_font_family") \
            if self.storage is not None else None
        size = self.storage.get_setting("editor_font_size") \
            if self.storage is not None else None
        wrap = self.storage.get_setting("editor_wrap") \
            if self.storage is not None else None
        side = self.storage.get_setting("editor_side_panel") \
            if self.storage is not None else None
        self._font_family = family or None
        try:
            self._font_size = int(size) if size else None
        except (TypeError, ValueError):
            self._font_size = None
        self._wrap_on = wrap != "0" if wrap else True
        self._side_panel_on = side != "0" if side else True
        # 2.40.0: the property panel's stored choice (missing reads as
        # off - the panel never opens on its own)
        props = self.storage.get_setting("editor_props_pane") \
            if self.storage is not None else None
        self._props_pane_on = props == "1"
        self._line_numbers_on = False
        # 2.10.0: the preview mode rides the settings (off / side / tab;
        # anything else reads as off)
        mode = self.storage.get_setting("editor_preview_mode") \
            if self.storage is not None else None
        self._preview_mode = mode if mode in ("off", "side", "tab") \
            else "off"
        # 2.17.0: the math rendering choice (missing reads as on; the
        # only off value is the stored "0")
        render = self.storage.get_setting("editor_preview_render_math") \
            if self.storage is not None else None
        self._preview_math = render != "0"
        # 2.24.0: the editor basics ride the same store.  Missing reads
        # as the previous behavior: the caret band on, the symbols off,
        # the list continuation on, the auto-close off.
        cur = self.storage.get_setting("editor_current_line") \
            if self.storage is not None else None
        self._current_line_on = cur != "0" if cur else True
        inv = self.storage.get_setting("editor_invisible_marks") \
            if self.storage is not None else None
        self._invisible_marks_on = inv == "1"
        cont = self.storage.get_setting("editor_list_continue") \
            if self.storage is not None else None
        self._list_continue_on = cont != "0" if cont else True
        auto = self.storage.get_setting("editor_auto_bracket") \
            if self.storage is not None else None
        self._auto_bracket_on = auto == "1"
        # 2.26.0: the user's own snippets ride the same store (name and
        # body pairs; a missing or unreadable entry keeps the
        # built-ins only - the page never rebuilds a broken row)
        self._user_snippets = self._load_user_snippets()
        # 2.24.0: the scheme the editor draws with (the appearance
        # choice; システムに合わせる rides the host's own scheme)
        appearance = self.storage.get_setting("appearance") \
            if self.storage is not None else None
        self._scheme = editor.effective_scheme(
            appearance, self._system_scheme())
        self.side_panel.setVisible(self._side_panel_on)
        if self._act_wrap is not None:
            self._act_wrap.setChecked(self._wrap_on)
        if self._act_side is not None:
            self._act_side.setChecked(self._side_panel_on)
        # 2.40.0: the property panel follows the stored choice
        self.props_pane.setVisible(self._props_pane_on)
        if self._act_props is not None:
            self._act_props.setChecked(self._props_pane_on)
        if self._props_pane_on:
            self._start_props_completion_worker()
            self._refresh_props_pane()
        if self._act_numbers is not None:
            self._act_numbers.setChecked(self._line_numbers_on)
        if self._act_preview_math is not None:
            self._act_preview_math.setChecked(self._preview_math)
        if self._act_current_line is not None:
            self._act_current_line.setChecked(self._current_line_on)
        if self._act_invisible is not None:
            self._act_invisible.setChecked(self._invisible_marks_on)
        if self._act_list_continue is not None:
            self._act_list_continue.setChecked(self._list_continue_on)
        if self._act_auto_bracket is not None:
            self._act_auto_bracket.setChecked(self._auto_bracket_on)
        self._sync_preview_mode_actions()
        self._apply_preview_mode()
        self._apply_editor_basics()

    def _system_scheme(self):
        """The host's own scheme word (light unless the platform says
        dark - the read never raises)."""
        try:
            scheme = QGuiApplication.styleHints().colorScheme()
        except Exception:
            return "light"
        return "dark" if scheme == Qt.ColorScheme.Dark else "light"

    def refresh_appearance(self):
        """The 2.24.0 colors follow the settings dialog's choice: the
        scheme resolves once and every open editor repaints.  The
        visible preview re-renders with the scheme, so the diagrams
        draw again in the sheet's own text color."""
        appearance = self.storage.get_setting("appearance") \
            if self.storage is not None else None
        self._scheme = editor.effective_scheme(
            appearance, self._system_scheme())
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.set_editor_scheme(self._scheme)
        # 2.41.0: the figures recolor with the scheme - the same lane
        # the 数式を描画する check rides (a visible preview only)
        widget = self._current_editor()
        if self._preview_mode != "off" and widget is not None \
                and self._index is not None:
            self._run_preview_update(widget)

    def _apply_editor_basics(self):
        """The 2.24.0 per-editor basics ride the page's stored choices:
        the caret band, the symbols, the two typing aids and the
        scheme's colors (a newly opened note gets the same shape)."""
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.current_line_on = self._current_line_on
                widget.list_continue_on = self._list_continue_on
                widget.auto_bracket_on = self._auto_bracket_on
                widget.apply_invisible_marks(self._invisible_marks_on)
                widget.set_editor_scheme(self._scheme)

    # ------------------------------------------------------------------
    # the in-page menus and the OS-standard shortcuts
    # ------------------------------------------------------------------

    def _build_menus(self, menu_bar):
        def add_action(menu, key, shortcut=None, checkable=False,
                       handler=None):
            act = QAction(self._(key), self)
            if shortcut is not None:
                act.setShortcut(shortcut)
            act.setShortcutContext(
                Qt.ShortcutContext.WidgetWithChildrenShortcut)
            if checkable:
                act.setCheckable(True)
            if handler is not None:
                act.triggered.connect(handler)
            menu.addAction(act)
            return act

        file_menu = menu_bar.addMenu(self._("editor_menu_file"))
        self._act_new = add_action(file_menu, "editor_menu_new_note",
                                   QKeySequence.New, handler=self.new_note)
        # 2.9.0: ファイルを開く - the OS standard open shortcut, one
        # .md file at a time (the same flow the button runs).
        self._act_open_file = add_action(
            file_menu, "editor_menu_open_file", QKeySequence.Open,
            handler=self.open_note_file)
        self._act_open_folder = add_action(
            file_menu, "editor_menu_open_folder",
            handler=self.choose_vault)
        self._act_save = add_action(file_menu, "editor_menu_save",
                                    QKeySequence.Save, handler=self.save_current)
        self._act_save_as = add_action(file_menu, "editor_menu_save_as",
                                       QKeySequence.SaveAs,
                                       handler=self.save_as_current)
        self._act_close_tab = add_action(file_menu, "editor_menu_close_tab",
                                         QKeySequence.Close,
                                         handler=self._close_current_tab)

        edit_menu = menu_bar.addMenu(self._("editor_menu_edit"))
        self._act_undo = add_action(edit_menu, "editor_menu_undo",
                                    QKeySequence.Undo, handler=self.undo_current)
        self._act_redo = add_action(edit_menu, "editor_menu_redo",
                                    QKeySequence.Redo, handler=self.redo_current)
        self._act_find = add_action(edit_menu, "editor_menu_find",
                                    QKeySequence.Find,
                                    handler=self.show_find_bar)
        self._act_replace = add_action(edit_menu, "editor_menu_replace",
                                       QKeySequence.Replace,
                                       handler=self.show_find_bar)
        # 2.24.0: the matching-bracket jump (the key pair no Qt standard
        # claims and no other action in this page holds)
        self._act_bracket_jump = add_action(
            edit_menu, "editor_menu_bracket_jump", QKeySequence("Ctrl+M"),
            handler=self._jump_matching_bracket)
        edit_menu.addSeparator()
        # 2.25.0: the line operations (the keys no Qt standard claims
        # and no other action in this page holds - the measured lanes)
        self._act_line_duplicate = add_action(
            edit_menu, "editor_menu_duplicate_line",
            QKeySequence("Ctrl+Shift+D"), handler=self._duplicate_line)
        self._act_line_up = add_action(
            edit_menu, "editor_menu_move_line_up", QKeySequence("Alt+Up"),
            handler=self._move_line_up)
        self._act_line_down = add_action(
            edit_menu, "editor_menu_move_line_down",
            QKeySequence("Alt+Down"), handler=self._move_line_down)
        self._act_line_delete = add_action(
            edit_menu, "editor_menu_delete_line",
            QKeySequence("Ctrl+Shift+K"), handler=self._delete_line)
        edit_menu.addSeparator()
        # 2.26.0: the bookmarks (the marks live in the tab's own
        # state; the keys no Qt standard claims and no other action
        # in this page holds)
        self._act_bookmark_toggle = add_action(
            edit_menu, "editor_menu_bookmark_toggle",
            QKeySequence("Ctrl+F2"), handler=self._toggle_bookmark_current)
        self._act_bookmark_next = add_action(
            edit_menu, "editor_menu_bookmark_next", QKeySequence("F2"),
            handler=self._goto_next_bookmark)
        self._act_bookmark_prev = add_action(
            edit_menu, "editor_menu_bookmark_prev",
            QKeySequence("Shift+F2"), handler=self._goto_prev_bookmark)
        # 2.26.0: the snippets and the word completion (the same
        # measured keys)
        self._act_snippets = add_action(
            edit_menu, "editor_menu_snippets",
            QKeySequence("Ctrl+Shift+I"), handler=self._show_snippet_dialog)
        self._act_word_complete = add_action(
            edit_menu, "editor_menu_word_complete",
            QKeySequence("Ctrl+Space"),
            handler=self._trigger_word_completion)
        edit_menu.addSeparator()
        # 2.30.0: the code block at the caret opens the scratch run
        # page (the key no Qt standard claims and no other action in
        # this page holds - the measured lanes are Ctrl+M,
        # Ctrl+Shift+D, Alt+Up/Down, Ctrl+Shift+K, the F2 trio,
        # Ctrl+Shift+I and Ctrl+Space, plus the Ctrl/Cmd+digits of the
        # sidebar and the OS standards above)
        self._act_code_scratch = add_action(
            edit_menu, "editor_menu_code_scratch",
            QKeySequence("Ctrl+Shift+X"), handler=self._open_code_block_in_scratch)
        self._act_code_scratch.setEnabled(False)
        edit_menu.addSeparator()
        # 2.24.0: the two typing aids (the checks ride the settings; the
        # list continuation stays on, the auto-close stays off)
        self._act_list_continue = add_action(
            edit_menu, "editor_menu_list_continue", checkable=True,
            handler=self._toggle_list_continue)
        self._act_auto_bracket = add_action(
            edit_menu, "editor_menu_auto_bracket", checkable=True,
            handler=self._toggle_auto_bracket)

        # 2.41.0: the 挿入 menu - the diagram fence at the caret (one
        # undo step, the node labels in the screen's own language)
        insert_menu = menu_bar.addMenu(self._("editor_menu_insert"))
        self._act_insert_diagram = add_action(
            insert_menu, "editor_menu_insert_diagram",
            handler=self._insert_diagram_block)
        # 2.42.0: the state, the chart, the gantt and the ER fence join
        # the menu (the same one-undo insert, the screen's own language)
        self._act_insert_state = add_action(
            insert_menu, "editor_menu_insert_state",
            handler=self._insert_state_block)
        self._act_insert_chart = add_action(
            insert_menu, "editor_menu_insert_chart",
            handler=self._insert_chart_block)
        self._act_insert_gantt = add_action(
            insert_menu, "editor_menu_insert_gantt",
            handler=self._insert_gantt_block)
        self._act_insert_er = add_action(
            insert_menu, "editor_menu_insert_er",
            handler=self._insert_er_block)

        view_menu = menu_bar.addMenu(self._("editor_menu_view"))
        self._act_side = add_action(view_menu, "editor_menu_side_panel",
                                    checkable=True,
                                    handler=self._toggle_side_panel)
        self._act_side.setChecked(self._side_panel_on
                                  if hasattr(self, "_side_panel_on")
                                  else True)
        # 2.40.0: the property panel rides the same menu (one check,
        # the choice persists like the side panel's)
        self._act_props = add_action(view_menu, "props_menu_action",
                                     checkable=True,
                                     handler=self._toggle_props_pane)
        self._act_props.setChecked(False)
        self._act_props.setToolTip(self._("props_menu_action_tooltip"))
        self._act_wrap = add_action(view_menu, "editor_menu_wrap",
                                    checkable=True, handler=self._toggle_wrap)
        self._act_wrap.setChecked(True)
        self._act_font_bigger = add_action(
            view_menu, "editor_menu_font_bigger",
            handler=lambda: self._font_step(1))
        self._act_font_smaller = add_action(
            view_menu, "editor_menu_font_smaller",
            handler=lambda: self._font_step(-1))
        self._act_font_reset = add_action(
            view_menu, "editor_menu_font_reset",
            handler=lambda: self._font_step(0))
        self._act_numbers = add_action(view_menu, "editor_menu_line_numbers",
                                       checkable=True,
                                       handler=self._toggle_line_numbers)
        self._act_numbers.setChecked(False)
        # 2.24.0: the caret band and the space / newline symbols (the
        # checks ride the settings)
        self._act_current_line = add_action(
            view_menu, "editor_menu_current_line", checkable=True,
            handler=self._toggle_current_line)
        self._act_invisible = add_action(
            view_menu, "editor_menu_invisible_chars", checkable=True,
            handler=self._toggle_invisible_marks)
        # 2.25.0: the heading folds and the split (the fold pair acts
        # on the open tab; the split pair shows or removes the second
        # pane - the choices are never saved)
        view_menu.addSeparator()
        self._act_fold_all = add_action(view_menu, "editor_menu_fold_all",
                                        handler=self._fold_all)
        self._act_expand_all = add_action(
            view_menu, "editor_menu_expand_all", handler=self._expand_all)
        view_menu.addSeparator()
        self._act_split = add_action(view_menu, "editor_menu_split",
                                     handler=self._split_view)
        self._act_unsplit = add_action(view_menu, "editor_menu_unsplit",
                                       handler=self._unsplit_view)
        # 2.10.0: the preview modes (the radio group; the zero-argument
        # handlers receive nothing from the triggered signal)
        preview_menu = view_menu.addMenu(self._("editor_preview_menu"))
        preview_group = QActionGroup(self)
        preview_group.setExclusive(True)
        self._act_preview_off = add_action(
            preview_menu, "editor_preview_off", checkable=True,
            handler=self._preview_mode_off)
        self._act_preview_side = add_action(
            preview_menu, "editor_preview_side", checkable=True,
            handler=self._preview_mode_side)
        self._act_preview_tab = add_action(
            preview_menu, "editor_preview_tab", checkable=True,
            handler=self._preview_mode_tab)
        for act in (self._act_preview_off, self._act_preview_side,
                    self._act_preview_tab):
            preview_group.addAction(act)
        self._act_preview_off.setChecked(True)
        # 2.17.0: the math rendering check rides the same menu, one
        # check (default on) beside the mode radio group
        preview_menu.addSeparator()
        self._act_preview_math = add_action(
            preview_menu, "editor_preview_render_math", checkable=True,
            handler=self._preview_render_math)
        self._act_preview_math.setChecked(self._preview_math)

    # ------------------------------------------------------------------
    # the vault (choose / sample / worker index)
    # ------------------------------------------------------------------

    def choose_vault(self):
        start = str(self._vault) if self._vault else ""
        path = QFileDialog.getExistingDirectory(
            self, self._("editor_vault_dialog_title"), start)
        if path:
            self._set_vault(Path(path))

    def open_sample(self):
        """Copy the bundled sample into a writable place under the
        settings store (never editing the bundled files), then open the
        copy.  The seed copy rides the engine's own
        file writer - the tray never writes a file directly."""
        src = resource_path("samples/notes_sample")
        if not src.exists():
            self._set_status(self._("editor_sample_missing"))
            return
        target = self._settings_dir / "notes_sample"
        if not target.exists():
            files = {}
            for p in sorted(src.rglob("*")):
                if p.is_file():
                    rel = p.relative_to(src).as_posix()
                    files[rel] = p.read_text(encoding="utf-8")
            sieve_notes.write_vault_files(target, files)
        self._set_vault(target)

    # ------------------------------------------------------------------
    # 2.9.0: the ファイルを開く lane - one .md file.  Inside the
    # current notes folder it opens as a tab; outside, its parent
    # folder becomes the notes folder first (the same switch confirm).
    # ------------------------------------------------------------------

    def open_note_file(self, path=None):
        """Open one note file (the menu action and the button; the
        tests pass the path directly, the dialogs are never exec'd
        inside a tested flow)."""
        if isinstance(path, bool):
            # the clicked / triggered signal hands over its checked
            # flag, not a path; only a real path skips the dialog
            # (2.9.1: the flag used to reach the dialog guard and the
            # lane died on Path(False) before anything could show)
            path = None
        if path is None:
            path, _ = QFileDialog.getOpenFileName(
                self, self._("editor_menu_open_file"), "",
                self._("editor_open_file_filter"))
            if not path:
                return
        path = Path(path)
        if not path.is_file():
            self._set_status(self._("editor_open_file_missing"))
            return
        rel = self._relpath_in_vault(path)
        if rel is not None:
            # inside the current folder: the note opens as a tab and
            # nothing else changes
            self.open_note_relpath(rel)
            return
        parent = path.parent
        if not self._ask_folder_entries(parent):
            return  # 続けない場合は何も変えない
        self._set_vault(parent)
        self.open_note_relpath(path.name)

    def _relpath_in_vault(self, path):
        """The vault-relative posix path of ``path``, or None when the
        file sits outside the current notes folder."""
        if self._vault is None:
            return None
        try:
            return path.resolve().relative_to(
                Path(self._vault).resolve()).as_posix()
        except ValueError:
            return None

    def _ask_folder_entries(self, folder):
        """The one-time ask before a big folder loads.  The pure
        counter makes the call; the dialog only asks.  (The tests
        replace this one method.)"""
        _counted, exceeded = editor.count_entries_capped(folder)
        if not exceeded:
            return True
        return self._ask_continue(self._("folder_entries_title"),
                                  self._("folder_entries_confirm"))

    def _ask_continue(self, title, text):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Ok
                               | QMessageBox.StandardButton.Cancel)
        box.exec()
        return box.result() == QMessageBox.StandardButton.Ok

    def focus_note_key(self, key):
        """Select the already-open tab of one note (the registry's
        held verdict lands here); False when this window does not
        hold it."""
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor) \
                    and getattr(widget, "note_key", None) == key:
                self.tabs.setCurrentIndex(i)
                return True
        return False

    def _set_vault(self, path, from_settings=False):
        if not path.is_dir():
            self._set_status(self._("editor_vault_missing"))
            if not from_settings:
                self.storage.set_setting("editor_vault", "") \
                    if self.storage is not None else None
            return
        # 2.9.0: the folder switch asks the same save / discard /
        # cancel question per unsaved tab that closing a tab asks, and
        # a cancel keeps the old folder.  The open tabs belong to the
        # old folder - a kept tab would save into the new folder under
        # the same name - so the switch closes every one of them.
        if self._vault is not None and not self._close_tabs_for_switch():
            return
        self._vault = path
        if self.storage is not None:
            self.storage.set_setting("editor_vault", str(path))
        self._recovery_dir = editor.recovery_dir_for(self._settings_dir)
        self._check_recovery_dir()
        self._start_index_worker(EditorIndexWorker(path, "build"))
        # 2.40.0: the property panel's completion follows the folder
        # (the cached model drops, the worker refills it)
        self._props_completion = {}
        self._start_props_completion_worker()
        self._check_recovery_on_open()
        self.vault_changed.emit(str(path))
        self.attachments_button.setEnabled(True)

    def _emit_attachments(self):
        """The この vault の添付を見る click (2.14.0): the button only
        emits the current folder - the container decides the move and
        the fill (the 別窓で開く hook's own shape)."""
        if self._vault is not None:
            self.show_attachments_requested.emit(str(self._vault))

    def _close_tabs_for_switch(self):
        """Close the open note tabs before the folder switches (the
        per-tab confirm of the tab close; the recovery drafts stay).
        False when a confirm was cancelled or a save was aborted - the
        old folder stays."""
        while self.tabs.count():
            before = self.tabs.count()
            self._on_close_tab(self.tabs.count() - 1)
            if self.tabs.count() == before:
                return False
        return True

    def _check_recovery_dir(self):
        """The recovery place must stay outside the vault
        ): recovery_inside_vault is the engine's word - the tray
        then turns recovery off and says so in one line."""
        if self._vault is None:
            self._recovery_enabled = True
            return
        probe = editor.write_recovery(
            self._recovery_dir, self._vault, "__probe__.md", "",
            base_sha256=None)
        if probe.get("error") == "recovery_inside_vault":
            self._recovery_enabled = False
            if not self._recovery_disabled_shown:
                self._set_status(self._("editor_recovery_disabled"))
                self._recovery_disabled_shown = True
            return
        self._recovery_enabled = True
        # drop the probe draft at once (it was a real write)
        if probe.get("result") == "saved":
            editor.discard_recovery(self._recovery_dir, self._vault,
                                    "__probe__.md")

    def _start_index_worker(self, worker):
        """One index job at a time, the notes-page guard (2.9.0): the
        build thread's shell is gone by the time the next start comes
        (finished -> deleteLater), and touching it raises RuntimeError,
        so the deleted shell counts as not running.  A thread that is
        still winding down (the quit delivery is queued behind the
        fill) is stopped and waited for instead of dropping the new
        job silently; the cap is a safety net for a worker stuck
        mid-engine."""
        try:
            running = self._thread is not None and self._thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            self._thread.quit()
            if not self._thread.wait(5000):
                return
        self._set_status(self._("editor_preparing"))
        self._thread = QThread(self)
        self._worker = worker
        worker.moveToThread(self._thread)
        self._thread.started.connect(worker.run)
        worker.progress.connect(self._on_worker_progress)
        worker.finished.connect(self._on_worker_finished)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._thread.quit)
        worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_worker_progress(self, step):
        self._set_status(self._("editor_preparing"))

    def _on_worker_failed(self, message):
        self._set_status(self._("editor_index_error", error=message))

    def _on_worker_finished(self, payload):
        job, index = payload
        self._index = index
        self._set_status("")
        self._fill_tree()
        if self.editor_stack.currentWidget() is not self.editor_pane:
            self.editor_stack.setCurrentWidget(self.editor_pane)
        # 2.41.0 (run 51352633350): the first preview request can land
        # while this lane still builds - the mode switch, the manual
        # refresh and the debounce all ran their index guards, saw no
        # index and returned, and nothing re-armed the render (the
        # windows runner lost the redraw test's first preview exactly
        # there: the pump waited on diagrams=[] with no render in
        # flight, and the mode switch that dropped it never retries on
        # its own).  The index landing is the latest point a visible
        # pane can wait for, so the render the guards dropped runs
        # here, once - the same call the mode switch would have made
        # with the index present.
        widget = self._current_editor()
        if self._preview_mode != "off" and widget is not None:
            self._run_preview_update(widget)

    def rebuild_index(self):
        if self._index is not None:
            self._start_index_worker(
                EditorIndexWorker(self._vault, "rebuild", index=self._index))

    def shutdown_thread(self):
        # 2.40.0: the panel's lanes stop first - the timers never start
        # a worker past this point
        self._props_active = False
        self._props_timer.stop()
        try:
            running = self._thread is not None and self._thread.isRunning()
        except RuntimeError:
            running = False  # the wrapper's object is already gone
        if running:
            self._thread.quit()
            self._thread.wait(5000)
        # 2.40.0: the property panel's two lanes stop the same way
        for thread_name in ("_props_thread",
                            # 2.41.0 (run 51302988256): the three lanes
                            # that always rode their own guard but never
                            # rode the shutdown - the rename panel, the
                            # html export (the browser check's lane too)
                            # and the convert lane.  A lane left running
                            # dies inside the window's destruction (a
                            # QThread destroyed while running is
                            # undefined behavior), and the death landed
                            # pages away from its cause
                            "_rename_thread", "_html_thread",
                            "_convert_thread"):
            thread = getattr(self, thread_name, None)
            try:
                running = thread is not None and thread.isRunning()
            except RuntimeError:
                running = False
            if running:
                thread.quit()
                thread.wait(5000)
        # 2.10.0: the preview worker stops the same way
        try:
            running = self._preview_thread is not None \
                and self._preview_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._preview_thread.quit()
            self._preview_thread.wait(5000)
        # 2.41.0 (run 51352633350): every lane's worker reference leaves
        # here, while all the lanes are joined and the GUI thread is
        # quiet.  The workers are parentless QObjects living on their
        # lanes' threads; a Python-only reference meant their C++
        # destruction rode whatever garbage collection reached the page
        # next - sometimes pages into the following test, while another
        # lane of the same shape was already running.  The ubuntu
        # runner's property-panel death (the segfault at the next
        # test's start, exit -11) is the shape this closes.
        for worker_name in ("_worker", "_props_worker", "_preview_worker"):
            try:
                setattr(self, worker_name, None)
            except RuntimeError:
                pass  # the page's own wrapper is already gone

    # ------------------------------------------------------------------
    # the tree (the notes only, the attachments gray
    # and unable to open, the filter narrows the view only)
    # ------------------------------------------------------------------

    def _fill_tree(self):
        self.tree.clear()
        if self._index is None:
            empty = QTreeWidgetItem([self._("editor_tree_empty")])
            empty.setFlags(empty.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            self.tree.addTopLevelItem(empty)
            return
        notes = self._index.note_paths()
        attachments = self._index.attachment_paths()
        needle = self.search_edit.text().lower()
        folder_items = {}

        # build the folder chain without reusing a stale parent: the
        # folder map keeps the full path -> item, so a/b and a/c share a
        for path, is_note in ([(p, True) for p in notes]
                              + [(p, False) for p in attachments]):
            if needle and needle not in path.lower():
                continue  # the filter narrows the view only
            parent = None
            parts = path.split("/")
            key = ""
            for part in parts[:-1]:
                key = (key + "/" + part) if key else part
                if key not in folder_items:
                    holder = QTreeWidgetItem([part])
                    holder.setFlags(holder.flags()
                                    & ~Qt.ItemFlag.ItemIsSelectable)
                    if parent is None:
                        self.tree.addTopLevelItem(holder)
                    else:
                        parent.addChild(holder)
                    folder_items[key] = holder
                parent = folder_items[key]
            name = parts[-1]
            item = QTreeWidgetItem([name])
            item.setData(0, Qt.ItemDataRole.UserRole, path)
            if is_note:
                if parent is None:
                    self.tree.addTopLevelItem(item)
                else:
                    parent.addChild(item)
            else:
                # the attachments stay gray and never open
                item.setDisabled(True)
                item.setToolTip(0, self._("editor_attachment_tip"))
                fg = item.foreground(0)
                item.setForeground(0, QColor("#82898f"))
                if parent is None:
                    self.tree.addTopLevelItem(item)
                else:
                    parent.addChild(item)

    def _on_tree_open(self, item, _column):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path:
            self.open_note_relpath(path)

    # ------------------------------------------------------------------
    # opening notes (never twice, the read-only band)
    # ------------------------------------------------------------------

    def open_note_relpath(self, relpath):
        for i in range(self.tabs.count()):
            editor_widget = self.tabs.widget(i)
            if editor_widget.relpath == relpath:
                self.tabs.setCurrentIndex(i)
                return
        claimed_key = None
        if self.note_registry is not None and self._vault is not None \
                and self.window_owner is not None:
            # 2.9.0: one note lives in one window.  A held verdict
            # raises the holding window and selects the tab there.
            claimed_key = self.note_registry.key_for(
                Path(self._vault) / relpath)
            verdict, holder = self.note_registry.claim(
                claimed_key, self.window_owner)
            if verdict == "held":
                if holder == self.window_owner:
                    self.focus_note_key(claimed_key)
                elif self.focus_request is not None:
                    self.focus_request(holder, claimed_key)
                return
        opened = sieve_notes.open_note(self._vault, relpath)
        if opened.get("error") is not None:
            if claimed_key is not None:
                self.note_registry.release(claimed_key, self.window_owner)
            self._set_status(
                self._("editor_open_error", error=opened["error"]))
            return
        widget = _NoteEditor(relpath, opened)
        widget.note_key = claimed_key
        widget.setFont(self._editor_font())
        if opened.get("mode") == "read_only":
            widget.setPlainText("")
            widget.setReadOnly(True)
        else:
            widget.setPlainText(opened.get("text") or "")
            widget.document().setModified(False)
        self._attach_highlighter(widget)
        self._wire_editor(widget)
        # 2.24.0: the new note rides the stored choices (the caret
        # band, the symbols, the aids, the scheme's colors)
        widget.current_line_on = self._current_line_on
        widget.list_continue_on = self._list_continue_on
        widget.auto_bracket_on = self._auto_bracket_on
        widget.apply_invisible_marks(self._invisible_marks_on)
        widget.set_editor_scheme(self._scheme)
        index = self.tabs.addTab(widget, self._tab_title(widget))
        self.tabs.setCurrentIndex(index)

    def _attach_highlighter(self, widget):
        highlighter = _EditorHighlighter(widget.document())
        widget.highlighter = highlighter
        widget.highlight_notice = self.highlight_notice
        self._refresh_highlight(widget)

    def _refresh_highlight(self, widget):
        """The color coding rides the engine's block tree and turns
        itself off above the editor limit."""
        notice = ""
        text = widget.toPlainText()
        if len(text) > EDITOR_HIGHLIGHT_LIMIT:
            widget.highlighter.set_spans([])
            notice = self._("editor_highlight_off")
        else:
            widget.highlighter.set_spans(editor.highlight_spans(text))
        widget.highlight_notice.setText(notice)

    def _wire_editor(self, widget):
        widget.page = self
        widget.page_completion = self._completion
        # 2.26.0: the word completion rides the same wiring (the keys
        # route through the editor's keyPressEvent; the trigger is the
        # action's own)
        widget.page_word_completion = self._word_completion
        widget.textChanged.connect(
            lambda w=widget: self._on_editor_text_changed(w))
        widget.selectionChanged.connect(
            lambda w=widget: self._on_selection_changed(w))
        widget.cursorPositionChanged.connect(
            lambda w=widget: self._on_selection_changed(w))
        # 2.25.0: the outline's highlight and the fold reveal follow
        # the caret (the same signal, one extra hop)
        widget.cursorPositionChanged.connect(
            lambda w=widget: self._on_cursor_for_outline(w))
        # 2.30.0: the code-block action's enabled state follows the
        # caret and the text (both signals, one extra hop each)
        widget.cursorPositionChanged.connect(
            lambda w=widget: self._on_cursor_for_scratch(w))
        widget.textChanged.connect(
            lambda w=widget: self._on_cursor_for_scratch(w))
        widget.cursorPositionChanged.connect(
            lambda w=widget: self._completion.refresh(w))
        # 2.26.0: the bookmarks follow the lines (the signal rides the
        # document, so a keystroke from either pane moves them once;
        # the diff reads the text one change behind)
        widget._bookmark_prev_text = widget.toPlainText()
        widget.document().contentsChange.connect(
            lambda _pos, _removed, _added, w=widget:
            self._on_bookmark_change(w))
        # 2.25.0: the split pane's scroll sync follows the open tabs
        widget.verticalScrollBar().valueChanged.connect(
            lambda _v, w=widget: self._on_main_scroll_moved(w))

    def _tab_title(self, widget):
        title = widget.relpath
        if widget.document().isModified():
            title += self._("editor_tab_modified_marker")
        return title

    def _current_editor(self):
        return self.tabs.currentWidget() \
            if isinstance(self.tabs.currentWidget(), _NoteEditor) else None

    def _editor_font(self):
        font = QFont()
        if self._font_family:
            font.setFamily(self._font_family)
        if self._font_size:
            font.setPointSize(self._font_size)
        return font

    # ------------------------------------------------------------------
    # the per-keystroke reactions: the ● marker, the recovery counter,
    # the debounced status and side panel
    # ------------------------------------------------------------------

    def _on_editor_text_changed(self, widget):
        now_ms = int(time.monotonic() * 1000)
        self._last_text_ms = now_ms
        widget.last_change_monotonic = time.monotonic()
        widget.change_count += 1
        widget.link_states = None   # the states follow the buffer
        # 2.25.0: the folds are a display of the old shape - the
        # buffer's change clears them before anything else reads them
        self._reset_folds_on_change(widget)
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.setTabText(index, self._tab_title(widget))
        self._maybe_write_recovery(widget)
        self._status_timer.start(STATUS_DEBOUNCE_MS)
        # 2.40.0: the property panel follows the buffer (the debounced
        # redraw rides the same shape the status line uses)
        self._schedule_props_refresh()
        # 2.10.0: the completion popup and the preview follow the text
        # (the popup belongs to the tab editors - a split pane's
        # keystroke never floats it over the other pane)
        if self.split_pane.isVisible() \
                and QApplication.focusWidget() is self.split_editor:
            self._completion.hide(widget)
            self._word_completion.hide(widget)
        else:
            self._completion.refresh(widget)
            self._word_completion.refresh(widget)
        self._schedule_preview(widget)
        # 2.12.0: the export panel's hint follows the buffer
        if not self.export_panel.isHidden():
            self.html_unsaved_hint.setVisible(
                widget.document().isModified()
                and not widget.read_only_note)

    def _on_selection_changed(self, _widget=None):
        self._status_timer.start(STATUS_DEBOUNCE_MS)

    def _on_tab_changed(self):
        widget = self._current_editor()
        self._update_tool_buttons()
        # 2.30.0: the code-block action follows the tab switch too (a
        # tab with no block at the caret disables it)
        self._on_cursor_for_scratch(widget)
        if widget is None:
            self.read_only_band.setVisible(False)
            self._fill_side_panel(None)
            self._completion.hide()
            self._word_completion.hide()
            self._refresh_split_combo()
            self._sync_split_check()
            self.props_pane.clear()
            return
        if widget.read_only_note:
            reason = widget.opened.get("reason")
            self.read_only_band.setText(
                self._("editor_read_only_band") + " "
                + self._(editor.read_only_reason_key(reason)))
            self.read_only_band.setVisible(True)
        else:
            self.read_only_band.setVisible(False)
        self._refresh_status()
        self._fill_side_panel(widget)
        # 2.40.0: the property panel follows the tab switch (the rows
        # redraw from the tab's own buffer)
        self._refresh_props_pane()
        # 2.25.0: the split pane follows the tab switch (the combo
        # keeps its own choice, the sync check follows the same-note
        # state)
        self._refresh_split_combo()
        self._sync_split_check()
        # 2.10.0: the preview follows the tab (an immediate render, no
        # debounce - a tab switch is not a keystroke)
        if self._preview_mode != "off" and self._index is not None:
            self._run_preview_update(widget)

    def _on_status_timeout(self):
        """The debounced refresh: the pure function
        makes the call, the timer only carries the clock."""
        now_ms = int(time.monotonic() * 1000)
        if editor.debounce_due(now_ms, self._last_text_ms,
                               STATUS_DEBOUNCE_MS):
            self._refresh_status()
            widget = self._current_editor()
            if widget is not None:
                self._refresh_highlight(widget)
            self._fill_side_panel(widget)
        else:
            self._status_timer.start(STATUS_DEBOUNCE_MS)

    def _refresh_status(self):
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            self.status_label.setText("")
            self.enc_button.setVisible(False)
            self.newline_button.setVisible(False)
            return
        self.enc_button.setVisible(True)
        self.newline_button.setVisible(True)
        cursor = widget.textCursor()
        selected = cursor.selectedText().replace("\u2029", "\n")
        if selected:
            parts = editor.selection_parts(selected,
                                           widget.opened.get("encoding"))
            prefix = self._("editor_status_selection_prefix")
        else:
            parts = editor.status_parts(
                widget.toPlainText(), widget.opened.get("encoding"),
                widget.opened.get("bom"), widget.opened.get("newline"))
            prefix = ""
        if parts.get("bytes") is None:
            size = self._("editor_status_unencodable_size")
        else:
            size = editor.size_label(parts.get("bytes") or 0)
        line = self._("editor_status_metrics",
                      n=editor.thousands(parts.get("chars") or 0),
                      lines=editor.thousands(parts.get("lines") or 0),
                      size=size,
                      tokens=editor.thousands(parts.get("tokens") or 0))
        self.status_label.setText(prefix + line)
        enc_label, nl_label = self._save_word_labels(widget)
        self.enc_button.setText(enc_label)
        self.newline_button.setText(nl_label)

    def _save_word_labels(self, widget):
        """The two status words of one editor, each carrying the pending
        mark when a choice waits for the next save (the pending BOM is
        the pair the save itself would carry)."""
        pending_enc = widget.pending_save.get("encoding")
        pending_nl = widget.pending_save.get("newline")
        if pending_enc:
            enc, bom = editor.encoding_save_pair(
                pending_enc, widget.opened.get("bom"))
            enc_label = self._(editor.encoding_key(enc))
            if bom:
                enc_label += self._("editor_enc_bom_suffix")
            enc_label += self._("editor_pending_suffix")
        else:
            encoding = widget.opened.get("encoding")
            enc_label = self._(editor.encoding_key(encoding)) \
                if encoding else "—"
            if encoding and widget.opened.get("bom"):
                enc_label += self._("editor_enc_bom_suffix")
        if pending_nl:
            nl_label = self._(editor.newline_key(pending_nl)) \
                + self._("editor_pending_suffix")
        else:
            newline = widget.opened.get("newline")
            nl_label = self._(editor.newline_key(newline)) \
                if newline else "—"
        return enc_label, nl_label

    # ------------------------------------------------------------------
    # the 2.24.0 save-word choices: the click opens the words the
    # engine itself names; a choice waits for the next save and shows
    # as the pending mark on the word (picking alone never writes)
    # ------------------------------------------------------------------

    def _show_encoding_menu(self):
        self._show_save_word_menu("encoding")

    def _show_newline_menu(self):
        self._show_save_word_menu("newline")

    def _show_save_word_menu(self, which):
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        menu = QMenu(self)
        if which == "encoding":
            words = tuple(sieve_notes.EDITOR_ENCODINGS)
            current = widget.pending_save.get("encoding") \
                or widget.opened.get("encoding")
            key_of = editor.encoding_key
        else:
            words = editor.save_newline_kinds()
            current = widget.pending_save.get("newline") \
                or widget.opened.get("newline")
            key_of = editor.newline_key
        for word in words:
            action = menu.addAction(self._(key_of(word)))
            action.setCheckable(True)
            action.setChecked(word == current)
            action.triggered.connect(
                lambda checked=False, w=word: self._choose_save_word(
                    which, w))
        button = self.enc_button if which == "encoding" \
            else self.newline_button
        menu.exec(button.mapToGlobal(
            button.rect().bottomLeft()))

    def _choose_save_word(self, which, word):
        """One save-word choice: the same word clears the pending
        choice, a new word waits for the next save (nothing writes)."""
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        if word == widget.opened.get(which):
            widget.pending_save.pop(which, None)
        else:
            widget.pending_save[which] = word
        self._refresh_status()

    # ------------------------------------------------------------------
    # the side panel (headings / outgoing links / backlinks)
    # ------------------------------------------------------------------

    def _fill_side_panel(self, widget):
        self.headings_list.clear()
        self.outlinks_list.clear()
        self._fill_outline(widget)
        self._refresh_fold_sections(widget)
        if widget is None or widget.read_only_note or self._index is None:
            self.backlinks_label.setText("")
            return
        text = widget.toPlainText()
        for line_no, display in editor.heading_rows(text):
            item = QListWidgetItem(f"{line_no}: {display}")
            item.setData(Qt.ItemDataRole.UserRole, line_no)
            self.headings_list.addItem(item)
        model = editor.outlink_model(text, self._index, widget.relpath)
        widget.link_states = model["verbatim"]   # the clicks reuse it
        counts = model["counts"]
        summary = " ・ ".join(
            f"{self._(editor.outlink_state_key(word))} {counts.get(word, 0)}"
            for word in sieve_notes.LINK_STATES)
        summary_item = QListWidgetItem(summary)
        summary_item.setFlags(summary_item.flags()
                              & ~Qt.ItemFlag.ItemIsEnabled)
        self.outlinks_list.addItem(summary_item)
        for row in model["rows"]:
            label = (f"{row.get('line')}: "
                     f"{self._(editor.outlink_state_key(row['state']))} "
                     f"{row.get('name', '')} - "
                     f"{self._(editor.outlink_reason_key(row.get('reason', '')))}")
            cands = row.get("candidates") or []
            if cands:
                label += (" (" + self._(
                    "editor_outlink_candidates",
                    cands=", ".join(cands)) + ")")
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, row.get("line"))
            self.outlinks_list.addItem(item)
        if not model["rows"]:
            none_item = QListWidgetItem(self._("editor_outlinks_none"))
            none_item.setFlags(none_item.flags()
                               & ~Qt.ItemFlag.ItemIsEnabled)
            self.outlinks_list.addItem(none_item)
        if not editor.heading_rows(text):
            none_head = QListWidgetItem(self._("editor_headings_none"))
            none_head.setFlags(none_head.flags()
                               & ~Qt.ItemFlag.ItemIsEnabled)
            self.headings_list.addItem(none_head)
        count = editor.backlink_count(self._index, widget.relpath)
        if isinstance(count, int):
            self.backlinks_label.setText(
                self._("editor_backlinks_count", n=count) if count
                else self._("editor_backlinks_none"))
        else:
            self.backlinks_label.setText("")

    def _on_heading_clicked(self, item):
        line_no = item.data(Qt.ItemDataRole.UserRole)
        widget = self._current_editor()
        if line_no and widget is not None:
            self._move_to_line(widget, line_no)

    def _on_outlink_clicked(self, item):
        line_no = item.data(Qt.ItemDataRole.UserRole)
        widget = self._current_editor()
        if line_no and widget is not None:
            self._move_to_line(widget, line_no)

    def _move_to_line(self, widget, line_no):
        block = widget.document().findBlockByNumber(int(line_no) - 1)
        cursor = QTextCursor(block)
        widget.setTextCursor(cursor)
        widget.centerCursor()
        widget.setFocus()

    # ------------------------------------------------------------------
    # 2.25.0: the outline (the headings' nested tree in the side
    # panel), the current-section highlight, and the fold marks.
    # The sections ride the pure layer; the tree and the marks only
    # carry them, and every update lands on the debounced stop.
    # ------------------------------------------------------------------

    def _fill_outline(self, widget):
        self.outline_tree.clear()
        self._outline_items = []
        if widget is None:
            return
        sections = editor.heading_sections(widget.toPlainText())
        if not sections:
            none_item = QTreeWidgetItem([self._("editor_headings_none")])
            none_item.setFlags(none_item.flags()
                               & ~Qt.ItemFlag.ItemIsEnabled)
            self.outline_tree.addTopLevelItem(none_item)
            return
        parents = {0: self.outline_tree.invisibleRootItem()}
        for level, title, line, _end_line in sections:
            parent = None
            for lv in range(level - 1, 0, -1):
                if lv in parents:
                    parent = parents[lv]
                    break
            if parent is None:
                parent = self.outline_tree.invisibleRootItem()
            item = QTreeWidgetItem([title])
            item.setData(0, Qt.ItemDataRole.UserRole, line)
            parent.addChild(item)
            self._outline_items.append(item)
            parents[level] = item
            for lv in range(level + 1, 7):
                parents.pop(lv, None)
        self.outline_tree.expandAll()
        self._highlight_outline(widget)

    def _on_outline_clicked(self, item, _column=0):
        line = item.data(0, Qt.ItemDataRole.UserRole)
        widget = self._current_editor()
        if line is not None and widget is not None:
            # the outline's lines are 0-based, the move lane takes the
            # engine's 1-based one
            self._move_to_line(widget, int(line) + 1)

    def _on_cursor_for_outline(self, widget):
        """The caret moves: the outline's highlight follows and a caret
        that lands inside a folded section unfolds it (the outline
        clicks and the search hits take the same road)."""
        if widget is not self._current_editor():
            return
        self._highlight_outline(widget)
        self._reveal_folded_cursor(widget)

    def _on_cursor_for_scratch(self, widget):
        """The 2.30.0 code-block action's enabled state: on when the
        caret sits inside a fenced code block of the current tab (the
        fence lines count as inside), off otherwise.  The block reader
        is the scratch module's own pure function."""
        if not hasattr(self, "_act_code_scratch"):
            return
        if widget is not None and widget is not self._current_editor():
            return  # a background tab's change never flips the action
        hit = None
        if widget is not None:
            hit = scratch_model.code_block_at(
                widget.toPlainText(),
                widget.textCursor().blockNumber() + 1)
        self._act_code_scratch.setEnabled(hit is not None)

    def _open_code_block_in_scratch(self):
        """The 2.30.0 action: the block at the caret opens the scratch
        run page (the container moves the page and fills the pane);
        the note's own text never changes."""
        widget = self._current_editor()
        if widget is None:
            return
        hit = scratch_model.code_block_at(
            widget.toPlainText(), widget.textCursor().blockNumber() + 1)
        if hit is None:
            return
        self.open_code_in_scratch.emit(hit[0], hit[1])

    def _highlight_outline(self, widget):
        items = getattr(self, "_outline_items", None)
        if items is None or widget is None:
            return
        no = widget.textCursor().blockNumber()
        best, best_line = None, -1
        for item in items:
            line = item.data(0, Qt.ItemDataRole.UserRole)
            if line is not None and line <= no and line > best_line:
                best, best_line = item, line
        bold = QFont()
        bold.setBold(True)
        plain = QFont()
        plain.setBold(False)
        colors = editor.editor_theme_colors(self._scheme)
        for item in items:
            current = item is best
            item.setFont(0, bold if current else plain)
            item.setBackground(0, QColor(colors["current_line"])
                               if current else QColor("#f5f6f8"))

    # ------------------------------------------------------------------
    # 2.25.0: the heading folds.  The fold is a display state: the
    # heading's line stays, the body to the section's end_line hides,
    # the buffer's own characters never move, and a reopened note
    # starts fully expanded.
    # ------------------------------------------------------------------

    def _refresh_fold_sections(self, widget):
        if widget is None:
            return
        widget.fold_sections = [(line, end_line)
                                for _lv, _t, line, end_line
                                in editor.heading_sections(
                                    widget.toPlainText())]
        widget._sync_fold_gutter()

    def _apply_folds(self, widget):
        """One visibility pass: a block hides when any folded section
        covers it (a folded parent hides its nested headings and
        their bodies; unfolding the parent leaves the child's own
        fold in charge).  The heading lines always show."""
        doc = widget.document()
        hidden = set()
        for line, end_line in widget.fold_sections:
            if line in widget.folded_lines:
                hidden.update(range(line + 1, end_line + 1))
        block = doc.firstBlock()
        while block.isValid():
            if block.isVisible() == (block.blockNumber() in hidden):
                block.setVisible(block.blockNumber() not in hidden)
            block = block.next()
        widget._sync_fold_gutter()

    def _reset_folds_on_change(self, widget):
        """The buffer changed: the old ranges no longer match, so the
        folds clear and every block shows again (the display only -
        the undo history and the saved bytes carry no fold)."""
        if not widget.folded_lines:
            return
        widget.folded_lines = set()
        block = widget.document().firstBlock()
        while block.isValid():
            if not block.isVisible():
                block.setVisible(True)
            block = block.next()
        widget._sync_fold_gutter()

    def _reveal_folded_cursor(self, widget):
        """The caret sits on a hidden line: the section that hides it
        unfolds (the outline clicks and the search hits land here)."""
        if widget is None or not widget.folded_lines:
            return
        block = widget.textCursor().block()
        if not block.isValid() or block.isVisible():
            return
        no = block.blockNumber()
        for line, end_line in widget.fold_sections:
            if line < no <= end_line and line in widget.folded_lines:
                widget.folded_lines.discard(line)
        self._apply_folds(widget)

    def _fold_all(self):
        focused = QApplication.focusWidget()
        if getattr(focused, "composing", False):
            return
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        widget.fold_sections = [(line, end_line)
                                for _lv, _t, line, end_line
                                in editor.heading_sections(
                                    widget.toPlainText())]
        widget.folded_lines = {line for line, _end in widget.fold_sections}
        self._apply_folds(widget)

    def _expand_all(self):
        focused = QApplication.focusWidget()
        if getattr(focused, "composing", False):
            return
        widget = self._current_editor()
        if widget is None:
            return
        widget.folded_lines = set()
        self._apply_folds(widget)

    # ------------------------------------------------------------------
    # 2.25.0: the split view.  The pane shows one open tab's document -
    # the same note shares the very QTextDocument (one typing, one
    # modified flag, one undo stack), another note's tab shares that
    # tab's document.  The scroll sync rides a check (default off,
    # same-note only, by ratio).  Removing the split closes nothing
    # and the state is never saved.
    # ------------------------------------------------------------------

    def _split_view(self):
        widget = self._current_editor()
        if widget is None:
            return
        self.split_pane.setVisible(True)
        self._refresh_split_combo()
        self._split_show_tab(widget)
        self._sync_split_check()

    def _unsplit_view(self):
        # the pane hides with the document it holds (the tabs keep
        # their own documents; nothing closes, nothing clears) - the
        # next split points it at the open tab again
        self.split_pane.setVisible(False)

    def _refresh_split_combo(self):
        """The combo lists the open tabs; the pane's own choice stays
        when that tab still exists."""
        if not self.split_pane.isVisible():
            return
        keep = self.split_combo.currentData()
        self.split_combo.blockSignals(True)
        self.split_combo.clear()
        keep_widget = None
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                self.split_combo.addItem(widget.relpath, widget)
                if widget is keep:
                    keep_widget = widget
        self.split_combo.blockSignals(False)
        if keep_widget is not None:
            self.split_combo.setCurrentIndex(
                self.split_combo.findData(keep_widget))
        elif self.split_combo.count():
            self.split_combo.setCurrentIndex(0)

    def _on_split_combo_changed(self, _index):
        if not self.split_pane.isVisible():
            return
        widget = self.split_combo.currentData()
        if isinstance(widget, _NoteEditor):
            self._split_show_tab(widget)
        self._sync_split_check()

    def _split_show_tab(self, widget):
        """One tab's document into the pane (the same document - the
        words, the modified flag and the undo stack stay one)."""
        if self.split_editor.document() is not widget.document():
            self.split_editor.setDocument(widget.document())
        self.split_editor.setReadOnly(widget.read_only_note)
        self.split_editor.setFont(self._editor_font())
        self.split_editor.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if self._wrap_on
            else QPlainTextEdit.LineWrapMode.NoWrap)
        index = self.split_combo.findData(widget)
        if index >= 0:
            self.split_combo.blockSignals(True)
            self.split_combo.setCurrentIndex(index)
            self.split_combo.blockSignals(False)

    def _split_same_note(self):
        """The pane shows the current tab's own document (the sync's
        one valid state)."""
        widget = self._current_editor()
        return (widget is not None and self.split_pane.isVisible()
                and self.split_editor.document() is widget.document())

    def _sync_split_check(self):
        """The check answers the same-note state (a different note in
        the pane greys it out; the choice itself never saved)."""
        self.split_sync_cb.setEnabled(self._split_same_note())

    def _sync_scroll_ratio(self, source, target):
        if source.maximum() <= 0 or target.maximum() <= 0:
            return
        self._split_scroll_lock = True
        try:
            target.setValue(round(source.value() / source.maximum()
                                  * target.maximum()))
        finally:
            self._split_scroll_lock = False

    def _on_main_scroll_moved(self, widget):
        if self._split_scroll_lock or not self.split_sync_cb.isChecked():
            return
        if widget is not self._current_editor() or not self._split_same_note():
            return
        self._sync_scroll_ratio(widget.verticalScrollBar(),
                                self.split_editor.verticalScrollBar())

    def _on_split_scroll_moved(self):
        if self._split_scroll_lock or not self.split_sync_cb.isChecked():
            return
        widget = self._current_editor()
        if widget is None or not self._split_same_note():
            return
        self._sync_scroll_ratio(self.split_editor.verticalScrollBar(),
                                widget.verticalScrollBar())

    # ------------------------------------------------------------------
    # 2.25.0: the line operations.  The pure layer returns the new
    # text and the new selection; the editor applies it as one undo
    # step (beginEditBlock / endEditBlock).  An IME conversion keeps
    # every operation out, and a read-only note never takes one.
    # ------------------------------------------------------------------

    def _apply_line_op(self, fn, *args):
        target = self._active_editor()
        if target is None or getattr(target, "composing", False) \
                or target.isReadOnly():
            return
        cursor = target.textCursor()
        old_text = target.toPlainText()
        old_selection = (cursor.selectionStart(), cursor.selectionEnd())
        new_text, (ns, ne) = fn(old_text, old_selection, *args)
        if new_text == old_text and (ns, ne) == old_selection:
            return   # 変化なし - no edit, no undo step
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(new_text)
        cursor.endEditBlock()
        moved = QTextCursor(target.document())
        moved.setPosition(min(ns, len(new_text)))
        moved.setPosition(min(ne, len(new_text)),
                          QTextCursor.MoveMode.KeepAnchor)
        target.setTextCursor(moved)
        target.ensureCursorVisible()

    def _duplicate_line(self):
        self._apply_line_op(editor.duplicate_lines)

    def _move_line_up(self):
        self._apply_line_op(editor.move_lines, "up")

    def _move_line_down(self):
        self._apply_line_op(editor.move_lines, "down")

    def _delete_line(self):
        self._apply_line_op(editor.delete_lines)

    # ------------------------------------------------------------------
    # 2.26.0: the bookmarks, the snippets and the word completion.
    # The decisions ride the pure layer; the marks live in the tab's
    # own state (never saved), the snippets ride the settings store
    # and the completion reads the open note's own words.
    # ------------------------------------------------------------------

    def _toggle_bookmark_current(self):
        widget = self._current_editor()
        if widget is None:
            return
        line = widget.textCursor().blockNumber() + 1
        widget.bookmarks = editor.toggle_bookmark(widget.bookmarks, line)
        widget._sync_bookmark_gutter()

    def _goto_bookmark(self, direction):
        """The next (or the previous) mark from the caret's line: the
        ends wrap around, no marks keeps the caret where it is."""
        widget = self._current_editor()
        if widget is None:
            return
        line = widget.textCursor().blockNumber() + 1
        target = editor.next_bookmark(widget.bookmarks, line, direction)
        if target is None:
            return
        block = widget.document().findBlockByNumber(target - 1)
        if not block.isValid():
            return
        cursor = widget.textCursor()
        cursor.setPosition(block.position())
        widget.setTextCursor(cursor)
        widget.ensureCursorVisible()

    def _goto_next_bookmark(self):
        self._goto_bookmark(+1)

    def _goto_prev_bookmark(self):
        self._goto_bookmark(-1)

    def _on_bookmark_change(self, widget):
        """The marks follow the lines: one buffer change that moved
        the line count rides the pure shift (a mark on a deleted line
        disappears).  The signal rides the document, so a keystroke
        from either pane moves the marks once."""
        prev = widget._bookmark_prev_text
        now_text = widget.toPlainText()
        widget._bookmark_prev_text = now_text
        if not widget.bookmarks or prev is None:
            return
        shift = editor.bookmark_shift_from_lines(prev.split("\n"),
                                                 now_text.split("\n"))
        if shift is None:
            return
        widget.bookmarks = editor.shift_bookmarks(
            widget.bookmarks, shift[0], shift[1])
        widget._sync_bookmark_gutter()

    # -- the snippets ---------------------------------------------------

    def _load_user_snippets(self):
        """The user's own snippets from the settings store (name and
        body pairs; a row that is not a pair of non-empty strings is
        skipped, never rebuilt)."""
        raw = self.storage.get_setting("editor_snippets") \
            if self.storage is not None else ""
        if not raw:
            return []
        try:
            rows = json.loads(raw)
        except ValueError:
            return []
        if not isinstance(rows, list):
            return []
        out = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = row.get("name")
            body = row.get("body")
            if isinstance(name, str) and name \
                    and isinstance(body, str):
                out.append({"name": name, "body": body})
        return out

    def _save_user_snippets(self):
        if self.storage is None:
            return
        self.storage.set_setting("editor_snippets", json.dumps(
            self._user_snippets, ensure_ascii=False))

    def _show_snippet_dialog(self):
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        dialog = _SnippetDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted \
                or dialog.chosen_body is None:
            return
        self._insert_snippet(widget, dialog.chosen_body)

    def _insert_snippet(self, widget, body):
        """One snippet at the caret: the expansion rides the pure
        layer, the insert is the buffer's own one undo step and the
        caret lands where the body's {{cursor}} marked (the body's
        end when it carried none)."""
        import datetime as _dt
        text, offset = editor.expand_snippet(body, _dt.datetime.now())
        cursor = widget.textCursor()
        cursor.insertText(text)
        caret = widget.textCursor()
        caret.setPosition(cursor.position() - len(text) + offset)
        widget.setTextCursor(caret)
        widget.ensureCursorVisible()

    def _insert_diagram_block(self):
        """The 挿入 menu's diagram fence (2.41.0): the four lines at
        the caret, the node labels in the screen's own language - the
        insert is the buffer's own one undo step (beginEditBlock /
        endEditBlock), one undo takes the fence back out."""
        widget = self._current_editor()
        if widget is None:
            return
        cursor = widget.textCursor()
        cursor.beginEditBlock()
        cursor.insertText(editor.diagram_insert_text(
            self._("diagram_insert_start"), self._("diagram_insert_end")))
        cursor.endEditBlock()
        widget.ensureCursorVisible()

    def _insert_diagram_fence(self, key):
        """The 挿入 menu's preset fence (2.42.0: the state, the chart,
        the gantt and the ER fence): the fence at the caret in one
        undo step (the buffer's own beginEditBlock / endEditBlock),
        the screen's own language inside the body."""
        widget = self._current_editor()
        if widget is None:
            return
        cursor = widget.textCursor()
        cursor.beginEditBlock()
        cursor.insertText(editor.diagram_insert_body(
            key, getattr(self, "lang", "ja") or "ja"))
        cursor.endEditBlock()
        widget.ensureCursorVisible()

    def _insert_state_block(self):
        self._insert_diagram_fence("state")

    def _insert_chart_block(self):
        self._insert_diagram_fence("chart")

    def _insert_gantt_block(self):
        self._insert_diagram_fence("gantt")

    def _insert_er_block(self):
        self._insert_diagram_fence("er")

    # -- the word completion --------------------------------------------

    def _trigger_word_completion(self):
        """The Ctrl/Cmd+Space action: the candidates of the fragment
        the caret sits at (the split pane's typing stays out - the
        list is the tab editor's own display)."""
        if self.split_pane.isVisible() \
                and QApplication.focusWidget() is self.split_editor:
            return
        widget = self._current_editor()
        if widget is None:
            return
        self._word_completion.open(widget)

    # ------------------------------------------------------------------
    # 2.10.0: the preview (the modes, the debounced refresh, the worker)
    # ------------------------------------------------------------------

    def _preview_mode_off(self):
        self._set_preview_mode("off")

    def _preview_mode_side(self):
        self._set_preview_mode("side")

    def _preview_mode_tab(self):
        self._set_preview_mode("tab")

    def _preview_render_math(self, checked):
        """The 数式を描画する check (2.17.0): the choice rides the
        settings and the visible preview re-renders - off shows the
        math verbatim and keeps the offline viewer."""
        self._preview_math = bool(checked)
        if self.storage is not None:
            self.storage.set_setting("editor_preview_render_math",
                                     "1" if checked else "0")
        widget = self._current_editor()
        if self._preview_mode != "off" and widget is not None \
                and self._index is not None:
            self._run_preview_update(widget)

    def _set_preview_mode(self, mode):
        """One mode at a time (the radio menu); the choice rides the
        settings and the pane shows or hides right away."""
        if mode not in ("off", "side", "tab"):
            mode = "off"
        self._preview_mode = mode
        if self.storage is not None:
            self.storage.set_setting("editor_preview_mode", mode)
        self._sync_preview_mode_actions()
        self._apply_preview_mode()
        widget = self._current_editor()
        if mode != "off" and widget is not None and self._index is not None:
            self._run_preview_update(widget)

    def _sync_preview_mode_actions(self):
        actions = {"off": getattr(self, "_act_preview_off", None),
                   "side": getattr(self, "_act_preview_side", None),
                   "tab": getattr(self, "_act_preview_tab", None)}
        for key, act in actions.items():
            if act is not None:
                act.setChecked(key == self._preview_mode)

    def _apply_preview_mode(self):
        """The pane's visibility per mode: off keeps the body as it
        was, side shows the pane beside the editor, tab replaces the
        editor area with the pane (the two buttons carry the switch)."""
        mode = self._preview_mode
        self.preview_pane.set_tab_mode(mode == "tab")
        if mode == "off":
            self.preview_pane.setVisible(False)
            self.editor_stack.setVisible(True)
            self.preview_show_button.setVisible(False)
        elif mode == "side":
            self.preview_pane.setVisible(True)
            self.editor_stack.setVisible(True)
            self.preview_show_button.setVisible(False)
        else:
            self.preview_show_button.setVisible(True)
            self._show_preview_pane()

    def _show_preview_pane(self):
        """The switch mode's way to the pane: the editor area gives its
        place to the preview until the pane's own button hands it
        back."""
        if self._preview_mode != "tab":
            return
        self.editor_stack.setVisible(False)
        self.preview_pane.setVisible(True)
        widget = self._current_editor()
        if widget is not None and self._index is not None:
            self._run_preview_update(widget)

    def _show_editor_pane(self):
        """The pane's 本文へ button: the editor area comes back, the
        mode stays on the switch (the button above returns to the
        pane)."""
        if self._preview_mode != "tab":
            return
        self.preview_pane.setVisible(False)
        self.editor_stack.setVisible(True)

    def _schedule_preview(self, widget):
        """The debounced auto update: the pure judgment decides when
        the timer fires (the clock rides the timer only)."""
        if self._preview_mode == "off" or widget is None:
            return
        self._preview_last_ms = int(time.monotonic() * 1000)
        self._preview_timer.start(PREVIEW_DEBOUNCE_MS)

    def _on_preview_timeout(self):
        now_ms = int(time.monotonic() * 1000)
        if not editor.debounce_due(now_ms, self._preview_last_ms,
                                   PREVIEW_DEBOUNCE_MS):
            self._preview_timer.start(PREVIEW_DEBOUNCE_MS)
            return
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        if len(widget.toPlainText()) > PREVIEW_AUTO_LIMIT_CHARS:
            # the auto update stops: the pane keeps its last rendering
            # and the reason rides the one-line notice
            self.preview_pane.set_notice(
                self._("editor_preview_manual_notice"))
            return
        self._run_preview_update(widget)

    def _on_preview_manual_refresh(self):
        """The pane's 更新 button: the one lane that renders regardless
        of the size (the reason the notice names)."""
        widget = self._current_editor()
        if widget is not None and self._index is not None:
            self._run_preview_update(widget)

    def _run_preview_update(self, widget):
        """One preview render: the link states resolve here (the same
        serialized index use the side panel runs), the html comes back
        from the worker thread."""
        if widget is None or self._index is None:
            return
        text = widget.toPlainText()
        link_states = self._index.resolve_note(widget.relpath, text)
        widget.link_states = link_states
        # v2.23.0: the footnote draw choice rides the preview too - the
        # pane shows the engine's own footnote HTML
        footnotes = bool(getattr(self, "html_footnotes_cb", None)
                         is not None
                         and self.html_footnotes_cb.isChecked())
        # v2.24.0: the dark appearance rides the engine's own theme
        # word - the light render hands no word at all
        theme = editor.preview_dark_word() if self._scheme == "dark" \
            else None
        # v2.41.0: the math choice rides both surfaces - the offline
        # viewer carries the MathML pass, the MathML-less surface keeps
        # the Unicode pass only (the converted formulas show as their
        # own characters on both)
        self._start_preview_worker(
            PreviewWorker(widget.relpath, text, link_states,
                          math=self._preview_math,
                          footnotes=footnotes,
                          theme=theme,
                          lang=self._lang,
                          scale=self.preview_pane.devicePixelRatioF(),
                          math_unicode_only=not
                          self.preview_pane.renders_math()))

    def _start_preview_worker(self, worker):
        """One render at a time, the index thread's guard (a still
        running thread is stopped and waited for instead of dropping
        the new job silently)."""
        try:
            running = self._preview_thread is not None \
                and self._preview_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            # 2.41.0 (run 51325215719): the new render is never dropped
            # silently - the old lane's stop waits in slices and re-
            # issues the quit each slice, so the new render starts as
            # soon as the old one returns, however long the loaded
            # runner made the old lane's exit take.  The wait was one
            # 5-second call before: a lane that ran past it silently
            # swallowed the request that followed, and the pane then
            # kept the previous rendering with nothing pending.
            for _ in range(12):
                self._preview_thread.quit()
                if self._preview_thread.wait(5000):
                    running = False
                    break
            if running:
                return  # the lane is past rescue - nothing queued
        self._preview_thread = QThread(self)
        self._preview_worker = worker
        worker.moveToThread(self._preview_thread)
        self._preview_thread.started.connect(worker.run)
        worker.finished.connect(self._on_preview_finished)
        worker.failed.connect(self._on_preview_failed)
        worker.finished.connect(self._preview_thread.quit)
        worker.failed.connect(self._preview_thread.quit)
        self._preview_thread.finished.connect(self._preview_thread.deleteLater)
        self._preview_thread.start()

    def _on_preview_finished(self, payload):
        _relpath, text, out, _ident = payload
        widget = self._current_editor()
        if widget is None or widget.read_only_note:
            return
        if widget.toPlainText() != text:
            # a newer edit outran the render - the debounce follows up
            self._schedule_preview(widget)
            return
        self.preview_pane.set_result(out)
        self.preview_pane.set_notice("")

    def _on_preview_failed(self, message):
        self._set_status(
            self._("editor_preview_error", error=message))

    def _on_preview_link(self, entry):
        """A resolved link clicked in the preview: the same navigation
        path the editor's click and menu run."""
        widget = self._current_editor()
        if widget is None:
            return
        self.navigate_link(widget, entry.get("target"),
                           entry.get("state", STATE_RESOLVED),
                           entry.get("candidates"))

    def _on_preview_list_requested(self, kind, index):
        """A preview note row clicked (2.41.0): the save line writes
        its figure's SVG (the place is picked, an existing file asks
        before the overwrite), the two list kinds open the one list -
        the kinds' own names and the note lines, a click reveals the
        line in the editor.  The lists carry no body text and no
        formula bodies."""
        if kind == "save":
            self._save_preview_svg(index)
            return
        if kind == "diagrams":
            record = next((r for r in self.preview_pane._diagrams
                           if int(r.get("index") or 0) == int(index)),
                          None)
            rows = diagrams_model.note_rows(record, self._lang)
            title = self._("diagram_list_title")
        else:
            rows = diagrams_model.math_note_rows(
                self.preview_pane._math_notes, self._lang)
            title = self._("math_list_title")
        self._preview_list_dialog = _PreviewListDialog(
            title, rows, self._, self)
        self._preview_list_dialog.item_picked.connect(self.reveal_line)
        self._preview_list_dialog.show()

    def _save_preview_svg(self, index):
        """The save line's own flow: the figure's colored SVG (the
        bytes the picture shows) to the picked place - an existing
        file asks before the overwrite, the vault is never written.
        The write itself rides the module-level helper (the page's own
        sources never write - the same rule the notes and the drafts
        follow)."""
        from PySide6.QtWidgets import QFileDialog
        svg = self.preview_pane.diagram_svg(index)
        if not svg:
            return
        path, _filter = QFileDialog.getSaveFileName(
            self, self._("diagram_save_svg"),
            "diagram-%d.svg" % int(index), "SVG (*.svg)")
        if not path:
            return
        if _write_svg_file(path, svg):
            return
        self._set_status(self._("diagram_save_failed"))

    # ------------------------------------------------------------------
    # 2.10.0: the link navigation (the editor click, the context menu
    # and the preview anchor share the one path)
    # ------------------------------------------------------------------

    def _link_at(self, widget, cursor):
        """``(target, state, candidates)`` for the link under
        ``cursor``, or ``None``.  The line's state rows are consumed in
        occurrence order - the mapping matches the renderer's."""
        line_no = cursor.blockNumber() + 1
        col = cursor.columnNumber()
        hits = editor.line_wikilinks(cursor.block().text())
        for index, (start, end, target) in enumerate(hits):
            if not (start <= col <= end):
                continue
            states = getattr(widget, "link_states", None)
            if states is None and self._index is not None:
                states = self._index.resolve_note(widget.relpath,
                                                  widget.toPlainText())
                widget.link_states = states
            queue = editor.line_link_states(states, line_no) \
                if states is not None else {}
            prior = sum(1 for s2, _e2, t2 in hits[:index]
                        if t2 == target)
            entries = queue.get(target) or []
            if prior < len(entries):
                state, candidates = entries[prior]
            else:
                state, candidates = STATE_RESOLVED, None
            return (target, state, candidates)
        return None

    def open_link_at(self, widget, cursor):
        """The Ctrl/Cmd+click lane: True when the cursor sat on a link
        and the navigation ran."""
        link = self._link_at(widget, cursor)
        if link is None:
            return False
        self.navigate_link(widget, *link)
        return True

    def link_menu_actions(self, widget, cursor):
        """The link actions of the editor's context menu: リンク先へ移動,
        and for a link nothing resolves 新しいノートとして作る instead
        (the standard menu keeps every entry it had)."""
        link = self._link_at(widget, cursor)
        if link is None:
            return []
        target, state, _candidates = link
        label = self._("editor_create_missing") if state == STATE_BROKEN \
            else self._("editor_goto_link")
        action = QAction(label, self)

        def _run(_checked=False, link=link):
            self.navigate_link(widget, *link)

        action.triggered.connect(_run)
        return [action]

    def navigate_link(self, widget, target, state, candidates=None):
        """The one navigation path: a resolved link opens its note (a
        fragment moves to the heading), an ambiguous link asks with the
        candidate paths, a broken link offers the new note, a note that
        exists without its heading opens (the engine's words name the
        states - nothing here re-decides)."""
        if state == STATE_BROKEN:
            self._create_note_from_link(target)
            return
        if state == STATE_AMBIGUOUS:
            paths = list(candidates or [])
            if not paths and self._index is not None:
                _path, paths = editor.resolve_link_target(
                    target, self._index.note_paths())
            if paths:
                chosen = self._prompt_ambiguous(paths)
                if chosen:
                    self.open_note_relpath(chosen)
            return
        if self._index is None:
            return
        path, ambiguous = editor.resolve_link_target(
            target, self._index.note_paths())
        if path is None:
            if ambiguous:
                chosen = self._prompt_ambiguous(ambiguous)
                if chosen:
                    self.open_note_relpath(chosen)
            else:
                self._set_status(self._("editor_link_target_missing",
                                        target=target))
            return
        self.open_note_relpath(path)
        fragment = str(target).partition("#")[2].strip()
        if not fragment:
            return
        opened = None
        for i in range(self.tabs.count()):
            if self.tabs.widget(i).relpath == path:
                opened = self.tabs.widget(i)
                break
        if opened is None:
            return
        for line_no, display in editor.heading_rows(opened.toPlainText()):
            if display == fragment:
                self._move_to_line(opened, line_no)
                return
        self._set_status(self._("editor_fragment_missing", name=fragment))

    def _create_note_from_link(self, target):
        """新しいノートとして作る: the link's name rides the engine's
        create_note verdicts (the same flow the 新規ノート button
        runs), then the tree rebuilds and the tab opens."""
        if self._vault is None:
            self._set_status(self._("editor_vault_missing"))
            return
        name = str(target).partition("#")[0].strip()
        if not name:
            return
        relpath = editor.complete_note_suffix(name)
        res = sieve_notes.create_note(self._vault, relpath, "")
        if res.get("error") is not None:
            self._set_status(
                self._("editor_open_error", error=res["error"]))
            return
        result = res.get("result")
        if result == "saved":
            self.rebuild_index()
            self.open_note_relpath(res.get("path") or relpath)
        elif result == "exists":
            self._set_status(self._("editor_new_note_exists"))
        elif result == "invalid_name":
            reason = res.get("reason")
            key = "editor_name_error_" + str(reason)
            self._set_status(
                self._(key) if self._has_key(key)
                else f"invalid_name: {reason}")
        elif result == "read_only":
            reason = res.get("reason")
            self._set_status(self._(editor.read_only_reason_key(reason))
                             if reason else
                             self._("editor_save_read_only_result"))

    def _prompt_ambiguous(self, paths):
        """The ambiguous picker: the candidate paths, one row each, the
        chosen one back.  The tests replace this one method (no modal
        exec inside a tested flow)."""
        dialog = QDialog(self)
        dialog.setWindowTitle(self._("editor_choose_note_title"))
        layout = QVBoxLayout(dialog)
        label = QLabel(self._("editor_choose_note_text"))
        layout.addWidget(label)
        listw = QListWidget(dialog)
        for path in paths:
            listw.addItem(QListWidgetItem(path))
        if paths:
            listw.setCurrentRow(0)
        layout.addWidget(listw)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()
        if dialog.result() != QDialog.DialogCode.Accepted:
            return None
        item = listw.currentItem()
        return item.text() if item is not None else None

    def _note_text_for_headings(self, relpath):
        """The saved text of another note (the heading candidates of
        the ``[[name#`` completion): the engine's open_note reads it,
        the cache rides the file's own stat, a note that cannot open
        contributes no candidates."""
        try:
            stat = (Path(self._vault) / relpath).stat()
            key = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            return ""
        hit = self._heading_cache.get(relpath)
        if hit is not None and hit[0] == key:
            return hit[1]
        opened = sieve_notes.open_note(self._vault, relpath)
        text = opened.get("text") or "" \
            if opened.get("error") is None else ""
        self._heading_cache[relpath] = (key, text)
        return text

    # ------------------------------------------------------------------
    # 2.12.0: the note rename (plan / execute / undo) and the HTML
    # export.  Every engine call leaves the UI thread (RenameWorker);
    # every write is the engine's own; the undo log lives in the tray's
    # store folder, never in the vault; the panels show on their
    # button only.
    # ------------------------------------------------------------------

    def _build_rename_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(self._("editor_rename_name_label")))
        self.rename_edit = QLineEdit()
        self.rename_edit.setPlaceholderText(
            self._("editor_rename_name_placeholder"))
        self.rename_edit.textChanged.connect(self._on_rename_text_changed)
        row.addWidget(self.rename_edit, stretch=1)
        self.rename_preview_button = QPushButton(
            self._("editor_rename_preview_button"))
        self.rename_preview_button.setEnabled(False)
        self.rename_preview_button.clicked.connect(self.run_rename_preview)
        row.addWidget(self.rename_preview_button)
        self.rename_execute_button = QPushButton(
            self._("editor_rename_execute_button"))
        self.rename_execute_button.setEnabled(False)
        self.rename_execute_button.clicked.connect(self.run_rename_execute)
        row.addWidget(self.rename_execute_button)
        self.rename_undo_button = QPushButton(
            self._("editor_rename_undo_button"))
        self.rename_undo_button.clicked.connect(self.run_rename_undo)
        row.addWidget(self.rename_undo_button)
        layout.addLayout(row)

        self.rename_plan_label = QLabel(self._("editor_rename_plan_title"))
        layout.addWidget(self.rename_plan_label)
        self.rename_totals_table = QTableWidget(0, 2)
        self.rename_totals_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.rename_totals_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.rename_totals_table.setVisible(False)
        layout.addWidget(self.rename_totals_table)
        self.rename_moves_table = QTableWidget(0, 2)
        self.rename_moves_table.setHorizontalHeaderLabels([
            self._("editor_rename_col_from"),
            self._("editor_rename_col_to")])
        self.rename_moves_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.rename_moves_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.rename_moves_table.setVisible(False)
        layout.addWidget(self.rename_moves_table)
        self.rename_rewrites_table = QTableWidget(0, 2)
        self.rename_rewrites_table.setHorizontalHeaderLabels([
            self._("notes_col_note"), self._("notes_col_line")])
        self.rename_rewrites_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.rename_rewrites_table.setEditTriggers(
            QTableWidget.NoEditTriggers)
        self.rename_rewrites_table.setVisible(False)
        layout.addWidget(self.rename_rewrites_table)
        self.rename_status_label = QLabel("")
        self.rename_status_label.setWordWrap(True)
        layout.addWidget(self.rename_status_label)
        panel.setVisible(False)
        self.rename_panel = panel
        self._rename_plan = None
        self._rename_thread = None
        self._rename_worker = None
        return panel

    def _build_export_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(self._("editor_html_folder_label")))
        self.html_dir_edit = QLineEdit()
        self.html_dir_edit.setReadOnly(True)
        row.addWidget(self.html_dir_edit, stretch=1)
        self.html_dir_button = QPushButton(self._("browse_folder"))
        icons.attach(self.html_dir_button, "open")
        self.html_dir_button.clicked.connect(self.choose_export_folder)
        row.addWidget(self.html_dir_button)
        self.html_alias_cb = QCheckBox(self._("editor_html_alias_cb"))
        row.addWidget(self.html_alias_cb)
        # v2.15.0: the two math/toc choices (both default off - the
        # engine's own defaults keep the output byte-identical)
        self.html_math_cb = QCheckBox(self._("editor_html_math_cb"))
        row.addWidget(self.html_math_cb)
        self.html_toc_cb = QCheckBox(self._("editor_html_toc_cb"))
        row.addWidget(self.html_toc_cb)
        # v2.16.0: the note-embed expansion (default off - the engine's
        # own default keeps the output byte-identical; on carries
        # embeds='expand' to the export and the browser check)
        self.html_embeds_cb = QCheckBox(self._("editor_html_embeds_cb"))
        row.addWidget(self.html_embeds_cb)
        # v2.23.0: the footnote draw choice (default off - the engine's
        # own default keeps the output byte-identical; on carries the
        # engine's own draw word, read from the engine's
        # EXPORT_FOOTNOTES, to the export, the browser check and the
        # in-app preview).  The choice rides the settings.
        self.html_footnotes_cb = QCheckBox(self._("footnotes_draw_cb"))
        self.html_footnotes_cb.setToolTip(self._("footnotes_draw_tooltip"))
        row.addWidget(self.html_footnotes_cb)
        # v2.41.0: the diagram draw choice (default on - the request's
        # own default; on carries diagrams=True, off hands no argument
        # and the engine's own default keeps the plain run's bytes).
        # The choice rides the settings and carries to the export, the
        # browser check and the status rows.
        self.html_diagrams_cb = QCheckBox(self._("diagram_export_cb"))
        self.html_diagrams_cb.setToolTip(self._("diagram_export_tooltip"))
        row.addWidget(self.html_diagrams_cb)
        # v2.18.0: the theme and the alias resolution (the theme words
        # ride the engine's own EXPORT_THEMES, the display names the
        # per-word keys; both start on the engine's own default and
        # both ride the settings; the browser check carries the same
        # choices the export does)
        self.html_theme_combo = QComboBox()
        for w in export_html_model.theme_words():
            self.html_theme_combo.addItem(
                self._(export_html_model.theme_key(w)), w)
        self.html_theme_combo.setToolTip(self._("export_theme_tooltip"))
        row.addWidget(QLabel(self._("export_theme_label")))
        row.addWidget(self.html_theme_combo)
        self.html_aliases_cb = QCheckBox(self._("aliases_resolve_cb"))
        self.html_aliases_cb.setToolTip(self._("aliases_resolve_tooltip"))
        row.addWidget(self.html_aliases_cb)
        # v2.27.0: the color-coding, the paper and the orientation
        # choices (the engine's own EXPORT_HIGHLIGHT / EXPORT_PAPER /
        # EXPORT_ORIENTATION word lists; the color-coding combo starts
        # on the engine's own default, the paper and the orientation
        # combos on their unspecified entry - every default hands the
        # engine no argument at all).  All three ride the settings and
        # carry to the export, the browser check and the status rows.
        self.html_highlight_combo = QComboBox()
        for w in export_html_model.highlight_words():
            self.html_highlight_combo.addItem(
                self._(export_html_model.highlight_key(w)), w)
        self.html_paper_combo = QComboBox()
        self.html_paper_combo.addItem(
            self._("export_paper_unspecified"), None)
        for w in export_html_model.paper_words():
            self.html_paper_combo.addItem(
                self._(export_html_model.paper_key(w)), w)
        self.html_orientation_combo = QComboBox()
        self.html_orientation_combo.addItem(
            self._("export_orientation_unspecified"), None)
        for w in export_html_model.orientation_words():
            self.html_orientation_combo.addItem(
                self._(export_html_model.orientation_key(w)), w)
        self.html_margin_combo = QComboBox()
        self.html_margin_combo.addItem(
            self._("export_margin_unspecified"), None)
        for w in export_html_model.margin_words():
            self.html_margin_combo.addItem(
                self._(export_html_model.margin_key(w)), w)
        row2 = QHBoxLayout()
        row2.addWidget(QLabel(self._("export_highlight_label")))
        row2.addWidget(self.html_highlight_combo)
        row2.addWidget(QLabel(self._("export_paper_label")))
        row2.addWidget(self.html_paper_combo)
        row2.addWidget(QLabel(self._("export_orientation_label")))
        row2.addWidget(self.html_orientation_combo)
        row2.addWidget(QLabel(self._("export_margin_label")))
        row2.addWidget(self.html_margin_combo)
        row2.addStretch(1)
        layout.addLayout(row2)
        self._restore_theme_combo(self.html_theme_combo,
                                  "editor_html_theme")
        self.html_aliases_cb.setChecked(
            self._stored_flag("editor_html_aliases"))
        self.html_footnotes_cb.setChecked(
            self._stored_flag("editor_html_footnotes"))
        self.html_diagrams_cb.setChecked(
            self._stored_flag_on("editor_html_diagrams"))
        self._restore_word_combo(self.html_highlight_combo,
                                 "editor_html_highlight",
                                 export_html_model.highlight_default_word())
        self._restore_optional_combo(self.html_paper_combo,
                                     "editor_html_paper")
        self._restore_optional_combo(self.html_orientation_combo,
                                     "editor_html_orientation")
        self._restore_optional_combo(self.html_margin_combo,
                                     "editor_html_margin")
        self.html_theme_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(self.html_theme_combo,
                                              "editor_html_theme"))
        self.html_aliases_cb.toggled.connect(
            lambda on: self._store_flag("editor_html_aliases", on))
        self.html_footnotes_cb.toggled.connect(
            lambda on: self._store_flag("editor_html_footnotes", on))
        self.html_diagrams_cb.toggled.connect(
            lambda on: self._store_flag("editor_html_diagrams", on))
        self.html_highlight_combo.currentIndexChanged.connect(
            lambda _i: self._store_combo_word(self.html_highlight_combo,
                                              "editor_html_highlight"))
        self.html_paper_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(self.html_paper_combo,
                                                  "editor_html_paper"))
        self.html_orientation_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(
                self.html_orientation_combo, "editor_html_orientation"))
        self.html_margin_combo.currentIndexChanged.connect(
            lambda _i: self._store_optional_combo(
                self.html_margin_combo, "editor_html_margin"))
        self.html_export_button = QPushButton(
            self._("editor_html_export_button"))
        self.html_export_button.setEnabled(False)
        self.html_export_button.clicked.connect(self.run_html_export)
        row.addWidget(self.html_export_button)
        self.html_open_button = QPushButton(
            self._("editor_html_open_button"))
        self.html_open_button.setToolTip(self._("editor_html_open_tooltip"))
        self.html_open_button.setEnabled(False)
        self.html_open_button.clicked.connect(self.open_exported_html)
        row.addWidget(self.html_open_button)
        # v2.15.0: the browser check, next to the open button - the
        # saved note renders to one MathML HTML file in the tray's own
        # store and the default browser opens it, on this click only
        self.html_browser_button = QPushButton(
            self._("editor_html_browser_button"))
        self.html_browser_button.setToolTip(
            self._("editor_html_browser_tooltip"))
        self.html_browser_button.clicked.connect(self.run_browser_check)
        row.addWidget(self.html_browser_button)
        layout.addLayout(row)
        self.html_unsaved_hint = QLabel(self._("editor_html_unsaved_hint"))
        self.html_unsaved_hint.setWordWrap(True)
        self.html_unsaved_hint.setVisible(False)
        layout.addWidget(self.html_unsaved_hint)
        self.html_status_label = QLabel("")
        self.html_status_label.setWordWrap(True)
        layout.addWidget(self.html_status_label)
        panel.setVisible(False)
        self.export_panel = panel
        self._html_dir = None
        self._html_export_path = None
        self._browser_check_out = None
        self._html_thread = None
        self._html_worker = None
        return panel

    # ------------------------------------------------------------------
    # the stored choices of the export panel (the editor page's way:
    # "1" / "0" for the flags, the engine's own word for the theme; a
    # missing key reads as the engine's own default)
    # ------------------------------------------------------------------

    def _stored_flag(self, key):
        if self.storage is None:
            return False
        try:
            return self.storage.get_setting(key) == "1"
        except Exception:
            return False

    def _stored_flag_on(self, key):
        """The flag whose own default is on (a missing key reads on -
        the 2.41.0 diagram choice's own shape)."""
        if self.storage is None:
            return True
        try:
            return self.storage.get_setting(key) != "0"
        except Exception:
            return True

    def _store_flag(self, key, on):
        if self.storage is not None:
            self.storage.set_setting(key, "1" if on else "0")

    def _restore_theme_combo(self, combo, key):
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = export_html_model.theme_default_word()
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _restore_word_combo(self, combo, key, default_word):
        """The combo whose items all carry the engine's own words: the
        stored word rides back when it is one of the items, the
        engine's own default word otherwise (the plain run)."""
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word not in words:
            word = default_word
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _restore_optional_combo(self, combo, key):
        """The combo whose first item is the unspecified entry (the
        data None): the stored word rides back when it is one of the
        items, the unspecified entry otherwise."""
        if self.storage is None:
            return
        try:
            word = self.storage.get_setting(key) or None
        except Exception:
            word = None
        words = [combo.itemData(i) for i in range(combo.count())]
        if word in words:
            combo.setCurrentIndex(words.index(word))

    def _store_optional_combo(self, combo, key):
        """The unspecified entry stores as the empty value (a missing
        key reads the same way) - the choice rides the settings only
        when a word is picked."""
        if self.storage is not None:
            word = combo.currentData()
            self.storage.set_setting(key, str(word) if word else "")

    def _store_combo_word(self, combo, key):
        if self.storage is not None:
            word = combo.currentData()
            if word is not None:
                self.storage.set_setting(key, str(word))

    def _build_convert_panel(self):
        """The 2.13.0 conversion panel: the two conversion buttons
        (both stay enabled - the engine's judgement names the current
        shape), the result table, the converted text and the
        save-as-new row."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.convert_to_outline_button = QPushButton(
            self._("editor_convert_to_outline_button"))
        self.convert_to_outline_button.setEnabled(False)
        self.convert_to_outline_button.clicked.connect(
            lambda: self.run_convert("outline"))
        self.convert_to_document_button = QPushButton(
            self._("editor_convert_to_document_button"))
        self.convert_to_document_button.setEnabled(False)
        self.convert_to_document_button.clicked.connect(
            lambda: self.run_convert("document"))
        row.addWidget(self.convert_to_outline_button)
        row.addWidget(self.convert_to_document_button)
        row.addStretch(1)
        self.convert_shape_label = QLabel("")
        self.convert_shape_label.setWordWrap(True)
        row.addWidget(self.convert_shape_label, stretch=1)
        layout.addLayout(row)
        self.convert_direction_label = QLabel("")
        self.convert_direction_label.setWordWrap(True)
        layout.addWidget(self.convert_direction_label)
        layout.addWidget(QLabel(
            self._("editor_convert_section_kept_shape")))
        self.convert_table = QTableWidget(0, 2)
        self.convert_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.convert_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.convert_table.setSelectionBehavior(
            QTableWidget.SelectRows)
        self.convert_table.setMaximumHeight(180)
        layout.addWidget(self.convert_table)
        self.convert_roundtrip_label = QLabel("")
        self.convert_roundtrip_label.setWordWrap(True)
        layout.addWidget(self.convert_roundtrip_label)
        layout.addWidget(QLabel(self._("editor_convert_output_label")))
        self.convert_output = QPlainTextEdit()
        self.convert_output.setReadOnly(True)
        self.convert_output.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.convert_output.setPlaceholderText(
            self._("editor_convert_output_placeholder"))
        self.convert_output.setMaximumHeight(160)
        layout.addWidget(self.convert_output)
        save_row = QHBoxLayout()
        save_row.addWidget(QLabel(
            self._("editor_convert_save_name_label")))
        self.convert_save_name_edit = QLineEdit()
        save_row.addWidget(self.convert_save_name_edit, stretch=1)
        self.convert_save_button = QPushButton(
            self._("editor_convert_save_button"))
        self.convert_save_button.setToolTip(
            self._("editor_convert_save_tooltip"))
        self.convert_save_button.setEnabled(False)
        self.convert_save_button.clicked.connect(self.save_convert)
        save_row.addWidget(self.convert_save_button)
        self.convert_open_new_cb = QCheckBox(
            self._("editor_convert_open_new_cb"))
        save_row.addWidget(self.convert_open_new_cb)
        layout.addLayout(save_row)
        self.convert_status_label = QLabel("")
        self.convert_status_label.setWordWrap(True)
        layout.addWidget(self.convert_status_label)
        panel.setVisible(False)
        self.convert_panel = panel
        self._convert_result = None
        self._convert_to = None
        self._convert_thread = None
        self._convert_worker = None
        return panel

    def _toggle_rename_panel(self):
        widget = self._current_editor()
        if widget is None:
            return
        show = self.rename_panel.isHidden()
        self.rename_panel.setVisible(show)
        if show:
            self.export_panel.setVisible(False)
            self.convert_panel.setVisible(False)
            self._reset_rename_panel()

    def _toggle_export_panel(self):
        widget = self._current_editor()
        if widget is None:
            return
        show = self.export_panel.isHidden()
        self.export_panel.setVisible(show)
        if show:
            self.rename_panel.setVisible(False)
            self.convert_panel.setVisible(False)
            self.html_unsaved_hint.setVisible(
                widget.document().isModified() and not widget.read_only_note)

    def _reset_rename_panel(self):
        widget = self._current_editor()
        name = widget.relpath.rsplit("/", 1)[-1]
        if name.endswith(".md"):
            name = name[:-3]
        self.rename_edit.setText(name)
        self._rename_plan = None
        self.rename_execute_button.setEnabled(False)
        self.rename_preview_button.setEnabled(bool(name.strip()))
        self._clear_rename_tables()
        self.rename_status_label.setText("")

    def _clear_rename_tables(self):
        for table in (self.rename_totals_table, self.rename_moves_table,
                      self.rename_rewrites_table):
            table.setRowCount(0)
            table.setVisible(False)

    def _fill_pairs(self, table, rows):
        """The two-column (display name, verbatim value) fill, the
        notes page's pairs shape."""
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            item_cell = QTableWidgetItem(self._(key))
            value_cell = QTableWidgetItem(str(value))
            item_cell.setFlags(item_cell.flags()
                               & ~Qt.ItemFlag.ItemIsEditable)
            value_cell.setFlags(value_cell.flags()
                                & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, item_cell)
            table.setItem(r, 1, value_cell)

    def _start_rename_worker(self, worker):
        """One rename-lane job at a time (the index worker's guard:
        the winding-down thread is stopped and waited for)."""
        try:
            running = self._rename_thread is not None \
                and self._rename_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._rename_thread.quit()
            if not self._rename_thread.wait(5000):
                return False
        self._rename_thread = QThread(self)
        self._rename_worker = worker
        worker.moveToThread(self._rename_thread)
        self._rename_thread.started.connect(worker.run)
        worker.progress.connect(lambda _step: self._set_status(
            self._("editor_preparing")))
        worker.finished.connect(self._on_rename_job_finished)
        worker.failed.connect(self._on_rename_job_failed)
        worker.finished.connect(self._rename_thread.quit)
        worker.failed.connect(self._rename_thread.quit)
        self._rename_thread.finished.connect(self._rename_thread.deleteLater)
        self._rename_thread.start()
        return True

    def _start_html_worker(self, worker):
        try:
            running = self._html_thread is not None \
                and self._html_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._html_thread.quit()
            if not self._html_thread.wait(5000):
                return False
        self._html_thread = QThread(self)
        self._html_worker = worker
        worker.moveToThread(self._html_thread)
        self._html_thread.started.connect(worker.run)
        worker.progress.connect(lambda _step: self._set_status(
            self._("editor_preparing")))
        worker.finished.connect(self._on_html_export_finished)
        worker.failed.connect(self._on_html_export_failed)
        worker.finished.connect(self._html_thread.quit)
        worker.failed.connect(self._html_thread.quit)
        self._html_thread.finished.connect(self._html_thread.deleteLater)
        self._html_thread.start()
        return True

    def _on_rename_job_failed(self, message):
        self._set_rename_buttons_enabled(True)
        self._set_status(self._("editor_index_error", error=message))

    def _on_html_export_failed(self, message):
        self.html_export_button.setEnabled(True)
        self.html_browser_button.setEnabled(True)
        self._set_status(self._("editor_index_error", error=message))

    def _set_rename_buttons_enabled(self, on):
        self.rename_preview_button.setEnabled(
            on and bool(self.rename_edit.text().strip()))
        self.rename_execute_button.setEnabled(
            on and self._rename_plan is not None)
        self.rename_undo_button.setEnabled(on)

    def _on_rename_text_changed(self, _text):
        # an empty name cannot even ask for the preview; new typing
        # voids the plan the execute button holds
        self._rename_plan = None
        self.rename_execute_button.setEnabled(False)
        self.rename_preview_button.setEnabled(
            bool(self.rename_edit.text().strip()))

    def run_rename_preview(self):
        widget = self._current_editor()
        if widget is None:
            return
        name = rename_model.with_md_extension(self.rename_edit.text())
        if not name:
            return
        self._set_rename_buttons_enabled(False)
        started = self._start_rename_worker(RenameWorker(
            self._vault, "preview", path=widget.relpath, new_name=name))
        if not started:
            self._set_rename_buttons_enabled(True)

    def _on_rename_job_finished(self, payload):
        job, result = payload
        if job == "preview":
            self._on_rename_preview_done(result)
        elif job == "execute":
            self._on_rename_execute_done(result)
        elif job == "undo":
            self._on_rename_undo_done(result)

    def _show_rename_error(self, result):
        word = str(result.get("error"))
        reason = result.get("reason")
        if word == "invalid_name" and reason is not None:
            self.rename_status_label.setText(self._(
                rename_model.rename_error_guidance_key(word),
                reason=self._(rename_model.rename_reason_key(reason))))
        else:
            self.rename_status_label.setText(self._(
                rename_model.rename_error_guidance_key(word)))

    def _on_rename_preview_done(self, result):
        self._rename_plan = None
        self._set_rename_buttons_enabled(True)
        self._clear_rename_tables()
        if result.get("error") is not None:
            self._show_rename_error(result)
            return
        plan = rename_model.rename_plan_rows(result)
        self._rename_plan = result
        self._fill_pairs(self.rename_totals_table, plan["totals"])
        self.rename_totals_table.setVisible(True)
        moves = plan["moves"]
        self.rename_moves_table.setRowCount(len(moves))
        for r, move in enumerate(moves):
            for c, value in enumerate((move["from"], move["to"])):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.rename_moves_table.setItem(r, c, cell)
        self.rename_moves_table.setVisible(True)
        rewrites = plan["rewrites"]
        self.rename_rewrites_table.setRowCount(len(rewrites))
        for r, row in enumerate(rewrites):
            for c, value in enumerate((row["path"], str(row["line"]))):
                cell = QTableWidgetItem(str(value))
                cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.rename_rewrites_table.setItem(r, c, cell)
        self.rename_rewrites_table.setVisible(True)
        self.rename_status_label.setText(
            self._("editor_rename_status_planned"))
        self.rename_execute_button.setEnabled(True)

    def _open_note_editors(self):
        return [self.tabs.widget(i) for i in range(self.tabs.count())
                if isinstance(self.tabs.widget(i), _NoteEditor)]

    def run_rename_execute(self):
        widget = self._current_editor()
        plan = self._rename_plan
        if widget is None or plan is None:
            return
        # the unsaved guard: an open note with unsaved changes inside
        # the rename's reach (the moved note and every rewritten note)
        # stops the execution before anything is written
        affected = {plan["path"], plan.get("new_path")}
        affected.update(r["path"] for r in plan.get("rewrites", []))
        dirty = [w.relpath for w in self._open_note_editors()
                 if w.relpath in affected
                 and w.document().isModified() and not w.read_only_note]
        if dirty:
            self.rename_status_label.setText(
                self._("editor_rename_unsaved_block"))
            return
        name = rename_model.with_md_extension(self.rename_edit.text())
        if not name:
            return
        self._set_rename_buttons_enabled(False)
        # the undo log's name: one execution, one log, sortable by
        # name - the store folder is the tray's own, outside every
        # vault
        stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime()) \
            + f"{time.monotonic_ns() % 1000000:06d}"
        log_path = rename_model.rename_log_path(self._settings_dir, stamp)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        started = self._start_rename_worker(RenameWorker(
            self._vault, "execute", path=plan["path"], new_name=name,
            undo_log_path=str(log_path)))
        if not started:
            self._set_rename_buttons_enabled(True)

    def _on_rename_execute_done(self, result):
        self._rename_plan = None
        if result.get("error") is not None:
            self._set_rename_buttons_enabled(True)
            self._show_rename_error(result)
            return
        # the store keeps the newest twenty logs; the rest go
        rename_model.prune_rename_logs(
            Path(self._settings_dir) / rename_model.RENAME_LOGS_DIR_NAME)
        gone = {result["path"]}
        reloaded = ({result.get("new_path")}
                    | {r["path"] for r in result.get("rewrites", [])}) \
            - gone
        self._refresh_after_vault_change(gone, reloaded,
                                         reopen=result.get("new_path"))
        self.rename_status_label.setText(
            self._("editor_rename_status_executed"))
        self._set_rename_buttons_enabled(True)

    def run_rename_undo(self):
        log = rename_model.newest_rename_log(
            Path(self._settings_dir) / rename_model.RENAME_LOGS_DIR_NAME)
        if log is None:
            self.rename_status_label.setText(
                self._("editor_rename_no_log"))
            return
        self._set_rename_buttons_enabled(False)
        started = self._start_rename_worker(RenameWorker(
            self._vault, "undo", log_path=str(log)))
        if not started:
            self._set_rename_buttons_enabled(True)

    def _on_rename_undo_done(self, result):
        self._set_rename_buttons_enabled(True)
        if result.get("error") is not None:
            self._show_rename_error(result)
            return
        self._fill_pairs(self.rename_totals_table,
                         rename_model.undo_result_rows(result))
        self.rename_totals_table.setVisible(True)
        gone = {p["path"] for p in result.get("plans", [])
                if p.get("path")}
        reloaded = set(rename_model.undo_affected_paths(result)) - gone
        self._refresh_after_vault_change(gone, reloaded)
        self.rename_status_label.setText(
            self._("editor_rename_undo_status"))

    def _refresh_after_vault_change(self, gone, reloaded, reopen=None):
        """Close the tabs of the files the operation removed (``gone``),
        reload the tabs of the rewritten notes (``reloaded`` - the
        execute guard keeps their buffers clean, the undo reloads the
        clean ones only), reopen ``reopen`` and rebuild the index."""
        for index in range(self.tabs.count() - 1, -1, -1):
            widget = self.tabs.widget(index)
            if not isinstance(widget, _NoteEditor):
                continue
            if widget.relpath in gone:
                self._on_close_tab(index)
            elif widget.relpath in reloaded \
                    and not (widget.document().isModified()
                             and not widget.read_only_note):
                self._reload_tab(widget)
        if reopen:
            self.open_note_relpath(reopen)
        if self._vault is not None:
            self._start_index_worker(EditorIndexWorker(self._vault, "build"))

    def _reload_tab(self, widget):
        """Refresh one open tab from the file on disk (the note was
        rewritten in place; the tab carries no unsaved change)."""
        opened = sieve_notes.open_note(self._vault, widget.relpath)
        if opened.get("error") is not None:
            return
        widget.opened = opened
        widget.sha256 = opened.get("sha256")
        if opened.get("mode") == "read_only":
            widget.setPlainText("")
            widget.setReadOnly(True)
        else:
            widget.setReadOnly(False)
            widget.setPlainText(opened.get("text") or "")
            widget.document().setModified(False)
        widget.change_count = 0
        index = self.tabs.indexOf(widget)
        if index >= 0:
            self.tabs.setTabText(index, self._tab_title(widget))
        self._refresh_highlight(widget)

    def choose_export_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("editor_html_folder_label"),
            str(self._html_dir) if self._html_dir else "")
        if path:
            self._html_dir = Path(path)
            self.html_dir_edit.setText(path)
            self.html_export_button.setEnabled(True)

    def run_html_export(self):
        widget = self._current_editor()
        if widget is None or self._html_dir is None:
            return
        self.html_export_button.setEnabled(False)
        on_exists = "alias" if self.html_alias_cb.isChecked() else "error"
        started = self._start_html_worker(RenameWorker(
            self._vault, "export", note=widget.relpath,
            out_dir=str(self._html_dir), on_exists=on_exists,
            extra=export_html_model.call_args(
                self.html_math_cb.isChecked(),
                self.html_toc_cb.isChecked(),
                self.html_embeds_cb.isChecked(),
                theme=self.html_theme_combo.currentData(),
                aliases=self.html_aliases_cb.isChecked(),
                footnotes=self.html_footnotes_cb.isChecked(),
                diagrams_on=self.html_diagrams_cb.isChecked(),
                highlight=self.html_highlight_combo.currentData(),
                paper=self.html_paper_combo.currentData(),
                orientation=self.html_orientation_combo.currentData(),
                margin=self.html_margin_combo.currentData())))
        if not started:
            self.html_export_button.setEnabled(True)

    def run_browser_check(self):
        """The browser check: the saved note renders to one MathML HTML
        file in the tray's own store (one fixed folder per note,
        reused with overwrite, the vault never written) and the
        default browser opens it - on this click only, never
        automatically.  An unsaved buffer rides the same one-line
        notice as the export: the check writes the saved content."""
        widget = self._current_editor()
        if widget is None:
            return
        self.html_unsaved_hint.setVisible(
            widget.document().isModified() and not widget.read_only_note)
        self.html_browser_button.setEnabled(False)
        check_out = export_html_model.browser_check_note_dir(
            self._settings_dir, widget.relpath)
        self._browser_check_out = check_out
        # v2.16.0: the embeds choice rides the browser check too - the
        # preview matches the export's embed expansion.  v2.18.0: the
        # theme and the alias resolution ride the same choices the
        # export does.  v2.23.0: the footnote draw choice rides the
        # same row - the check shows the drawn footnotes
        extra = export_html_model.call_args(
            True, False, self.html_embeds_cb.isChecked(),
            theme=self.html_theme_combo.currentData(),
            aliases=self.html_aliases_cb.isChecked(),
            footnotes=self.html_footnotes_cb.isChecked(),
            diagrams_on=self.html_diagrams_cb.isChecked(),
            highlight=self.html_highlight_combo.currentData(),
            paper=self.html_paper_combo.currentData(),
            orientation=self.html_orientation_combo.currentData(),
            margin=self.html_margin_combo.currentData())
        started = self._start_html_worker(RenameWorker(
            self._vault, "browser_check", note=widget.relpath,
            out_dir=str(check_out),
            on_exists="overwrite", extra=extra))
        if not started:
            self.html_browser_button.setEnabled(True)

    def _on_html_export_finished(self, payload):
        job, result = payload
        self.html_export_button.setEnabled(True)
        self.html_browser_button.setEnabled(True)
        key, kwargs = rename_model.html_export_status(result)
        text = self._(key, **kwargs)
        # v2.15.0: the math counts ride the status - the engine's own
        # return value, verbatim counts only (a return without the
        # math value, or an all-zero one, adds no line)
        for row_key, count in export_html_model.math_rows(
                result.get("math")):
            text += "\n" + self._(row_key) + ": " + str(count)
        # v2.41.0: the failed-diagram counts ride the status too - the
        # engine's own error words with the counts the covered notes
        # carry (a call without the diagrams choice adds no line)
        for row_key, count in diagrams_model.diagram_rows(
                result.get("diagram_counts")):
            text += "\n" + self._(row_key) + ": " + str(count)
        # v2.16.0: the embed expansion counts ride the status too - the
        # function reads the return as-is, so a return without the
        # embeds value adds no line (the engine 0.25.0 expands the
        # embeds on its own default, so its export_html answer carries
        # the four counts)
        for row_key, count in export_html_model.embed_expand_rows(result):
            text += "\n" + self._(row_key) + ": " + str(count)
        # v2.23.0: the footnote counts ride the status too - only the
        # words the return carries (the engine 0.25.0 draws the
        # footnotes on its own default, so its own answer carries the
        # counts)
        for row_key, count in export_html_model.footnote_rows(
                result.get("footnotes")):
            text += "\n" + self._(row_key) + ": " + str(count)
        # v2.27.0: the color-coding counts ride the status too - the
        # same rows the export tables show (the block count with the
        # languages' own words, the plain count above zero)
        for row_key, value in export_html_model.highlight_rows(
                result.get("highlight"), self._):
            text += "\n" + self._(row_key) + ": " + str(value)
        self.html_status_label.setText(text)
        if job == "browser_check":
            # the check's own click opened the flow: the default
            # browser shows the written file now (the same call the
            # open button rides), the open button stays bound to the
            # folder export's latest file
            if result.get("error") is None and self._browser_check_out:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(
                    str(self._browser_check_out / result["path"])))
            return
        if result.get("error") is None:
            self._html_export_path = self._html_dir / result["path"]
            self.html_open_button.setEnabled(True)
        else:
            self._html_export_path = None
            self.html_open_button.setEnabled(False)

    def open_exported_html(self):
        """Open the exported file with the default app - on this
        click only, never on the export itself."""
        if self._html_export_path is None:
            return
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self._html_export_path)))

    # ------------------------------------------------------------------
    # 2.13.0: the conversion (document <-> outline) on the editor's
    # current content - the original note is never touched
    # ------------------------------------------------------------------

    def _toggle_convert_panel(self):
        widget = self._current_editor()
        if widget is None:
            return
        show = self.convert_panel.isHidden()
        self.convert_panel.setVisible(show)
        if show:
            self.rename_panel.setVisible(False)
            self.export_panel.setVisible(False)
            self._reset_convert_panel()

    def _reset_convert_panel(self):
        widget = self._current_editor()
        if widget is None:
            return
        # the current shape rides the engine's own judgement on the
        # editor's current content (a lightweight pure call: no file
        # is read, nothing is written)
        word = sieve_notes.detect_dialect(widget.toPlainText())
        self.convert_shape_label.setText(self._(
            "editor_convert_shape_value",
            shape=self._(convert_model.dialect_key(word))))
        self.convert_direction_label.setText("")
        self.convert_roundtrip_label.setText("")
        self.convert_table.setRowCount(0)
        self.convert_output.setPlainText("")
        self.convert_status_label.setText("")
        self.convert_save_name_edit.setText("")
        self.convert_save_button.setEnabled(False)
        self._convert_result = None
        has_text = bool(widget.toPlainText().strip())
        self.convert_to_outline_button.setEnabled(has_text)
        self.convert_to_document_button.setEnabled(has_text)

    def run_convert(self, to):
        """The conversion runs on this click only, on the editor's
        current content (a saved file is not touched - the engine call
        is a pure text function), and the round-trip check rides the
        same worker."""
        widget = self._current_editor()
        if widget is None:
            return
        text = widget.toPlainText()
        if not text.strip():
            return
        self.convert_to_outline_button.setEnabled(False)
        self.convert_to_document_button.setEnabled(False)
        started = self._start_convert_worker(ConvertWorker(text, to))
        if not started:
            self.convert_to_outline_button.setEnabled(True)
            self.convert_to_document_button.setEnabled(True)

    def _start_convert_worker(self, worker):
        """One convert-lane job at a time (the rename lane's guard:
        the winding-down thread is stopped and waited for)."""
        try:
            running = self._convert_thread is not None \
                and self._convert_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._convert_thread.quit()
            if not self._convert_thread.wait(5000):
                return False
        self._convert_thread = QThread(self)
        self._convert_worker = worker
        worker.moveToThread(self._convert_thread)
        self._convert_thread.started.connect(worker.run)
        worker.finished.connect(self._on_convert_finished)
        worker.failed.connect(self._on_convert_failed)
        worker.finished.connect(self._convert_thread.quit)
        worker.failed.connect(self._convert_thread.quit)
        self._convert_thread.finished.connect(
            self._convert_thread.deleteLater)
        self._convert_thread.start()
        return True

    def _on_convert_finished(self, result):
        widget = self._current_editor()
        has_text = widget is not None \
            and bool(widget.toPlainText().strip())
        self.convert_to_outline_button.setEnabled(has_text)
        self.convert_to_document_button.setEnabled(has_text)
        if result.get("error") is not None:
            # a closed-vocabulary refusal: the one guidance string the
            # word maps to (the mapping lives in the i18n layer)
            self.convert_status_label.setText(
                self._("convert_error_" + str(result["error"])))
            return
        self._convert_result = result
        frm = result.get("input_dialect")
        to_word = result.get("to")
        self.convert_direction_label.setText(self._(
            "editor_convert_direction_value",
            frm=self._(convert_model.dialect_key(frm)),
            to=self._(convert_model.dialect_key(to_word))))
        self._fill_pairs(self.convert_table,
                         convert_model.convert_rows(result))
        self.convert_output.setPlainText(result.get("output_text") or "")
        verdict = result.get("round_trip")
        if verdict:
            self.convert_roundtrip_label.setText(self._(
                "editor_convert_roundtrip_value",
                verdict=self._(convert_model.round_trip_key(verdict))))
        else:
            self.convert_roundtrip_label.setText("")
        # the save name: the marker rides the converted direction
        self.convert_save_name_edit.setText(
            convert_model.suggested_name(widget.relpath, to_word))
        self.convert_save_button.setEnabled(True)
        self.convert_status_label.setText("")

    def _on_convert_failed(self, message: str):
        widget = self._current_editor()
        has_text = widget is not None \
            and bool(widget.toPlainText().strip())
        self.convert_to_outline_button.setEnabled(has_text)
        self.convert_to_document_button.setEnabled(has_text)
        self.convert_status_label.setText(message)

    def save_convert(self):
        """The save-as-new runs on this click only: the converted text
        goes to the name the field carries, written by the engine's
        own save core with the fixed UTF-8 / LF bytes; a name the
        vault already carries writes nothing and says so, and the
        original note is never touched."""
        widget = self._current_editor()
        if widget is None or self._convert_result is None:
            return
        relpath = self.convert_save_name_edit.text().strip()
        if not relpath:
            return
        res = sieve_notes.save_note_as(
            self._vault, relpath,
            self.convert_output.toPlainText(),
            encoding="utf-8", bom=False, newline="lf")
        key, kwargs = convert_model.save_status(res)
        reason_word = kwargs.get("reason_word")
        if reason_word:
            self.convert_status_label.setText(self._(
                key, reason=self._(
                    rename_model.rename_reason_key(reason_word))))
        else:
            self.convert_status_label.setText(self._(key, **kwargs))
        if res.get("result") == "saved":
            self.convert_save_button.setEnabled(False)
            if self._index is not None:
                self._index.update_note(relpath,
                                        self.convert_output.toPlainText())
            if self.convert_open_new_cb.isChecked():
                self.open_note_relpath(relpath)

    def reveal_line(self, line):
        """Move the current editor's cursor to the line (the jump the
        notes page's double-click asks for); a line under 1 means the
        top."""
        widget = self._current_editor()
        if widget is None:
            return
        block = widget.document().findBlockByNumber(max(0, int(line) - 1))
        cursor = QTextCursor(block)
        widget.setTextCursor(cursor)
        widget.centerCursor()
        widget.setFocus()

    def _update_tool_buttons(self):
        """The rename, the export and the conversion act on the open
        note only: the buttons follow the tab, the panels close
        without a note."""
        widget = self._current_editor()
        has_note = widget is not None
        self.rename_button.setEnabled(has_note)
        self.html_button.setEnabled(has_note)
        self.convert_button.setEnabled(has_note)
        if not has_note:
            self.rename_panel.setVisible(False)
            self.export_panel.setVisible(False)
            self.convert_panel.setVisible(False)

    # ------------------------------------------------------------------
    # saving (every verdict is the engine's word)
    # ------------------------------------------------------------------

    def save_current(self):
        widget = self._current_editor()
        if widget is None:
            return
        if widget.read_only_note:
            self._set_status(self._("editor_save_read_only_result"))
            return
        self._save_widget(widget)

    def save_as_current(self):
        widget = self._current_editor()
        if widget is None:
            return
        if widget.read_only_note:
            self._set_status(self._("editor_save_read_only_result"))
            return
        self._save_widget(widget, save_as=True)

    def _save_widget(self, widget, save_as=False, overwrite=False):
        """One explicit save.  Every verdict comes back from the
        engine; the page never re-decides.  The 2.24.0 save choices
        ride the pending values (each chosen word only replaces its
        opened value; the BOM pair rides the measured options)."""
        text = widget.toPlainText()
        encoding = widget.pending_save.get("encoding") \
            or widget.opened.get("encoding")
        bom = widget.opened.get("bom")
        if widget.pending_save.get("encoding"):
            encoding, bom = editor.encoding_save_pair(encoding, bom)
        newline = widget.pending_save.get("newline") \
            or widget.opened.get("newline")
        if save_as:
            relpath = self._ask_save_as_name()
            if relpath is None:
                return
            res = sieve_notes.save_note_as(
                self._vault, relpath, text,
                encoding=encoding, bom=bom, newline=newline)
        else:
            res = sieve_notes.save_note(
                self._vault, widget.relpath, text,
                expected_sha256=widget.sha256,
                encoding=encoding, bom=bom, newline=newline,
                overwrite=overwrite)
        self._handle_save_result(widget, res, save_as=save_as,
                                 used=(encoding, bom, newline))

    def _handle_save_result(self, widget, res, save_as=False, used=None):
        if res.get("error") is not None:
            self._set_status(
                self._("editor_open_error", error=res["error"]))
            return
        result = res.get("result")
        if result == "saved":
            if save_as:
                widget.relpath = res["path"]
            widget.sha256 = res.get("sha256")
            widget.opened = dict(widget.opened, sha256=widget.sha256)
            if used is not None:
                # the 2.24.0 save choices landed: the saved triple is
                # what the note now carries (the values the call used,
                # nothing re-decided)
                widget.opened = dict(widget.opened, encoding=used[0],
                                     bom=used[1], newline=used[2])
            widget.pending_save = {}
            widget.document().setModified(False)
            index = self.tabs.indexOf(widget)
            if index >= 0:
                self.tabs.setTabText(index, self._tab_title(widget))
            self._refresh_status()   # the pending mark leaves at once
            if self._index is not None:
                self._index.update_note(widget.relpath,
                                        widget.toPlainText())
            if self._recovery_enabled:
                editor.discard_recovery(self._recovery_dir, self._vault,
                                        widget.relpath)
            self._set_status(self._("editor_save_status"))
            self._fill_side_panel(widget)
        elif result == "exists":
            self._set_status(self._("editor_save_as_exists"))
        elif result == "external_change":
            self._handle_external_change(widget)
        elif result == "unencodable":
            line = res.get("line")
            column = res.get("column")
            encoding = widget.opened.get("encoding")
            self._set_status(self._(
                "editor_unencodable_status", line=line, column=column,
                encoding=self._(editor.encoding_key(encoding))
                if encoding else encoding))
            # the engine's own line/column pair drives the cursor
            block = widget.document().findBlockByNumber(int(line) - 1)
            cursor = QTextCursor(block)
            cursor.movePosition(QTextCursor.MoveOperation.Right,
                                QTextCursor.MoveMode.MoveAnchor,
                                max(0, int(column) - 1))
            widget.setTextCursor(cursor)
            widget.centerCursor()
        elif result == "write_failed":
            cause = res.get("cause")
            self._show_write_failed(cause)
        elif result == "read_only":
            self._set_status(self._("editor_save_read_only_result"))
        else:
            # an unknown verdict rides the raw word (the engine's own)
            self._set_status(f"{result}")

    def _handle_external_change(self, widget):
        """The 3-choice dialog - the file is never
        silently overwritten."""
        action = self._external_change_dialog()
        if action == "reload":
            if self._confirm(self._("editor_external_reload_confirm")):
                opened = sieve_notes.open_note(self._vault, widget.relpath)
                if opened.get("mode") == "editable":
                    widget.setPlainText(opened.get("text") or "")
                    widget.opened = opened
                    widget.sha256 = opened.get("sha256")
                    # the 2.24.0 save choices waited on the old file -
                    # the reloaded values replace them
                    widget.pending_save = {}
                    widget.document().setModified(False)
                    widget.change_count = 0
                    index = self.tabs.indexOf(widget)
                    if index >= 0:
                        self.tabs.setTabText(index,
                                             self._tab_title(widget))
                    self._refresh_highlight(widget)
                    self._refresh_status()
        elif action == "save_as":
            self._save_widget(widget, save_as=True)
        elif action == "overwrite":
            if self._confirm(self._("editor_external_overwrite_confirm")):
                self._save_widget(widget, overwrite=True)

    def _external_change_dialog(self):
        """The three choices; the tests replace this one method."""
        box = QMessageBox(self)
        box.setWindowTitle(self._("editor_external_title"))
        box.setText(self._("editor_external_text"))
        reload_btn = box.addButton(
            self._("editor_external_reload"),
            QMessageBox.ButtonRole.ActionRole)
        save_as_btn = box.addButton(
            self._("editor_external_save_as"),
            QMessageBox.ButtonRole.ActionRole)
        overwrite_btn = box.addButton(
            self._("editor_external_overwrite"),
            QMessageBox.ButtonRole.ActionRole)
        cancel_btn = box.addButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is reload_btn:
            return "reload"
        if clicked is save_as_btn:
            return "save_as"
        if clicked is overwrite_btn:
            return "overwrite"
        if clicked is cancel_btn:
            return "cancel"
        return "cancel"

    def _write_failed_text(self, cause):
        """The per-cause guidance line (the engine's cause word drives
        the key; an unknown cause falls back to the engine's other)."""
        key = "editor_write_failed_" + str(cause)
        return self._(key) if self._has_key(key) \
            else self._("editor_write_failed_other")

    def _show_write_failed(self, cause):
        """The per-cause one-to-two-line guidance:
        never swallowed; the tab stays unsaved."""
        box = QMessageBox(self)
        box.setWindowTitle(self._("editor_write_failed_title"))
        box.setText(self._write_failed_text(cause))
        box.exec()

    def _confirm(self, text):
        box = QMessageBox(self)
        box.setWindowTitle(self._("editor_close_title"))
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Ok
                               | QMessageBox.StandardButton.Cancel)
        box.exec()
        return box.result() == QMessageBox.StandardButton.Ok

    def _has_key(self, key):
        """Whether the display string table carries one key (the
        unknown verdicts fall back to the raw engine word)."""
        from sieve_tray_i18n import STRINGS
        return key in STRINGS[self.lang]

    def _ask_save_as_name(self):
        """The save-as name prompt (the existing file
        is never written; the engine answers exists)."""
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(
            self, self._("editor_save_as_title"),
            self._("editor_save_as_name_label"))
        if not ok or not text.strip():
            return None
        return text.strip()

    # ------------------------------------------------------------------
    # the recovery
    # ------------------------------------------------------------------

    def _maybe_write_recovery(self, widget):
        if not self._recovery_enabled or widget.read_only_note:
            return
        if widget.sha256 is None:
            return
        idle = max(0.0, time.monotonic() - widget.last_change_monotonic)
        if editor.recovery_due(widget.change_count, idle):
            editor.write_recovery(self._recovery_dir, self._vault,
                                  widget.relpath, widget.toPlainText(),
                                  base_sha256=widget.sha256)
            widget.change_count = 0

    def _on_recovery_tick(self):
        if not self._recovery_enabled:
            return
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if not isinstance(widget, _NoteEditor) or widget.read_only_note:
                continue
            if not widget.document().isModified():
                continue
            idle = max(0.0, time.monotonic() - widget.last_change_monotonic)
            if widget.change_count and editor.recovery_due(
                    widget.change_count, idle):
                editor.write_recovery(self._recovery_dir, self._vault,
                                      widget.relpath, widget.toPlainText(),
                                      base_sha256=widget.sha256)
                widget.change_count = 0

    def _check_recovery_on_open(self):
        """The page-open listing: the leftover
        drafts, restore or throw away."""
        if not self._recovery_enabled or self._vault is None:
            return
        listing = editor.list_recovery(self._recovery_dir, self._vault)
        rows = listing.get("recovery") or []
        if not rows:
            return
        dialog = _RecoveryDialog(rows, self._, self)
        dialog.exec()
        chosen = dialog.chosen_rows
        if dialog.mode == "discard":
            for row in chosen:
                editor.discard_recovery(self._recovery_dir, self._vault,
                                        row["relpath"])
            return
        for row in chosen:
            relpath = row["relpath"]
            for i in range(self.tabs.count()):
                if self.tabs.widget(i).relpath == relpath:
                    self.tabs.setCurrentIndex(i)
                    break
            else:
                self.open_note_relpath(relpath)
            widget = None
            for i in range(self.tabs.count()):
                if self.tabs.widget(i).relpath == relpath:
                    widget = self.tabs.widget(i)
                    break
            if widget is None or widget.read_only_note:
                continue
            widget.setPlainText(row.get("text") or "")
            widget.document().setModified(True)
            widget.change_count = 0
            index = self.tabs.indexOf(widget)
            if index >= 0:
                self.tabs.setTabText(index, self._tab_title(widget))
            self._refresh_highlight(widget)
        if chosen:
            self._set_status(self._("editor_recovery_restored"))

    # ------------------------------------------------------------------
    # new note + the bundled templates
    # ------------------------------------------------------------------

    TEMPLATE_SPECS = (
        ("empty.md", "editor_template_empty"),
        ("dev_doc.md", "editor_template_dev_doc"),
        ("personal_memo.md", "editor_template_personal"),
        ("release_notes.md", "editor_template_release"),
        ("writing_draft.md", "editor_template_writing"),
        ("rules_checklist.md", "editor_template_rules"),
        # 2.40.0: the four property templates join after the originals
        # (the frontmatter the panel edits; the {{title}} and {{date}}
        # holes ride the same fill the originals carry)
        ("props_memo.md", "editor_template_props_memo"),
        ("props_meeting.md", "editor_template_props_meeting"),
        ("props_reading.md", "editor_template_props_reading"),
        ("props_daily.md", "editor_template_props_daily"),
        # 2.21.0: the six LaTeX math templates ride after the six
        # originals; the originals keep their places and their keys
        ("latex_basic.md", "editor_template_latex_basic"),
        ("latex_reference.md", "editor_template_latex_reference"),
        ("latex_equations.md", "editor_template_latex_equations"),
        ("latex_matrix.md", "editor_template_latex_matrix"),
        ("latex_statistics.md", "editor_template_latex_statistics"),
        ("latex_logic.md", "editor_template_latex_logic"),
    )

    def _load_templates(self):
        templates = {}
        for filename, _key in self.TEMPLATE_SPECS:
            path = resource_path("samples/note_templates") / filename
            if path.exists():
                templates[filename] = path.read_text(encoding="utf-8")
        return templates

    def _prompt_new_note(self):
        """The dialog; the tests replace this one method (no modal
        exec inside the tested flow)."""
        dialog = _NewNoteDialog(self.TEMPLATE_SPECS, self._, self)
        dialog.attach_templates(self._load_templates())
        dialog.exec()
        if dialog.result() != QDialog.DialogCode.Accepted:
            return None
        return {"name": dialog.name_text(),
                "template_filename": dialog.template_filename(),
                "asks": dialog.ask_answers()}

    def new_note(self):
        if self._vault is None:
            self._set_status(self._("editor_vault_missing"))
            return
        prompt = self._prompt_new_note()
        if prompt is None:
            return
        relpath = prompt["name"]
        if not relpath:
            self._set_status(self._("editor_name_error_empty"))
            return
        # a suffix-less name would join the tree as an attachment
        # (gray, unable to open); the page appends .md so the new
        # note opens like every note
        relpath = editor.complete_note_suffix(relpath)
        filename = prompt["template_filename"]
        templates = self._load_templates()
        template = templates.get(filename)
        if template is None:
            # a bundle without the templates must not silently create
            # an empty note; refuse and say so in one line
            self._set_status(self._("editor_new_note_template_missing"))
            return
        import datetime as _dt
        title = Path(relpath).stem
        filled = editor.fill_template(
            template, title=title,
            date=_dt.date.today().isoformat(),
            ask=prompt["asks"])
        res = sieve_notes.create_note(self._vault, relpath, filled)
        if res.get("error") is not None:
            self._set_status(
                self._("editor_open_error", error=res["error"]))
            return
        result = res.get("result")
        if result == "saved":
            # the tree joins through the full rebuild (the request
            # ruling), the new note opens in its tab
            self.rebuild_index()
            self.open_note_relpath(res.get("path") or relpath)
        elif result == "exists":
            self._set_status(self._("editor_new_note_exists"))
        elif result == "invalid_name":
            reason = res.get("reason")
            key = "editor_name_error_" + str(reason)
            self._set_status(
                self._(key) if self._has_key(key)
                else f"invalid_name: {reason}")
        elif result == "read_only":
            reason = res.get("reason")
            self._set_status(self._(editor.read_only_reason_key(reason))
                             if reason else
                             self._("editor_save_read_only_result"))

    # ------------------------------------------------------------------
    # the tab closing (save / discard / cancel)
    # ------------------------------------------------------------------

    def _on_close_tab(self, index):
        widget = self.tabs.widget(index)
        if not isinstance(widget, _NoteEditor):
            return
        if widget.document().isModified() and not widget.read_only_note:
            choice = self._close_confirm()
            if choice == "cancel":
                return
            if choice == "save":
                before = self.tabs.count()
                self.tabs.setCurrentIndex(index)
                self.save_current()
                # an aborted save (a dialog the user cancelled) keeps
                # the tab open
                if self.tabs.count() == before and \
                        widget.document().isModified():
                    return
        if self._recovery_enabled:
            editor.discard_recovery(self._recovery_dir, self._vault,
                                    widget.relpath)
        # 2.9.0: the tab leaves, the registry releases the note (only
        # the holder's release counts)
        key = getattr(widget, "note_key", None)
        if key is not None and self.note_registry is not None \
                and self.window_owner is not None:
            self.note_registry.release(key, self.window_owner)
        closed_doc = widget.document()
        self.tabs.removeTab(index)
        # 2.25.0: the split pane keeps a view of an open tab - a closed
        # tab's document moves the pane to the current one (no tab
        # closes because the split goes)
        if self.split_pane.isVisible() \
                and self.split_editor.document() is closed_doc:
            current = self._current_editor()
            if current is not None:
                self._split_show_tab(current)
            else:
                # no tab left: the pane shows nothing (the closed
                # buffer's last shape never stays on screen)
                self.split_editor.setReadOnly(True)
                self.split_editor.setPlainText("")
        self._refresh_split_combo()
        self._sync_split_check()

    def _close_current_tab(self):
        index = self.tabs.currentIndex()
        if index >= 0:
            self._on_close_tab(index)

    def _close_confirm(self):
        box = QMessageBox(self)
        box.setWindowTitle(self._("editor_close_title"))
        box.setText(self._("editor_close_text"))
        save_btn = box.addButton(self._("editor_close_save"),
                                 QMessageBox.ButtonRole.ActionRole)
        discard_btn = box.addButton(self._("editor_close_discard"),
                                    QMessageBox.ButtonRole.ActionRole)
        cancel_btn = box.addButton(self._("editor_close_cancel"),
                                   QMessageBox.ButtonRole.ActionRole)
        box.setDefaultButton(cancel_btn)
        box.exec()
        clicked = box.clickedButton()
        if clicked is save_btn:
            return "save"
        if clicked is discard_btn:
            return "discard"
        return "cancel"

    # ------------------------------------------------------------------
    # undo / redo / find / view toggles
    # ------------------------------------------------------------------

    def _active_editor(self):
        """The editor the 2.25.0 edits act on: the pane that holds the
        caret when an editor holds it (a tab or the split pane), else
        the current tab (the offscreen tests and the menus keep the
        same shape)."""
        focused = QApplication.focusWidget()
        if isinstance(focused, QPlainTextEdit):
            return focused
        return self._current_editor()

    def undo_current(self):
        widget = self._active_editor()
        if widget is not None and not widget.isReadOnly():
            widget.undo()

    def redo_current(self):
        widget = self._active_editor()
        if widget is not None and not widget.isReadOnly():
            widget.redo()

    def show_find_bar(self):
        widget = self._current_editor()
        if widget is not None and not widget.read_only_note:
            widget.show_find_bar()

    def _toggle_side_panel(self, checked):
        self.side_panel.setVisible(checked)
        if self.storage is not None:
            self.storage.set_setting("editor_side_panel",
                                     "1" if checked else "0")

    # ------------------------------------------------------------------
    # 2.40.0: the property panel (the typed inputs, one op per change,
    # the region diff and the engine's property findings)
    # ------------------------------------------------------------------

    def _toggle_props_pane(self, checked):
        self._props_pane_on = bool(checked)
        self.props_pane.setVisible(checked)
        if self.storage is not None:
            self.storage.set_setting("editor_props_pane",
                                     "1" if checked else "0")
        if checked and self._props_active:
            self._start_props_completion_worker()
            self._refresh_props_pane()

    def _schedule_props_refresh(self):
        if not getattr(self, "_props_pane_on", False) \
                or not self._props_active:
            return
        self._props_timer.start(300)

    def _refresh_props_pane(self):
        """The panel redraws from the buffer's own text: the engine's
        parse of the current buffer, the cached completion, and (when
        the engine lane is quiet) the note's property findings."""
        if not getattr(self, "_props_pane_on", False) \
                or not self._props_active:
            return
        widget = self._current_editor()
        if widget is None:
            self.props_pane.show_entries([], "", None)
            return
        text = widget.toPlainText()
        entries = properties_model.panel_entries(text)["entries"]
        self.props_pane.set_completion(self._props_completion)
        self.props_pane.show_entries(entries, text, widget.relpath)
        self._schedule_props_findings(widget)

    def _apply_property_op(self, op):
        """One op against the focused tab's buffer: the engine applies
        it and the page writes the result back as one undo step (one
        Ctrl+Z), never touching the bytes outside the property
        region."""
        widget = self._active_editor()
        if widget is None:
            return
        result = properties_model.try_apply(widget.toPlainText(), op)
        if result["word"] is not None:
            key = "props_reject_" + str(result["word"])
            self._set_status(self._(key) if self._has_key(key)
                             else str(result["word"]))
            return
        new_text = result["text"]
        if new_text == widget.toPlainText():
            return  # the op changed nothing - the buffer stays untouched
        self._replace_buffer_text(widget, new_text)

    def _replace_buffer_text(self, widget, new_text):
        """One undo step: the whole buffer rides one cursor replace,
        so the undo stack keeps the op as the single step it is."""
        cursor = widget.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(new_text)

    def _show_props_diff(self):
        """The property region's diff between the saved note and the
        buffer (the body never enters the dialog)."""
        widget = self._current_editor()
        if widget is None:
            return
        saved_text = ""
        if self._vault is not None:
            try:
                opened = sieve_notes.open_note(self._vault,
                                               widget.relpath)
                saved_text = opened.get("text") or ""
            except Exception:
                saved_text = ""
        diff = properties_model.region_diff(saved_text,
                                            widget.toPlainText())
        dialog = QDialog(self)
        dialog.setWindowTitle(self._("props_diff_caption"))
        layout = QVBoxLayout(dialog)
        if not diff["changed"]:
            layout.addWidget(QLabel(self._("props_diff_none")))
        else:
            before_label = QLabel(self._("props_diff_before"))
            layout.addWidget(before_label)
            before_box = QPlainTextEdit()
            before_box.setReadOnly(True)
            before_box.setPlainText("\n".join(diff["removed"]))
            before_box.setMaximumHeight(140)
            layout.addWidget(before_box)
            after_label = QLabel(self._("props_diff_after"))
            layout.addWidget(after_label)
            after_box = QPlainTextEdit()
            after_box.setReadOnly(True)
            after_box.setPlainText("\n".join(diff["added"]))
            after_box.setMaximumHeight(140)
            layout.addWidget(after_box)
        close_row = QHBoxLayout()
        close_row.addStretch(1)
        close_button = QPushButton(self._("editor_find_close"))
        close_button.clicked.connect(dialog.accept)
        close_row.addWidget(close_button)
        layout.addLayout(close_row)
        dialog.resize(420, 360)
        dialog.exec()

    def _start_props_completion_worker(self):
        """The vault's inventory + definition on the property lane (the
        index worker's own shape); the result feeds the rows' completion."""
        self._start_props_worker("completion")

    def _start_props_worker(self, job, relpath=None):
        """One property job on the one property lane (2.41.0, run
        51352633350): a request that meets a busy lane waits as the
        lane's pending job instead of being dropped - the old two-lane
        shape dropped it silently, and the pending job runs the moment
        the lane is quiet again."""
        if self._vault is None or not self._props_active:
            return
        try:
            running = self._props_thread is not None \
                and self._props_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            self._props_pending_job = (job, relpath)
            return
        self._props_thread = QThread(self)
        self._props_worker = PropsPanelWorker(self._vault, job, relpath)
        worker = self._props_worker
        worker.moveToThread(self._props_thread)
        self._props_thread.started.connect(worker.run)
        worker.finished.connect(self._on_props_worker_ready)
        worker.failed.connect(self._on_props_worker_failed)
        worker.finished.connect(self._props_thread.quit)
        worker.failed.connect(self._props_thread.quit)
        # the lane's own quiet moment runs the pending job - the quit
        # rides the thread's event loop, so the worker's finished alone
        # cannot tell whether the lane has really stopped
        self._props_thread.finished.connect(self._start_pending_props_job)
        self._props_thread.finished.connect(self._props_thread.deleteLater)
        self._props_thread.start()

    def _on_props_worker_ready(self, payload):
        job = (payload or {}).get("job")
        if job == "completion":
            self._on_props_completion_ready(payload.get("payload"))
        elif job == "findings":
            self._on_props_findings_ready(payload.get("payload"))

    def _on_props_worker_failed(self, payload):
        job = (payload or {}).get("job")
        if job == "completion":
            self._on_props_completion_failed((payload or {}).get("error"))

    def _start_pending_props_job(self):
        """The property lane's quiet moment (the thread's own finished
        signal runs this): a job that waited for the lane starts here.
        A pending job is kept while the lane is still winding down and
        retried at the next quiet moment."""
        pending = self._props_pending_job
        if pending is None:
            return
        try:
            running = self._props_thread is not None \
                and self._props_thread.isRunning()
        except RuntimeError:
            running = False
        if running:
            return  # the pending job waits for the next quiet moment
        self._props_pending_job = None
        self._start_props_worker(pending[0], pending[1])

    def _on_props_completion_ready(self, completion):
        self._props_completion = completion or {}
        self._refresh_props_pane()

    def _on_props_completion_failed(self, _message):
        self._props_completion = {}

    def _schedule_props_findings(self, widget):
        """The engine's property findings for the open note (the one
        property lane; the panel shows them when the answer arrives -
        a request that meets a busy lane waits as the pending job)."""
        if self._vault is None or widget is None \
                or not self._props_active:
            return
        self._start_props_worker("findings", widget.relpath)

    def _on_props_findings_ready(self, findings):
        if getattr(self, "_props_pane_on", False):
            self.props_pane.show_findings(findings or [])

    def _toggle_wrap(self, checked):
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.setLineWrapMode(
                    QPlainTextEdit.LineWrapMode.WidgetWidth if checked
                    else QPlainTextEdit.LineWrapMode.NoWrap)
        # 2.25.0: the split pane carries the same wrap
        self.split_editor.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if checked
            else QPlainTextEdit.LineWrapMode.NoWrap)
        if self.storage is not None:
            self.storage.set_setting("editor_wrap",
                                     "1" if checked else "0")
        self._wrap_on = checked

    def _toggle_line_numbers(self, checked):
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.line_numbers_on = checked
                widget._update_ln_width(0)
                widget._ln_area.update()

    def _toggle_current_line(self, checked):
        """The 2.24.0 caret band (the choice rides the settings)."""
        self._current_line_on = checked
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.current_line_on = checked
                widget._refresh_extra_selections()
        if self.storage is not None:
            self.storage.set_setting(
                "editor_current_line", "1" if checked else "0")

    def _toggle_invisible_marks(self, checked):
        """The 2.24.0 space and newline symbols (the choice rides the
        settings)."""
        self._invisible_marks_on = checked
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.apply_invisible_marks(checked)
        if self.storage is not None:
            self.storage.set_setting(
                "editor_invisible_marks", "1" if checked else "0")

    def _toggle_list_continue(self, checked):
        """The 2.24.0 list continuation (the choice rides the
        settings)."""
        self._list_continue_on = checked
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.list_continue_on = checked
        if self.storage is not None:
            self.storage.set_setting(
                "editor_list_continue", "1" if checked else "0")

    def _toggle_auto_bracket(self, checked):
        """The 2.24.0 auto-close pairs (the choice rides the
        settings)."""
        self._auto_bracket_on = checked
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, _NoteEditor):
                widget.auto_bracket_on = checked
        if self.storage is not None:
            self.storage.set_setting(
                "editor_auto_bracket", "1" if checked else "0")

    def _jump_matching_bracket(self):
        """The 2.24.0 jump to the matching bracket: the pure decision
        names the pair, the caret lands on its far side (after the
        closer coming from the opener, before the opener coming from
        the closer); a caret without a bracket beside it stays put."""
        widget = self._current_editor()
        if widget is None:
            return
        cursor = widget.textCursor()
        pair = editor.match_bracket(widget.toPlainText(),
                                    cursor.position())
        if not pair:
            return
        pos = cursor.position()
        target = pair[1] + 1 if pos <= pair[0] + 1 else pair[0]
        moved = widget.textCursor()
        moved.setPosition(target)
        widget.setTextCursor(moved)
        widget.centerCursor()

    def _font_step(self, direction):
        if direction == 0:
            self._font_size = None
            self._font_family = None
        else:
            base = self._font_size or (self._current_editor().font()
                                       .pointSize()
                                       if self._current_editor() else 10)
            self._font_size = max(6, min(40, base + direction))
        if self.storage is not None:
            self.storage.set_setting(
                "editor_font_family", self._font_family or "")
            self.storage.set_setting(
                "editor_font_size", str(self._font_size or ""))
        for i in range(self.tabs.count()):
            self.tabs.widget(i).setFont(self._editor_font())

    def _set_status(self, text):
        self.status_label.setText(text)

    # ------------------------------------------------------------------
    # the in-page find bar: case sensitivity, the
    # regular expression, next / previous, replace and replace-all with
    # the count; a broken pattern reports one line and never raises.
    # ------------------------------------------------------------------

    def _build_find_bar(self, page_layout):
        bar = QFrame(page_layout.parentWidget())
        row = QHBoxLayout(bar)
        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText(self._("editor_find_placeholder"))
        self.replace_edit = QLineEdit()
        self.replace_edit.setPlaceholderText(
            self._("editor_find_replace_placeholder"))
        self.find_case_cb = QCheckBox(self._("editor_find_case"))
        self.find_regex_cb = QCheckBox(self._("editor_find_regex"))
        self.find_prev_button = QPushButton(self._("editor_find_prev"))
        self.find_next_button = QPushButton(self._("editor_find_next"))
        self.find_replace_button = QPushButton(
            self._("editor_find_replace_one"))
        self.find_replace_all_button = QPushButton(
            self._("editor_find_replace_all"))
        self.find_status = QLabel("")
        for w in (self.find_edit, self.replace_edit, self.find_case_cb,
                  self.find_regex_cb, self.find_prev_button,
                  self.find_next_button, self.find_replace_button,
                  self.find_replace_all_button, self.find_status):
            row.addWidget(w)
        row.addStretch(1)
        self.find_next_button.clicked.connect(
            lambda: self._find_in_editor(backward=False))
        self.find_prev_button.clicked.connect(
            lambda: self._find_in_editor(backward=True))
        self.find_replace_button.clicked.connect(self._replace_one_in_editor)
        self.find_replace_all_button.clicked.connect(
            self._replace_all_in_editor)
        bar.setVisible(False)
        page_layout.addWidget(bar)
        self.find_bar = bar

    def show_find_bar(self):
        if self._current_editor() is None:
            return
        self.find_bar.setVisible(not self.find_bar.isVisible())
        if self.find_bar.isVisible():
            self.find_edit.setFocus()

    def _compile_pattern(self, needle):
        """(pattern, error) - the broken regex returns the engine-free
        one-line error and never raises."""
        if self.find_regex_cb.isChecked():
            rx = QRegularExpression(needle)
            if not rx.isValid():
                return None, rx.errorString()
            return rx, None
        return needle, None

    def _find_in_editor(self, backward=False):
        widget = self._current_editor()
        needle = self.find_edit.text()
        if widget is None or not needle:
            return
        pattern, error = self._compile_pattern(needle)
        if error is not None:
            self.find_status.setText(self._("editor_regex_error"))
            return
        found = False
        if self.find_regex_cb.isChecked():
            # the regex lane: walk the buffer with globalMatch and
            # land the cursor on the first match after it
            text = widget.toPlainText()
            pos = widget.textCursor().position()
            match = pattern.match(text, pos)
            if not match.hasMatch():
                match = pattern.match(text, 0)
            if match.hasMatch():
                cursor = widget.textCursor()
                cursor.setPosition(match.capturedStart())
                cursor.setPosition(match.capturedEnd(),
                                   cursor.MoveMode.KeepAnchor)
                widget.setTextCursor(cursor)
                found = True
        else:
            found = widget.find(pattern, _find_flags(
                self.find_case_cb.isChecked(), backward))
        self.find_status.setText("" if found
                                 else self._("editor_find_no_match"))

    def _replace_one_in_editor(self):
        widget = self._current_editor()
        if widget is None:
            return
        cursor = widget.textCursor()
        if cursor.hasSelection():
            cursor.insertText(self.replace_edit.text())
        self._find_in_editor(backward=False)

    def replace_all_in_note(self, needle, replacement, *,
                            case_sensitive=False, regex=False):
        """Replace every match inside one undo block; returns
        ``(count, error)`` - the count rides the one-line notice, the
        undo history keeps the whole pass as one step
        (beginEditBlock / endEditBlock)."""
        widget = self._current_editor()
        if widget is None or not needle:
            return 0, None
        pattern, error = (None, None)
        if regex:
            rx = QRegularExpression(needle)
            if not rx.isValid():
                return 0, rx.errorString()
            pattern = rx
        cursor = QTextCursor(widget.document())
        cursor.beginEditBlock()
        count = 0
        try:
            if regex:
                # the regex lane walks the buffer itself (the
                # QRegularExpression overload of find does not
                # resolve in PySide6); the back-references ride the
                # capture groups
                text = widget.toPlainText()
                matches = []
                pos = 0
                while True:
                    match = pattern.match(text, pos)
                    if not match.hasMatch():
                        break
                    matches.append(match)
                    pos = match.capturedEnd()
                for match in reversed(matches):
                    cursor.setPosition(match.capturedStart())
                    cursor.setPosition(match.capturedEnd(),
                                       cursor.MoveMode.KeepAnchor)
                    filled = replacement
                    for g in range(0, 10):
                        cap = match.captured(g)
                        if cap is not None:
                            filled = filled.replace("\\" + str(g), cap)
                    cursor.insertText(filled)
                count = len(matches)
            else:
                document = widget.document()
                find_flags = _find_flags(case_sensitive, False)
                from_pos = 0
                while True:
                    found = document.find(needle, from_pos, find_flags)
                    if found.isNull():
                        break
                    found.insertText(replacement)
                    count += 1
                    from_pos = found.selectionEnd()
                    if from_pos >= document.characterCount():
                        break
        finally:
            cursor.endEditBlock()
        return count, None

    def _replace_all_in_editor(self):
        widget = self._current_editor()
        needle = self.find_edit.text()
        if widget is None:
            return
        count, error = self.replace_all_in_note(
            needle, self.replace_edit.text(),
            case_sensitive=self.find_case_cb.isChecked(),
            regex=self.find_regex_cb.isChecked())
        if error is not None:
            self.find_status.setText(self._("editor_regex_error"))
            return
        self.find_status.setText(self._("editor_replace_done", n=count))
        self._refresh_status()


def _find_flags(case_sensitive, backward):
    """Qt6: the regex search rides the overload that takes a
    QRegularExpression - there is no FindRegularExpression flag."""
    flags = QTextDocument.FindFlag(0)
    if case_sensitive:
        flags |= QTextDocument.FindFlag.FindCaseSensitively
    if backward:
        flags |= QTextDocument.FindFlag.FindBackward
    return flags


class StartPage(QWidget):
    """The はじめに page (2.5.0 §3.3): the five cards built from the
    registration table (the title rides the card key, each link is a
    page of the card and its description is the page's tooltip
    sentence), plus the drop area whose candidates come from the pure
    drop_candidates() - the contents of a dropped file are never read.
    The candidates ride the two kinds of the §2-5 ruling: input
    candidates move the page and fill its input, open candidates only
    open the page (the one-line hint rides them, key start_drop_hint).
    """

    def __init__(self, lang):
        super().__init__()
        self.lang = lang
        self._win = None
        self._last_paths = []
        layout = QVBoxLayout(self)
        intro = QLabel(self._("start_intro"))
        intro.setWordWrap(True)
        layout.addWidget(intro)

        # the four cards (§3.3): one QGroupBox per card, the links
        # inside built from PAGE_DEFS names and tooltip sentences.
        cards_row = QHBoxLayout()
        for title_key, keys in START_CARDS:
            card = QGroupBox(self._(title_key))
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(8, 4, 8, 4)
            for key in keys:
                d = self._page_def(key)
                name = self._(d["name_key"], n=0) \
                    if key in _COUNTED_PAGES else self._(d["name_key"])
                row = QLabel(
                    '<a href="%s">%s</a> - %s'
                    % (key, name, self._(d["tip_key"])))
                row.setWordWrap(True)
                row.linkActivated.connect(
                    lambda _link, k=key: self._open_page(k))
                row.setToolTip(self._(d["tip_key"]))
                card_layout.addWidget(row)
            card_layout.addStretch(1)
            cards_row.addWidget(card, stretch=1)
        layout.addLayout(cards_row)

        # the drop area: the outcome of the last drop (§3.3).  The
        # display rebuilds from drop_candidates() on every drop.
        self.drop_title = QLabel("")
        self.drop_title.setWordWrap(True)
        layout.addWidget(self.drop_title)
        self.drop_area = QWidget()
        self.drop_layout = QVBoxLayout(self.drop_area)
        self.drop_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.drop_area)
        layout.addStretch(1)
        self.setAcceptDrops(True)
        self._show_drop_intro()

    # -- helpers --------------------------------------------------------

    def _(self, key, **kwargs):
        return tr(self.lang, key, **kwargs)

    @staticmethod
    def _page_def(key):
        for d in PAGE_DEFS:
            if d["key"] == key:
                return d
        raise KeyError(key)

    def set_window(self, win) -> None:
        """The MainWindow callback (candidate clicks and page moves)."""
        self._win = win

    def _open_page(self, key: str) -> None:
        if self._win is not None:
            self._win._select_page(key)

    # -- the drop flow (§3.3) -------------------------------------------

    def dragEnterEvent(self, event):  # noqa: N802 - Qt naming
        for url in event.mimeData().urls():
            if url.isLocalFile():
                event.acceptProposedAction()
                return

    def dropEvent(self, event):  # noqa: N802 - Qt naming
        paths = [Path(u.toLocalFile()) for u in event.mimeData().urls()
                 if u.isLocalFile()]
        if paths:
            self.show_candidates(paths)
        event.acceptProposedAction()

    def show_candidates(self, paths) -> None:
        """The candidates of one drop (the NV-T05 surface).  The order
        is the sidebar page order; the groups ride the accepted flag
        (all -> すべて, some -> 一部)."""
        self._last_paths = [Path(p) for p in paths]
        cands = drop_candidates(self._last_paths)
        while self.drop_layout.count():
            item = self.drop_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        if not cands:
            self.drop_title.setText(self._("start_drop_none"))
            return
        self.drop_title.setText("")
        groups = (("start_drop_all_label", "all"),
                  ("start_drop_some_label", "some"))
        for label_key, flag in groups:
            rows = [c for c in cands if c[2] == flag]
            if not rows:
                continue
            label = QLabel(self._(label_key))
            label.setWordWrap(True)
            self.drop_layout.addWidget(label)
            for key, mode, _accepted in rows:
                d = self._page_def(key)
                name = self._(d["name_key"], n=0) \
                    if key in _COUNTED_PAGES else self._(d["name_key"])
                text = '<a href="%s|%s">%s</a>' % (key, mode, name)
                if mode == "open":
                    text += " - %s" % self._("start_drop_hint")
                row = QLabel(text)
                row.setWordWrap(True)
                row.linkActivated.connect(
                    lambda link: self._candidate_chosen(link))
                self.drop_layout.addWidget(row)

    def _show_drop_intro(self) -> None:
        # the area stays empty until the first drop - the intro line at
        # the top already names the drop (§3.3)
        self.drop_title.setText("")
        while self.drop_layout.count():
            item = self.drop_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _candidate_chosen(self, link: str) -> None:
        # the link href carries "key|mode" so the delivery knows both
        key, _sep, mode = link.partition("|")
        if self._win is not None:
            self._win.open_drop_candidate(key, mode or "open",
                                          self._last_paths)


class MaskPage(QScrollArea):
    """The 2.9.0 masking page: the two masking operations that left
    the scan row, as their own page.  The folder flow (folder ->
    Redact rules -> run) and the image flow (PNG -> the region editor
    -> run) keep the engine call, the summary message and the history
    row exactly as they were - only the place moved; the result shows
    in the page's own result area.  The folder field is this page's
    own: the scan row's input is never shared."""

    # the folder run's history lands in the same history page; the
    # main window refreshes its table when this fires
    history_changed = Signal()

    def __init__(self, lang, storage, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.storage = storage
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self._window = None
        self._mask_thread: QThread | None = None
        self._mask_worker: SanitizeWorker | None = None
        self._mask_input_dir = None
        self._mask_config_path = None
        self._mask_out_root = None
        # the 2.33.0 whole-folder run's own worker pair
        self._mask_wide_thread: QThread | None = None
        self._mask_wide_worker: MaskFolderWorker | None = None
        self._mask_wide_input_dir = None
        self._mask_wide_config_path = None
        self._mask_wide_out_root = None
        # the sibling pages' shape: a borderless scroll area with the
        # Ignored policy so the small-window guarantee holds
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        content = QWidget(self)
        layout = QVBoxLayout(content)

        # -- the one-line description and the history link
        description = QLabel(self._("mask_page_description"))
        description.setWordWrap(True)
        layout.addWidget(description)
        history_row = QHBoxLayout()
        self.mask_history_link = QPushButton(self._("mask_open_history"))
        self.mask_history_link.clicked.connect(self._open_history)
        history_row.addWidget(self.mask_history_link)
        history_row.addStretch(1)
        layout.addLayout(history_row)

        # -- the folder masking: folder -> rules -> run
        grid = QGridLayout()
        grid.addWidget(QLabel(self._("mask_folder_label")), 0, 0)
        self.mask_folder_edit = QLineEdit()
        self.mask_folder_edit.setReadOnly(True)
        self.mask_folder_edit.setPlaceholderText(
            self._("mask_folder_label"))
        self.mask_folder_browse = QPushButton(self._("mask_folder_browse"))
        self.mask_folder_browse.clicked.connect(self.choose_mask_folder)
        grid.addWidget(self.mask_folder_edit, 0, 1)
        grid.addWidget(self.mask_folder_browse, 0, 2)
        grid.addWidget(QLabel(self._("mask_rules_label")), 1, 0)
        self.mask_rules_edit = QLineEdit()
        self.mask_rules_edit.setReadOnly(True)
        self.mask_rules_edit.setPlaceholderText(
            self._("mask_rules_label"))
        self.mask_rules_browse = QPushButton(self._("mask_rules_browse"))
        self.mask_rules_browse.clicked.connect(self.choose_mask_rules)
        grid.addWidget(self.mask_rules_edit, 1, 1)
        grid.addWidget(self.mask_rules_browse, 1, 2)
        layout.addLayout(grid)
        # the run button follows the two fields - the drop delivery
        # fills them without the dialogs
        self.mask_folder_edit.textChanged.connect(
            lambda _t: self._sync_run_enabled())
        self.mask_rules_edit.textChanged.connect(
            lambda _t: self._sync_run_enabled())

        run_row = QHBoxLayout()
        self.mask_run_button = QPushButton(
            self._("mask_run_folder_button"))
        self.mask_run_button.setEnabled(False)
        self.mask_run_button.clicked.connect(self.run_folder_masking)
        self.mask_status_label = QLabel("")
        run_row.addWidget(self.mask_run_button)
        run_row.addWidget(self.mask_status_label, stretch=1)
        layout.addLayout(run_row)

        # -- the 2.33.0 whole-folder run: the engine processes the
        # folder in one call, so the same value gets the same symbol in
        # every file and one receipt summarizes them all. The folder
        # input joins the page's own fields; the rules file stays this
        # page's shared selection, and the output is a new folder (an
        # existing name stops the run with the engine's own refusal).
        self.mask_folder_wide_label = QLabel(self._("mask_folder_wide_label"))
        self.mask_folder_wide_label.setWordWrap(True)
        layout.addWidget(self.mask_folder_wide_label)
        wide_grid = QGridLayout()
        wide_grid.addWidget(QLabel(self._("mask_folder_wide_folder_label")), 0, 0)
        self.mask_folder_wide_edit = QLineEdit()
        self.mask_folder_wide_edit.setReadOnly(True)
        self.mask_folder_wide_edit.setPlaceholderText(
            self._("mask_folder_wide_folder_label"))
        self.mask_folder_wide_browse = QPushButton(
            self._("mask_folder_browse"))
        self.mask_folder_wide_browse.clicked.connect(
            self.choose_mask_folder_wide)
        wide_grid.addWidget(self.mask_folder_wide_edit, 0, 1)
        wide_grid.addWidget(self.mask_folder_wide_browse, 0, 2)
        layout.addLayout(wide_grid)
        self.mask_folder_wide_edit.textChanged.connect(
            lambda _t: self._sync_run_enabled())
        wide_run_row = QHBoxLayout()
        self.mask_folder_wide_run_button = QPushButton(
            self._("mask_folder_wide_run_button"))
        self.mask_folder_wide_run_button.setEnabled(False)
        self.mask_folder_wide_run_button.clicked.connect(
            self.run_whole_folder_masking)
        self.mask_folder_wide_status_label = QLabel("")
        wide_run_row.addWidget(self.mask_folder_wide_run_button)
        wide_run_row.addWidget(self.mask_folder_wide_status_label, stretch=1)
        layout.addLayout(wide_run_row)

        # -- the 2.37.0 Word document masking: one .docx file or a
        # folder of them, the same rules file as the other lanes, and
        # the two keep choices riding the engine's own flags (both
        # stay off by default).  A file writes a new .docx into the
        # export folder (an output of the same name is replaced, the
        # image lane's single-file convention); a folder runs the
        # whole-folder masking and shows its receipt.
        self.mask_docx_label = QLabel(self._("mask_docx_label"))
        self.mask_docx_label.setWordWrap(True)
        layout.addWidget(self.mask_docx_label)
        docx_grid = QGridLayout()
        docx_grid.addWidget(QLabel(self._("mask_docx_input_label")), 0, 0)
        self.mask_docx_edit = QLineEdit()
        self.mask_docx_edit.setReadOnly(True)
        self.mask_docx_edit.setPlaceholderText(
            self._("mask_docx_input_label"))
        self.mask_docx_file_browse = QPushButton(
            self._("mask_docx_file_browse"))
        self.mask_docx_file_browse.clicked.connect(
            self.choose_mask_docx_file)
        self.mask_docx_folder_browse = QPushButton(
            self._("mask_folder_browse"))
        self.mask_docx_folder_browse.clicked.connect(
            self.choose_mask_docx_folder)
        docx_grid.addWidget(self.mask_docx_edit, 0, 1)
        docx_grid.addWidget(self.mask_docx_file_browse, 0, 2)
        docx_grid.addWidget(self.mask_docx_folder_browse, 0, 3)
        layout.addLayout(docx_grid)
        self.mask_keep_properties_cb = QCheckBox(
            self._("mask_keep_properties"))
        self.mask_keep_properties_cb.setToolTip(
            self._("mask_keep_properties_tooltip"))
        self.mask_keep_comments_cb = QCheckBox(
            self._("mask_keep_comments"))
        self.mask_keep_comments_cb.setToolTip(
            self._("mask_keep_comments_tooltip"))
        layout.addWidget(self.mask_keep_properties_cb)
        layout.addWidget(self.mask_keep_comments_cb)
        docx_run_row = QHBoxLayout()
        self.mask_docx_run_button = QPushButton(
            self._("mask_docx_run_button"))
        self.mask_docx_run_button.setEnabled(False)
        self.mask_docx_run_button.clicked.connect(self.run_docx_masking)
        self.mask_docx_status_label = QLabel("")
        docx_run_row.addWidget(self.mask_docx_run_button)
        docx_run_row.addWidget(self.mask_docx_status_label, stretch=1)
        layout.addLayout(docx_run_row)
        self.mask_docx_result_label = QLabel("")
        self.mask_docx_result_label.setWordWrap(True)
        layout.addWidget(self.mask_docx_result_label)
        self.mask_docx_table = self._mask_page_table(
            ["mask_docx_item_header", "mask_docx_value_header"])
        layout.addWidget(self.mask_docx_table)
        self.mask_docx_edit.textChanged.connect(
            lambda _t: self._sync_run_enabled())
        # the 2.37.0 docx folder run's own worker pair
        self._mask_docx_thread: QThread | None = None
        self._mask_docx_worker: MaskFolderWorker | None = None
        self._mask_docx_input = None
        self._mask_docx_config_path = None
        self._mask_docx_out_root = None

        # -- the image masking: PNG -> the region editor -> run
        image_row = QHBoxLayout()
        self.mask_image_btn = QPushButton(self._("mask_image_button"))
        self.mask_image_btn.clicked.connect(self.run_image_masking)
        image_row.addWidget(self.mask_image_btn)
        image_row.addStretch(1)
        layout.addLayout(image_row)

        # -- the result area (the counts, the integrity, the failed
        # and excluded files - the same message the old flow showed)
        self.mask_result_label = QLabel("")
        self.mask_result_label.setWordWrap(True)
        layout.addWidget(self.mask_result_label)

        # -- the whole-folder result (v2.33.0): the totals rows, the
        # symbol table and the per-file rows - no body and no path.
        self.mask_folder_wide_result_label = QLabel("")
        self.mask_folder_wide_result_label.setWordWrap(True)
        layout.addWidget(self.mask_folder_wide_result_label)
        self.mask_folder_symbols_table = self._mask_page_table(
            ["mask_folder_symbol_header", "mask_folder_occurrences_header",
             "mask_folder_files_header"])
        layout.addWidget(self.mask_folder_symbols_table)
        self.mask_folder_files_table = self._mask_page_table(
            ["mask_folder_index_header", "mask_folder_redactions_header",
             "mask_folder_integrity_header"])
        layout.addWidget(self.mask_folder_files_table)
        layout.addStretch(1)
        self.setWidget(content)

    def set_window(self, win) -> None:
        self._window = win

    def _mask_page_table(self, header_keys: list) -> QTableWidget:
        """A read-only result table of this page (the main window's
        _make_table shape, with the i18n headers of this page)."""
        table = QTableWidget(0, len(header_keys))
        table.setHorizontalHeaderLabels(
            [self._(key) for key in header_keys])
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setMaximumHeight(120)
        return table

    def _open_history(self):
        if self._window is not None:
            self._window._select_page("sanitize_history")

    def choose_mask_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("mask_folder_label"))
        if path:
            self.mask_folder_edit.setText(path)
            self._sync_run_enabled()

    def choose_mask_folder_wide(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("mask_folder_wide_folder_label"))
        if path:
            self.mask_folder_wide_edit.setText(path)
            self._sync_run_enabled()

    def choose_mask_rules(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self._("sanitize_config_title"), "",
            "Text Files (*.txt);;All Files (*)")
        if path:
            self.mask_rules_edit.setText(path)
            self._sync_run_enabled()

    def _sync_run_enabled(self):
        ready = bool(self.mask_folder_edit.text()) \
            and bool(self.mask_rules_edit.text())
        self.mask_run_button.setEnabled(ready)
        wide_ready = bool(self.mask_folder_wide_edit.text()) \
            and bool(self.mask_rules_edit.text())
        self.mask_folder_wide_run_button.setEnabled(wide_ready)
        docx_ready = bool(self.mask_docx_edit.text()) \
            and bool(self.mask_rules_edit.text())
        self.mask_docx_run_button.setEnabled(docx_ready)

    def _set_running(self, running: bool):
        self.mask_run_button.setEnabled(
            not running and bool(self.mask_folder_edit.text())
            and bool(self.mask_rules_edit.text()))
        self.mask_folder_wide_run_button.setEnabled(
            not running and bool(self.mask_folder_wide_edit.text())
            and bool(self.mask_rules_edit.text()))
        self.mask_docx_run_button.setEnabled(
            not running and bool(self.mask_docx_edit.text())
            and bool(self.mask_rules_edit.text()))
        self.mask_image_btn.setEnabled(not running)
        self.mask_status_label.setText(
            self._("mask_running") if running else "")
        self.mask_folder_wide_status_label.setText(
            self._("mask_running") if running else "")
        self.mask_docx_status_label.setText(
            self._("mask_running") if running else "")

    def run_folder_masking(self):
        """The folder flow, exactly the scan-row flow's engine call:
        same worker, same output root, same history save."""
        input_dir = Path(self.mask_folder_edit.text())
        if not input_dir.is_dir():
            QMessageBox.warning(
                self, self._("error_title"),
                self._("error_select_valid_folder"))
            return
        config_path = Path(self.mask_rules_edit.text())
        export_dir = Path(self.storage.get_setting("export_dir"))
        out_root = export_dir / (input_dir.name + "_sanitized")
        self._mask_input_dir = input_dir
        self._mask_config_path = config_path
        self._mask_out_root = out_root
        self._set_running(True)
        self.mask_result_label.setText("")
        self._mask_thread = QThread(self)
        self._mask_worker = SanitizeWorker(
            input_dir, config_path, out_root)
        self._mask_worker.moveToThread(self._mask_thread)
        self._mask_thread.started.connect(self._mask_worker.run)
        self._mask_worker.progress.connect(
            self.mask_status_label.setText)
        self._mask_worker.finished.connect(self._on_mask_finished)
        self._mask_worker.failed.connect(self._on_mask_failed)
        self._mask_worker.finished.connect(self._mask_thread.quit)
        self._mask_worker.failed.connect(self._mask_thread.quit)
        self._mask_thread.finished.connect(self._mask_thread.deleteLater)
        self._mask_thread.start()

    def _on_mask_finished(self, summary):
        message = masking_summary_text(summary, self._)
        self.mask_result_label.setText(message)
        if not summary["skipped"] and not summary.get("config_error"):
            self.storage.save_sanitization(
                summary, self._mask_input_dir,
                self._mask_config_path, self._mask_out_root)
            self.history_changed.emit()
        self._set_running(False)
        if summary.get("config_error"):
            QMessageBox.warning(self, self._("error_title"), message)
        else:
            QMessageBox.information(
                self, self._("sanitize_done_title"), message)

    def _on_mask_failed(self, message: str):
        self.mask_result_label.setText(message)
        self._set_running(False)
        QMessageBox.critical(self, self._("error_title"), message)

    def run_whole_folder_masking(self):
        """The 2.33.0 whole-folder flow: the engine processes the
        folder in one call (the same-value symbols span every file) and
        the receipt lands in the new output folder. An existing output
        name stops the run with the engine's own refusal."""
        input_dir = Path(self.mask_folder_wide_edit.text())
        if not input_dir.is_dir():
            QMessageBox.warning(
                self, self._("error_title"),
                self._("error_select_valid_folder"))
            return
        config_path = Path(self.mask_rules_edit.text())
        export_dir = Path(self.storage.get_setting("export_dir"))
        out_root = export_dir / (input_dir.name + "_masked")
        self._mask_wide_input_dir = input_dir
        self._mask_wide_config_path = config_path
        self._mask_wide_out_root = out_root
        self._set_running(True)
        self.mask_folder_wide_result_label.setText("")
        self.mask_folder_symbols_table.setRowCount(0)
        self.mask_folder_files_table.setRowCount(0)
        self._mask_wide_thread = QThread(self)
        self._mask_wide_worker = MaskFolderWorker(
            input_dir, config_path, out_root)
        self._mask_wide_worker.moveToThread(self._mask_wide_thread)
        self._mask_wide_thread.started.connect(self._mask_wide_worker.run)
        self._mask_wide_worker.progress.connect(
            self.mask_folder_wide_status_label.setText)
        self._mask_wide_worker.finished.connect(
            self._on_mask_wide_finished)
        self._mask_wide_worker.failed.connect(self._on_mask_wide_failed)
        self._mask_wide_worker.finished.connect(self._mask_wide_thread.quit)
        self._mask_wide_worker.failed.connect(self._mask_wide_thread.quit)
        self._mask_wide_thread.finished.connect(
            self._mask_wide_thread.deleteLater)
        self._mask_wide_thread.start()

    def _on_mask_wide_finished(self, result):
        self._set_running(False)
        if result.get("skipped"):
            message = self._("sanitize_skipped")
            self.mask_folder_wide_result_label.setText(message)
            QMessageBox.information(
                self, self._("sanitize_done_title"), message)
            return
        if result.get("config_error"):
            message = self._("sanitize_config_error",
                             err=result["config_error"])
            self.mask_folder_wide_result_label.setText(message)
            QMessageBox.warning(self, self._("error_title"), message)
            return
        if not result.get("ok"):
            # the engine's own refusal (an existing output folder, a
            # region rules file, an unreadable input) - one line, its
            # words
            message = result.get("stderr_line") \
                or self._("mask_folder_wide_failed", rc=result.get("rc"))
            self.mask_folder_wide_result_label.setText(message)
            QMessageBox.warning(self, self._("error_title"), message)
            return
        receipt = result.get("receipt") or {}
        rows = mask_folder_rows(receipt)
        self._fill_mask_wide_result(rows)
        summary = {
            "n_files": receipt.get("totals", {}).get("files", 0),
            "ok_count": receipt.get("totals", {}).get("files", 0),
            "masked_total": receipt.get("totals", {}).get("redactions", 0),
            "integrity_bad_count": sum(
                1 for f in receipt.get("files", [])
                if not f.get("byte_integrity_verified")),
            "failed": [], "skipped": False, "excluded": [],
            "config_error": None,
        }
        self.storage.save_sanitization(
            summary, self._mask_wide_input_dir,
            self._mask_wide_config_path, self._mask_wide_out_root)
        self.history_changed.emit()

    def _fill_mask_wide_result(self, rows):
        """The receipt rows in the page's result area: the totals lines
        (the name-match note joins when a file name matched), the
        symbol table and the per-file table - no body and no path."""
        lines = []
        for key, value in rows["totals"]:
            lines.append(f"{self._('mask_folder_total_' + key)}: {value}")
            if key == "name_matches" and value:
                lines.append(self._("mask_folder_name_matches_note"))
        self.mask_folder_wide_result_label.setText("\n".join(lines))
        symbols = rows["symbols"]
        self.mask_folder_symbols_table.setRowCount(len(symbols))
        for r, row in enumerate(symbols):
            for c, key in enumerate(("symbol", "occurrences", "files")):
                self.mask_folder_symbols_table.setItem(
                    r, c, QTableWidgetItem(str(row[key])))
        files = rows["files"]
        self.mask_folder_files_table.setRowCount(len(files))
        for r, row in enumerate(files):
            integrity = self._("sanitize_integrity_ok") if row["integrity"] \
                else self._("mask_folder_integrity_fail")
            for c, value in enumerate((row["index"], row["redactions"],
                                       integrity)):
                self.mask_folder_files_table.setItem(
                    r, c, QTableWidgetItem(str(value)))

    def _on_mask_wide_failed(self, message: str):
        self.mask_folder_wide_result_label.setText(message)
        self._set_running(False)
        QMessageBox.critical(self, self._("error_title"), message)

    # ------------------------------------------------------------------
    # the 2.37.0 Word document masking
    # ------------------------------------------------------------------

    def choose_mask_docx_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self._("mask_docx_input_label"), "",
            "Word Documents (*.docx);;All Files (*)")
        if path:
            self.mask_docx_edit.setText(path)
            self._sync_run_enabled()

    def choose_mask_docx_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("mask_docx_input_label"))
        if path:
            self.mask_docx_edit.setText(path)
            self._sync_run_enabled()

    def _fill_docx_table(self, rows):
        """Fill the docx receipt table: one row per item, the part
        words in the engine's own order first, then the receipt's own
        counts, the integrity and the residue."""
        table = self.mask_docx_table
        table.setRowCount(len(rows))
        for r, (item, value) in enumerate(rows):
            table.setItem(r, 0, QTableWidgetItem(str(item)))
            table.setItem(r, 1, QTableWidgetItem(str(value)))

    def run_docx_masking(self):
        """The Word document flow: a .docx file runs in one engine call
        (the image lane's single-file shape - the output lands in the
        export folder and an output of the same name is replaced), a
        folder rides the whole-folder worker with the two keep
        choices."""
        raw = self.mask_docx_edit.text()
        if not raw or not self.mask_rules_edit.text():
            return
        source = Path(raw)
        if source.is_dir():
            self._run_docx_folder(source)
            return
        if not source.is_file() or source.suffix.lower() != ".docx":
            QMessageBox.warning(
                self, self._("error_title"),
                self._("error_select_valid_folder"))
            return
        config_path = Path(self.mask_rules_edit.text())
        export_dir = Path(self.storage.get_setting("export_dir"))
        output_path = export_dir / (source.stem + "_sanitized.docx")
        self._set_running(True)
        self.mask_docx_status_label.setText(self._("mask_running"))
        result = mask_docx_run(
            source, config_path, output_path,
            keep_properties=self.mask_keep_properties_cb.isChecked(),
            keep_comments=self.mask_keep_comments_cb.isChecked())
        self._set_running(False)
        self.mask_docx_status_label.setText("")
        if result.get("skipped"):
            self.mask_docx_result_label.setText(
                self._("sanitize_skipped"))
            return
        if result.get("config_error"):
            self.mask_docx_result_label.setText(self._(
                "sanitize_config_error", err=result["config_error"]))
            return
        if not result["ok"]:
            message = self._("mask_docx_failed", rc=result["rc"])
            if result.get("stderr_line"):
                message += "\n" + result["stderr_line"]
            self.mask_docx_result_label.setText(message)
            return
        rows = docx_receipt_rows(result["receipt"])
        display = ([(name, count) for name, count in rows["parts"]]
                   + [(self._("mask_folder_total_redactions"),
                       rows["total_redactions"]),
                      (self._("mask_docx_item_removed_comments"),
                       rows["removed_comments"]),
                      (self._("mask_docx_item_removed_revisions"),
                       rows["removed_revisions"]),
                      (self._("mask_docx_item_emptied_properties"),
                       rows["emptied_properties"]),
                      (self._("mask_docx_item_unprocessed_parts"),
                       rows["unprocessed_parts"]),
                      (self._("mask_docx_item_integrity"),
                       self._("mask_docx_integrity_ok")
                       if rows["integrity_verified"]
                       else self._("mask_docx_integrity_bad")),
                      (self._("mask_docx_item_residue"), rows["residue"])])
        self._fill_docx_table(display)
        self.mask_docx_result_label.setText(self._("sanitize_done_label",
                                                   n=1, ok=1,
                                                   masked=rows["total_redactions"],
                                                   integrity=self._(
                                                       "sanitize_integrity_ok")
                                                   if rows["integrity_verified"]
                                                   else self._(
                                                       "sanitize_integrity_fail")))
        # the history row lands in the same history page (the image
        # lane's single-file convention: failures are recorded too)
        summary = {"n_files": 1, "ok_count": 1, "masked_total":
                   rows["total_redactions"], "integrity_bad_count":
                   0 if rows["integrity_verified"] else 1,
                   "failed": [], "skipped": False}
        self.storage.save_sanitization(
            summary, source.parent, config_path, export_dir)
        self.history_changed.emit()

    def _run_docx_folder(self, input_dir: Path):
        """The folder input rides the whole-folder worker with the two
        keep choices; the receipt shows in the folder-wide tables."""
        config_path = Path(self.mask_rules_edit.text())
        export_dir = Path(self.storage.get_setting("export_dir"))
        out_root = export_dir / (input_dir.name + "_masked")
        self._mask_docx_input = input_dir
        self._mask_docx_config_path = config_path
        self._mask_docx_out_root = out_root
        self._set_running(True)
        self.mask_docx_status_label.setText(self._("mask_running"))
        self.mask_docx_result_label.setText("")
        self.mask_docx_table.setRowCount(0)
        self._mask_docx_thread = QThread(self)
        self._mask_docx_worker = MaskFolderWorker(
            input_dir, config_path, out_root,
            keep_properties=self.mask_keep_properties_cb.isChecked(),
            keep_comments=self.mask_keep_comments_cb.isChecked())
        self._mask_docx_worker.moveToThread(self._mask_docx_thread)
        self._mask_docx_thread.started.connect(self._mask_docx_worker.run)
        self._mask_docx_worker.progress.connect(
            self.mask_docx_status_label.setText)
        self._mask_docx_worker.finished.connect(
            self._on_mask_docx_finished)
        self._mask_docx_worker.failed.connect(self._on_mask_docx_failed)
        self._mask_docx_worker.finished.connect(
            self._mask_docx_thread.quit)
        self._mask_docx_worker.failed.connect(
            self._mask_docx_thread.quit)
        self._mask_docx_thread.finished.connect(
            self._mask_docx_thread.deleteLater)
        self._mask_docx_thread.start()

    def _on_mask_docx_finished(self, result):
        self._set_running(False)
        self.mask_docx_status_label.setText("")
        if result.get("skipped"):
            self.mask_docx_result_label.setText(self._("sanitize_skipped"))
            return
        if result.get("config_error"):
            self.mask_docx_result_label.setText(self._(
                "sanitize_config_error", err=result["config_error"]))
            return
        if not result["ok"]:
            message = self._("mask_docx_failed", rc=result["rc"])
            if result.get("stderr_line"):
                message += "\n" + result["stderr_line"]
            self.mask_docx_result_label.setText(message)
            return
        receipt = result["receipt"]
        self._fill_mask_wide_result(mask_folder_rows(receipt))
        self.mask_docx_result_label.setText("")
        # the folder run's history lands in the same history page (the
        # whole-folder lane's convention)
        summary = {
            "n_files": receipt.get("totals", {}).get("files", 0),
            "ok_count": receipt.get("totals", {}).get("files", 0),
            "masked_total": receipt.get("totals", {}).get("redactions", 0),
            "integrity_bad_count": sum(
                1 for f in receipt.get("files", [])
                if not f.get("byte_integrity_verified")),
            "failed": [], "skipped": False, "excluded": [],
            "config_error": None,
        }
        self.storage.save_sanitization(
            summary, self._mask_docx_input,
            self._mask_docx_config_path, self._mask_docx_out_root)
        self.history_changed.emit()

    def _on_mask_docx_failed(self, message: str):
        self.mask_docx_result_label.setText(message)
        self._set_running(False)
        QMessageBox.critical(self, self._("error_title"), message)

    def shutdown_thread(self):
        """The window-close wind-down (the notes-page shape)."""
        for thread_attr, worker_attr in (("_mask_thread", "_mask_worker"),
                                         ("_mask_wide_thread",
                                          "_mask_wide_worker"),
                                         ("_mask_docx_thread",
                                          "_mask_docx_worker")):
            try:
                thread = getattr(self, thread_attr, None)
                running = thread is not None and thread.isRunning()
            except RuntimeError:
                running = False  # the wrapper's object is already gone
            if running:
                thread.quit()
                thread.wait(5000)

    def run_image_masking(self, image_path=None):
        """The image flow, exactly the scan-row flow's steps: PNG ->
        the region editor -> run.  The drop lane calls this with the
        dropped file's path."""
        if isinstance(image_path, bool):
            # the clicked signal hands over its checked flag, not a
            # path; only a real path skips the dialog (2.9.1: the
            # flag used to reach the dialog guard and the flow died
            # on Path(False) inside the region editor)
            image_path = None
        if image_path is None:
            image_path, _ = QFileDialog.getOpenFileName(
                self, self._("mask_image_dialog_title"), "",
                "PNG Images (*.png)")
            if not image_path:
                return
        editor_dialog = ImageRegionEditorDialog(
            image_path, self.lang, parent=self)
        if editor_dialog.exec() != QDialog.Accepted:
            return
        export_dir = Path(self.storage.get_setting("export_dir"))
        cfg_path, out_path = image_output_paths(image_path, export_dir)
        saved = editor_dialog.saved_config_path()
        if saved is None:
            cfg_path.write_text(editor_dialog.config_text(),
                                encoding="utf-8")
        else:
            cfg_path = saved
        if self._window is None:
            return
        result = self._window.run_image_sanitize(image_path, cfg_path,
                                                 out_path)
        if result["ok"]:
            message = (
                self._("sanitize_done_label", n=1, ok=1,
                       masked=result["masked_count"],
                       integrity=self._("image_integrity_measured"))
                + "\n" + self._("image_byte_not_applicable"))
        else:
            message = self._("sanitize_image_failed", rc=result["rc"])
        self.mask_result_label.setText(message)
        QMessageBox.information(self, self._("sanitize_done_title"),
                                message)


class StandaloneEditorWindow(QMainWindow):
    """The 2.9.0 standalone write window: the same editor page in its
    own top-level window (parent=None).  The main window stays usable;
    the note files are exclusive through the shared NoteWindowRegistry
    (one note lives in one window).  Closing asks the same save /
    discard / cancel question per unsaved tab; a cancel keeps the
    window open."""

    def __init__(self, lang, storage, registry, owner):
        super().__init__(None)
        self.lang = lang
        self.storage = storage
        self.registry = registry
        self.owner = owner
        self._closing = False
        self._open_another = None  # wired by the main window
        self.page = EditorPage(lang, storage)
        self.page.window_owner = owner
        self.page.note_registry = registry
        self.page.open_window_requested.connect(self._request_another)
        self.page.vault_changed.connect(lambda _p: self._sync_title())
        self.setCentralWidget(self.page)
        self._apply_saved_geometry()
        self._sync_title()

    def _request_another(self):
        if self._open_another is not None:
            self._open_another()

    def _sync_title(self):
        folder = self.page._vault.name if self.page._vault else ""
        if folder:
            self.setWindowTitle(self.page._("editor_window_title",
                                            folder=folder))
        else:
            self.setWindowTitle(self.page._("editor_tab"))

    # -- the per-kind geometry (the main window's restore rules)

    def _parse_saved_geometry(self):
        raw = None
        try:
            raw = self.storage.get_setting("editor_window_geometry")
        except Exception:
            return None
        if not raw or not isinstance(raw, str):
            return None
        m = re.match(r"^(-?\d+)x(-?\d+)(?:([+-]-?\d+)([+-]-?\d+))?$",
                     raw.strip())
        if m is None:
            return None
        saved = {"width": int(m.group(1)), "height": int(m.group(2))}
        saved["x"] = int(m.group(3) or 0)
        saved["y"] = int(m.group(4) or 0)
        return saved

    def _screen_rects(self):
        rects = []
        screen = self.screen()
        if screen is not None:
            g = screen.availableGeometry()
            rects.append(_GeoRect(g.x(), g.y(), g.width(), g.height()))
        return rects

    def _move_for_client_origin(self, geo):
        dx = dy = 0
        handle = self.windowHandle()
        if handle is None:
            try:
                self.winId()
                handle = self.windowHandle()
            except Exception:
                handle = None
        if handle is not None:
            try:
                m = handle.frameMargins()
                dx, dy = m.left(), m.top()
            except Exception:
                dx = dy = 0
        self.move(geo.x - dx, geo.y - dy)

    def _apply_saved_geometry(self):
        geo = compute_window_geometry(self._screen_rects(),
                                      self._parse_saved_geometry())
        self.resize(geo.width, geo.height)
        self._move_for_client_origin(geo)

    def _save_geometry(self):
        try:
            g = self.geometry()
            self.storage.set_setting(
                "editor_window_geometry",
                "%dx%d%+d%+d" % (g.width(), g.height(), g.x(), g.y()))
        except Exception:
            pass

    def close_with_confirm(self):
        """True when the window is (being) closed; False when a
        confirm was cancelled and the window stays open."""
        page = self.page
        while page.tabs.count():
            before = page.tabs.count()
            page._on_close_tab(page.tabs.count() - 1)
            if page.tabs.count() == before:
                return False
        if self.registry is not None:
            self.registry.release_owner(self.owner)
        page.shutdown_thread()
        self._save_geometry()
        self._closing = True
        self.close()
        self.deleteLater()
        return True

    def closeEvent(self, event):
        if self._closing:
            event.accept()
            return
        event.ignore()
        self.close_with_confirm()


class StandaloneNotesWindow(QMainWindow):
    """The 2.9.0 standalone browse window: the notes page in its own
    top-level window.  The observation writes nothing, so there is no
    exclusivity and nothing to confirm at close."""

    def __init__(self, lang, storage):
        super().__init__(None)
        self.lang = lang
        self.storage = storage
        self._closing = False
        self.page = NotesPage(lang, storage)
        self.page.open_window_requested.connect(self._request_another)
        self._open_another = None  # wired by the main window
        self.setCentralWidget(self.page)
        self._apply_saved_geometry()
        self._sync_title()
        self.page.notes_input_edit.textChanged.connect(
            lambda _t: self._sync_title())

    def _request_another(self):
        if self._open_another is not None:
            self._open_another()

    def _sync_title(self):
        text = self.page.notes_input_edit.text()
        folder = Path(text).name if text else ""
        if folder:
            self.setWindowTitle(self.page._("notes_window_title",
                                            folder=folder))
        else:
            self.setWindowTitle(self.page._("notes_tab"))

    def _parse_saved_geometry(self):
        raw = None
        try:
            raw = self.storage.get_setting("notes_window_geometry")
        except Exception:
            return None
        if not raw or not isinstance(raw, str):
            return None
        m = re.match(r"^(-?\d+)x(-?\d+)(?:([+-]-?\d+)([+-]-?\d+))?$",
                     raw.strip())
        if m is None:
            return None
        saved = {"width": int(m.group(1)), "height": int(m.group(2))}
        saved["x"] = int(m.group(3) or 0)
        saved["y"] = int(m.group(4) or 0)
        return saved

    def _screen_rects(self):
        rects = []
        screen = self.screen()
        if screen is not None:
            g = screen.availableGeometry()
            rects.append(_GeoRect(g.x(), g.y(), g.width(), g.height()))
        return rects

    def _move_for_client_origin(self, geo):
        dx = dy = 0
        handle = self.windowHandle()
        if handle is None:
            try:
                self.winId()
                handle = self.windowHandle()
            except Exception:
                handle = None
        if handle is not None:
            try:
                m = handle.frameMargins()
                dx, dy = m.left(), m.top()
            except Exception:
                dx = dy = 0
        self.move(geo.x - dx, geo.y - dy)

    def _apply_saved_geometry(self):
        geo = compute_window_geometry(self._screen_rects(),
                                      self._parse_saved_geometry())
        self.resize(geo.width, geo.height)
        self._move_for_client_origin(geo)

    def _save_geometry(self):
        try:
            g = self.geometry()
            self.storage.set_setting(
                "notes_window_geometry",
                "%dx%d%+d%+d" % (g.width(), g.height(), g.x(), g.y()))
        except Exception:
            pass

    def close_with_confirm(self):
        if self._closing:
            return True
        self.page.shutdown_thread()
        self._save_geometry()
        self._closing = True
        self.close()
        self.deleteLater()
        return True

    def closeEvent(self, event):
        if self._closing:
            event.accept()
            return
        event.ignore()
        self.close_with_confirm()


class _SidebarList(QListWidget):
    """The 2.5.0 sidebar list (§3.2): the arrow keys skip the
    non-selectable heading rows - a Down from はじめに lands on gate,
    never on the heading."""

    def keyPressEvent(self, event):  # noqa: N802 - Qt naming
        step = None
        if event.key() == QtCore.Qt.Key.Key_Down:
            step = 1
        elif event.key() == QtCore.Qt.Key.Key_Up:
            step = -1
        if step is not None:
            row = self.currentRow()
            while True:
                row += step
                if not (0 <= row < self.count()):
                    return  # the edge: stay put
                if self.item(row).flags() & QtCore.Qt.ItemFlag.ItemIsSelectable:
                    self.setCurrentRow(row)
                    return
        super().keyPressEvent(event)


class ManualPage(QWidget):
    """The 2.32.0 manual page: the bundled chapters on the left, the
    chapter body on the right through the same offline preview surface
    the notes use (nothing here loads from outside).  The language
    resolves per screen (the locale's language, then ``en``, then
    ``ja``), the search filters the chapter list in place (the chapter
    order never changes), the ``[[...]]`` links jump between chapters,
    and a chapter file that breaks the closed shape shows the one-line
    notice instead of raising - the page itself never fails."""

    def __init__(self, lang: str, manual_dir=None, parent=None):
        super().__init__(parent)
        self._lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self._chapters = ()
        self._shown = ()
        self._load_failed = False
        # 2.36.0: the help page's "open this chapter" names one section
        # - the pending heading rides the next chapter render and the
        # last opened heading stays readable for the display
        self._pending_section = None
        self._last_section = None
        # 2.33.1: the language resolution - the screen's locale reads
        # first, then ``en``, then ``ja``; a fixture directory counts
        # as the home language.  A base with no language directory
        # falls back to the Japanese path, whose missing chapters show
        # the load-failed notice instead of raising.
        if manual_dir is not None:
            self._manual_language = "ja"
        else:
            try:
                manual_dir, self._manual_language = \
                    sieve_tray_manual.resolve_manual_dir(
                        lang, sieve_tray_manual.manual_base())
            except ValueError:
                manual_dir = sieve_tray_manual.default_manual_dir()
                self._manual_language = "ja"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 8)
        # a non-Japanese screen reading the Japanese chapters shows the
        # one-line notice; an English screen reading English chapters
        # shows none
        self.manual_notice_label = QLabel("")
        if self._manual_language == "ja" and lang != "ja":
            self.manual_notice_label.setVisible(True)
            self.manual_notice_label.setText(self._("manual_lang_notice"))
        else:
            self.manual_notice_label.setVisible(False)
        layout.addWidget(self.manual_notice_label)

        search_row = QHBoxLayout()
        self.manual_search_edit = QLineEdit()
        self.manual_search_edit.setPlaceholderText(
            self._("manual_search_placeholder"))
        self.manual_search_edit.setClearButtonEnabled(True)
        self.manual_search_edit.setAccessibleName("chapter search")
        # 2.34.0: the search glass rides the chapter search field.
        self.manual_search_edit.addAction(
            icons.icon("search", 16),
            QLineEdit.ActionPosition.LeadingPosition)
        search_row.addWidget(self.manual_search_edit, stretch=1)
        layout.addLayout(search_row)

        self.manual_empty_label = QLabel("")
        self.manual_empty_label.setVisible(False)
        layout.addWidget(self.manual_empty_label)

        self.manual_split = QSplitter(Qt.Orientation.Horizontal)
        self.manual_chapter_list = QListWidget()
        self.manual_chapter_list.setAccessibleName("chapter list")
        self.manual_preview = _PreviewPane(self._, title_key=None,
                                           show_buttons=False)
        self.manual_preview.link_activated.connect(self._on_chapter_link)
        self.manual_split.addWidget(self.manual_chapter_list)
        self.manual_split.addWidget(self.manual_preview)
        self.manual_split.setStretchFactor(0, 0)
        self.manual_split.setStretchFactor(1, 1)
        self.manual_split.setSizes([280, 620])
        layout.addWidget(self.manual_split, stretch=1)

        self.manual_chapter_list.currentRowChanged.connect(
            self._on_chapter_selected)
        self.manual_search_edit.textChanged.connect(self._apply_search)

        self.load_chapters(manual_dir)

    def load_chapters(self, manual_dir):
        """Read the chapter files; a broken file shows the one-line
        notice and an empty list (the page never raises)."""
        try:
            self._chapters = sieve_tray_manual.load_chapters(manual_dir)
        except ValueError:
            self._chapters = ()
            self._load_failed = True
        self._apply_search()

    def _apply_search(self):
        self._shown = sieve_tray_manual.search_chapters(
            self._chapters, self.manual_search_edit.text())
        self.manual_chapter_list.blockSignals(True)
        self.manual_chapter_list.clear()
        for chapter in self._shown:
            self.manual_chapter_list.addItem(
                QListWidgetItem(chapter["title"]))
        self.manual_chapter_list.blockSignals(False)
        if not self._shown:
            self.manual_empty_label.setText(
                self._("manual_load_failed") if self._load_failed
                else self._("manual_search_empty"))
        self.manual_empty_label.setVisible(not self._shown)
        if self._shown:
            self.manual_chapter_list.setCurrentRow(0)
        else:
            self.manual_preview.set_title("")
            self.manual_preview.set_result(
                {"html": "", "links": [], "headings": []})

    def _on_chapter_selected(self, row: int) -> None:
        if not (0 <= row < len(self._shown)):
            return
        chapter = self._shown[row]
        self.manual_preview.set_title(chapter["title"])
        out = editor.render_preview(chapter["body"], {"broken_links": []})
        # 2.36.0: every heading carries its anchor id, so a fragment
        # can bring one section up; a pending section from the help
        # page's "open this chapter" rides this render once
        out = dict(out, html=sieve_tray_help.inject_section_anchors(
            out["html"]))
        fragment = None
        if self._pending_section is not None:
            fragment = sieve_tray_help.section_fragment(
                out["headings"], self._pending_section)
            self._last_section = self._pending_section
            self._pending_section = None
        else:
            self._last_section = None
        self.manual_preview.set_result(out, fragment=fragment)

    def _on_chapter_link(self, link: dict) -> None:
        # the click rides the viewer's own signal; the chapter switch
        # re-renders the preview, so the navigation defers one event-
        # loop turn out of the viewer's callback (the pane never
        # reloads itself inside the click)
        QtCore.QTimer.singleShot(
            0, lambda: self.select_chapter(link.get("target")))

    def select_chapter(self, chapter_id) -> None:
        """Select the chapter by id; a chapter the current search hides
        comes back by clearing the search first."""
        if not chapter_id:
            return
        row = next((i for i, chapter in enumerate(self._shown)
                    if chapter["chapter_id"] == chapter_id), None)
        if row is None and self._shown != self._chapters:
            self.manual_search_edit.clear()
            row = next((i for i, chapter in enumerate(self._shown)
                        if chapter["chapter_id"] == chapter_id), None)
        if row is not None:
            self.manual_chapter_list.setCurrentRow(row)

    def select_chapter_for_page(self, page_id) -> None:
        """The per-page help link: the chapter whose page is page_id."""
        chapter = sieve_tray_manual.chapter_for_page(self._chapters, page_id)
        if chapter is not None:
            self.select_chapter(chapter["chapter_id"])

    def select_chapter_section(self, chapter_id, heading_text) -> None:
        """2.36.0: the help page's "open this chapter" - the chapter
        selects as usual and the preview brings the section's heading
        up (the render loads with the heading's own anchor fragment).
        A chapter the current search hides comes back by clearing the
        search first, like ``select_chapter``; a chapter that is not
        there at all leaves no pending section behind."""
        if not chapter_id:
            return
        self._pending_section = str(heading_text or "")
        self.select_chapter(chapter_id)
        row = self.manual_chapter_list.currentRow()
        current = self._shown[row] if 0 <= row < len(self._shown) else None
        if current is None or current["chapter_id"] != chapter_id:
            self._pending_section = None

    def chapter_count(self) -> int:
        """The loaded chapters' count (the structural check's read)."""
        return len(self._chapters)


class HelpPage(QWidget):
    """The 2.36.0 help page: the screen that finds a screen.  From the
    top, the purpose cards (the registered intents of
    ``sieve_tray_help.HELP_INTENTS``, in the table's own order - the
    cards move straight to their page), the question line (Enter or
    the search button) and the answer cards (at most three sections of
    the bundled manual, with the excerpt and the two buttons).

    The answers come from the pure ``sieve_tray_help.help_answers``
    over the same chapters the manual page reads, so the screen's
    language decides the searched manual and a Japanese screen never
    shows an English section.  Nothing here reaches outside the app,
    reads a file's contents or keeps an earlier question; the same
    question always builds the same cards.  When nothing matches, the
    one-line notice appears and the purpose cards stay.
    """

    def __init__(self, lang: str, parent=None):
        super().__init__(parent)
        self.lang = lang
        self._ = lambda key, **kw: tr(lang, key, **kw)
        self._win = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 8)
        caption = QLabel(self._("help_intents_caption"))
        caption.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(caption)

        # the purpose cards: one push button per registered intent, in
        # the registration table's own fixed order (the grid carries
        # three columns; the button's tooltip names the page it opens)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.help_intent_buttons = {}
        for position, (intent_id, text, page) in enumerate(
                sieve_tray_help.intent_rows(self.lang)):
            button = QPushButton(text)
            button.setAccessibleName("help purpose card")
            button.setToolTip(self._page_name(lang, page))
            button.clicked.connect(
                lambda _checked=False, k=page: self._open_page(k))
            grid.addWidget(button, position // 3, position % 3)
            self.help_intent_buttons[intent_id] = button
        layout.addLayout(grid)

        # the question line: Enter or the button runs the search
        search_row = QHBoxLayout()
        self.help_search_edit = QLineEdit()
        self.help_search_edit.setPlaceholderText(
            self._("help_search_placeholder"))
        self.help_search_edit.setClearButtonEnabled(True)
        self.help_search_edit.setAccessibleName("help question")
        self.help_search_edit.addAction(
            icons.icon("search", 16),
            QLineEdit.ActionPosition.LeadingPosition)
        self.help_search_edit.returnPressed.connect(self.run_search)
        self.help_search_btn = QPushButton(self._("help_search_button"))
        self.help_search_btn.setAccessibleName("help search")
        self.help_search_btn.clicked.connect(self.run_search)
        search_row.addWidget(self.help_search_edit, stretch=1)
        search_row.addWidget(self.help_search_btn)
        layout.addLayout(search_row)

        # the answers: the notice for the zero-hit screen, the caption
        # and one card per answer, rebuilt on every search
        self.help_not_found_label = QLabel("")
        self.help_not_found_label.setTextFormat(Qt.TextFormat.PlainText)
        self.help_not_found_label.setVisible(False)
        layout.addWidget(self.help_not_found_label)
        self.help_answers_caption = QLabel("")
        self.help_answers_caption.setTextFormat(Qt.TextFormat.PlainText)
        self.help_answers_caption.setVisible(False)
        layout.addWidget(self.help_answers_caption)
        self.help_answer_cards = []
        self.help_answers_area = QWidget()
        self.help_answers_layout = QVBoxLayout(self.help_answers_area)
        self.help_answers_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.help_answers_area)
        layout.addStretch(1)

    # -- helpers --------------------------------------------------------

    def _(self, key, **kwargs):
        return tr(self.lang, key, **kwargs)

    @staticmethod
    def _page_name(lang, page):
        """The page's display name for the card tooltip; a name the
        registration table does not carry (a broken intent) reads as
        the page key itself."""
        for d in PAGE_DEFS:
            if d["kind"] == "page" and d["key"] == page:
                name_key = d["name_key"]
                return tr(lang, name_key, n=0) \
                    if page in _COUNTED_PAGES else tr(lang, name_key)
        return str(page)

    def set_window(self, win) -> None:
        """The MainWindow callback (the card moves and the answer's
        two buttons read the manual page's chapters off it)."""
        self._win = win

    def _open_page(self, key: str) -> None:
        if self._win is not None:
            self._win._select_page(key)

    def _chapters(self) -> tuple:
        """The manual page's chapters - the screen language's manual
        (the same source the quick-jump palette reads)."""
        if self._win is None:
            return ()
        return getattr(self._win.manual_page, "_chapters", ()) or ()

    # -- the search -----------------------------------------------------

    def run_search(self) -> None:
        """One question: the pure answers build the cards.  A blank
        line searches nothing - the cards-only screen comes back with
        neither answers nor the zero-hit notice."""
        query = self.help_search_edit.text()
        if not query.strip():
            self._show_answers((), searched=False)
            return
        self._show_answers(sieve_tray_help.help_answers(
            query, self._chapters(), self.lang), searched=True)

    def _clear_answer_cards(self) -> None:
        while self.help_answers_layout.count():
            item = self.help_answers_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.help_answer_cards = []

    def _show_answers(self, answers, searched=True) -> None:
        """Rebuild the answer area: the notice rides the searched
        screen that found nothing, the caption and the cards ride the
        answers.  The purpose cards above stay put in every case."""
        self._clear_answer_cards()
        found = bool(answers)
        self.help_not_found_label.setVisible(searched and not found)
        if searched and not found:
            self.help_not_found_label.setText(self._("help_not_found"))
        self.help_answers_caption.setVisible(found)
        if found:
            self.help_answers_caption.setText(self._("help_results_caption"))
        for answer in answers:
            card = QFrame()
            card.setFrameShape(QFrame.Shape.StyledPanel)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(8, 6, 8, 6)
            chapter_label = QLabel(answer["chapter_title"])
            chapter_label.setTextFormat(Qt.TextFormat.PlainText)
            chapter_label.setStyleSheet("color: #6b7480;")
            card_layout.addWidget(chapter_label)
            heading_label = QLabel(answer["heading"])
            heading_label.setTextFormat(Qt.TextFormat.PlainText)
            heading_label.setAccessibleName("help answer heading")
            font = heading_label.font()
            font.setBold(True)
            heading_label.setFont(font)
            card_layout.addWidget(heading_label)
            excerpt_label = QLabel(answer["excerpt"])
            excerpt_label.setTextFormat(Qt.TextFormat.PlainText)
            excerpt_label.setWordWrap(True)
            card_layout.addWidget(excerpt_label)
            buttons = QHBoxLayout()
            open_btn = QPushButton(self._("help_open_chapter"))
            open_btn.setAccessibleName("open help chapter")
            open_btn.clicked.connect(
                lambda _checked=False, a=dict(answer):
                self._open_chapter(a))
            buttons.addWidget(open_btn)
            page_btn = None
            if answer["page"]:
                page_btn = QPushButton(self._("help_open_page"))
                page_btn.setAccessibleName("go to help page")
                page_btn.clicked.connect(
                    lambda _checked=False, k=answer["page"]:
                    self._open_page(k))
                buttons.addWidget(page_btn)
            buttons.addStretch(1)
            card_layout.addLayout(buttons)
            self.help_answers_layout.addWidget(card)
            self.help_answer_cards.append({
                "frame": card,
                "chapter_id": answer["chapter_id"],
                "heading": answer["heading"],
                "open_btn": open_btn,
                "page_btn": page_btn,
            })

    def _open_chapter(self, answer) -> None:
        """The 「この章を開く」 click: the manual page opens with the
        answer's section brought up."""
        if self._win is None:
            return
        self._win._select_page("manual")
        self._win.manual_page.select_chapter_section(
            answer["chapter_id"], answer["heading"])


class QuickJumpPalette(QDialog):
    """The 2.34.0 quick-jump palette (Ctrl/Cmd+K): a small search
    window over the pages, the manual chapters and the existing note
    records - the open tabs (newest first) and the tabs that hold
    bookmarks; the note bodies never take part.  Typing narrows
    through the pure ``palette_rows`` (the same input always builds
    the same rows), Up/Down move the selection, Enter jumps, Esc
    closes.  The kind word (page / manual / note) rides every row."""

    def __init__(self, win):
        super().__init__(win)
        self._win = win
        self.setWindowTitle(win._("palette_title"))
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        self.jump_edit = QLineEdit()
        self.jump_edit.setPlaceholderText(win._("palette_placeholder"))
        self.jump_edit.setAccessibleName("quick jump search")
        self.jump_edit.setClearButtonEnabled(True)
        layout.addWidget(self.jump_edit)
        self.jump_list = QListWidget()
        self.jump_list.setAccessibleName("quick jump results")
        self.jump_list.itemActivated.connect(self._jump)
        self.jump_list.itemDoubleClicked.connect(self._jump)
        layout.addWidget(self.jump_list, stretch=1)
        # one row taller than the not-found screen: the palette stays
        # a small window over every input
        self.resize(460, 280)
        self.jump_edit.textChanged.connect(self._rebuild)
        self.jump_edit.installEventFilter(self)
        self._rebuild()

    # -- the sources (the existing records, read on each rebuild) ----
    def _palette_pages(self) -> tuple:
        """The registration table's page rows with their display
        names, in the sidebar order."""
        win = self._win
        return tuple(
            (d["key"],
             win._(d["name_key"], n=0) if key in _COUNTED_PAGES
             else win._(d["name_key"]),
             win._(d["tip_key"]))
            for key, d in ((d["key"], d) for d in PAGE_DEFS)
            if d.get("kind") == "page")

    def _palette_chapters(self) -> tuple:
        """The bundled manual's chapters, in the bundled order."""
        return tuple(getattr(self._win.manual_page, "_chapters", ()) or ())

    def _palette_recent_notes(self) -> tuple:
        """The open tabs' relative paths, newest first - the tabs are
        the app's own record of what the reader opened last."""
        win = self._win
        page = win.editor_page
        return tuple(
            page.tabs.widget(i).relpath
            for i in range(page.tabs.count() - 1, -1, -1)
            if isinstance(page.tabs.widget(i), _NoteEditor))

    def _palette_bookmarked_notes(self) -> tuple:
        """The tabs that hold bookmarks, in the tab order - the marks
        live in the tab's own state (the 2.26.0 records)."""
        win = self._win
        page = win.editor_page
        return tuple(
            page.tabs.widget(i).relpath
            for i in range(page.tabs.count())
            if isinstance(page.tabs.widget(i), _NoteEditor)
            and page.tabs.widget(i).bookmarks)

    # -- the build -----------------------------------------------------
    def _rebuild(self) -> None:
        """Fill the list from the pure rows: the label rides the
        current language, the kind word follows it, the not-found row
        is never selectable."""
        win = self._win
        rows = palette_rows(
            self.jump_edit.text(), self._palette_pages(),
            self._palette_chapters(), self._palette_recent_notes(),
            self._palette_bookmarked_notes(), win._("palette_not_found"))
        self.jump_list.clear()
        kind_labels = {"page": win._("palette_kind_page"),
                       "chapter": win._("palette_kind_chapter"),
                       "note": win._("palette_kind_note")}
        for kind, payload, label, detail in rows:
            if kind == "none":
                # the not-found row: the label carries the word, no
                # kind follows it
                item = QListWidgetItem(label)
            else:
                item = QListWidgetItem(
                    "%s (%s)" % (label, kind_labels[kind]))
            item.setData(QtCore.Qt.ItemDataRole.UserRole, (kind, payload))
            if detail:
                item.setToolTip(detail)
            if kind == "none":
                item.setFlags(item.flags()
                              & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
                item.setForeground(QColor("#6b7480"))
            self.jump_list.addItem(item)
        if self.jump_list.count():
            first = self.jump_list.item(0)
            if first.flags() & QtCore.Qt.ItemFlag.ItemIsSelectable:
                self.jump_list.setCurrentRow(0)
            else:
                self.jump_list.setCurrentRow(-1)

    def reopen(self) -> None:
        """Show the palette again: the input clears, the rows rebuild
        (the newest records ride in), the window recentres."""
        self.jump_edit.blockSignals(True)
        self.jump_edit.clear()
        self.jump_edit.blockSignals(False)
        self._rebuild()
        self.show()
        self.raise_()
        self.jump_edit.setFocus()

    def eventFilter(self, obj, event):  # noqa: N802 - Qt naming
        """The keyboard: Up/Down move the selection, Enter jumps with
        the current row, Esc closes (the dialog's own handling)."""
        if obj is self.jump_edit and event.type() \
                == QtCore.QEvent.Type.KeyPress:
            key = event.key()
            if key in (QtCore.Qt.Key.Key_Down, QtCore.Qt.Key.Key_Up):
                row = self.jump_list.currentRow()
                step = 1 if key == QtCore.Qt.Key.Key_Down else -1
                while True:
                    row += step
                    if not (0 <= row < self.jump_list.count()):
                        break
                    if self.jump_list.item(row).flags() \
                            & QtCore.Qt.ItemFlag.ItemIsSelectable:
                        self.jump_list.setCurrentRow(row)
                        break
                return True
            if key in (QtCore.Qt.Key.Key_Return, QtCore.Qt.Key.Key_Enter):
                self._jump(self.jump_list.currentItem())
                return True
        return super().eventFilter(obj, event)

    def _jump(self, item) -> None:
        """The chosen row moves the app: a page selects itself, a
        chapter opens the manual page at that chapter, a note opens
        its tab (the existing note records, no body search)."""
        if item is None:
            return
        kind, payload = item.data(QtCore.Qt.ItemDataRole.UserRole)
        win = self._win
        if kind == "page":
            win._select_page(payload)
        elif kind == "chapter":
            win._select_page("manual")
            win.manual_page.select_chapter(payload)
        elif kind == "note":
            win._select_page("editor")
            win.editor_page.open_note_relpath(payload)
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self, storage: Storage | None = None, lang=None):
        super().__init__()
        self.storage = storage if storage is not None else Storage()
        # v2.0.0: optional explicit language override (tests pass it;
        # the default stays the stored setting).
        self.lang = (normalize_language(lang)
                     if lang else normalize_language(
                         self.storage.get_setting("language")))
        self._ = lambda key, **kw: tr(self.lang, key, **kw)
        # 2.24.0: the appearance rides the stored choice before the
        # pages build (the widgets pick the palette up as they come)
        apply_appearance(QApplication.instance(),
                         self.storage.get_setting("appearance"))

        self.setWindowTitle(self._("window_title"))
        self._pending_geometry = None
        self._apply_window_geometry()

        icon_path = resource_path("assets/icon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # v2.1.0 (addendum §3.1): the Window menu sits left of Help and
        # offers the reset-to-initial-size action (macOS NoRole).
        window_menu = self.menuBar().addMenu(self._("window_menu"))
        reset_action = QAction(self._("window_reset_action"), self)
        reset_action.setMenuRole(QAction.NoRole)
        reset_action.triggered.connect(self._reset_window_geometry)
        window_menu.addAction(reset_action)
        # v2.2.0 (request §3.7): the settings leave the scan row and
        # ride the menu.  macOS relocates a PreferencesRole action into
        # the application menu (設定…); Windows/Linux keep it in the
        # window menu - the host the design ruling names ("ツール" or
        # the window-menu equivalent; the standard Qt idiom).
        settings_action = QAction(self._("settings_menu_action"), self)
        settings_action.setMenuRole(QAction.PreferencesRole)
        settings_action.triggered.connect(self.open_settings)
        window_menu.addAction(settings_action)
        # 2.34.0 (the quick-jump palette): the Ctrl/Cmd+K shortcut
        # opens the palette from anywhere - the application context
        # keeps it alive while a text field holds the focus, and the
        # menu item keeps it reachable without the keyboard.  The key
        # stays free: the measured keyboard map holds no other
        # Ctrl/Cmd+K (the editor's Ctrl+Shift+K deletes a line, a
        # different key), so nothing else loses the shortcut, and Qt
        # hands a future widget-scoped assignment priority over this
        # one - the editor-first reading a future clash would follow.
        self._act_palette = QAction(self._("palette_menu_action"), self)
        self._act_palette.setMenuRole(QAction.NoRole)
        self._act_palette.setShortcut(QKeySequence("Ctrl+K"))
        self._act_palette.setShortcutContext(
            Qt.ShortcutContext.ApplicationShortcut)
        self._act_palette.triggered.connect(self.open_palette)
        window_menu.addAction(self._act_palette)

        help_menu = self.menuBar().addMenu(self._("help_menu"))
        about_action = QAction(self._("about_action"), self)
        about_action.setMenuRole(QAction.AboutRole)
        about_action.triggered.connect(self.open_about)
        help_menu.addAction(about_action)

        self._thread: QThread | None = None
        self._worker: ScanWorker | None = None
        self._last_result: ScanResult | None = None
        self._scan_running = False

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- folder picker row ---
        picker_row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        self.path_edit.setPlaceholderText(self._("select_folder_placeholder"))
        browse_btn = QPushButton(self._("browse_folder"))
        icons.attach(browse_btn, "open")
        browse_btn.clicked.connect(self.choose_folder)
        # v0.9.0: file-selection mode (audit lane works on a single
        # document, so users can pick a file without grouping).
        choose_files_btn = QPushButton(self._("choose_files_button"))
        choose_files_btn.clicked.connect(self.start_scan_files)
        self.run_btn = QPushButton(self._("run_scan"))
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self.start_scan)
        # 2.9.0: the two masking buttons left this row for the masking
        # page (mask) - keeping them here would make two entries for
        # one operation.
        picker_row.addWidget(self.path_edit, stretch=1)
        picker_row.addWidget(browse_btn)
        picker_row.addWidget(choose_files_btn)
        picker_row.addWidget(self.run_btn)
        # v2.2.0 (request §3.7, the 2026-11-11 plan B ruling): the scan
        # operation row rides a container of its own so the window can
        # show it on the scan pages only (doc / code / text / audit)
        # and hide it on every other page.  The settings button left
        # the row for the menu (the action above); the buttons keep
        # their order (input -> run -> result), which the §2-4
        # measurement already showed.
        self._scan_page_keys = frozenset(
            {"doc", "code", "text", "audit"})
        self.scan_row_widget = QWidget()
        scan_row_layout = QVBoxLayout(self.scan_row_widget)
        scan_row_layout.setContentsMargins(0, 0, 0, 0)
        scan_row_layout.addLayout(picker_row)
        layout.addWidget(self.scan_row_widget)

        # --- results / history navigation -----------------------------
        # v2.1.0 (addendum 2 = §3.15): the tab row becomes a left sidebar
        # (a QListWidget equivalent) and a right page stack.  The pages
        # themselves, the top scan row and the log are unchanged (§1.4).
        # The selected row carries an explicit background and text
        # colour: naming ::item:selected at all makes Qt drop the OS
        # highlight, so without it the selected row paints its white
        # text over the light sidebar background and the row (e.g. the
        # tail pages) turns near-invisible (measured 2026-11-10).
        # The 2026-11-10 follow-up: the rows return to the
        # original 6px padding (26px rows - nine rows still fit the
        # 323-329px viewport, and 20px rows are cramped click targets),
        # and because the sidebar background is a FIXED #f5f6f8, every
        # row state names an explicit text colour - under an OS dark
        # palette the palette text would turn white and vanish on that
        # light background (normal, disabled and selected alike; the
        # background itself stays fixed, so one colour set serves both
        # palettes - the dark-palette offscreen renders prove it).
        self.sidebar = _SidebarList()
        self.sidebar.setObjectName("page_sidebar")
        self.sidebar.setHorizontalScrollBarPolicy(
            QtCore.Qt.ScrollBarAlwaysOff)
        self.sidebar.setTextElideMode(QtCore.Qt.ElideRight)
        # 2.5.0: the uniform item sizes are gone - the heading rows
        # carry a smaller font, so the row heights differ and the
        # scroll range must follow the real heights (the stale uniform
        # range kept the tail rows out of the viewport's reach)
        self.sidebar.setStyleSheet(
            "#page_sidebar { background: #f5f6f8; }"
            "#page_sidebar::item { padding: 6px 8px;"
            " color: #1a2029; }"
            "#page_sidebar::item:selected { font-weight: bold;"
            " border-left: 3px solid #334455;"
            " background: #dbe3ec; color: #1a2029; }"
            "#page_sidebar::item:disabled { color: #82898f; }")
        self.sidebar.setAccessibleName("page navigation")
        self.sidebar.currentRowChanged.connect(
            self._on_sidebar_row_changed)
        self.pages = QStackedWidget()
        self._page_keys: list = []
        self._page_name_keys: dict = {}
        self._page_widgets: dict = {}
        for pos in range(1, 10):
            shortcut = QShortcut(QKeySequence("Ctrl+%d" % pos), self)
            shortcut.setContext(QtCore.Qt.ApplicationShortcut)
            shortcut.activated.connect(
                lambda pos=pos: self._select_page_at(pos))

        self.doc_table = self._make_table(
            [self._("doc_header_file"), self._("doc_header_mask"),
             self._("doc_header_status")])
        self.doc_table.cellDoubleClicked.connect(self._on_doc_row_activated)
        self.doc_filter_edit = QLineEdit()
        self.doc_filter_edit.setPlaceholderText(self._("filter_by_filename"))
        self.doc_filter_edit.textChanged.connect(self._apply_doc_filter)
        self.doc_flagged_only_cb = QCheckBox(self._("flagged_only"))
        self.doc_flagged_only_cb.stateChanged.connect(self._apply_doc_filter)
        self._register_page(
            "doc",
            self._make_filterable_tab(
                self.doc_table, self.doc_filter_edit,
                self.doc_flagged_only_cb))

        self.code_table = self._make_table(
            [self._("code_header_a"), self._("code_header_b"),
             self._("code_header_mask")])
        self.code_table.cellDoubleClicked.connect(self._on_code_row_activated)
        self.code_filter_edit = QLineEdit()
        self.code_filter_edit.setPlaceholderText(self._("filter_by_filename"))
        self.code_filter_edit.textChanged.connect(self._apply_code_filter)
        self._register_page(
            "code",
            self._make_filterable_tab(self.code_table,
                                      self.code_filter_edit))

        self.text_table = self._make_table(
            [self._("text_header_a"), self._("text_header_b"),
             self._("text_header_signal"), self._("text_header_pattern")])
        self.text_table.cellDoubleClicked.connect(self._on_text_row_activated)
        self.text_filter_edit = QLineEdit()
        self.text_filter_edit.setPlaceholderText(self._("filter_by_filename"))
        self.text_filter_edit.textChanged.connect(self._apply_text_filter)
        self._register_page(
            "text",
            self._make_filterable_tab(self.text_table,
                                      self.text_filter_edit))

        # v0.8.0: Quantifier Audit tab. One row per flagged sentence
        # across all scanned .txt/.md files. Double-click opens a
        # DetailDialog with a separate Certainty Markers section.
        self.audit_table = self._make_table(
            [self._("audit_header_file"), self._("audit_header_sentence"),
             self._("audit_header_signal"), self._("audit_header_pattern"),
             self._("audit_header_backing"), self._("audit_header_scope"),
             self._("audit_header_certainty")])
        self.audit_table.cellDoubleClicked.connect(self._on_audit_row_activated)
        self.audit_filter_edit = QLineEdit()
        self.audit_filter_edit.setPlaceholderText(self._("filter_by_filename"))
        self.audit_filter_edit.textChanged.connect(self._apply_audit_filter)
        self._register_page(
            "audit",
            self._make_filterable_tab(self.audit_table,
                                      self.audit_filter_edit))

        self.history_table = self._make_table([
            self._("history_header_timestamp"), self._("history_header_folder"),
            self._("history_header_groups"), self._("history_header_docs"),
            self._("history_header_code_pairs"), self._("history_header_text_pairs"),
            self._("history_header_audit"),
        ])
        self.history_table.cellDoubleClicked.connect(self._on_history_row_activated)
        # v0.9.0: wrap the history table in a container with a 'Clear'
        # button beneath it (PLAN D93 - Sanitize History also has one).
        self.history_clear_btn = QPushButton(self._("history_clear"))
        self.history_clear_btn.clicked.connect(self._on_history_clear)
        history_container = QWidget()
        history_layout = QVBoxLayout(history_container)
        history_layout.setContentsMargins(0, 0, 0, 0)
        history_layout.addWidget(self.history_table, stretch=1)
        history_layout.addWidget(self.history_clear_btn)
        # 2.40.0: the property operations' history (one table under the
        # scan runs): the action, the key names, the counts, the
        # timestamp and the undo flag - the values the keys carry
        # never enter the table
        self.props_history_caption = QLabel(
            self._("props_history_caption"))
        history_layout.addWidget(self.props_history_caption)
        self.props_history_table = self._make_table([
            self._("props_history_col_ts"),
            self._("props_history_col_vault"),
            self._("props_history_col_action"),
            self._("props_history_col_key"),
            self._("props_history_col_changed"),
            self._("props_history_col_undo"),
        ])
        history_layout.addWidget(self.props_history_table, stretch=1)
        self._register_page("history", history_container)
        self.sanitize_history_table = self._make_table([
            self._("history_header_timestamp"),
            self._("history_header_folder"),
            self._("sanitize_history_header_config"),
            self._("sanitize_history_header_output"),
            self._("sanitize_history_header_files"),
            self._("sanitize_history_header_masked"),
            self._("sanitize_history_header_integrity"),
        ])
        self.sanitize_history_clear_btn = QPushButton(
            self._("sanitize_history_clear"))
        self.sanitize_history_clear_btn.clicked.connect(
            self._on_sanitize_history_clear)
        sanitize_history_container = QWidget()
        sanitize_history_layout = QVBoxLayout(sanitize_history_container)
        sanitize_history_layout.setContentsMargins(0, 0, 0, 0)
        sanitize_history_layout.addWidget(self.sanitize_history_table, stretch=1)
        sanitize_history_layout.addWidget(self.sanitize_history_clear_btn)
        self._register_page("sanitize_history",
                            sanitize_history_container)

        # --- Crowd tab (sieve-crowd integration): select a table,
        # inspect it, edit the k-anonymity config as JSON, measure
        # (dry-run), then run in the background. Refused runs are a
        # normal result, not an error.
        self._crowd_input_path = None
        self._crowd_header = None
        self._crowd_rows = None
        self._crowd_fmt = None
        self._crowd_notices = []
        self._crowd_inspect_info = None
        self._crowd_last_dry_run = None
        self._crowd_key_path = None
        self._crowd_config_path = None
        self._crowd_thread = None
        self._crowd_worker = None
        # v1.4.0: the tracked scan temp file and its bytes (for "save
        # as"); the file is removed at exit and swept at the next start.
        self._scan_temp_path = None
        self._scan_html_bytes = None
        sweep_scan_temp_files()

        crowd_page = QWidget()
        crowd_layout = QVBoxLayout(crowd_page)

        crowd_file_row = QHBoxLayout()
        self.crowd_file_btn = QPushButton(self._("crowd_file_select"))
        self.crowd_file_btn.clicked.connect(self.crowd_choose_file)
        self.crowd_input_label = QLabel("")
        crowd_file_row.addWidget(self.crowd_file_btn)
        crowd_file_row.addWidget(self.crowd_input_label, stretch=1)
        crowd_layout.addLayout(crowd_file_row)

        self.crowd_inspect_btn = QPushButton(self._("crowd_inspect_button"))
        self.crowd_inspect_btn.setEnabled(False)
        self.crowd_inspect_btn.clicked.connect(self.crowd_run_inspect)
        crowd_layout.addWidget(self.crowd_inspect_btn)
        self.crowd_inspect_table = self._make_table([
            self._("crowd_inspect_column_name"),
            self._("crowd_inspect_distinct"),
            self._("crowd_inspect_empty"),
            self._("crowd_inspect_unique_ratio"),
            self._("crowd_inspect_shape"),
            self._("crowd_inspect_hint"),
        ])
        crowd_layout.addWidget(self.crowd_inspect_table)

        crowd_layout.addWidget(QLabel(self._("crowd_config_label")))
        self.crowd_config_edit = QPlainTextEdit()
        # v1.0.0 (D139): the JSON config editor uses the platform fixed
        # font and keeps the system palette (no color overrides).
        self.crowd_config_edit.setFont(
            QFontDatabase.systemFont(QFontDatabase.FixedFont))
        crowd_layout.addWidget(self.crowd_config_edit, stretch=2)
        crowd_config_row = QHBoxLayout()
        self.crowd_config_save_btn = QPushButton(self._("crowd_config_save"))
        self.crowd_config_save_btn.clicked.connect(self.crowd_save_config)
        self.crowd_config_load_btn = QPushButton(self._("crowd_config_load"))
        self.crowd_config_load_btn.clicked.connect(self.crowd_load_config)
        crowd_config_row.addWidget(self.crowd_config_save_btn)
        crowd_config_row.addWidget(self.crowd_config_load_btn)
        crowd_config_row.addStretch(1)
        self.crowd_config_error_label = QLabel("")
        crowd_config_row.addWidget(self.crowd_config_error_label, stretch=1)
        crowd_layout.addLayout(crowd_config_row)

        crowd_dry_row = QHBoxLayout()
        self.crowd_dry_run_btn = QPushButton(self._("crowd_dry_run_button"))
        self.crowd_dry_run_btn.setEnabled(False)
        self.crowd_dry_run_btn.clicked.connect(self.crowd_start_dry_run)
        self.crowd_dry_run_label = QLabel("")
        self.crowd_dry_receipt_btn = QPushButton(
            self._("crowd_result_receipt"))
        self.crowd_dry_receipt_btn.setEnabled(False)
        self.crowd_dry_receipt_btn.clicked.connect(
            self.crowd_show_dry_run_receipt)
        crowd_dry_row.addWidget(self.crowd_dry_run_btn)
        crowd_dry_row.addWidget(self.crowd_dry_run_label, stretch=1)
        crowd_dry_row.addWidget(self.crowd_dry_receipt_btn)
        crowd_layout.addLayout(crowd_dry_row)

        crowd_key_row = QHBoxLayout()
        self.crowd_keygen_btn = QPushButton(self._("crowd_keygen_button"))
        self.crowd_keygen_btn.clicked.connect(self.crowd_keygen)
        self.crowd_key_file_label = QLabel(self._("crowd_key_file"))
        crowd_key_row.addWidget(self.crowd_keygen_btn)
        crowd_key_row.addWidget(self.crowd_key_file_label, stretch=1)
        crowd_layout.addLayout(crowd_key_row)

        crowd_out_row = QHBoxLayout()
        self.crowd_output_label = QLabel(self._("crowd_output_label"))
        self.crowd_output_edit = QLineEdit()
        self.crowd_output_edit.setPlaceholderText(
            self._("crowd_output_default"))
        self.crowd_output_browse_btn = QPushButton(
            self._("crowd_output_browse"))
        self.crowd_output_browse_btn.clicked.connect(self.crowd_choose_output)
        crowd_out_row.addWidget(self.crowd_output_label)
        crowd_out_row.addWidget(self.crowd_output_edit, stretch=1)
        crowd_out_row.addWidget(self.crowd_output_browse_btn)
        crowd_layout.addLayout(crowd_out_row)

        self.crowd_run_btn = QPushButton(self._("crowd_run_button"))
        self.crowd_run_btn.setEnabled(False)
        self.crowd_run_btn.clicked.connect(self.crowd_start_run)
        crowd_layout.addWidget(self.crowd_run_btn)

        # v1.4.0 (design §3.1): the table observation (scan) - one entry
        # that opens Crowd's one-page HTML in the system browser, plus
        # the save action writing the very same bytes. No new screen.
        scan_row = QHBoxLayout()
        self.crowd_scan_btn = QPushButton(self._("crowd_scan_button"))
        self.crowd_scan_btn.setEnabled(False)
        self.crowd_scan_btn.clicked.connect(self.crowd_scan)
        self.crowd_scan_save_btn = QPushButton(
            self._("crowd_scan_save_button"))
        self.crowd_scan_save_btn.setEnabled(False)
        self.crowd_scan_save_btn.clicked.connect(self.crowd_scan_save)
        scan_row.addWidget(self.crowd_scan_btn)
        scan_row.addWidget(self.crowd_scan_save_btn, stretch=1)
        crowd_layout.addLayout(scan_row)

        # v1.4.0 (design §3.3): the input notes sit at the top of the
        # result details, under the "About the input" heading, as a
        # short bulleted list - no color, no icon (information, not a
        # warning). Still never in the table area or the history.
        self.crowd_notes_heading = QLabel("")
        self.crowd_notes_heading.setWordWrap(True)
        self.crowd_notes_heading.setVisible(False)
        crowd_layout.addWidget(self.crowd_notes_heading)
        self.crowd_notes_label = QLabel("")
        self.crowd_notes_label.setWordWrap(True)
        self.crowd_notes_label.setVisible(False)
        crowd_layout.addWidget(self.crowd_notes_label)

        self.crowd_result_label = QLabel("")
        self.crowd_result_label.setWordWrap(True)
        crowd_layout.addWidget(self.crowd_result_label)

        crowd_layout.addWidget(QLabel(self._("crowd_result_receipt")))
        self.crowd_receipt_view = QPlainTextEdit()
        self.crowd_receipt_view.setReadOnly(True)
        crowd_layout.addWidget(self.crowd_receipt_view, stretch=2)
        self.crowd_premise_label = QLabel(self._("crowd_result_premise"))
        self.crowd_premise_label.setWordWrap(True)
        crowd_layout.addWidget(self.crowd_premise_label)

        # -- v2.33.0 (the final check): the engine's verify on a table
        # before it travels. The default target is the table the last
        # run wrote; another table can be picked. The settings ride the
        # existing anonymization config, and only k and l can be typed
        # (an empty field keeps the configured value).
        self.crowd_verify_title_label = QLabel(self._("crowd_verify_title"))
        crowd_layout.addWidget(self.crowd_verify_title_label)
        verify_target_row = QHBoxLayout()
        self.crowd_verify_target_label = QLabel(
            self._("crowd_verify_target_label"))
        self.crowd_verify_path_label = QLabel("")
        self.crowd_verify_browse_btn = QPushButton(
            self._("crowd_verify_browse"))
        self.crowd_verify_browse_btn.clicked.connect(
            self.crowd_verify_choose_table)
        verify_target_row.addWidget(self.crowd_verify_target_label)
        verify_target_row.addWidget(self.crowd_verify_path_label, stretch=1)
        verify_target_row.addWidget(self.crowd_verify_browse_btn)
        crowd_layout.addLayout(verify_target_row)
        verify_kl_row = QHBoxLayout()
        self.crowd_verify_k_edit = QLineEdit()
        self.crowd_verify_k_edit.setPlaceholderText("k")
        self.crowd_verify_l_edit = QLineEdit()
        self.crowd_verify_l_edit.setPlaceholderText("l")
        self.crowd_verify_hint_label = QLabel(
            self._("crowd_verify_kl_hint"))
        verify_kl_row.addWidget(self.crowd_verify_k_edit)
        verify_kl_row.addWidget(self.crowd_verify_l_edit)
        verify_kl_row.addWidget(self.crowd_verify_hint_label, stretch=1)
        crowd_layout.addLayout(verify_kl_row)
        self.crowd_verify_btn = QPushButton(self._("crowd_verify_button"))
        self.crowd_verify_btn.setEnabled(False)
        self.crowd_verify_btn.clicked.connect(self.crowd_start_verify)
        crowd_layout.addWidget(self.crowd_verify_btn)
        self.crowd_verify_result_label = QLabel("")
        self.crowd_verify_result_label.setWordWrap(True)
        crowd_layout.addWidget(self.crowd_verify_result_label)
        self._crowd_verify_target = None

        # -- 2.37.0 (the external-table matching): the engine's link
        # observation next to the final check.  The two tables are
        # picked here, the match columns ride one line each (a column
        # name, or PUBLIC=EXTERNAL when the names differ), and the
        # settings stay the same anonymization config the page's own
        # editor carries.  The engine's findings fill the table as they
        # are: integers and column names, no judgment word, no colour
        # and no cell value; a refusal surfaces its one-line sentence.
        self.crowd_match_title_label = QLabel(self._("crowd_match_title"))
        crowd_layout.addWidget(self.crowd_match_title_label)
        match_public_row = QHBoxLayout()
        self.crowd_match_public_label = QLabel(
            self._("crowd_match_public_label"))
        self.crowd_match_public_path = QLabel("")
        self.crowd_match_public_browse = QPushButton(
            self._("crowd_verify_browse"))
        self.crowd_match_public_browse.clicked.connect(
            self.crowd_match_choose_public)
        match_public_row.addWidget(self.crowd_match_public_label)
        match_public_row.addWidget(self.crowd_match_public_path, stretch=1)
        match_public_row.addWidget(self.crowd_match_public_browse)
        crowd_layout.addLayout(match_public_row)
        match_ext_row = QHBoxLayout()
        self.crowd_match_external_label = QLabel(
            self._("crowd_match_external_label"))
        self.crowd_match_external_path = QLabel("")
        self.crowd_match_external_browse = QPushButton(
            self._("crowd_verify_browse"))
        self.crowd_match_external_browse.clicked.connect(
            self.crowd_match_choose_external)
        match_ext_row.addWidget(self.crowd_match_external_label)
        match_ext_row.addWidget(self.crowd_match_external_path, stretch=1)
        match_ext_row.addWidget(self.crowd_match_external_browse)
        crowd_layout.addLayout(match_ext_row)
        self.crowd_match_on_edit = QPlainTextEdit()
        self.crowd_match_on_edit.setPlaceholderText(
            self._("crowd_match_on_hint"))
        self.crowd_match_on_edit.setMaximumHeight(72)
        crowd_layout.addWidget(self.crowd_match_on_edit)
        match_run_row = QHBoxLayout()
        self.crowd_match_btn = QPushButton(self._("crowd_match_run"))
        self.crowd_match_btn.setEnabled(False)
        self.crowd_match_btn.clicked.connect(self.crowd_start_match)
        self.crowd_match_status_label = QLabel("")
        match_run_row.addWidget(self.crowd_match_btn)
        match_run_row.addWidget(self.crowd_match_status_label, stretch=1)
        crowd_layout.addLayout(match_run_row)
        self.crowd_match_result_label = QLabel("")
        self.crowd_match_result_label.setWordWrap(True)
        crowd_layout.addWidget(self.crowd_match_result_label)
        self.crowd_match_table = self._make_table([
            self._("crowd_match_item_header"),
            self._("crowd_match_value_header"),
        ])
        crowd_layout.addWidget(self.crowd_match_table)
        self._crowd_match_public = None
        self._crowd_match_external = None

        # v1.0.0 (spec 5.4, D138/D140): the crowd run history lives in
        # the Crowd tab as an 8-column view (newest first) fed by
        # load_crowd_runs; refreshed at startup and after each run.
        self.crowd_history_title_label = QLabel(self._("crowd_history_title"))
        crowd_layout.addWidget(self.crowd_history_title_label)
        self.crowd_history_table = self._make_table([
            self._("crowd_history_header_timestamp"),
            self._("crowd_history_header_input"),
            self._("crowd_history_header_output"),
            self._("crowd_history_header_records"),
            self._("crowd_history_header_k"),
            self._("crowd_history_header_suppressed"),
            self._("crowd_history_header_status"),
            self._("crowd_history_header_reason"),
        ])
        crowd_layout.addWidget(self.crowd_history_table)

        crowd_page = self._wrap_scroll(crowd_page)
        self._register_page("crowd", crowd_page)

        # v2.0.0 (M1 Gate): the Gate tab (request §3.6).
        self.gate_page = GatePage(self.lang)
        self._register_page("gate", self.gate_page)

        # v2.1.0 (request §3.9): the Cohort tab rides the sidebar as the
        # ninth page (addendum 2 §1.1 order); the run leaves the UI
        # thread (the §3.9 ruling) and the history rides the existing
        # storage (§3.7: one allowlisted cohort_runs row per run).
        self.cohort_page = CohortPage(self.lang, storage=self.storage)
        self._register_page("cohort", self.cohort_page)

        # v2.2.0 (request §3.7): the three new pages join after the
        # existing order - the file list and the check code, the
        # renaming, the draw.  The pages speak the operation; the
        # product name stays in the README / About (§3.2).
        self.manifest_page = ManifestPage(self.lang)
        self._register_page("manifest", self.manifest_page)
        self.rename_page = RenamePage(self.lang)
        self._register_page("rename", self.rename_page)
        self.draw_page = DrawPage(self.lang)
        self._register_page("draw", self.draw_page)

        # 2.22.0 (the Probe page): the read-only observation reader.
        # The four runs leave the UI thread (the notes pattern) and
        # write nothing to disk; the closed words ride the probe
        # module's own constants and the tables show the engine's JSON
        # values verbatim.
        self.probe_page = ProbePage(self.lang)
        self._register_page("probe", self.probe_page)

        # 2.29.0 (the Tidy PDF page): the split, the merge and the
        # rotate of PDF files into the picked folder.  The operation
        # leaves the UI thread (the notes pattern); the pure pdf
        # layer renders every output in memory and writes the folder
        # all at once or not at all - the originals are only read.
        self.pdf_page = PdfPage(self.lang)
        self._register_page("pdf", self.pdf_page)

        # 2.31.0 (the Page Images & OCR page): a PDF page becomes a
        # PNG and a PDF page or a PNG/JPEG image becomes text, through
        # the OS's own features only - macOS PDFKit + Vision, Windows
        # WinRT, Linux says it has no standard route and stays
        # disabled.  The run leaves the UI thread (the scratch
        # pattern); one call dies with its whole process tree on the
        # budget or on the stop button; the originals are only read
        # and the outputs land all at once or not at all.  Nothing is
        # stored: the recognition results are observations.
        self.ocr_page = OcrPage(self.lang)
        self._register_page("ocr", self.ocr_page)

        # 2.30.0 (the Scratch Run page): the user's own snippet runs
        # once, under the user's own permissions, in a fresh temp
        # folder that is removed when the run ends.  The run leaves
        # the UI thread (the notes pattern); the stop button kills the
        # run's whole process tree; nothing about a run is stored.
        self.scratch_page = ScratchPage(self.lang)
        self._register_page("scratch", self.scratch_page)

        # Canon 2.3 (request §3.7): the three new pages join at the
        # end of the existing order - the metadata clean, the
        # normalization, the table comparison.  The scan operation row
        # stays hidden on them (they are not in _scan_page_keys, the
        # §3.7-2 rule); the product name stays out of the UI.
        self.clean_page = CleanPage(self.lang)
        self._register_page("clean", self.clean_page)
        self.normalize_page = NormalizePage(self.lang)
        self._register_page("normalize", self.normalize_page)
        self.table_diff_page = TableDiffPage(self.lang)
        self._register_page("table_diff", self.table_diff_page)
        # 2.39.0 (the Compare Versions page): the two versions line up.
        # The run leaves the UI thread (the notes pattern) and the
        # originals are only read; the review state rides the storage's
        # own carry-over table keyed by the sentence hash, and the
        # history row keeps the counts and the two hashes only.
        self.compare_page = CompareVersionsPage(self.lang,
                                                storage=self.storage)
        self._register_page("compare_versions", self.compare_page)

        # v2.7.0 (request §3): the Notes page - a read-only observation
        # of a Sieve Notes vault (the five tabs 概要 / 所見 / リンク図 /
        # タグ / 整理の計画).  Every value is a verbatim piece of a
        # sieve_notes public return value; the observations leave the
        # UI thread (the same pattern as the Cohort page) and the
        # observation writes nothing to disk.
        self.notes_page = NotesPage(self.lang, self.storage)
        self._register_page("notes", self.notes_page)
        # 2.12.0: the findings and task rows open the note in the
        # editor - the container switches the page and jumps to the line
        self.notes_page.open_note_requested.connect(
            self._open_note_from_notes_page)

        # 2.40.0 (the Explore notes page): the vault's files,
        # properties and tags in one screen.  The observations leave
        # the UI thread (the notes pattern); a note opens in the
        # editor through the same container hook the notes page rides.
        self.explore_page = ExploreNotesPage(self.lang, self.storage)
        self._register_page("explore_notes", self.explore_page)
        self.explore_page.open_note_requested.connect(
            self._open_note_from_notes_page)
        self.explore_page.history_changed.connect(
            self._refresh_property_history_table)

        # 2.11.0 (the pack pages): the materials page and the reply
        # check.  The build leaves the UI thread (the notes pattern)
        # and the vault is only read; the save and the clipboard run
        # on their pressed button only.  The reply check reads the
        # receipt of the last build (receipt_ready) and never writes
        # the pasted reply anywhere.
        self.pack_page = PackPage(self.lang, self.storage)
        self._register_page("pack", self.pack_page)
        self.reply_page = ReplyPage(self.lang)
        self._register_page("reply_check", self.reply_page)
        self.pack_page.receipt_ready.connect(
            self.reply_page.set_pack_context)

        # 2.13.0 (the export page): the vault-to-static-HTML lane.  The
        # preview and the export leave the UI thread (the pack
        # pattern); the preview's temporary folder lives in the tray's
        # own store, outside every vault, and is always removed - on
        # a failure too.
        self.export_site_page = ExportSitePage(self.lang, self.storage)
        self._register_page("export_site", self.export_site_page)

        # v2.16.0 (the slides page): one note as a browser-presented
        # slide deck.  The export leaves the UI thread (the export
        # pattern) and writes the slide-deck HTML; the browser check
        # writes into the tray's own store and opens the default
        # browser, both on their own clicks only.
        self.slides_page = SlidesPage(self.lang, self.storage)
        self._register_page("slides", self.slides_page)

        # 2.14.0 (the attachments page): the read-only attachments
        # observation.  The observation leaves the UI thread (the
        # notes pattern) and writes nothing to disk; the filter, the
        # copy, the reveal and the save ride their own clicks only.
        self.attachments_page = AttachmentsPage(self.lang)
        self._register_page("attachments", self.attachments_page)

        # 2.8.0 (the editor page): the writing screen - a notes folder,
        # the tree, the tabbed editors, the detail panel and the status
        # line.  Every write rides the sieve_notes save core and the
        # recovery drafts ride write_recovery outside the vault; the
        # page never opens a file for writing itself.  The
        # index and the rebuild run on a worker thread.
        self.editor_page = EditorPage(self.lang, self.storage)
        self._register_page("editor", self.editor_page)
        # 2.14.0: the editor's この vault の添付を見る - the page moves
        # and the vault lands in the input; the observation runs on its
        # own click only
        self.editor_page.show_attachments_requested.connect(
            self._open_attachments_from_editor)
        # 2.30.0: the note's code block at the caret opens the scratch
        # run page - the pane takes the block's language and body, the
        # note itself never changes
        self.editor_page.open_code_in_scratch.connect(
            self._open_scratch_from_editor)

        # 2.9.0 (the masking page): the two masking operations in
        # their own page.  The worker, the summary message and the
        # history row stay the scan-row flow's own; the folder field
        # is the page's own, never the scan row's input.
        self.mask_page = MaskPage(self.lang, self.storage)
        self.mask_page.set_window(self)
        self.mask_page.history_changed.connect(
            self._refresh_sanitize_history_table)
        self._register_page("mask", self.mask_page)

        # --- the sidebar rows (2.5.0 §3.1): the ONE registration table
        # builds them in its own order - start, the six headings, the
        # seventeen pages.  No per-screen table exists anywhere else.
        self.start_page = StartPage(self.lang)
        self.start_page.set_window(self)
        # 2.32.0 (the manual page): the chapters read from the package
        # data; the page never raises on a broken chapter file
        self.manual_page = ManualPage(self.lang)
        self._register_page("manual", self.manual_page)
        # 2.36.0 (the help page): the cards and the question read the
        # manual page's chapters, so the page registers after it
        self.help_page = HelpPage(self.lang)
        self.help_page.set_window(self)
        self._register_page("help", self.help_page)
        self._register_page("start", self.start_page)
        self._sidebar_rows: list = []  # (kind, key) parallel to the rows
        for d in PAGE_DEFS:
            self._add_page_from_def(d)

        # --- 2.9.0: the standalone note windows (the 別窓で開く lanes)
        self.note_window_registry = editor.NoteWindowRegistry()
        self._note_windows: list = []
        self._notes_windows: list = []
        self._editor_window_seq = 0
        self.editor_page.window_owner = "main"
        self.editor_page.note_registry = self.note_window_registry
        self.editor_page.focus_request = self._focus_note_owner
        self.editor_page.open_window_requested.connect(
            self._open_editor_window)
        self.notes_page.open_window_requested.connect(
            self._open_notes_window)

        # --- the body: the sidebar on the left, the page on the right
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(self.sidebar)
        # 2.32.0: the per-page manual link - the ? button rides the top
        # right of the page area and opens the manual page with the
        # current page's chapter selected
        page_column = QWidget()
        page_column_layout = QVBoxLayout(page_column)
        page_column_layout.setContentsMargins(0, 0, 0, 0)
        page_column_layout.setSpacing(0)
        help_row = QHBoxLayout()
        help_row.setContentsMargins(0, 2, 6, 2)
        help_row.addStretch(1)
        self.page_help_btn = QToolButton()
        self.page_help_btn.setText("?")
        self.page_help_btn.setToolTip(self._("manual_jump_tip"))
        self.page_help_btn.setAccessibleName("page manual link")
        self.page_help_btn.clicked.connect(self._open_page_manual)
        help_row.addWidget(self.page_help_btn)
        page_column_layout.addLayout(help_row)
        page_column_layout.addWidget(self.pages, stretch=1)
        body_layout.addWidget(page_column, stretch=1)
        layout.addWidget(body, stretch=3)

        # --- log ---
        layout.addWidget(QLabel(self._("log_label")))
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        layout.addWidget(self.log_view, stretch=1)

        # the last selected page (§1.3): restored from the settings; a
        # saved value that does not read as an identifier falls to the
        # first row = start (2.5.0 §3.4: the three fallbacks)
        try:
            saved = self.storage.get_setting("last_page")
        except Exception:
            saved = None
        row = self._sidebar_row_of(saved) if isinstance(saved, str) else -1
        if row >= 0:
            self.sidebar.setCurrentRow(row)
        else:
            self.sidebar.setCurrentRow(0)
        self._recalc_sidebar_width()
        # §3.7 plan B: the scan row starts in the restored page's mode
        # (the currentRowChanged signal above already set it; this is
        # the defensive sync for a no-op selection)
        if self._sidebar_rows:
            srow = max(0, self.sidebar.currentRow())
            kind, key = self._sidebar_rows[srow]
            self.scan_row_widget.setVisible(
                kind == "page" and key in self._scan_page_keys)

        # --- export row ---
        export_row = QHBoxLayout()
        self.summary_label = QLabel("")
        self.export_btn = QPushButton(self._("export_html"))
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self.export_html)
        export_row.addWidget(self.summary_label, stretch=1)
        export_row.addWidget(self.export_btn)
        layout.addLayout(export_row)

        self._refresh_history_table()
        self._refresh_crowd_history_table()


    # ------------------------------------------------------------------
    # v2.1.0 (addendum §3.1): the window geometry.  The decision lives
    # in the pure function compute_window_geometry(); the existing
    # settings table (Storage) is the only save place (no new store).
    # ------------------------------------------------------------------

    @staticmethod
    def _wrap_scroll(page):
        """Wrap a page into a borderless scroll area (the small-window
        guarantee for the tall pages)."""
        area = QScrollArea()
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setWidgetResizable(True)
        # addendum 2 §1.2: shrinkable pages (the overflow scrolls)
        area.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        area.setWidget(page)
        return area

    def _screen_rects(self):
        rects = []
        screen = self.screen()
        if screen is None:
            screen = self.windowHandle().screen() \
                if self.windowHandle() is not None else None
        if screen is not None:
            g = screen.availableGeometry()
            rects.append(_GeoRect(g.x(), g.y(), g.width(), g.height()))
        return rects

    def _parse_saved_geometry(self):
        raw = None
        try:
            raw = self.storage.get_setting("window_geometry")
        except Exception:
            return None
        if not raw or not isinstance(raw, str):
            return None
        m = re.match(r"^(-?\d+)x(-?\d+)(?:([+-]-?\d+)([+-]-?\d+))?$",
                     raw.strip())
        if m is None:
            return None
        saved = {"width": int(m.group(1)), "height": int(m.group(2))}
        saved["x"] = int(m.group(3) or 0)
        saved["y"] = int(m.group(4) or 0)
        return saved

    def _move_for_client_origin(self, geo):
        """Position the frame so the CLIENT origin lands at geo (some
        window systems draw a frame around the client: the offscreen
        platform shifts the origin by ~2px).  The client origin is the
        assertion surface of the addendum §3.1 tests."""
        dx = dy = 0
        handle = self.windowHandle()
        if handle is None:
            # force the platform window so the frame margins are real
            # before the first show
            try:
                self.winId()
                handle = self.windowHandle()
            except Exception:
                handle = None
        if handle is not None:
            try:
                m = handle.frameMargins()
                dx, dy = m.left(), m.top()
            except Exception:
                dx = dy = 0
        self.move(geo.x - dx, geo.y - dy)

    def _apply_window_geometry(self):
        geo = compute_window_geometry(self._screen_rects(),
                                      self._parse_saved_geometry())
        self.resize(geo.width, geo.height)
        self._move_for_client_origin(geo)

    def _reset_window_geometry(self):
        # the menu action: back to the initial size and position, and
        # the saved value is updated too
        geo = compute_window_geometry(self._screen_rects(), None)
        self.resize(geo.width, geo.height)
        self._move_for_client_origin(geo)
        self._pending_geometry = None

    # ------------------------------------------------------------------
    # 2.9.0: the standalone note windows (別窓で開く).  The main window
    # keeps working; the note files stay exclusive through the shared
    # NoteWindowRegistry (one note lives in one window); the windows
    # remember their size per kind.
    # ------------------------------------------------------------------

    def _open_editor_window(self):
        """Open the write page in a new independent window, seeded
        with the main window's current notes folder."""
        self._editor_window_seq += 1
        owner = "editor-window-%d" % self._editor_window_seq
        win = StandaloneEditorWindow(self.lang, self.storage,
                                     self.note_window_registry, owner)
        win._open_another = self._open_editor_window
        # 2.14.0: the standalone editor's この vault の添付を見る joins
        # the main window's attachments page too
        win.page.show_attachments_requested.connect(
            self._open_attachments_from_editor)
        # 2.30.0: the standalone editor's code-block action joins the
        # main window's scratch run page too
        win.page.open_code_in_scratch.connect(
            self._open_scratch_from_editor)
        if self.editor_page._vault is not None:
            win.page._set_vault(Path(self.editor_page._vault))
        self._note_windows.append(win)
        win.show()

    def _open_notes_window(self):
        """Open the browse page in a new independent window (no
        exclusivity - the observation writes nothing)."""
        win = StandaloneNotesWindow(self.lang, self.storage)
        win._open_another = self._open_notes_window
        self._notes_windows.append(win)
        win.show()

    def _open_note_from_notes_page(self, vault, path, line):
        """The notes page's double-click jump (2.12.0): the editor page
        opens the note and moves to the line.  An editor without its
        own folder yet takes the observation's folder; a different
        folder keeps its own verdict (the engine answers itself)."""
        self._select_page("editor")
        if self.editor_page._vault is None and vault:
            self.editor_page._set_vault(Path(vault))
        self.editor_page.open_note_relpath(path)
        self.editor_page.reveal_line(line)

    def _open_attachments_from_editor(self, vault: str):
        """The editor's この vault の添付を見る (2.14.0): the page moves
        and the vault lands in the input - the observation runs on its
        own click only."""
        self._select_page("attachments")
        if vault:
            self.attachments_page.attachments_vault_edit.setText(vault)

    def _open_scratch_from_editor(self, label: str, code: str):
        """The editor's code-block action (2.30.0): the page moves and
        the block's language (when the registry knows it) and its body
        land in the code pane - the run only ever reads the pane."""
        self._select_page("scratch")
        self.scratch_page.set_code(code,
                                   scratch_model.language_for_label(label))

    def _focus_note_owner(self, owner, key):
        """Raise the window that holds one note and select its tab
        (the registry's held verdict)."""
        if owner == "main":
            self.raise_()
            self.activateWindow()
            self._select_page("editor")
            self.editor_page.focus_note_key(key)
            return
        for win in list(self._note_windows):
            try:
                if win.owner == owner:
                    win.raise_()
                    win.activateWindow()
                    win.page.focus_note_key(key)
                    return
            except RuntimeError:
                continue  # the window's object is already gone

    # ------------------------------------------------------------------
    # v2.1.0 (addendum 2 = §3.15): the sidebar navigation.  The pages
    # register by key; the counted display names, the width recalc and
    # the last_page restore ride the existing settings store.
    # ------------------------------------------------------------------

    def _register_page(self, key: str, widget) -> None:
        """2.5.0 (§3.1): the build-time registration of one page widget.
        The sidebar row is created later from the PAGE_DEFS order, so
        the pages can be constructed in any code order."""
        self._page_widgets[key] = widget

    def _add_page_from_def(self, d: dict) -> None:
        """One PAGE_DEFS entry -> the sidebar row (+ the stacked
        widget).  The heading rows are not selectable (§3.2), carry a
        quieter look and their own tooltip; the page rows carry the
        display name, the counted suffix on the six measured pages
        only, and the one-sentence tooltip."""
        kind = d["kind"]
        key = d["key"]
        if kind == "head":
            item = QListWidgetItem(self._(d["name_key"]))
            item.setFlags(item.flags()
                          & ~QtCore.Qt.ItemFlag.ItemIsSelectable)
            font = item.font()
            font.setPointSizeF(max(font.pointSizeF() - 1.0, 8.0))
            item.setFont(font)
            item.setForeground(QColor("#6b7480"))
            # 2.9.0: the heading rows carry the light gray background
            # (#eceff3); the text colour and the weight stay as they
            # are, and the page rows' colours do not change.
            item.setBackground(QColor("#eceff3"))
            item.setToolTip(self._(d["tip_key"]))
            self.sidebar.addItem(item)
            self._sidebar_rows.append(("head", key))
            return
        if key in _COUNTED_PAGES:
            name = self._(d["name_key"], n=0)
        else:
            name = self._(d["name_key"])
        item = QListWidgetItem(name)
        item.setData(QtCore.Qt.ItemDataRole.UserRole, key)
        item.setToolTip(self._(d["tip_key"]))
        # 2.34.0: every page row carries its icon, drawn in the
        # sidebar's own text colour - the fixed light sidebar (2.5.0)
        # keeps the same #f5f6f8 background under both palettes, so
        # the fixed dark ink stays readable and theme-proof.
        item.setIcon(icons.icon(d["icon"], 16, _SIDEBAR_INK))
        self.sidebar.addItem(item)
        self.pages.addWidget(self._page_widgets[key])
        self._page_keys.append(key)
        self._page_name_keys[key] = d["name_key"]
        self._sidebar_rows.append(("page", key))

    def _sidebar_row_of(self, key: str) -> int:
        """The sidebar ROW of the page key (the headings offset it
        from the page index)."""
        for row, (kind, k) in enumerate(self._sidebar_rows):
            if kind == "page" and k == key:
                return row
        return -1

    def _ensure_row_visible(self, row: int) -> None:
        """2.5.0 (§2-7, the third point of 切れない): the selected row
        enters the viewport - on the last_page restore and on the
        Ctrl/Cmd+digit moves alike.  The explicit scrollToItem also
        refreshes the scroll range the 23-row list can carry stale
        after construction."""
        item = self.sidebar.item(row)
        if item is not None:
            self.sidebar.scrollToItem(
                item, QAbstractItemView.ScrollHint.EnsureVisible)

    def _on_sidebar_row_changed(self, row: int) -> None:
        if 0 <= row < len(self._sidebar_rows):
            kind, key = self._sidebar_rows[row]
            # the headings carry no page: the selection never lands on
            # them (the flags), so this is the defensive branch
            if kind != "page":
                return
            self.pages.setCurrentIndex(self._page_keys.index(key))
            # v2.2.0 (request §3.7 plan B): the scan operation row
            # shows on the scan pages only, and hides on every other
            # page (the container exists from the row's creation on)
            self.scan_row_widget.setVisible(key in self._scan_page_keys)
            self._ensure_row_visible(row)

    def _select_page(self, key: str) -> None:
        """Select the page by key (the tab-switching calls' successor)."""
        row = self._sidebar_row_of(key)
        if row >= 0:
            self.sidebar.setCurrentRow(row)
            self._ensure_row_visible(row)

    def _open_page_manual(self) -> None:
        """2.32.0: the page's ? button - the manual page opens with the
        current page's chapter selected (a heading row, which never
        holds the selection, falls back to the start page's chapter)."""
        row = self.sidebar.currentRow()
        if not (0 <= row < len(self._sidebar_rows)):
            return
        kind, key = self._sidebar_rows[row]
        if kind != "page":
            key = "start"
        self._select_page("manual")
        self.manual_page.select_chapter_for_page(key)

    def _select_page_at(self, pos: int) -> None:
        """Ctrl+1..9 (Cmd on macOS): the first nine PAGES, counting
        the headings out (§3.2): start=1, gate=2 .. table_diff=9."""
        if 1 <= pos <= 9 and pos <= len(self._page_keys):
            self._select_page(self._page_keys[pos - 1])

    # ------------------------------------------------------------------
    # 2.5.0 (§3.3): a drop candidate chosen on the はじめに page.  The
    # input candidates move the page and fill its input (the output
    # fields stay untouched); the open candidates only move the page.
    # ------------------------------------------------------------------

    # the folder walks whose input field receives the dropped folder
    # (clean takes a folder or a single file; crowd takes a file)
    _FOLDER_INPUT_FIELDS = {
        "gate": "gate_input_edit",
        "cohort": "cohort_input_edit",
        "rename": "rename_input_edit",
        "normalize": "normalize_input_edit",
        "manifest": "manifest_input_edit",
        "clean": "clean_input_edit",
        "notes": "notes_input_edit",
        # 2.9.0: the mask page keeps its own folder field - the scan
        # row's input is never shared with it
        "mask": "mask_folder_edit",
        # 2.11.0: the materials page keeps its own folder field too
        # (the notes shape)
        "pack": "pack_vault_edit",
        # 2.13.0: the export page keeps its own folder field too
        # (the notes shape)
        "export_site": "export_site_vault_edit",
        # v2.16.0: the slides page keeps its own folder field too
        # (the notes shape)
        "slides": "slides_vault_edit",
        # 2.14.0: the attachments page keeps its own folder field too
        # (the notes shape)
        "attachments": "attachments_vault_edit",
        # 2.39.0: the Compare Versions page keeps its own fields too -
        # a dropped folder lands in the old-version field (the notes
        # shape); the files fill the page's own drop handler out
        "compare_versions": "compare_versions_old_edit",
        # 2.40.0: the Explore notes page keeps its own folder field too
        # (the notes shape)
        "explore_notes": "explore_vault_edit",
    }

    # the folder drop opens the folder on the editor page (the request
    # (フォルダを落とすと、そのフォルダを開く) - the editor has no
    # read-only input field to fill
    _EDITOR_DROP_KEYS = frozenset({"editor"})

    def open_drop_candidate(self, key: str, mode: str, paths) -> None:
        """One candidate row of the はじめに drop area was chosen."""
        self._select_page(key)
        if mode != "input":
            return
        if key in self._EDITOR_DROP_KEYS:
            # the editor opens the dropped folder itself
            for p in (Path(p) for p in paths):
                if p.is_dir():
                    self.editor_page._set_vault(p)
                    return
            return
        if key == "crowd":
            # the single-file page takes the first dropped file the
            # page handles (the drop order, the handled set only)
            exts = self._page_file_exts(key)
            for p in (Path(p) for p in paths):
                if p.is_file() and p.suffix.lower() in exts:
                    self.crowd_load_file(p)
                    return
            return
        if key == "mask":
            # 2.9.0: a dropped PNG enters the image masking flow with
            # that file; a dropped folder falls through to the
            # input-field fill below (the page's own folder field)
            for p in (Path(p) for p in paths):
                if p.is_file() and p.suffix.lower() == ".png":
                    self.mask_page.run_image_masking(image_path=p)
                    return
        if key == "slides":
            # v2.16.0: a dropped .md note fills the page's note input
            # with the note's relative path (the same relative-path
            # writing the materials page's starting notes use); a
            # dropped folder falls through to the input-field fill below
            for p in (Path(p) for p in paths):
                if p.is_file() and p.suffix.lower() == ".md":
                    self.slides_page.fill_note_from_path(p)
                    return
        attr = self._FOLDER_INPUT_FIELDS.get(key)
        if attr is None:
            return
        # the input edits live on the PAGE widgets (GatePage and its
        # siblings), not on the window - resolve the field against the
        # registered page (the NV-T06 second-wave test caught the
        # window-level lookup silently skipping the fill)
        page = self._page_widgets.get(key)
        edit = getattr(page, attr, None)
        if edit is None:
            return
        target = None
        for p in (Path(p) for p in paths):
            if p.is_dir():
                target = p
                break
        if target is None and key == "clean":
            # the file-select lane: the first handled file (CN_CLEAN_EXTS)
            exts = self._page_file_exts(key)
            for p in (Path(p) for p in paths):
                if p.is_file() and p.suffix.lower() in exts:
                    target = p
                    break
        if target is not None:
            edit.setText(str(target))

    @staticmethod
    def _page_file_exts(key: str):
        for d in PAGE_DEFS:
            if d["key"] == key:
                return d.get("file_exts") or frozenset()
        return frozenset()

    def _set_page_title(self, key: str, n=None) -> None:
        """The counted display name update (§1.1: 動的に更新する)."""
        if key not in self._page_name_keys:
            return
        name_key = self._page_name_keys[key]
        name = self._(name_key) if n is None else self._(name_key, n=n)
        row = self._sidebar_row_of(key)
        item = self.sidebar.item(row)
        if item is not None:
            item.setText(name)

    def _recalc_sidebar_width(self) -> None:
        """The sidebar width (§1.2): the longest item's text width plus
        padding, held inside 160..320px; the overflow elides.  2.39.0:
        the clamp moves up so the long page names read whole, and a row
        the ellipsis still cuts carries its full name in the tooltip -
        the name never changes, only the room to read it.  Recalculated
        at each construction (the language's names are in place)."""
        metrics = self.sidebar.fontMetrics()
        widest = 0
        for i in range(self.sidebar.count()):
            widest = max(widest, metrics.horizontalAdvance(
                self.sidebar.item(i).text()))
        width = widest + 44
        width = max(160, min(320, width))
        self.sidebar.setFixedWidth(width)
        # the rows the width still cuts carry the full name in the
        # tooltip; the others keep the one-sentence tip
        for i in range(self.sidebar.count()):
            item = self.sidebar.item(i)
            if item is None:
                continue
            if metrics.horizontalAdvance(item.text()) + 44 > width:
                item.setToolTip(item.text())

    def closeEvent(self, event):
        # 2.9.0: the standalone note windows close first, each with the
        # same save / discard / cancel confirm; one cancel keeps the
        # app open.
        still_open = []
        for win in list(getattr(self, "_note_windows", [])):
            try:
                closed = win.close_with_confirm()
            except RuntimeError:
                closed = True  # the window's object is already gone
            if not closed:
                still_open.append(win)
        if still_open:
            self._note_windows = still_open
            event.ignore()
            return
        for win in list(getattr(self, "_notes_windows", [])):
            try:
                win.close_with_confirm()
            except RuntimeError:
                pass  # the window's object is already gone
        self._note_windows = []
        self._notes_windows = []
        # v1.4.0: the scan temp file is removed at exit (design §3.1).
        if getattr(self, "_scan_temp_path", None) is not None:
            remove_scan_temp_file(self._scan_temp_path)
        # Defensive: if a scan is still running in the background when the
        # window is closed, make sure the thread fully winds down before
        # this window (and its thread reference) is torn down. Destroying
        # a QThread object while it is still marked as running is
        # undefined behavior in Qt/PySide and can crash the app. We track
        # this with a plain Python flag rather than re-querying the
        # QThread object here, since by this point Qt may already have
        # deleted it via deleteLater (finished -> deleteLater, wired in
        # start_scan()) if the scan finished normally long ago.
        # v2.1.0 (addendum §3.1): restore-save into the existing
        # settings store; a failure never blocks the close itself.
        try:
            g = self.geometry()
            self.storage.set_setting(
                "window_geometry",
                "%dx%d%+d%+d" % (g.width(), g.height(), g.x(), g.y()))
        except Exception:
            pass
        # v2.1.0 (addendum 2 §1.3): the last selected page rides the
        # same settings store as the stable identifier (2.5.0 §3.4);
        # a failure never blocks the close itself.
        try:
            row = self.sidebar.currentRow()
            if 0 <= row < len(self._sidebar_rows):
                kind, key = self._sidebar_rows[row]
                if kind == "page":
                    self.storage.set_setting("last_page", key)
        except Exception:
            pass
        # the deleted-shell guard (the 2.8.2 pattern) - a thread that
        # finished long ago has had its shell deleted, and touching it
        # must not raise inside closeEvent
        if self._scan_running and self._thread is not None:
            try:
                self._thread.quit()
                self._thread.wait(5000)
            except RuntimeError:
                pass
        if getattr(self, "_sanitize_thread", None) is not None:
            try:
                self._sanitize_thread.quit()
                self._sanitize_thread.wait(5000)
            except RuntimeError:
                pass
        if getattr(self, "_crowd_thread", None) is not None:
            try:
                self._crowd_thread.quit()
                self._crowd_thread.wait(5000)
            except RuntimeError:
                pass
        # v2.1.0 (request §3.9): the Cohort comparison winds down like
        # the other background threads.
        if getattr(self, "cohort_page", None) is not None:
            self.cohort_page.shutdown_thread()
        # v2.7.0: the notes observation winds down the same way.
        if getattr(self, "notes_page", None) is not None:
            self.notes_page.shutdown_thread()
        # 2.14.0: the attachments observation winds down the same way.
        if getattr(self, "attachments_page", None) is not None:
            self.attachments_page.shutdown_thread()
        # v2.16.0: the slides export winds down the same way.
        if getattr(self, "slides_page", None) is not None:
            self.slides_page.shutdown_thread()
        # 2.11.0: the pack pages wind down the same way.
        if getattr(self, "pack_page", None) is not None:
            self.pack_page.shutdown_thread()
        if getattr(self, "reply_page", None) is not None:
            self.reply_page.shutdown_thread()
        # 2.39.0: the version comparison winds down the same way.
        if getattr(self, "compare_page", None) is not None:
            self.compare_page.shutdown_thread()
        # 2.8.0: the editor's index worker winds down the same way.
        if getattr(self, "editor_page", None) is not None:
            self.editor_page.shutdown_thread()
        # 2.40.0: the explore observation winds down the same way.
        if getattr(self, "explore_page", None) is not None:
            self.explore_page.shutdown_thread()
        # 2.41.0 (run 51302988256): the site export, the probe and the
        # whole-folder masking wind down the same way - the export page's
        # worker rides the site and book runs (the 2.41.0 diagrams flag
        # makes each run carry the mermaid pass), and a lane still inside
        # its run at the destruction crashes the process pages later.
        if getattr(self, "export_site_page", None) is not None:
            self.export_site_page.shutdown_thread()
        if getattr(self, "probe_page", None) is not None:
            self.probe_page.shutdown_thread()
        if getattr(self, "mask_page", None) is not None:
            self.mask_page.shutdown_thread()
        # 2.31.0: the page images & OCR runs wind down the same way -
        # the page's run and the language fetch each carry a thread.
        if getattr(self, "ocr_page", None) is not None:
            self.ocr_page.shutdown_thread()
        super().closeEvent(event)

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSortingEnabled(True)
        return table

    @staticmethod
    def _make_filterable_tab(table: QTableWidget, filter_edit: QLineEdit,
                              flagged_only_cb: QCheckBox | None = None) -> QWidget:
        container = QWidget()
        outer = QVBoxLayout(container)
        outer.setContentsMargins(0, 4, 0, 0)
        filter_row = QHBoxLayout()
        filter_row.addWidget(filter_edit, stretch=1)
        if flagged_only_cb is not None:
            filter_row.addWidget(flagged_only_cb)
        outer.addLayout(filter_row)
        outer.addWidget(table)
        return container

    # ------------------------------------------------------------------
    # actions
    # ------------------------------------------------------------------

    def sanitize_folder(self):
        input_dir = Path(self.path_edit.text())
        if not input_dir.is_dir():
            QMessageBox.warning(
                self, self._("error_title"), self._("error_select_valid_folder"))
            return
        config_path, _ = QFileDialog.getOpenFileName(
            self, self._("sanitize_config_title"), "",
            "Text Files (*.txt);;All Files (*)")
        if not config_path:
            return
        export_dir = Path(self.storage.get_setting("export_dir"))
        out_root = export_dir / (input_dir.name + "_sanitized")

        self.run_btn.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.summary_label.setText(self._("sanitize_running"))
        self._sanitize_input_dir = input_dir
        self._sanitize_config_path = Path(config_path)
        self._sanitize_out_root = out_root
        self._sanitize_thread = QThread(self)
        self._sanitize_worker = SanitizeWorker(
            input_dir, Path(config_path), out_root)
        self._sanitize_worker.moveToThread(self._sanitize_thread)
        self._sanitize_thread.started.connect(self._sanitize_worker.run)
        self._sanitize_worker.progress.connect(self.log_view.appendPlainText)
        self._sanitize_worker.finished.connect(self._on_sanitize_finished)
        self._sanitize_worker.failed.connect(self._on_sanitize_failed)
        self._sanitize_worker.finished.connect(self._sanitize_thread.quit)
        self._sanitize_worker.failed.connect(self._sanitize_thread.quit)
        self._sanitize_thread.finished.connect(self._sanitize_thread.deleteLater)
        self._sanitize_thread.start()

    def _on_sanitize_finished(self, summary):
        message = masking_summary_text(summary, self._)
        self.summary_label.setText(message)
        self.run_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        if not summary["skipped"] and not summary.get("config_error"):
            self.storage.save_sanitization(
                summary, self._sanitize_input_dir,
                self._sanitize_config_path, self._sanitize_out_root)
            self._refresh_sanitize_history_table()
        if summary.get("config_error"):
            QMessageBox.warning(self, self._("error_title"), message)
        else:
            QMessageBox.information(
                self, self._("sanitize_done_title"), message)

    def _on_sanitize_failed(self, message: str):
        self.summary_label.setText(message)
        self.run_btn.setEnabled(True)
        self.export_btn.setEnabled(True)
        QMessageBox.critical(self, self._("error_title"), message)

    def run_image_sanitize(self, image_path, config_path, output_path):
        """Run one PNG through the engine synchronously and record history.

        The receipt lands next to the output (sanitize_tree convention);
        the history row is saved unless the engine is unavailable
        (folder-flow convention: failures are recorded too).
        """
        receipt_path = output_path.with_name(
            output_path.name + ".receipt.json")
        result = sanitize_file(Path(image_path), Path(config_path),
                               output_path, receipt_path=receipt_path)
        summary = {
            "n_files": 1,
            "ok_count": 1 if result["ok"] else 0,
            "masked_total": result["masked_count"],
            "integrity_bad_count": 0 if result["integrity_verified"] else 1,
            "failed": [] if result["ok"] else [(str(image_path),
                                                result["rc"])],
            "skipped": bool(result["skipped"]),
        }
        if not summary["skipped"]:
            self.storage.save_sanitization(
                summary, Path(image_path).parent, Path(config_path),
                Path(output_path).parent)
            self._refresh_sanitize_history_table()
        return result

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self._("choose_folder_dialog_title"))
        if path:
            self.path_edit.setText(path)
            self.run_btn.setEnabled(True)

    def open_palette(self):
        """The 2.34.0 quick-jump palette: one instance per window,
        raised fresh each time (the input clears, the rows read the
        records anew).  The shortcut (Ctrl/Cmd+K) and the window-menu
        item both land here."""
        if getattr(self, "_palette", None) is None:
            self._palette = QuickJumpPalette(self)
        self._palette.reopen()

    def open_settings(self):
        dialog = SettingsDialog(self.storage, self.lang, self)
        if dialog.exec() == QDialog.Accepted:
            dialog.save()
            self._refresh_history_table()
            # 2.24.0: the appearance follows the choice immediately
            apply_appearance(QApplication.instance(),
                             self.storage.get_setting("appearance"))
            # 2.34.0: the palette-colour icons follow the theme on the
            # next draw - every widget the icon layer attached
            # re-renders with the new window-text colour.
            icons.refresh_all()
            if hasattr(self, "editor_page"):
                self.editor_page.refresh_appearance()

    def open_about(self):
        AboutDialog(self.lang, self).exec()

    def start_scan(self):
        input_dir = Path(self.path_edit.text())
        if not input_dir.is_dir():
            QMessageBox.warning(
                self, self._("error_title"), self._("error_select_valid_folder"))
            return
        self._launch_scan(input_dir, groups=None)

    def _scan_file_filter(self) -> str:
        """2.5.0 (§2-4 ruling): the file-select dialog's patterns are
        machine-generated from the current scan page's own constant -
        doc -> DOC_EXTS, code -> CODE_EXTS, text and audit -> TEXT_EXTS
        - no longer the shared narrow .txt/.md filter that sat narrower
        than both pages' reality.  The secondary All Files filter stays
        (a file outside the constant still reports not_applicable)."""
        key = None
        row = max(0, self.sidebar.currentRow())
        if 0 <= row < len(self._sidebar_rows):
            kind, skey = self._sidebar_rows[row]
            if kind == "page":
                key = skey
        exts = {"doc": DOC_EXTS, "code": CODE_EXTS}.get(key, TEXT_EXTS)
        pattern = " ".join("*%s" % e for e in sorted(exts))
        return "%s;;%s" % (self._("supported_files_filter",
                                  pattern=pattern),
                           self._("all_files_filter"))

    def start_scan_files(self):
        """v0.9.0: file-selection mode. User picks one or more files; they
        are scanned as a single group (any suffix). code_pairs and
        text_pairs will be 0 since there is only one group; the audit
        lane still runs (Sieve-Referee §9: single document + audit
        enabled = standalone audit run)."""
        path, _ = QFileDialog.getOpenFileNames(
            self, self._("choose_files_dialog_title"), "",
            self._scan_file_filter())
        if not path:
            return
        files = [Path(p) for p in path]
        # Use the first file's parent as the nominal input_dir so
        # history save_run has a reasonable path to record.
        input_dir = files[0].parent
        # Single group named after the common parent (matches the
        # folder-mode key shape "{group}/{file}").
        group_name = input_dir.name or "selected"
        groups = [(group_name, files)]
        self._launch_scan(input_dir, groups=groups)

    def _launch_scan(self, input_dir: Path, groups=None):
        """Shared scan launcher for folder and file modes."""
        self.run_btn.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.log_view.clear()
        self.doc_filter_edit.clear()
        self.doc_flagged_only_cb.setChecked(False)
        self.code_filter_edit.clear()
        self.text_filter_edit.clear()
        self.audit_filter_edit.clear()
        self._clear_result_tables()
        self.summary_label.setText(self._("scanning"))

        self._thread = QThread(self)
        # v0.8.0: pass the user's audit-vocab override (empty = bundled default).
        audit_vocab = self.storage.get_setting("audit_modifier_vocab_path") or ""
        self._worker = ScanWorker(
            input_dir, audit_modifier_vocab=audit_vocab, groups=groups)
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.log_view.appendPlainText)
        self._scan_input_dir = input_dir
        self._worker.finished.connect(self._on_scan_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._thread.deleteLater)

        self._scan_running = True
        self._thread.start()

    def _clear_result_tables(self):
        self.doc_table.setRowCount(0)
        self.code_table.setRowCount(0)
        self.text_table.setRowCount(0)
        self.audit_table.setRowCount(0)
        self._set_page_title("doc", n=0)
        self._set_page_title("code", n=0)
        self._set_page_title("text", n=0)
        self._set_page_title("audit", n=0)

    def _on_scan_finished(self, result: ScanResult):
        """Main-thread adapter for the scan worker's finished
        signal: a bound-method connection gives Qt a receiver, so
        the call is queued to the main thread (the handler touches
        widgets and must never run on the worker thread).
        """
        self._on_finished(self._scan_input_dir, result)

    def _on_finished(self, input_dir: Path, result: ScanResult):
        self._scan_running = False
        self._last_result = result
        self._populate_result_tables(result)
        flagged_docs = sum(1 for r in result.doc_results if r.get("flagged"))
        unobserved_docs = sum(
            1 for r in result.doc_results
            if classify_observation(r)[0] == "unobserved")
        self.summary_label.setText(self._(
            "summary_done", groups=len(result.groups),
            docs=len(result.doc_results), flagged=flagged_docs,
            unobserved=unobserved_docs,
            pairs=len(result.code_pairs), tpairs=len(result.text_pairs),
            audit=len(result.audit_results)))
        self.run_btn.setEnabled(True)
        self.export_btn.setEnabled(True)

        # Phase 2: persist this run so it can be revisited later.
        self.storage.save_run(input_dir, result)
        self._refresh_history_table()

    def _on_failed(self, message: str):
        self._scan_running = False
        self.summary_label.setText(self._("summary_error"))
        QMessageBox.critical(self, self._("scan_error_title"), message)
        self.run_btn.setEnabled(True)

    def _populate_result_tables(self, result: ScanResult):
        status_flagged = self._("status_flagged")
        status_clean = self._("status_clean")
        status_unobserved = self._("status_unobserved")

        self.doc_table.setSortingEnabled(False)
        self.doc_table.setRowCount(len(result.doc_results))
        for row, r in enumerate(result.doc_results):
            path_item = QTableWidgetItem(r["path"])
            path_item.setData(Qt.UserRole, r)
            self.doc_table.setItem(row, 0, path_item)
            self.doc_table.setItem(row, 1, QTableWidgetItem(r["mask"]))
            # v1.1.0 (design doc §3.6): the status is read through the single
            # classifier; unobserved gets its own neutral wording and color.
            status, reason, _detail = classify_observation(r)
            if status == "unobserved":
                label = status_unobserved
                if reason:
                    label += " (%s)" % self._("reason_" + reason)
                # v1.4.0: the background follows the three stages; the
                # environment stage keeps the v1.3.0 gray.
                bg = UNOBSERVED_STAGE_BG[unobserved_stage(reason)]
            elif status == "flagged":
                label = status_flagged
                bg = FLAGGED_BG
            else:
                label = status_clean
                bg = None
            self.doc_table.setItem(row, 2, QTableWidgetItem(label))
            if bg is not None:
                for col in range(3):
                    self.doc_table.item(row, col).setBackground(bg)
        self._set_page_title("doc", n=len(result.doc_results))
        self.doc_table.setSortingEnabled(True)
        self._apply_doc_filter()

        self.code_table.setSortingEnabled(False)
        self.code_table.setRowCount(len(result.code_pairs))
        for row, p in enumerate(result.code_pairs):
            a_item = QTableWidgetItem(p["a"])
            a_item.setData(Qt.UserRole, p)
            self.code_table.setItem(row, 0, a_item)
            self.code_table.setItem(row, 1, QTableWidgetItem(p["b"]))
            self.code_table.setItem(row, 2, QTableWidgetItem(p["mask"]))
            for col in range(3):
                self.code_table.item(row, col).setBackground(FLAGGED_BG)
        self._set_page_title("code", n=len(result.code_pairs))
        self.code_table.setSortingEnabled(True)
        self._apply_code_filter()

        self.text_table.setSortingEnabled(False)
        self.text_table.setRowCount(len(result.text_pairs))
        for row, p in enumerate(result.text_pairs):
            a_item = QTableWidgetItem(p["a"])
            a_item.setData(Qt.UserRole, p)
            self.text_table.setItem(row, 0, a_item)
            self.text_table.setItem(row, 1, QTableWidgetItem(p["b"]))
            self.text_table.setItem(row, 2, QTableWidgetItem(p["signal"]))
            self.text_table.setItem(row, 3, QTableWidgetItem(p["pattern_name"]))
            bg = SIGNAL_BG.get(p["signal"], FLAGGED_BG)
            for col in range(4):
                self.text_table.item(row, col).setBackground(bg)
            fg = SIGNAL_FG.get(p["signal"])
            if fg is not None:
                self.text_table.item(row, 2).setForeground(fg)
        self._set_page_title("text", n=len(result.text_pairs))
        self.text_table.setSortingEnabled(True)
        self._apply_text_filter()

        # v0.8.0: Quantifier Audit table - one row per flagged sentence.
        # The full audit entry is stashed on column 0's UserRole so the
        # detail dialog can rebuild the Certainty Markers section.
        self.audit_table.setSortingEnabled(False)
        self.audit_table.setRowCount(len(result.audit_results))
        for row, a in enumerate(result.audit_results):
            file_item = QTableWidgetItem(a["file"])
            file_item.setData(Qt.UserRole, a)
            self.audit_table.setItem(row, 0, file_item)
            sentence = a.get("sentence_text") or ""
            self.audit_table.setItem(row, 1, QTableWidgetItem(sentence))
            self.audit_table.setItem(row, 2, QTableWidgetItem(a["signal"]))
            self.audit_table.setItem(row, 3, QTableWidgetItem(a["pattern_name"]))
            self.audit_table.setItem(row, 4, QTableWidgetItem(a["backing"]))
            self.audit_table.setItem(row, 5, QTableWidgetItem(a["scope"]))
            certainty = ", ".join(a.get("certainty_markers", [])) or "—"
            self.audit_table.setItem(row, 6, QTableWidgetItem(certainty))
            bg = SIGNAL_BG.get(a["signal"], FLAGGED_BG)
            for col in range(7):
                self.audit_table.item(row, col).setBackground(bg)
            # Signal column gets a signal-colored foreground so the row
            # is identifiable even when the pastel background is subtle.
            fg = SIGNAL_FG.get(a["signal"])
            if fg is not None:
                self.audit_table.item(row, 2).setForeground(fg)
        self._set_page_title("audit", n=len(result.audit_results))
        self.audit_table.setSortingEnabled(True)
        self._apply_audit_filter()

    def export_html(self):
        if self._last_result is None:
            return
        default_dir = self.storage.get_setting("export_dir")
        default_path = str(Path(default_dir) / "report.html")
        # v0.9.0: format picker - HTML or Markdown (render_text).
        path, selected_filter = QFileDialog.getSaveFileName(
            self, self._("save_report_dialog_title"), default_path,
            self._("save_report_filter"))
        if not path:
            return
        # Decide the renderer from the selected filter; fall back to
        # extension-based detection if the platform returned no filter.
        fmt = "md" if (".md" in (selected_filter or "") or path.endswith(".md")) \
            else "html"
        # v0.10.0: attach the crowd run history (newest first) so
        # the exported report carries the crowd results section.
        # Inert for the on-screen tables; reloaded every export.
        self._last_result.crowd_runs = self.storage.load_crowd_runs()
        if fmt == "md":
            content = render_text(self._last_result)
        else:
            content = render(self._last_result)
        Path(path).write_text(content, encoding="utf-8")
        QMessageBox.information(
            self, self._("save_complete_title"),
            self._("save_complete_message", path=path))

    # ------------------------------------------------------------------
    # v0.9.0: history clear handlers (教訓 67: bound method, not lambda)
    # ------------------------------------------------------------------

    def _on_history_clear(self):
        """Bound-method handler for the History tab 'Clear' button."""
        if QMessageBox.question(
                self,
                self._("confirm_clear_title"),
                self._("confirm_clear_history"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No) != QMessageBox.Yes:
            return
        self.storage.clear_runs()
        self._refresh_history_table()

    def _on_sanitize_history_clear(self):
        """Bound-method handler for the Sanitize History 'Clear' button."""
        if QMessageBox.question(
                self,
                self._("confirm_clear_title"),
                self._("confirm_clear_sanitizations"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No) != QMessageBox.Yes:
            return
        self.storage.clear_sanitizations()
        self._refresh_sanitize_history_table()

    # ------------------------------------------------------------------
    # filtering
    # ------------------------------------------------------------------

    def _apply_doc_filter(self):
        text = self.doc_filter_edit.text().lower()
        flagged_only = self.doc_flagged_only_cb.isChecked()
        status_flagged = self._("status_flagged")
        for row in range(self.doc_table.rowCount()):
            path_item = self.doc_table.item(row, 0)
            status_item = self.doc_table.item(row, 2)
            if path_item is None:
                continue
            matches_text = text in path_item.text().lower()
            matches_flag = (not flagged_only) or (
                status_item is not None and status_item.text() == status_flagged)
            self.doc_table.setRowHidden(row, not (matches_text and matches_flag))

    def _apply_code_filter(self):
        text = self.code_filter_edit.text().lower()
        for row in range(self.code_table.rowCount()):
            a_item = self.code_table.item(row, 0)
            b_item = self.code_table.item(row, 1)
            if a_item is None or b_item is None:
                continue
            combined = (a_item.text() + " " + b_item.text()).lower()
            self.code_table.setRowHidden(row, text not in combined)

    def _apply_text_filter(self):
        text = self.text_filter_edit.text().lower()
        for row in range(self.text_table.rowCount()):
            a_item = self.text_table.item(row, 0)
            b_item = self.text_table.item(row, 1)
            if a_item is None or b_item is None:
                continue
            combined = (a_item.text() + " " + b_item.text()).lower()
            self.text_table.setRowHidden(row, text not in combined)

    def _apply_audit_filter(self):
        text = self.audit_filter_edit.text().lower()
        for row in range(self.audit_table.rowCount()):
            file_item = self.audit_table.item(row, 0)
            sentence_item = self.audit_table.item(row, 1)
            if file_item is None or sentence_item is None:
                continue
            combined = (file_item.text() + " " + sentence_item.text()).lower()
            self.audit_table.setRowHidden(row, text not in combined)

    # ------------------------------------------------------------------
    # detail dialogs
    # ------------------------------------------------------------------

    def _on_doc_row_activated(self, row: int, _column: int):
        item = self.doc_table.item(row, 0)
        if item is None:
            return
        r = item.data(Qt.UserRole)
        if not r:
            return
        dialog = DetailDialog(
            self._("detail_doc_title", name=Path(r["path"]).name),
            r.get("h_states", {}), DOC_AXIS_LABELS[self.lang], self.lang,
            evidence=r.get("evidence"), parent=self)
        dialog.exec()

    def _on_code_row_activated(self, row: int, _column: int):
        item = self.code_table.item(row, 0)
        if item is None:
            return
        p = item.data(Qt.UserRole)
        if not p:
            return
        dialog = DetailDialog(
            self._("detail_code_title", a=p["a"], b=p["b"]),
            p.get("h_states", {}), CODE_AXIS_LABELS[self.lang], self.lang,
            scores=p.get("scores"), parent=self)
        dialog.exec()

    def _on_text_row_activated(self, row: int, _column: int):
        item = self.text_table.item(row, 0)
        if item is None:
            return
        p = item.data(Qt.UserRole)
        if not p:
            return
        dialog = DetailDialog(
            self._("detail_text_title", a=p["a"], b=p["b"]),
            p.get("h_states", {}), TEXT_AXIS_LABELS[self.lang], self.lang,
            scores=p.get("scores"), reason=p.get("reason"), parent=self)
        dialog.exec()

    def _on_audit_row_activated(self, row: int, _column: int):
        # v0.8.0: open a DetailDialog for a quantifier-audit sentence.
        # The audit lane has no H1-H7 axes (it's a separate lane), so
        # we pass an empty h_states/labels pair and surface everything
        # through the `certainty` section + reason.
        item = self.audit_table.item(row, 0)
        if item is None:
            return
        a = item.data(Qt.UserRole)
        if not a:
            return
        # Fake a single "axis" so the axis_table isn't empty - the
        # audit lane has one verdict per sentence, surfaced as a single
        # row whose "axis" is the sentence's signal.
        audit_labels = {"S": {"en": "Signal", "ja": "シグナル"}[self.lang]}
        h_states = {"S": 1 if a["signal"] == "RED" else 0}
        certainty = {
            "modifier_vocab_sha256": a.get("modifier_vocab_sha256"),
            "modifier_vocab_count": int(a.get("modifier_vocab_count", 0)),
            "certainty_markers": list(a.get("certainty_markers", [])),
        }
        dialog = DetailDialog(
            self._("detail_audit_title", file=a["file"]),
            h_states, audit_labels, self.lang,
            reason=a.get("reason"), certainty=certainty, parent=self)
        dialog.exec()

    # ------------------------------------------------------------------
    # history
    # ------------------------------------------------------------------

    def _refresh_sanitize_history_table(self):
        rows = self.storage.load_sanitizations()
        self.sanitize_history_table.setSortingEnabled(False)
        self.sanitize_history_table.setRowCount(len(rows))
        for row, r in enumerate(rows):
            self.sanitize_history_table.setItem(
                row, 0, QTableWidgetItem(r["timestamp"]))
            self.sanitize_history_table.setItem(
                row, 1, QTableWidgetItem(r["input_dir"]))
            self.sanitize_history_table.setItem(
                row, 2, QTableWidgetItem(r["config_path"]))
            self.sanitize_history_table.setItem(
                row, 3, QTableWidgetItem(r["out_root"]))
            self.sanitize_history_table.setItem(
                row, 4, QTableWidgetItem(
                    "%d (%d)" % (r["n_files"], r["ok_count"])))
            self.sanitize_history_table.setItem(
                row, 5, QTableWidgetItem(str(r["masked_total"])))
            self.sanitize_history_table.setItem(
                row, 6, QTableWidgetItem(
                    str(r["integrity_bad_count"])))
            self.sanitize_history_table.item(row, 0).setData(
                Qt.UserRole, r["id"])
        self._set_page_title("sanitize_history", n=len(rows))
        self.sanitize_history_table.setSortingEnabled(True)

    def _refresh_history_table(self):
        runs = self.storage.list_runs()
        self.history_table.setSortingEnabled(False)
        self.history_table.setRowCount(len(runs))
        for row, r in enumerate(runs):
            self.history_table.setItem(row, 0, QTableWidgetItem(r.timestamp))
            self.history_table.setItem(row, 1, QTableWidgetItem(r.input_dir))
            self.history_table.setItem(
                row, 2, QTableWidgetItem(str(r.groups_count)))
            self.history_table.setItem(
                row, 3,
                QTableWidgetItem(f"{r.doc_count} ({r.flagged_doc_count})"))
            self.history_table.setItem(
                row, 4, QTableWidgetItem(str(r.pair_count)))
            self.history_table.setItem(
                row, 5, QTableWidgetItem(str(r.text_pair_count)))
            # v0.8.0: audit count column
            self.history_table.setItem(
                row, 6, QTableWidgetItem(str(r.audit_count)))
            # stash the run id on the row for double-click lookup
            self.history_table.item(row, 0).setData(Qt.UserRole, r.id)
        self._set_page_title("history", n=len(runs))
        self.history_table.setSortingEnabled(True)
        self._refresh_sanitize_history_table()
        self._refresh_property_history_table()

    def _refresh_property_history_table(self):
        """2.40.0: the property operations' rows, newest first.  The
        action rides the screen's own name, the undo cell answers with
        the log's state (undoable / undone / no log); the values the
        keys carry stay out of the table - the storage's allowlist
        keeps them out first."""
        if not hasattr(self, "props_history_table"):
            return
        runs = self.storage.load_property_runs(limit=20)
        self.props_history_table.setSortingEnabled(False)
        self.props_history_table.setRowCount(len(runs))
        for row, r in enumerate(runs):
            action_key = "explore_bulk_action_" + str(r["action"])
            action_text = tr(self.lang, action_key) \
                if tr(self.lang, action_key) != action_key \
                else str(r["action"])
            key_text = str(r["key"])
            if r["new_key"]:
                key_text += " → " + str(r["new_key"])
            if r["undone"]:
                undo_text = self._("props_history_undone")
            elif r["undo_log"]:
                undo_text = self._("props_history_undoable")
            else:
                undo_text = self._("props_history_none")
            counts_text = "%d / %d / %d" % (r["changed"], r["unchanged"],
                                            r["rejected"])
            cells = [r["ts_utc"], r["vault"], action_text, key_text,
                     counts_text, undo_text]
            for c, text in enumerate(cells):
                self.props_history_table.setItem(
                    row, c, QTableWidgetItem(str(text)))
        self.props_history_table.setSortingEnabled(True)

    def _refresh_crowd_history_table(self):
        """v1.0.0 (spec 5.4 / D140): fill the 8-column crowd history.

        Rows come from load_crowd_runs (already newest first). None
        metrics render as empty cells; records show "in → out" once an
        output exists. Sorting stays off so the newest-first order from
        the storage layer is preserved.
        """
        runs = self.storage.load_crowd_runs(limit=20)
        self.crowd_history_table.setSortingEnabled(False)
        self.crowd_history_table.setRowCount(len(runs))
        for row, r in enumerate(runs):
            records = str(r.get("records_in") or 0)
            if r.get("records_out") is not None:
                records = f"{records} \u2192 {r['records_out']}"
            cells = [
                r.get("timestamp") or "",
                r.get("input_path") or "",
                r.get("output_path") or "",
                records,
                "" if r.get("k_achieved") is None else str(r["k_achieved"]),
                "" if r.get("suppressed") is None else str(r["suppressed"]),
                r.get("status") or "",
                r.get("reason") or "",
            ]
            for column, text in enumerate(cells):
                self.crowd_history_table.setItem(
                    row, column, QTableWidgetItem(text))

    def _on_history_row_activated(self, row: int, _column: int):
        item = self.history_table.item(row, 0)
        if item is None:
            return
        run_id = item.data(Qt.UserRole)
        result = self.storage.load_run(run_id)
        if result is None:
            QMessageBox.warning(
                self, self._("error_title"), self._("history_load_error"))
            return
        self._last_result = result
        self._populate_result_tables(result)
        flagged_docs = sum(1 for r in result.doc_results if r.get("flagged"))
        self.summary_label.setText(self._(
            "summary_history", run_id=run_id, groups=len(result.groups),
            docs=len(result.doc_results), flagged=flagged_docs,
            pairs=len(result.code_pairs), tpairs=len(result.text_pairs),
            audit=len(result.audit_results)))
        self.export_btn.setEnabled(True)
        self._select_page("doc")

    # ------------------------------------------------------------------
    # Crowd tab (sieve-crowd integration): select a table, inspect it,
    # edit the k-anonymity config as JSON, measure (dry-run), then run
    # in the background. Refused runs are a normal result, not an error.
    # ------------------------------------------------------------------

    def _crowd_file_filter(self) -> str:
        """2.5.0 (§2-4 ruling): the pattern rides tableio._EXTENSIONS
        (the engine's own set) instead of a hand-copied string; the
        display stays identical (csv json xml xlsx)."""
        pattern = " ".join("*%s" % e for e in sorted(CROWD_TABLE_EXTS))
        return self._("crowd_file_filter", pattern=pattern)

    def crowd_choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self._("crowd_file_select"), "", self._crowd_file_filter())
        if path:
            self.crowd_load_file(Path(path))

    def crowd_load_file(self, path: Path):
        # v1.3.0: the read goes through Crowd 0.9.0's input layer
        # (read_input): the character code is auto-detected only (BOM
        # UTF-8 / UTF-8 / CP932 - the series policy), .xlsx reads as a
        # workbook, and the engine's notices come back separately.
        try:
            header, rows, notices = crowd_read_table(path)
        except (OSError, InputError) as exc:
            code = getattr(exc, "code", None)
            if code is not None:
                # InputRefused: surface the closed-vocabulary code (or
                # its i18n wording) - never with values.
                QMessageBox.critical(
                    self, self._("error_title"),
                    crowd_refusal_message(code, self.lang))
            else:
                QMessageBox.critical(self, self._("error_title"),
                                     f"{type(exc).__name__}: {exc}")
            return
        # the format detection now lives inside the engine; the receipt
        # io pair still needs it, so keep detecting from the extension
        fmt = detect_format(path.suffix)
        self._crowd_input_path = path
        self._crowd_header = header
        self._crowd_rows = rows
        self._crowd_fmt = fmt
        self._crowd_notices = list(notices)
        self._crowd_inspect_info = None
        self._crowd_last_dry_run = None
        self._crowd_verify_target = None
        self.crowd_verify_path_label.setText("")
        self.crowd_verify_btn.setEnabled(False)
        self.crowd_verify_result_label.setText("")
        self.crowd_input_label.setText(str(path))
        self.crowd_output_edit.setText(str(crowd_default_output(path)))
        self.crowd_config_error_label.setText("")
        self.crowd_dry_run_label.setText("")
        self.crowd_result_label.setText("")
        self.crowd_result_label.setStyleSheet("")
        self.crowd_receipt_view.setPlainText("")
        self._crowd_show_notices(notices)
        self.crowd_inspect_btn.setEnabled(True)
        self.crowd_dry_run_btn.setEnabled(True)
        self.crowd_run_btn.setEnabled(True)
        self.crowd_scan_btn.setEnabled(True)
        self.crowd_run_inspect()
        self.crowd_config_edit.setPlainText(self._crowd_config_template())

    def _crowd_show_notices(self, notices):
        """v1.4.0 (design §3.3): the input notes as a short bulleted
        list under the "About the input" heading, at the top of the
        result details. No color and no icon (information, not a
        warning); empty notices hide both labels entirely. The lines
        are Crowd's own one-line observations - values and sheet names
        never enter them, and they never reach the history."""
        if notices:
            self.crowd_notes_heading.setText(self._("input_notes_heading"))
            self.crowd_notes_label.setText(
                "\n".join("• " + str(n) for n in notices))
            self.crowd_notes_heading.setVisible(True)
            self.crowd_notes_label.setVisible(True)
        else:
            self.crowd_notes_heading.setText("")
            self.crowd_notes_label.setText("")
            self.crowd_notes_heading.setVisible(False)
            self.crowd_notes_label.setVisible(False)

    # ------------------------------------------------------------------
    # v1.4.0 (design §3.1): the table observation (scan).  The HTML is
    # Crowd 0.9.0's output byte for byte, written to a user-only temp
    # file and opened in the system browser; it never enters the
    # history.  The temp file is removed at exit and swept at the next
    # start; "save as" writes the very same bytes.
    # ------------------------------------------------------------------

    def crowd_scan(self):
        """Scan the currently loaded Crowd input (button entry)."""
        if self._crowd_input_path is None:
            return
        self.crowd_scan_file(self._crowd_input_path)

    def crowd_scan_file(self, path):
        """Run the scan on one table path and open the HTML."""
        try:
            temp_path = crowd_scan_open(
                path, lang=self.lang,
                config_path=(str(self._crowd_config_path)
                             if self._crowd_config_path is not None
                             else None))
        except InputError as exc:
            code = getattr(exc, "code", None)
            if code is not None:
                # InputRefused: the closed-vocabulary code (or its i18n
                # wording) - never with values.
                QMessageBox.critical(
                    self, self._("error_title"),
                    crowd_refusal_message(code, self.lang))
            else:
                QMessageBox.critical(self, self._("error_title"),
                                     f"{type(exc).__name__}: {exc}")
            return
        except (OSError, ConfigError) as exc:
            # I/O errors and configuration/pack errors keep the existing
            # generic display (no traceback, no values); refusals carry
            # their closed-vocabulary code wording (handled above).
            QMessageBox.critical(self, self._("error_title"),
                                 f"{type(exc).__name__}: {exc}")
            return
        # a previous scan temp file (if any) goes away; the new one is
        # tracked for the exit-time removal
        if getattr(self, "_scan_temp_path", None) is not None:
            remove_scan_temp_file(self._scan_temp_path)
        self._scan_temp_path = temp_path
        self._scan_html_bytes = temp_path.read_bytes()
        self.crowd_scan_save_btn.setEnabled(True)

    def crowd_scan_save(self):
        """Save the generated scan HTML bytes unchanged."""
        data = getattr(self, "_scan_html_bytes", None)
        if data is None:
            return
        target, _ = QFileDialog.getSaveFileName(
            self, self._("crowd_scan_save_button"), "",
            "HTML (*.html);;All files (*)")
        if not target:
            return
        save_scan_html(target, data)
        self.log_view.appendPlainText("scan HTML saved: " + target)

    def crowd_run_inspect(self):
        if self._crowd_header is None or self._crowd_rows is None:
            return
        info = crowd_inspect(self._crowd_header, self._crowd_rows)
        self._crowd_inspect_info = info
        n = len(self._crowd_rows)
        table = self.crowd_inspect_table
        table.setSortingEnabled(False)
        table.setRowCount(len(info))
        for row, col_info in enumerate(info):
            role, text_en, text_ja = crowd_hint(col_info["name"], col_info, n)
            hint_text = ""
            if role:
                hint_text = text_en if self.lang == "en" else text_ja
            values = [
                col_info["name"],
                str(col_info["distinct"]),
                str(col_info["empty"]),
                "%.0f%%" % (col_info["unique_ratio"] * 100),
                col_info["shape"],
                role if role else "-",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if hint_text:
                    item.setToolTip(hint_text)
                table.setItem(row, column, item)
        table.setSortingEnabled(True)

    def _crowd_config_template(self) -> str:
        """Initial JSON config from the inspect proposal, the same
        shape the sieve-crowd CLI writes with its config template:
        every column starts as role "?" (a suggestion is never
        applied automatically); hinted columns carry an _hint note
        that parse_config ignores."""
        info = self._crowd_inspect_info or []
        n = len(self._crowd_rows or [])
        columns = {}
        for col_info in info:
            role, text_en, text_ja = crowd_hint(col_info["name"], col_info, n)
            if role:
                hint_text = text_en if self.lang == "en" else text_ja
                columns[col_info["name"]] = {"role": "?", "_hint": hint_text}
            else:
                columns[col_info["name"]] = {"role": "?"}
        template = {"k": 5, "l": 1, "max_suppression": 0.05,
                    "columns": columns}
        return json.dumps(template, ensure_ascii=False, indent=2) + "\n"

    def crowd_save_config(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self._("crowd_config_save"), "",
            self._("crowd_filter_json"))
        if not path:
            return
        Path(path).write_text(self.crowd_config_edit.toPlainText(),
                              encoding="utf-8")

    def crowd_load_config(self):
        path, _ = QFileDialog.getOpenFileName(
            self, self._("crowd_config_load"), "",
            self._("crowd_filter_json"))
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, self._("error_title"),
                                 f"{type(exc).__name__}: {exc}")
            return
        self.crowd_config_edit.setPlainText(text)
        self._crowd_config_path = Path(path)
        self.crowd_config_error_label.setText("")

    def crowd_keygen(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self._("crowd_keygen_button"), "",
            self._("crowd_filter_text"))
        if path:
            self.crowd_keygen_to(Path(path))

    def crowd_keygen_to(self, target: Path):
        """Write a fresh 64-hex-digit key file atomically with mode
        600 (the sieve-crowd keygen contract). An existing file is
        only replaced after confirmation. The key content is read
        back from the file at run time; it is never kept in the
        history, receipts or logs."""
        if target.exists():
            answer = QMessageBox.question(
                self, self._("crowd_keygen_button"),
                self._("crowd_confirm_key_replace"),
                QMessageBox.Yes | QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        fd, tmp = tempfile.mkstemp(dir=str(target.parent),
                                   prefix=".sieve-tray-key-")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write((secrets.token_hex(32) + "\n").encode("ascii"))
            os.chmod(tmp, 0o600)
            os.replace(tmp, target)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        self._crowd_key_path = target
        self.crowd_key_file_label.setText(
            f"{self._('crowd_key_file')} {target}")

    def crowd_choose_output(self):
        path, _ = QFileDialog.getSaveFileName(
            self, self._("crowd_output_browse"), "", self._("crowd_file_filter"))
        if path:
            self.crowd_output_edit.setText(path)

    def _crowd_build_config(self):
        """Parse the config editor text (with the optional key file).
        Returns the Config or None; a failure never starts a worker
        and the JSON/validation message carries the offending line
        number from crowd_parse_config."""
        text = self.crowd_config_edit.toPlainText()
        overrides = {}
        if self._crowd_key_path is not None:
            try:
                overrides["key"] = parse_key(
                    self._crowd_key_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, ConfigError) as exc:
                QMessageBox.critical(self, self._("error_title"),
                                     f"{type(exc).__name__}: {exc}")
                return None
        try:
            return crowd_parse_config(text, **overrides)
        except ConfigError as exc:
            self.crowd_config_error_label.setText(
                f"{self._('crowd_config_json_error')}: {exc}")
            return None

    def _crowd_identifier_conflicts(self, cfg) -> list:
        """Columns that look like direct identifiers (the sieve-crowd
        hint proposal is "id", which is driven by the hints._ID set)
        but stay in keep or sensitive."""
        if self._crowd_inspect_info is None:
            return []
        info_by_name = {c["name"]: c for c in self._crowd_inspect_info}
        conflicts = []
        for name in cfg.names(Role.KEEP) + cfg.names(Role.SENSITIVE):
            info = info_by_name.get(name)
            if info is None:
                continue
            suggested, _text_en, _text_ja = crowd_hint(
                name, info, len(self._crowd_rows or []))
            if suggested == "id":
                conflicts.append(name)
        return conflicts

    def _crowd_identifier_gate(self, cfg) -> bool:
        """Run gate: an identifier-like column left in keep/sensitive
        must be confirmed by the user before anything runs."""
        conflicts = self._crowd_identifier_conflicts(cfg)
        if not conflicts:
            return True
        names = "\n".join(conflicts)
        answer = QMessageBox.question(
            self, self._("crowd_confirm_identifier_title"),
            f"{self._('crowd_confirm_identifier_message')}\n{names}",
            QMessageBox.Yes | QMessageBox.No)
        return answer == QMessageBox.Yes

    def _crowd_ready(self) -> bool:
        if self._crowd_header is None or self._crowd_rows is None:
            QMessageBox.warning(self, self._("error_title"),
                                self._("crowd_file_select"))
            return False
        return True

    def crowd_start_dry_run(self):
        if not self._crowd_ready():
            return
        cfg = self._crowd_build_config()
        if cfg is None:
            return
        if not self._crowd_identifier_gate(cfg):
            return
        self.crowd_config_error_label.setText("")
        self._crowd_launch("dry_run", cfg)

    def crowd_start_run(self):
        if not self._crowd_ready():
            return
        output_text = self.crowd_output_edit.text().strip()
        if not output_text:
            return
        output_path = Path(output_text)
        if self._crowd_input_path is not None:
            try:
                same = (output_path.resolve()
                        == self._crowd_input_path.resolve())
            except OSError:
                same = False
            if same:
                QMessageBox.critical(self, self._("error_title"),
                                     self._("crowd_error_output_is_input"))
                return
        if output_path.exists():
            answer = QMessageBox.question(
                self, self._("crowd_output_label"),
                self._("crowd_confirm_output_replace"),
                QMessageBox.Yes | QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        cfg = self._crowd_build_config()
        if cfg is None:
            return
        if not self._crowd_identifier_gate(cfg):
            return
        self.crowd_config_error_label.setText("")
        io = (self._crowd_fmt, self._crowd_fmt)
        self._crowd_launch("run", cfg, io=io, output_path=output_path)

    def _crowd_launch(self, mode, cfg, *, io=None, output_path=None):
        self._crowd_set_running(True)
        self._crowd_thread = QThread(self)
        self._crowd_worker = CrowdWorker(
            mode, self._crowd_header, self._crowd_rows, cfg,
            io=io, output_path=output_path, lang=self.lang)
        self._crowd_worker.moveToThread(self._crowd_thread)
        self._crowd_thread.started.connect(self._crowd_worker.run)
        self._crowd_worker.progress.connect(self.log_view.appendPlainText)
        if mode == "dry_run":
            self._crowd_worker.finished.connect(
                self._on_crowd_dry_run_finished)
        else:
            self._crowd_worker.finished.connect(self._on_crowd_run_finished)
        self._crowd_worker.failed.connect(self._on_crowd_failed)
        self._crowd_worker.finished.connect(self._crowd_thread.quit)
        self._crowd_worker.failed.connect(self._crowd_thread.quit)
        self._crowd_thread.finished.connect(self._crowd_thread.deleteLater)
        self._crowd_thread.start()

    def _crowd_set_running(self, running: bool):
        has_input = self._crowd_header is not None
        self.crowd_file_btn.setEnabled(not running)
        self.crowd_inspect_btn.setEnabled(has_input and not running)
        self.crowd_dry_run_btn.setEnabled(has_input and not running)
        self.crowd_run_btn.setEnabled(has_input and not running)
        self.crowd_config_save_btn.setEnabled(not running)
        self.crowd_config_load_btn.setEnabled(not running)
        self.crowd_keygen_btn.setEnabled(not running)
        self.crowd_output_browse_btn.setEnabled(not running)
        self.crowd_verify_browse_btn.setEnabled(not running)
        self.crowd_verify_btn.setEnabled(
            not running and self._crowd_verify_target is not None)
        # 2.37.0: the matching section follows the same running state
        self.crowd_match_public_browse.setEnabled(not running)
        self.crowd_match_external_browse.setEnabled(not running)
        if running:
            self.crowd_match_btn.setEnabled(False)
        else:
            self._sync_crowd_match_ready()
        self.crowd_match_status_label.setText(
            self._("crowd_running") if running else "")

    def _on_crowd_dry_run_finished(self, summary):
        self._crowd_last_dry_run = summary
        self._crowd_set_running(False)
        self.crowd_dry_receipt_btn.setEnabled(True)
        self.crowd_dry_run_label.setText(
            f"{self._('crowd_dry_run_before')} {summary.get('before_alone')}"
            f" \u2192 {self._('crowd_dry_run_after')}"
            f" {summary.get('after_alone')}")
        self.crowd_receipt_view.setPlainText(
            summary.get("report_text") or "")

    def crowd_show_dry_run_receipt(self):
        summary = self._crowd_last_dry_run
        if summary is not None:
            self.crowd_receipt_view.setPlainText(
                summary.get("report_text") or "")

    def _on_crowd_run_finished(self, summary):
        self._crowd_set_running(False)
        pairs = [
            (self._("crowd_result_status"), summary.get("status")),
            (self._("crowd_result_records_in"), summary.get("records_in")),
            (self._("crowd_result_records_out"), summary.get("records_out")),
            (self._("crowd_result_suppressed"), summary.get("suppressed")),
            (self._("crowd_result_k_achieved"), summary.get("k_achieved")),
        ]
        lines = [f"{name}: {value}" for name, value in pairs]
        if summary.get("ok"):
            background, foreground = CROWD_OK_BG, CROWD_OK_FG
        else:
            background = SIGNAL_BG["YELLOW"]
            foreground = SIGNAL_FG["YELLOW"]
            lines.append(self._("crowd_result_refused"))
            reason = summary.get("reason")
            if reason:
                lines.append(
                    f"{self._('crowd_result_refused_reason')}: {reason}")
        self.crowd_result_label.setText("\n".join(lines))
        self.crowd_result_label.setStyleSheet(
            f"background: {background.name()};"
            f" color: {foreground.name()};")
        self.crowd_receipt_view.setPlainText(
            summary.get("report_text") or "")
        if summary.get("ok"):
            # the final check's default target: the table this run just
            # wrote (another table can still be picked)
            output_text = self.crowd_output_edit.text().strip()
            if output_text:
                self._crowd_verify_target = Path(output_text)
                self.crowd_verify_path_label.setText(output_text)
                self.crowd_verify_btn.setEnabled(True)
        record = dict(summary)
        record["input_path"] = (
            str(self._crowd_input_path)
            if self._crowd_input_path is not None else None)
        record["output_path"] = (
            str(self.crowd_output_edit.text().strip())
            if summary.get("ok") else None)
        record["config_path"] = (
            str(self._crowd_config_path)
            if self._crowd_config_path is not None else None)
        self.storage.save_crowd_run(record)
        self._refresh_crowd_history_table()

    def _on_crowd_failed(self, message):
        self._crowd_set_running(False)
        self.crowd_result_label.setText(message)
        self.crowd_result_label.setStyleSheet(
            f"background: {SIGNAL_BG['RED'].name()};"
            f" color: {SIGNAL_FG['RED'].name()};")
        QMessageBox.critical(self, self._("error_title"), message)

    # ------------------------------------------------------------------
    # v2.33.0 (the final check): the engine's verify on a table before
    # it travels. The default target is the table the last run wrote;
    # another table can be picked. The settings ride the existing
    # anonymization config and only k and l can be typed - an empty
    # field keeps the configured value, and a malformed value surfaces
    # the engine's own refusal sentence as-is.
    # ------------------------------------------------------------------

    def crowd_verify_choose_table(self):
        pattern = " ".join("*" + e for e in sorted(CROWD_TABLE_EXTS))
        path, _ = QFileDialog.getOpenFileName(
            self, self._("crowd_verify_target_label"), "",
            self._("crowd_file_filter").format(pattern=pattern))
        if not path:
            return
        self._crowd_verify_target = Path(path)
        self.crowd_verify_path_label.setText(str(path))
        self.crowd_verify_btn.setEnabled(True)
        self.crowd_verify_result_label.setText("")

    def _crowd_verify_kl(self):
        """The k/l overrides from the two fields: an empty field hands
        no override (the configured value stands); a typed value rides
        the engine's own validation, so a malformed value surfaces its
        refusal sentence unchanged."""
        overrides = {}
        for key, field in (("k", self.crowd_verify_k_edit),
                           ("l", self.crowd_verify_l_edit)):
            text = field.text().strip()
            if not text:
                continue
            try:
                overrides[key] = int(text)
            except ValueError:
                overrides[key] = text
        return overrides

    def crowd_start_verify(self):
        if self._crowd_verify_target is None:
            return
        if not self._crowd_ready():
            return
        text = self.crowd_config_edit.toPlainText()
        try:
            cfg = crowd_parse_config(text, **self._crowd_verify_kl())
        except ConfigError as exc:
            # the parse's own refusal (a malformed value, a k below 2)
            self.crowd_verify_result_label.setText(str(exc))
            return
        self.crowd_config_error_label.setText("")
        self._crowd_set_running(True)
        self.crowd_verify_result_label.setText("")
        self._crowd_thread = QThread(self)
        self._crowd_worker = CrowdWorker(
            "verify", self._crowd_header, self._crowd_rows, cfg,
            lang=self.lang, verify_path=self._crowd_verify_target)
        self._crowd_worker.moveToThread(self._crowd_thread)
        self._crowd_thread.started.connect(self._crowd_worker.run)
        self._crowd_worker.progress.connect(self.log_view.appendPlainText)
        self._crowd_worker.finished.connect(
            self._on_crowd_verify_finished)
        self._crowd_worker.failed.connect(self._on_crowd_failed)
        self._crowd_worker.finished.connect(self._crowd_thread.quit)
        self._crowd_worker.failed.connect(self._crowd_thread.quit)
        self._crowd_thread.finished.connect(self._crowd_thread.deleteLater)
        self._crowd_thread.start()

    def _on_crowd_verify_finished(self, result):
        self._crowd_set_running(False)
        if result.get("error"):
            # the engine's own refusal sentence, one line, as-is
            self.crowd_verify_result_label.setText(result["error"])
            return
        f = result["findings"]
        sensitive = f.get("sensitive") or []
        identifiers = f.get("identifier_columns_present") or []
        lines = [
            f"{self._('crowd_verify_status')}: {f.get('status')}",
            f"{self._('crowd_verify_records')}: {f.get('records')}",
            f"{self._('crowd_verify_classes')}: {f.get('classes')}",
            f"{self._('crowd_verify_smallest_class')}: "
            f"{f.get('smallest_class')}",
            f"{self._('crowd_verify_unique_rows')}: {f.get('unique_rows')}",
            f"{self._('crowd_verify_below_k')}: "
            f"{f.get('rows_below_k')} / {f.get('classes_below_k')}",
            f"{self._('crowd_verify_identifiers')}: "
            + (", ".join(identifiers) if identifiers
               else self._("crowd_verify_identifiers_none")),
        ]
        for entry in sensitive:
            lines.append(self._(
            "crowd_verify_diversity",
            col=entry.get("column"),
            md=entry.get("min_distinct"),
            bl=entry.get("classes_below_l")))
        self.crowd_verify_result_label.setText("\n".join(lines))

    # ------------------------------------------------------------------
    # 2.37.0 (the external-table matching): the engine's link
    # observation on the two picked tables, the settings riding the
    # page's own config editor.
    # ------------------------------------------------------------------

    def _crowd_match_pick(self, which):
        pattern = " ".join("*" + e for e in sorted(CROWD_TABLE_EXTS))
        path, _ = QFileDialog.getOpenFileName(
            self, self._("crowd_match_title"), "",
            self._("crowd_file_filter").format(pattern=pattern))
        if not path:
            return
        setattr(self, which, Path(path))
        self.crowd_match_public_path.setText(
            str(self._crowd_match_public) if self._crowd_match_public
            else "")
        self.crowd_match_external_path.setText(
            str(self._crowd_match_external) if self._crowd_match_external
            else "")
        self._sync_crowd_match_ready()
        self.crowd_match_result_label.setText("")
        self.crowd_match_table.setRowCount(0)

    def crowd_match_choose_public(self):
        self._crowd_match_pick("_crowd_match_public")

    def crowd_match_choose_external(self):
        self._crowd_match_pick("_crowd_match_external")

    def _sync_crowd_match_ready(self):
        ready = (self._crowd_match_public is not None
                 and self._crowd_match_external is not None)
        self.crowd_match_btn.setEnabled(ready)

    def crowd_start_match(self):
        if self._crowd_match_public is None \
                or self._crowd_match_external is None:
            return
        on_texts = [line.strip()
                    for line in self.crowd_match_on_edit.toPlainText()
                    .splitlines() if line.strip()]
        if not on_texts:
            self.crowd_match_result_label.setText(
                self._("crowd_match_on_hint"))
            return
        self.crowd_match_result_label.setText("")
        self.crowd_match_table.setRowCount(0)
        self._crowd_set_running(True)
        self._crowd_thread = QThread(self)
        self._crowd_worker = CrowdWorker(
            "link", None, None, None,
            link_public=self._crowd_match_public,
            link_external=self._crowd_match_external,
            link_on=on_texts,
            link_config_text=self.crowd_config_edit.toPlainText())
        self._crowd_worker.moveToThread(self._crowd_thread)
        self._crowd_thread.started.connect(self._crowd_worker.run)
        self._crowd_worker.finished.connect(self._on_crowd_match_finished)
        self._crowd_worker.failed.connect(self._on_crowd_match_failed)
        self._crowd_worker.finished.connect(self._crowd_thread.quit)
        self._crowd_worker.failed.connect(self._crowd_thread.quit)
        self._crowd_thread.finished.connect(self._crowd_thread.deleteLater)
        self._crowd_thread.start()

    def _on_crowd_match_finished(self, result):
        self._crowd_set_running(False)
        if result.get("error"):
            # the engine's own refusal sentence, one line, as-is
            self.crowd_match_result_label.setText(result["error"])
            return
        rows = crowd_link_rows(result["findings"])
        table = self.crowd_match_table
        # the fill rides its own order: sorting stops for the fill and
        # comes back after it (the history table's convention)
        table.setSortingEnabled(False)
        table.setRowCount(len(rows))
        for r, (key, value) in enumerate(rows):
            label = QTableWidgetItem(
                self._(key) if str(key).startswith("crowd_match_")
                else str(key))
            cell = QTableWidgetItem(str(value))
            for item_cell in (label, cell):
                item_cell.setFlags(item_cell.flags()
                                   & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, 0, label)
            table.setItem(r, 1, cell)
        table.setSortingEnabled(True)
        self.crowd_match_result_label.setText("")

    def _on_crowd_match_failed(self, message):
        self._crowd_set_running(False)
        self.crowd_match_result_label.setText(message)
        QMessageBox.critical(self, self._("error_title"), message)


def main():
    # v2.1.0 (request §3.10, the 2026-11-11 ruling): the frozen
    # distribution app runs its own self-checks headlessly - release.yml
    # starts the built artifact with the five `--self-check` shapes
    # (gate / cohort / manifest / pack / draw - SL-T20 added the three
    # Seal shapes) right after the build and fails the release when
    # the exit code is 1 or 2 (0 = the expected values matched).
    # The dispatch sits before QApplication, so a self-check run never
    # opens a window; the GUI launches only without those arguments.
    # The stdout/stderr guard covers the --windowed builds, where the
    # streams may be None and the self-check's prints would crash.
    if len(sys.argv) > 2 and \
            sys.argv[1] in ("gate", "cohort", "manifest", "pack", "draw", "normalize", "clean", "table-diff") \
            and "--self-check" in sys.argv[2:]:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        from sieve_tray import _gate_main
        sys.exit(_gate_main(sys.argv[1:]))
    # 2.33.1: the distribution self-check - `SieveTray --self-check`
    # checks the bundled files (the manual chapters, the startup icon,
    # the resource directories) and prints the missing names one per
    # line; it runs headlessly before QApplication like the
    # per-command shapes.
    if len(sys.argv) == 2 and sys.argv[1] == "--self-check":
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        from sieve_tray import _gate_main
        sys.exit(_gate_main(sys.argv[1:]))
    # 2.30.0 (the Scratch Run page): the frozen app's own Python
    # fallback.  When no system Python is found, the runner re-starts
    # the app itself in the run-only mode (`<app> --scratch-run <dir>`)
    # and this dispatch runs the folder's main.py inside that fresh
    # process - the frozen app is a Python interpreter.  The dispatch
    # sits before QApplication, so a run-only child never opens a
    # window; the streams stay the parent's pipes (the guard covers
    # the --windowed builds, where they may be None).  Measured on the
    # published build pipeline: the child's sys.executable is the app
    # itself and the whole standard library rides the build through
    # the scratch module's hook.
    if len(sys.argv) > 2 and sys.argv[1] == scratch_model.SCRATCH_RUN_ARG:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")
        sys.exit(scratch_model.run_only_child(sys.argv[2]))
    # 2.17.0: the offline viewer's scheme registration precedes the
    # application object - a late registration leaves the viewer's
    # links silent (the module import registers it too; this call keeps
    # the order explicit on the real startup path)
    import sieve_tray_viewer
    sieve_tray_viewer.register_scheme()
    app = QApplication(sys.argv)
    icon_path = resource_path("assets/icon.png")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    # Required on Windows for any frozen (PyInstaller) executable that
    # uses multiprocessing anywhere in its dependency tree - Sieve-Referee
    # uses ProcessPoolExecutor internally. Without this, a frozen Windows
    # .exe can re-launch itself for every spawned worker process instead
    # of running as a plain worker, leading to a runaway process storm.
    # It's a no-op on macOS/Linux and in normal (non-frozen) runs, so it's
    # safe to always call.
    freeze_support()
    main()
