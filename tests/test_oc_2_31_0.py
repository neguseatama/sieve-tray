"""The 2.31.0 Page Images & OCR page: the OS routes, the output
naming, the closed refusal words, the language pick and the per-page
runner.

The pure layer (sieve_tray_ocr) is measured against the request's
expectation matrix: the route decisions, the output names, the pixel
dimensions, the language pick, the result-file reading, the argv
plans, the environment allowlist, the input gates (the encrypted and
the unreadable PDFs, the existing outputs, the range words) and the
budget with the process-tree kill.  The real OS verifications run on
the runners that carry a route (macOS, Windows): the two-page
image-only PDF is built inside the test, the recognized strings are
compared whole after the leading and trailing whitespace and the
newlines are stripped, and the page image carries the measured pixel
dimensions and the same sha256 twice.  The GUI tests click the real
page; the wheel smoke runs the pure layer from an installed wheel.
The time a run takes is never a verdict: the budget is only verified
as the failed word with no process left behind.
"""
import json
import os
import platform
import struct
import subprocess
import sys
import threading
import time
import venv
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _require_qt  # noqa: E402

import sieve_tray  # noqa: E402
import sieve_tray_ocr as ocr  # noqa: E402
from sieve_tray_i18n import tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


def _windows():
    return sys.platform.startswith("win")


def _process_gone(pid, deadline_s=10.0):
    """The synchronous death check: the caller waits on the process
    itself, never on a guessed sleep.  POSIX answers ``os.kill(pid,
    0)`` with ProcessLookupError once the process is gone; Windows
    waits on the process object through OpenProcess."""
    deadline = time.time() + deadline_s
    if _windows():
        import ctypes
        SYNCHRONIZE = 0x00100000
        handle = ctypes.windll.kernel32.OpenProcess(
            SYNCHRONIZE, False, pid)
        if not handle:
            return True  # already gone (or inaccessible - not alive)
        try:
            WAIT_OBJECT_0 = 0
            while time.time() < deadline:
                state = ctypes.windll.kernel32.WaitForSingleObject(
                    handle, 200)
                if state == WAIT_OBJECT_0:
                    return True
            return False
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def _no_spawn(monkeypatch):
    """Any script call inside a gate test is a bug: the gate must
    answer before the OS is ever asked."""
    def boom(_argv, _env, _timeout_s=None, runner=None):
        raise AssertionError("the OS was called behind a gate")
    monkeypatch.setattr(ocr, "_run_call", boom)


def _strip(text):
    """The comparison form of one recognized string: the leading and
    trailing whitespace and the newlines are stripped."""
    return text.strip()


# ---------------------------------------------------------------------------
# OC-T01..T04: the pure decisions - the routes, the names, the
# dimensions, the language pick and the closed words
# ---------------------------------------------------------------------------

def test_oc_t01_support_and_closed_words():
    assert ocr.ocr_support("Darwin") == "vision-swift"
    assert ocr.ocr_support("Windows") == "winrt"
    assert ocr.ocr_support("Linux") == "os_unsupported"
    assert ocr.RESULT_WORDS == ("os_unsupported", "runtime_missing",
                                "language_missing", "image_too_large",
                                "encrypted", "unreadable", "exists",
                                "failed")
    assert ocr.result_words() == ocr.RESULT_WORDS
    for word in ocr.result_words():
        assert ocr.word_display_key(word) == "ocr_word_" + word
    assert ocr.word_display_key("anything_else") is None
    assert ocr.route_display_key("vision-swift") == \
        "ocr_route_vision_swift"
    assert ocr.route_display_key("vision-jxa") == "ocr_route_vision_jxa"
    assert ocr.route_display_key("winrt") == "ocr_route_winrt"
    assert ocr.route_display_key("other") is None
    assert ocr.ROUTE_WORDS == ("vision-swift", "vision-jxa", "winrt")
    assert ocr.OCR_FILE_EXTS == frozenset(
        {".pdf", ".png", ".jpg", ".jpeg"})
    assert ocr.IMAGE_INPUT_EXTS == frozenset({".png", ".jpg", ".jpeg"})
    assert ocr.DPI_CHOICES == (75, 150, 200, 300)
    assert ocr.DEFAULT_DPI == 150
    assert ocr.CALL_TIMEOUT_S == 120


def test_oc_t02_output_names_and_dimensions():
    # the request's own cases
    assert ocr.page_png_name("a", 3) == "a_p003.png"
    assert ocr.page_txt_name("a", 3) == "a_p003.txt"
    assert ocr.raster_dimensions(150, 612, 792) == (1275, 1650)
    assert ocr.raster_dimensions(75, 612, 792) == (638, 825)
    # the rest of the closed dpi set and the name growth
    assert ocr.page_png_name("report", 12) == "report_p012.png"
    assert ocr.page_png_name("a", 1234) == "a_p1234.png"
    assert ocr.page_txt_name("a", 1234) == "a_p1234.txt"
    assert ocr.raster_dimensions(200, 612, 792) == (1700, 2200)
    assert ocr.raster_dimensions(300, 612, 792) == (2550, 3300)
    assert ocr.image_txt_name("photo") == "photo.txt"


def test_oc_t03_pick_language():
    # the request's own rules: the case and the ja / ja-JP difference
    # absorb, the missing language answers the closed word
    assert ocr.pick_language("ja", ["en-US", "ja-JP"]) == "ja-JP"
    assert ocr.pick_language("JA", ["ja-JP"]) == "ja-JP"
    assert ocr.pick_language("ja-JP", ["ja-JP"]) == "ja-JP"
    assert ocr.pick_language("JA-jp", ["ja-JP"]) == "ja-JP"
    assert ocr.pick_language("en", ["en-US"]) == "en-US"
    # the primary subtag answers next, in the OS's own order
    assert ocr.pick_language("zh", ["zh-Hans", "zh-Hant"]) == "zh-Hans"
    assert ocr.pick_language("fr", ["en-US", "fr-FR"]) == "fr-FR"
    # the missing language keeps the closed word
    assert ocr.pick_language("fr", ["en-US"]) == "language_missing"
    assert ocr.pick_language("ja", []) == "language_missing"
    assert ocr.pick_language("", ["en-US"]) == "language_missing"
    assert ocr.pick_language(None, ["en-US"]) == "language_missing"
    assert ocr.LANGUAGE_MISSING == "language_missing"


def test_oc_t04_text_chars():
    # the request's own rule: the trailing newlines normalize to one,
    # and the normalized text's own length is the count
    assert ocr.text_chars("SIEVE 2026\n") == 11
    assert ocr.text_chars("SIEVE 2026\n\n\n") == 11
    assert ocr.text_chars("SIEVE 2026") == 11
    assert ocr.text_chars("\u7be9\u306e\u89b3\u6e2c\n") == 5
    assert ocr.text_chars("\u7be9\u306e\u89b3\u6e2c") == 5
    # the interior newlines stay as they are recognized (the scripts
    # write LF only; the tail is what normalizes)
    assert ocr.text_chars("a\nb") == 4
    assert ocr.text_chars("a\r\nb\r\n") == 5
    # the empty tail stays empty
    assert ocr.text_chars("") == 0
    assert ocr.text_chars("\n\n") == 0
    assert ocr.text_chars(None) == 0


