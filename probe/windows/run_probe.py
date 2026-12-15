"""Run the Windows raster and OCR probes and record the measurements.

The orchestrator builds the image-only probe PDFs, rasters both pages
through the WinRT Windows.Data.Pdf API from Windows PowerShell 5.1
(and once from PowerShell 7 for the record), lists the OCR languages
of the runner, reads each page and the half resolution page through
the WinRT Windows.Media.Ocr API, repeats the repeated measurements
five times, attempts the Japanese OCR capability when it is missing,
and probes the execution policy conditions for a subprocess call.
"""

import ctypes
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
PS51 = "powershell"
PS7 = "pwsh"
PDF2PNG = os.path.join(HERE, "pdf2png.ps1")
OCR_PS1 = os.path.join(HERE, "ocr.ps1")
ADD_LANG = os.path.join(HERE, "add_ocr_lang.ps1")
EP_TEST = os.path.join(HERE, "ep_test.ps1")

RECORDS = []


def add(record):
    RECORDS.append(record)
    print("RECORD " + json.dumps(record, ensure_ascii=False))


def ps_cmd(shell, script_args):
    base = [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy",
            "Bypass", "-File"] if shell == PS51 else \
        [shell, "-NoProfile", "-NonInteractive", "-File"]
    return base + script_args


def raster_call(shell, source, page, target):
    return ps_cmd(shell, [PDF2PNG, "-PdfPath", source, "-OutPng", target,
                          "-PageNumber", page, "-Dpi", DPI])


def ocr_call(shell, png, lang):
    return ps_cmd(shell, [OCR_PS1, "-ImagePath", png, "-LangTag", lang])


def raster_probe(name, source, page, shell, repeats=5):
    record = {"kind": "raster", "method": name, "source": source,
              "page": page, "dpi": DPI, "runs": repeats}
    tag = "low" if "low" in os.path.basename(source) else "full"
    shas, seconds = [], []
    for index in range(repeats):
        target = os.path.join(OUT, "raster-%s-%s-p%d-%d.png"
                              % (name, tag, page, index))
        try:
            result, elapsed = timed(raster_call(shell, source, page,
                                                target))
        except subprocess.TimeoutExpired:
            result, elapsed = None, None
        if result is not None and result.returncode == 0 and \
                os.path.exists(target):
            shas.append(sha256(target))
            seconds.append(round(elapsed, 3))
            if index == 0:
                record["png"] = target
                record["px"] = png_dims(target)
                record["tool_output"] = " ".join(result.stdout.split())[:160]
        elif "error" not in record:
            record["error"] = "timeout" if result is None else \
                fail_text(result)
    record["sha256"] = shas
    record["sha_equal"] = len(shas) == repeats and len(set(shas)) == 1
    record["seconds"] = seconds
    record["ok"] = len(shas) == repeats
    add(record)
    return record


def ocr_probe(name, png_path, langs, source, page, shell=PS51, repeats=5):
    if not png_path:
        add({"kind": "ocr", "method": name, "page": page, "ok": False,
             "error": "no raster of this page was produced"})
        return None
    record = {"kind": "ocr", "method": name, "source": source,
              "page": page, "langs": langs, "runs": repeats,
              "png_sha256": sha256(png_path)}
    texts, seconds = [], []
    for index in range(repeats):
        try:
            result, elapsed = timed(ocr_call(shell, png_path,
                                             ",".join(langs)))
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
    normalized = {" ".join(t.split()) for t in texts}
    record["normalized_equal"] = len(texts) == repeats and \
        len(normalized) == 1
    record["text_first"] = texts[0] if texts else None
    record["seconds"] = seconds
    record["ok"] = len(texts) == repeats
    add(record)
    return record


def langs_record(shell, name):
    result = sh(ps_cmd(shell, [OCR_PS1, "-Mode", "langs"]))
    record = {"kind": "langs", "method": name,
              "ok": result.returncode == 0}
    if record["ok"]:
        available, maxdim = None, None
        for line in result.stdout.splitlines():
            if line.startswith("AVAILABLE "):
                available = [part.strip() for part in
                             line[len("AVAILABLE "):].split(",")
                             if part.strip()]
            elif line.startswith("MAXDIM "):
                maxdim = int(line[len("MAXDIM "):].strip())
        record["available"] = available
        record["max_image_dimension"] = maxdim
    else:
        record["error"] = fail_text(result)
    add(record)
    return record


