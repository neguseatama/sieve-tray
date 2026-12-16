"""Run the file-handoff OCR measurement on macOS and record the result.

The question: the earlier probe read the Japanese page through JXA
Vision and the recognized text reached the orchestrator garbled on the
standard output, while the same PNG through the Swift engine read
correctly.  The suspect is the standard-output handoff.  This
measurement lets one JXA script write the recognized text into a file
in two variants - the strings staying NSString end to end, and the
strings riding the .js accessor - and answers which variant, if either,
returns the Japanese truth.

The orchestrator builds the image-only probe PDFs, rasters both pages
through the probe's JXA PDFKit path, runs both variants on both pages
(en-US on the Latin page, ja-JP on the Japanese page), reads each text
file as UTF-8, and records the normalized strings and their verdicts.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.dirname(HERE)
sys.path.insert(0, PROBE)
from common import fail_text, sha256, sh  # noqa: E402

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "out")
TRUTH_LATIN = "SIEVE 2026"
TRUTH_JA = "\u7be9\u306e\u89b3\u6e2c"

RECORDS = []


def add(record):
    RECORDS.append(record)
    print("RECORD " + json.dumps(record, ensure_ascii=False))


def normalized(text):
    """The tail normalization the product's char counting rides: all
    trailing newlines collapse to one."""
    return text.rstrip("\r\n") + "\n" if text.strip() else ""


def main():
    os.makedirs(OUT, exist_ok=True)
    sys.path.insert(0, PROBE)
    import make_pdf
    page1 = make_pdf.draw_page(make_pdf.PAGE_PX, make_pdf.STR_LATIN,
                               make_pdf.pick_font(make_pdf.LATIN_FONTS,
                                                  make_pdf.STR_LATIN))
    page2 = make_pdf.draw_page(make_pdf.PAGE_PX, make_pdf.STR_JA,
                               make_pdf.pick_font(make_pdf.JA_FONTS,
                                                  make_pdf.STR_JA))
    pdf_path = os.path.join(OUT, "probe.pdf")
    page1.save(pdf_path, "PDF", save_all=True, append_images=[page2],
               resolution=make_pdf.DPI)
    add({"kind": "input", "pdf_sha256": sha256(pdf_path)})

    # the raster: the probe's measured JXA PDFKit path, both pages
    jxa_raster = os.path.join(HERE, "raster.jxa.js")
    pngs = {}
    for page in (1, 2):
        target = os.path.join(OUT, "raster-p%d.png" % page)
        result = sh(["osascript", "-l", "JavaScript", jxa_raster,
                     "raster", pdf_path, str(page), target, "150"])
        ok = result.returncode == 0 and os.path.exists(target)
        add({"kind": "raster", "page": page, "ok": ok,
             "error": None if ok else fail_text(result)})
        if ok:
            pngs[page] = target

    jxa_ocr = os.path.join(HERE, "jxa_file_ocr.jxa.js")
    for variant in ("objc", "js"):
        for page, langs, truth in ((1, ["en-US"], TRUTH_LATIN),
                                   (2, ["ja-JP"], TRUTH_JA)):
            if page not in pngs:
                continue
            out_path = os.path.join(OUT, "ocr-%s-p%d.txt" % (variant, page))
            result = sh(["osascript", "-l", "JavaScript", jxa_ocr,
                         pngs[page], ",".join(langs), out_path, variant])
            record = {"kind": "ocr", "variant": variant, "page": page,
                      "langs": langs, "truth": truth}
            if result.returncode != 0:
                record["ok"] = False
                record["error"] = fail_text(result)
            elif not os.path.exists(out_path):
                record["ok"] = False
                record["error"] = "the script wrote no text file"
            else:
                raw = open(out_path, encoding="utf-8",
                           newline="").read()
                text = normalized(raw)
                record["raw_tail_repr"] = repr(raw[-12:])
                record["text"] = text.rstrip("\n")
                record["ok"] = text.rstrip("\n") == truth
            add(record)

    with open(os.path.join(OUT, "jxa-file-report.json"), "w",
              encoding="utf-8") as handle:
        json.dump(RECORDS, handle, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