def test_oc_t05_format_status():
    def tr_fn(key, **kw):
        return tr("ja", key, **kw)
    line = ocr.format_status({"route": "vision-swift",
                              "system_version": "macOS 15.8.3",
                              "language": "ja-JP"}, tr_fn)
    assert line == "vision-swift / macOS 15.8.3 / ja-JP"
    line = ocr.format_status({"route": "vision-jxa",
                              "system_version": "macOS 15.8.3",
                              "language": "ja-JP"}, tr_fn)
    assert line == "vision-jxa / macOS 15.8.3 / ja-JP"
    line = ocr.format_status({"route": "winrt",
                              "system_version": "Windows 11 (10.0)",
                              "language": None}, tr_fn)
    assert line == "winrt / Windows 11 (10.0)"
    assert ocr.format_status({"route": None,
                              "system_version": "Linux",
                              "language": None}, tr_fn) == "Linux"


# ---------------------------------------------------------------------------
# OC-T06..T07: the call plans and the environment allowlist
# ---------------------------------------------------------------------------

def test_oc_t06_argv_plans():
    # the macOS plans ride osascript and the file contract
    assert ocr.raster_argv("Darwin", "/t/s.jxa.js", "/a.pdf", "/b.png",
                           2, 150, "/s.json") == [
        "osascript", "-l", "JavaScript", "/t/s.jxa.js",
        "raster", "/a.pdf", "2", "/b.png", "150", "/s.json"]
    assert ocr.ocr_argv("Darwin", "/t/s.jxa.js", "/i.png", "ja-JP",
                        "/o.txt", "/s.json") == [
        "osascript", "-l", "JavaScript", "/t/s.jxa.js",
        "ocr", "/i.png", "ja-JP", "/o.txt", "/s.json"]
    assert ocr.langs_argv("Darwin", "/t/s.jxa.js", "/s.json") == [
        "osascript", "-l", "JavaScript", "/t/s.jxa.js",
        "langs", "/s.json"]
    # the Windows plans ride PowerShell 5.1 with the policy-free flags
    argv = ocr.raster_argv("Windows", "C:\\t\\pdf2png.ps1", "C:\\a.pdf",
                           "C:\\b.png", 2, 150, "C:\\s.json")
    assert argv[:5] == ["powershell", "-NoProfile", "-NonInteractive",
                        "-ExecutionPolicy", "Bypass"]
    assert argv[5:] == ["-File", "C:\\t\\pdf2png.ps1", "-PdfPath",
                        "C:\\a.pdf", "-OutPng", "C:\\b.png",
                        "-PageNumber", "2", "-Dpi", "150",
                        "-StatusFile", "C:\\s.json"]
    argv = ocr.ocr_argv("Windows", "C:\\t\\ocr.ps1", "C:\\i.png",
                        "en-US", "C:\\o.txt", "C:\\s.json")
    assert argv[6] == "C:\\t\\ocr.ps1"
    assert argv[7:] == ["-ImagePath", "C:\\i.png", "-LangTag", "en-US",
                        "-OutFile", "C:\\o.txt", "-StatusFile",
                        "C:\\s.json"]
    argv = ocr.langs_argv("Windows", "C:\\t\\ocr.ps1", "C:\\s.json")
    assert argv[7:] == ["-Mode", "langs", "-StatusFile", "C:\\s.json"]
    # the unsupported system carries no plan at all
    with pytest.raises(ValueError):
        ocr.raster_argv("Linux", "x", "y", "z", 1, 150, "s")
    # the Swift route's pure plans: the probe, the compiler path, the
    # compile and the helper's own OCR call
    assert ocr.xcode_select_argv() == ["xcode-select", "-p"]
    assert ocr.swiftc_compiler_path(
        "/Applications/Xcode.app/Contents/Developer") == str(
            Path("/Applications/Xcode.app/Contents/Developer")
            / "usr" / "bin" / "swiftc")
    assert ocr.swiftc_compiler_path("") is None
    assert ocr.swiftc_compiler_path(None) is None
    seats = ocr.swiftc_compiler_candidates(
        "/Applications/Xcode.app/Contents/Developer")
    assert seats == [str(Path("/Applications/Xcode.app/Contents/"
                              "Developer") / "usr" / "bin" / "swiftc"),
                     str(Path("/Applications/Xcode.app/Contents/"
                              "Developer") / "Toolchains"
                          / "XcodeDefault.xctoolchain" / "usr" / "bin"
                          / "swiftc"),
                     "/usr/bin/swiftc"]
    assert ocr.swiftc_compiler_candidates("") == []
    assert ocr.swiftc_compiler_candidates(None) == []
    assert ocr.resolve_swift_compiler([]) is None
    assert ocr.resolve_swift_compiler(["/no/such/swiftc"]) is None
    assert ocr.resolve_swift_compiler(
        ["/no/such/swiftc", str(Path(__file__))]) == str(Path(__file__))
    assert ocr.swiftc_argv("/c", "/s.swift", "/b") == \
        ["/c", "/s.swift", "-o", "/b"]
    assert ocr.swift_ocr_argv("/b", "/i.png", "ja-JP", "/o.txt",
                              "/s.json") == \
        ["/b", "/i.png", "ja-JP", "/o.txt", "/s.json"]
    # the helper's source rides the module as a string, with the
    # Vision request and the file contract in it
    assert ocr.SWIFT_SOURCE_NAME == "sieve_tray_ocr_mac.swift"
    assert "VNRecognizeTextRequest" in ocr.SWIFT_OCR_SOURCE
    assert "recognitionLanguages" in ocr.SWIFT_OCR_SOURCE
    assert "topCandidates" in ocr.SWIFT_OCR_SOURCE
    # the scripts ride the module as strings: one jxa file for macOS,
    # two PowerShell files for Windows
    assert ocr.SCRIPT_FILES["Darwin"] == ("sieve_tray_ocr_mac.jxa.js",)
    assert ocr.SCRIPT_FILES["Windows"] == (
        "sieve_tray_ocr_win_pdf2png.ps1", "sieve_tray_ocr_win_ocr.ps1")
    for names in ocr.SCRIPT_FILES.values():
        for name in names:
            assert ocr.SCRIPT_SOURCES[name].strip(), name


def test_oc_t07_env_allowlist():
    env = ocr.build_env({"PATH": "/x", "SECRET_TOKEN": "s3cret",
                         "LANG": "ja_JP.UTF-8", "HOME": "/real/home"},
                        False, "/run/dir")
    assert env == {"PATH": "/x", "LANG": "ja_JP.UTF-8"}
    env = ocr.build_env(
        {"Path": "/x", "SECRET_TOKEN": "s3cret", "SystemRoot": "C:\\Win",
         "COMSPEC": "cmd.exe", "PATHEXT": ".exe;.bat", "TEMP": "C:\\T"},
        True, "/run/dir")
    assert env == {"PATH": "/x", "SystemRoot": "C:\\Win",
                   "COMSPEC": "cmd.exe", "PATHEXT": ".exe;.bat",
                   "TEMP": "/run/dir", "TMP": "/run/dir"}


