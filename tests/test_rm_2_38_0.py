"""The README's structure holds together (2.38.0).

The README walks the app by purpose, in English and in Japanese: the
two files carry the same section order, every image and every docs
page they name exists, the version literal stays at the title alone
and matches the package's own version, and every page and button name
the prose quotes is the screen's own word (the i18n table's), so the
README cannot drift from what the app really shows.
"""
import re
from pathlib import Path

import sieve_tray
from sieve_tray_i18n import STRINGS

ROOT = Path(__file__).resolve().parent.parent

GITHUB = "https://github.com/neguseatama/sieve-tray/blob/main/"
RAW = "https://raw.githubusercontent.com/neguseatama/sieve-tray/main/"

# the page and button names the READMEs quote, per language, with the
# i18n key each one must match (the ({n}) page-title suffixes drop)
README_NAMES = {
    "en": {
        "Export for Sharing": "gate_tab",
        "Verify export record": "gate_verify_button",
        "Check Documents": "doc_tab",
        "Compare Submissions": "cohort_tab",
        "Compare Texts": "text_tab",
        "Compare Code": "code_tab",
        "Detect Universal Statements": "audit_tab",
        "Masking": "mask_tab",
        "Clean Metadata": "clean_tab",
        "Anonymize Tables": "crowd_tab",
        "Compare Tables": "table_diff_tab",
        "Rename": "rename_tab",
        "Normalize": "normalize_tab",
        "Tidy PDF": "pdf_tab",
        "Page Images & OCR": "ocr_tab",
        "Manifest & Check Code": "manifest_tab",
        "Draw": "draw_tab",
        "Measure response distribution": "probe_tab",
        "Export site": "export_site_tab",
        "Slides": "slides_tab",
        "Attachments": "attachments_tab",
        "Make materials": "pack_tab",
        "Check replies": "reply_check_tab",
        "Check in browser": "editor_html_browser_button",
        "Scratch Run": "scratch_tab",
        "Write notes": "editor_tab",
        "Browse notes": "notes_tab",
        "Help": "help_tab",
        "Open this chapter": "help_open_chapter",
        "History": "history_tab",
        "Masking History": "sanitize_history_tab",
        "Manual": "manual_tab",
    },
    "ja": {
        "共有前の書き出し": "gate_tab",
        "書き出し記録を検証": "gate_verify_button",
        "文書の確認": "doc_tab",
        "提出物の比較": "cohort_tab",
        "文章の比較": "text_tab",
        "コードの比較": "code_tab",
        "全称表現の検出": "audit_tab",
        "マスキング": "mask_tab",
        "メタデータの除去": "clean_tab",
        "表の匿名化": "crowd_tab",
        "表の比較": "table_diff_tab",
        "名前の整理": "rename_tab",
        "テキストと JSON / CSV の整理": "normalize_tab",
        "PDF を整える": "pdf_tab",
        "ページ画像と OCR": "ocr_tab",
        "ファイル一覧と照合コード": "manifest_tab",
        "抽選・班分け": "draw_tab",
        "応答分布を測る": "probe_tab",
        "書き出し": "export_site_tab",
        "スライド": "slides_tab",
        "添付": "attachments_tab",
        "材料をつくる": "pack_tab",
        "返答の裏取り": "reply_check_tab",
        "ブラウザで確認": "editor_html_browser_button",
        "試し実行": "scratch_tab",
        "ノートを書く": "editor_tab",
        "ノートを見る": "notes_tab",
        "ヘルプ": "help_tab",
        "この章を開く": "help_open_chapter",
        "履歴": "history_tab",
        "マスキング履歴": "sanitize_history_tab",
        "マニュアル": "manual_tab",
    },
}


def _read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def _i18n(key, lang):
    value = STRINGS[lang][key]
    # the page titles carry a live count suffix in the app itself
    return re.sub(r" \(\{n\}\)$", "", value)


class TestHeadingParity:
    # the emoji ranges the section headings ride (the title and the
    # two option sub-headings carry none, and only ## headings do)
    _EMOJI = r"^([\U0001F000-\U0001FAFF\u2600-\u27BF][\uFE0F]?) "

    def test_en_ja_carry_the_same_section_order(self):
        en = re.findall(r"^#{1,3} (.+)$", _read("README.md"), re.M)
        ja = re.findall(r"^#{1,3} (.+)$", _read("README.ja.md"), re.M)
        assert len(en) == len(ja), (len(en), len(ja))
        # the emoji rides the heading, so the two languages agree on
        # which section is which
        emoji = lambda lines: [
            (m.group(1) if (m := re.match(self._EMOJI, ln)) else "")
            for ln in lines]
        assert emoji(en) == emoji(ja)

    def test_purpose_sections_are_the_first_five(self):
        en = re.findall(r"^## (.+)$", _read("README.md"), re.M)
        ja = re.findall(r"^## (.+)$", _read("README.ja.md"), re.M)
        assert en[:5] == [
            "✍️ Write and view notes",
            "🚪 Check and mask before you hand things over",
            "🔗 Anonymize tables and check them against each other",
            "🧹 Tidy files",
            "🔎 Find the screen you want",
        ], en[:5]
        assert ja[:5] == [
            "✍️ ノートを書く・見る",
            "🚪 渡す前に確かめて隠す",
            "🔗 表を匿名化して突き合わせる",
            "🧹 ファイルを整える",
            "🔎 画面を探す",
        ], ja[:5]


