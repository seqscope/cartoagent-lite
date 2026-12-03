#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order: a log of the runs, numbered
#   step folders, one page). Transform: author. See PROVENANCE.tsv.
"""session_log — one line per run in the results folder, and numbered step folders.

A lite script ends with

    sys.exit(session_log.run(main, "what the script makes"))

and gains two options, with nothing else changed:

    --step [NAME]   put the files of this run into <results folder>/<NN>-<NAME>/. The results folder is --out-dir
                    (default: results). NN is the next step number, two digits. NAME defaults to the script's
                    name. Give NAME, or put --step last: a bare --step takes the next word as its name.
    --title TEXT    the one-line title of this run in the log and on the page (default: what the script makes).

Where a script already has an option --step or --title that means something else, the two are written
--session-step and --session-title (these two long forms work on every script).

The two options are not listed one by one in a script's --help, which names the options the script's skill
explains; the last line of the help points to docs/presenting_results.md, which describes them.

The log is the file results.log.jsonl, one JSON object per line. Where it is kept:

    with --step      in the results folder (--out-dir), beside the numbered folders. The first run with --step
                     starts the log.
    without --step   in the nearest folder, from --out-dir up to three folders above it, that already holds a
                     log (not above the current folder when --out-dir is inside it). When there is none, the run is not logged and
                     the script writes exactly the files it wrote before this module existed.

The step number of a run is one more than the highest number in the log and on the numbered folders beside it.
An entry holds: step, time, script, command (the sub-command), command_line, title, folder, numbered (true when
--step made the folder), files (path from the log's folder, and kind: figure, table, caption, settings, bookmark,
roi or text) and datasets. The files of a run are the files of its folder that were written during the run.

A run that fails is not a step. With --step: an empty numbered folder is removed; a folder that already holds
files is renamed failed-<NN>-<NAME>/ (kept apart, never counted), the log gets one line marked "failed": true, and
the number is free for the next run. Without --step (a run that is logged): its files stay where it wrote them,
since they share a folder with others, and the log gets one line marked "failed": true that lists them, so that
report.py marks them and no later run takes them. read_log passes over the failed lines; read_failed returns them.

The files of a run are the files of its folder changed since the run began. A file changed earlier in the same
second counts only when no earlier line of the log (a failed one included) lists it, so a run never takes a file
of the run before it.

Names report.py uses for itself: at the top of the log's folder, the log, notes.md, and an index.html, index.md,
<name>-summary.html or <name>-results.zip that report.py wrote (it marks them) are never files of a run. The same
names anywhere else, or such a file that a script wrote itself, are files like any other.

A log that cannot be written never fails the script: one warning line is printed. Runs are expected one after the
other; two runs at the same moment may get the same number.

report.py reads the log and writes the summary page, index.md and the ZIP of the results.
"""

import argparse
import datetime
import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

LOG_NAME = "results.log.jsonl"
NOTES_NAME = "notes.md"
PAGE_NAMES = ("index.html", "index.md")
SUMMARY_END = "-summary.html"        # report.py writes <session name>-summary.html and <session name>-results.zip
ZIP_END = "-results.zip"
REPORT_MARK = "cartoagent-lite report"   # report.py marks the files it writes with this
FAILED_PREFIX = "failed-"            # the folder of a step that failed: failed-<NN>-<NAME>
DEFAULT_ROOT = "results"
LEVELS_UP = 3                        # a run without --step looks for a log this many folders above --out-dir
MAX_FILES = 500                      # more files than this in one run: the first ones are listed, the count is kept
STEP_FOLDER = re.compile(r"^(\d{2,})-")
HELP_LINE = ("Results in order: this script also takes the two options for numbered steps and a title that "
             "docs/presenting_results.md describes.")

_FIGURES = (".png", ".pdf", ".svg", ".jpg", ".jpeg", ".gif", ".webp")
_TABLES = (".tsv", ".csv", ".tsv.gz", ".csv.gz", ".parquet")


def kind_of(name):
    """The kind of a result file, from its name."""
    n = name.lower()
    if n.endswith(".caption.md"):
        return "caption"
    if ".bookmark." in n:
        return "bookmark"
    if n.endswith((".geojson", ".geojson.gz")):
        return "roi"
    if ".settings." in n or n.endswith(("_settings.yaml", "_settings.yml", "_settings.json")):
        return "settings"
    if n.endswith(_FIGURES):
        return "figure"
    if n.endswith(_TABLES):
        return "table"
    if n.endswith((".yaml", ".yml", ".json")):
        return "settings"
    if n.endswith((".md", ".txt")):
        return "text"
    return "file"


