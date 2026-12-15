"""
sieve_tray_scratch.py - the model layer of the Scratch Run page: the
language registry, the run-only process and the display decisions.

The purpose is one thing: the user's own snippets run on the user's
own machine, under the user's own permissions, and leave nothing
behind.  The page promises no containment of any kind - the word the
page carries on screen is the one-line notice that the code runs with
the user's permissions.  What the page does promise: the run writes
into one fresh temporary folder per run and that folder is removed
when the run ends, no matter how the run ends; nothing about the run
is stored (the code may carry secrets).

The result words form one closed vocabulary (ok / exit_nonzero /
timeout / compile_failed / runtime_missing); the i18n layer carries
the display sentences for exactly these words, and a word outside the
vocabulary keeps its raw form.  The layer imports no Qt, so the runs
are testable without a QApplication.

The Python leg carries one fallback: when the app itself is a frozen
distribution (PyInstaller) and no system Python is found, the app
re-starts itself in the run-only mode (``<app> --scratch-run <dir>``)
and runs the user's main.py inside that fresh process - the frozen
app is a Python interpreter.  Measured on the published build
pipeline: the child's ``sys.executable`` is the app itself, the
standard library rides the build through the module hook of this
file, and the stdout and the exit code travel through the ordinary
pipes.  The node and the C legs have no fallback: a missing runtime
stays a ``runtime_missing`` result.
"""

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import traceback
from pathlib import Path

# the run-only child marker: the frozen app re-starts itself with this
# argument and runs the main.py of the given folder (the dispatch sits
# before QApplication in sieve_tray_gui.main, so no window opens)
SCRATCH_RUN_ARG = "--scratch-run"

# the output cap: each stream keeps the first 1 MiB, the rest is
# counted and discarded
OUTPUT_LIMIT_BYTES = 1024 * 1024

# the closed timeout choices (seconds), the default first
TIMEOUT_CHOICES = (5, 10, 30, 60)
DEFAULT_TIMEOUT_S = 10

# the version probe's own short budget: a runtime that cannot answer
# --version within it counts as not found
VERSION_PROBE_TIMEOUT_S = 5

# the closed result words, in their display order
RESULT_WORDS = ("ok", "exit_nonzero", "timeout", "compile_failed",
                "runtime_missing")

# the one reason word the missing runtime carries
REASON_MISSING = "missing"

# the code-block fence: an opening line is 3 or more backticks with an
# optional info string, the closing line is 3 or more backticks alone
_FENCE_MIN_TICKS = 3

# ---------------------------------------------------------------------------
# the language registry: the four first targets, their search names and
# their file names.  The display names ride the i18n keys
# (scratch_lang_<id>); the registry holds no display text.
# ---------------------------------------------------------------------------

LANGUAGE_IDS = ("python", "node", "c", "c++")

# the alias table of the note code blocks: the fence's info string to
# the registry id, case-insensitive
LANGUAGE_ALIASES = {
    "py": "python",
    "python": "python",
    "js": "node",
    "javascript": "node",
    "node": "node",
    "c": "c",
    "cpp": "c++",
    "c++": "c++",
}

# main.<ext> of each language: the one file name the run writes
LANGUAGE_FILES = {
    "python": "main.py",
    "node": "main.js",
    "c": "main.c",
    "c++": "main.cpp",
}

# the search names, POSIX and Windows: the first one that answers
# --version wins.  The Windows python3 entry is the Microsoft Store
# stub on many machines - the version probe rejects it and the search
# moves on, so the order stays harmless.
_SEARCH_NAMES = {
    "python": (("python3", "python"), ("python3", "python", "py")),
    "node": (("node",), ("node",)),
    "c": (("gcc", "cc"), ("gcc", "cc")),
    "c++": (("g++", "c++"), ("g++", "c++")),
}

# the POSIX allowlist: PATH rides the parent, HOME points at the run
# folder, LANG rides the parent when it is set.  Measured on the three
# release systems: these are the variables python / node / gcc need.
_POSIX_PASSTHROUGH = ("PATH", "LANG")
_POSIX_REDIRECT = {"HOME": None}  # the value is the run folder

