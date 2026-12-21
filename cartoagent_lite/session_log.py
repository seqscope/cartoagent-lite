#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order: a log of the runs, numbered
#   step folders, one page). Transform: author. See PROVENANCE.tsv.
"""session_log — one line per run in the results folder, and numbered step folders.

A lite script ends with

    sys.exit(session_log.run(main, "what the script makes"))

and gains three options, with nothing else changed:

    --step [NAME]   put the files of this run into <results folder>/<NN>-<NAME>/. The results folder is --out-dir
                    (default: results). NN is the next step number, two digits. NAME defaults to the script's
                    name. Give NAME, or put --step last: a bare --step takes the next word as its name.
    --title TEXT    the one-line title of this run in the log and on the page (default: what the script makes).
    --role result|working
                    what the step is on the page. "result": a figure the reader came for; the page lists it under
                    "Main figures" and keeps it large. "working": material made on the way (an overview to find a
                    field, a trial picture); the page shows it folded and makes it small first. Default: what the
                    script says for itself (run(..., role=...)), else no mark, and report.py decides from the
                    files (a figure with a caption file is a result).

Where a script already has an option --step, --title or --role that means something else, they are written
--session-step, --session-title and --session-role (these long forms work on every script).

The options are not listed one by one in a script's --help, which names the options the script's skill
explains; the last line of the help points to docs/presenting_results.md, which describes them.

The same step again. A run without --step whose --out-dir is the numbered folder of a step of the log (or a
folder inside it) is that step again: its line gets the step's number, and the step's title and role unless
--title or --role is given. report.py shows the lines of one number as one step. One exception: a run of
another script or command whose own role (--role, or what the script says) is not that step's role, such as a
comparison grid drawn from a spec that lies in the folder of a gene table, is a step of its own. It gets the
next number, its own title and role, and its line says "in_folder_of": the number of the step whose folder holds
its files (they stay there). A later run of the same script and command into that folder is that step again.

What a script may tell the log while it runs (both do nothing when the run is not logged):

    session_log.add_datasets(addresses)   the Datasets this run used, when they are not given as options (they
                                          were read from a spec file, a table, a search). Catalog addresses.
    session_log.set_title(text)           a default title built from what the run did ("<structure> on 5
                                          technologies"); --title still wins.

Datasets are also read from a YAML or JSON file given as the value of an option (a spec): every catalog address
in it is recorded.

The log is the file results.log.jsonl, one JSON object per line. Where it is kept:

    with --step      in the results folder (--out-dir), beside the numbered folders. The first run with --step
                     starts the log.
    without --step   in the nearest folder, from --out-dir up to three folders above it, that already holds a
                     log (not above the current folder when --out-dir is inside it). When there is none, the run is not logged and
                     the script writes exactly the files it wrote before this module existed.

The step number of a run is one more than the highest number in the log and on the numbered folders beside it.
An entry holds: step, time, script, command (the sub-command), command_line, title, folder, numbered (true when
--step made the folder), files (path from the log's folder, and kind: figure, table, caption, settings, bookmark,
roi or text), datasets, role (only when the run or its script gave one), again (true for a run into the folder
of an earlier step that is that step again) and in_folder_of (a step of its own in the folder of step N). The files of a run are the files of its folder that were written during the run.

A run that fails is not a step. With --step: an empty numbered folder is removed; a folder that already holds
files is renamed failed-<NN>-<NAME>/ (kept apart, never counted), the log gets one line marked "failed": true, and
the number is free for the next run. Without --step (a run that is logged): its files stay where it wrote them,
since they share a folder with others, and the log gets one line marked "failed": true that lists them, so that
report.py marks them and no later run takes them. read_log passes over the failed lines; read_failed returns them.

The files of a run are the files of its folder changed since the run began. A file changed earlier in the same
second counts only when no earlier line of the log (a failed one included) lists it, so a run never takes a file
of the run before it.

Names report.py uses for itself: at the top of the log's folder, the log, notes.md, request.md (the user's request,
saved word for word at the start of a session), and an index.html, index.md, <name>-summary.html,
<name>-record.html, <name>-results.zip or <name>-compact.zip that report.py wrote (it marks them) are never files
of a run. The same names anywhere else, or such a file that a script wrote itself, are files like any other.

A log that cannot be written never fails the script: one warning line is printed. Runs are expected one after the
other; two runs at the same moment may get the same number. While a run that is logged is going, the results
folder holds a small file .running-<process number>.json; a run that starts and finds such a file of a run that
is still going prints a warning. The file is removed when the run ends, and is never a result.

report.py reads the log and writes the summary page, the record page, index.md and the ZIP of the results.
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
REQUEST_NAME = "request.md"          # the user's request, word for word; report.py shows it and puts it into the ZIP
PAGE_NAMES = ("index.html", "index.md")
SUMMARY_END = "-summary.html"        # report.py writes <session name>-summary.html (the page to view),
RECORD_END = "-record.html"          # <session name>-record.html (every step, beside it),
ZIP_END = "-results.zip"             # <session name>-results.zip (everything)
COMPACT_END = "-compact.zip"         # and, on request, <session name>-compact.zip (a small ZIP to share)
REPORT_MARK = "cartoagent-lite report"   # report.py marks the files it writes with this
FAILED_PREFIX = "failed-"            # the folder of a step that failed: failed-<NN>-<NAME>
DEFAULT_ROOT = "results"
LEVELS_UP = 3                        # a run without --step looks for a log this many folders above --out-dir
MAX_FILES = 500                      # more files than this in one run: the first ones are listed, the count is kept
STEP_FOLDER = re.compile(r"^(\d{2,})-")
HELP_LINE = ("Results in order: this script also takes the options for numbered steps, a title and a role that "
             "docs/presenting_results.md describes.")
ROLES = ("result", "working")        # what a step is on the page (--role); no mark: report.py decides
RUNNING_PREFIX = ".running-"         # <results folder>/.running-<pid>.json while a logged run is going
RUNNING_HOURS = 6                    # a running file older than this, of a run that cannot be asked, is stale
ADDRESS = re.compile(r"(?:s3|https?)://[^\s\"'<>|,;)\]]+?\.ya?ml(?![\w.-])")
SPEC_BYTES = 1_000_000               # a larger file given as an option is not read for its Datasets
MAX_DATASETS = 300

_told = {"datasets": [], "title": None}


def add_datasets(addresses):
    """Tell the log which Datasets this run used, when they are not given as options (a script read them from a
    spec file, a table or a search). `addresses`: catalog addresses, one text or several. Does nothing else, and
    nothing at all when the run is not logged."""
    for a in ([addresses] if isinstance(addresses, str) else list(addresses or [])):
        if isinstance(a, str) and a.strip() and a.strip() not in _told["datasets"]:
            _told["datasets"].append(a.strip())


def set_title(text):
    """Give this run's default title, built from what it did; --title still wins."""
    _told["title"] = " ".join(str(text).split()) or None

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
    """True for a name that report.py writes into the results folder: index.html, index.md, <name>-summary.html,
    <name>-record.html, <name>-results.zip and <name>-compact.zip. Whether a file of that name is one report.py
    wrote: written_by_report."""
    return name in PAGE_NAMES or name.endswith((SUMMARY_END, RECORD_END, ZIP_END, COMPACT_END))


