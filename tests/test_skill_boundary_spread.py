#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-03 (the spread measure moved out of cross-platform-benchmark into
#   a skill of its own). Transform: author. Offline (the --help checks need numpy, pandas, matplotlib and Pillow).
"""The boundary-spread skill: SKILL.md names no script and no option, says which commands page to follow, where it
runs, what it does not do and whose judgement the choices are, and carries the reading of the spread of marker
genes beyond a region; reference/lite.md names only options the script has, every option of each command, and the
files written with their columns; the skill stays generic.

Run: python3 tests/test_skill_boundary_spread.py
"""

import os
import re
import subprocess
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
SKILL_DIR = os.path.join(REPO_ROOT, "skills", "boundary-spread")
SCRIPT = os.path.join(REPO_ROOT, "cartoagent_lite", "boundary_spread.py")
FOLLOW = "If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`."
FILES = ("SKILL.md", os.path.join("reference", "lite.md"))
OPT = re.compile(r"(?<![\w-])(--[a-z][\w-]*)(?![\w-])")
SUBCOMMANDS = ("measure", "compare")
STEP_OPTIONS = {"--step", "--title"}        # every lite script takes them (docs/presenting_results.md)

from test_skill_marker_dotplot import GENERIC, code_blocks  # noqa: E402


def read(*parts):
    with open(os.path.join(SKILL_DIR, *parts), encoding="utf-8") as f:
        return f.read()


def options(sub):
    r = subprocess.run([sys.executable, SCRIPT, sub, "--help"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 0 and "usage:" in r.stdout, r.stderr
    return set(OPT.findall(r.stdout)) | {"--help"}


def check_skill_md():
    for f in FILES:
        assert os.path.isfile(os.path.join(SKILL_DIR, f)), f
    text = read("SKILL.md")
    m = re.match(r"---\nname: boundary-spread\ndescription: >\n(.*?)\n---\n", text, re.S)
    assert m, "front matter holds only name and description"
    desc = " ".join(m.group(1).split())
    assert len(desc) <= 450 and 'Use for "' in desc and "cartoagent" not in desc, len(desc)
    assert desc.startswith("Measure how far the molecules of marker genes spread") and '"lateral diffusion"' in desc
    assert FOLLOW in text and "**Where it runs.**" in text and "**What it does not do.**" in text
    assert "**Whose judgement.**" in text
    assert not re.search(r"\.py\b", text), "SKILL.md names no script"
    assert not OPT.search(text), "SKILL.md names no option: the commands are in reference/"
    assert len(text.splitlines()) < 500
    for words in ("No browser and no screenshot", "The skill draws no page of its own", "one summary page and one ZIP",
                  "no git commit", "never text inside it", "It places no outline", "it runs no test",
                  "skill\n`cross-platform-benchmark`", "looks blurred or has a halo", "a picture gives no distance",
                  "**The whole region is measured.**", "No strip is placed", "below 0 inside, above 0 outside",
                  "its own outline", "Prefer genes whose mRNA stays in the cell body", "control genes",
                  "Look at the map of the measured area first", "A wrong outline makes every number wrong",
                  "**Trust the edge width most between platforms.**", "It does not move the edge width",
                  "Compare platforms with each other, not with 0", "No spread below the side of a square",
                  "**Few molecules.**", "**A neighbour that also expresses the gene**",
                  "should be flat across the outline", "None is a test"):
        assert words in text, words


def check_generic():
    for name in FILES:
        text = read(name)
        for rule, pat in GENERIC.items():
            m = pat.search(text)
            assert not m, f"{name}: {rule} {m.group(0)!r}: skills stay generic"
        assert not re.search(r"claude|fig(?:ure|\.)? ?\d", text, re.I), f"{name}: no agent product, no figure number"
        assert "section 8" not in text, f"{name}: no pointer to the old place of this guidance"


def check_lite_md():
    import importlib.util
    if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib", "PIL")):
        raise AssertionError("this test needs numpy, pandas, matplotlib and Pillow")
    lite = read("reference", "lite.md")
    have = {sub: options(sub) for sub in SUBCOMMANDS}
    calls = [line for line in code_blocks(lite) if "boundary_spread.py" in line and "--help" not in line
             and line.lstrip().startswith("python3")]
    assert len(calls) == 3, calls
    for line in calls:
        m = re.search(r"boundary_spread\.py\"?\s+(\w+)", line)
        assert m and m.group(1) in SUBCOMMANDS, line
        bad = sorted(set(OPT.findall(line)) - have[m.group(1)] - STEP_OPTIONS)
        assert not bad, f"{m.group(1)} has no option {bad}: {line.strip()}"
        assert "--step" in line and "--title" in line, "the steps of an analysis are numbered"
        if "--dataset" in line:
            assert "s3://<bucket>/<path" in line, "an example names a Dataset by its full address"
    every = set().union(*have.values())
    named = set(OPT.findall(lite))
    extra = sorted(named - every - STEP_OPTIONS)
    assert not extra, f"reference/lite.md names options no command has: {extra}"
    assert not every - named - {"--help"}, f"reference/lite.md does not explain: {sorted(every - named)}"
    from cartoagent_lite import boundary_spread as BS
    for col in BS.BAND_COLS + BS.SUMMARY_COLS:
        assert re.search(rf"(?<![\w]){re.escape(col)}(?![\w])", lite), f"reference/lite.md lacks the column {col}"
    D = BS.DEFAULTS
    for words in ("`<name>.bands.tsv`", "`<name>.summary.tsv`", "`<name>.settings.txt`",
                  "`<name>.<region>.map.png`", "`<name>.<region>.<gene>.png`", BS.POOLED, BS.ALL,
                  "Look at it first", "read with Python", f"`--band UM` | {D['band_um']:g} |",
                  f"`--max-distance UM` | {D['max_distance_um']:g} |", f"`--near UM` | {D['near_um']:g} |",
                  f"`--tissue-cell UM` | {D['tissue_cell_um']:g} |", f"drawn again {BS.DRAWS} times",
                  f"less than {BS.SMALL_BAND:.0%}".replace("%", " %"), "it runs no test",
                  "`cartostore.s3.amazonaws.com`", "`CARTOAGENT_PUNKST`", "No upload and no git commit",
                  "the ZIP that `report.py` writes", "the strip width of the skill"):
        assert words in lite, words


CHECKS = [check_skill_md, check_generic, check_lite_md]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_skill_boundary_spread.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