# the Windows allowlist: measured on the release runner - python, node
# and gcc all run with exactly these.  TEMP and TMP point at the run
# folder, the rest rides the parent.
_WINDOWS_PASSTHROUGH = ("PATH", "SystemRoot", "PATHEXT", "COMSPEC")
_WINDOWS_REDIRECT = ("TEMP", "TMP")


def result_words():
    """The closed result words, in their fixed order."""
    return RESULT_WORDS


def word_display_key(word):
    """The i18n key of one result word, or ``None`` outside the
    vocabulary (the caller then keeps the raw word)."""
    if word in RESULT_WORDS:
        return "scratch_word_" + word
    return None


def reason_display_key(reason):
    """The i18n key of one reason word, or ``None`` outside the
    vocabulary."""
    if reason == REASON_MISSING:
        return "scratch_reason_missing"
    return None


def language_for_label(label):
    """The registry id of one code-block label, or ``None``.  The
    match is case-insensitive over the alias table."""
    if not isinstance(label, str):
        return None
    return LANGUAGE_ALIASES.get(label.strip().lower())


def truncate_output(data, limit):
    """``(data[:limit], dropped)`` for one stream's bytes: the kept
    head and the count of what came after it."""
    if data is None:
        return (b"", 0)
    kept = bytes(data[:limit])
    return (kept, max(0, len(data) - len(kept)))


def language_display_key(lang_id):
    """The i18n key of one registry id, or ``None``."""
    return "scratch_lang_" + lang_id if lang_id in LANGUAGE_IDS else None


# ---------------------------------------------------------------------------
# the code-block reader: the fence the caret sits in, the body between
# the fence lines and the body's first line number (1-based).  Pure.
# ---------------------------------------------------------------------------

def _fence_ticks(stripped):
    """The backtick run's length of one stripped fence line, or 0."""
    ticks = len(stripped) - len(stripped.lstrip("`"))
    return ticks if ticks >= _FENCE_MIN_TICKS else 0


def _fence_info(stripped):
    """The info string of one opening fence line: the text after the
    backticks, trimmed.  A closing line carries an empty one."""
    return stripped.lstrip("`").strip()


def _fence_is_close(stripped):
    """A closing fence line: backticks alone (three or more)."""
    return stripped.startswith("`") and set(stripped) == {"`"} \
        and len(stripped) >= _FENCE_MIN_TICKS


def code_block_at(text, line):
    """``(language_label, body, first_body_line)`` for the fenced
    block the given 1-based line sits in, or ``None``.

    The opening and the closing fence lines count as inside the block
    (the caret on them still opens the block).  A block with no
    closing fence reaches the end of the text.  The body carries the
    lines between the fences, joined with the text's own newlines and
    without a trailing newline.
    """
    if text is None or not isinstance(line, int) or line < 1:
        return None
    lines = text.split("\n")
    if line > len(lines):
        return None
    open_line = None
    open_ticks = 0
    for index, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if open_line is None:
            ticks = _fence_ticks(stripped)
            if ticks:
                # any fence line opens here - a bare one (no info
                # string) opens too; the close branch answers only
                # while a block is open
                open_line = index
                open_ticks = ticks
        else:
            if _fence_is_close(stripped) \
                    and len(stripped) >= open_ticks:
                # the block closes here
                if open_line <= line <= index:
                    body_lines = lines[open_line:index - 1]
                    return (_fence_info(lines[open_line - 1].strip()),
                            "\n".join(body_lines), open_line + 1)
                open_line = None
                open_ticks = 0
    # the text ends inside a block: the block reaches the last line
    if open_line is not None and open_line <= line:
        body_lines = lines[open_line:]
        return (_fence_info(lines[open_line - 1].strip()),
                "\n".join(body_lines), open_line + 1)
    return None


# ---------------------------------------------------------------------------
# the run plans: the argv lists one language runs with.  Pure.
# ---------------------------------------------------------------------------

