"""Screenshot integrity: README references must match docs/screenshots.

Guards the docs/screenshots directory against stale references: the set
of png references in README.md and README.ja.md must equal the expected
twenty-two-screenshot set (the 2.2.0 screens re-shot offscreen, the
three Canon pages, the 2.9.0 screens - write notes / browse notes /
masking - one set per README language, and the 2.10.0 preview pair;
2.9.0 re-shoots the whole set from tools/make_screenshots.py, and
2.10.0 adds the write-notes page with the preview beside it), and the
files present under
docs/screenshots must contain no unreferenced (stale) images.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS = "docs/screenshots/"

EXPECTED = {SHOTS + f"{key}-{lang}.png"
            for key in ("main-window", "anonymize-tab", "manifest-page",
                        "draw-page",
                        # Canon 2.3 (§3.8-3): the three new pages join
                        "clean-page", "normalize-page",
                        "table-diff-page",
                        # 2.9.0: write notes / browse notes / masking
                        "editor-page", "notes-page", "mask-page",
                        # 2.10.0: the write-notes page with the preview
                        "editor-preview")
            for lang in ("ja", "en")}


class TestReadmeScreenshots:
    def test_references_match_expected_set(self):
        refs = set()
        for name in ("README.md", "README.ja.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            found = set(re.findall(re.escape(SHOTS) + r"[A-Za-z0-9._-]+\.png", text))
            assert found, name
            refs |= found
        assert refs == EXPECTED, sorted(refs)
        for rel in sorted(refs):
            assert (ROOT / rel).is_file(), rel

    def test_no_unreferenced_screenshots(self):
        present = {SHOTS + p.name for p in (ROOT / SHOTS).glob("*.png")}
        assert present == EXPECTED, sorted(present ^ EXPECTED)