def written_by_report(path):
    """True when the file at `path` is one report.py wrote: it carries REPORT_MARK (an index.md or index.html of
    an earlier report.py, which did not mark them, is known by its words). False for a file of the user's or of a
    script, and for a missing file."""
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
            if REPORT_MARK in tail:
                return True
            start = _start(p)                # an index.md of an earlier report.py: its words, maybe after a long
            return start.startswith("# ") and _OLD_WORDS in start          # list of Datasets
        if REPORT_MARK in head:
            return True
        # an index.html of an earlier report.py, which did not mark it: its words, maybe after a long list of
        # Datasets
        start = _start(p)
        return p.name in PAGE_NAMES and start.startswith("<!DOCTYPE html>") and '<header class="top">' in start \
            and _OLD_WORDS in start
    except Exception:
        return False


_OLD_WORDS = ", in the order they were run. File paths start at the folder"


def _start(path, size=300_000):
    """The first characters of a file, enough to pass a long list of Datasets."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read(size)
    except OSError:
        return ""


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
            if n == ".DS_Store" or (top and (n in (LOG_NAME, NOTES_NAME, REQUEST_NAME) or
                                             n.startswith(RUNNING_PREFIX) or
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


def add_options(parser, printed=False, _above=(False, False, False), _state=None):
    """Add --step, --title and --role to every parser (or sub-command parser) that has --out-dir. With printed=True a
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
    step_above, title_above, role_above = _above
    if has_out and not _has(parser, "--session-step"):
        # Not listed one by one in --help (the help of a script names the options its skill explains); one line
        # at the end of the help says where they are described.
        names = ["--session-step"] if _taken(parser, "--step", step_above) else ["--step", "--session-step"]
        parser.add_argument(*names, nargs="?", const="", default=None, metavar="NAME", dest="session_step",
                            help=argparse.SUPPRESS)
        names = ["--session-title"] if _taken(parser, "--title", title_above) else ["--title", "--session-title"]
        parser.add_argument(*names, default=None, metavar="TEXT", dest="session_title", help=argparse.SUPPRESS)
        names = ["--session-role"] if _taken(parser, "--role", role_above) else ["--role", "--session-role"]
        parser.add_argument(*names, default=None, choices=ROLES, dest="session_role", help=argparse.SUPPRESS)
        parser.epilog = (parser.epilog + "\n\n" if parser.epilog else "") + HELP_LINE
        state["added"] += 1
    for _, sub in children:
        add_options(sub, printed, (step_above or _has(parser, "--step"), title_above or _has(parser, "--title"),
                                   role_above or _has(parser, "--role")), state)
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


