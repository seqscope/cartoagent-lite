#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline (the
#   --help checks need numpy, pandas, matplotlib and Pillow).
"""The cross-platform-benchmark skill: SKILL.md names no script and no option, says which commands page to follow,
where it runs, what it does not do and whose judgement the choices are, and carries the method (one group of
organisms, one Dataset per technology, the step for a panel that lacks the textbook marker, the limit of genes,
one setting per gene) and points to skill boundary-spread for the spread of marker genes beyond a region;
reference/lite.md names only options the script has, every option of each command, the files written with their
columns, and the keys of the spec; the skill stays generic.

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
    flat = " ".join(text.split())
    assert "not the imaging ones is a fair option" not in flat and "leave the imaging panels out" in flat, \
        "a gene only the sequencing platforms have is no figure unless another gene is shared (section 4)"
    m = re.match(r"---\nname: cross-platform-benchmark\ndescription: >\n(.*?)\n---\n", text, re.S)
    assert m, "front matter holds only name and description"
    desc = " ".join(m.group(1).split())
    assert len(desc) <= 450 and 'Use for "' in desc and "cartoagent" not in desc, len(desc)
    assert "spread" not in desc and "diffusion" not in desc, "the spread measure is skill boundary-spread"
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
                  "one dot radius in µm and one opacity, the same in every panel",
                  "do not scale dots per panel unless the user asks", "**Look at every panel and at the grid.**",
                  # a figure that compares, or none
                  "**First look for a gene that every panel has.**", "**do not draw the figure**: name the set as "
                  "not compared", "its caption then begins by saying that it is not a comparison",
                  "**Listed is not measured.**", "neither counts as \"on every\n  panel\"",
                  # a run without stops, and what a structure is
                  "**In a run without stops**", "draw one figure per set of Datasets",
                  "Draw a second figure only for a different structure that every kept section holds",
                  "**\"Not drawn\" is a result.**",
                  "**A structure is one named piece of anatomy at one place:**",
                  "**Write one line per panel: \"structure seen: yes\", \"no\" or \"cannot tell\",**",
                  "A \"no\" panel is moved", "**Fewer than two \"yes\" panels: there is no figure.**",
                  # the field, the notes of a panel, counts and halos
                  "One command draws all\n  Datasets of the set on one sheet", "**Check where each field lies.**",
                  "full, nearly empty, or partly outside the tissue",
                  "**A ratio of counts between two panels describes those two fields.**",
                  "Never write it as the sensitivity or the\n  depth of a platform, and give no cause",
                  "\"looks blurred in this picture\", \"has a\n   halo in this picture\"",
                  "Give no distance, and no cause", "Name the set as a candidate for the\n   spread measure "
                  "(skill `boundary-spread`)", "is measured by skill `boundary-spread`",
                  "**Likely copies and unstated stages.**", "The fields are chosen by eye", "never to count"):
        assert words in text, words
    assert "## 8 ·" not in text and "edge width" not in text, "the spread measure is in skill boundary-spread"
    assert not re.search(r"locali[sz]ation score", text, re.I), "no score of its own is offered"
    assert "contrast is part of the comparison" not in text and "70-fold" not in text, \
        "a difference in counts between panels is not offered as a finding about platforms"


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
    assert len(calls) == 7, calls
    assert sum("--spec" in c and " overview " in c for c in calls) == 1, "the overview of a spec, with its fields"
    several = [c for c in calls if " draw " in c and "--step" in c and "<set 2>" in c]
    assert len(several) == 1 and "<set 1>" in several[0], "several specs in one call, each a step"
    assert "--spec results/<NN>-<set 1>" in several[0] and " results/<NN>-<set 2>" in several[0], \
        "the specs lie inside the results folder, so that the ZIP holds them"
    multi = [c for c in calls if " overview " in c and "--step" in c and "--dataset" in c]
    assert len(multi) == 1, "the overview of several Datasets is one step"
    used = set()
    for line in calls:
        m = re.search(r"platform_panels\.py\"?\s+(\w+)", line)
        assert m and m.group(1) in SUBCOMMANDS, line
        used.add(m.group(1))
        bad = sorted(set(OPT.findall(line)) - have[m.group(1)] - STEP_OPTIONS)
        assert not bad, f"{m.group(1)} has no option {bad}: {line.strip()}"
        if "--dataset" in line:
            assert "s3://<bucket>/<path" in line, "an example names a Dataset by its full address"
    assert used == set(SUBCOMMANDS)
    assert "boundary_spread.py" not in lite and "skill `boundary-spread`" in lite
    multi_runs = [c for c in calls if " overview " in c and "--box" in c]
    assert multi_runs and all("--out-dir results/<NN>-overview" in c and "--step" not in c for c in multi_runs), \
        "a further run of a step goes into its numbered folder, without --step"
    every = set().union(*have.values())
    named = set(OPT.findall(lite))
    extra = sorted(named - every - STEP_OPTIONS)
    assert not extra, f"reference/lite.md names options no command has: {extra}"
    assert not every - named - {"--help"}, f"reference/lite.md does not explain: {sorted(every - named)}"
    from cartoagent_lite import platform_panels as P
    for col in ("on_panel", "name_in_dataset", "molecules", "rank", "platform", "organism", "disease", "n_genes",
                "n_molecules", "molecules_in_dataset", "molecules_in_field", "role", "relies_on", "state",
                "field_share_dots", "field_share_tissue", "panel_notes"):
        assert f"`{col}`" in lite and (col in P.GENE_TABLE or col in P.COVERAGE), col
    spec = "\n".join(lite.split("```yaml")[1].split("```")[0].splitlines())
    from cartoagent_lite import miniyaml
    S = P.normalize_spec(miniyaml.load(spec.replace("[<x>, <y>]", "[10, 20]")))                  # the spec shown on the page is one the script reads
    assert S["scalebar_um"] == 200 and S["genes"][0]["role"] == "main" and S["panels"][0]["flip"] is False
    assert f"at most {P.MAX_GENES}" in lite and f"default {P.DEFAULTS['um_per_px']:g}" in lite
    assert f"default {P.DEFAULTS['radius_um']:g}" in lite and f"default {P.DEFAULTS['opacity']:g}" in lite
    assert f"{P.PREVIEW_WIDTH} pixels wide" in lite and f"{P.OVERVIEW_LEVELS_UP} levels above the deepest" in lite
    for state in (P.MEASURED, P.NOT_LISTED, P.NO_MOLECULES, P.NO_COUNTS):
        assert f'"{state}"' in " ".join(lite.split()), state
    pc = lambda v: f"{100 * v:g} %"  # noqa: E731
    for words in (f"cover {pc(P.FULL_SHARE)} of the field or more | `FULL_SHARE`",
                  f"less than {pc(P.EMPTY_SHARE)} of the field | `EMPTY_SHARE`",
                  f"tissue in less than {pc(P.TISSUE_MIN_SHARE)} of the field", f"squares of {P.TISSUE_CELL_UM:g} µm",
                  f"fewer than {P.TISSUE_MIN_PER_CELL:g} molecules per tissue square", "`DOT_SHOWS`",
                  f"lattice of {P.LATTICE_MIN_UM:g} µm or more", "**When it does not draw.**", "`--draw-anyway`",
                  '"Not a comparison of like with like"', "`field_locations.png`", "`--no-field-picture`",
                  "nothing is written into the picture", 'under the heading "Settings"', "on a dark box",
                  '"<structure> on N\ntechnologies"', "`NAME-<the spec's folder>`", "without counts",
                  "it is not the sensitivity of a platform", "It proposes no field",
                  '"<structure>: N panels, not a comparison (drawn anyway)"', "`figure.spec.yaml`"):
        assert " ".join(words.split()) in " ".join(lite.split()), words      # wherever the lines break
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
