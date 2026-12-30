"""The 2.52.0 byte-consistency probe: the answers the published
wheel's own tree gives, as one JSON line.

Run with the tree to probe on sys.path[0] (the caller passes it), so
the same probe answers both the 2.52.0 wheel and the 2.53.0 tree -
the comparison walks the JSON, not two copies of the modules in one
process.
"""
import json
import sys

sys.path.insert(0, sys.argv[1])

import sieve_tray  # noqa: E402
import sieve_tray_icons as icons  # noqa: E402
import sieve_tray_i18n as i18n  # noqa: E402
import sieve_tray_storage as storage  # noqa: E402

# the gui module import needs Qt only, never a window; the offscreen
# platform is the caller's environment
import sieve_tray_gui as gui  # noqa: E402

out = {
    "version": sieve_tray.__version__,
    "pages": [
        {"key": d["key"], "icon": d.get("icon"),
         "name_key": d.get("name_key"), "tip_key": d.get("tip_key"),
         "folder_input": d.get("folder_input"),
         "file_exts": sorted(d.get("file_exts") or []) or None}
        for d in gui.PAGE_DEFS if d.get("kind") == "page"],
    "heads": [d["key"] for d in gui.PAGE_DEFS if d.get("kind") == "head"],
    "counted": sorted(gui._COUNTED_PAGES),
    "icons": list(icons.icon_names()),
    "defaults": {key: storage.DEFAULT_SETTINGS[key] for key in
                 ("export_dir", "history_retention", "language",
                  "audit_modifier_vocab_path")},
    "defaults_order": list(storage.DEFAULT_SETTINGS),
    "words": {},
}
NAME_KEYS = []
for d in gui.PAGE_DEFS:
    if d.get("name_key"):
        NAME_KEYS.append(d["name_key"])
    if d.get("tip_key"):
        NAME_KEYS.append(d["tip_key"])
PINNED_WORDS = [
    "window_title", "run_scan", "doc_tab", "doc_header_file",
    "history_tab", "settings_title", "settings_export_dir",
    "filter_by_filename", "start_card_before_ai", "ok_button",
    "cancel_button", "probe_desc", "memory_tab", "grp_memory_tab",
]
for key in NAME_KEYS + PINNED_WORDS:
    if key in i18n.STRINGS["en"] or key in i18n.STRINGS["ja"]:
        out["words"][key] = {
            "en": i18n.tr("en", key, n=0) if "({n})" in
            (i18n.STRINGS["en"].get(key) or "") else i18n.tr("en", key),
            "ja": i18n.tr("ja", key, n=0) if "({n})" in
            (i18n.STRINGS["ja"].get(key) or "") else i18n.tr("ja", key),
        }
print(json.dumps(out, ensure_ascii=False))