class TestLinksAndImages:
    def test_every_image_and_docs_target_exists(self):
        for name in ("README.md", "README.ja.md"):
            text = _read(name)
            for url in re.findall(r"https?://\S+?\.png", text):
                rel = url.split("main/", 1)[-1]
                assert (ROOT / rel).is_file(), (name, url)
            for url in re.findall(GITHUB + r"(\S+?\.md)", text):
                assert (ROOT / url).is_file(), (name, url)

    def test_no_broken_relative_links(self):
        for name in ("README.md", "README.ja.md"):
            text = _read(name)
            for target in re.findall(r"\]\((\S+?)\)", text):
                if target.startswith("http"):
                    continue
                assert "#" not in target, (name, target)
                assert (ROOT / target).is_file(), (name, target)


class TestVersion:
    def test_title_is_the_only_version_literal(self):
        version = sieve_tray.__version__
        for name in ("README.md", "README.ja.md"):
            text = _read(name)
            title = re.search(r"^# Sieve Tray v(\S+)\s*$", text, re.M)
            assert title is not None, name
            assert title.group(1) == version, name
            # the title is the only place the release version appears
            assert text.count(version) == 1, (
                f"{name}: the version appears {text.count(version)}x")
            assert "releases/latest" in text, name


class TestScreenNames:
    def test_readme_names_match_the_i18n_table(self):
        for lang, names in README_NAMES.items():
            text = _read("README.md" if lang == "en" else "README.ja.md")
            # the prose wraps: a Latin name joins with the wrapped
            # space, a Japanese name joins with nothing while the
            # spaces inside the line stay (they carry the Latin words)
            flat = (re.sub(r"\s+", " ", text) if lang == "en"
                    else re.sub(r"\n[ \t]*", "", text))
            for shown, key in names.items():
                assert _i18n(key, lang) == shown, (lang, key, shown)
                assert shown in flat, (lang, shown)

    def test_no_stale_version_notes_in_the_intro(self):
        # the first screen carries the release version once and no
        # per-feature history notes
        for name in ("README.md", "README.ja.md"):
            intro = _read(name).split("\n## ", 1)[0]
            assert "new in" not in intro.lower(), name
            assert "新登場" not in intro, name


class TestCaptureSamples:
    """The bundled office pack: the capture's fixed data (the pack
    regenerates byte-identical, and the pages' observations read it)."""

    def test_office_pack_rebuilds_byte_identical(self, tmp_path):
        import subprocess
        import sys
        gen = ROOT / "samples" / "office" / "generate.py"
        outs = []
        for name in ("a", "b"):
            out = tmp_path / name
            proc = subprocess.run(
                [sys.executable, str(gen), str(out)],
                capture_output=True, text=True)
            assert proc.returncode == 0, proc.stderr
            outs.append(out)
        names = ("survey.xlsx", "talk.pptx", "minutes.docx", "rules.txt",
                 "key.txt", "published.csv", "external.csv", "handout.pdf")
        for name in names:
            first = (outs[0] / name).read_bytes()
            assert first == (outs[1] / name).read_bytes(), name

    def test_office_pack_answers_the_office_observation(self):
        from sieve_lens import SieveLensEngine
        engine = SieveLensEngine()
        office = engine.observe(
            ROOT / "samples" / "office" / "survey.xlsx").evidence["office"]
        kinds = {row.split(": ")[1] for row in office}
        assert "xlsx_hidden_sheet" in kinds
        assert "xlsx_comment" in kinds
        assert "xlsx_property" in kinds


class TestGateRun:
    """The gate page's run button (the capture drives the same path)."""

    def test_gate_page_run_answers_the_log(self, tmp_path):
        import shutil
        from sieve_tray_gui import MainWindow
        from sieve_tray_storage import Storage
        shutil.copytree(ROOT / "samples" / "gate", tmp_path / "in")
        win = MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="en")
        try:
            gate = win.gate_page
            gate.gate_input_edit.setText(str(tmp_path / "in"))
            gate.gate_output_edit.setText(str(tmp_path / "out"))
            gate.run_gate()
            log = gate.gate_log.toPlainText()
            assert "Gate finished." in log, log[-400:]
            assert "handoff/gate-receipt.json" in log, log[-400:]
            gate.verify_receipt()
            assert "Verification:" in gate.gate_log.toPlainText()
        finally:
            win.close()
