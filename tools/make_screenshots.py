"""Generate the README screenshots offscreen (no user interaction).

2.38.0: one script for the whole set.  The 2.9.0 screens (the pages the
README's purpose sections carry) are re-shot under the same conditions
as before, the 2.10.0 write-notes preview pair rides along, and the
results the purpose sections talk about join as their own shots: the
gate run with its verification, the document detail dialog's Office
table, the Word-document masking result, the external-table matching,
the file list with the key file, the rename plan, the tidy-PDF split,
the help page with a question answered, and (2.39.0) the version
comparison of the two fictional versions.

The capture rides the bundled samples only: the notes sample and the
office sample pack (samples/office), copied into one fixed work folder
under the system temporary directory.  Every path a screen shows is
that capture path - fixed between runs, and carrying no user name.

Conditions (the 2.2.0 offscreen set, kept): the main window at its
default offscreen size, the default (light) palette, one run per
language, the page shots grab the page widget itself, the detail
dialog grabs the dialog widget.  The capture is shot on the Linux
offscreen platform; the CI runs the image-set checks only, never the
capture.

Usage:  python tools/make_screenshots.py [--out docs/screenshots]
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextCursor

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

# the pages the README shows, in shooting order; the key is the page
# identifier, the shot name keeps the historical file names
PAGE_SHOTS = (
    ("crowd", "anonymize-tab"),
    ("manifest", "manifest-page"),
    ("draw", "draw-page"),
    ("clean", "clean-page"),
    ("normalize", "normalize-page"),
    ("table_diff", "table-diff-page"),
    ("mask", "mask-page"),
    ("editor", "editor-page"),
    ("notes", "notes-page"),
)

WORKDIR = Path(tempfile.gettempdir()) / "sieve-tray-shots"

# the anonymize page's matching section reads the same anonymization
# config the page's editor carries; the sample config declares the
# published table's columns (the external table's names differ, the
# on lines pair them)
CROWD_CONFIG = {
    "columns": {
        "名前": {"role": "id", "action": "drop"},
        "電話番号": {"role": "qi", "type": "exact"},
        "都道府県": {"role": "qi", "type": "exact"},
    },
}


def build_workdir():
    """Rebuild the fixed capture folder from the bundled samples."""
    if WORKDIR.exists():
        shutil.rmtree(WORKDIR)
    WORKDIR.mkdir(parents=True)
    shutil.copytree(REPO / "samples" / "notes_sample", WORKDIR / "notes")
    # 2.40.0: the property screens shoot the fictional property notes
    # (one note with the typed keys, two carrying status values, one
    # with the variant spelling) - the sample vault's own notes stay
    # as they are
    (WORKDIR / "notes" / "企画メモ.md").write_text(
        "---\n"
        "title: 企画メモ\n"
        "status: draft\n"
        "priority: 3\n"
        "due: 2027-01-31\n"
        "tags:\n"
        "  - 企画\n"
        "  - 試案\n"
        "---\n"
        "\n"
        "# 企画メモ\n"
        "\n"
        "画面の撮影用の架空のメモです。\n",
        encoding="utf-8")
    (WORKDIR / "notes" / "読書記録.md").write_text(
        "---\n"
        "title: 読書記録\n"
        "status: published\n"
        "rating: 4\n"
        "---\n"
        "\n"
        "# 読書記録\n"
        "\n"
        "画面の撮影用の架空の記録です。\n",
        encoding="utf-8")
    (WORKDIR / "notes" / "Tags一覧.md").write_text(
        "---\n"
        "Tags: [整理]\n"
        "---\n"
        "\n"
        "# Tags一覧\n"
        "\n"
        "表記ゆれの表示の撮影用の架空のノートです。\n",
        encoding="utf-8")
    # 2.43.0: the saved searches' tab shoots the four fictional
    # searches (the names and the descriptions carry no real words;
    # the definition file rides the engine's own write)
    import sieve_notes
    for name, where, desc in (
            ("企画の下書き", ["property:status=draft"], "仕上げる前の企画"),
            ("公開の記録", ["property:status=published"], None),
            ("企画タグ", ["tag:企画"], "企画の印のついたノート"),
            ("孤立ノート", ["orphan"], None)):
        sieve_notes.save_search(WORKDIR / "notes", name, where=where,
                                description=desc, execute=True)
    # 2.44.0: the note tables' tab shoots the three fictional tables
    # (the definition file rides the engine's own write)
    for name, kwargs in (
            ("一覧", {"columns": ["name", "property:status", "tags",
                                 "property:priority"]}),
            ("公開の表", {"columns": ["name", "property:status"],
                          "search": "公開の記録"}),
            ("企画の表", {"columns": ["name"],
                          "search": "企画の下書き"})):
        r = sieve_notes.save_view(WORKDIR / "notes", name, execute=True,
                                  **kwargs)
        assert r.get("error") is None, (name, r)
    # 2.41.0: the diagram and math preview shoots one fictional note
    # (the fence and the formulas carry no real names and no paths)
    (WORKDIR / "notes" / "企画の流れ.md").write_text(
        "# 企画の流れ\n"
        "\n"
        "画面の撮影用の架空のノートです。\n"
        "\n"
        "```mermaid\n"
        "flowchart LR\n"
        "A[草案] --> B{確認}\n"
        "B -->|はい| C(公開)\n"
        "B -->|いいえ| D[手直し]\n"
        "D --> A\n"
        "```\n"
        "\n"
        "進捗は $\\alpha+\\beta$ の形で記録します。\n"
        "\n"
        "```chart\n"
        "type: bar\n"
        "title: 件数\n"
        "labels: [草案, 確認, 公開]\n"
        "values: [12, 18, 9]\n"
        "```\n"
        "\n"
        "```mermaid\n"
        "gantt\n"
        "  title 計画\n"
        "  dateFormat YYYY-MM-DD\n"
        "  section 準備\n"
        "  設計 :a1, 2026-01-05, 5d\n"
        "  実装 :after a1, 7d\n"
        "```\n"
        "\n"
        "```mermaid\n"
        "graph TD\n"
        "A --> B\n"
        "subgraph S\n"
        "B --> C\n"
        "end\n"
        "style A fill:#f00\n"
        "```\n",
        encoding="utf-8")
    shutil.copytree(REPO / "samples" / "office", WORKDIR / "office")
    shutil.copytree(REPO / "samples" / "gate", WORKDIR / "gate-in")
    shutil.copytree(REPO / "samples" / "note_templates", WORKDIR / "rename-in")
    # 2.39.0: the version comparison runs on the two fictional versions
    # of one document (the third version stays for the carry-over run)
    shutil.copytree(REPO / "samples" / "compare", WORKDIR / "compare")
    # the scan reads one submission per subfolder; the three office
    # samples ride one sample submission
    submission = WORKDIR / "scan-in" / "submission"
    submission.mkdir(parents=True)
    for name in ("survey.xlsx", "talk.pptx", "minutes.docx"):
        shutil.copy2(WORKDIR / "office" / name, submission / name)
    (WORKDIR / "out").mkdir()
    return WORKDIR


def _pump(app, ready, limit=2000):
    """The test suite's pump: processEvents plus a 10 ms breath."""
    from PySide6.QtCore import QThread
    for _ in range(limit):
        if ready():
            return True
        app.processEvents()
        QThread.msleep(10)
    return ready()


