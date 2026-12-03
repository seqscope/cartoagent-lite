#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (results that read in order). Transform: author. See
#   PROVENANCE.tsv.
"""The log of the runs (results.log.jsonl) and the numbered step folders of --step.

Two lite scripts are run as files, one after the other, in a temporary folder: sankey.py (writes files) and
datasets.py (prints). No network, no punkst. Also checked: every lite script that has --out-dir takes --step and
--title (or, where one of the two names was taken, the long forms), and a log that cannot be written does not
fail the script.

Run: python3 tests/test_session_log.py
"""

import argparse
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)

import pandas as pd  # noqa: E402

from cartoagent_lite import session_log as SL  # noqa: E402

LITE = os.path.join(REPO_ROOT, "cartoagent_lite")
TMP = os.path.realpath(tempfile.mkdtemp(prefix="session-log-test-"))
INDEX = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CARTOAGENT_LITE_INDEX=INDEX, MPLBACKEND="Agg")

# Where --step or --title already meant something else: only the long form is added there. A new clash is a
# decision: add it here and to docs/presenting_results.md.
ONLY_LONG_STEP = {("sample_views", "windows")}
ONLY_LONG_TITLE = {("dotplot", None), ("sections", "detect"), ("sections", "points"),
                   ("bookmark_file", "script download")}