def test_oc_t07b_compile_env_allowlist():
    # the compiler call rides the plain allowlist plus the toolchain's
    # own names (the SDK and module cache seats), the parent's, when
    # set - and nothing else; the scripts keep the plain allowlist
    env = ocr.build_compile_env(
        {"PATH": "/x", "LANG": "ja_JP.UTF-8", "SECRET_TOKEN": "s3cret",
         "HOME": "/real/home", "TMPDIR": "/t", "TEMP": "/t2",
         "SDKROOT": "/sdk", "DEVELOPER_DIR": "/xcode",
         "TOOLCHAINS": "org.swift.58", "MACOSX_DEPLOYMENT_TARGET":
         "13.0", "XPC_FLAGS": "0x1"},
        "/run/dir")
    assert env == {"PATH": "/x", "LANG": "ja_JP.UTF-8",
                   "HOME": "/real/home", "TMPDIR": "/t", "TEMP": "/t2",
                   "SDKROOT": "/sdk", "DEVELOPER_DIR": "/xcode",
                   "TOOLCHAINS": "org.swift.58",
                   "MACOSX_DEPLOYMENT_TARGET": "13.0"}
    # the parent carries none of the toolchain's names: the allowlist
    # alone answers
    assert ocr.build_compile_env({"PATH": "/x", "SECRET_TOKEN": "s"},
                                 "/run/dir") == {"PATH": "/x"}
    # the probed developer directory answers DEVELOPER_DIR where the
    # parent carries none (the toolchain seat and the shim both read
    # it), and the parent's own answer is never overridden
    assert ocr.build_compile_env({"PATH": "/x"}, "/run/dir",
                                 "/Applications/Xcode.app/Contents"
                                 "/Developer") == {
        "PATH": "/x", "DEVELOPER_DIR":
        "/Applications/Xcode.app/Contents/Developer"}
    assert ocr.build_compile_env(
        {"PATH": "/x", "DEVELOPER_DIR": "/chosen"}, "/run/dir",
        "/probed") == {"PATH": "/x", "DEVELOPER_DIR": "/chosen"}
    # the plain allowlist stays as it was
    assert ocr.build_env({"PATH": "/x", "HOME": "/h"}, False, "/r") \
        == {"PATH": "/x"}


def test_oc_t07c_swift_compiler_seats(tmp_path):
    # the resolve answers the first seat that is a file, in the list's
    # own order; a seat that is not there hands the compile to the
    # next one - the macos-15 release runner's Xcode ships no usr/bin
    # seat, so there the toolchain seat or the system shim carries it.
    # A seat that sits but does not run dies at the spawn, and the
    # runner turns that into the fallback (OC-T20e).
    missing = tmp_path / "nowhere" / "swiftc"
    toolchain = (tmp_path / "Developer" / "Toolchains"
                 / "XcodeDefault.xctoolchain" / "usr" / "bin"
                 / "swiftc")
    toolchain.parent.mkdir(parents=True)
    toolchain.write_text("#!/bin/sh\n", encoding="utf-8")
    assert ocr.resolve_swift_compiler(
        [str(missing), str(toolchain)]) == str(toolchain)
    primary = tmp_path / "Developer" / "usr" / "bin" / "swiftc"
    primary.parent.mkdir(parents=True)
    primary.write_text("#!/bin/sh\n", encoding="utf-8")
    assert ocr.resolve_swift_compiler(
        [str(primary), str(toolchain)]) == str(primary)
    # a directory in the seat list is no compiler either
    assert ocr.resolve_swift_compiler(
        [str(primary.parent), str(toolchain)]) == str(toolchain)
    # the real-seat list the compile walks: every seat that is a file,
    # in the list's own order, directories and misses dropped
    assert ocr.real_swift_seats(
        [str(missing), str(primary), str(primary.parent),
         str(toolchain), None]) == [str(primary), str(toolchain)]
    assert ocr.real_swift_seats([None, "", str(missing)]) == []


# ---------------------------------------------------------------------------
# OC-T08: the input gates - the closed words answer before the OS is
# ever asked (the runner runs with the spawn step booby-trapped)
# ---------------------------------------------------------------------------

def _two_page_pdf(tmp_path):
    """A real two-page PDF built with pypdf: the gates' healthy input."""
    from pypdf import PdfWriter
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_blank_page(width=612, height=792)
    path = tmp_path / "plain.pdf"
    with open(path, "wb") as handle:
        writer.write(handle)
    return path


def test_oc_t08_input_gates(tmp_path, monkeypatch):
    _no_spawn(monkeypatch)
    # the unsupported system answers before anything else
    job = {"op": "raster", "src": str(tmp_path / "a.pdf"),
           "out_dir": str(tmp_path), "ranges_text": "1", "dpi": 150}
    result = ocr.OcrRunner(job, system="Linux").run()
    assert result["word"] == "os_unsupported"
    assert result["route"] is None
    # the encrypted and the unreadable PDFs, from the pdf module's own
    # vocabulary
    from pypdf import PdfWriter
    encrypted = tmp_path / "enc.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.encrypt("secret")
    with open(encrypted, "wb") as handle:
        writer.write(handle)
    job = {"op": "raster", "src": str(encrypted), "out_dir": str(tmp_path),
           "ranges_text": "1", "dpi": 150}
    assert ocr.OcrRunner(job, system="Darwin").run()["word"] == \
        "encrypted"
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf at all")
    job = {"op": "raster", "src": str(broken), "out_dir": str(tmp_path),
           "ranges_text": "1", "dpi": 150}
    assert ocr.OcrRunner(job, system="Darwin").run()["word"] == \
        "unreadable"
    # the range words ride the pdf module's parser and vocabulary
    src = _two_page_pdf(tmp_path)
    for text, word in (("x", "range_syntax"), ("", "range_empty"),
                       ("9", "range_out_of_bounds")):
        job = {"op": "raster", "src": str(src), "out_dir": str(tmp_path),
               "ranges_text": text, "dpi": 150}
        assert ocr.OcrRunner(job, system="Darwin").run()["word"] == word, \
            text
    # an output name that already exists stops the run before anything
    # is written (both operations, both input shapes)
    (tmp_path / "plain_p001.png").write_bytes(b"x")
    job = {"op": "raster", "src": str(src), "out_dir": str(tmp_path),
           "ranges_text": "1", "dpi": 150}
    assert ocr.OcrRunner(job, system="Darwin").run()["word"] == "exists"
    (tmp_path / "plain_p001.png").unlink()
    (tmp_path / "plain_p001.txt").write_bytes(b"x")
    job = {"op": "ocr", "src": str(src), "out_dir": str(tmp_path),
           "ranges_text": "1", "language": "en-US"}
    assert ocr.OcrRunner(job, system="Darwin").run()["word"] == "exists"
    (tmp_path / "plain_p001.txt").unlink()
    (tmp_path / "photo.txt").write_bytes(b"x")
    image = tmp_path / "photo.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    job = {"op": "ocr", "src": str(image), "out_dir": str(tmp_path),
           "language": "en-US"}
    assert ocr.OcrRunner(job, system="Windows").run()["word"] == "exists"
    (tmp_path / "photo.txt").unlink()
    # the OCR run carries no language: the closed word answers
    job = {"op": "ocr", "src": str(image), "out_dir": str(tmp_path),
           "language": None}
    assert ocr.OcrRunner(job, system="Darwin").run()["word"] == \
        "language_missing"


