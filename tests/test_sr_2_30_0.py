"""The 2.30.0 Scratch Run page: the registry, the run-only process
and the note flow.

The pure layer (sieve_tray_scratch) is measured against the request's
expectation matrix: the code-block reader, the label aliases, the
output cap, the closed result words, the run plans, the environment
allowlist, the real runs (python / node / C where the runner carries
them), the timeout with the process-tree kill and the frozen app's
run-only child (a small replica entry is built with PyInstaller on
each OS when it is installed - the same hook and the same child
function the published build uses).  The GUI tests click the real
page and the real editor action; the wheel smoke runs the pure layer
from an installed wheel.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from test_notes_page_gui import _pump  # noqa: E402
from test_rn_2_12_0 import _click, _editor_window, _require_qt  # noqa: E402

import sieve_tray_scratch as scratch  # noqa: E402
from sieve_tray_i18n import STRINGS, tr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


def _has_runtime(name):
    import shutil
    return shutil.which(name) is not None


def _windows():
    return sys.platform.startswith("win")


def _lf(text):
    r"""The stream text as its \n form: the Windows pipes carry \r\n
    and the model layer keeps the child's own bytes (the request's
    byte-level cap and counts read the raw stream), so the assertions
    absorb the pipe's newline themselves."""
    return text.replace("\r\n", "\n")


# ---------------------------------------------------------------------------
# SR-T01..T03: the pure decisions - the code-block reader, the aliases,
# the output cap and the closed result words
# ---------------------------------------------------------------------------

def test_sr_t01_code_block_at_matrix():
    text = 'a\n```py\nprint(1)\n```\nb'
    assert scratch.code_block_at(text, 3) == ('py', 'print(1)', 3)
    assert scratch.code_block_at(text, 1) is None
    # the fence lines count as inside the block
    assert scratch.code_block_at(text, 2) == ('py', 'print(1)', 3)
    assert scratch.code_block_at(text, 4) == ('py', 'print(1)', 3)
    assert scratch.code_block_at(text, 5) is None
    # an unterminated block reaches the end of the text
    unterminated = 'x\n```py\nprint(1)'
    assert scratch.code_block_at(unterminated, 2) == ('py', 'print(1)', 3)
    assert scratch.code_block_at(unterminated, 3) == ('py', 'print(1)', 3)
    # the second block answers, the first stays out
    two = '```python\na=1\n```\nmid\n```js\nb=2\n```\ntail'
    assert scratch.code_block_at(two, 2) == ('python', 'a=1', 2)
    assert scratch.code_block_at(two, 4) is None
    assert scratch.code_block_at(two, 6) == ('js', 'b=2', 6)
    assert scratch.code_block_at(two, 9) is None
    # a bare fence carries an empty label
    bare = '```\nprint(1)\n```'
    assert scratch.code_block_at(bare, 2) == ('', 'print(1)', 2)
    # a closing fence with fewer ticks stays body inside a longer one
    long_fence = '````py\ninner\n```\nstill body\n````'
    assert scratch.code_block_at(long_fence, 4) == \
        ('py', 'inner\n```\nstill body', 2)
    # degenerate inputs never raise
    assert scratch.code_block_at('', 1) is None
    assert scratch.code_block_at(None, 1) is None
    assert scratch.code_block_at('a\nb', 0) is None
    assert scratch.code_block_at('a\nb', 9) is None


def test_sr_t02_language_for_label_and_registry():
    # the request's own cases
    assert scratch.language_for_label('py') == 'python'
    assert scratch.language_for_label('C++') == 'c++'
    assert scratch.language_for_label('rust') is None
    assert scratch.language_for_label('') is None
    # the rest of the alias table, case-insensitive
    for label, lang_id in (('python', 'python'), ('Python', 'python'),
                           ('js', 'node'), ('JavaScript', 'node'),
                           ('node', 'node'), ('c', 'c'), ('cpp', 'c++')):
        assert scratch.language_for_label(label) == lang_id, label
    # the closed ids and their display keys, both languages
    assert scratch.LANGUAGE_IDS == ('python', 'node', 'c', 'c++')
    for lang in ('en', 'ja'):
        for lang_id in scratch.LANGUAGE_IDS:
            assert tr(lang, 'scratch_lang_' + lang_id) != \
                'scratch_lang_' + lang_id, lang_id
        for word in scratch.result_words():
            assert tr(lang, 'scratch_word_' + word) != \
                'scratch_word_' + word, word
        assert tr(lang, 'scratch_reason_missing') != 'scratch_reason_missing'


