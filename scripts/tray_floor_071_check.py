"""The editor-page floor check: the installed sieve-notes wheel must
carry the released 0.7.1 module and every API the editor page pins.

Run: work/venv-tray6/bin/python scripts/tray_floor_071_check.py
(the fresh-venv equivalent of the pyproject note)

Prints one line per pin and exits 0 only when every pin matches.
"""

import sys

import sieve_notes

EXPECTED_VERSION = "0.7.1"

FUNCTIONS = (
    "open_note", "save_note", "save_note_as", "create_note",
    "write_recovery", "list_recovery", "discard_recovery",
    "should_write_recovery", "build_vault_index",
    "text_metrics", "estimate_tokens", "block_tree",
)

VAULT_INDEX_METHODS = (
    "note_paths", "attachment_paths", "backlinks",
    "resolve_note", "update_note", "rebuild",
)

VOCABULARIES = (
    "NOTE_MODES", "NEWLINE_KINDS", "READ_ONLY_REASONS", "SAVE_RESULTS",
    "WRITE_FAILED_REASONS", "CREATE_RESULTS", "NAME_ERRORS",
    "RECOVERY_REJECTS", "LINK_STATES",
)

CHECKS = (
    ("text_metrics hello world",
     lambda: sieve_notes.text_metrics("hello world")
     == {"chars": 11, "lines": 1, "bytes": 11, "tokens": 3}),
    ("text_metrics empty",
     lambda: sieve_notes.text_metrics("") ==
     {"chars": 0, "lines": 0, "bytes": 0, "tokens": 0}),
    ("estimate_tokens hi",
     lambda: sieve_notes.estimate_tokens("hello world") == 3),
    ("recovery 20 changes",
     lambda: sieve_notes.should_write_recovery(
         20, 4, change_limit=20, idle_limit=5) is True),
    ("recovery 19 changes and 4s",
     lambda: sieve_notes.should_write_recovery(
         19, 4, change_limit=20, idle_limit=5) is False),
    ("recovery idle alone",
     lambda: sieve_notes.should_write_recovery(
         0, 10, change_limit=20, idle_limit=5) is False),
)


def main():
    failures = []

    def check(label, ok):
        print(f"[{'ok' if ok else 'MISMATCH'}] {label}")
        if not ok:
            failures.append(label)

    check(f"module version is {EXPECTED_VERSION}",
          sieve_notes.__version__ == EXPECTED_VERSION)
    for name in FUNCTIONS:
        check(f"function {name}", hasattr(sieve_notes, name))
    for name in VAULT_INDEX_METHODS:
        check(f"VaultIndex.{name}",
              hasattr(sieve_notes.VaultIndex, name))
    for name in VOCABULARIES:
        check(f"vocabulary {name}", hasattr(sieve_notes, name))
    for label, fn in CHECKS:
        check(label, fn())

    if failures:
        print(f"\n{len(failures)} pins did not match")
        return 1
    print("\nall pins match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
