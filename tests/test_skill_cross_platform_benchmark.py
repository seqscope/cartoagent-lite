#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline (the
#   --help checks need numpy, pandas, matplotlib and Pillow).
"""The cross-platform-benchmark skill: SKILL.md names no script and no option, says which commands page to follow,
where it runs, what it does not do and whose judgement the choices are, and carries the method (one group of
organisms, one Dataset per technology, the step for a panel that lacks the textbook marker, the limit of genes,
one setting per gene) and the reading of the spread of marker genes beyond a region; reference/lite.md names only
options the scripts have, every option of each command, the files written with their columns, and the keys of the
spec; the skill stays generic.

Run: python3 tests/test_skill_cross_platform_benchmark.py
"""

import os
import re
import subprocess
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
SKILL_DIR = os.path.join(REPO_ROOT, "skills", "cross-platform-benchmark")
SCRIPT = os.path.join(REPO_ROOT, "cartoagent_lite", "platform_panels.py")
FOLLOW = "If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`."
FILES = ("SKILL.md", os.path.join("reference", "lite.md"))
OPT = re.compile(r"(?<![\w-])(--[a-z][\w-]*)(?![\w-])")
SUBCOMMANDS = ("genes", "overview", "draw")
SPREAD = os.path.join(REPO_ROOT, "cartoagent_lite", "boundary_spread.py")
SPREAD_COMMANDS = ("measure", "compare")
STEP_OPTIONS = {"--step", "--title"}        # every lite script takes them (docs/presenting_results.md)

from test_skill_marker_dotplot import GENERIC, code_blocks  # noqa: E402


def read(*parts):
    with open(os.path.join(SKILL_DIR, *parts), encoding="utf-8") as f:
        return f.read()