def _tree_filled(page):
    return page._index is not None and page.tree.topLevelItemCount() > 0


def _notes_filled(page):
    return page.notes_totals_table.rowCount() > 0


def _save(pix, out_dir, name, lang):
    out_dir_path = out_dir / ("%s-%s.png" % (name, lang))
    pix.save(str(out_dir_path))
    print("%s-%s.png %dx%d" % (name, lang, pix.width(), pix.height()))


def _grab_page(widget):
    return widget.grab()


def _scroll_bottom(area, app):
    bar = area.verticalScrollBar()
    bar.setValue(bar.maximum())
    app.processEvents()


# the content-heavy page shots (the run results and the answered
# question) ride a taller window, so the sections they name fit the
# viewport; the plain pages keep the default window shape
TALL_SHOTS = ("docx-mask", "crowd-link", "pdf-page", "help-page",
              "compare-versions-page", "editor-properties",
              "explore-properties-page", "props-plan",
              "explore-searches-page", "explore-tables-page")


def _resize_tall(win, app, name, on):
    if name in TALL_SHOTS:
        # the saved searches' and the note tables' tabs carry the
        # listing, the caption and the run's rows (one tall window
        # fits all three)
        height = 1040 if name in ("explore-searches-page",
                                  "explore-tables-page") else 880
        win.resize(960, height if on else 640)
        _pump(app, lambda: True, limit=30)


