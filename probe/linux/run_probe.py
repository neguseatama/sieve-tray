"""Run the Linux probe: report which raster and OCR tools the machine
carries out of the box and, for each tool found, raster both pages of
the image-only PDF five times, read the pages with tesseract when its
language data is present, and record the sha256 of each PNG and the
recognized string of each run.  The Linux runner is outside the
product's target set; the probe only records what a plain machine
starts with."""

import json
import os
import platform
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.dirname(HERE)
sys.path.insert(0, PROBE)
from common import fail_text, png_dims, sha256, sh, timed  # noqa: E402

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "out")
PDF = os.path.join(OUT, "probe.pdf")
PDF_LOW = os.path.join(OUT, "probe_low.pdf")
DPI = 150
REPEATS = 5

RASTERS = {
    "pdftoppm": ["pdftoppm", "-f", "{page}", "-l", "{page}", "-r",
                 "{dpi}", "-png", "{source}", "{prefix}"],
    "pdftocairo": ["pdftocairo", "-f", "{page}", "-l", "{page}", "-r",
                   "{dpi}", "-png", "{source}", "{prefix}"],
    "gs": ["gs", "-dQUIET", "-dBATCH", "-dNOPAUSE",
           "-dFirstPage={page}", "-dLastPage={page}",
           "-sDEVICE=png16m", "-r{dpi}", "-sOutputFile={target}",
           "{source}"],
    "convert": ["convert", "-density", "{dpi}",
                "{source}[{pageindex}]", "{target}"],
}
OCR = "tesseract"

RECORDS = []


def add(record):
    RECORDS.append(record)
    print("RECORD " + json.dumps(record, ensure_ascii=False))


def raster_probe(name, source, page, template, repeats=REPEATS):
    record = {"kind": "raster", "method": name, "source": source,
              "page": page, "dpi": DPI, "runs": repeats}
    tag = "low" if "low" in os.path.basename(source) else "full"
    shas, seconds = [], []
    for index in range(repeats):
        target = os.path.join(OUT, "raster-%s-%s-p%d-%d.png"
                              % (name, tag, page, index))
        prefix = os.path.join(OUT, "tmp-%s-%s-p%d-%d"
                              % (name, tag, page, index))
        cmd = [part.replace("{source}", source)
                  .replace("{target}", target)
                  .replace("{prefix}", prefix)
                  .replace("{page}", str(page))
                  .replace("{pageindex}", str(page - 1))
                  .replace("{dpi}", str(DPI))
               for part in template]
        try:
            result, elapsed = timed(cmd)
        except subprocess.TimeoutExpired:
            result, elapsed = None, None
        # pdftoppm and pdftocairo append the page number to the
        # prefix; collect the one file the run produced.
        produced = target
        if not os.path.exists(produced) and name in ("pdftoppm",
                                                     "pdftocairo"):
            produced = prefix + ("-%d.png" % page)
        if result is not None and result.returncode == 0 and \
                os.path.exists(produced):
            if produced != target:
                os.replace(produced, target)
            shas.append(sha256(target))
            seconds.append(round(elapsed, 3))
            if index == 0:
                record["png"] = target
                record["px"] = png_dims(target)
        elif "error" not in record:
            if result is None:
                record["error"] = "timeout"
            elif result.returncode != 0:
                record["error"] = fail_text(result)
            else:
                record["error"] = "the expected output file was not written"
    record["sha256"] = shas
    record["sha_equal"] = len(shas) == repeats and len(set(shas)) == 1
    record["seconds"] = seconds
    record["ok"] = len(shas) == repeats
    add(record)
    return record


def ocr_probe(png_path, langs, source, page, repeats=REPEATS):
    record = {"kind": "ocr", "method": "tesseract", "source": source,
              "page": page, "langs": langs, "runs": repeats,
              "png_sha256": sha256(png_path)}
    texts, seconds = [], []
    for index in range(repeats):
        cmd = [OCR, png_path, "stdout", "-l", "+".join(langs)]
        try:
            result, elapsed = timed(cmd)
        except subprocess.TimeoutExpired:
            result, elapsed = None, None
        if result is not None and result.returncode == 0:
            texts.append(result.stdout.rstrip("\n"))
            seconds.append(round(elapsed, 3))
        elif "error" not in record:
            record["error"] = "timeout" if result is None else \
                fail_text(result)
    record["strings"] = texts
    record["equal"] = len(texts) == repeats and len(set(texts)) == 1
    record["text_first"] = texts[0] if texts else None
    record["seconds"] = seconds
    record["ok"] = len(texts) == repeats
    add(record)
    return record


