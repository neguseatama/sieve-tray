# The Scratch Run page's frozen build: the run-only child (the app
# re-started with --scratch-run) runs the user's main.py inside the
# frozen interpreter, so the build must carry the whole standard
# library - the user's code imports what the GUI entry never did
# (measured 2.30.0: without this hook a frozen child answers
# `import platform` with ModuleNotFoundError).
#
# The hook hangs on sieve_tray_scratch (a real module the GUI entry
# imports): PyInstaller fires module hooks only for modules, not for
# the entry script itself.
#
# The list rides sys.stdlib_module_names (Python 3.10+) plus the
# package submodules of every top-level name that imports cleanly.
# Names that fail to import (tkinter without tcl on the build host,
# the skipped toys) stay out - a missing one shows up as the run's
# own import error in the stderr pane, not as a build failure.
import importlib
import pkgutil
import sys

_SKIP = {"__main__", "antigravity", "this"}


def _stdlib_imports():
    names = []
    for top in sorted(sys.stdlib_module_names):
        if top.startswith("_") or top in _SKIP:
            continue
        try:
            mod = importlib.import_module(top)
        except Exception:
            continue
        names.append(top)
        paths = getattr(mod, "__path__", None) or []
        for module in pkgutil.iter_modules(paths):
            names.append(f"{top}.{module.name}")
    return names


hiddenimports = _stdlib_imports()