def script(name, *argv, cwd=TMP):
    r = subprocess.run([sys.executable, os.path.join(LITE, name), *argv], capture_output=True, text=True, env=ENV,
                       cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def crosstab_file():
    rows = [("r1", 0, "cellA", 0, "fac0", 50.0), ("r1", 0, "cellA", 1, "fac1", 10.0),
            ("r1", 1, "cellB", 1, "fac1", 30.0), ("r2", 0, "cellA", 0, "fac0", 20.0),
            ("r2", 1, "cellB", 1, "fac1", 20.0)]
    t = pd.DataFrame(rows, columns=["roi", "K_a", "name_a", "K_b", "name_b", "joint"])
    t.insert(1, "layer_a", "cells-cell")
    t.insert(4, "layer_b", "fac")
    t["both_coverage"] = 1.0
    t["color_a"] = t["K_a"].map({0: "#ff0000", 1: "#00ff00"})
    t["color_b"] = t["K_b"].map({0: "#111111", 1: "#222222"})
    path = os.path.join(TMP, "cells_x_fac.crosstab.tsv")
    t.to_csv(path, sep="\t", index=False)
    return path


def check_names_and_kinds():
    kinds = {"a.overlay.figure.png": "figure", "a.pdf": "figure", "a.composition.tsv": "table",
             "a.tsv.gz": "table", "a.overlay.caption.md": "caption", "a.settings.txt": "settings",
             "a.png.json": "settings", "survey_settings.yaml": "settings", "x.bookmark.json": "bookmark",
             "x.bookmark.yaml": "bookmark", "rois.geojson": "roi", "SURVEY.md": "text", "datasets.show.txt": "text",
             "a.npz": "file"}
    for name, kind in kinds.items():
        assert SL.kind_of(name) == kind, (name, SL.kind_of(name), kind)
    assert SL.safe_name("B cells / T cells (µm)") == "B-cells-T-cells-m" and SL.safe_name("///") == "step"
    root = os.path.join(TMP, "numbers")
    assert SL.next_step(root) == 1                      # no folder yet
    os.makedirs(os.path.join(root, "07-left-by-a-stopped-run"))
    assert SL.next_step(root) == 8                      # a numbered folder counts, also without a log entry
    SL.append(root, {"step": 11, "title": "x"})
    with open(os.path.join(root, SL.LOG_NAME), "a") as fh:
        fh.write("not json\n\n[1, 2]\n")                # lines that are not entries are passed over
    assert SL.next_step(root) == 12 and [e["step"] for e in SL.read_log(root)] == [11]


def check_two_scripts_in_sequence():
    """--step: numbered folders in the results folder, one log line per run, in order."""
    tab = crosstab_file()
    code, out, err = script("sankey.py", tab, "--out-dir", "results", "--step", "flows", "--title",
                            "Cells against factors")
    assert code == 0 and err == "", err
    root = os.path.join(TMP, "results")
    assert sorted(os.listdir(root)) == ["01-flows", SL.LOG_NAME], os.listdir(root)
    names = sorted(os.listdir(os.path.join(root, "01-flows")))
    assert "cells_x_fac.sankey.tsv" in names and "cells_x_fac.r1.sankey.png" in names, names
    last = out.strip().splitlines()[-1]
    assert last.startswith("step 1: Cells against factors -> ") and SL.LOG_NAME in last, last
    # a script that prints: --out-dir defaults to results, NAME to the script and its sub-command
    code, out, err = script("datasets.py", "search", "brain", "--organism", "mouse", "--step")
    assert code == 0 and err == "", err
    printed = os.path.join(root, "02-datasets-search", "datasets.search.txt")
    text = open(printed, encoding="utf-8").read()
    assert text.endswith("2 Dataset(s)\n") and out.startswith(text) and "step 2: Datasets found" in out, out
    # without --step the files go where --out-dir says, and the log is the nearest one above
    code, out, err = script("sankey.py", tab, "--out-dir", os.path.join("results", "plain"))
    assert code == 0 and err == "" and "step 3" not in out, (out, err)
    assert not os.path.exists(os.path.join(root, "plain", SL.LOG_NAME))
    # a bare --step at the end: the script's name
    code, out, err = script("sankey.py", tab, "--out-dir", "results", "--step")
    assert code == 0 and os.path.isdir(os.path.join(root, "04-sankey")), (out, err)
    log = SL.read_log(root)
    assert [e["step"] for e in log] == [1, 2, 3, 4], log
    assert [e["folder"] for e in log] == ["01-flows", "02-datasets-search", "plain", "04-sankey"], log
    assert [e["numbered"] for e in log] == [True, True, False, True]
    assert [e["script"] for e in log] == ["sankey.py", "datasets.py", "sankey.py", "sankey.py"]
    assert [e["command"] for e in log] == [None, "search", None, None]
    assert [e["title"] for e in log] == ["Cells against factors", "Datasets found"] + \
        ["Flows between the labels of two layers"] * 2, log
    first = log[0]
    assert first["command_line"].startswith("python3 ") and "--step flows" in first["command_line"] and \
        "--title 'Cells against factors'" in first["command_line"], first["command_line"]
    assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$", first["time"]), first["time"]
    kinds = {f["path"]: f["kind"] for f in first["files"]}
    assert kinds["01-flows/cells_x_fac.r1.sankey.png"] == "figure"
    assert kinds["01-flows/cells_x_fac.r1.sankey.caption.md"] == "caption"
    assert kinds["01-flows/cells_x_fac.sankey.tsv"] == "table"
    assert kinds["01-flows/cells_x_fac.sankey.settings.txt"] == "settings"
    assert sorted(kinds) == sorted(f"01-flows/{n}" for n in names)
    assert [f["path"] for f in log[1]["files"]] == ["02-datasets-search/datasets.search.txt"]
    assert all(f["path"].startswith("plain/") for f in log[2]["files"]) and len(log[2]["files"]) == len(names)
    for e in log:
        assert sorted(e) == ["command", "command_line", "datasets", "files", "folder", "numbered", "script",
                             "step", "time", "title"], sorted(e)
    with open(os.path.join(root, SL.LOG_NAME), encoding="utf-8") as fh:
        assert len([json.loads(line) for line in fh]) == 4


def check_without_step_nothing_else_changes():
    """Without --step and outside a results folder with a log: the same files as before, and no log."""
    tab = crosstab_file()
    out_dir = os.path.join(TMP, "alone", "sankey")
    code, out, err = script("sankey.py", tab, "--out-dir", out_dir)
    assert code == 0 and err == "" and not re.search(r"(?m)^step \d", out), (out, err)
    names = sorted(os.listdir(out_dir))
    assert SL.LOG_NAME not in names and len(names) == 9, names
    assert not os.path.exists(os.path.join(TMP, "alone", SL.LOG_NAME))
    root = os.path.join(TMP, "results")
    assert SL.log_folder(out_dir) is None and str(SL.log_folder(os.path.join(root, "plain", "a", "b"))) == root
    assert SL.log_folder(os.path.join(root, "plain", "a", "b", "c")) is None        # at most three folders up
    before = sorted(os.listdir(TMP))
    code, out, err = script("datasets.py", "search", "brain", "--organism", "mouse")
    assert code == 0 and out.endswith("2 Dataset(s)\n") and err == "" and sorted(os.listdir(TMP)) == before


def check_a_run_that_fails():
    """No entry, and no empty numbered folder."""
    root = os.path.join(TMP, "results")
    before = (sorted(os.listdir(root)), len(SL.read_log(root)))
    code, out, err = script("sankey.py", os.path.join(TMP, "none.tsv"), "--out-dir", "results", "--step", "bad")
    assert code == 2 and err.startswith("error: ") and err.count("\n") == 1, err
    assert (sorted(os.listdir(root)), len(SL.read_log(root))) == before
    code, out, err = script("sankey.py", "--no-such-option", "--out-dir", "results", "--step", "bad")
    assert code == 2 and (sorted(os.listdir(root)), len(SL.read_log(root))) == before


def check_a_log_that_cannot_be_written():
    """The script still ends well, with its files and one warning line."""
    out_dir = os.path.join(TMP, "blocked")
    SL.append(out_dir, {"step": 1, "title": "an earlier step"})

    def tiny_main():
        p = argparse.ArgumentParser()
        p.add_argument("--out-dir", default="x")
        args = p.parse_args()
        with open(os.path.join(args.out_dir, "made.tsv"), "w") as fh:
            fh.write("a\n1\n")
        return 0

    def no_write(root, entry):
        raise OSError("the disk is full")
    saved = (SL.append, sys.argv, sys.stderr)
    SL.append, sys.argv, sys.stderr = no_write, ["tiny.py", "--out-dir", out_dir], io.StringIO()
    try:
        code = SL.run(tiny_main, "A tiny table")
        err = sys.stderr.getvalue()
    finally:
        SL.append, sys.argv, sys.stderr = saved
    assert code == 0 and os.path.isfile(os.path.join(out_dir, "made.tsv"))
    assert err == f"warning: the run was not written to {SL.LOG_NAME} (the disk is full).\n", err
    assert argparse.ArgumentParser.parse_args.__module__ == "argparse"      # the parser is as it was
    # the same call with a log that can be written: one more entry
    sys.argv = ["tiny.py", "--out-dir", out_dir, "--title", "Named by the agent"]
    try:
        assert SL.run(tiny_main, "A tiny table") == 0
    finally:
        sys.argv = saved[1]
    last = SL.read_log(out_dir)[-1]
    assert (last["step"], last["title"], last["folder"], last["files"]) == (
        2, "Named by the agent", ".", [{"path": "made.tsv", "kind": "table"}]), last
    # --step into a place where no folder can be made: the files go to --out-dir, one warning for the folder
    block = os.path.join(TMP, "file-in-the-way")
    with open(block, "w") as fh:
        fh.write("x")
    code, out, err = script("datasets.py", "search", "brain", "--organism", "mouse", "--out-dir", block, "--step")
    assert code == 0 and out.endswith("2 Dataset(s)\n") and err.startswith("warning: ") and \
        err.count("\n") == 1, (out, err)


class _Seen(Exception):
    pass


def _parsers_of(module, argv):
    """The parser a script builds for this command line, with the options session_log adds."""
    seen = {}
    original = argparse.ArgumentParser.parse_args

    def parse_args(self, args=None, namespace=None):
        seen["parser"] = self
        raise _Seen()
    argparse.ArgumentParser.parse_args = parse_args
    try:
        module.main(argv)
    except _Seen:
        pass
    finally:
        argparse.ArgumentParser.parse_args = original
    SL.add_options(seen["parser"])
    found = []

    def walk(parser, path):
        if "--out-dir" in parser._option_string_actions:
            found.append((" ".join(path) or None, parser))
        for _, sub in SL._children(parser):
            name = [k for k, v in next(a for a in parser._actions
                                       if isinstance(a, argparse._SubParsersAction)).choices.items() if v is sub][0]
            walk(sub, path + [name])
    walk(seen["parser"], [])
    return found


def check_every_script_takes_the_options():
    scripts = []
    for name in sorted(os.listdir(LITE)):
        if name.endswith(".py") and name not in ("session_log.py", "report.py"):
            text = open(os.path.join(LITE, name), encoding="utf-8").read()
            if '"--out-dir"' in text:
                scripts.append(name[:-3])
                assert "session_log.run(" in text and re.search(
                    r'if __name__ == "__main__":\n    from cartoagent_lite import session_log', text), \
                    f"{name} has --out-dir but does not end with session_log.run(main, ...)"
    assert len(scripts) >= 30, scripts
    long_step, long_title, n = set(), set(), 0
    for stem in scripts:
        module = importlib.import_module(f"cartoagent_lite.{stem}")
        for argv in ([], ["results"]) if stem == "thin_tier" else ([],):
            for command, parser in _parsers_of(module, argv):
                n += 1
                acts = parser._option_string_actions
                where = (stem, command)
                assert acts["--session-step"].dest == "session_step" and \
                    acts["--session-title"].dest == "session_title", where
                if acts.get("--step") is not acts["--session-step"]:
                    long_step.add(where)
                if acts.get("--title") is not acts["--session-title"]:
                    long_title.add(where)
                # the two options parse, and leave the script's own options alone
                ns = argparse.Namespace()
                for a in (acts["--session-step"], acts["--session-title"]):
                    a(parser, ns, "x", "--session-step")
                assert ns.session_step == "x" and ns.session_title == "x"
    assert n >= len(scripts) and long_step == ONLY_LONG_STEP and long_title == ONLY_LONG_TITLE, (long_step,
                                                                                               long_title)
    page = open(os.path.join(REPO_ROOT, "docs", "presenting_results.md"), encoding="utf-8").read()
    for stem, _ in sorted(ONLY_LONG_STEP | ONLY_LONG_TITLE):
        assert f"`{stem}.py" in page, f"docs/presenting_results.md does not say that {stem}.py takes the long form"
    # as files: the help of a script, of a sub-command, and of the two scripts that build their parser in main()
    # ends with one line that says where the two options are described; the options are not listed one by one
    for argv in (["sankey.py", "--help"], ["datasets.py", "show", "--help"], ["thin_tier.py", "results", "--help"],
                 ["sections.py", "detect", "--help"], ["sample_views.py", "windows", "--help"]):
        code, out, err = script(*argv)
        assert code == 0 and "docs/presenting_results.md" in " ".join(out.split()[-12:]), (argv, out[-400:], err)
        assert "--session-step" not in out and "--session-title" not in out and "--step [NAME]" not in out, argv
    for words in ("`--step NAME`", "`--title TEXT`", "`--session-step`", "`--session-title`", SL.LOG_NAME,
                  "report.py"):
        assert words in page, f"docs/presenting_results.md lost {words}"
    agents = open(os.path.join(REPO_ROOT, "AGENTS.md"), encoding="utf-8").read()
    assert "docs/presenting_results.md" in agents and "--step NAME" in agents and "report.py" in agents

CHECKS = [check_names_and_kinds, check_two_scripts_in_sequence, check_without_step_nothing_else_changes,
          check_a_run_that_fails, check_a_log_that_cannot_be_written, check_every_script_takes_the_options]


def main():
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_session_log.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