def is_page(name):
    """True for a name that report.py writes into the results folder: index.html, index.md, <name>-summary.html
    and <name>-results.zip. Whether a file of that name is one report.py wrote: written_by_report."""
    return name in PAGE_NAMES or name.endswith((SUMMARY_END, ZIP_END))


def written_by_report(path):
    """True when the file at `path` is one report.py wrote: it carries REPORT_MARK (an earlier index.md without
    the mark is known by its words). False for a file of the user's or of a script, and for a missing file."""
    p = Path(path)
    try:
        if not p.is_file() or p.is_symlink():
            return False
        if p.name.endswith(".zip"):
            import zipfile
            with zipfile.ZipFile(p) as z:
                return z.comment == REPORT_MARK.encode("ascii")
        with open(p, encoding="utf-8", errors="replace") as fh:
            head = fh.read(4000)
        if p.name.endswith(".md"):
            with open(p, "rb") as fh:
                fh.seek(max(0, p.stat().st_size - 200))
                tail = fh.read().decode("utf-8", errors="replace")
            return REPORT_MARK in tail or ", in the order they were run. File paths start at the folder" in head
        return REPORT_MARK in head
    except Exception:
        return False


def read_log(root, failed=False):
    """The steps of the log in a folder, in the order written. Lines that are not JSON objects are passed over,
    and so are the lines of runs that failed; with failed=True only those are returned, and with failed=None
    every line. The files of a line are made whole: an item without a path is passed over, and one without a
    kind gets the kind of its name."""
    path = Path(root) / LOG_NAME
    entries = []
    if not path.is_file():
        return entries
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not (isinstance(e, dict) and isinstance(e.get("step"), int) and not isinstance(e["step"], bool)):
                continue
            if failed is not None and bool(e.get("failed")) != failed:
                continue
            files = e.get("files") if isinstance(e.get("files"), list) else []
            e["files"] = [{**f, "path": f["path"].strip("/"),
                           "kind": f.get("kind") if isinstance(f.get("kind"), str) else
                           kind_of(f["path"].rsplit("/", 1)[-1])}
                          for f in files if isinstance(f, dict) and isinstance(f.get("path"), str) and
                          f["path"].strip("/")]
            entries.append(e)
    return entries


def read_failed(root):
    """The lines of the runs with --step that failed after they had written files."""
    return read_log(root, failed=True)


def next_step(root):
    """One more than the highest step number in the log of this folder and on its numbered folders. A run that
    failed (a line marked failed, a folder failed-<NN>-<NAME>) does not count."""
    root = Path(root)
    last = max([e["step"] for e in read_log(root)], default=0)
    if root.is_dir():
        for child in root.iterdir():
            m = STEP_FOLDER.match(child.name)
            if m and child.is_dir():
                last = max(last, int(m.group(1)))
    return last + 1


def log_folder(out_dir):
    """Where a run without --step is logged: the nearest folder that holds a log, from out_dir up to LEVELS_UP
    folders above it (not above the current folder when out_dir is inside it), or None when there is none."""
    out = Path(out_dir).resolve()
    cwd = Path.cwd().resolve()
    inside = cwd == out or cwd in out.parents
    folder = out
    for _ in range(LEVELS_UP + 1):
        if (folder / LOG_NAME).is_file():
            return folder
        if folder.parent == folder or (inside and folder == cwd):
            break
        folder = folder.parent
    return None


def safe_name(text):
    """A folder name: letters, digits, '.', '_' and '-'."""
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", str(text)).strip("-.")
    return name[:60] or "step"


