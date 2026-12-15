"""Run the macOS raster and OCR probes and record the measurements.

The orchestrator builds the image-only probe PDFs, tries each raster
candidate (PDFKit by JXA, the Swift tool in the first spelling that
compiles - the Quartz CG PDF machinery or the PDFKit thumbnail
factory -, sips, qlmanage) on both pages, runs each Vision OCR
candidate (JXA, Swift) on the raster of each page and on the half
resolution page, repeats every repeated measurement five times with
the sha256 of each PNG and the recognized string of each run, and
records the elapsed seconds without turning them into a verdict.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.dirname(HERE)
sys.path.insert(0, PROBE)
from common import fail_text, png_dims, sha256, sh, timed  # noqa: E402

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "out")
PDF = os.path.join(OUT, "probe.pdf")
PDF_LOW = os.path.join(OUT, "probe_low.pdf")
DPI = 150
JXA = os.path.join(HERE, "raster.jxa.js")
SWIFT = os.path.join(HERE, "probe.swift")
REPEATS = 5

RECORDS = []


def add(record):
    RECORDS.append(record)
    print("RECORD " + json.dumps(record, ensure_ascii=False))


def raster_probe(method, source, page, build_cmd, repeats=None):
    """Five raster runs of one page with one method; the first run's
    PNG is kept for the OCR probes."""
    runs = repeats or REPEATS
    tag = "low" if "low" in os.path.basename(source) else "full"
    record = {"kind": "raster", "method": method, "source": source,
              "page": page, "dpi": DPI, "runs": runs}
    shas, seconds = [], []
    for index in range(runs):
        target = os.path.join(OUT, "raster-%s-%s-p%d-%d.png"
                              % (method, tag, page, index))
        cmd, cleanup = build_cmd(source, page, target)
        try:
            result, elapsed = timed(cmd)
        except subprocess.TimeoutExpired:
            result, elapsed = None, None
        if cleanup:
            cleanup(target)
        if result is not None and result.returncode == 0 and \
                os.path.exists(target):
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
                record["error"] = "no output file was written"
    record["sha256"] = shas
    record["sha_equal"] = len(shas) == runs and len(set(shas)) == 1
    record["seconds"] = seconds
    record["ok"] = len(shas) == runs
    add(record)
    return record


def ocr_probe(method, engine_cmd, png_path, langs, source, page,
              repeats=None):
    """Five OCR runs of one PNG with one engine; the first run's text
    is kept as the recognized string."""
    runs = repeats or REPEATS
    record = {"kind": "ocr", "method": method, "source": source,
              "page": page, "langs": langs, "runs": runs,
              "png_sha256": sha256(png_path)}
    texts, seconds = [], []
    for index in range(runs):
        try:
            result, elapsed = timed(engine_cmd(png_path, ",".join(langs)))
        except subprocess.TimeoutExpired:
            result, elapsed = None, None
        if result is not None and result.returncode == 0:
            texts.append(result.stdout.rstrip("\n"))
            seconds.append(round(elapsed, 3))
        else:
            record.setdefault("error",
                              fail_text(result) if result else "timeout")
    record["strings"] = texts
    record["equal"] = len(texts) == runs and len(set(texts)) == 1
    normalized = {" ".join(t.split()) for t in texts}
    record["normalized_equal"] = len(texts) == runs and \
        len(normalized) == 1
    record["text_first"] = texts[0] if texts else None
    record["seconds"] = seconds
    record["ok"] = len(texts) == runs
    add(record)
    return record


def langs_probe(method, cmd):
    result = sh(cmd)
    record = {"kind": "langs", "method": method, "ok":
              result.returncode == 0}
    if record["ok"]:
        record["supported"] = [part.strip() for part in
                               result.stdout.strip().split(",") if part.strip()]
    else:
        record["error"] = fail_text(result)
    add(record)
    return record


def pick_lang(supported, prefix, fallback):
    for tag in supported or []:
        if tag.lower().startswith(prefix):
            return tag
    return fallback


def probe():
    os.makedirs(OUT, exist_ok=True)
    truth = {}
    try:
        result = sh([sys.executable, os.path.join(PROBE, "make_pdf.py"), OUT])
        if result.returncode != 0:
            raise RuntimeError(fail_text(result))
        with open(os.path.join(OUT, "truth.json"), encoding="utf-8") as fh:
            truth = json.load(fh)
        add({"kind": "input", "ok": True, "truth": truth})
    except Exception as exc:  # the input itself failed
        add({"kind": "input", "ok": False, "error": str(exc)[-300:]})
        write_report()
        return

    # Swift: compile the probe in up to four spellings of the page
    # raster and keep the first binary that builds for the repeated
    # runs.  The no label factory with the CFURL value goes first
    # because Swift 6.1.2 rejects the url: label with extraneous
    # argument label; the PDFKit thumbnail factory is the proven
    # independent fallback; the no label call with the Swift URL
    # value and the fully qualified CGPDFPage.Box overlay spelling
    # stay for the record.
    swift_bin = None
    swift_variant = None
    for variant, flags in (("cgpdf", []),
                           ("pdfkit", ["-D", "PROBE_PDFKIT"]),
                           ("cgpdf-url", ["-D", "PROBE_CGPDF_URL"]),
                           ("cgpdf-overlay",
                            ["-D", "PROBE_CGPDF_OVERLAY"])):
        binary = os.path.join(OUT, "probe_swift_" + variant)
        try:
            result, compile_seconds = timed(
                ["swiftc", SWIFT] + flags + ["-o", binary], timeout=600)
        except subprocess.TimeoutExpired:
            result, compile_seconds = None, None
        compiled = bool(result and result.returncode == 0)
        add({"kind": "swift-compile", "variant": variant, "ok": compiled,
             "seconds": round(compile_seconds, 3) if compile_seconds
             else None,
             "error": ("timeout" if result is None else fail_text(result))
             if not compiled else None})
        if compiled and swift_bin is None:
            swift_bin, swift_variant = binary, variant
    if swift_bin is None:
        # No spelling compiled: time the interpreter mode once for
        # the record, on the default source.
        try:
            result, interp_seconds = timed(["swift", SWIFT, "langs"],
                                           timeout=900)
        except subprocess.TimeoutExpired:
            result, interp_seconds = None, None
        interp_ok = bool(result and result.returncode == 0)
        add({"kind": "swift-interpreter-langs",
             "ok": interp_ok,
             "seconds": round(interp_seconds, 3) if interp_seconds else None,
             "supported": ([part.strip() for part in
                            result.stdout.strip().split(",")]
                           if interp_ok else None),
             "error": ("timeout" if result is None else fail_text(result))
             if not interp_ok else None})
    have_swift = swift_bin is not None
    swift_raster = "swift-pdfkit" if swift_variant == "pdfkit" \
        else "swift-cgpdf"

    tmp = os.path.join(OUT, "qlmanage-out")
    os.makedirs(tmp, exist_ok=True)

    def jxa_cmd(source, page, target):
        return (["osascript", "-l", "JavaScript", JXA, "raster", source,
                 page, target, DPI], None)

    def swift_cmd(source, page, target):
        return ([swift_bin, "raster", source, page, target, DPI], None)

    def sips_cmd(source, page, target):
        return (["sips", "-s", "format", "png", source, "--out", target],
                None)

    def ql_cmd(source, page, target):
        def cleanup(_target):
            produced = os.path.join(tmp,
                                    os.path.basename(source) + ".png")
            if os.path.exists(produced):
                shutil.move(produced, _target)
        return (["qlmanage", "-t", "-s",
                 str(int(792 * DPI / 72)), "-o", tmp, source], cleanup)

    raster_sources = [
        ("jxa-pdfkit", jxa_cmd, os.path.exists(JXA)),
        (swift_raster, swift_cmd, have_swift),
        ("sips", sips_cmd, bool(shutil.which("sips"))),
        ("qlmanage", ql_cmd, bool(shutil.which("qlmanage"))),
    ]

    page_raster = {}
    for method, build, available in raster_sources:
        if not available:
            add({"kind": "raster", "method": method, "ok": False,
                 "error": "tool not present"})
            continue
        for page in (1, 2):
            note = None
            if method in ("sips", "qlmanage") and page == 2:
                # sips and qlmanage render the first page of a PDF
                # only; the second page run is skipped on purpose.
                add({"kind": "raster", "method": method, "page": 2,
                     "ok": False, "error":
                     "renders the first page only - not attempted"})
                continue
            if method in ("sips", "qlmanage"):
                note = "renders the first page only"
            record = raster_probe(method, PDF, page, build)
            if note:
                record["note"] = note
            if record["ok"]:
                page_raster[(method, page)] = record["png"]

    # The OCR probes raster from the first method that produced both
    # pages, falling back to a first page only raster.
    full_png = page_raster.get(("jxa-pdfkit", 1)) or \
        page_raster.get((swift_raster, 1))
    page1_png = full_png or page_raster.get(("sips", 1)) or \
        page_raster.get(("qlmanage", 1))
    page2_png = page_raster.get(("jxa-pdfkit", 2)) or \
        page_raster.get((swift_raster, 2))

    engines = []
    if page1_png or page2_png:
        langs_jxa = langs_probe("jxa-vision",
                                ["osascript", "-l", "JavaScript", JXA,
                                 "langs"])
        if have_swift:
            langs_swift = langs_probe("swift-vision",
                                      [swift_bin, "langs"])
        supported = (langs_swift.get("supported") if have_swift and
                     langs_swift.get("ok") else None) or \
            (langs_jxa.get("supported") if langs_jxa.get("ok") else None)
        en = pick_lang(supported, "en", "en-US")
        ja = pick_lang(supported, "ja", "ja-JP")
        add({"kind": "langs-chosen", "en": en, "ja": ja,
             "ja_present": bool(supported) and any(
                 tag.lower().startswith("ja") for tag in supported)})
        if page1_png:
            engines.append(("jxa-vision",
                            lambda png, langs: ["osascript", "-l",
                                                "JavaScript", JXA,
                                                "ocr", png, langs]))
            if have_swift:
                engines.append(("swift-vision",
                                lambda png, langs: [swift_bin, "ocr", png,
                                                    langs]))
            for method, call in engines:
                ocr_probe(method, call, page1_png, [en], PDF, 1)
        if page2_png:
            for method, call in engines:
                ocr_probe(method, call, page2_png, [ja], PDF, 2)
        else:
            add({"kind": "ocr", "page": 2, "ok": False, "error":
                 "no raster of the second page was produced"})

    # The half resolution page: same Japanese content, half the
    # pixels, rasterized by the first working method and read by each
    # engine.
    low_ok = None
    for method, build, available in raster_sources:
        if not available:
            continue
        record = raster_probe(method, PDF_LOW, 1, build)
        record["note"] = "half resolution Japanese page"
        if record["ok"]:
            low_ok = method
            if engines:
                low_png = record["png"]
                for ocr_method, call in engines:
                    ocr_probe(ocr_method, call, low_png, [ja],
                              PDF_LOW, 1)
            break
    if low_ok is None:
        add({"kind": "lowres", "ok": False,
             "error": "no raster method produced the low resolution page"})

    add({"kind": "env",
         "os_name": "%s %s" % (platform.system(), platform.mac_ver()[0]),
         "arch": platform.machine(),
         "python": platform.python_version(),
         "xcode_select": (sh(["xcode-select", "-p"]).stdout.strip() if
                          shutil.which("xcode-select") else None),
         "swiftc": (sh(["swiftc", "--version"]).stdout.strip().splitlines()
                    [0] if shutil.which("swiftc") else None)})
    write_report()


def write_report():
    path = os.path.join(OUT, "probe-report.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"runner": os.environ.get("RUNNER_NAME", "local"),
                   "records": RECORDS}, handle, ensure_ascii=False,
                  indent=1)
    lines = ["=== macOS raster/OCR probe ==="]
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
        elif kind == "langs":
            lines.append("langs %-12s ok=%s supported=%s" % (
                record.get("method"), record.get("ok"),
                ",".join(record.get("supported") or [])))
        else:
            lines.append("%-6s %s" % (kind, json.dumps(
                record, ensure_ascii=False)[:220]))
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