def pick_lang(tags, prefix, fallback):
    for tag in tags or []:
        if tag.lower().startswith(prefix):
            return tag
    return fallback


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

    has_pwsh = bool(shutil.which(PS7))

    # The raster probes: Windows PowerShell 5.1 five times on each
    # page, PowerShell 7 once per page for the record.
    page_png = {}
    for shell, name, repeats in ((PS51, "winrt-data-pdf", 5),
                                 (PS7, "winrt-data-pdf-pwsh7", 1)):
        if shell == PS7 and not has_pwsh:
            add({"kind": "raster", "method": name, "ok": False,
                 "error": "pwsh not present"})
            continue
        for page in (1, 2):
            record = raster_probe(name, PDF, page, shell, repeats=repeats)
            if record["ok"]:
                page_png[(name, page)] = record["png"]

    # The OCR languages of the runner, the Japanese capability add
    # when the Japanese language is missing, and the list again.
    langs51 = langs_record(PS51, "winrt-media-ocr")
    available = langs51.get("available") or []
    en = pick_lang(available, "en", "en-US")
    ja = pick_lang(available, "ja", "ja-JP")
    ja_present = any(tag.lower().startswith("ja") for tag in available)
    add({"kind": "langs-chosen", "en": en, "ja": ja,
         "ja_present": ja_present,
         "user_languages_note": "TryCreateFromUserProfileLanguages is "
         "exercised by running ocr.ps1 without -LangTag"})
    if not ja_present:
        result = sh(ps_cmd(PS51, [ADD_LANG]))
        add({"kind": "lang-add", "ok": result.returncode == 0,
             "output": result.stdout.strip()[:800] or None,
             "error": fail_text(result) if result.returncode else None})
        langs51 = langs_record(PS51, "winrt-media-ocr-after-add")
        available = langs51.get("available") or []
        ja_present = any(tag.lower().startswith("ja") for tag in available)
        ja = pick_lang(available, "ja", "ja-JP") if ja_present else ja

    # The OCR probes: page one with the English language, page two
    # with the Japanese language, PowerShell 7 once for the record,
    # and one run without a language tag for the user profile
    # languages.
    png1 = page_png.get(("winrt-data-pdf", 1))
    png2 = page_png.get(("winrt-data-pdf", 2))
    ocr_probe("winrt-media-ocr", png1, [en], PDF, 1)
    ocr_probe("winrt-media-ocr", png2, [ja], PDF, 2)
    if png1:
        no_tag = sh(ps_cmd(PS51, [OCR_PS1, "-ImagePath", png1]))
        add({"kind": "ocr-user-profile-langs", "ok": no_tag.returncode == 0,
             "text": no_tag.stdout.strip()[:120] or None,
             "error": fail_text(no_tag) if no_tag.returncode else None})
    if has_pwsh:
        ocr_probe("winrt-media-ocr-pwsh7", png1, [en], PDF, 1,
                  shell=PS7, repeats=1)

    # The half resolution page: same Japanese content at half the
    # pixels.
    low = raster_probe("winrt-data-pdf", PDF_LOW, 1, PS51)
    low["note"] = "half resolution Japanese page"
    if low["ok"]:
        ocr_probe("winrt-media-ocr", low["png"], [ja], PDF_LOW, 1)

    # The execution policy conditions for a subprocess call.  The
    # Security module fails to load on this runner: the third round
    # explicit import recorded the AuditToString type data clash and
    # the fourth round autoload ended in CouldNotAutoloadMatchingModule,
    # so the policy state also comes from the registry and the
    # process environment, which Get-ItemProperty reads without the
    # Security module.  The module import attempts run in their own
    # sessions so one attempt cannot poison the next.
    listing = sh([PS51, "-NoProfile", "-NonInteractive", "-Command",
                  "$ErrorActionPreference = 'Continue'; "
                  "foreach ($root in "
                  "'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\"
                  "PowerShell\\ExecutionPolicy', "
                  "'HKLM:\\SOFTWARE\\Microsoft\\PowerShell\\1\\ShellIds\\"
                  "Microsoft.PowerShell', "
                  "'HKCU:\\SOFTWARE\\Microsoft\\PowerShell\\1\\ShellIds\\"
                  "Microsoft.PowerShell') { $v = (Get-ItemProperty "
                  "-Path $root -Name ExecutionPolicy "
                  "-ErrorAction SilentlyContinue).ExecutionPolicy; "
                  "Write-Output ('REG ' + $root + ' = ' + "
                  "$(if ($null -eq $v) { '<not set>' } else { $v })) }; "
                  "Write-Output ('PROCESS-ENV ' + "
                  "$env:PSExecutionPolicyPreference); "
                  "try { Write-Output ('EFFECTIVE ' + "
                  "(Get-ExecutionPolicy)) } catch { Write-Output "
                  "('EFFECTIVE-ERR ' + $_.Exception.Message) }; "
                  "try { Get-ExecutionPolicy -List | Out-String } "
                  "catch { Write-Output ('LIST-ERR ' + "
                  "$_.Exception.Message) }; "
                  "Write-Output ('PSMODULEPATH ' + $env:PSModulePath)"])
    add({"kind": "policy", "name": "execution-policy-list",
         "ok": listing.returncode == 0,
         "text": (listing.stdout or "").strip()[:1200],
         "error": fail_text(listing) if listing.returncode else None})
    import_plain = sh([PS51, "-NoProfile", "-NonInteractive", "-Command",
                       "try { Import-Module Microsoft.PowerShell.Security "
                       "-ErrorAction Stop; Write-Output 'IMPORT-OK' } "
                       "catch { Write-Output ('IMPORT-ERR: ' + "
                       "$_.Exception.Message) }; "
                       "try { Write-Output ('AFTER ' + "
                       "(Get-ExecutionPolicy)) } catch { Write-Output "
                       "('AFTER-ERR ' + $_.Exception.Message) }"])
    add({"kind": "policy", "name": "security-module-import",
         "ok": import_plain.returncode == 0 and
               "IMPORT-OK" in (import_plain.stdout or ""),
         "text": (import_plain.stdout or "").strip()[:600],
         "error": fail_text(import_plain) if import_plain.returncode
         else None})
    import_syspath = sh([PS51, "-NoProfile", "-NonInteractive", "-Command",
                         "try { Import-Module "
                         "'C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\"
                         "Modules\\Microsoft.PowerShell.Security' "
                         "-ErrorAction Stop; Write-Output 'IMPORT-OK' } "
                         "catch { Write-Output ('IMPORT-ERR: ' + "
                         "$_.Exception.Message) }; "
                         "try { Get-ExecutionPolicy -List | Out-String } "
                         "catch { Write-Output ('LIST-ERR ' + "
                         "$_.Exception.Message) }"])
    add({"kind": "policy", "name": "security-module-import-system-path",
         "ok": import_syspath.returncode == 0 and
               "IMPORT-OK" in (import_syspath.stdout or ""),
         "text": (import_syspath.stdout or "").strip()[:600],
         "error": fail_text(import_syspath) if import_syspath.returncode
         else None})
    plain = sh([PS51, "-NoProfile", "-NonInteractive", "-File", EP_TEST])
    add({"kind": "policy", "name": "plain-file-run-without-override",
         "ok": plain.returncode == 0,
         "text": (plain.stdout or "").strip()[:120] or None,
         "error": fail_text(plain) if plain.returncode else None})
    admin = False
    try:
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        admin = None
    version51 = sh([PS51, "-NoProfile", "-NonInteractive", "-Command",
                    "$PSVersionTable.PSVersion.ToString()"])
    add({"kind": "env",
         "os_name": platform.platform(),
         "python": platform.python_version(),
         "is_admin": admin,
         "powershell": version51.stdout.strip(),
         "pwsh": (sh([PS7, "-NoProfile", "-NonInteractive", "-Command",
                      "$PSVersionTable.PSVersion.ToString()"]).stdout.strip()
                  if has_pwsh else None)})
    write_report()


def write_report():
    path = os.path.join(OUT, "probe-report.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"runner": os.environ.get("RUNNER_NAME", "local"),
                   "records": RECORDS}, handle, ensure_ascii=False,
                  indent=1)
    lines = ["=== Windows raster/OCR probe ==="]
    for record in RECORDS:
        kind = record.get("kind")
        if kind == "raster":
            lines.append("raster %-22s page %s ok=%s sha_equal=%s px=%s "
                         "error=%s" % (
                             record.get("method"), record.get("page"),
                             record.get("ok"), record.get("sha_equal"),
                             record.get("px"),
                             (record.get("error") or "")[:120]))
        elif kind == "ocr":
            lines.append("ocr    %-22s page %s langs=%s ok=%s equal=%s "
                             "text=%r error=%s" % (
                                 record.get("method"), record.get("page"),
                                 record.get("langs"), record.get("ok"),
                                 record.get("equal"),
                                 (record.get("text_first") or "")[:80],
                                 (record.get("error") or "")[:120]))
        elif kind == "langs":
            lines.append("langs %-22s ok=%s available=%s maxdim=%s" % (
                record.get("method"), record.get("ok"),
                ",".join(record.get("available") or []),
                record.get("max_image_dimension")))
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