def files_written(folder, since, root, taken=()):
    """The files below `folder` changed since the time `since`, as [{'path': from root, 'kind'}], in the order of
    a listing (the files of a folder by name, then its folders by name).

    A file changed at or after `since` counts. A file changed before `since` but in the same second counts too (a
    disk may keep times to the second only), unless its path is in `taken`: the paths that earlier lines of the
    log list. The folders of failed steps are passed over unless `folder` is one. At the top of `root` the log,
    notes.md and the files report.py wrote are passed over; elsewhere every name counts."""
    folder, root = Path(folder).resolve(), Path(root).resolve()
    whole = float(int(since))
    found = []
    for base, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__" and
                         not (d.startswith(FAILED_PREFIX) and Path(base) == root))
        top = Path(base) == root
        for n in sorted(names):
            if n == ".DS_Store" or (top and (n in (LOG_NAME, NOTES_NAME) or
                                             (is_page(n) and written_by_report(Path(base) / n)))):
                continue
            p = Path(base) / n
            try:
                changed = p.stat().st_mtime
            except OSError:
                continue
            rel = p.relative_to(root).as_posix()
            if changed < whole or (changed < since and rel in taken):
                continue
            found.append({"path": rel, "kind": kind_of(n)})
    return found


def append(root, entry):
    """Write one entry at the end of the log of `root`."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with open(root / LOG_NAME, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------------------------------- the options


def _children(parser):
    """The sub-command parsers of a parser, with the name under which the sub-command is kept."""
    out = []
    for a in parser._actions:
        if isinstance(a, argparse._SubParsersAction):
            seen = set()
            for sub in a.choices.values():
                if id(sub) not in seen:
                    seen.add(id(sub))
                    out.append((a.dest, sub))
    return out


def _has(parser, option):
    return option in parser._option_string_actions


def _taken(parser, option, above):
    """Is the option already used by this parser, one above it or one below it?"""
    if above or _has(parser, option):
        return True
    return any(_taken(sub, option, False) for _, sub in _children(parser))


def add_options(parser, printed=False, _above=(False, False), _state=None):
    """Add --step and --title to every parser (or sub-command parser) that has --out-dir. With printed=True a
    parser without sub-commands and without --out-dir gets --out-dir as well. Returns {'dests': the names under
    which sub-commands are kept, 'made_out_dir': parsers that got --out-dir here}."""
    state = _state if _state is not None else {"dests": [], "added": 0}
    children = _children(parser)
    for dest, _ in children:
        if dest and dest not in state["dests"]:
            state["dests"].append(dest)
    has_out = _has(parser, "--out-dir")
    if printed and not has_out and not children:
        parser.add_argument("--out-dir", default=None, metavar="DIR", dest="session_out_dir", help=argparse.SUPPRESS)
        has_out = True
    step_above, title_above = _above
    if has_out and not _has(parser, "--session-step"):
        # Not listed one by one in --help (the help of a script names the options its skill explains); one line
        # at the end of the help says where they are described.
        names = ["--session-step"] if _taken(parser, "--step", step_above) else ["--step", "--session-step"]
        parser.add_argument(*names, nargs="?", const="", default=None, metavar="NAME", dest="session_step",
                            help=argparse.SUPPRESS)
        names = ["--session-title"] if _taken(parser, "--title", title_above) else ["--title", "--session-title"]
        parser.add_argument(*names, default=None, metavar="TEXT", dest="session_title", help=argparse.SUPPRESS)
        parser.epilog = (parser.epilog + "\n\n" if parser.epilog else "") + HELP_LINE
        state["added"] += 1
    for _, sub in children:
        add_options(sub, printed, (step_above or _has(parser, "--step"), title_above or _has(parser, "--title")),
                    state)
    return state


def _out_dir_given(argv):
    for t in argv:
        head = str(t).split("=", 1)[0]
        if len(head) >= 5 and head.startswith("--o") and "--out-dir".startswith(head):
            return True
    return False


class _Tee:
    """Writes to the terminal and keeps a copy."""

    def __init__(self, stream):
        self.stream, self.kept = stream, []

    def write(self, text):
        self.kept.append(text)
        return self.stream.write(text)

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


def _warn(what, why):
    print(f"warning: {what} ({why}).", file=sys.stderr)


def _datasets(ns):
    """The Datasets a run names: --dataset, --datasets, and an address given as REF, --a or --b."""
    found = []
    for key in ("dataset", "datasets", "ref", "a", "b"):
        v = getattr(ns, key, None)
        for item in (v if isinstance(v, (list, tuple)) else [v]):
            if not isinstance(item, str) or not item.strip():
                continue
            item = item.strip()
            if key in ("ref", "a", "b"):
                m = re.match(r"^((?:s3|https?)://\S+?\.ya?ml)(?::[^/]*)?$", item)
                if not m:
                    continue
                item = m.group(1)
            if item not in found:
                found.append(item)
    return found


def _taken_paths(root):
    """The paths that the lines of the log list, those of runs that failed included."""
    return {f["path"] for e in read_log(root, failed=None) for f in e["files"]}


def _failed_entry(st, script, title, code, step, folder, root, numbered, files):
    ns = st["ns"]
    cmd = _command(ns, st["dests"])
    words = title.get(cmd, title.get(None)) if isinstance(title, dict) else title
    text = getattr(ns, "session_title", None) or words or os.path.splitext(script)[0].replace("_", " ")
    entry = {
        "step": step,
        "failed": True,
        "exit": code if isinstance(code, int) else None,
        "time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "script": script,
        "command": cmd,
        "command_line": shlex.join(["python3", sys.argv[0], *st["argv"]]),
        "title": " ".join(str(text).split()),
        "folder": folder,
        "numbered": numbered,
        "files": files[:MAX_FILES],
        "datasets": _datasets(ns),
    }
    if len(files) > MAX_FILES:
        entry["files_in_all"] = len(files)
    append(root, entry)


def _mark_failed(st, script, title, code, t0, printed):
    """A run without --step that failed after writing files into a folder that is logged: the files stay where
    they are (they share the folder with others), and one line marked failed lists them."""
    ns = st["ns"]
    out = getattr(ns, "out_dir", None) if ns is not None else None
    if printed or not out or not Path(str(out)).is_dir():
        return
    try:
        folder = Path(str(out))
        root = log_folder(folder)
        if root is None:
            return
        files = files_written(folder, t0, root, _taken_paths(root))
        if not files:
            return
        rel = Path(os.path.relpath(folder.resolve(), Path(root).resolve())).as_posix()
        _failed_entry(st, script, title, code, next_step(root), rel, root, False, files)
    except Exception as e:
        _warn(f"the failed run was not written to {LOG_NAME}", e)
        return
    print(f"this run failed: the {len(files)} file{'s' if len(files) != 1 else ''} it wrote in {folder.resolve()}/ "
          f"{'are' if len(files) != 1 else 'is'} marked in {Path(root) / LOG_NAME} as written by a run that failed "
          "(not a result).", file=sys.stderr)


def _set_aside(st, script, title, code, t0=None, printed=False):
    """A run that failed. With --step: an empty numbered folder is removed; a folder with files is renamed
    failed-<NN>-<NAME> and one line marked failed is written to the log; the number is free again. Without
    --step: see _mark_failed."""
    if st["folder"] is None:
        if t0 is not None:
            _mark_failed(st, script, title, code, t0, printed)
        return
    folder, root, step = Path(st["folder"]), Path(st["root"]), st["step"]
    try:
        if not folder.is_dir():
            return
        if not any(folder.iterdir()):
            folder.rmdir()
            return
        kept, n = folder.with_name(FAILED_PREFIX + folder.name), 1
        while kept.exists():
            n += 1
            kept = folder.with_name(f"{FAILED_PREFIX}{folder.name}-{n}")
        folder.rename(kept)
    except OSError as e:
        _warn(f"the folder {folder} of the step that failed could not be set aside; remove it before the next "
              "step", e)
        return
    print(f"step {step} failed: the files it wrote are kept in {kept}/ (not a step), and the number {step} is "
          "free for the next run.", file=sys.stderr)
    try:
        _failed_entry(st, script, title, code, step, kept.name, root, True, files_written(kept, 0.0, root))
    except Exception as e:
        _warn(f"the failed run was not written to {LOG_NAME}", e)


def run(main, title=None, name=None, printed=False):
    """Run a script's main() with --step and --title added to its options, then write the log entry.

    title: what the script makes, in a few words; or a dict from sub-command to such words (the key None for the
    rest). name: the default NAME of --step (default: the script's file name). printed=True is for a script that
    prints its result and writes no file: with --step the printed lines are also saved as a text file in the
    numbered folder, and without --step nothing is logged. Returns what main() returned."""
    t0 = time.time()
    script = os.path.basename(sys.argv[0]) or "script"
    st = {"ns": None, "root": None, "folder": None, "step": None, "argv": list(sys.argv[1:]), "dests": []}
    original = argparse.ArgumentParser.parse_args

    def parse_args(self, args=None, namespace=None):
        argparse.ArgumentParser.parse_args = original        # only the script's first parser is touched
        try:
            st["dests"] = add_options(self, printed)["dests"]
        except Exception as e:                               # the script still runs, without the two options
            _warn("the options --step and --title could not be added", e)
            return original(self, args, namespace)
        ns = original(self, args, namespace)
        st["ns"] = ns
        if args is not None:
            st["argv"] = [str(a) for a in args]
        try:
            _place(ns, st, script, name)
        except Exception as e:
            _warn("the numbered folder of --step could not be made, so the files go to --out-dir", e)
        return ns

    tee = None
    argparse.ArgumentParser.parse_args = parse_args
    try:
        if printed:
            tee = sys.stdout = _Tee(sys.stdout)
        try:
            rc = main()
        except SystemExit as e:
            if e.code in (0, None):
                _finish(st, script, title, name, t0, tee)
            else:
                _set_aside(st, script, title, e.code, t0, printed)
            raise
        except BaseException:
            _set_aside(st, script, title, None, t0, printed)
            raise
    finally:
        argparse.ArgumentParser.parse_args = original
        if tee is not None:
            sys.stdout = tee.stream
    if rc is None or rc == 0 or not isinstance(rc, int):
        _finish(st, script, title, name, t0, tee)
    else:
        _set_aside(st, script, title, rc, t0, printed)
    return rc


def _command(ns, dests):
    for d in dests:
        v = getattr(ns, d, None)
        if isinstance(v, str) and v:
            return v
    return None


def _default_name(script, ns, dests, name):
    base = name or os.path.splitext(script)[0].replace("_", "-")
    cmd = _command(ns, dests)
    return f"{base}-{cmd}" if cmd and not name else base


def _place(ns, st, script, name):
    """With --step: make <results folder>/<NN>-<name>/ and send the run's files there."""
    step = getattr(ns, "session_step", None)
    if step is None:
        return
    own = hasattr(ns, "session_out_dir")                     # --out-dir was added here (a script that prints)
    given = getattr(ns, "session_out_dir", None) if own else getattr(ns, "out_dir", None)
    root = Path(str(given)) if given and (own or _out_dir_given(st["argv"])) else Path(DEFAULT_ROOT)
    number = next_step(root)
    folder = root / f"{number:02d}-{safe_name(step or _default_name(script, ns, st['dests'], name))}"
    folder.mkdir(parents=True, exist_ok=True)
    st.update(root=root, folder=folder, step=number)
    if not own:
        old = getattr(ns, "out_dir", None)
        ns.out_dir = folder if isinstance(old, Path) else str(folder)


def _finish(st, script, title, name, t0, tee):
    try:
        _record(st, script, title, name, t0, tee)
    except Exception as e:
        _warn(f"the run was not written to {LOG_NAME}", e)


def _record(st, script, title, name, t0, tee):
    ns = st["ns"]
    if ns is None:
        return
    numbered = st["folder"] is not None
    if numbered:
        root, folder, step = st["root"], st["folder"], st["step"]
        if tee is not None:
            cmd = _command(ns, st["dests"])
            stem = os.path.splitext(script)[0] + (f".{cmd}" if cmd else "")
            (folder / f"{stem}.txt").write_text("".join(tee.kept), encoding="utf-8")
    else:
        out = getattr(ns, "out_dir", None)
        if tee is not None or not out or not Path(str(out)).is_dir():
            return                                           # nothing was written to a results folder
        folder = Path(str(out))
        root = log_folder(folder)
        if root is None:
            return                                           # no log was started with --step: nothing changes
        step = next_step(root)
    files = files_written(folder, t0, root, _taken_paths(root))
    cmd = _command(ns, st["dests"])
    words = title.get(cmd, title.get(None)) if isinstance(title, dict) else title
    text = getattr(ns, "session_title", None) or words or os.path.splitext(script)[0].replace("_", " ")
    rel = Path(os.path.relpath(Path(folder).resolve(), Path(root).resolve())).as_posix()
    entry = {
        "step": step,
        "time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "script": script,
        "command": cmd,
        "command_line": shlex.join(["python3", sys.argv[0], *st["argv"]]),
        "title": " ".join(str(text).split()),
        "folder": rel,
        "numbered": numbered,
        "files": files[:MAX_FILES],
        "datasets": _datasets(ns),
    }
    if len(files) > MAX_FILES:
        entry["files_in_all"] = len(files)
    append(root, entry)
    if numbered:
        print(f"step {step}: {entry['title']} -> {folder} (logged in {Path(root) / LOG_NAME})")