def _scroll_to(win, app, widget, margin=8):
    """Scroll the page's own scroll area so the widget sits at the
    top of the viewport (the result sections sit below the fold)."""
    area = win.pages.currentWidget()
    content = area.widget()
    y = widget.mapTo(content, QPoint(0, 0)).y() - margin
    area.verticalScrollBar().setValue(max(0, y))
    _pump(app, lambda: True, limit=10)


def _scroll_bottom_at(win, app, widget, pad=12):
    """Scroll the page's own scroll area so the widget's bottom sits
    at the viewport's bottom (the result tables end the run)."""
    area = win.pages.currentWidget()
    content = area.widget()
    bottom = (widget.mapTo(content, QPoint(0, 0)).y() + widget.height()
              + pad)
    viewport = area.viewport().height()
    area.verticalScrollBar().setValue(max(0, bottom - viewport))
    _pump(app, lambda: True, limit=10)


def _run_scan(app, win, lang):
    """The scan over the sample submission folder; returns the result
    rows of the document page (the detail dialog reads its row data)."""
    win.path_edit.setText(str(WORKDIR / "scan-in"))
    win.start_scan()
    ok = _pump(app, lambda: win.doc_table.rowCount() > 0
               and not getattr(win, "_scan_running", False))
    if not ok:
        raise SystemExit("the scan never arrived (%s)" % lang)
    rows = []
    for row in range(win.doc_table.rowCount()):
        item = win.doc_table.item(row, 0)
        if item is not None:
            rows.append((item.text(), item.data(Qt.UserRole)))
    return rows


def _office_dialog(app, win, lang, rows):
    """The document detail dialog over the workbook row (the same
    construction the double-click handler runs)."""
    from sieve_tray_gui import DOC_AXIS_LABELS, DetailDialog
    data = None
    for text, payload in rows:
        if payload and Path(text).name == "survey.xlsx":
            data = payload
            break
    if data is None:
        raise SystemExit("the workbook row never arrived (%s)" % lang)
    dialog = DetailDialog(
        win._("detail_doc_title", name="survey.xlsx"),
        data.get("h_states", {}), DOC_AXIS_LABELS[lang], lang,
        evidence=data.get("evidence"), parent=win)
    dialog.resize(620, 700)
    dialog.show()
    _pump(app, lambda: True)
    pix = dialog.grab()
    dialog.close()
    dialog.deleteLater()
    return pix


def _shoot_diagram(lang, out_dir, app):
    """The 2.41.0 diagram preview shot, on its own window: the pane
    rides the QTextBrowser surface here (the offscreen compositor
    draws the WebEngine pages too late for the grab), the same markup
    the offline viewer shows, the figures rasterized by the pane
    itself."""
    import sieve_tray_viewer
    real_available = sieve_tray_viewer.available
    sieve_tray_viewer.available = lambda: False
    try:
        from PySide6.QtWidgets import QApplication
        import sieve_tray_gui as gui
        from sieve_tray_storage import Storage
        win = gui.MainWindow(storage=Storage(str(WORKDIR / "history.db")),
                             lang=lang)
        win.show()
        win._select_page("editor")
        app.processEvents()
        page = win.editor_page
        page._set_vault(WORKDIR / "notes")
        page.open_note_relpath("企画の流れ.md")
        page._act_preview_side.trigger()
        # 2.42.0: the fictional note carries the flowcharts, the chart
        # fence and the gantt fence - four figures under one numbering
        ok = _pump(app, lambda: len(page.preview_pane._diagrams) == 4)
        if not ok:
            raise SystemExit("the figures never drew (%s)" % lang)
        _pump(app, lambda: True, limit=10)
        pix = win.pages.currentWidget().grab()
        _save(pix, out_dir, "editor-diagram", lang)
        page.shutdown_thread()
        win.close()
    finally:
        sieve_tray_viewer.available = real_available