def addresses_in(text):
    """The catalog addresses in a text (s3:// or https://, ending in .yaml or .yml), in order, each once."""
    found = []
    for m in ADDRESS.finditer(text):
        if m.group(0) not in found:
            found.append(m.group(0))
    return found


def _from_files(ns):
    """The catalog addresses in the YAML and JSON files given as values of options (a spec file names the
    Datasets of its panels)."""
    found = []
    for key, v in sorted(vars(ns).items()):
        if key in ("out_dir", "session_out_dir", "work"):
            continue
        for item in (v if isinstance(v, (list, tuple)) else [v]):
            if not isinstance(item, (str, os.PathLike)) or not str(item).lower().endswith((".yaml", ".yml", ".json")):
                continue
            if re.match(r"^(s3|https?)://", str(item)):
                continue
            try:
                p = Path(str(item))
                if not p.is_file() or p.stat().st_size > SPEC_BYTES:
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            found += [a for a in addresses_in(text) if a not in found]
    return found


def _datasets(ns):
    """The Datasets of a run: --dataset, --datasets, an address given as REF, --a or --b, those in a YAML or JSON
    file given as an option (a spec), and those the script told with add_datasets."""
    found = _named(ns)
    try:
        more = _from_files(ns)
    except Exception:
        more = []
    for item in more + _told["datasets"]:
        if item not in found:
            found.append(item)
    return found[:MAX_DATASETS]


def _named(ns):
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


def _words(given, ns, dests):
    """What run() was given for this run: a text, or a dict from sub-command to text (the key None for the rest)."""
    return given.get(_command(ns, dests), given.get(None)) if isinstance(given, dict) else given