def run_plan(language_id, exe, windows):
    """The argv lists one run carries, in order.

    python and node run one command; the C and the C++ runs compile
    first (``main.c`` / ``main.cpp`` into ``main`` / ``main.exe``) and
    then run the binary.  A nonzero compile ends the run before the
    second list is started (the run result says compile_failed).
    """
    if language_id == "python":
        return [[exe, "main.py"]]
    if language_id == "node":
        return [[exe, "main.js"]]
    if language_id == "c":
        binary = "main.exe" if windows else "main"
        return [[exe, "main.c", "-o", binary],
                [binary if windows else "./main"]]
    if language_id == "c++":
        binary = "main.exe" if windows else "main"
        return [[exe, "main.cpp", "-o", binary],
                [binary if windows else "./main"]]
    raise ValueError(language_id)


def run_plan_bundled(exe, run_dir):
    """The frozen app's own plan: the app re-starts itself in the
    run-only mode and runs main.py of ``run_dir`` inside that fresh
    process.  python only; the other languages never reach here."""
    return [[exe, SCRATCH_RUN_ARG, run_dir]]


# ---------------------------------------------------------------------------
# the environment: the allowlist.  Nothing else passes - the parent's
# tokens, keys and tool settings stay with the parent.
# ---------------------------------------------------------------------------

def build_env(base_env, windows, tmp_dir):
    """The child's environment: the allowlisted variables only.

    POSIX carries PATH (the parent's), LANG (the parent's, when it is
    set) and HOME pointed at the run folder.  Windows carries PATH,
    SystemRoot, PATHEXT and COMSPEC (the parent's) and TEMP and TMP
    pointed at the run folder.  Every other name is dropped.
    """
    if windows:
        lowered = {key.lower(): value for key, value in base_env.items()}
        env = {}
        for name in _WINDOWS_PASSTHROUGH:
            value = lowered.get(name.lower())
            if value is not None:
                env[name] = value
        for name in _WINDOWS_REDIRECT:
            env[name] = tmp_dir
        return env
    env = {}
    for name in _POSIX_PASSTHROUGH:
        value = base_env.get(name)
        if value is not None:
            env[name] = value
    for name in _POSIX_REDIRECT:
        env[name] = tmp_dir
    return env


def _resolve_windows(windows):
    if windows is not None:
        return bool(windows)
    return sys.platform.startswith("win")


# ---------------------------------------------------------------------------
# the detection: the search names, the version probe, the macOS
# developer-tools check and the frozen app's own fallback
# ---------------------------------------------------------------------------

