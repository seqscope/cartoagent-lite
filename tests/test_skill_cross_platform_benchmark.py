#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline (the
#   --help checks need numpy, pandas, matplotlib and Pillow).
"""The cross-platform-benchmark skill: SKILL.md names no script and no option, says which commands page to follow,
where it runs, what it does not do and whose judgement the choices are, and carries the method in its own words.
It keeps two kinds of rule visibly apart: what makes the comparison sound (always: the same genes on every panel,
one field size, one dot size and opacity per gene, a scale bar, no ratio of counts as sensitivity, no cause for a
halo) and the defaults for when the user did not say (a table: default, value, how a request changes it). It tells
the agent to say which defaults it applies before it starts, not to be stricter than the rules, to choose the
regions before the Datasets, to take part sections, and what to do with a specific request (two technologies, one
region and one gene, diseased beside normal, several days). No default is worded as absolute, and the word
"shipped" does not appear. reference/lite.md names only options the script has, every option of each command, the
defaults with their options, the command lines of each specific request with full s3:// addresses, the files
written with their columns, and the keys of the spec; the skill stays generic.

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


SOUND = "## What makes the comparison sound (always)"
DEFAULTS_HEAD = "## Defaults, when the user did not say"
# a default worded as if nothing could change it; none of these may be in the skill
ABSOLUTE = ("never a panel", "exactly one figure", "no second figure", "is never a panel", "Never two panels",
            "are never in one figure", "When the stages differ there is no figure", "Make no figure options", "and no steps",
            "Never use the draw command's override", "Choose only among the Datasets the survey counts",
            "counts_for_figure", "meets_figure_rule", "whole organ only is", "must be whole")


def section(text, head):
    """The text of one '## ' section of a page."""
    assert text.count(head + "\n") == 1, head
    body = text.split(head + "\n", 1)[1]
    return body.split("\n## ", 1)[0]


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
    assert "three or more" not in desc and "one figure per tissue" not in desc, "a default is not the skill's purpose"
    assert FOLLOW in text and "**Where it runs.**" in text and "**What it does not do.**" in text
    assert not re.search(r"\.py\b", text), "SKILL.md names no script"
    assert not OPT.search(text), "SKILL.md names no option: the commands are in reference/"
    assert len(text.splitlines()) < 500
    # 1. the two kinds of rule are two sections, in this order, after the note on saying the defaults first
    heads = [ln for ln in text.splitlines() if ln.startswith("## ")]
    assert heads[:4] == ["## Before you start: say which defaults you apply", SOUND, DEFAULTS_HEAD,
                         "## What to do with a specific request"], heads[:4]
    assert heads.index("## 1 · The regions and the candidate genes, first") < \
        heads.index("## 2 · The Datasets: one per technology, among all whose section holds the regions"), \
        "the regions are chosen before the Datasets"
    before = " ".join(section(text, heads[0]).split())
    for words in ("Before the first command, tell the user in a few lines which defaults you apply",
                  "how to state another", "A default must not silently remove or reshape what the user asked for",
                  "the request wins, and you say where they differed",
                  "**Do not be stricter than the rules.**", "is kept, and the doubt is said",
                  "where it came from (the user's request, a default, or always kept for the rules of the next section) and how many Datasets it left out"):
        assert words in before, words
    sound = " ".join(section(text, SOUND).split())
    for words in ("**The same genes on every panel.**", "A gene is never swapped for another on one panel.",
                  "**One field size in µm**", "**One dot size and one opacity per gene,**",
                  "**A scale bar on every panel,**", "**No ratio of counts as sensitivity.**",
                  "**No cause for a halo or a blur.**", "This override is for such a picture only",
                  "It is not the way to change a default"):
        assert words in sound, words
    for words in ("at least 3", "normal only", "one stage", "at most 5"):
        assert words not in sound, f"a default among the soundness rules: {words}"
    dflt = section(text, DEFAULTS_HEAD)
    assert "| Default | Value | How a request changes it |" in dflt
    rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in dflt.splitlines()
            if ln.startswith("| ") and not ln.startswith("| Default") and not ln.startswith("|---")]
    assert len(rows) == 16 and all(len(r) == 3 and all(r) for r in rows), rows
    values = {r[0]: r[1] for r in rows}
    assert values["Technologies in a figure"] == "at least 3" and values["Regions in a figure"].startswith("at least 2")
    assert values["Genes in a figure"].startswith("at most 5") and values["Samples"].startswith("normal only")
    assert values["Stage"].startswith("one stage") and values["Figures per tissue"].startswith("one")
    assert values["Section"] == "any section that holds the regions, whole organ or part"
    assert values["A stage that is not stated"] == 'taken as adult, and the panel is marked "stage not stated"'
    assert values["How many technologies are shown"] == "every technology that qualifies, however many"
    # what could remove or reshape a request is a default with a way to change it, not a rule in the text
    assert values["Genes per region"] == "one" and values["Which regions"].startswith("named pieces of anatomy")
    assert values["A region that few panels show"].startswith("taken out when it is seen on fewer panels")
    assert values["A preparation that is not stated"].startswith("the Dataset stays as a panel")
    assert "two sections side by side on one technology" in {r[0]: r[2] for r in rows}["Panels per technology"]
    assert all(re.search(r"The user (names|asks|sets|gives|says)", r[2]) for r in rows), "each default says how a request changes it"
    for words in ("same genes on every panel", "scale bar"):
        assert words not in dflt, f"a soundness rule among the defaults: {words}"
    dflt = " ".join(dflt.split())
    for words in ("**A section can be a panel when it holds the regions of the figure,** whether it is the whole "
                  "organ or a part of it.", "A hippocampus-only section is a good panel for a hippocampus figure.",
                  "Do not leave a Dataset out because its section is a half, a core, a strip or a capture area.",
                  "Do not ask for a published source of the age.", "Do not split them further"):
        assert words in dflt, words
    # 2. no default is worded as absolute, and no rule is said to be hidden in the package
    for gone in ABSOLUTE:
        assert gone.lower() not in flat.lower(), f"a default worded as absolute: {gone}"
    for cell in values.values():
        assert not re.search(r"\b(never|always|exactly|must|only ever)\b", cell, re.I), f"absolute wording in a default: {cell}"
    assert not re.search(r"shipped|built-in rule|implicit rule", text, re.I), "no rule is said to be hidden in the package"
    # 3. the specific requests, each as a normal result with one sentence on what the figure can and cannot show
    req = section(text, "## What to do with a specific request")
    assert "as a normal result and not as working material" in " ".join(req.split())
    asked = [ln for ln in req.splitlines() if ln.startswith("- **")]
    assert [re.match(r"- \*\*(.*?)\*\*", ln).group(1) for ln in asked] == [
        "Two named technologies.", "One region and one gene on every technology.",
        "Diseased beside normal on one technology.", "Several days of an embryo.",
        "Two sections of one technology."]
    for item in req.split("\n**When a name")[0].split("\n- **")[1:]:
        said = re.findall(r"\*(It shows [^*]+)\*", " ".join(item.split()))
        assert len(said) == 1 and re.search(r" (cannot|not|no|only) ", said[0]), item[:60]
    for words in (
            "No browser and no screenshot", "The skill draws no page of its own", "one summary page and one ZIP",
            "no git commit", "never text inside it", "this skill does not offer one",
            "**Whose judgement.** The user's request comes first.",
            # regions, then Datasets
            "Choose the regions before the Datasets.", "**Take the regions the user named.**",
            "choose the group of named regions that the most technologies hold",
            "**The neighbouring regions are each other's landmarks.**",
            "**One marker gene and one colour per region.**",
            "**Consider every Dataset of the tissue whose section holds the regions,** part sections included.",
            "The survey's tables are a list to start from, not a filter",
            "**Show every technology that qualifies,** however many, unless the user set a limit.",
            "**Leave a Dataset out only when its section does not hold the regions at all,**",
            "Check that each section is the tissue its label says", "**Likely copies.**", "**Expansion assays.**",
            # the gene table
            "1. For each region take a gene that is measured on every Dataset.",
            "is left out, named, as long as the minimum number of technologies stays",
            "3. A region that still has no gene on every Dataset that stays is dropped.",
            "the user named the regions and did not name the technologies: keep the regions",
            "and the regions were your choice: follow the advice as printed",
            "the user named both and did not say which to prefer: this choice changes the result",
            "Never leave out a region or a technology the user named without saying so there.",
            # a request is not reshaped by a rule for the agent's own choice
            "**Regions the user named are taken as named,**", "Do not choose a kind of tissue",
            "**When a name the user gave covers several technologies.**",
            "The number of panels the user asked for stands", "Do not turn two panels into five without a word",
            "I take a region out when fewer than 3 panels show it",
            "it is not counted as one technology more",
            "**What a targeted panel that lacks a marker means.**",
            "because it was not measured", "nothing about the sensitivity of the platform",
            "do not show the region on that one panel through another gene",
            "**Listed is not measured.**",
            "A gene listed without counts is not taken for a gene the Dataset lacks",
            # fields
            "**Find the fields on one overview sheet**", "**Take the fields where the regions are cut the same way.**",
            "**Check where each field lies.**", "never to count",
            "the draw command does not draw a spec that still holds them",
            '**Mark a panel that needs a word:** "stage not stated", "part section: hippocampus".',
            # dots
            "one dot radius in µm and one opacity, the same in every panel",
            "The legend then reads \"region: GENE\"", "full, nearly empty, or partly outside the tissue",
            "A nearly empty panel stays in the figure", "**Many panels.**",
            "By default two genes that name one region (in any capitals) stop the draw command",
            # after drawing
            "The command first prints one line: the defaults it applied because no other value was stated",
            "When the stop names a default and the user asked for this figure",
            "**Look at every panel and at the grid.**",
            "**Write, for every panel and every region, \"seen: yes\", \"no\" or \"cannot tell\",**",
            "**A panel where a region is faint, or cannot be told, stays in the figure.**",
            "A faint region is a finding about that technology on that sample.",
            "A region the user named stays",
            "\"looks blurred in this picture\", \"has a halo in this picture\"", "Give no distance, and no cause",
            "Name the set as a candidate for the spread measure (skill `boundary-spread`)",
            "is measured by skill `boundary-spread`",
            "**When there is no figure.**", "says which default could be changed to get a figure",
            "\"No figure\" is a result.",
            "## Steps", "By default two per figure",
            "A second figure the user asked for is a figure step of its own.",
            "**Do not write a wrapper around the script.**", "say which option is missing",
            "The fields are chosen by eye", "**A spec in the earlier form**"):
        assert " ".join(words.split()) in flat, words
    for gone in ("is not a region:", "say what differs in the spec (commands page)",
                 "is the user's choice", "taking that other way is a choice", "Prefer a normal sample",
                 "put the stage in every panel's label", "split the content into two figures",
                 "Rank the gene sets", "show the options", "Draw a second figure only", "Fewer than two",
                 "### 3b", "Include one **context** gene", "at least one main or added gene",
                 "adult by genes", "read it from the genes"):
        assert gone not in flat, f"earlier text is gone: {gone}"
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
    assert len(calls) == 18, len(calls)
    basic, asked = ([ln for ln in code_blocks(part) if "platform_panels.py" in ln and ln.lstrip().startswith("python3")]
                    for part in lite.split("## 5 · A specific request"))
    assert len(basic) == 6 and len(asked) == 12, (len(basic), len(asked))
    # each specific request has its command lines, with options alone and full s3:// addresses
    request = " ".join(lite.split("## 5 · A specific request")[1].split("## Not here")[0].split())
    for head, opts in (("**Two named technologies.**", ("--min-panels 2",)),
                       ("**One region and one gene on every technology.**", ("--min-regions 1",)),
                       ("**Diseased beside normal on one technology.**", ("--compare condition",)),
                       ("**Several days of an embryo.**", ("--compare day",)),
                       ("**Two sections of one technology.**", ("--compare section", "`section: TODO`")),
                       ("**Two genes of one region.**", ("--genes-per-region 2",)),
                       ("**Panels named as the user's survey named them.**", ("--survey-settings",)),
                       ("**A part section, or a stage that is not stated.**", ("`mark:`",))):
        assert head in request, head
        body = request.split(head, 1)[1].split(" **", 1)[0] if head.startswith("**A part") else \
            request.split(head, 1)[1].split("``` ", 1)[0]
        assert all(o in body for o in opts), (head, opts)
    assert sum("--min-panels 2" in c for c in asked) == 2 and sum("--min-regions 1" in c for c in asked) == 2
    assert all("s3://<bucket>/<path" in c for c in asked if " genes " in c)
    assert "Write no script around this one" in request and "--draw-anyway" not in request, \
        "a request is drawn as a result, with options alone"
    calls_all, calls = calls, basic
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
    for line in calls_all:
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
                         ("--max-genes N", P.MAX_GENES), ("--genes-per-region N", P.GENES_PER_REGION),
                         ("--compare technology", P.COMPARE[0])):
        assert f"| `{opt}` | {default} |" in lite, opt
    assert P.MIN_PANELS_BY["condition"] == P.MIN_PANELS_BY["day"] == P.MIN_PANELS_BY["section"] == 2 and \
        "the default is 2" in lite and P.COMPARE == ("technology", "condition", "day", "section")
    one_line = " ".join(lite.split())
    assert f"no taller than {P.PAGE_SHAPE:g} times its width" in one_line and \
        f"at most {P.MARK_MAX_CHARS} characters" in one_line
    assert [P.columns_for(n, 300, 200) for n in (5, 9, 15, 20)] == [2, 3, 3, 4], "the columns the page gives as examples"
    assert "5 panels of 3:2 make 2 columns, 9 make 3, 15 make 3 columns and 5 rows, 20 make 4 columns" in " ".join(lite.split())
    assert S["columns"] == 3 and S["compare"] == "technology" and S["panels"][0]["mark"] == "stage not stated"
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
                  "**Steps: two per figure.**", 'The run prints "step <NN> again"',
                  "Do not give an overview a `--step` of its own",
                  "**every gene of the figure, whatever its role, is measured on every panel.**",
                  "**one panel per technology,** unless the spec or `--compare` says that the panels differ in "
                  "condition, day or section", "two panels of one Dataset, or of one technology, stop it",
                  "the option `--compare` does not overrule it, and one line says so",
                  f"`{P.SURVEY_COPY}`", "`mark: preparation not stated`", "`unstated_preparation_counts: true`",
                  '"... on N technologies (M panels)"', '"one figure on 3 technologies (4 panels: ...)"',
                  "Without it the words are still written into the panel's label",
                  "Where the number is a default, the line says so",
                  "They apply only where the user did not say", "the figure is a result like any other",
                  '"defaults applied, since no other value was stated: ..."', 'put them in the notes under "Rules applied"',
                  "What is not a default and has no option", "Do not use it to change a default",
                  "part sections included", "However many technologies there are, they all go into one call",
                  "A sentence that names an option (`--min-panels`, `--min-regions`, `--genes-per-region`) is "
                  "about a default",
                  "`survey_settings.yaml`", "`rules`",
                  f"widened to a grid of {P.READ_GRID_UM:g} µm", "read nothing again",
                  "the figure is still complete and one line says so",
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