def test_oc_t08b_image_too_large_gate(tmp_path, monkeypatch):
    """The Windows engine's own image limit, checked before any call
    from the PDF pages' point sizes: over the limit the closed word
    answers, under it the run reaches the booby-trapped call, and the
    macOS route carries no such gate at all."""
    _no_spawn(monkeypatch)
    from pypdf import PdfWriter
    # 90 x 90 inches: 150 dpi carries 13500 pixels - over the limit
    big = tmp_path / "big.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=6480, height=6480)
    with open(big, "wb") as handle:
        writer.write(handle)
    job = {"op": "ocr", "src": str(big), "out_dir": str(tmp_path),
           "ranges_text": "1", "language": "en-US"}
    assert ocr.OcrRunner(job, system="Windows").run()["word"] == \
        "image_too_large"
    # 20 x 20 inches: 150 dpi carries 3000 pixels - the gate does not
    # fire, so the run reaches the booby-trapped OS call
    small = tmp_path / "small.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=1440, height=1440)
    with open(small, "wb") as handle:
        writer.write(handle)
    job = {"op": "ocr", "src": str(small), "out_dir": str(tmp_path),
           "ranges_text": "1", "language": "en-US"}
    with pytest.raises(AssertionError):
        ocr.OcrRunner(job, system="Windows").run()
    # the macOS route carries no such gate: the same big page reaches
    # the booby-trapped call there too
    job = {"op": "ocr", "src": str(big), "out_dir": str(tmp_path),
           "ranges_text": "1", "language": "en-US"}
    with pytest.raises(AssertionError):
        ocr.OcrRunner(job, system="Darwin").run()


# ---------------------------------------------------------------------------
# OC-T09: the budget and the stop - the failed word with no process
# left behind (never a timing verdict)
# ---------------------------------------------------------------------------

_SLEEP_CODE = (
    "import os, sys, time\n"
    "open(sys.argv[1], 'w').write(str(os.getpid()))\n"
    "time.sleep(600)\n"
)


def _sleep_argv_stub(monkeypatch, pid_file):
    """The runner's raster plan rides a stub: one process that writes
    its own pid and sleeps - the budget and the stop then have a real
    tree to end."""
    def fake_raster_argv(_system, _script, _src, _png, _page, _dpi,
                         _status):
        return [sys.executable, "-c", _SLEEP_CODE, str(pid_file)]
    monkeypatch.setattr(ocr, "raster_argv", fake_raster_argv)


def test_oc_t09_timeout_kills_the_tree(tmp_path, monkeypatch):
    _sleep_argv_stub(monkeypatch, tmp_path / "pid.txt")
    src = _two_page_pdf(tmp_path)
    job = {"op": "raster", "src": str(src), "out_dir": str(tmp_path),
           "ranges_text": "1", "dpi": 150}
    runner = ocr.OcrRunner(job, system="Darwin", timeout_s=2)
    result = runner.run()
    assert result["word"] == "failed"
    assert not list(tmp_path.glob("a_p*.png"))  # nothing was written
    assert _process_gone(int((tmp_path / "pid.txt").read_text()))


def test_oc_t09b_manual_stop_kills_the_tree(tmp_path, monkeypatch):
    _sleep_argv_stub(monkeypatch, tmp_path / "pid.txt")
    src = _two_page_pdf(tmp_path)
    job = {"op": "raster", "src": str(src), "out_dir": str(tmp_path),
           "ranges_text": "1", "dpi": 150}
    runner = ocr.OcrRunner(job, system="Darwin", timeout_s=60)
    box = {}

    def work():
        box["res"] = runner.run()

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    deadline = time.time() + 15
    while time.time() < deadline and runner._popen is None:
        time.sleep(0.05)
    assert runner._popen is not None
    runner.kill()
    thread.join(timeout=30)
    assert box["res"]["word"] == "failed"
    assert _process_gone(int((tmp_path / "pid.txt").read_text()))


def test_oc_t09c_kill_without_getpgid(monkeypatch):
    """The kill never depends on the process group where the OS does
    not carry it: on Windows ``os.getpgid`` does not exist and the
    direct child ends instead - nothing raises (the 2.31.0 CI finding:
    the stop test died in AttributeError behind the group kill)."""
    class _FakePopen:
        def __init__(self):
            self.pid = 4242
            self.killed = False

        def poll(self):
            return None  # alive

        def kill(self):
            self.killed = True

    def boom(_group):
        raise AssertionError("the group kill rode the missing getpgid")

    if hasattr(os, "getpgid"):
        monkeypatch.delattr(os, "getpgid")
    monkeypatch.setattr(os, "killpg", boom, raising=False)
    fake = _FakePopen()
    ocr._kill_tree(fake, False)
    assert fake.killed


def test_oc_t09d_stop_kill_rides_the_running_os(monkeypatch):
    """The stop's kill rides the running OS the spawn rode, never the
    job's own system: a Darwin job stopped on the Windows runner dies
    with the tree walk and a Windows job stopped on a POSIX runner
    with the group kill (the plans stay the job's, the kill does
    not)."""
    seen = {}

    def fake_kill_tree(popen, windows):
        seen["windows"] = windows

    monkeypatch.setattr(ocr, "_kill_tree", fake_kill_tree)
    for system in ("Darwin", "Windows"):
        runner = ocr.OcrRunner(
            {"op": "raster", "src": "x", "out_dir": "y"}, system=system)
        runner._popen = object()
        runner.kill()
        assert seen["windows"] == sys.platform.startswith("win")
        assert runner._stopped_now()
        assert runner._popen is None


# ---------------------------------------------------------------------------
# OC-T10..T11: the registration, the docs wording and the i18n
# completeness
# ---------------------------------------------------------------------------

def test_oc_t10_registration_and_docs():
    import sieve_tray_gui as gui
    assert len(gui.PAGE_DEFS) == 34
    pages = [d for d in gui.PAGE_DEFS if d["kind"] == "page"]
    heads = [d for d in gui.PAGE_DEFS if d["kind"] == "head"]
    assert len(pages) == 28 and len(heads) == 6
    keys = [d["key"] for d in gui.PAGE_DEFS]
    assert keys[keys.index("pdf") + 1] == "ocr"
    assert keys[keys.index("ocr") + 1] == "grp_notes"
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "ocr")
    assert d["name_key"] == "ocr_tab" and d["tip_key"] == "ocr_tip"
    assert d["folder_input"] is False
    assert d["file_exts"] == ocr.OCR_FILE_EXTS
    assert d["file_delivers"] is False
    # the card: the page rides the tidy card after the tidy-PDF page
    assert dict(gui.START_CARDS)["start_card_tidy"] == \
        ("rename", "clean", "normalize", "pdf", "ocr")
    # the drop lanes: a PDF and a PNG open the page, a folder and a
    # .txt never match it
    import tempfile
    folder = Path(tempfile.mkdtemp()) / "ocr-drop"
    folder.mkdir()
    pdf_file = folder / "doc.pdf"
    pdf_file.write_bytes(b"")
    png_file = folder / "pic.png"
    png_file.write_bytes(b"")
    txt_file = folder / "note.txt"
    txt_file.write_bytes(b"")
    cands = gui.drop_candidates([pdf_file])
    assert ("ocr", "open", "all") in cands
    assert ("ocr", "open", "all") in gui.drop_candidates([png_file])
    assert all(c[0] != "ocr" for c in gui.drop_candidates([folder]))
    assert all(c[0] != "ocr" for c in gui.drop_candidates([txt_file]))
    # the page-registry wording stays in step with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "34 行（ページ 28 + 見出し 6）" in registry
    assert "`ocr` は `grp_tidy` の見出しの下" in registry
    assert "`pdf` の後に 1 行足る" in registry