def probe():
    os.makedirs(OUT, exist_ok=True)
    try:
        result = sh([sys.executable, os.path.join(PROBE, "make_pdf.py"), OUT])
        if result.returncode != 0:
            raise RuntimeError(fail_text(result))
        with open(os.path.join(OUT, "truth.json"), encoding="utf-8") as fh:
            truth = json.load(fh)
        add({"kind": "input", "ok": True, "truth": truth})
    except Exception as exc:
        add({"kind": "input", "ok": False, "error": str(exc)[-300:]})
        write_report()
        return

    present = {name: shutil.which(name) for name in
               list(RASTERS) + [OCR]}
    add({"kind": "tools", "present": {name: bool(path) for name, path
                                      in present.items()},
         "note": "these tools ship on desktop Linux out of the box; "
                 "this runner image carries none of them, and the "
                 "Linux runner is outside the product target set"})

    raster_png = None
    for name, template in RASTERS.items():
        if not present[name]:
            add({"kind": "raster", "method": name, "ok": False,
                 "error": "tool not present"})
            continue
        for page in (1, 2):
            record = raster_probe(name, PDF, page, template)
            if record["ok"] and raster_png is None and page == 1:
                raster_png = record["png"]
    low_record = None
    for name, template in RASTERS.items():
        if not present[name]:
            continue
        low_record = raster_probe(name, PDF_LOW, 1, template)
        low_record["note"] = "half resolution Japanese page"
        if low_record["ok"]:
            break

    if present[OCR]:
        langs_result = sh([OCR, "--list-langs"])
        installed = [line.strip() for line in
                     (langs_result.stdout or "").splitlines()[1:]
                     if line.strip()]
        add({"kind": "langs", "method": "tesseract", "installed": installed})
        eng = [name for name in ("eng", "jpn") if name in installed]
        if raster_png and eng:
            ocr_probe(raster_png, eng, PDF, 1)
        if low_record and low_record.get("ok") and eng:
            ocr_probe(low_record["png"], eng, PDF_LOW, 1)

    add({"kind": "env", "os_name": platform.platform(),
         "python": platform.python_version(),
         "poppler_version": (sh(["pdftoppm", "-v"]).stderr.strip()
                             .splitlines()[-1] if present["pdftoppm"]
                             else None),
         "gs_version": (sh(["gs", "--version"]).stdout.strip()
                        if present["gs"] else None),
         "tesseract_version": (sh([OCR, "--version"]).stdout.strip()
                               .splitlines()[0] if present[OCR]
                               else None)})
    write_report()


def write_report():
    path = os.path.join(OUT, "probe-report.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"runner": os.environ.get("RUNNER_NAME", "local"),
                   "records": RECORDS}, handle, ensure_ascii=False,
                  indent=1)
    lines = ["=== Linux raster/OCR probe ==="]
    for record in RECORDS:
        kind = record.get("kind")
        if kind == "raster":
            lines.append("raster %-12s page %s ok=%s sha_equal=%s px=%s "
                         "error=%s" % (
                             record.get("method"), record.get("page"),
                             record.get("ok"), record.get("sha_equal"),
                             record.get("px"),
                             (record.get("error") or "")[:120]))
        elif kind == "ocr":
            lines.append("ocr    %-12s page %s langs=%s ok=%s equal=%s "
                         "text=%r error=%s" % (
                             record.get("method"), record.get("page"),
                             record.get("langs"), record.get("ok"),
                             record.get("equal"),
                             (record.get("text_first") or "")[:80],
                             (record.get("error") or "")[:120]))
        elif kind == "tools":
            lines.append("tools %s" % json.dumps(
                record.get("present"), ensure_ascii=False))
        else:
            lines.append("%-6s %s" % (kind, json.dumps(
                record, ensure_ascii=False)[:240]))
    report = "\n".join(lines)
    with open(os.path.join(OUT, "probe-report.txt"), "w",
              encoding="utf-8") as handle:
        handle.write(report + "\n")
    print(report)


def main():
    try:
        probe()
    except Exception as exc:
        add({"kind": "uncaught", "ok": False,
             "error": "%s: %s" % (type(exc).__name__, str(exc)[-260:])})
    finally:
        write_report()


if __name__ == "__main__":
    main()
