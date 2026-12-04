#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline (the
#   --help checks need numpy, pandas, matplotlib and Pillow).
"""The cross-platform-benchmark skill: SKILL.md names no script and no option, says which commands page to follow,
where it runs, what it does not do and whose judgement the choices are, and carries the method in its own words:
a figure needs the same regions on at least three technologies, normal samples of one stage and one group of
organisms; exactly one figure per set, combining the regions; a set that cannot give one gets one line and no
steps; every gene on every panel and what a targeted panel that lacks a marker means; the check per panel and
region after drawing; each number as the default of a named setting; no ratio of counts as sensitivity, the halo
rule and the picture of where the fields lie. reference/lite.md names only options the script has, every option
of each command, the three numbers with their options and defaults, two steps per set with the overview drawn
into the gene table's step, the files written with their columns, and the keys of the spec; the skill stays
generic.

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
    m = re.match(r"---\nname: cross-platform-benchmark\ndescription: >\n(.*?)\n---\n", text, re.S)
    assert m, "front matter holds only name and description"
    desc = " ".join(m.group(1).split())
    assert len(desc) <= 450 and 'Use for "' in desc and "cartoagent" not in desc, len(desc)
    assert "spread" not in desc and "diffusion" not in desc, "the spread measure is skill boundary-spread"
    assert "three or more technologies" in desc and "one figure per tissue" in desc
    assert FOLLOW in text and "**Where it runs.**" in text and "**What it does not do.**" in text
    assert not re.search(r"\.py\b", text), "SKILL.md names no script"
    assert not OPT.search(text), "SKILL.md names no option: the commands are in reference/"
    assert len(text.splitlines()) < 500
    for words in (
            "No browser and no screenshot", "The skill draws no page of its own", "one summary page and one ZIP",
            "no git commit", "never text inside it", "this skill does not offer one",
            # the rules of a figure, each number the default of a named setting
            "**exactly one figure per set**", "Every number is the default of a setting with a name",
            "a prompt that states one is followed",
            "| The same regions are shown on at least this many technologies | 3 | minimum panels |",
            "| The figure combines at least this many named regions | 2 | minimum regions |",
            "| The figure shows at most this many genes, one colour each | 5 | maximum genes |",
            "**Normal samples only.** A diseased, injured, inflamed, reactive or mutant sample is never a panel.",
            "**One stage.**", "only when they are of the same day", "When the stages differ there is no figure.",
            "human with other primates, mouse with rat and other rodents",
            "**Every gene on every panel.**", "A gene is never swapped for another on one panel.",
            "**Exactly one figure per set.** It combines the regions.", "Make no figure options",
            "no second figure for the same field with other genes",
            "**A set that cannot give such a figure gets one line, and no steps.**",
            "gets no gene table, no overview and no figure", "\"No figure\" is a result.",
            "Never use the draw command's override to get a picture for such a set.",
            # the Datasets
            "**Keep one Dataset per technology:**", "Check that each section is the tissue its label says",
            "**Likely copies and unstated stages.**", "**Expansion assays.**",
            # regions, genes, the advice and a targeted panel
            "**One field holds 2 to 4 named regions that lie next to each other,**",
            "**The neighbouring regions are each other's landmarks.**",
            "**One marker gene and one colour per region.**",
            "1. For each region take a gene that is measured on every Dataset.",
            "is left out, named, as long as the minimum number of technologies stays",
            "3. A region that still has no gene on every Dataset that stays is dropped.",
            "4. With fewer regions than the minimum there is no figure",
            "**What a targeted panel that lacks a marker means.**",
            "because it was not measured", "nothing about the sensitivity of the platform",
            "never show the region on that one panel through another gene",
            "**Listed is not measured.**",
            # fields
            "**Find the fields on one overview sheet**", "so that the set has one working step",
            "**Take the fields where the regions are cut the same way.**", "**Check where each field lies.**",
            "never to count",
            # dots, counts
            "one dot radius in µm and one opacity, the same in every panel",
            "The legend then reads \"region: GENE\"",
            "do not scale dots per panel unless the user asks", "full, nearly empty, or partly outside the tissue",
            "**A ratio of counts between two panels describes those two fields.**",
            "Never write it as the sensitivity or the depth of a platform, and give no cause",
            # after drawing
            "stops, with one sentence for each rule that fails", "**Look at every panel and at the grid.**",
            "**Write, for every panel and every region, \"seen: yes\", \"no\" or \"cannot tell\",**",
            "**A region seen (\"yes\") on fewer panels than the minimum number of panels is taken out of the spec, "
            "and the figure is drawn once more.**", "Once, not in rounds.",
            "**With fewer regions left than the minimum, there is no figure:**",
            "\"looks blurred in this picture\", \"has a halo in this picture\"", "Give no distance, and no cause",
            "Name the set as a candidate for the spread measure (skill `boundary-spread`)",
            "is measured by skill `boundary-spread`",
            "## Steps: two per set", "One working step (the gene table, with the overview sheet drawn into the "
            "same step) and one figure step.",
            "The fields are chosen by eye", "**A spec in the earlier form**",
            # what the check of the combined figure found: no choice is left without a default, every gene of every
            # role on every panel, one panel per technology, a gene without counts is not a gene the panel lacks
            "Species of one group share a figure unless the user asks for one species per figure",
            "Unless the user asks otherwise, follow the advice as printed",
            "Each gene of the figure, whatever its role, is measured",
            "No gene is kept on the side to outline the tissue where a panel lacks it",
            "**One panel per technology.** Never two panels of one Dataset or of one technology in a figure; the "
            "minimum counts technologies.",
            "A gene listed without counts is not taken for a gene the Dataset lacks",
            "the draw command does not draw a spec that still holds them",
            "Two genes that name one region (in any capitals) stop the draw command",
            "a field with no molecule of the genes, or a gene with molecules in the fields of fewer panels than the "
            "minimum"):
        assert " ".join(words.split()) in flat, words
    for gone in ("is the user's choice", "taking that other way is a choice"):
        assert gone not in flat, f"a choice left open for an unattended run: {gone}"
    for gone in ("Prefer a normal sample", "put the stage in every panel's label", "split the content into two figures",
                 "Rank the gene sets", "show the options", "Draw a second figure only", "Fewer than two",
                 "### 3b", "Include one **context** gene", "at least one main or added gene"):
        assert gone not in flat, f"the earlier text that led to many figures is gone: {gone}"
    assert not re.search(r"shipped|built-in rule", text, re.I), "no rule is said to be hidden in the package"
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
    assert len(calls) == 6, calls
    over = [c for c in calls if " overview " in c]
    assert len(over) == 2 and sum("--spec" in c for c in over) == 1, "the overview sheet of the spec, and a crop"
    assert all("--out-dir results/<NN>-genes" in c and "--step" not in c for c in over), \
        "an overview is drawn into the gene table's step folder, with no step of its own"
    table = [c for c in calls if " genes " in c]
    assert len(table) == 1 and '--regions "<region 1>=<GENE1>,<GENE2>; <region 2>=' in table[0] and \
        table[0].count("s3://<bucket>/<path") == 3, "the gene table by region, on three Datasets"
    assert sum("--step" in c for c in calls) == 3, "steps: the gene table, the figure, and the figures of several sets"
    several = [c for c in calls if " draw " in c and "--step" in c and "<set 2>" in c]
    assert len(several) == 1 and "<set 1>" in several[0], "several specs in one call, each a step"
    assert "--spec results/<NN>-<set 1>" in several[0] and " results/<NN>-<set 2>" in several[0], \
        "the specs lie inside the results folder, so that the ZIP holds them"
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
    every = set().union(*have.values())
    named = set(OPT.findall(lite))
    extra = sorted(named - every - STEP_OPTIONS)
    assert not extra, f"reference/lite.md names options no command has: {extra}"
    assert not every - named - {"--help"}, f"reference/lite.md does not explain: {sorted(every - named)}"
    from cartoagent_lite import platform_panels as P
    for col in ("on_panel", "name_in_dataset", "molecules", "rank", "platform", "organism", "disease", "n_genes",
                "n_molecules", "molecules_in_dataset", "molecules_in_field", "role", "relies_on", "state",
                "field_share_dots", "field_share_tissue", "panel_notes", "region"):
        assert f"`{col}`" in lite and (col in P.GENE_TABLE or col in P.COVERAGE), col
    spec = "\n".join(lite.split("```yaml")[1].split("```")[0].splitlines())
    from cartoagent_lite import miniyaml
    S = P.normalize_spec(miniyaml.load(spec.replace("[<x>, <y>]", "[10, 20]")))                  # the spec shown on the page is one the script reads
    assert S["scalebar_um"] == 200 and S["genes"][0]["role"] == "main" and S["panels"][0]["flip"] is False
    assert [g["region"] for g in S["genes"]] == ["<region 1>", "<region 2>"] and "structure:" not in spec, \
        "the spec shown is a combined one: a region per gene"
    # the three numbers: each with its option and the default the script has
    for opt, default in (("--min-panels N", P.MIN_PANELS), ("--min-regions N", P.MIN_REGIONS),
                         ("--max-genes N", P.MAX_GENES)):
        assert f"| `{opt}` | {default} |" in lite, opt
    assert f"at most {P.REGION_MAX_CHARS} characters" in lite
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
                  '"<structure> on N technologies"', '"<tissue>: <region>, <region> on N technologies"',
                  "`NAME-<the spec's folder>`", "without counts",
                  "**Steps: two per set.**", 'The run prints "step <NN> again"',
                  "Do not give an overview a `--step` of its own",
                  "**every gene of the figure, whatever its role, is measured on every panel.**",
                  "**one panel per technology:** two panels of one Dataset, or of one technology, stop it",
                  "a panel's `technology:` overrules it", "**One Dataset per technology.** A Dataset given twice",
                  "It is never taken for a gene the Dataset lacks", "every centre is `[0, 0]`", "`color: TODO`",
                  "`--draw-anyway` does not overrule this", "**every field holds molecules of the genes, and every gene "
                  "has molecules in the fields of at least `--min-panels` panels.**",
                  "an entry wider than the figure is wrapped onto lines of its own",
                  "**One gene and one colour per region.** Two genes that name one region stop `draw`.",
                  "It is held to the same rule as every other gene",
                  "No gene is ever swapped from one panel to the next",
                  "**the spec has at least `--min-panels` panels** (default 3)",
                  "names at least `--min-regions` of them** (default 2)",
                  "says one sentence for each rule that fails", "one line that starts with `advice:`",
                  'the line reads "no figure"', "No spec is started then",
                  "**A spec in the earlier form** is still read",
                  'the legend entry of the gene reads "region: GENE"',
                  "Do not use it to give a set a figure that the rules refuse",
                  "it is not the sensitivity of a platform", "It proposes no field",
                  '"<what it shows>: N panels, not a comparison (drawn anyway)"', "`figure.spec.yaml`"):
        assert " ".join(words.split()) in " ".join(lite.split()), words      # wherever the lines break
    for words in ("`gene_table.tsv`", "`SELECTION.md`", "`panels.yaml`", "`figure.png`", "`figure_preview.png`",
                  "`coverage.tsv`", "`figure.caption.md`", "`settings.json`", "`out/<panel>.png`",
                  "$LITE/data/expansion.tsv", "`cartostore.s3.amazonaws.com`", "`CARTOAGENT_PUNKST`",
                  "read with Python", "No upload and no git commit", "the ZIP that `report.py` writes",
                  "No score of how localized a gene is"):
        assert words in lite, words
    assert os.path.isfile(os.path.join(REPO_ROOT, "data", "expansion.tsv"))
    assert not re.search(r"shipped|built-in rule", lite, re.I), "no rule is said to be hidden in the package"
    flat = " ".join(lite.split())
    for gone in ("it may be missing on a panel", "relies on the first added gene it has"):
        assert gone not in flat, f"a gene that differs from one panel to the next is no longer described: {gone}"


CHECKS = [check_skill_md, check_generic, check_lite_md]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_skill_cross_platform_benchmark.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