def _xcode_tools_present():
    """The macOS developer tools check: ``xcode-select -p`` answers
    with the tools' folder (exit 0) when they are installed.  A
    machine without them would answer gcc's call with an install
    prompt instead of a compiler, so the probe never runs when this
    check fails."""
    try:
        proc = subprocess.run(["xcode-select", "-p"],
                              capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def _version_of(path, windows):
    """The first line of ``<path> --version``, or ``None`` when the
    probe fails or does not answer in time."""
    try:
        proc = subprocess.run([path, "--version"], capture_output=True,
                              timeout=VERSION_PROBE_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    text = proc.stdout.decode("utf-8", "replace")
    if not text.strip():
        text = proc.stderr.decode("utf-8", "replace")
    first = text.strip().splitlines()
    return first[0].strip() if first else None


def detect_runtime(lang_id, windows=None, environ=None):
    """One language's runtime: ``{"found": bool, "path": str, "version":
    str, "reason": str, "bundled": bool}``.

    ``found`` is False only for the missing case; the reason word then
    carries ``missing``.  The frozen app carries one python fallback:
    the app itself in the run-only mode (``bundled`` True).  The macOS
    C legs check the developer tools first and never call the compiler
    when the check fails."""
    if lang_id not in LANGUAGE_IDS:
        raise ValueError(lang_id)
    windows = _resolve_windows(windows)
    if environ is None:
        environ = os.environ
    names = _SEARCH_NAMES[lang_id][1 if windows else 0]
    if windows:
        path = _which_windows(names, environ)
    else:
        path = None
        if not (sys.platform == "darwin" and lang_id in ("c", "c++")) \
                or _xcode_tools_present():
            for name in names:
                found = shutil.which(name, path=environ.get("PATH"))
                if found:
                    path = found
                    break
    if path is None and lang_id == "python" \
            and getattr(sys, "frozen", False):
        return {"found": True, "path": sys.executable,
                "version": "Sieve Tray " + _app_version() + " (bundled)",
                "reason": None, "bundled": True}
    if path is None:
        return {"found": False, "path": None, "version": None,
                "reason": REASON_MISSING, "bundled": False}
    version = _version_of(path, windows)
    if version is None:
        # the probe answered nothing: the name lies (the Store stub
        # and friends) - the search stays empty
        return {"found": False, "path": path, "version": None,
                "reason": REASON_MISSING, "bundled": False}
    return {"found": True, "path": path, "version": version,
            "reason": None, "bundled": False}


def _which_windows(names, environ):
    """The Windows search: shutil.which over the names, one PATH."""
    for name in names:
        found = shutil.which(name, path=environ.get("PATH"))
        if found:
            return found
    return None


def _app_version():
    """The app's own version string, read lazily so the module stays
    importable without the GUI tree."""
    try:
        import sieve_tray
        return sieve_tray.__version__
    except Exception:  # noqa: BLE001 - the version stays best-effort
        return ""


# ---------------------------------------------------------------------------
# the display: one result line for the page's status label.  Pure.
# ---------------------------------------------------------------------------

def format_result(result, tr_fn):
    """The result line: the word, the exit code (when the run reached
    a process), the executable with its version and the discarded
    byte counts (when any).  ``tr_fn`` is the i18n lookup."""
    parts = []
    word = result.get("word", "")
    key = word_display_key(word)
    parts.append(tr_fn(key) if key else word)
    reason = result.get("reason")
    if reason:
        reason_key = reason_display_key(reason)
        if reason_key:
            parts.append(tr_fn(reason_key))
    code = result.get("returncode")
    if code is not None:
        parts.append(tr_fn("scratch_result_exit_code", n=code))
    if result.get("bundled"):
        parts.append(tr_fn("scratch_result_bundled"))
    path = result.get("path")
    version = result.get("version")
    if path:
        parts.append(f"{path} ({version})" if version else path)
    dropped_out = result.get("stdout_dropped") or 0
    dropped_err = result.get("stderr_dropped") or 0
    if dropped_out:
        parts.append(tr_fn("scratch_result_dropped_out", n=dropped_out))
    if dropped_err:
        parts.append(tr_fn("scratch_result_dropped_err", n=dropped_err))
    return " / ".join(parts)


# ---------------------------------------------------------------------------
# the runner: one fresh temporary folder per run, the process tree of
# one plan, the capped streams and the tree kill.  No Qt.
# ---------------------------------------------------------------------------

_CREATE_NEW_PROCESS_GROUP = 0x200


class ScratchRunner:
    """One run of one snippet.  ``run()`` blocks (the GUI calls it on
    a worker thread); ``kill()`` stops the running process tree from
    any thread and is safe to call before and after the run.

    The result dictionary carries the closed word, the exit code, the
    timed-out and the stopped flags, the executable and its version,
    the two streams' texts and their discarded byte counts, the argv
    lists and the reason word (the missing runtime only).
    """

    def __init__(self, code, stdin_text, lang_id, timeout_s=None,
                 windows=None, detection=None, env_base=None):
        self.code = code
        self.stdin_text = stdin_text
        self.lang_id = lang_id
        self.timeout_s = DEFAULT_TIMEOUT_S \
            if timeout_s is None else int(timeout_s)
        self.windows = _resolve_windows(windows)
        self.detection = detection
        self.env_base = os.environ if env_base is None else env_base
        self._popen = None
        self._lock = threading.Lock()
        self._stopped = False

    # -- the process tree ------------------------------------------------

    def _spawn(self, argv, cwd, env):
        if self.windows and not os.path.isabs(argv[0]):
            # the run stage's main.exe is a relative name: CreateProcess
            # searches the calling process's own folders and its PATH
            # for it - the child's working directory never joins the
            # search - so the name carries the run folder's own path
            argv[0] = os.path.join(cwd, argv[0])
        if self.windows:
            popen = subprocess.Popen(
                argv, cwd=cwd, env=env,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=_CREATE_NEW_PROCESS_GROUP)
        else:
            popen = subprocess.Popen(
                argv, cwd=cwd, env=env,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True)
        with self._lock:
            if self._stopped:
                # a kill arrived before the process started
                _kill_tree(popen, self.windows)
            self._popen = popen
        return popen

    def kill(self):
        """Stop the running process tree (any thread, any time)."""
        with self._lock:
            self._stopped = True
            popen, self._popen = self._popen, None
        if popen is not None:
            _kill_tree(popen, self.windows)

    # -- the streams -----------------------------------------------------

    @staticmethod
    def _drain(pipe):
        """Read one stream to the end, keep the first limit bytes and
        count the rest."""
        kept = bytearray()
        dropped = 0
        while True:
            try:
                chunk = pipe.read(65536)
            except (OSError, ValueError):
                break
            if not chunk:
                break
            room = OUTPUT_LIMIT_BYTES - len(kept)
            if room > 0:
                kept.extend(chunk[:room])
                dropped += max(0, len(chunk) - room)
            else:
                dropped += len(chunk)
        try:
            pipe.close()
        except OSError:
            pass
        return bytes(kept), dropped

    @staticmethod
    def _feed(pipe, data):
        try:
            if data:
                pipe.write(data)
            pipe.close()
        except (OSError, ValueError):
            pass

    # -- the run ---------------------------------------------------------

    def run(self):
        """The whole run: detect, write, execute the plan, classify,
        remove the folder.  Returns the result dictionary."""
        result = {"word": None, "returncode": None, "timed_out": False,
                  "stopped": False, "path": None, "version": None,
                  "stdout": "", "stderr": "", "stdout_dropped": 0,
                  "stderr_dropped": 0, "argvs": [], "reason": None,
                  "bundled": False}
        detection = self.detection or detect_runtime(self.lang_id)
        result["path"] = detection.get("path")
        result["version"] = detection.get("version")
        result["bundled"] = bool(detection.get("bundled"))
        if not detection.get("found"):
            result["word"] = "runtime_missing"
            result["reason"] = detection.get("reason") or REASON_MISSING
            return result
        tmp_dir = tempfile.mkdtemp(prefix="sieve-scratch-")
        try:
            return self._run_in(tmp_dir, detection, result)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _run_in(self, tmp_dir, detection, result):
        file_name = LANGUAGE_FILES[self.lang_id]
        (Path(tmp_dir) / file_name).write_text(
            self.code if self.code.endswith("\n")
            else self.code + "\n", encoding="utf-8")
        env = build_env(self.env_base, self.windows, tmp_dir)
        if detection.get("bundled"):
            argvs = run_plan_bundled(detection["path"], tmp_dir)
        else:
            argvs = run_plan(self.lang_id, detection["path"], self.windows)
        result["argvs"] = argvs
        stdin_bytes = self.stdin_text.encode("utf-8")
        out_all = bytearray()
        err_all = bytearray()
        out_dropped = 0
        err_dropped = 0
        timed_out = False
        for index, argv in enumerate(argvs):
            popen = self._spawn(argv, tmp_dir, env)
            threads = [
                threading.Thread(target=self._feed,
                                 args=(popen.stdin, stdin_bytes),
                                 daemon=True)]
            out_box, err_box = [], []
            threads.append(threading.Thread(
                target=lambda: out_box.append(self._drain(popen.stdout)),
                daemon=True))
            threads.append(threading.Thread(
                target=lambda: err_box.append(self._drain(popen.stderr)),
                daemon=True))
            for thread in threads:
                thread.start()
            try:
                popen.wait(timeout=self.timeout_s)
            except subprocess.TimeoutExpired:
                _kill_tree(popen, self.windows)
                popen.wait()
                timed_out = True
            for thread in threads:
                thread.join(timeout=10)
            if out_box:
                out_all.extend(out_box[0][0])
                out_dropped += out_box[0][1]
            if err_box:
                err_all.extend(err_box[0][0])
                err_dropped += err_box[0][1]
            with self._lock:
                stopped = self._stopped
            returncode = popen.poll()
            result["returncode"] = returncode
            if timed_out or stopped:
                break
            if returncode != 0:
                # the compile step of the C legs ends here; the run
                # step's nonzero is the plain exit_nonzero
                compile_step = (len(argvs) > 1 and index == 0)
                break
        result["timed_out"] = timed_out
        result["stopped"] = bool(self._stopped)
        result["stdout_dropped"] = out_dropped
        result["stderr_dropped"] = err_dropped
        result["stdout"] = out_all.decode("utf-8", "replace")
        result["stderr"] = err_all.decode("utf-8", "replace")
        result["word"] = classify(result["returncode"], timed_out,
                                  _compile_failed(argvs, index))
        return result


def _compile_failed(argvs, index):
    """The compile step failed when the plan carried a compile and the
    failure was that step's."""
    return len(argvs) > 1 and index == 0


def classify(returncode, timed_out, compile_failed=False):
    """The closed result word: the timeout wins, then the compile
    failure, then the exit code."""
    if timed_out:
        return "timeout"
    if compile_failed:
        return "compile_failed"
    if returncode == 0:
        return "ok"
    return "exit_nonzero"


def _kill_tree(popen, windows):
    """Kill one process and its children, synchronously enough for the
    caller's next ``wait()`` to be final: POSIX kills the new session's
    whole process group (the grandchildren share it), Windows walks
    the tree with ``taskkill /T /F``."""
    try:
        if popen.poll() is not None:
            return
        if windows:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(popen.pid)],
                capture_output=True, timeout=15)
        else:
            try:
                group = os.getpgid(popen.pid)
            except ProcessLookupError:
                return
            os.killpg(group, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError, ValueError):
        pass


