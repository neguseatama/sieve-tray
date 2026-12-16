"""Run the file-handoff measurement on Windows and record the result.

The product scripts write their results into files (UTF-8, LF) instead
of the standard output.  The orchestrator builds the image-only probe
PDFs, rasters both pages through the probe's WinRT path, runs the
file-writing OCR script on both pages (en-US on the Latin page, ja-JP
on the Japanese page - the runner carries en-US only), lists the OCR
languages into the status file, and exercises the image_too_large
guard with a PNG wider than the engine's maximum dimension.  Every
status and text file is read back as bytes to record the BOM and the
newline shape the product's readers will see.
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
PS = ("powershell", "-NoProfile", "-NonInteractive",
      "-ExecutionPolicy", "Bypass", "-File")
MAXDIM = 10000

RECORDS = []


def add(record):
    RECORDS.append(record)
    print("RECORD " + json.dumps(record, ensure_ascii=False))


def read_status(path):
    """The status JSON plus the BOM and the newline shape of its bytes."""
    blob = open(path, "rb").read()
    return {
        "json": json.loads(blob.decode("utf-8")),
        "bom": blob.startswith(b"\xef\xbb\xbf"),
        "crlf": b"\r\n" in blob,
    }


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

    # the raster through the probe's measured WinRT path (the stdout
    # line only reports; the product rides the file route below)
    pngs = {}
    for page in (1, 2):
        target = os.path.join(OUT, "raster-p%d.png" % page)
        result = sh(list(PS) + [os.path.join(HERE, "pdf2png.ps1"),
                                "-PdfPath", pdf_path,
                                "-OutPng", target,
                                "-PageNumber", str(page), "-Dpi", "150"])
        ok = result.returncode == 0 and os.path.exists(target)
        add({"kind": "raster", "page": page, "ok": ok,
             "error": None if ok else fail_text(result)})
        if ok:
            pngs[page] = target

    ocr_file = os.path.join(HERE, "ocr_file.ps1")

    # the langs list rides the status file
    langs_path = os.path.join(OUT, "langs-status.json")
    result = sh(list(PS) + [ocr_file, "-Mode", "langs",
                            "-StatusFile", langs_path])
    record = {"kind": "langs", "ok": result.returncode == 0
              and os.path.exists(langs_path),
              "error": None if result.returncode == 0 else fail_text(result)}
    if record["ok"]:
        record.update(read_status(langs_path))
    add(record)

    # the file-handoff OCR on both pages
    for page, langs, truth in ((1, ["en-US"], TRUTH_LATIN),
                               (2, ["ja-JP"], "\u7be9\u306e\u89b3\u6e2c")):
        if page not in pngs:
            continue
        text_path = os.path.join(OUT, "ocr-p%d.txt" % page)
        status_path = os.path.join(OUT, "ocr-p%d-status.json" % page)
        result = sh(list(PS) + [ocr_file, "-ImagePath", pngs[page],
                                "-LangTag", langs[0],
                                "-OutFile", text_path,
                                "-StatusFile", status_path])
        record = {"kind": "ocr", "page": page, "langs": langs,
                  "truth": truth, "exit": result.returncode}
        if os.path.exists(status_path):
            record.update(read_status(status_path))
        if os.path.exists(text_path):
            blob = open(text_path, "rb").read()
            record["text"] = blob.decode("utf-8").rstrip("\r\n")
            record["text_bom"] = blob.startswith(b"\xef\xbb\xbf")
            record["text_crlf"] = b"\r\n" in blob
        record["ok"] = (record.get("json", {}).get("ok") is True
                        and record.get("text") == truth)
        add(record)

    # the image_too_large guard: one PNG one pixel wider than the
    # engine's maximum dimension
    from PIL import Image
    wide_path = os.path.join(OUT, "wide.png")
    Image.new("RGB", (MAXDIM + 1, 8), "white").save(wide_path)
    status_path = os.path.join(OUT, "wide-status.json")
    text_path = os.path.join(OUT, "wide.txt")
    result = sh(list(PS) + [ocr_file, "-ImagePath", wide_path,
                            "-LangTag", "en-US",
                            "-OutFile", text_path,
                            "-StatusFile", status_path])
    record = {"kind": "image_too_large", "exit": result.returncode}
    if os.path.exists(status_path):
        record.update(read_status(status_path))
    record["ok"] = (record.get("json")
                    == {"ok": False, "error": "image_too_large"})
    add(record)

    with open(os.path.join(OUT, "file-report.json"), "w",
              encoding="utf-8") as handle:
        json.dump(RECORDS, handle, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