def options(sub, script=SCRIPT):
    r = subprocess.run([sys.executable, script, sub, "--help"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 0 and "usage:" in r.stdout, r.stderr
    return set(OPT.findall(r.stdout)) | {"--help"}


def check_skill_md():
    for f in FILES:
        assert os.path.isfile(os.path.join(SKILL_DIR, f)), f
    text = read("SKILL.md")
    m = re.match(r"---\nname: cross-platform-benchmark\ndescription: >\n(.*?)\n---\n", text, re.S)
    assert m, "front matter holds only name and description"
    desc = " ".join(m.group(1).split())
    assert len(desc) <= 450 and 'Use for "' in desc and "cartoagent" not in desc, len(desc)
    assert '"lateral diffusion"' in desc
    assert FOLLOW in text and "**Where it runs.**" in text and "**What it does not do.**" in text
    assert not re.search(r"\.py\b", text), "SKILL.md names no script"
    assert not OPT.search(text), "SKILL.md names no option: the commands are in reference/"
    assert len(text.splitlines()) < 500
    for words in ("No browser and no screenshot", "The skill draws no page of its own", "one summary page and one ZIP", "no git commit", "never text inside it",
                  "this skill does not offer one", "human with other primates, mouse with rat and other rodents",
                  "**Keep one Dataset per technology:**", "### 3b · A Dataset lacks the textbook marker",
                  "do not swap genes panel by panel", "say in the caption which panel relies on it",
                  "### At most 4 to 5 genes", "drop the weakest context gene first",
                  "Check that each section is the tissue its label says", "**Expansion assays.**",
                  "one dot radius in µm and one opacity, the same in every panel", "Depth can differ 70-fold",
                  "Do not scale dots per panel unless the user asks", "**Look at every panel and at the grid.**",
                  "The fields are chosen by eye", "never to count",
                  "## 8 · How far a marker gene spreads beyond its structure", "**The whole region is measured.**",
                  "No strip is placed", "below 0 inside, above 0 outside",
                  "**Trust the edge width most between platforms.**",
                  "Compare platforms with each other, not with 0", "No spread below the side of a square",
                  "should be flat across the outline", "None is a test"):
        assert words in text, words
    assert not re.search(r"locali[sz]ation score", text, re.I), "no score of its own is offered"


def check_generic():
    for name in FILES:
        text = read(name)
        for rule, pat in GENERIC.items():
            m = pat.search(text)
            assert not m, f"{name}: {rule} {m.group(0)!r}: skills stay generic"
        assert not re.search(r"claude|fig(?:ure|\.)? ?\d", text, re.I), f"{name}: no agent product, no figure number"


def check_lite_md():
    import importlib.util
    if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib", "PIL")):
        raise AssertionError("this test needs numpy, pandas, matplotlib and Pillow")
    lite = read("reference", "lite.md")
    have = {sub: options(sub) for sub in SUBCOMMANDS}
    calls = [line for line in code_blocks(lite) if "platform_panels.py" in line and line.lstrip().startswith("python3")]
    assert len(calls) == 5, calls
    used = set()
    for line in calls:
        m = re.search(r"platform_panels\.py\"?\s+(\w+)", line)
        assert m and m.group(1) in SUBCOMMANDS, line
        used.add(m.group(1))
        bad = sorted(set(OPT.findall(line)) - have[m.group(1)])
        assert not bad, f"{m.group(1)} has no option {bad}: {line.strip()}"
        if "--dataset" in line:
            assert "s3://<bucket>/<path" in line, "an example names a Dataset by its full address"
    assert used == set(SUBCOMMANDS)
    spread = {sub: options(sub, SPREAD) for sub in SPREAD_COMMANDS}
    scalls = [line for line in code_blocks(lite) if "boundary_spread.py" in line]
    assert len(scalls) == 3 and all(line.lstrip().startswith("python3") for line in scalls), scalls
    for line in scalls:
        m = re.search(r"boundary_spread\.py\"?\s+(\w+)", line)
        assert m and m.group(1) in SPREAD_COMMANDS, line
        bad = sorted(set(OPT.findall(line)) - spread[m.group(1)] - STEP_OPTIONS)
        assert not bad, f"{m.group(1)} has no option {bad}: {line.strip()}"
        assert "--step" in line and "--title" in line, "the steps of an analysis are numbered"
        if "--dataset" in line:
            assert "s3://<bucket>/<path" in line, "an example names a Dataset by its full address"
    every = set().union(*have.values(), *spread.values())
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
                  f"less than {BS.SMALL_BAND:.0%}".replace("%", " %"), "it runs no test"):
        assert words in lite, words
    from cartoagent_lite import platform_panels as P
    for col in ("on_panel", "name_in_dataset", "molecules", "rank", "platform", "organism", "disease", "n_genes",
                "n_molecules", "molecules_in_dataset", "molecules_in_field", "role", "relies_on"):
        assert f"`{col}`" in lite and (col in P.GENE_TABLE or col in P.COVERAGE), col
    spec = "\n".join(lite.split("```yaml")[1].split("```")[0].splitlines())
    from cartoagent_lite import miniyaml
    S = P.normalize_spec(miniyaml.load(spec.replace("[<x>, <y>]", "[10, 20]")))                  # the spec shown on the page is one the script reads
    assert S["scalebar_um"] == 200 and S["genes"][0]["role"] == "main" and S["panels"][0]["flip"] is False
    assert f"at most {P.MAX_GENES}" in lite and f"default {P.DEFAULTS['um_per_px']:g}" in lite
    assert f"default {P.DEFAULTS['radius_um']:g}" in lite and f"default {P.DEFAULTS['opacity']:g}" in lite
    assert f"{P.PREVIEW_WIDTH} pixels wide" in lite and f"{P.OVERVIEW_LEVELS_UP} levels above the deepest" in lite
    for words in ("`gene_table.tsv`", "`SELECTION.md`", "`panels.yaml`", "`figure.png`", "`figure_preview.png`",
                  "`coverage.tsv`", "`figure.caption.md`", "`settings.json`", "`out/<panel>.png`",
                  "$LITE/data/expansion.tsv", "`cartostore.s3.amazonaws.com`", "`CARTOAGENT_PUNKST`",
                  "read with Python", "No upload and no git commit", "the ZIP that `report.py` writes",
                  "No score of how localized a gene is"):
        assert words in lite, words
    assert os.path.isfile(os.path.join(REPO_ROOT, "data", "expansion.tsv"))


CHECKS = [check_skill_md, check_generic, check_lite_md]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_skill_cross_platform_benchmark.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
