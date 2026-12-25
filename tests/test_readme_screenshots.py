"""Screenshot integrity: README references must match docs/screenshots.

Guards the docs/screenshots directory against stale references: the set
of png references in README.md, README.ja.md and the docs/ pages must
equal the expected set (the historical pages re-shot offscreen from the
bundled samples, the write-notes preview pair, the result screens the
purpose sections carry, the 2.39.0 comparison page and the 2.40.0
property screens - one set per README language; the whole set comes
from tools/make_screenshots.py), and the files present under
docs/screenshots must contain no unreferenced (stale) images.  Every
image stays a PNG under the size cap, so the README keeps loading fast.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOTS = "docs/screenshots/"

EXPECTED = {SHOTS + f"{key}-{lang}.png"
            for key in ("main-window",
                        "anonymize-tab", "manifest-page",
                        "draw-page",
                        "clean-page", "normalize-page",
                        "table-diff-page",
                        "editor-page", "notes-page", "mask-page",
                        "editor-preview",
                        # the purpose sections' result screens
                        "gate-result", "office-detail", "docx-mask",
                        "crowd-link", "rename-plan", "pdf-page",
                        "help-page",
                        # 2.39.0: the version comparison of the two
                        # fictional versions
                        "compare-versions-page",
                        # 2.40.0: the property screens (the plan rides
                        # the docs page too)
                        "editor-properties", "explore-properties-page",
                        "props-plan",
                        # 2.41.0: the diagram preview over the fictional
                        # diagram note
                        "editor-diagram",
                        # 2.43.0: the saved searches' tab over the
                        # four fictional searches
                        "explore-searches-page",
                        # 2.44.0: the note tables' tab over the three
                        # fictional tables
                        "explore-tables-page")
            for lang in ("ja", "en")}

# one image may weigh at most this much (a README page stays light)
MAX_BYTES = 300 * 1024


class TestReadmeScreenshots:
    def test_references_match_expected_set(self):
        refs = set()
        names = [(ROOT / "README.md"), (ROOT / "README.ja.md")]
        names += sorted((ROOT / "docs").glob("*.md"))
        for path in names:
            text = path.read_text(encoding="utf-8")
            found = set(re.findall(re.escape(SHOTS) + r"[A-Za-z0-9._-]+\.png",
                                   text))
            refs |= found
        assert refs == EXPECTED, sorted(refs ^ EXPECTED)
        for rel in sorted(refs):
            assert (ROOT / rel).is_file(), rel

    def test_no_unreferenced_screenshots(self):
        present = {SHOTS + p.name for p in (ROOT / SHOTS).glob("*.png")}
        assert present == EXPECTED, sorted(present ^ EXPECTED)

    def test_every_image_is_a_png_under_the_cap(self):
        for rel in sorted(EXPECTED):
            data = (ROOT / rel).read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n", rel
            assert len(data) <= MAX_BYTES, (rel, len(data))
