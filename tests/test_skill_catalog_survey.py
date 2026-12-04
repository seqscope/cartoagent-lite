#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the catalog survey). Transform: author. Standard library
#   only; offline.
"""The catalog-survey skill: SKILL.md names no script and no option, says which commands page to follow, where it
runs and what it does not do, and points to the rules page; reference/lite.md names only options the script has,
every option of the script, the files it writes with their columns, and the settings file; rules.md says which
option or setting states each rule; no page says "shipped" or that the settings file is what the user wants; the
user's request comes first: the skill says to state the defaults before the run (with the setting of each), never to
make a rule stricter, to keep a doubtful Dataset, to add no words, stage evidence or technology names of the agent's
own, and to copy the rules applied into the summary; a section of one part of the organ counts and a stage not stated
is taken as adult; the skill stays generic.

Run: python3 tests/test_skill_catalog_survey.py
"""

import os
import re
import subprocess
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
SKILL_DIR = os.path.join(REPO_ROOT, "skills", "catalog-survey")
SCRIPT = os.path.join(REPO_ROOT, "cartoagent_lite", "catalog_survey.py")
FOLLOW = "If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`."
FILES = ("SKILL.md", os.path.join("reference", "lite.md"), os.path.join("reference", "rules.md"))
OPT = re.compile(r"(?<![\w-])(--[a-z][\w-]*)(?![\w-])")

from test_skill_marker_dotplot import GENERIC, code_blocks  # noqa: E402


def read(*parts):
    with open(os.path.join(SKILL_DIR, *parts), encoding="utf-8") as f:
        return f.read()


def check_skill_md():
    for f in FILES:
        assert os.path.isfile(os.path.join(SKILL_DIR, f)), f
    text = read("SKILL.md")
    m = re.match(r"---\nname: catalog-survey\ndescription: >\n(.*?)\n---\n", text, re.S)
    assert m, "front matter holds only name and description"
    desc = " ".join(m.group(1).split())
    assert len(desc) <= 250 and 'Use for "' in desc and "cartoagent" not in desc, len(desc)
    assert FOLLOW in text and "**Where it runs.**" in text and "**What it does not do.**" in text
    assert not re.search(r"\.py\b", text), "SKILL.md names no script"
    assert not OPT.search(text), "SKILL.md names no option: the commands are in reference/"
    assert len(text.splitlines()) < 500
    for link in re.findall(r"\]\((reference/[^)]+)\)", text):
        assert os.path.isfile(os.path.join(SKILL_DIR, link)), f"SKILL.md cites {link}, which does not exist"
    for words in ("No rule is hidden in the code", "[reference/rules.md](reference/rules.md)",
                  "Every run writes the settings it used", "one sentence that says why",
                  "human with other primates, mouse with rat and other rodents", "draws no page of its own", "skill `present-results`",
                  "publishes nothing", "no git commit", "Check that each section is the tissue its label says",
                  "is a person's judgement", "Ask the user before you change a rule",
                  "not the user's choice", "*How a prompt states a rule*", "A rule the user's prompt states",
                  "Which sets can give a figure is decided from the tables", "counted per technology",
                  "sections of different days are not comparable", "A set that fails gets one line",
                  # the user's request comes first (decided 2026-12-04)
                  "## The user's request comes first", "a list of defaults, **not the user's choice**",
                  "A default applies\nonly where the user said nothing",
                  "**Never make a rule stricter than the user wrote it.**",
                  "**Keep a doubtful Dataset and say the doubt.**",
                  "**A default never removes or reshapes what the user asked for.**",
                  "## Before you start: say which defaults you apply", "*Rules applied*",
                  "Do not split a technology further unless the user asks",
                  "Do not look for a published age unless the user\n  asks",
                  "A section of one part of the organ counts unless the user asked"):
        assert words in text, words
    # the table of defaults names the setting of each default a user most often wants changed
    start = text.index("## Before you start: say which defaults you apply")
    table = text[start:text.index("## Every rule is a setting")]
    for key in ("`exclude`", "`ranking.normal_disease`", "`figure_rule.whole_organ_only`",
                "`stage_not_stated_grouped_with`", "`figure_rule.minimum_technologies`", "`figure_rule.same_region`"):
        assert key in table, key
    for words in ("partial sections, evidence for a", "finer technology names"):
        assert words in text, words
    # the agent is never told that the values of the settings file are what the user wants
    for words in ("shipped", "excluded by rule", "Ask the user before you change a rule;", "look at its source",
                  "starting point"):
        assert words not in text, words