def test_oc_t11_i18n_completeness():
    from sieve_tray_i18n import STRINGS
    for lang in ("en", "ja"):
        for word in ocr.result_words():
            key = "ocr_word_" + word
            assert tr(lang, key) != key, (lang, key)
        for route in ocr.ROUTE_WORDS:
            key = ocr.route_display_key(route)
            assert key in STRINGS[lang], (lang, key)
        for key in ("ocr_tab", "ocr_tip", "ocr_desc", "ocr_op_label",
                    "ocr_op_raster", "ocr_op_text", "ocr_input_label",
                    "ocr_input_pick", "ocr_input_clear", "ocr_output_label",
                    "ocr_output_pick", "ocr_ranges_label", "ocr_dpi_label",
                    "ocr_lang_label", "ocr_lang_refresh", "ocr_run",
                    "ocr_stop", "ocr_need_input", "ocr_need_output",
                    "ocr_need_language", "ocr_col_page", "ocr_col_dims",
                    "ocr_col_chars", "ocr_col_sha256",
                    "ocr_notice_os_unsupported",
                    "ocr_notice_language_missing",
                    "ocr_notice_windows_ja", "ocr_filter_pdf",
                    "ocr_filter_any"):
            assert tr(lang, key) != key, (lang, key)


# ---------------------------------------------------------------------------
# OC-T12..T15: the GUI - the real page, the real clicks
# ---------------------------------------------------------------------------

def test_oc_t12_linux_shape_disables_the_page():
    _require_qt()
    from sieve_tray_gui import OcrPage
    page = OcrPage("en", system="Linux")
    try:
        assert page.route == "os_unsupported"
        assert not page.ocr_run_button.isEnabled()
        assert not page.ocr_output_pick_button.isEnabled()
        assert not page.ocr_lang_refresh_button.isEnabled()
        assert page.ocr_notice_label.text() == tr(
            "en", "ocr_notice_os_unsupported")
    finally:
        page.deleteLater()


def test_oc_t13_gui_operation_toggle():
    _require_qt()
    from sieve_tray_gui import OcrPage
    page = OcrPage("ja", system="Darwin")
    try:
        # the raster shape: the ranges and the dpi, the dims column
        assert page.ocr_panels.currentIndex() == 0
        assert page.ocr_result_table.horizontalHeaderItem(1).text() == \
            tr("ja", "ocr_col_dims")
        assert page.ocr_dpi_combo.currentData() == 150
        # the OCR shape: the language panel and the chars column
        page.ocr_op_combo.setCurrentIndex(1)
        assert page.ocr_panels.currentIndex() == 1
        assert page.ocr_result_table.horizontalHeaderItem(1).text() == \
            tr("ja", "ocr_col_chars")
        page.ocr_op_combo.setCurrentIndex(0)
        assert page.ocr_result_table.horizontalHeaderItem(1).text() == \
            tr("ja", "ocr_col_dims")
        # the page ranges ride one shared row above both panels: the
        # written text survives the operation switch
        page.ocr_ranges_edit.setText("1-2")
        page.ocr_op_combo.setCurrentIndex(1)
        assert page.ocr_ranges_edit.text() == "1-2"
    finally:
        page.deleteLater()


class _FakeRunner:
    """The runner stand-in: the canned result answers the run, the
    kill flag records the stop."""

    def __init__(self, result, release=None):
        self.result = result
        self.release = release
        self.killed = False

    def run(self):
        if self.release is not None:
            self.release.wait(timeout=30)
        return self.result

    def kill(self):
        self.killed = True
        if self.release is not None:
            self.release.set()


def test_oc_t14_gui_language_refresh_and_run(tmp_path, monkeypatch):
    _require_qt()
    from sieve_tray_gui import OcrPage
    listing = {"ok": True, "languages": ["en-US"], "route": "winrt",
               "max_dimension": 10000}
    monkeypatch.setattr(ocr, "list_languages",
                        lambda *a, **kw: dict(listing))
    page = OcrPage("en", system="Windows")
    try:
        page.show()
        _click(QApplication.instance(), page.ocr_lang_refresh_button)
        assert _pump(lambda: page.ocr_lang_combo.count() == 1)
        assert page.ocr_lang_combo.currentData() == "en-US"
        # the Japanese pick's notice: the reason, and the Windows
        # one-line guidance with it
        notice = page.ocr_notice_label.text()
        assert tr("en", "ocr_notice_language_missing") in notice
        assert tr("en", "ocr_notice_windows_ja") in notice
        # the run: the fake runner answers the rows, the table shows
        # them and the status line carries the route, the OS version
        # and the language
        result = {"word": None, "route": "winrt",
                  "system_version": "Windows 11 (10.0)", "language":
                  "en-US",
                  "rows": [{"page": 1, "chars": 11,
                            "file": "a_p001.txt", "sha256": "ab" * 32}]}
        monkeypatch.setattr(
            ocr, "OcrRunner",
            lambda job, system=None: _FakeRunner(dict(result)))
        page.ocr_output_edit.setText(str(tmp_path))
        page.ocr_input_edit.setText(str(tmp_path / "a.pdf"))
        page.ocr_op_combo.setCurrentIndex(1)
        _click(QApplication.instance(), page.ocr_run_button)
        assert _pump(lambda: page.ocr_result_table.rowCount() == 1
                     and page.ocr_run_button.isEnabled())
        assert page.ocr_result_table.item(0, 1).text() == "11"
        assert page.ocr_result_table.item(0, 0).text() == "1"
        assert "winrt" in page.ocr_status_label.text()
        # the refusal word shows its sentence and no rows
        monkeypatch.setattr(
            ocr, "OcrRunner",
            lambda job, system=None: _FakeRunner({"word": "exists",
                                                  "rows": []}))
        _click(QApplication.instance(), page.ocr_run_button)
        assert _pump(lambda: tr("en", "ocr_word_exists")
                     == page.ocr_notice_label.text())
    finally:
        # the run and the language fetch each carry a thread: the
        # close-time wind-down joins them before the reclaim's flush
        # deletes the page (a flush that meets a live QThread child
        # aborts the whole pytest process)
        page.shutdown_thread()
        page.deleteLater()


def test_oc_t15_gui_stop_click(monkeypatch):
    _require_qt()
    from sieve_tray_gui import OcrPage
    release = threading.Event()
    runner = _FakeRunner({"word": "failed", "rows": []}, release=release)
    monkeypatch.setattr(ocr, "OcrRunner",
                        lambda job, system=None: runner)
    page = OcrPage("en", system="Darwin")
    try:
        page.show()
        page.ocr_output_edit.setText("/out")
        page.ocr_input_edit.setText("/in.pdf")
        _click(QApplication.instance(), page.ocr_run_button)
        assert _pump(lambda: page.ocr_stop_button.isEnabled())
        _click(QApplication.instance(), page.ocr_stop_button)
        assert _pump(lambda: not page.ocr_stop_button.isEnabled()
                     and page.ocr_run_button.isEnabled())
        assert runner.killed
        assert page.ocr_notice_label.text() == tr("en", "ocr_word_failed")
    finally:
        page.shutdown_thread()
        page.deleteLater()


