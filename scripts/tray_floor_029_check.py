"""The diagrams-and-math floor check: the installed sieve-notes wheel
must carry the released 0.29.0 module and every API the preview and the
export read.

Run: <venv with the PyPI wheel>/bin/python scripts/tray_floor_029_check.py
(the fresh-venv equivalent of the pyproject note)

Prints one line per pin and exits 0 only when every pin matches.
"""

import sys

import sieve_notes

EXPECTED_VERSION = "0.29.0"

FUNCTIONS = (
    "find_mermaid_blocks", "render_mermaid", "latex_to_mathml",
    "latex_to_unicode", "diagnose_vault", "export_html", "export_vault",
    "export_epub", "export_slides", "block_tree",
)

VOCABULARIES = (
    "MERMAID_ERROR_WORDS", "MERMAID_NOTICE_WORDS", "MERMAID_WORDS",
    "MERMAID_LANGS", "DIAGNOSE_CHECKS", "FINDING_KINDS",
    "MERMAID_FINDING_KINDS", "MATH_FINDING_KINDS", "EXPORT_THEMES",
)


def _check(name, condition):
    print("%s %s" % ("ok  " if condition else "MISS", name))
    return bool(condition)


def main():
    ok = True
    ok &= _check("sieve_notes == %s" % EXPECTED_VERSION,
                 sieve_notes.__version__ == EXPECTED_VERSION)
    for name in FUNCTIONS:
        ok &= _check("sieve_notes.%s" % name,
                     callable(getattr(sieve_notes, name, None)))
    for name in VOCABULARIES:
        ok &= _check("sieve_notes.%s" % name,
                     hasattr(sieve_notes, name))
    ok &= _check("DIAGNOSE_CHECKS carries mermaid and math",
                 {"mermaid", "math"} <= set(sieve_notes.DIAGNOSE_CHECKS))
    ok &= _check("the quiet note word", sieve_notes.MERMAID_WORDS["note"][
        "ja"] == "%d 行は描いていません")

    # the request's chapter 5 values on the real functions
    result = sieve_notes.render_mermaid(
        "flowchart LR\nA[Start] --> B{Ok?}\nB -->|yes| C(Done)\n"
        "B -->|no| D[Retry]\nD --> A", "ja")
    ok &= _check("figure 1 draws 360x144 with 4 nodes and 4 edges",
                 result["errors"] == [] and result["notices"] == []
                 and result["nodes"] == 4 and result["edges"] == 4
                 and 'width="360.0"' in result["svg"]
                 and 'height="144.0"' in result["svg"])
    result = sieve_notes.render_mermaid(
        "graph TD\nA --> B\nsubgraph S\nB --> C\nend\n"
        "style A fill:#f00", "ja")
    ok &= _check("figure 2 carries the two notices on 3 and 6",
                 result["notices"] == [
                     {"kind": "unsupported_subgraph", "line": 3},
                     {"kind": "unsupported_style", "line": 6}])
    ok &= _check("alpha+beta converts",
                 sieve_notes.latex_to_unicode("\\alpha+\\beta") == {
                     "text": "α+β", "state": "converted"})
    color = sieve_notes.latex_to_mathml("\\color{red}{x}")
    ok &= _check("the color command refuses with its name",
                 color["state"] == "not_rendered"
                 and color["reason"] == "unsupported_command"
                 and color["command"] == "color")
    import inspect
    ok &= _check("diagrams rides the three html lanes and not slides",
                 all("diagrams" in str(inspect.signature(getattr(
                     sieve_notes, name)))
                     for name in ("export_html", "export_vault",
                                  "export_epub"))
                 and "diagrams" not in str(inspect.signature(
                     sieve_notes.export_slides)))
    print("floor check %s" % ("ok" if ok else "MISSES"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