def test_sr_t03_truncate_and_classify():
    assert scratch.truncate_output(b'abcdef', 4) == (b'abcd', 2)
    assert scratch.truncate_output(b'abc', 4) == (b'abc', 0)
    assert scratch.truncate_output(b'abc', 3) == (b'abc', 0)
    assert scratch.truncate_output(b'', 10) == (b'', 0)
    # the cap is 1 MiB
    assert scratch.truncate_output(b'x' * 1048577, 1048576) == \
        (b'x' * 1048576, 1)
    # the closed words: the timeout wins, then the compile failure
    assert scratch.classify(0, False, False) == 'ok'
    assert scratch.classify(1, False, False) == 'exit_nonzero'
    assert scratch.classify(None, True, False) == 'timeout'
    assert scratch.classify(1, False, True) == 'compile_failed'
    assert scratch.classify(-9, True, True) == 'timeout'
    assert scratch.result_words() == ('ok', 'exit_nonzero', 'timeout',
                                      'compile_failed', 'runtime_missing')
    assert scratch.word_display_key('ok') == 'scratch_word_ok'
    assert scratch.word_display_key('anything_else') is None


def test_sr_t04_run_plan_and_build_env():
    # the request's own cases
    assert scratch.run_plan('python', '/usr/bin/python3', False) == \
        [['/usr/bin/python3', 'main.py']]
    assert scratch.run_plan('c', '/usr/bin/gcc', False) == \
        [['/usr/bin/gcc', 'main.c', '-o', 'main'], ['./main']]
    assert scratch.run_plan('c', 'gcc', True) == \
        [['gcc', 'main.c', '-o', 'main.exe'], ['main.exe']]
    assert scratch.run_plan('node', '/usr/bin/node', False) == \
        [['/usr/bin/node', 'main.js']]
    assert scratch.run_plan('c++', '/usr/bin/g++', False) == \
        [['/usr/bin/g++', 'main.cpp', '-o', 'main'], ['./main']]
    with pytest.raises(ValueError):
        scratch.run_plan('rust', '/usr/bin/rustc', False)
    # the allowlist: nothing outside it passes
    env = scratch.build_env({'PATH': '/x', 'SECRET_TOKEN': 's3cret',
                             'LANG': 'ja_JP.UTF-8', 'HOME': '/real/home'},
                            False, '/run/dir')
    assert env == {'PATH': '/x', 'LANG': 'ja_JP.UTF-8',
                   'HOME': '/run/dir'}
    windows_env = scratch.build_env(
        {'Path': '/x', 'SECRET_TOKEN': 's3cret', 'SystemRoot': 'C:\\Win',
         'COMSPEC': 'cmd.exe', 'PATHEXT': '.exe;.bat', 'TEMP': 'C:\\Temp'},
        True, '/run/dir')
    assert windows_env == {'PATH': '/x', 'SystemRoot': 'C:\\Win',
                           'COMSPEC': 'cmd.exe', 'PATHEXT': '.exe;.bat',
                           'TEMP': '/run/dir', 'TMP': '/run/dir'}
    # the bundled plan: the app re-starts itself in the run-only mode
    assert scratch.run_plan_bundled('/app/SieveTray', '/run/dir') == \
        [['/app/SieveTray', scratch.SCRATCH_RUN_ARG, '/run/dir']]


def test_sr_t05_format_result():
    def tr_fn(key, **kw):
        return tr('ja', key, **kw)
    line = scratch.format_result(
        {'word': 'ok', 'returncode': 0, 'path': '/usr/bin/python3',
         'version': 'Python 3.12.16', 'bundled': False,
         'stdout_dropped': 0, 'stderr_dropped': 0}, tr_fn)
    assert line == '成功 / 終了コード 0 / /usr/bin/python3 (Python 3.12.16)'
    line = scratch.format_result(
        {'word': 'timeout', 'returncode': -9, 'path': '/usr/bin/python3',
         'version': 'Python 3.12.16', 'bundled': False,
         'stdout_dropped': 1048577, 'stderr_dropped': 0}, tr_fn)
    assert 'タイムアウト' in line
    assert '捨てたバイト数: 標準出力 1048577 バイト' in line
    line = scratch.format_result(
        {'word': 'runtime_missing', 'returncode': None, 'path': None,
         'version': None, 'bundled': False, 'stdout_dropped': 0,
         'stderr_dropped': 0, 'reason': 'missing'}, tr_fn)
    assert line == '実行環境なし / 見つかりません'
    line = scratch.format_result(
        {'word': 'ok', 'returncode': 0, 'path': '/app/SieveTray',
         'version': 'Sieve Tray 2.30.0 (bundled)', 'bundled': True,
         'stdout_dropped': 0, 'stderr_dropped': 0}, tr_fn)
    assert 'アプリ同梱の Python' in line