# ---------------------------------------------------------------------------
# OC-T16: the wheel smoke - the pure layer rides the installed wheel
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """
import json
import sieve_tray, sieve_tray_ocr as ocr
print("VERSION" + sieve_tray.__version__)
print(json.dumps({
    "support": [ocr.ocr_support("Darwin"), ocr.ocr_support("Windows"),
                ocr.ocr_support("Linux")],
    "name": [ocr.page_png_name("a", 3), ocr.page_txt_name("a", 3)],
    "dims": [ocr.raster_dimensions(150, 612, 792),
             ocr.raster_dimensions(75, 612, 792)],
    "pick": ocr.pick_language("ja", ["en-US", "ja-JP"]),
    "chars": ocr.text_chars("SIEVE 2026\\n"),
    "words": list(ocr.result_words()),
    "routes": list(ocr.ROUTE_WORDS),
    "exts": sorted(ocr.OCR_FILE_EXTS),
    "swift": "VNRecognizeTextRequest" in ocr.SWIFT_OCR_SOURCE,
    "stem": ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE)
             == ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE),
}))
"""


def test_oc_t16_wheel_smoke(tmp_path):
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    venv_dir = tmp_path / "venv"
    venv.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if not _windows()
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the ocr layer rides the pdf module's parser, so the smoke venv
    # carries pypdf too (no other third-party module is involved)
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", "pypdf"],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = subprocess.run(
        [str(py), "-c", SMOKE_SCRIPT],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    version_line, payload_line = proc.stdout.strip().splitlines()
    assert version_line == "VERSION" + sieve_tray.__version__
    out = json.loads(payload_line)
    assert out["support"] == ["vision-swift", "winrt", "os_unsupported"]
    assert out["name"] == ["a_p003.png", "a_p003.txt"]
    assert out["dims"] == [[1275, 1650], [638, 825]]
    assert out["pick"] == "ja-JP"
    assert out["chars"] == 11
    assert out["words"] == ["os_unsupported", "runtime_missing",
                            "language_missing", "image_too_large",
                            "encrypted", "unreadable", "exists",
                            "failed"]
    assert out["routes"] == ["vision-swift", "vision-jxa", "winrt"]
    assert out["exts"] == [".jpeg", ".jpg", ".pdf", ".png"]
    # the compiled Vision helper's source rides the installed wheel
    assert out["swift"] is True
    assert out["stem"] is True


# ---------------------------------------------------------------------------
# OC-T17..T19: the real OS verifications - the runners that carry a
# route.  The image-only PDF is built inside the test; the recognized
# strings are compared whole after the strip; the time a call takes is
# never a verdict.
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    ocr.ocr_support(platform.system()) == "os_unsupported",
    reason="this OS carries no standard raster or OCR route")
def test_oc_t17_real_raster(tmp_path):
    import ocr_test_pdf
    src = ocr_test_pdf.build_test_pdf(str(tmp_path / "sieve.pdf"))
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    job = {"op": "raster", "src": str(src), "out_dir": str(out_dir),
           "ranges_text": "1-2", "dpi": 150}
    result = ocr.OcrRunner(job, timeout_s=60).run()
    assert result["word"] is None, result["word"]
    # the raster rides the JXA script on macOS in both route shapes
    # (the compiled helper only OCRs), the WinRT path on Windows
    expected_route = "vision-jxa" if platform.system() == "Darwin" \
        else ocr.ocr_support(platform.system())
    assert result["route"] == expected_route
    rows = result["rows"]
    assert [row["page"] for row in rows] == [1, 2]
    assert [row["file"] for row in rows] == ["sieve_p001.png",
                                             "sieve_p002.png"]
    for row in rows:
        # the measured dimensions answer the design value from the
        # PDF's own point sizes
        expected = ocr.raster_dimensions(150, 612, 792)
        assert row["dims"] == list(expected), row["dims"]
        target = out_dir / row["file"]
        head = target.read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", head[16:24])
        assert [width, height] == list(expected)
    # the same call writes the same bytes
    job["out_dir"] = str(tmp_path / "again")
    (tmp_path / "again").mkdir()
    again = ocr.OcrRunner(job, timeout_s=60).run()
    assert again["word"] is None
    for row, other in zip(rows, again["rows"]):
        assert row["sha256"] == other["sha256"], row["file"]


@pytest.mark.skipif(
    ocr.ocr_support(platform.system()) == "os_unsupported",
    reason="this OS carries no standard raster or OCR route")
def test_oc_t18_real_language_list():
    listing = ocr.list_languages(timeout_s=60)
    assert listing["ok"] is True, listing
    assert listing["route"] == ocr.ocr_support(platform.system())
    assert listing["languages"], "the OS lists no recognition language"


def _swift_route_diagnosis(tmp_path):
    """The compile's own measured facts, for the route failure's
    message: the probe's developer directory, every seat's presence,
    the compile env's own names (the values stay out - the env carries
    nothing the runner owes a stranger), every real seat's version,
    and one compile per real seat under the compile env with the
    captured stderr.  The diagnosis never raises - a route failure's
    message must not become a crash of its own (the measured
    macos-15 failure died exactly here, on the version spawn of a seat
    that is not there) - so every OS ask rides its own try.  Only the
    failure reads this, so the green runs never pay for the extra
    compiles."""
    facts = {"seats": {}}
    try:
        devdir = ocr.probe_swift_compiler(os.environ, 60)
    except OSError as error:
        facts["probe"] = repr(error)
        devdir = None
    facts["devdir"] = devdir
    facts["compile_env"] = sorted(
        ocr.build_compile_env(os.environ, str(tmp_path), devdir))
    seats = ocr.real_swift_seats(
        ocr.swiftc_compiler_candidates(devdir))
    facts["candidates"] = ocr.swiftc_compiler_candidates(devdir)
    for seat in seats:
        facts["seats"][seat] = Path(seat).is_file()
    facts["compiler"] = ocr.resolve_swift_compiler(
        ocr.swiftc_compiler_candidates(devdir))
    cache = tmp_path / "diagnosis"
    cache.mkdir(parents=True, exist_ok=True)
    source = cache / ocr.SWIFT_SOURCE_NAME
    source.write_text(ocr.SWIFT_OCR_SOURCE, encoding="utf-8",
                      newline="\n")
    building = cache / (ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE)
                        + ".building")
    for seat in seats:
        seat_facts = {}
        try:
            version = subprocess.run([seat, "--version"],
                                     capture_output=True,
                                     errors="replace", text=True,
                                     stdin=subprocess.DEVNULL,
                                     timeout=60)
            seat_facts["version"] = (version.stdout or version.stderr
                                     or "").strip()
        except OSError as error:
            seat_facts["version"] = "spawn failed: %r" % error
            facts["seats"][seat] = seat_facts
            continue
        try:
            building.unlink()
        except OSError:
            pass
        try:
            proc = subprocess.run(
                ocr.swiftc_argv(seat, source, building),
                env=ocr.build_compile_env(os.environ, str(cache),
                                          devdir),
                capture_output=True, errors="replace", text=True,
                stdin=subprocess.DEVNULL, timeout=60)
        except OSError as error:
            seat_facts["compile"] = "spawn failed: %r" % error
            facts["seats"][seat] = seat_facts
            continue
        seat_facts["returncode"] = proc.returncode
        seat_facts["binary_written"] = building.exists()
        seat_facts["stderr"] = (proc.stderr or "").strip()[-500:]
        facts["seats"][seat] = seat_facts
    return facts


@pytest.mark.skipif(
    ocr.ocr_support(platform.system()) == "os_unsupported",
    reason="this OS carries no standard raster or OCR route")
