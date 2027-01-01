"""The pre-release vocabulary check (2.54.0): the built wheel against
the latest public engines.

The 2.53.0 wheel shipped with the engine's then-new words unnamed (the
notes 0.46.0 XY chart's four error words and the recall 0.5.0 words
joined PyPI after the release was built, and the in-suite completeness
test had only the engines the build machine resolved).  This script is
the release's own gate: it builds this tree's wheel, creates one empty
virtual environment, installs the latest public sieve-notes and
sieve-recall from PyPI into it (the engines a user meets first), installs
the built wheel beside them, and walks every vocabulary the page names
- the error words, the review states, the categories, the drift states,
the checkpoint statuses, the doctor kinds, and every notes family the
diagram table covers (the XY chart's XYCHART_* included) - failing on a
missing name, an empty name, or a name that is the word itself.

Run: python scripts/release_vocab_check.py [path-to-a-built-wheel]

A network that does not answer skips the check with a clear line and
exit 0 (the in-suite completeness test still runs against whatever
engines the environment carries); a vocabulary hole exits 1.
"""

import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

PROBE = r"""
import sieve_notes as sn
import sieve_recall as sr
import sieve_tray_i18n as i18n

failures = []
checked = 0


def walk(keys, words):
    global checked
    assert len(keys) == len(set(words)), (keys, words)
    for key, word in zip(keys, words):
        for lang in ("ja", "en"):
            global checked
            checked += 1
            name = i18n.tr(lang, key)
            if not name or name == key or name == word:
                failures.append((lang, key, name))


walk([f"memory_error_{w}" for w in sr.ERROR_WORDS], sr.ERROR_WORDS)
walk([f"memory_review_{w}" for w in sr.REVIEW_STATES], sr.REVIEW_STATES)
walk([f"memory_category_{w}" for w in sr.DECISION_CATEGORIES],
     sr.DECISION_CATEGORIES)
walk([f"memory_drift_{w}" for w in sr.DRIFT_STATES], sr.DRIFT_STATES)
walk([f"memory_status_{w}" for w in sr.CHECKPOINT_STATUSES],
     sr.CHECKPOINT_STATUSES)
walk([f"memory_doctor_{w}" for w in sr.DOCTOR_KINDS], sr.DOCTOR_KINDS)

# the notes families ride the lanes' own prefixes - the same
# classification the in-suite vocabulary watch carries (a family
# outside the table fails until the release classifies it)
LANE_PREFIXES = {
    "MERMAID": "diagram", "GANTT": "diagram", "ER": "diagram",
    "CHART": "diagram", "SEQUENCE": "diagram", "MINDMAP": "diagram",
    "TIMELINE": "diagram", "CANVAS": "diagram", "CLASS": "diagram",
    "JOURNEY": "diagram", "QUADRANT": "diagram", "GIT": "diagram",
    "GRAPH": "notes_graph", "PACK": "pack", "RENAME": "rename",
    "SEARCH": "search", "VIEW": "view", "EXPORT_HTML": "export",
    "EXPORT_SITE": "export_site", "EXPORT_EPUB": "export_epub",
    "EXPORT_SLIDES": "slides", "CALENDAR": "calendar",
    "KANBAN": "diagram", "SANKEY": "diagram", "XYCHART": "diagram",
    "PACKET": "diagram", "BLOCK": "diagram", "RADAR": "diagram",
}
# 2.58.0: the treemap family joined in the published 2.57.0's own
# table; the ishikawa and the tree view families join here, so the
# walk classifies them wherever the table above carries them
LANE_PREFIXES.setdefault("TREEMAP", "diagram")
LANE_PREFIXES.setdefault("ISHIKAWA", "diagram")
LANE_PREFIXES.setdefault("TREEVIEW", "diagram")
unclassified = []
for name in sorted(dir(sn)):
    for suffix, kind in (("_ERROR_WORDS", "error"),
                         ("_NOTICE_WORDS", "notice")):
        if not name.endswith(suffix):
            continue
        family = name[:name.rindex(suffix)]
        prefix = LANE_PREFIXES.get(family)
        words = getattr(sn, name)
        if prefix is None:
            unclassified.append((family, kind, len(words)))
            continue
        walk(["%s_%s_%s" % (prefix, kind, w) for w in words], words)

import sieve_notes
print("engines: sieve-notes %s / sieve-recall %s" % (
    sieve_notes.__version__, sr.__version__))
print("names checked: %d" % checked)
if unclassified:
    for family, kind, n in unclassified:
        print("UNCLASSIFIED family %s (%s words: %d) - classify it in "
              "the lanes' prefix table" % (family, kind, n))
    raise SystemExit(1)
if failures:
    for lang, key, name in failures:
        print("MISSING %s %s -> %r" % (lang, key, name))
    raise SystemExit(1)
print("ok: every word the engines carry carries its name")
"""


def _network_available():
    probe = Path(tempfile.mkdtemp(prefix="vocab_net_"))
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "download", "--no-deps", "--quiet",
         "--dest", str(probe), "sieve-recall"],
        capture_output=True, encoding="utf-8", errors="replace")
    return proc.returncode == 0


def main(argv):
    wheel_arg = argv[1] if len(argv) > 1 else None
    if not _network_available():
        print("skipped: the network is unavailable - the in-suite "
              "completeness test still ran")
        return 0
    work = Path(tempfile.mkdtemp(prefix="vocab_check_"))
    if wheel_arg:
        wheel = Path(wheel_arg).expanduser().resolve()
        if not wheel.exists():
            print("the given wheel does not exist: %s" % wheel)
            return 2
    else:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps",
             "--no-build-isolation", "-w", str(work), str(REPO_ROOT)],
            capture_output=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            print("wheel build unavailable")
            return 2
        wheels = sorted(work.glob("sieve_tray-*.whl"))
        if not wheels:
            print("wheel not produced")
            return 2
        wheel = wheels[0]
    print("wheel: %s" % wheel.name)

    env_dir = work / "venv"
    venv.create(str(env_dir), with_pip=True)
    py = env_dir / "bin" / "python"
    if not py.exists():
        py = env_dir / "Scripts" / "python.exe"

    def pip(*args):
        proc = subprocess.run(
            [str(py), "-m", "pip", "install", "--quiet", *args],
            capture_output=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            sys.stderr.write(proc.stdout[-800:] + proc.stderr[-800:])
        return proc.returncode

    # the latest public engines first (the user's first meet), then
    # the built wheel beside them
    if pip("--upgrade", "sieve-notes", "sieve-recall") != 0:
        print("the public engines did not install")
        return 2
    if pip("--no-deps", "--no-index", str(wheel)) != 0:
        print("the built wheel did not install")
        return 2

    # the isolated probe speaks UTF-8 through the command line: the
    # -I child ignores every PYTHON* variable, so the mode rides -X
    proc = subprocess.run(
        [str(py), "-I", "-X", "utf8", "-c", PROBE],
        capture_output=True, encoding="utf-8", errors="replace")
    sys.stdout.write(proc.stdout)
    if proc.returncode != 0:
        sys.stdout.write(proc.stderr[-2000:])
        return 1
    # the wheel's own metadata carries the floors this release pins
    with zipfile.ZipFile(wheel) as z:
        meta_name = [n for n in z.namelist()
                     if n.endswith(".dist-info/METADATA")][0]
        meta = z.read(meta_name).decode("utf-8")
    for line in meta.split("\n"):
        if line.startswith("Requires-Dist: sieve-notes") or \
                line.startswith("Requires-Dist: sieve-recall"):
            print("pinned:", line.split(": ", 1)[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