def _failed_entry(st, script, title, code, step, folder, root, numbered, files):
    ns = st["ns"]
    cmd = _command(ns, st["dests"])
    words = _words(title, ns, st["dests"])
    text = getattr(ns, "session_title", None) or _told["title"] or words or \
        os.path.splitext(script)[0].replace("_", " ")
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


def run(main, title=None, name=None, printed=False, role=None):
    """Run a script's main() with --step, --title and --role added to its options, then write the log entry.

    title: what the script makes, in a few words; or a dict from sub-command to such words (the key None for the
    rest). name: the default NAME of --step (default: the script's file name). printed=True is for a script that
    prints its result and writes no file: with --step the printed lines are also saved as a text file in the
    numbered folder, and without --step nothing is logged. role: what a step of this script is on the page when
    --role is not given, "result" or "working", or a dict from sub-command to one of them (the key None for the
    rest); None leaves the step without a mark. Returns what main() returned."""
    t0 = time.time()
    script = os.path.basename(sys.argv[0]) or "script"
    st = {"ns": None, "root": None, "folder": None, "step": None, "argv": list(sys.argv[1:]), "dests": [],
          "role": role, "running": None}
    _told.update(datasets=[], title=None)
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
        try:
            _running_start(ns, st, script, printed)
        except Exception:                                    # the warning is a help, never a stop
            pass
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
        _running_end(st)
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


def _is_going(info, path):
    """Is the run of a running file still going? True, False, or None when it cannot be asked (another computer,
    or a system where a process cannot be asked): then its age decides."""
    import socket
    pid = info.get("pid")
    if info.get("host") == socket.gethostname() and isinstance(pid, int) and os.name == "posix":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return None
        return True
    return None


def running(root):
    """The runs that are going in a results folder now: [{'pid', 'script', 'step', 'time', ...}]. A running file
    whose run has ended (or that is older than RUNNING_HOURS and cannot be asked) is removed."""
    found = []
    root = Path(root)
    if not root.is_dir():
        return found
    for p in sorted(root.glob(RUNNING_PREFIX + "*.json")):
        try:
            info = json.loads(p.read_text(encoding="utf-8"))
            age = time.time() - p.stat().st_mtime
        except (OSError, ValueError):
            continue
        if not isinstance(info, dict):
            continue
        going = _is_going(info, p)
        if going is False or (going is None and age > RUNNING_HOURS * 3600):
            try:
                p.unlink()
            except OSError:
                pass
            continue
        found.append(info)
    return found


def _running_start(ns, st, script, printed):
    """Warn when another logged run is still going in the same results folder, and leave this run's own running
    file there."""
    import socket
    if st["folder"] is not None:
        root, what = Path(st["root"]), f"step {st['step']}"
    else:
        out = getattr(ns, "out_dir", None)
        if printed or not out or not Path(str(out)).is_dir():
            return
        root = log_folder(Path(str(out)))
        if root is None:
            return
        how, found = belongs(Path(str(out)), root, script, _command(ns, st["dests"]), _own_role(ns, st))
        what = f"step {found['step']} again" if how == "again" else "a run without --step"
    for other in running(root):
        if other.get("pid") == os.getpid():
            continue
        print(f"warning: another run is still going in {root} ({other.get('what') or 'a run'}, "
              f"{other.get('script') or 'a script'}, started {str(other.get('time', ''))[11:16] or 'earlier'}). "
              "Run one step at a time: the step number comes from the log, and two runs at the same moment can get "
              "the same number or take each other's files. Wait for it to end before the next step.",
              file=sys.stderr)
    path = root / f"{RUNNING_PREFIX}{os.getpid()}.json"
    path.write_text(json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "script": script, "what": what,
                                "time": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}),
                    encoding="utf-8")
    st["running"] = path


def _running_end(st):
    if st.get("running") is not None:
        try:
            Path(st["running"]).unlink()
        except OSError:
            pass
        st["running"] = None