def test_oc_t19_real_ocr_strings(tmp_path):
    import ocr_test_pdf
    from sieve_tray_i18n import tr as _tr  # noqa: F401 - the words
    src = ocr_test_pdf.build_test_pdf(str(tmp_path / "sieve.pdf"))
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    # the language list decides what the ja page can answer on this OS
    listing = ocr.list_languages(timeout_s=60)
    ja_tag = ocr.pick_language("ja", listing.get("languages") or [])
    en_tag = ocr.pick_language("en", listing.get("languages") or [])
    assert en_tag != "language_missing", listing
    # page one: the Latin string, in English - on macOS the ride is
    # the compiled Vision helper, so the route word is the design one
    job = {"op": "ocr", "src": str(src), "out_dir": str(out_dir),
           "ranges_text": "1", "language": en_tag}
    result = ocr.OcrRunner(job, timeout_s=60,
                           cache_dir=str(tmp_path / "cache")).run()
    assert result["word"] is None, result["word"]
    if result["route"] != ocr.ocr_support(platform.system()):
        # the facts ride the live stderr stream first, the assert's
        # own message second: the runner's later aborts have already
        # buried the FAILURES summary once (run 49788536364), and the
        # live stream survives that burying
        facts = json.dumps(_swift_route_diagnosis(tmp_path))
        print("OC-T19 route facts: %s" % facts,
              file=sys.__stderr__, flush=True)
        raise AssertionError(
            "route %s fell back; the compile's facts: %s"
            % (result["route"], facts))
    row = result["rows"][0]
    assert row["file"] == "sieve_p001.txt"
    text = (out_dir / "sieve_p001.txt").read_text(encoding="utf-8")
    assert _strip(text) == "SIEVE 2026"
    assert row["chars"] == ocr.text_chars(text)
    # page two: the Japanese string where the OS carries the language
    # and the compiler is there (the final gate of the macOS route),
    # the closed word where either is missing
    job = {"op": "ocr", "src": str(src), "out_dir": str(out_dir),
           "ranges_text": "2", "language":
           ja_tag if ja_tag != "language_missing" else "ja-JP"}
    result = ocr.OcrRunner(job, timeout_s=60,
                           cache_dir=str(tmp_path / "cache")).run()
    if ja_tag == "language_missing":
        assert result["word"] == "language_missing", result
        assert not list(out_dir.glob("sieve_p002.txt"))
        return
    assert result["word"] is None, result["word"]
    text = (out_dir / "sieve_p002.txt").read_text(encoding="utf-8")
    assert _strip(text) == ocr_test_pdf.STR_PAGE2, repr(text)
    assert result["rows"][0]["chars"] == ocr.text_chars(text)


@pytest.mark.skipif(
    ocr.ocr_support(platform.system()) != "winrt",
    reason="the image limit is the Windows engine's own")
def test_oc_t19b_real_image_too_large(tmp_path):
    from PIL import Image
    wide = tmp_path / "wide.png"
    Image.new("RGB", (ocr.WINDOWS_MAX_IMAGE_DIMENSION + 1, 8),
              "white").save(wide)
    job = {"op": "ocr", "src": str(wide), "out_dir": str(tmp_path),
           "language": "en-US"}
    result = ocr.OcrRunner(job, timeout_s=60).run()
    assert result["word"] == "image_too_large", result


@pytest.mark.skipif(
    ocr.ocr_support(platform.system()) == "os_unsupported",
    reason="this OS carries no standard raster or OCR route")
def test_oc_t19c_real_image_ocr(tmp_path):
    import ocr_test_pdf
    image = tmp_path / "photo.png"
    ocr_test_pdf.draw_page((1275, 1650), ocr_test_pdf.STR_PAGE1,
                           ocr_test_pdf.pick_font(
                               ocr_test_pdf.LATIN_FONTS,
                               ocr_test_pdf.STR_PAGE1)).save(
        image, "PNG")
    listing = ocr.list_languages(timeout_s=60)
    en_tag = ocr.pick_language("en", listing.get("languages") or [])
    assert en_tag != "language_missing", listing
    job = {"op": "ocr", "src": str(image), "out_dir": str(tmp_path),
           "language": en_tag}
    result = ocr.OcrRunner(job, timeout_s=60,
                           cache_dir=str(tmp_path / "cache")).run()
    assert result["word"] is None, result["word"]
    row = result["rows"][0]
    assert row["page"] is None
    assert row["file"] == "photo.txt"
    text = (tmp_path / "photo.txt").read_text(encoding="utf-8")
    assert _strip(text) == "SIEVE 2026"


# ---------------------------------------------------------------------------
# OC-T20: the macOS route resolution - the compiled Vision helper, the
# JXA fallback and the cache, decided before any page call
# ---------------------------------------------------------------------------

def test_oc_t20_fallback_without_compiler(tmp_path, monkeypatch):
    """No compiler: the JXA fallback carries the gate - the
    non-English language says runtime_missing before any page call,
    the English one passes the gate and reaches the OS calls."""
    _no_spawn(monkeypatch)
    monkeypatch.setattr(ocr, "probe_swift_compiler",
                        lambda *a, **k: None)
    src = _two_page_pdf(tmp_path)
    job = {"op": "ocr", "src": str(src), "out_dir": str(tmp_path),
           "ranges_text": "1", "language": "ja-JP"}
    result = ocr.OcrRunner(job, system="Darwin",
                           cache_dir=str(tmp_path / "cache")).run()
    assert result["word"] == "runtime_missing"
    assert result["route"] == "vision-jxa"
    assert not list(tmp_path.glob("plain_p001.txt"))
    job["language"] = "en-US"
    with pytest.raises(AssertionError):
        ocr.OcrRunner(job, system="Darwin",
                      cache_dir=str(tmp_path / "cache")).run()


def test_oc_t20b_compile_failure_falls_back(tmp_path, monkeypatch):
    """A compiler that fails to produce the binary is the fallback's
    shape too: the probe finds swiftc, the compile dies on the budget
    or answers without the binary, and the non-English language says
    runtime_missing with nothing written."""
    _no_spawn(monkeypatch)
    cache = tmp_path / "cache"
    dev = tmp_path / "dev"
    (dev / "usr" / "bin").mkdir(parents=True)
    (dev / "usr" / "bin" / "swiftc").write_text("")
    monkeypatch.setattr(ocr, "probe_swift_compiler",
                        lambda *a, **k: str(dev))
    for outcome in ("timeout", "ok"):
        monkeypatch.setattr(ocr, "_run_call",
                            lambda *a, _o=outcome, **k: _o)
        job = {"op": "ocr", "src": str(_two_page_pdf(tmp_path)),
               "out_dir": str(tmp_path), "ranges_text": "1",
               "language": "ja-JP"}
        result = ocr.OcrRunner(job, system="Darwin",
                               cache_dir=str(cache)).run()
        assert result["word"] == "runtime_missing"
        assert result["route"] == "vision-jxa"
        assert not list(cache.glob("*.building"))
        assert not list(tmp_path.glob("plain_p001.txt"))