def shoot(lang, out_dir, app):
    from sieve_tray_storage import Storage
    import sieve_tray_gui as gui

    tmp = Path(tempfile.mkdtemp(prefix="shots_%s_" % lang))
    win = gui.MainWindow(storage=Storage(str(tmp / "history.db")),
                         lang=lang)
    win.resize(960, 640)
    win.show()
    _pump(app, lambda: True)

    # the whole window on the start page (the historical main-window
    # shot keeps the window in its start state)
    _save(win.grab(), out_dir, "main-window", lang)

    # -- the write-notes page: the fixed notes folder opens through the
    # editor's own vault switch, one note per tab
    editor_page = win.editor_page
    editor_page._set_vault(WORKDIR / "notes")
    ok = _pump(app, lambda: _tree_filled(editor_page))
    if not ok:
        raise SystemExit("the editor index never arrived (%s)" % lang)
    editor_page.open_note_relpath("はじめに.md")
    _pump(app, lambda: editor_page.tabs.count() == 1)

    # the notes page observes the same fixed folder
    notes_page = win.notes_page
    notes_page.notes_input_edit.setText(str(WORKDIR / "notes"))
    notes_page.run_observe()
    ok = _pump(app, lambda: _notes_filled(notes_page))
    if not ok:
        raise SystemExit("the notes observation never arrived (%s)" % lang)

    # -- the gate run: the bundled gate samples travel to the fixed
    # output folder, and the verification reads the receipt back
    gate = win.gate_page
    gate.gate_input_edit.setText(str(WORKDIR / "gate-in"))
    gate.gate_output_edit.setText(str(WORKDIR / "out" / ("gate-%s" % lang)))
    gate.run_gate()
    gate.verify_receipt()
    win._select_page("gate")
    app.processEvents()
    gate.gate_log.verticalScrollBar().setValue(
        gate.gate_log.verticalScrollBar().maximum())
    area = win.pages.currentWidget()
    area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir, "gate-result", lang)

    # -- the document page's scan over the office sample, then the
    # detail dialog the workbook's row opens
    rows = _run_scan(app, win, lang)
    win._select_page("doc")
    app.processEvents()
    pix = _office_dialog(app, win, lang, rows)
    _save(pix, out_dir, "office-detail", lang)

    # -- the masking page: the plain page shot comes first, then the
    # Word run - one sample document through the sample rules, the
    # receipt's counts stay in the result table
    mask = win.mask_page
    win._select_page("mask")
    app.processEvents()
    _save(_grab_page(win.pages.currentWidget()), out_dir, "mask-page", lang)
    mask.mask_rules_edit.setText(str(WORKDIR / "office" / "rules.txt"))
    mask.mask_docx_edit.setText(str(WORKDIR / "office" / "minutes.docx"))
    mask.run_docx_masking()
    app.processEvents()
    _resize_tall(win, app, "docx-mask", True)
    # the result table rides its own 120 px viewport; the comments and
    # the properties rows are the ones the run answers, so the table's
    # own view joins them at the top
    from sieve_tray_i18n import tr
    from PySide6.QtWidgets import QAbstractItemView
    table = mask.mask_docx_table
    want = tr(lang, "mask_docx_item_removed_comments")
    for row in range(table.rowCount()):
        item = table.item(row, 0)
        if item is not None and item.text() == want:
            table.scrollToItem(item,
                               QAbstractItemView.ScrollHint.PositionAtTop)
            break
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir, "docx-mask", lang)
    _resize_tall(win, app, "docx-mask", False)

    # -- the anonymize page's own shot rides at the top of the page,
    # then the external matching: the two sample tables meet on the
    # matched columns, the settings ride the sample config
    win._select_page("crowd")
    app.processEvents()
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "anonymize-tab", lang)
    crowd_json = json.dumps(CROWD_CONFIG, ensure_ascii=False)
    win.crowd_config_edit.setPlainText(crowd_json)
    win._crowd_match_public = WORKDIR / "office" / "published.csv"
    win._crowd_match_external = WORKDIR / "office" / "external.csv"
    win.crowd_match_public_path.setText(str(win._crowd_match_public))
    win.crowd_match_external_path.setText(str(win._crowd_match_external))
    win._sync_crowd_match_ready()
    win.crowd_match_on_edit.setPlainText("名前=氏名\n電話番号=電話番号")
    win.crowd_start_match()
    ok = _pump(app, lambda: win.crowd_match_table.rowCount() > 0)
    if not ok:
        raise SystemExit("the matching never arrived (%s)" % lang)
    _resize_tall(win, app, "crowd-link", True)
    _scroll_to(win, app, win.crowd_match_title_label)
    win.crowd_match_table.sortItems(0, Qt.AscendingOrder)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir, "crowd-link", lang)
    _resize_tall(win, app, "crowd-link", False)

    # -- the file list with the key file: the sample folder and the
    # sample key produce the check code the record carries
    manifest = win.manifest_page
    manifest.manifest_input_edit.setText(str(WORKDIR / "office"))
    manifest.manifest_output_edit.setText(str(WORKDIR / "out"
                                              / ("manifest-%s" % lang)))
    manifest.manifest_key_edit.setText(str(WORKDIR / "office" / "key.txt"))
    manifest.run_manifest()
    win._select_page("manifest")
    app.processEvents()
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "manifest-page", lang)

    # -- the rename plan: the sample templates folder under the sample
    # rule; the default draws up the plan only
    rename = win.rename_page
    rename.rename_input_edit.setText(str(WORKDIR / "rename-in"))
    rename.rename_output_edit.setText(str(WORKDIR / "out"
                                          / ("rename-%s" % lang)))
    rename.rename_pattern_edit.setText("{seq:3}_{stem}{ext}")
    rename.run_rename()
    win._select_page("rename")
    app.processEvents()
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "rename-plan", lang)

    # -- 2.39.0: the version comparison of the two fictional versions;
    # the first review row stays selected, so the details carry the
    # removed and the added values
    compare = win.compare_page
    compare.compare_versions_old_edit.setText(
        str(WORKDIR / "compare" / "v1.md"))
    compare.compare_versions_new_edit.setText(
        str(WORKDIR / "compare" / "v2.md"))
    compare.run_compare()
    ok = _pump(app, lambda: compare.compare_queue_table.rowCount() > 0)
    if not ok:
        raise SystemExit("the comparison never arrived (%s)" % lang)
    win._select_page("compare_versions")
    app.processEvents()
    compare.compare_queue_table.selectRow(0)
    _resize_tall(win, app, "compare-versions-page", True)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "compare-versions-page", lang)
    _resize_tall(win, app, "compare-versions-page", False)

    # -- the tidy-PDF split: the three-page sample splits at the range
    pdf = win.pdf_page
    pdf_out = WORKDIR / "out" / ("pdf-%s" % lang)
    pdf_out.mkdir(parents=True, exist_ok=True)
    pdf.pdf_op_combo.setCurrentIndex(0)
    pdf.pdf_input_edit.setText(str(WORKDIR / "office" / "handout.pdf"))
    pdf.pdf_output_edit.setText(str(pdf_out))
    pdf.pdf_ranges_edit.setText("1-2,3")
    pdf.run_operation()
    _pump(app, lambda: pdf.pdf_result_table.rowCount() > 0)
    win._select_page("pdf")
    app.processEvents()
    _resize_tall(win, app, "pdf-page", True)
    _scroll_to(win, app, pdf.pdf_result_table, margin=300)
    _save(_grab_page(win.pages.currentWidget()), out_dir, "pdf-page", lang)
    _resize_tall(win, app, "pdf-page", False)

    # -- the plain pages (the shots the purpose sections keep for the
    # operations that need no run first)
    for key, name in PAGE_SHOTS:
        if name in ("anonymize-tab", "manifest-page", "mask-page"):
            continue  # this run's page shots are already taken
        win._select_page(key)
        app.processEvents()
        page = win.pages.currentWidget()
        pix = page.grab()
        _save(pix, out_dir, name, lang)

    # 2.10.0: the write-notes page with the preview beside it - the
    # pane renders the sample's own links (the shot comes after the
    # plain editor-page shot, which keeps the preview off)
    win._select_page("editor")
    app.processEvents()
    editor_page._act_preview_side.trigger()
    _pump(app, lambda: editor_page.preview_pane._links)
    pix = win.pages.currentWidget().grab()
    _save(pix, out_dir, "editor-preview", lang)
    editor_page._act_preview_off.trigger()
    editor_page.open_note_relpath("企画メモ.md")
    ok = _pump(app, lambda: editor_page.tabs.count() == 2)
    if not ok:
        raise SystemExit("the property note never opened (%s)" % lang)
    editor_page._toggle_props_pane(True)
    ok = _pump(app, lambda: editor_page.props_pane.rows_layout.count() > 0)
    if not ok:
        raise SystemExit("the property rows never arrived (%s)" % lang)
    _resize_tall(win, app, "editor-properties", True)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "editor-properties", lang)
    _resize_tall(win, app, "editor-properties", False)
    editor_page._toggle_props_pane(False)
    editor_page._on_close_tab(1)
    _pump(app, lambda: editor_page.tabs.count() == 1)

    # -- 2.40.0: the explore screen's properties tab - the key list
    # and the selected key's values, then the bulk plan over the
    # fictional status values
    explore = win.explore_page
    explore._set_vault(WORKDIR / "notes")
    ok = _pump(app, lambda: explore._inventory is not None)
    if not ok:
        raise SystemExit("the inventory never arrived (%s)" % lang)
    ok = _pump(app, lambda: explore.explore_keys_table.rowCount() > 0)
    if not ok:
        raise SystemExit("the key list never arrived (%s)" % lang)
    win._select_page("explore_notes")
    app.processEvents()
    explore.explore_tabs.setCurrentIndex(1)
    app.processEvents()
    for r in range(explore.explore_keys_table.rowCount()):
        item = explore.explore_keys_table.item(r, 0)
        if item is not None and item.text() == "status":
            explore.explore_keys_table.selectRow(r)
            break
    ok = _pump(app, lambda: explore.explore_values_table.rowCount() > 0)
    if not ok:
        raise SystemExit("the values never arrived (%s)" % lang)
    _resize_tall(win, app, "explore-properties-page", True)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "explore-properties-page", lang)

    # the bulk plan (the apply never runs here - the plan only)
    explore.explore_bulk_action_combo.setCurrentIndex(1)
    explore.explore_bulk_value_edit.setText("draft")
    explore.explore_bulk_new_value_edit.setText("review")
    explore._run_plan()
    ok = _pump(app, lambda: explore.explore_plan_table.rowCount() > 0)
    if not ok:
        raise SystemExit("the plan never arrived (%s)" % lang)
    _resize_tall(win, app, "props-plan", True)
    _scroll_bottom(win.pages.currentWidget(), app)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "props-plan", lang)
    _resize_tall(win, app, "props-plan", False)

    # -- 2.43.0: the saved searches' tab - the four fictional searches
    # in the definition file's own order, the first one picked with its
    # own notes under the listing
    ok = _pump(app, lambda: explore._search_listing is not None)
    if not ok:
        raise SystemExit("the search listing never arrived (%s)" % lang)
    ok = _pump(app, lambda: explore.explore_searches_table.rowCount() == 4)
    if not ok:
        raise SystemExit("the search rows never arrived (%s)" % lang)
    explore.explore_tabs.setCurrentIndex(3)
    app.processEvents()
    _scroll_to(win, app, explore.explore_searches_table, margin=8)
    app.processEvents()
    explore.explore_searches_table.selectRow(0)
    ok = _pump(app, lambda: explore.explore_search_results_list.count() > 0)
    if not ok:
        raise SystemExit("the search notes never arrived (%s)" % lang)
    _resize_tall(win, app, "explore-searches-page", True)
    _scroll_to(win, app, explore.explore_searches_table, margin=8)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "explore-searches-page", lang)
    _resize_tall(win, app, "explore-searches-page", False)

    # -- 2.44.0: the note tables' tab - the three fictional tables in
    # the definition file's own order, the first one picked with its
    # own table under the listing (the listing re-runs here: the
    # chain's queued start may have landed while another lane ran)
    explore._run_tables()
    ok = _pump(app, lambda: explore.explore_tables_table.rowCount() == 3)
    if not ok:
        raise SystemExit("the table rows never arrived (%s)" % lang)
    explore.explore_tabs.setCurrentIndex(4)
    app.processEvents()
    _scroll_to(win, app, explore.explore_tables_table, margin=8)
    app.processEvents()
    explore.explore_tables_table.selectRow(0)
    ok = _pump(app, lambda: explore.explore_table_result.rowCount() > 0)
    if not ok:
        raise SystemExit("the table never arrived (%s)" % lang)
    _resize_tall(win, app, "explore-tables-page", True)
    _scroll_to(win, app, explore.explore_tables_table, margin=8)
    _pump(app, lambda: True, limit=10)
    _save(_grab_page(win.pages.currentWidget()), out_dir,
          "explore-tables-page", lang)
    _resize_tall(win, app, "explore-tables-page", False)
    explore.shutdown_thread()

    # -- the help page with one question answered
    win._select_page("help")
    app.processEvents()
    question = ("個人情報を隠したい" if lang == "ja"
                else "hide personal information")
    win.help_page.help_search_edit.setText(question)
    win.help_page.run_search()
    _pump(app, lambda: win.help_page.help_answers_area.isVisible()
          and bool(win.help_page.help_answer_cards))
    _resize_tall(win, app, "help-page", True)
    app.processEvents()
    pix = win.pages.currentWidget().grab()
    _save(pix, out_dir, "help-page", lang)
    _resize_tall(win, app, "help-page", False)

    for page in (win.editor_page, win.notes_page, win.mask_page):
        page.shutdown_thread()
    win.close()

def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(REPO / "docs" / "screenshots"))
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    build_workdir()

    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    for lang in ("ja", "en"):
        print("== %s ==" % lang)
        shoot(lang, out_dir, app)
        _shoot_diagram(lang, out_dir, app)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