def _step_again(folder, root):
    """The last line of the log whose step owns `folder`: the folder is the numbered folder that --step made for
    that step, or lies inside it. None when the folder belongs to no step of the log."""
    rel = Path(os.path.relpath(Path(folder).resolve(), Path(root).resolve())).as_posix()
    top = rel.split("/", 1)[0]
    m = STEP_FOLDER.match(top)
    if not m or rel.startswith(".."):
        return None
    number, found = int(m.group(1)), None
    lines = read_log(root)
    if not any(e["step"] == number and e.get("numbered") and e.get("folder") == top for e in lines):
        return None
    for e in lines:
        if e["step"] == number and (e.get("numbered") or e.get("again")):
            found = e
    return found


def belongs(folder, root, script=None, command=None, role=None):
    """Which step a run without --step into `folder` is: ("again", the log line of that step) when it is a step
    of the log again, ("apart", N) when it is a step of its own whose files lie in the numbered folder of step N,
    or (None, None) when the folder belongs to no step.

    A run into the folder of a step is that step again. Two cases differ: a run of the same script and command
    as an earlier run into that folder is that run's step again (a figure drawn again); and a run of another
    command whose own role (`role`: --role, or what the script says of the command) is not the step's role is a
    step of its own (a comparison drawn from a spec that lies in the folder of the gene table's step): it gets
    the next number, and its files stay where they were written."""
    head = _step_again(folder, root)
    if head is None:
        return None, None
    top = Path(os.path.relpath(Path(folder).resolve(), Path(root).resolve())).as_posix().split("/", 1)[0]
    lines = read_log(root)
    if script:
        same = [e for e in lines if str(e.get("folder") or "").split("/", 1)[0] == top and
                e.get("script") == script and e.get("command") == command]
        if same:
            number = same[-1]["step"]
            mine = [e for e in lines if e["step"] == number and
                    (e.get("numbered") or e.get("again") or "in_folder_of" in e)]
            return "again", (mine or same)[-1]
    if role in ROLES and role != head.get("role") and \
            (head.get("script"), head.get("command")) != (script, command):
        return "apart", head["step"]
    return "again", head


def _own_role(ns, st):
    """The role a run gives itself: --role, else what the script says of the command; None for no mark."""
    return getattr(ns, "session_role", None) or _words(st.get("role"), ns, st["dests"])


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
    again = apart = None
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
        # a run into the folder of a step: that step again, or a step of its own (belongs)
        how, what = belongs(folder, root, script, _command(ns, st["dests"]), _own_role(ns, st))
        again = what if how == "again" else None
        apart = what if how == "apart" else None
        step = again["step"] if again else next_step(root)
    files = files_written(folder, t0, root, _taken_paths(root))
    cmd = _command(ns, st["dests"])
    words = _words(title, ns, st["dests"])
    text = getattr(ns, "session_title", None) or (again or {}).get("title") or _told["title"] or words or \
        os.path.splitext(script)[0].replace("_", " ")
    role = getattr(ns, "session_role", None) or (again or {}).get("role") or _words(st.get("role"), ns, st["dests"])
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
    if role in ROLES:
        entry["role"] = role
    if again:
        entry["again"] = True
    if apart is not None:
        entry["in_folder_of"] = apart
    if len(files) > MAX_FILES:
        entry["files_in_all"] = len(files)
    append(root, entry)
    if numbered:
        print(f"step {step}: {entry['title']} -> {folder} (logged in {Path(root) / LOG_NAME})")
    elif again:
        print(f"step {step} again: {entry['title']} -> {folder} (logged in {Path(root) / LOG_NAME})")
    elif apart is not None:
        near = os.path.relpath(root)
        print(f"step {step}: {entry['title']} -> {folder}, a step of its own whose files lie in the folder of step "
              f"{apart} (logged in {Path(root) / LOG_NAME}). Next time give --out-dir "
              f"{root if near.startswith('..') else near} --step NAME, so that it gets a folder of its own.")