def test_oc_t20c_swift_route_and_cache(tmp_path, monkeypatch):
    """The compiled helper rides the whole OCR run: the compile lands
    in the cache folder keyed by the source's sha256, the route says
    vision-swift, the row counts the written file, and the second run
    answers from the cache without a second probe or compile."""
    cache = tmp_path / "cache"
    dev = tmp_path / "dev"
    (dev / "usr" / "bin").mkdir(parents=True)
    (dev / "usr" / "bin" / "swiftc").write_text("")
    probe_calls = []
    monkeypatch.setattr(ocr, "probe_swift_compiler",
                        lambda *a, **k: probe_calls.append(1)
                        or str(dev))
    calls = []

    def fake_run_call(argv, env, timeout_s, runner=None):
        calls.append(argv)
        if argv[0].endswith("swiftc"):
            Path(argv[-1]).write_bytes(b"mach-o")
            return "ok"
        if "sieve-ocr-" in Path(argv[0]).name:
            Path(argv[3]).write_text("SIEVE 2026\n", encoding="utf-8")
            Path(argv[4]).write_text('{"ok":true}\n', encoding="utf-8")
            return "ok"
        # the raster call: the status rides last
        Path(argv[-1]).write_text(
            '{"ok":true,"width":8,"height":8}\n', encoding="utf-8")
        return "ok"

    monkeypatch.setattr(ocr, "_run_call", fake_run_call)
    job = {"op": "ocr", "src": str(_two_page_pdf(tmp_path)),
           "out_dir": str(tmp_path), "ranges_text": "1",
           "language": "ja-JP"}
    result = ocr.OcrRunner(job, system="Darwin",
                           cache_dir=str(cache)).run()
    assert result["word"] is None
    assert result["route"] == "vision-swift"
    assert result["rows"][0]["file"] == "plain_p001.txt"
    assert result["rows"][0]["chars"] == 11
    text = (tmp_path / "plain_p001.txt").read_text(encoding="utf-8")
    assert text == "SIEVE 2026\n"
    # the cache carries the source and the sha256-keyed binary
    assert (cache / ocr.SWIFT_SOURCE_NAME).read_text(
        encoding="utf-8") == ocr.SWIFT_OCR_SOURCE
    assert (cache / ocr.swift_binary_stem(
        ocr.SWIFT_OCR_SOURCE)).exists()
    # the reuse: the second run answers without a probe or a compile
    probe_calls.clear()
    calls.clear()
    job["out_dir"] = str(tmp_path / "again")
    (tmp_path / "again").mkdir()
    again = ocr.OcrRunner(job, system="Darwin",
                          cache_dir=str(cache)).run()
    assert again["word"] is None
    assert again["route"] == "vision-swift"
    assert probe_calls == []
    assert all("swiftc" not in Path(argv[0]).name for argv in calls)


def test_oc_t20d_swift_cache_key():
    """The binary name carries the source's sha256 in full: the same
    source answers the same stem, a changed source its own."""
    import re
    stem = ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE)
    assert re.fullmatch(r"sieve-ocr-[0-9a-f]{64}", stem)
    assert ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE) == stem
    assert ocr.swift_binary_stem(ocr.SWIFT_OCR_SOURCE + " ") != stem


def test_oc_t20e_compile_spawn_failure_falls_back(tmp_path,
                                                  monkeypatch):
    """The compile's own spawn dying - the seat gone between the
    check and the spawn, FileNotFoundError and its OSError kin - is
    the fallback's shape too: no traceback leaves the runner, the
    non-English language says runtime_missing with nothing written
    and the route word stays the closed fallback one."""
    _no_spawn(monkeypatch)
    cache = tmp_path / "cache"
    dev = tmp_path / "dev"
    (dev / "usr" / "bin").mkdir(parents=True)
    (dev / "usr" / "bin" / "swiftc").write_text("")
    monkeypatch.setattr(ocr, "probe_swift_compiler",
                        lambda *a, **k: str(dev))

    def spawn_dies(argv, _env, _timeout_s=None, runner=None):
        raise FileNotFoundError(2, "No such file or directory",
                                argv[0])

    monkeypatch.setattr(ocr, "_run_call", spawn_dies)
    job = {"op": "ocr", "src": str(_two_page_pdf(tmp_path)),
           "out_dir": str(tmp_path), "ranges_text": "1",
           "language": "ja-JP"}
    result = ocr.OcrRunner(job, system="Darwin",
                           cache_dir=str(cache)).run()
    assert result["word"] == "runtime_missing"
    assert result["route"] == "vision-jxa"
    assert not list(cache.glob("*.building"))
    assert not list(tmp_path.glob("plain_p001.txt"))


def test_oc_t20f_compile_walks_the_real_seats(tmp_path, monkeypatch):
    """The compile walks every real seat until one produces the
    binary: the first real seat answers without the binary (the
    measured macos-15 shape - the toolchain seat that is a file does
    not carry the compile the shim carries), and the next real seat
    carries the compile to the end.  A seat whose spawn dies hands
    the compile to the next seat the same way."""
    _no_spawn(monkeypatch)
    cache = tmp_path / "cache"
    dev = tmp_path / "dev"
    (dev / "usr" / "bin").mkdir(parents=True)
    (dev / "usr" / "bin" / "swiftc").write_text("")
    (dev / "Toolchains" / "XcodeDefault.xctoolchain" / "usr" / "bin"
     ).mkdir(parents=True)
    toolchain_seat = (dev / "Toolchains" / "XcodeDefault.xctoolchain"
                      / "usr" / "bin" / "swiftc")
    toolchain_seat.write_text("")
    shim = tmp_path / "shim" / "swiftc"
    shim.parent.mkdir(parents=True)
    shim.write_text("")
    monkeypatch.setattr(ocr, "probe_swift_compiler",
                        lambda *a, **k: str(dev))
    monkeypatch.setattr(ocr, "swiftc_compiler_candidates",
                        lambda devdir: [str(dev / "usr" / "bin"
                                          / "swiftc"),
                                        str(toolchain_seat),
                                        str(shim)])
    compiles = []

    def fake_run_call(argv, env, timeout_s=None, runner=None):
        if Path(argv[0]).name == "swiftc":
            compiles.append((argv[0], env.get("DEVELOPER_DIR")))
            if len(compiles) == 3:
                # the shim's own compile: the binary lands
                Path(argv[-1]).write_bytes(b"mach-o")
                return "ok"
            if len(compiles) == 2:
                raise FileNotFoundError(2, "No such file or directory",
                                        argv[0])
            # the first seat: a fine answer without the binary
            return "ok"
        if "sieve-ocr-" in Path(argv[0]).name:
            # the compiled helper's own call
            Path(argv[3]).write_text("SIEVE 2026\n", encoding="utf-8")
            Path(argv[4]).write_text('{"ok":true}\n', encoding="utf-8")
            return "ok"
        # the raster call: the status rides last
        Path(argv[-1]).write_text(
            '{"ok":true,"width":8,"height":8}\n', encoding="utf-8")
        return "ok"

    monkeypatch.setattr(ocr, "_run_call", fake_run_call)
    job = {"op": "ocr", "src": str(_two_page_pdf(tmp_path)),
           "out_dir": str(tmp_path), "ranges_text": "1",
           "language": "ja-JP"}
    result = ocr.OcrRunner(job, system="Darwin", env_base={"PATH": "/x"},
                           cache_dir=str(cache)).run()
    assert result["word"] is None
    assert result["route"] == "vision-swift"
    # three seats tried in the list's own order, the probed developer
    # directory riding the compile env of each
    assert [seat for seat, _devdir in compiles] == [
        str(dev / "usr" / "bin" / "swiftc"), str(toolchain_seat),
        str(shim)]
    assert all(_devdir == str(dev) for _seat, _devdir in compiles)
    assert (cache / ocr.swift_binary_stem(
        ocr.SWIFT_OCR_SOURCE)).exists()
    assert not list(cache.glob("*.building"))

