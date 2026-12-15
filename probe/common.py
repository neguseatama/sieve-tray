"""Shared helpers for the probe orchestrators: process runs, timing,
sha256, and the PNG header dimensions.  Standard library only."""

import hashlib
import struct
import subprocess
import sys
import time

# The probes print the Japanese truth and the recognized Japanese text;
# keep the standard streams UTF-8 on every runner whatever the machine
# locale carries, so one cp1252 console cannot end the measurement.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


def sh(cmd, timeout=180):
    """One subprocess run with captured output."""
    try:
        return subprocess.run([str(part) for part in cmd],
                              capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=timeout)
    except OSError as exc:  # the program itself is not present
        return subprocess.CompletedProcess(
            cmd, 127, "",
            "the program could not be started: %s" % exc)


def timed(cmd, timeout=180):
    """One subprocess run with its elapsed seconds."""
    started = time.perf_counter()
    result = sh(cmd, timeout=timeout)
    return result, time.perf_counter() - started


def fail_text(result):
    """The last words of a failed run, whitespace flattened."""
    blob = (result.stderr or "") + (result.stdout or "")
    return " ".join(blob.split())[-300:]


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def png_dims(path):
    """The pixel dimensions of one PNG from its header, or None."""
    with open(path, "rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return [width, height]