def check_generic():
    for name in FILES:
        text = read(name)
        for rule, pat in GENERIC.items():
            m = pat.search(text)
            assert not m, f"{name}: {rule} {m.group(0)!r}: skills stay generic"
        assert not re.search(r"claude", text, re.I), f"{name}: no agent product"


def check_lite_md():
    lite = read("reference", "lite.md")
    r = subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 0 and "usage:" in r.stdout, r.stderr
    have = set(OPT.findall(r.stdout)) | {"--help"}
    named = set(OPT.findall(lite))
    assert not named - have, f"reference/lite.md names options the script does not have: {sorted(named - have)}"
    assert not have - named - {"--help"}, f"reference/lite.md does not explain: {sorted(have - named)}"
    calls = [line for line in code_blocks(lite) if "catalog_survey.py" in line and line.lstrip().startswith("python3")]
    assert len(calls) == 3, calls
    rules = read("reference", "rules.md")
    assert "## How a prompt states a rule" in rules and "## Rules applied" in rules
    assert "| What the prompt says | Default | Option | Setting |" in rules
    assert "Never make a rule stricter than the prompt wrote it" in rules and "`rules_applied.tsv`" in lite
    from cartoagent_lite import catalog_survey as CS
    for col in CS.RULE_COLUMNS:
        assert f"`{col}`" in lite, f"the column {col} of rules_applied.tsv is not explained"
    for opt in sorted(have - {"--help", "--out-dir", "--work", "--tissue", "--index", "--no-gene-counts", "--jobs",
                              "--timeout", "--top"}):
        assert f"`{opt}" in rules, f"rules.md does not say which rule {opt} states"
    assert "shipped" not in (lite + rules).lower()
    # the Datasets that count are where panels start, never a filter on what the user asked for
    for name in FILES:
        assert "can be panels" not in read(name), f"{name}: the Datasets that count are a list to start from"
    assert "a list to start from, not a filter" in rules and "becomes a panel when the user asks for it" in rules
    # figure_rule has four required keys and one that may be left out; a file of an older run is explained
    assert "all four of its keys, `ranking`" not in lite and "its four required keys" in lite
    for page in (lite, rules):
        assert "whole_organ_only: true" in page and "counted" in page, "how to get an older run's result again"
    # the three numbers of the rules table are told apart, and where a value came from is per value
    for page in (lite, rules, read("SKILL.md")):
        assert "value by value" in page and "added together" in page.replace("add the three together", "added together")
    from cartoagent_lite import catalog_survey as S
    for col in S.SURVEY_COLUMNS + S.SET_COLUMNS:
        assert f"`{col}`" in lite, f"the column {col} is not explained"
    for words in ("`survey.tsv`", "`survey_sets.tsv`", "`SURVEY.md`", "`survey_settings.yaml`",
                  "$LITE/data/catalog_survey.yaml", "`cartostore.s3.amazonaws.com`", "No punkst",
                  f"{S.JOBS} reads at a", f"{S.TIMEOUT} seconds", "gene counts not read: <id> (<reason>)",
                  "writes no page of its own", "uploads nothing and makes no git commit"):
        assert words in lite, words
    assert os.path.isfile(os.path.join(REPO_ROOT, "data", "catalog_survey.yaml"))
    assert str(S.load_settings()["gene_counts_file"]) in lite


CHECKS = [check_skill_md, check_generic, check_lite_md]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_skill_catalog_survey.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
