"""Run a lite script in this process, as `python3 cartoagent_lite/<name>.py ARGS` would run it, and give back what
subprocess.run(..., capture_output=True, text=True) gives: returncode, stdout and stderr.

A new Python for every call costs about half a second of imports (numpy, pandas, matplotlib); the tests call the
scripts hundreds of times. Here the script's own `if __name__ == "__main__":` block runs in the module's namespace,
with sys.argv, the environment and the working folder set for the call, so the options that session_log adds
(--step, --title, --role) and the log are those of a real run. What a new process would start without is reset:
the per-process caches of punkst_run, the page of figstyle and the open figures. Keep one subprocess run per script
family in the tests: that one also checks the file runs as a script.
"""

import contextlib
import importlib
import io
import os
import subprocess
import sys
import traceback

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

_BLOCKS = {}


def _main_block(module):
    """The compiled body of the module's last top-level `if __name__ == "__main__":` block."""
    path = module.__file__
    if path not in _BLOCKS:
        lines = open(path, encoding="utf-8").read().splitlines()
        start = max(i for i, ln in enumerate(lines) if ln.startswith("if __name__ == ") and "__main__" in ln)
        body = []
        for ln in lines[start + 1:]:
            if ln.strip() and not ln.startswith((" ", "\t")):
                break
            body.append(ln[4:] if ln.startswith("    ") else ln.lstrip())
        _BLOCKS[path] = compile("\n" * (start + 1) + "\n".join(body) + "\n", path, "exec")
    return _BLOCKS[path]


def _fresh_process_state():
    from cartoagent_lite import punkst_run
    for cache in (punkst_run._REQUIRED, punkst_run._KEEPS, punkst_run._OPTIONS):
        cache.clear()


def run(script, argv, env=None, cwd=None):
    """script: a module name of cartoagent_lite ("maps"), a module, or the path of a script in cartoagent_lite/.
    env: variables to set (a value None removes the variable) for this call only. -> CompletedProcess."""
    if isinstance(script, str):
        name = os.path.splitext(os.path.basename(script))[0]
        module = importlib.import_module(f"cartoagent_lite.{name}")
    else:
        module = script
    code = _main_block(module)
    from cartoagent_lite import figstyle
    saved_env = {k: os.environ.get(k) for k in (env or {})}
    saved = (sys.argv, os.getcwd(), list(figstyle._STYLED), list(figstyle._PAGE))
    out, err = io.StringIO(), io.StringIO()
    rc = 0
    try:
        for k, v in (env or {}).items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = str(v)
        if cwd:
            os.chdir(cwd)
        sys.argv = [module.__file__, *[str(a) for a in argv]]
        _fresh_process_state()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                exec(code, dict(vars(module), __name__="__main__"))
            except SystemExit as e:
                if e.code is None:
                    rc = 0
                elif isinstance(e.code, int):
                    rc = e.code
                else:                                       # sys.exit("a sentence"): printed, exit status 1
                    print(e.code, file=sys.stderr)
                    rc = 1
            except Exception:                               # what Python prints for an uncaught error
                traceback.print_exc()
                rc = 1
    finally:
        sys.argv = saved[0]
        os.chdir(saved[1])
        figstyle._STYLED[:] = saved[2]
        figstyle._PAGE[:] = saved[3]
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if "matplotlib.pyplot" in sys.modules:
            sys.modules["matplotlib.pyplot"].close("all")
    return subprocess.CompletedProcess([sys.executable, module.__file__, *argv], rc, out.getvalue(), err.getvalue())