# ---------------------------------------------------------------------------
# SR-T06..T08: the real runs - the closed words, the streams, the
# stdin round trip, the cap, the timeout with the tree kill and the
# environment isolation.  python rides every runner; node and gcc
# skip where the runner does not carry them.
# ---------------------------------------------------------------------------

def test_sr_t06_python_run_matrix():
    # the stream assertions read the \n form (the Windows pipe carries
    # \r\n; the runner keeps the child's own bytes) and the cap counts
    # the pipe's own newline too
    r = scratch.ScratchRunner('print(1+1)', '', 'python').run()
    assert r['word'] == 'ok' and _lf(r['stdout']) == '2\n'
    assert r['returncode'] == 0 and not r['timed_out']
    assert r['path'] and r['version']
    r = scratch.ScratchRunner('import sys; sys.exit(3)', '', 'python').run()
    assert r['word'] == 'exit_nonzero' and r['returncode'] == 3
    r = scratch.ScratchRunner(
        'import sys; print(sys.stdin.read().strip() + "-back")',
        'hello\n', 'python').run()
    assert r['word'] == 'ok' and _lf(r['stdout']) == 'hello-back\n'
    r = scratch.ScratchRunner(
        "print('to-out'); import sys;"
        " print('to-err', file=sys.stderr)", '', 'python').run()
    assert _lf(r['stdout']) == 'to-out\n' and _lf(r['stderr']) == 'to-err\n'
    # the cap: 2 MiB out, 1 MiB kept, the rest counted and discarded
    # (the trailing newline rides the pipe's own shape: \n on POSIX,
    # \r\n on Windows)
    r = scratch.ScratchRunner(
        "print('x' * (2 * 1024 * 1024))", '', 'python').run()
    assert r['word'] == 'ok'
    newline_bytes = len(os.linesep.encode())
    assert r['stdout_dropped'] == \
        2 * 1024 * 1024 + newline_bytes - (1 << 20)
    assert len(r['stdout']) == 1 << 20
    # a missing runtime is a closed word, not an exception
    r = scratch.ScratchRunner(
        'print(1)', '', 'python',
        detection={'found': False, 'path': None, 'version': None,
                   'reason': 'missing', 'bundled': False}).run()
    assert r['word'] == 'runtime_missing' and r['reason'] == 'missing'


def test_sr_t06b_node_run():
    if not _has_runtime('node'):
        pytest.skip('this runner carries no node')
    r = scratch.ScratchRunner(
        "process.stdout.write('js-' + (1+1));", '', 'node').run()
    assert r['word'] == 'ok' and r['stdout'] == 'js-2'
    r = scratch.ScratchRunner(
        "process.stdin.on('data', d => process.stdout.write("
        "'in:' + d.toString().trim()));", 'seed\n', 'node').run()
    assert r['word'] == 'ok' and r['stdout'] == 'in:seed'


@pytest.mark.skipif(not _has_runtime('gcc'),
                    reason='this runner carries no gcc')
def test_sr_t06c_c_run_matrix():
    r = scratch.ScratchRunner('int main(void){ not C at all }',
                              '', 'c').run()
    assert r['word'] == 'compile_failed'
    assert r['returncode'] != 0
    r = scratch.ScratchRunner(
        '#include <stdio.h>\nint main(void){printf("c-run");return 0;}',
        '', 'c').run()
    assert r['word'] == 'ok' and r['stdout'] == 'c-run'
    r = scratch.ScratchRunner('int main(void){return 5;}', '', 'c').run()
    assert r['word'] == 'exit_nonzero' and r['returncode'] == 5


@pytest.mark.skipif(not _has_runtime('g++'),
                    reason='this runner carries no g++')
def test_sr_t06d_cxx_run():
    r = scratch.ScratchRunner(
        '#include <iostream>\nint main(){std::cout << "cxx-run";}',
        '', 'c++').run()
    assert r['word'] == 'ok' and r['stdout'] == 'cxx-run'