# ---------------------------------------------------------------------------
# the run-only child: the frozen app's own side of the fallback.  The
# parent spawns the app with ``--scratch-run <dir>``; the dispatch in
# sieve_tray_gui.main calls this before QApplication, so the child
# never opens a window.
# ---------------------------------------------------------------------------

def run_only_child(run_dir):
    """Run the folder's main.py inside this fresh process and return
    the process exit code.  The streams are the parent's pipes; the
    code runs with ``__name__ == "__main__"`` and ``__file__`` of
    main.py, with cwd at the run folder and a clean argv."""
    run_dir = os.path.abspath(run_dir)
    os.chdir(run_dir)
    main_path = os.path.join(run_dir, "main.py")
    sys.argv = ["main.py"]
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    try:
        with open(main_path, encoding="utf-8") as handle:
            source = handle.read()
    except OSError as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        sys.stderr.flush()
        return 1
    try:
        code = compile(source, main_path, "exec")
    except SyntaxError:
        traceback.print_exc()
        sys.stderr.flush()
        return 1
    namespace = {"__name__": "__main__", "__file__": main_path}
    try:
        exec(code, namespace)  # noqa: S102 - the run-only child's job
    except SystemExit as exit_call:
        sys.stdout.flush()
        sys.stderr.flush()
        code_value = exit_call.code
        if code_value is None:
            return 0
        if isinstance(code_value, int):
            return code_value
        return 1
    except BaseException:  # noqa: BLE001 - the child reports, not dies
        traceback.print_exc()
        sys.stderr.flush()
        return 1
    sys.stdout.flush()
    sys.stderr.flush()
    return 0
