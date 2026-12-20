"""The 2.37.0 bundling lane: the wheel carries the new displays and an
installed wheel answers the three new pure lanes headlessly.

The wheel build rides the same helper the earlier releases use; the
installed wheel's script runs the office rows, the docx receipt rows
and the external-table matching against the bundled engines, reads the
distribution self-check (the vocabulary lane included) and answers the
console script's --self-check.  The environment carries no Sieve Lens
in this lane - the office kinds' vocabulary ride the environment's
engine, and the self-check's vocabulary lane leaves an absent engine
silent while a stale one is named.
"""

import json
import os
import subprocess
import sys
import venv
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def wh_wheel_path(tmp_path_factory):
    dist = tmp_path_factory.mktemp("wh-dist")
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(tmp_path_factory.mktemp(
            "wh-cwd")))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    return wheels[0]


def test_wh_t01_wheel_carries_the_new_manual_sections(wh_wheel_path):
    with zipfile.ZipFile(wh_wheel_path) as z:
        names = z.namelist()
    for chapter, section in (("manual/ja/mask.md", "Word 文書のマスキング"),
                             ("manual/en/mask.md", "Word document masking"),
                             ("manual/ja/crowd.md", "外部の表との突き合わせ"),
                             ("manual/en/crowd.md",
                              "Matching against an external table"),
                             ("manual/ja/doc.md", "Office 文書の観測"),
                             ("manual/en/doc.md",
                              "Office document observation")):
        with zipfile.ZipFile(wh_wheel_path) as z:
            body = z.read(chapter).decode("utf-8")
        assert ("## " + section) in body, (chapter, section)


_WH_WHEEL_SCRIPT = """\
import json
import sys
import tempfile
from pathlib import Path

import sieve_tray as tray

sys.stdout.reconfigure(encoding="utf-8")

rows = tray.office_rows([
    "paragraph 3: docx_comment: comment #1",
    "core.xml / dc:creator: docx_property",
    "core.xml / cp:lastModifiedBy: docx_property",
])
receipt = tray.docx_receipt_rows({
    "total_redactions": 3,
    "byte_integrity_verified": True,
    "pattern_appearance_in_output": "none",
    "docx": {"processed_parts": {"body": 1, "footnotes": 1, "endnotes": 0,
                                 "header": 0, "footer": 0, "comments": 0},
             "removed_comments": 1, "removed_revisions": 0,
             "emptied_properties": 2, "unprocessed_parts": 2},
})
d = Path(tempfile.mkdtemp())
(d / "public.csv").write_text(
    "age,zip,sex\\n21,151,F\\n21,151,F\\n30-34,160,M\\n",
    encoding="utf-8")
(d / "external.csv").write_text("age,zip,sex\\n21,151,F\\n",
                                encoding="utf-8")
(d / "config.json").write_text(json.dumps({
    "k": 2,
    "columns": {"age": {"role": "qi", "type": "exact"},
                "zip": {"role": "qi", "type": "exact"},
                "sex": {"role": "qi", "type": "exact"}},
}), encoding="utf-8")
link = tray.crowd_link_findings(d / "public.csv", d / "external.csv",
                                ["age", "zip", "sex"],
                                (d / "config.json").read_text("utf-8"))
missing = tray.distribution_self_check()
print("JSON" + json.dumps({
    "office_kinds": [r["kind"] for r in rows],
    "office_count": [r["count"] for r in rows],
    "removed_comments": receipt["removed_comments"],
    "emptied_properties": receipt["emptied_properties"],
    "unprocessed_parts": receipt["unprocessed_parts"],
    "link_ok": "findings" in link,
    "link_zero": link.get("findings", {}).get("matches", {}).get("zero"),
    "missing": missing,
}, ensure_ascii=False))
"""


def test_wh_t02_installed_wheel_answers_the_new_lanes(wh_wheel_path,
                                                      tmp_path):
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wh_wheel_path)],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the bundled Redact and Crowd ride the wheel; the office vocabulary
    # rides Sieve Lens, installed here from the published wheel (the
    # same fresh-venv practice the dependency floors are measured with)
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-cache-dir",
         "sieve-lens==0.26.0"],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", _WH_WHEEL_SCRIPT],
        capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"), cwd=str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["office_kinds"] == ["docx_comment", "docx_property"]
    assert out["office_count"] == [1, 2]
    assert out["removed_comments"] == 1
    assert out["emptied_properties"] == 2
    assert out["unprocessed_parts"] == 2
    assert out["link_ok"] is True
    assert out["link_zero"] == 1
    assert out["missing"] == []
    # the installed console script answers the same check
    if sys.platform.startswith("win"):
        return  # the console-script lane rides the Windows CI runs
    exe = venv_dir / "bin" / "sieve-tray"
    proc = subprocess.run(
        [str(exe), "--self-check"], capture_output=True, encoding="utf-8",
        env=dict(os.environ, PYTHONPATH="", PYTHONIOENCODING="utf-8",
                 PYTHONUTF8="1"))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "self-check ok" in proc.stdout