def _process_gone(pid, deadline_s=10.0):
    """The synchronous death check: the caller waits on the process
    itself, never on a guessed sleep.  POSIX answers ``os.kill(pid,
    0)`` with ProcessLookupError once the process is gone (a SIGKILL
    to the whole group makes the window a few milliseconds); Windows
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


def test_sr_t07_timeout_kills_the_whole_tree():
    # the child spawns a grandchild that would outlive the run; the
    # shortest timeout fires and both processes end - the proof reads
    # the grandchild's own pid from the child's stdout and waits on
    # that process, synchronously (never a guessed sleep)
    code = (
        "import subprocess, sys, time\n"
        "g = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(600)'])\n"
        "print('gc', g.pid, flush=True)\n"
        "time.sleep(600)\n"
    )
    r = scratch.ScratchRunner(code, '', 'python',
                              timeout_s=scratch.TIMEOUT_CHOICES[0]).run()
    assert r['word'] == 'timeout' and r['timed_out']
    assert r['returncode'] != 0
    lines = [line for line in r['stdout'].splitlines()
             if line.startswith('gc ')]
    assert lines, r['stdout']
    grandchild_pid = int(lines[0].split()[1])
    assert _process_gone(grandchild_pid), 'the grandchild outlived the run'
    # the timeout word also wins over the nonzero exit the kill causes
    r = scratch.ScratchRunner('import time; time.sleep(600)', '', 'python',
                              timeout_s=5).run()
    assert r['word'] == 'timeout'


def test_sr_t07b_manual_stop_kills_the_tree():
    runner = scratch.ScratchRunner('import time; time.sleep(600)', '',
                                   'python', timeout_s=60)
    box = {}

    def work():
        box['res'] = runner.run()

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    # the poll waits for the child's own process handle: the 600 s
    # code cannot finish on its own, so the box stays empty and the
    # stop decides the outcome
    deadline = time.time() + 15
    while time.time() < deadline and runner._popen is None:
        time.sleep(0.05)
    assert runner._popen is not None
    assert 'res' not in box
    runner.kill()
    thread.join(timeout=30)
    res = box['res']
    assert res['stopped'] and res['word'] == 'exit_nonzero'


def test_sr_t08_env_isolation_and_tmp_cleanup():
    # the parent's secrets never reach the child: the child's own view
    # of its environment carries the allowlisted names only (the names
    # the child's interpreter adds itself - the locale coercion - are
    # its own, not an inheritance)
    code = ("import os, json\n"
            "print(json.dumps(sorted(os.environ)))\n"
            "print(json.dumps(dict(os.environ)))\n")
    env_base = dict(os.environ)
    env_base['SECRET_TOKEN'] = 's3cret-value'
    r = scratch.ScratchRunner(code, '', 'python',
                              env_base=env_base).run()
    assert r['word'] == 'ok'
    names = json.loads(r['stdout'].splitlines()[0])
    values = json.loads(r['stdout'].splitlines()[1])
    assert 'SECRET_TOKEN' not in names
    assert 's3cret-value' not in values.values()
    # the run folder carries HOME (POSIX) / TEMP+TMP (Windows)
    if _windows():
        assert 'TEMP' in names and 'TMP' in names
    else:
        assert 'HOME' in names
    # a fresh temp folder per run, removed when the run ends
    import glob
    pattern = os.path.join(tempfile.gettempdir(), 'sieve-scratch-*')
    def _own_dirs():
        return set(glob.glob(pattern))
    # let the previous runs' folders be gone first
    r = scratch.ScratchRunner('print(1)', '', 'python').run()
    assert r['word'] == 'ok'
    after_ok = _own_dirs()
    r = scratch.ScratchRunner('import time; time.sleep(600)', '', 'python',
                              timeout_s=5).run()
    assert r['word'] == 'timeout'
    deadline = time.time() + 10
    while time.time() < deadline and _own_dirs():
        time.sleep(0.2)
    assert _own_dirs() == after_ok or _own_dirs() == set()


def test_sr_t08b_tmp_gone_after_every_shape():
    import glob
    pattern = os.path.join(tempfile.gettempdir(), 'sieve-scratch-*')
    before = set(glob.glob(pattern))
    scratch.ScratchRunner('print(1)', '', 'python').run()
    scratch.ScratchRunner('import sys; sys.exit(2)', '', 'python').run()
    deadline = time.time() + 10
    while time.time() < deadline and set(glob.glob(pattern)) != before:
        time.sleep(0.2)
    assert set(glob.glob(pattern)) == before


@pytest.mark.skipif(not _has_runtime('gcc'),
                    reason='this runner carries no gcc')
def test_sr_t08c_macos_tools_check_gates_the_probe(monkeypatch):
    # the developer-tools check runs before any compiler call: a
    # failing check answers runtime_missing without calling gcc
    if sys.platform != 'darwin':
        pytest.skip('the xcode-select gate is the macOS lane')
    monkeypatch.setattr(scratch, '_xcode_tools_present', lambda: False)
    d = scratch.detect_runtime('c')
    assert d['found'] is False and d['reason'] == 'missing'
    # the real runner carries the tools: the check passes and the
    # probe answers (this is the C measurement's live half)
    monkeypatch.undo()
    d = scratch.detect_runtime('c')
    assert d['found'] is True and d['path'] and d['version']


# ---------------------------------------------------------------------------
# SR-T09: the frozen run-only child - a small replica entry imports
# the real scratch module and rides the real hook; PyInstaller builds
# it on every OS that carries the tool (the three CI runners do).
# ---------------------------------------------------------------------------

_FROZEN_ENTRY = '''\
import sys

import sieve_tray_scratch as scratch


def main():
    if len(sys.argv) > 2 and sys.argv[1] == scratch.SCRATCH_RUN_ARG:
        sys.exit(scratch.run_only_child(sys.argv[2]))


if __name__ == "__main__":
    main()
'''

_FROZEN_CHILD_SNIPPET = '''\
import platform, sys, urllib.request
print("exe:", sys.executable)
print("stdlib:", platform.python_version())
print("urllib:", hasattr(urllib.request, "urlopen"))
'''


def _pyinstaller_available():
    return importlib.util.find_spec("PyInstaller") is not None


@pytest.mark.skipif(not _pyinstaller_available(),
                    reason='PyInstaller is not installed here')
def test_sr_t09_frozen_run_only_child(tmp_path):
    # the build: the real hook (hooks/) carries the standard library
    # into the bundle, the real run_only_child runs the snippet
    dist = tmp_path / "dist"
    work = tmp_path / "build"
    entry = tmp_path / "scratch_run_replica.py"
    entry.write_text(_FROZEN_ENTRY, encoding="utf-8")
    (tmp_path / "hooks").mkdir()
    build = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm",
         "--onefile", "--windowed", "--distpath", str(dist),
         "--workpath", str(work), "--specpath", str(tmp_path),
         "--additional-hooks-dir", str(REPO_ROOT / "hooks"),
         "--paths", str(REPO_ROOT), "--name", "scratch-run-replica",
         str(entry)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout[-2000:] + build.stderr[-2000:]
    if _windows():
        app = dist / "scratch-run-replica.exe"
    else:
        app = dist / "scratch-run-replica"
    assert app.is_file(), str(list(dist.iterdir()))
    # the run: the app re-starts itself in the run-only mode
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "main.py").write_text(_FROZEN_CHILD_SNIPPET,
                                     encoding="utf-8")
    env = scratch.build_env(os.environ, _windows(), str(run_dir))
    proc = subprocess.run(
        [str(app), scratch.SCRATCH_RUN_ARG, str(run_dir)],
        capture_output=True, text=True, timeout=300, env=env,
        cwd=str(run_dir))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.splitlines()
    assert any(line.startswith("exe:") for line in lines), proc.stdout
    # the child's own executable is the app itself
    exe_line = next(line for line in lines if line.startswith("exe:"))
    child_exe = exe_line.split("exe:", 1)[1].strip()
    assert Path(child_exe).resolve() == app.resolve(), child_exe
    assert any(line.startswith("stdlib: 3.") for line in lines), \
        proc.stdout
    assert any("urllib: True" in line for line in lines), proc.stdout
    # a snippet with a nonzero exit carries the exit code out
    (run_dir / "main.py").write_text(
        "import sys; sys.exit(4)\n", encoding="utf-8")
    proc = subprocess.run(
        [str(app), scratch.SCRATCH_RUN_ARG, str(run_dir)],
        capture_output=True, text=True, timeout=300, env=env,
        cwd=str(run_dir))
    assert proc.returncode == 4, (proc.returncode, proc.stdout)


def test_sr_t09b_run_only_child_in_process(tmp_path, monkeypatch):
    # the child function itself, headless and unfrozen: the dispatch
    # chdirs, runs main.py and answers the exit code
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "main.py").write_text(
        "import sys\n"
        "print('argv', sys.argv)\n"
        "print('cwd', __import__('os').getcwd())\n",
        encoding="utf-8")
    child_script = (
        "import sys; sys.path.insert(0, r'%s');\n"
        "import sieve_tray_scratch as s;\n"
        "sys.exit(s.run_only_child(sys.argv[1]))" % str(REPO_ROOT))
    code = subprocess.run(
        [sys.executable, "-c", child_script, str(run_dir)],
        capture_output=True, text=True, timeout=120,
        env=dict(os.environ, QT_QPA_PLATFORM="offscreen",
                 PYTHONPATH=str(REPO_ROOT)))
    assert code.returncode == 0, code.stdout + code.stderr
    assert "argv ['main.py']" in code.stdout
    assert str(run_dir) in code.stdout
    # a syntax error answers exit 1 on stderr, never an exception out
    (run_dir / "main.py").write_text("def broken(:\n", encoding="utf-8")
    code = subprocess.run(
        [sys.executable, "-c", child_script, str(run_dir)],
        capture_output=True, text=True, timeout=120,
        env=dict(os.environ, QT_QPA_PLATFORM="offscreen",
                 PYTHONPATH=str(REPO_ROOT)))
    assert code.returncode == 1 and "SyntaxError" in code.stderr


# ---------------------------------------------------------------------------
# SR-T10..T11: the registration (the draw/history shape, the card),
# the docs and the i18n completeness over the closed vocabularies
# ---------------------------------------------------------------------------

def test_sr_t10_registration_and_docs():
    import sieve_tray_gui as gui
    d = next(d for d in gui.PAGE_DEFS if d["key"] == "scratch")
    assert d["name_key"] == "scratch_tab" and d["tip_key"] == "scratch_tip"
    # no drop lanes: the draw / history shape
    assert "folder_input" not in d and "file_exts" not in d
    assert "file_delivers" not in d
    assert dict(gui.START_CARDS)["start_card_notes"][-1] == "scratch"
    # the page never joins the drop candidates: no folder, no file
    import tempfile
    folder = Path(tempfile.mkdtemp()) / "scratch-drop"
    folder.mkdir()
    any_file = folder / "snippet.py"
    any_file.write_text("print(1)\n", encoding="utf-8")
    cands = gui.drop_candidates([folder, any_file])
    assert all(c[0] != "scratch" for c in cands)
    # the page-registry wording stays in step with the table
    registry = (REPO_ROOT / "docs" / "page-registry.md").read_text(
        encoding="utf-8")
    assert "Sieve Tray 2.38.0" in registry
    assert "`scratch` は `grp_notes` の見出しの下" in registry
    for lang in ("en", "ja"):
        assert tr(lang, "scratch_tab") != "scratch_tab"
        assert tr(lang, "scratch_tip") != "scratch_tip"
    names = [tr("en", entry["name_key"]) for entry in gui.PAGE_DEFS]
    assert len(names) == len(set(names))


def test_sr_t11_i18n_completeness():
    # the ja and the en sets carry exactly the same keys (no missing,
    # no extra) - the global pair test pins the sets; this one pins
    # every scratch key's presence and its non-identity
    en, ja = set(STRINGS["en"]), set(STRINGS["ja"])
    scratch_keys = {k for k in en if k.startswith("scratch_")}
    expected = {
        "scratch_tab", "scratch_tip", "scratch_desc", "scratch_guard",
        "scratch_lang_python", "scratch_lang_node", "scratch_lang_c",
        "scratch_lang_c++", "scratch_lang_label", "scratch_timeout_label",
        "scratch_timeout_value", "scratch_run", "scratch_run_tooltip",
        "scratch_stop", "scratch_stop_tooltip", "scratch_code_label",
        "scratch_stdin_label", "scratch_stdout_label",
        "scratch_stderr_label",
    }
    expected |= {f"scratch_word_{w}" for w in scratch.result_words()}
    expected |= {"scratch_reason_missing", "scratch_result_exit_code",
                 "scratch_result_bundled", "scratch_result_dropped_out",
                 "scratch_result_dropped_err"}
    assert scratch_keys == expected, (scratch_keys ^ expected)
    for key in sorted(scratch_keys):
        assert STRINGS["en"][key] and STRINGS["ja"][key], key
        assert STRINGS["en"][key] != key and STRINGS["ja"][key] != key, key
    # the notice rides both languages with the same promise
    assert "permissions" in STRINGS["en"]["scratch_guard"]
    assert "権限" in STRINGS["ja"]["scratch_guard"]


# ---------------------------------------------------------------------------
# SR-T12..T13: the editor flow (the real action, the caret's enabled
# state, the note unchanged) and the scratch page's real clicks
# ---------------------------------------------------------------------------

_EDITOR_VAULT_FILES = {
    "blocks.md": (
        "before\n"
        "\n"
        "```py\n"
        "print('from-block')\n"
        "```\n"
        "\n"
        "after the fence\n"
        "\n"
        "```rust\n"
        "let x = 1;\n"
        "```\n"
    ),
}


def _editor_window_with_blocks(tmp_path):
    """The editor window over a vault with one note of two blocks
    (the rn helper's synchronous index injection)."""
    vault = tmp_path / "vault"
    vault.mkdir(parents=True)
    for name, body in _EDITOR_VAULT_FILES.items():
        (vault / name).write_text(body, encoding="utf-8")
    win = _editor_window(tmp_path, vault)
    win.show()
    QApplication.instance().processEvents()
    return win


def _caret_to_line(page, line_no):
    widget = page._current_editor()
    cursor = widget.textCursor()
    cursor.setPosition(
        widget.document().findBlockByNumber(line_no - 1).position())
    widget.setTextCursor(cursor)


def test_sr_t12_editor_code_block_flow(tmp_path):
    _require_qt()
    win = _editor_window_with_blocks(tmp_path)
    page = win.editor_page
    page.editor_stack.setCurrentWidget(page.editor_pane)
    try:
        page.open_note_relpath("blocks.md")
        QApplication.instance().processEvents()
        widget = page._current_editor()
        assert widget is not None
        # the file reads: 1 before / 2 blank / 3 ```py / 4 print /
        # 5 ``` / 6 blank / 7 after / 8 blank / 9 ```rust / 10 let /
        # 11 ```
        _caret_to_line(page, 1)  # 'before' - outside every block
        QApplication.instance().processEvents()
        assert not page._act_code_scratch.isEnabled()
        _caret_to_line(page, 4)  # inside the python block
        QApplication.instance().processEvents()
        assert page._act_code_scratch.isEnabled()
        page._open_code_block_in_scratch()
        QApplication.instance().processEvents()
        # the scratch page holds the block and the language, the note
        # keeps its own text
        assert win.scratch_page.scratch_code_edit.toPlainText() == \
            "print('from-block')"
        assert win.scratch_page.scratch_lang_combo.currentData() == \
            "python"
        assert widget.toPlainText() == _EDITOR_VAULT_FILES["blocks.md"]
        assert page._act_code_scratch.shortcut().toString() in \
            ("Ctrl+Shift+X", "Meta+Shift+X")
        # the open fence line counts as inside the block too
        _caret_to_line(page, 3)
        QApplication.instance().processEvents()
        assert page._act_code_scratch.isEnabled()
        # the unknown label keeps the page's current language choice
        _caret_to_line(page, 10)  # inside the rust block
        QApplication.instance().processEvents()
        assert page._act_code_scratch.isEnabled()
        page._open_code_block_in_scratch()
        QApplication.instance().processEvents()
        assert win.scratch_page.scratch_code_edit.toPlainText() == \
            "let x = 1;"
        assert win.scratch_page.scratch_lang_combo.currentData() == \
            "python"  # rust maps to nothing; the choice stays
        # back outside: the action disables itself again
        _caret_to_line(page, 7)
        QApplication.instance().processEvents()
        assert not page._act_code_scratch.isEnabled()
    finally:
        win.close()


def test_sr_t13_scratch_page_run_click(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("scratch")
    win.show()
    QApplication.instance().processEvents()
    page = win.scratch_page
    try:
        # the guard is the page's first line
        assert page.scratch_guard_label.text() == tr("ja", "scratch_guard")
        # the closed timeout choices, the default 10 s in the middle
        choices = [page.scratch_timeout_combo.itemData(i)
                   for i in range(page.scratch_timeout_combo.count())]
        assert choices == [5, 10, 30, 60]
        assert page.scratch_timeout_combo.currentData() == 10
        languages = [page.scratch_lang_combo.itemData(i)
                     for i in range(page.scratch_lang_combo.count())]
        assert languages == ["python", "node", "c", "c++"]
        # a real run through the real buttons
        page.scratch_code_edit.setPlainText("print(1+1)")
        page.scratch_stdin_edit.setPlainText("")
        assert not page.scratch_stop_button.isEnabled()
        _click(QApplication.instance(), page.scratch_run_button)
        assert page.scratch_run_button.isEnabled() is False
        assert page.scratch_stop_button.isEnabled() is True
        assert _pump(lambda: page.scratch_run_button.isEnabled())
        assert page.scratch_stdout_edit.toPlainText() == "2\n"
        assert page.scratch_stderr_edit.toPlainText() == ""
        assert page.scratch_result_label.text().startswith(
            tr("ja", "scratch_word_ok"))
        assert not page.scratch_stop_button.isEnabled()
        # the exit code line rides the result
        page.scratch_code_edit.setPlainText("import sys; sys.exit(3)")
        _click(QApplication.instance(), page.scratch_run_button)
        assert _pump(lambda: page.scratch_run_button.isEnabled())
        assert page.scratch_result_label.text().startswith(
            tr("ja", "scratch_word_exit_nonzero"))
        assert tr("ja", "scratch_result_exit_code", n=3) in \
            page.scratch_result_label.text()
    finally:
        win.close()


def test_sr_t13b_scratch_page_stop_click(tmp_path):
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("scratch")
    win.show()
    QApplication.instance().processEvents()
    page = win.scratch_page
    try:
        # the page's panes fill when the run ends (no streaming), so
        # the stop's verdict is the result word itself: the timeout
        # choice sits at its longest (60 s) and the stop must end the
        # run inside the pump's 30 s ceiling - a missed kill would
        # answer timeout, never exit_nonzero
        page.scratch_code_edit.setPlainText(
            "import time\nprint('slow', flush=True)\ntime.sleep(600)\n")
        page.scratch_timeout_combo.setCurrentIndex(3)
        _click(QApplication.instance(), page.scratch_run_button)
        assert _pump(lambda: not page.scratch_run_button.isEnabled())
        # the poll waits for the run's child handle: the click then
        # decides the end, the 60 s timeout never competes
        deadline = time.time() + 15
        while time.time() < deadline and \
                page._scratch_worker.runner._popen is None:
            time.sleep(0.05)
        assert page._scratch_worker.runner._popen is not None
        _click(QApplication.instance(), page.scratch_stop_button)
        assert _pump(lambda: page.scratch_run_button.isEnabled(),
                     limit=3000)
        assert page.scratch_result_label.text().startswith(
            tr("ja", "scratch_word_exit_nonzero"))
        assert not page.scratch_stop_button.isEnabled()
    finally:
        win.close()


def test_sr_t13c_scratch_page_runtime_missing(tmp_path, monkeypatch):
    _require_qt()
    import sieve_tray_gui as gui
    from sieve_tray_storage import Storage
    win = gui.MainWindow(storage=Storage(str(tmp_path / "history.db")),
                         lang="ja")
    win._select_page("scratch")
    win.show()
    QApplication.instance().processEvents()
    page = win.scratch_page
    try:
        missing = {"found": False, "path": None, "version": None,
                   "reason": "missing", "bundled": False}
        monkeypatch.setattr(scratch, "detect_runtime", lambda *_a, **_k:
                            missing)
        page.scratch_code_edit.setPlainText("print(1)")
        _click(QApplication.instance(), page.scratch_run_button)
        assert _pump(lambda: page.scratch_run_button.isEnabled())
        result = page.scratch_result_label.text()
        assert result.startswith(tr("ja", "scratch_word_runtime_missing"))
        assert tr("ja", "scratch_reason_missing") in result
    finally:
        win.close()


# ---------------------------------------------------------------------------
# SR-T14: the wheel smoke - the installed wheel carries the scratch
# module, the pure decisions and the page's registration
# ---------------------------------------------------------------------------

SMOKE_SCRIPT = """\
import json, os, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import sieve_tray_scratch as scratch
out = {
    "words": list(scratch.result_words()),
    "block": scratch.code_block_at('a\\n```py\\nprint(1)\\n```\\nb', 3),
    "label": scratch.language_for_label('py'),
    "truncate": [scratch.truncate_output(b'abcdef', 4)[0].decode(),
                 scratch.truncate_output(b'abcdef', 4)[1]],
    "classify": scratch.classify(0, False, False),
    "plan": scratch.run_plan('c', '/usr/bin/gcc', False),
    "env": scratch.build_env({'PATH': '/x', 'SECRET_TOKEN': 's'},
                             False, '/run'),
    "ids": list(scratch.LANGUAGE_IDS),
}
print(json.dumps(out))
"""


def test_sr_t14_wheel_smoke(tmp_path):
    import venv as venv_mod
    dist = tmp_path / "dist"
    build = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps",
         "--no-build-isolation", "-w", str(dist), str(REPO_ROOT)],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = list(dist.glob("sieve_tray-*.whl"))
    assert len(wheels) == 1
    venv_dir = tmp_path / "venv"
    venv_mod.create(str(venv_dir), with_pip=True)
    py = venv_dir / ("bin/python" if sys.platform != "win32"
                     else "Scripts/python.exe")
    proc = subprocess.run(
        [str(py), "-m", "pip", "install", "--no-deps", str(wheels[0])],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    # the wheel's own module list carries the scratch module, and the
    # wheel's version is the tree's own (the ocr module's wheel check
    # rides the 2.31.0 test file, which installs pypdf for it)
    proc = subprocess.run(
        [str(py), "-c",
         "import sieve_tray_scratch, sieve_tray; "
         "print(sieve_tray.__version__)"],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    import sieve_tray as tray_tree
    assert proc.stdout.strip() == tray_tree.__version__
    proc = subprocess.run(
        [str(py), "-c", SMOKE_SCRIPT],
        capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=""))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out = json.loads(proc.stdout[proc.stdout.index("{"):])
    assert out["words"] == ["ok", "exit_nonzero", "timeout",
                            "compile_failed", "runtime_missing"]
    assert out["block"] == ["py", "print(1)", 3]
    assert out["label"] == "python"
    assert out["truncate"] == ["abcd", 2]
    assert out["classify"] == "ok"
    assert out["plan"] == [["/usr/bin/gcc", "main.c", "-o", "main"],
                           ["./main"]]
    assert out["env"] == {"PATH": "/x", "HOME": "/run"}
    assert out["ids"] == ["python", "node", "c", "c++"]
