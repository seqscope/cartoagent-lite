#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (cartoagent-lite for Codex as well as Claude Code). Transform:
#   author; the checks of the links and of the front matter follow cartoagent's tests/test_agent_files.py
#   (cartoagent, Apache-2.0). See PROVENANCE.tsv.
"""The one check that the plugin's files fit together. It reads the checkout only.

- AGENTS.md is short, names every skill, and is the only instructions file.
- .agents/skills holds one link per skill (Codex), and git does not hide the links.
- Every SKILL.md has a name and a description that every agent accepts.
- The plugin files of Claude Code (.claude-plugin/) and Codex (.codex-plugin/, .agents/plugins/) agree. The
  manifest of Google Antigravity (.antigravity-plugin/) is valid, allows only Google's keys, and names the same plugin
  and the version of pyproject.toml.
- Every skill finds the scripts, also from a skill folder reached through a link.
- Every link and every file of the repository that a skill page names exists.
- Every script a skill page runs exists, and has the sub-command and the options the page gives it.
- No skill page names a folder of one computer.
- What a skill page says about a script is what the script has: every option of a skill's own scripts is on its
  commands page, every column of a written table on the page that describes it, and the layer settings, the
  Bookmark settings keys, the cross-platform spec and the browser functions the pages show are the code's.

Run: python3 tests/test_agent_files.py   (needs pyyaml; the options checks need numpy, pandas, matplotlib and Pillow)
"""

import json
import os
import re
import subprocess
import sys
import tomllib

import yaml

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS_DIR)
sys.path.insert(0, TESTS_DIR)
sys.path.insert(0, REPO)
SKILLS = os.path.join(REPO, "skills")
LINKS = os.path.join(REPO, ".agents", "skills")
MAX_INSTRUCTIONS_BYTES = 8_000       # Codex reads up to 32 KiB of AGENTS.md files in all; this one stays far below
MAX_DESCRIPTION_CHARS = 1024         # one skill: what the agents accept
LONG_DESCRIPTIONS = {"cartoscope-annotate-roi", "cartoscope-xr-segmentation"}   # older skills, above 450
MAX_DESCRIPTION_USUAL = 450          # every other skill
MAX_DESCRIPTIONS_TOTAL = 16_000      # all skills: about what Codex (2% of the context window) gives its list on a
                                     # 200,000-token window; 8,000 characters only when it does not know the window
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
INSTRUCTION_NAMES = {"agents.md", "claude.md", "gemini.md"}
SKIP_DIRS = {".git", ".venv", "local", "work", "node_modules", "__pycache__"}
# How a skill finds the cartoagent-lite folder: the same words in every skill (white space aside).
FIND_THE_FOLDER = (
    "The cartoagent-lite folder is the one that holds `cartoagent_lite/` and `AGENTS.md`. When this skill's folder "
    "was reached through a link (`.agents/skills/<name>` is one), resolve the link first, and never cut folder "
    "names off the path as text: `(cd -P \"<this skill's folder>/../..\" && pwd)` works on macOS and Linux and "
    "prints the full path of the folder two above the real skill folder. If the check below fails, find the folder "
    "that holds both and set `LITE` to its full path.")
CHECK_LINE = re.compile(r'^test -f "\$LITE/(cartoagent_lite|js)/(\w+\.(?:py|js))" \|\| '
                        r'echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS\.md"$', re.M)
PATHS_IN_SKILL_MD = ("cartoscope-annotate-roi", "cartoscope-xr-segmentation", "present-results")   # no lite.md
# options that a commands page names and that belong to no script the page runs: {page: {option, ...}}
OTHER_OPTIONS = {"skills/tissue-domains/reference/lite.md": {"--export"}}      # an option of sbatch


def skill_names():
    return sorted(n for n in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, n, "SKILL.md")))


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
        return fh.read()


def front_matter(name):
    text = read("skills", name, "SKILL.md")
    assert text.startswith("---\n"), f"{name}: no front matter"
    return yaml.safe_load(text[4:text.index("\n---", 4)]), text


def check_every_skill_is_linked():
    """Codex finds the skills of a repository in .agents/skills: one relative link per skill and nothing else."""
    assert os.path.isdir(LINKS), ".agents/skills is missing: run scripts/link-skills.sh"
    names = skill_names()
    assert len(names) >= 10, names
    found = sorted(n for n in os.listdir(LINKS) if not n.startswith("."))
    assert found == names, f".agents/skills does not match skills/: run scripts/link-skills.sh ({found} vs {names})"
    for name in names:
        link = os.path.join(LINKS, name)
        assert os.path.islink(link), f".agents/skills/{name} is not a link: run scripts/link-skills.sh"
        assert os.readlink(link) == f"../../skills/{name}", f".agents/skills/{name} is not a relative link"
        assert os.path.isfile(os.path.join(link, "SKILL.md")), name
    assert ".agents/skills" in read("scripts", "link-skills.sh")


def check_links_are_not_hidden_from_git():
    if not os.path.exists(os.path.join(REPO, ".git")):
        return                                    # a copy of the files without git: nothing to ask
    paths = [f".agents/skills/{n}" for n in skill_names()] + [
        "AGENTS.md", ".agents/plugins/marketplace.json", ".codex-plugin/plugin.json",
        ".antigravity-plugin/plugin.json"]
    try:
        r = subprocess.run(["git", "-C", REPO, "check-ignore", "--no-index", *paths], capture_output=True, text=True)
    except OSError:
        return                                    # no git program
    assert r.returncode == 1 and not r.stdout.strip(), f".gitignore hides: {r.stdout}"


def check_agents_md():
    """Short, with every skill named; and no second instructions file that an agent would
    read as well (a CLAUDE.md here would also be read inside a cartoagent checkout, whose lite/ this is)."""
    data = open(os.path.join(REPO, "AGENTS.md"), "rb").read()
    assert len(data) < MAX_INSTRUCTIONS_BYTES, f"AGENTS.md is {len(data)} bytes; keep it under {MAX_INSTRUCTIONS_BYTES}"
    text = data.decode("utf-8")
    for name in skill_names():
        assert f"`{name}`" in text, f"AGENTS.md does not name the skill {name}"
    found = []
    for folder, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        found += [os.path.relpath(os.path.join(folder, f), REPO) for f in files if f.lower() in INSTRUCTION_NAMES]
    assert found == ["AGENTS.md"], f"only AGENTS.md at the root is an instructions file, found {found}"


def check_front_matter():
    """name (the folder name) and description only, within the limits of Claude Code and Codex."""
    total = 0
    for name in skill_names():
        meta, text = front_matter(name)
        assert sorted(meta) == ["description", "name"], f"{name}: front matter holds only name and description"
        assert meta["name"] == name and 1 <= len(name) <= 64 and NAME.match(name), name
        description = " ".join(str(meta["description"]).split())
        limit = MAX_DESCRIPTION_CHARS if name in LONG_DESCRIPTIONS else MAX_DESCRIPTION_USUAL
        assert 1 <= len(description) <= limit, f"{name}: description is {len(description)} characters, limit {limit}"
        assert len(text.splitlines()) < 500, f"{name}: SKILL.md has {len(text.splitlines())} lines"
        total += len(description)
    assert total < MAX_DESCRIPTIONS_TOTAL, f"the skill descriptions are {total} characters together"


def check_skills_name_no_agent_variable():
    """A skill finds the scripts from its own folder, in any agent: no variable that only one agent sets."""
    for folder, dirs, files in os.walk(SKILLS):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith((".md", ".py", ".sh", ".yaml", ".yml", ".json", ".txt")):
                path = os.path.join(folder, f)
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                for word in ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CODEX_HOME", "PLUGIN_ROOT}"):
                    assert word not in text, f"{os.path.relpath(path, REPO)} uses {word}"


def check_skills_find_the_folder():
    """Every skill says in the same words how to find the cartoagent-lite folder, and checks it with one line
    that names a file that exists and says what to do when it fails. A skill folder under .agents/skills is a
    link: going up two folders in the text of that path ends in .agents/, so the link is resolved first."""
    pages = {n: ("reference", "lite.md") for n in skill_names()
             if os.path.isfile(os.path.join(SKILLS, n, "reference", "lite.md"))}
    pages.update({n: ("SKILL.md",) for n in PATHS_IN_SKILL_MD})
    assert sorted(pages) == skill_names(), f"no page with the paths: {sorted(set(skill_names()) - set(pages))}"
    for name, parts in sorted(pages.items()):
        where = "/".join(("skills", name) + parts)
        text = read("skills", name, *parts)
        plain = " ".join(re.sub(r"^> ?", "", text, flags=re.M).split())        # the two Paths blocks are quoted
        assert FIND_THE_FOLDER in plain, f"{where}: the paragraph on finding the cartoagent-lite folder changed"
        assert "<this skill's folder>/../.." in plain and "LITE=<that folder>" in plain, where
        lines = CHECK_LINE.findall(re.sub(r"^> ?", "", text, flags=re.M))
        assert len(lines) == 1, f"{where}: one check line after LITE=, with what to do when it fails"
        assert os.path.isfile(os.path.join(REPO, *lines[0])), f"{where}: the check names a missing file {lines[0]}"
        assert "is not the cartoagent-lite folder" not in text and "/path/to/cartoagent-lite" not in text, where
    for name in skill_names():                       # no script and no page by a path relative to the skill
        skill_dir = os.path.join(SKILLS, name)
        for folder, dirs, files in os.walk(skill_dir):   # SKILL.md and every page under reference/
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if not f.endswith(".md"):
                    continue
                path = os.path.join(folder, f)
                where = os.path.relpath(path, REPO)
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                assert not re.search(r"python3? (cartoagent_lite|scripts)/", text), \
                    f"{where}: run scripts as \"$LITE/cartoagent_lite/...\""
                for target in re.findall(r"\]\((\.\.?/[^)#\s]*)", text):
                    inside = os.path.normpath(os.path.join(folder, target))
                    assert inside == skill_dir or inside.startswith(skill_dir + os.sep), \
                        f"{where}: name a page of the repository under $LITE, not by a relative link ({target})"
    # the link form does what the paragraph says (where the checkout has its links)
    link = os.path.join(LINKS, skill_names()[0])
    if os.path.islink(link):
        assert os.path.realpath(os.path.join(link, "..", "..")) == os.path.realpath(REPO)
        assert os.path.normpath(os.path.join(link, "..", "..")) != REPO, "cut as text, the path ends in .agents/"


def check_plugin_files_agree():
    """The plugin of Claude Code and the plugin of Codex are one plugin: the same name, description, licence,
    repository and author, and the same version handling (neither states a version, so an install follows the
    repository). Both marketplaces offer that one plugin from the repository root."""
    claude = json.loads(read(".claude-plugin", "plugin.json"))
    codex = json.loads(read(".codex-plugin", "plugin.json"))
    for key in ("name", "description", "license", "repository", "author", "version"):
        assert claude.get(key) == codex.get(key), f"plugin.json: {key} differs between .claude-plugin and .codex-plugin"
    assert "version" not in claude and "version" not in codex, "no version on purpose (README, Install as a plugin)"
    assert NAME.match(codex["name"])
    assert codex.get("skills") == "./skills/", codex.get("skills")
    for key, value in (codex.get("interface") or {}).items():
        if key in ("composerIcon", "logo", "logoDark"):
            assert value.startswith("./") and os.path.isfile(os.path.join(REPO, value)), f"interface.{key}"

    claude_market = json.loads(read(".claude-plugin", "marketplace.json"))
    codex_market = json.loads(read(".agents", "plugins", "marketplace.json"))
    assert claude_market["name"] == codex_market["name"] == codex["name"]
    assert len(claude_market["plugins"]) == len(codex_market["plugins"]) == 1
    a, b = claude_market["plugins"][0], codex_market["plugins"][0]
    assert a["name"] == b["name"] == codex["name"]
    assert a["source"] == "./", a["source"]
    assert b["source"] == {"source": "local", "path": "./"}, b["source"]
    assert b["policy"]["installation"] in ("AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"), b["policy"]
    assert b["policy"]["authentication"] == "ON_INSTALL", b["policy"]
    assert b.get("category"), "a Codex marketplace entry states its category"
    assert (codex_market.get("interface") or {}).get("displayName")


SKILL_PAGES = None
OPT = re.compile(r"(?<![\w-])(--[a-z][\w-]*[\w])(?![\w-])")
PLACEHOLDER = re.compile(r"[<>*{}$]")
REPO_PATH = re.compile(r"(?:\$LITE/|(?<=`))((?:cartoagent_lite|scripts|js|docs|runbooks|data|tests)/[\w./<>*{}-]+)")
MACHINE_PATH = re.compile(r"(?:^|(?<=[\s`'\"(=:,]))(?:/(?:Users|home|private|tmp|var|opt|mnt|data|scratch)/[\w.~-]|~/[\w-])")
STEP_OPTIONS = {"--step", "--title", "--help"}


def skill_pages():
    """{path relative to the repository: text} of SKILL.md and every page under reference/."""
    global SKILL_PAGES
    if SKILL_PAGES is None:
        SKILL_PAGES = {}
        for folder, dirs, files in os.walk(SKILLS):
            for f in sorted(files):
                if f.endswith(".md"):
                    path = os.path.join(folder, f)
                    with open(path, encoding="utf-8") as fh:
                        SKILL_PAGES[os.path.relpath(path, REPO)] = fh.read()
    return SKILL_PAGES


def command_lines(text):
    """The commands of the fenced code blocks, lines ending in a backslash joined, comments cut."""
    out, block, inside = [], [], False
    for line in text.splitlines():
        line = re.sub(r"^> ?", "", line)
        if line.lstrip().startswith("```"):
            if inside:
                out += [ln.split(" #")[0] for ln in "\n".join(block).replace("\\\n", " ").splitlines()]
                block = []
            inside = not inside
        elif inside:
            block.append(line)
    return out


def check_skill_pages_name_files_that_exist():
    """Every link of a skill page leads to a file, and every file of the repository that a page names (after
    `$LITE/`, or as a path in backticks) is there. A page that names a file which left the repository fails here."""
    for where, text in sorted(skill_pages().items()):
        folder = os.path.dirname(os.path.join(REPO, where))
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:|#", target):
                continue
            assert os.path.exists(os.path.join(folder, target.split("#")[0])), f"{where}: the link {target} leads nowhere"
        for path in REPO_PATH.findall(text):
            path = path.rstrip(".,:;")
            if PLACEHOLDER.search(path):
                path = os.path.dirname(PLACEHOLDER.split(path)[0] + "x")      # the folder before the placeholder
            assert os.path.exists(os.path.join(REPO, path)), f"{where} names {path}, which is not in the repository"
        found = MACHINE_PATH.search(text)
        assert not found, f"{where} names a folder of one computer: {found.group(0)!r}"


def script_help(script, sub=()):
    """(options, sub-commands) of `python3 <script> <sub...> --help`. A script of cartoagent_lite runs in this process
    (tests/inprocess.py: its own __main__ block, with the options session_log adds), at the width a pipe gets; any
    other script runs as a new process."""
    words = [*sub, "--help"]
    env = {"COLUMNS": "80", "PYTHONDONTWRITEBYTECODE": "1"}
    if script.startswith("cartoagent_lite/"):
        import inprocess
        r = inprocess.run(os.path.basename(script), words, env=env)
    else:
        r = subprocess.run([sys.executable, os.path.join(REPO, script), *words], capture_output=True, text=True,
                           cwd=REPO, env=dict(os.environ, **env))
    assert r.returncode == 0 and "usage:" in r.stdout, f"{script} {' '.join(words)} failed: {r.stderr[-300:]}"
    usage = r.stdout.split("\n\n")[0]
    subs = re.search(r"\{([\w,\s-]+)\}\s+\.\.\.\s*$", usage)   # argparse ends the usage of sub-commands with "{a,b} ..."
    return set(OPT.findall(r.stdout)), ("".join(subs.group(1).split()).split(",") if subs else [])


HELP = {}       # {(script, sub-command words): options}, filled once for every script asked for


def all_help(scripts):
    """{(script, sub-command words): options} for every script and every sub-command it has, two levels deep."""
    todo = [(s, ()) for s in sorted(scripts) if (s, ()) not in HELP]
    while todo:
        nxt = []
        for key in todo:
            options, subs = script_help(*key)
            HELP[key] = options
            if len(key[1]) < 2:
                nxt += [(key[0], key[1] + (sub,)) for sub in subs]
        todo = nxt
    return {k: v for k, v in HELP.items() if k[0] in scripts}


def check_skill_commands_exist():
    """Every script a skill page runs is in the repository; the sub-command is one the script has; every option
    on the command line is one that command takes; and every option a commands page names is an option of one of
    the scripts that page runs."""
    call = re.compile(r"python3?\s+\"?\$LITE\"?/((?:cartoagent_lite|scripts)/[\w/]+\.py)\"?((?:\s+[a-z][\w-]*)*)")
    calls = []
    for where, text in sorted(skill_pages().items()):
        for line in command_lines(text):
            for part in re.split(r"\s(?:\|\||&&|\||;)\s", line):
                m = call.search(part)
                if m:
                    assert os.path.isfile(os.path.join(REPO, m.group(1))), f"{where} runs {m.group(1)}: no such script"
                    calls.append((where, m.group(1), m.group(2).split(), part))
    assert len(calls) > 100, len(calls)
    span = re.compile(r"^(?:python3?\s+\S*?)?(\w+)\.py\"?((?:\s+[a-z][\w-]*)*)")
    for where, text in sorted(skill_pages().items()):          # a code span that names a script with options
        for words in re.findall(r"`([^`\n]*\.py[^`\n]*)`", text):
            m = span.match(words)
            if m and OPT.search(words) and os.path.isfile(os.path.join(REPO, "cartoagent_lite", m.group(1) + ".py")):
                calls.append((where, f"cartoagent_lite/{m.group(1)}.py", m.group(2).split(), words))
    lite_pages = sorted(w for w in skill_pages() if w.endswith(os.path.join("reference", "lite.md")))
    named = {}                                      # the scripts a commands page names, run or not
    for page in lite_pages:
        named[page] = {script for _, script, _, _ in (c for c in calls if c[0] == page)}
        named[page] |= {f"cartoagent_lite/{n}.py" for n in re.findall(r"(?<!\w)(\w+)\.py\b", skill_pages()[page])
                        if os.path.isfile(os.path.join(REPO, "cartoagent_lite", n + ".py"))}
    have = all_help({script for _, script, _, _ in calls} | set().union(*named.values()))
    for where, script, words, part in calls:
        sub = ()
        for word in words:                         # the words after the script that are sub-commands
            if (script, sub + (word,)) not in have:
                break
            sub += (word,)
        deeper = [k for k in have if k[0] == script and len(k[1]) == len(sub) + 1 and k[1][:len(sub)] == sub]
        assert not deeper or "--help" in part, f"{where}: {script} needs a sub-command it has: {part.strip()}"
        takes = set().union(*(have[(script, sub[:i])] for i in range(len(sub) + 1)))
        bad = sorted(set(OPT.findall(part)) - takes - STEP_OPTIONS)
        assert not bad, f"{where}: {script} {' '.join(sub)} has no option {bad}: {part.strip()}"
    for page in lite_pages:
        takes = set().union(*(options for (script, _), options in have.items() if script in named[page]))
        bad = sorted(set(OPT.findall(skill_pages()[page])) - takes - STEP_OPTIONS - OTHER_OPTIONS.get(page, set()))
        assert not bad, f"{page} names options that none of the scripts it names has: {bad}"


# ---------------------------------------------------------------- what a skill page says about a script
# (until 2026-12-30 in tests/test_skill_pages.py) Every option of a skill's own scripts is named on its commands
# page; every column of a written table is named on the page that describes it; the layer settings, the Bookmark
# settings keys and the spec of the cross-platform figure that the pages show are the ones the code reads; every
# browser function a CartoScope skill calls is in js/. No check here reads the wording of a page.

# {skill: the scripts whose every option its reference/lite.md names}
OWN = {
    "annotate-factors": ("annotate_labels",),
    "boundary-spread": ("boundary_spread",),
    "catalog-survey": ("catalog_survey",),
    "characterize-programs": ("programs", "hosts", "coloc", "shell_surface", "gene_neighbours"),
    "compare-annotations": ("crosstab", "marker_shares", "sankey"),
    "compare-conditions": ("composition", "explained", "region_de", "sample_de", "samples"),
    "compare-models": ("compare_models", "match_colors", "k_report"),
    "cross-platform-benchmark": ("platform_panels",),
    "gradient-profiles": ("axis_profile", "axis_trace", "distance_profile", "edge_profile"),
    "spatial-maps": ("maps", "overlay", "sample_views"),
    "tissue-domains": ("partition",),
}
# options a page may leave out: every skill's first page says how a Dataset is named
NOT_ON_THE_PAGE = {"compare-annotations": {"--catalog-dir", "--dataset"}}
# options of catalog_survey.py that state no rule of the survey
NO_RULE = {"--help", "--out-dir", "--work", "--tissue", "--index", "--no-gene-counts", "--jobs", "--timeout", "--top"}


def page(skill, *parts):
    return read("skills", skill, *parts)


def check_every_option_is_on_the_page():
    have = all_help({f"cartoagent_lite/{n}.py" for names in OWN.values() for n in names})
    for skill, names in sorted(OWN.items()):
        named = set(OPT.findall(page(skill, "reference", "lite.md")))
        for n in names:
            takes = set().union(*(o for (script, _), o in have.items() if script == f"cartoagent_lite/{n}.py"))
            missing = sorted(takes - named - STEP_OPTIONS - NOT_ON_THE_PAGE.get(skill, set()))
            assert not missing, f"skills/{skill}/reference/lite.md does not name {missing} of {n}.py"
    rules = page("catalog-survey", "reference", "rules.md")
    for opt in sorted(have[("cartoagent_lite/catalog_survey.py", ())] - NO_RULE):
        assert f"`{opt}" in rules, f"skills/catalog-survey/reference/rules.md does not say which rule {opt} states"


def check_every_column_is_on_the_page():
    from cartoagent_lite import boundary_spread, catalog_survey, datasets, dotplot, gene_neighbours, regions
    from cartoagent_lite import platform_panels as P
    dots = page("marker-dotplot", "reference", "dots.md")
    for col in dotplot.TIDY_COLS + dotplot.DETAIL_COLS:
        assert f"`{col}`" in dots, f"marker-dotplot, reference/dots.md: the column {col}"
    lite = page("define-regions", "reference", "lite.md")
    for col in regions.TABLE_COLS:
        assert f"`{col}`" in page("define-regions", "reference", "regions.md") or col in lite, \
            f"define-regions: the column {col}"
    lite = page("boundary-spread", "reference", "lite.md")
    for col in boundary_spread.BAND_COLS + boundary_spread.SUMMARY_COLS:
        assert re.search(rf"(?<!\w){re.escape(col)}(?!\w)", lite), f"boundary-spread: the column {col}"
    lite = page("catalog-survey", "reference", "lite.md")
    for col in catalog_survey.RULE_COLUMNS + catalog_survey.SURVEY_COLUMNS + catalog_survey.SET_COLUMNS:
        assert f"`{col}`" in lite, f"catalog-survey: the column {col}"
    assert str(catalog_survey.load_settings()["gene_counts_file"]) in lite
    lite = page("find-datasets", "reference", "lite.md")
    for col in tuple(datasets.SEARCH_COLUMNS) + ("model", "family", "K", "layers"):
        assert col in lite, f"find-datasets: the column {col}"
    row = [ln for ln in page("characterize-programs", "reference", "lite.md").splitlines()
           if ln.startswith("| `<name>.gene_neighbours.tsv`")]
    assert len(row) == 1, "characterize-programs: one row of the file table for the gene_neighbours table"
    cols = re.findall(r"`([a-z0-9_ ]+)`", row[0].split("radius:", 1)[1])
    assert cols and cols[0].split() == list(gene_neighbours.TABLE_COLS), (cols, gene_neighbours.TABLE_COLS)
    lite = page("cross-platform-benchmark", "reference", "lite.md")
    for col in ("on_panel", "name_in_dataset", "molecules", "rank", "platform", "organism", "disease", "n_genes",
                "n_molecules", "molecules_in_dataset", "molecules_in_field", "role", "relies_on", "state",
                "field_share_dots", "field_share_tissue", "panel_notes", "region"):
        assert f"`{col}`" in lite and (col in P.GENE_TABLE or col in P.COVERAGE), f"cross-platform-benchmark: {col}"


def check_the_figure_spec_on_the_page():
    """The spec that the cross-platform page shows is one the script reads, and the defaults in its options table
    are the script's."""
    from cartoagent_lite import miniyaml
    from cartoagent_lite import platform_panels as P
    lite = page("cross-platform-benchmark", "reference", "lite.md")
    spec = lite.split("```yaml")[1].split("```")[0]
    S = P.normalize_spec(miniyaml.load(spec.replace("[<x>, <y>]", "[10, 20]")))
    assert S["genes"] and S["panels"], "the spec shown has genes and panels"
    for opt, default in (("--min-panels N", P.MIN_PANELS), ("--min-regions N", P.MIN_REGIONS),
                         ("--max-genes N", P.MAX_GENES), ("--genes-per-region N", P.GENES_PER_REGION),
                         ("--compare technology", P.COMPARE[0])):
        assert f"| `{opt}` | {default} |" in lite, f"cross-platform-benchmark: the default of {opt}"


def check_the_layer_settings_on_the_page():
    """Every layer setting the spatial-maps page names is one overlay.py takes, every one it takes is named, and
    the layers shown in its table parse."""
    from cartoagent_lite import overlay
    lite = page("spatial-maps", "reference", "lite.md")
    part = lite.split("## 4 · Several layers in one picture", 1)[1].split("\n## ", 1)[0]
    named = set(re.findall(r"`([a-z]+)=", part))
    takes = {s for v in overlay.SETTINGS.values() for s in v}
    assert named == takes, (sorted(named - takes), sorted(takes - named))
    rows = re.findall(r"^\| [^|]+ \| (`--layer [^|]+`) \|$", part, re.M)
    assert rows, "the table of layers"
    for row in rows:
        for layer in re.findall(r"--layer (\S+?)`?(?= |$)", row.strip("`")):
            overlay.parse_layer(layer.replace("<K>", "1"))


def check_the_bookmark_settings_on_the_page():
    """reference/settings.md lists every key the Bookmark writer reads; the site is set in one place."""
    from cartoagent_lite import bookmark_file as bf
    text = page("cartoscope-bookmark", "reference", "settings.md")
    table = text[text.index("## Keys"):text.index("## ROI files")]
    for key in bf.TOP_KEYS:
        assert f"| `{key}` |" in table, key
    for kind, keys in bf.LAYER_KEYS.items():
        for key in keys:
            if key in ("kind", "id", "opacity", "visible"):
                assert f"| layer `{key}` |" in table, key
            else:
                assert f"| {kind} `{key}` |" in table, (kind, key)
    for key in bf.ROI_KEYS:
        assert f"| roi `{key}` |" in table, key
    with open(os.path.join(REPO, "cartoagent_lite", "bookmark_file.py"), encoding="utf-8") as f:
        src = f.read()
    body = src[src.index('"""', src.index('"""') + 3) + 3:]
    hosts = [line.split("#")[0].strip() for line in body.splitlines() if "cartoscope.app" in line]
    assert hosts == ['SITE_DEFAULT = "https://main.cartoscope.app"'], hosts
    for name in ("playwright_bookmark_upload.js", "playwright_bookmark_download.js"):
        with open(os.path.join(REPO, "js", name), encoding="utf-8") as f:
            js = f.read()
        assert "cartoscope.app" not in js and js.count("__CFG__") == 1, f"{name} takes the site from CFG"


def check_the_browser_functions_exist():
    """Every function of a browser module that a CartoScope skill calls is one the module in js/ has."""
    have = {}
    jsdir = os.path.join(REPO, "js")
    for name in sorted(os.listdir(jsdir)):
        if name.endswith(".js"):
            with open(os.path.join(jsdir, name), encoding="utf-8") as f:
                src = f.read()
            for m in re.finditer(r"window\.(_carto\w+) = \{(.*?)\};", src, re.S):
                have.setdefault(m.group(1), set()).update(re.findall(r"^\s*(\w+)\s*:", m.group(2), re.M))
    for skill in ("cartoscope-roi-geojson", "cartoscope-burst-draw"):
        calls = set(re.findall(r"(_carto\w+)\.(\w+)\(", page(skill, "SKILL.md")))
        assert calls, f"{skill}: SKILL.md calls the browser modules"
        bad = sorted(f"{mod}.{fn}" for mod, fn in calls if fn not in have.get(mod, set()))
        assert not bad, f"{skill}: not in js/: {bad}"



# ---------------------------------------------------------------- the manifest for Google Antigravity
# .antigravity-plugin/plugin.json: valid JSON, only the keys Google's schema allows, the same plugin as the manifests
# of Claude Code and Codex, and the version of pyproject.toml. (Until 2026-12-16 in tests/test_antigravity_plugin.py.)
# The facts below were copied on 2026-12-04 from
#   https://antigravity.google/schemas/v1/plugin.json   (the schema; it allows no other key)
#   https://antigravity.google/docs/build-plugins        (the field table)
# When Google changes the schema, change the copy here.
ANTIGRAVITY_MANIFEST = os.path.join(REPO, ".antigravity-plugin", "plugin.json")

# the schema: every key it allows, with the type it asks for ("additionalProperties": false)
ANTIGRAVITY_KEYS = {
    "$schema": str, "name": str, "displayName": str, "display_name": str, "description": str, "version": str,
    "disabled": bool, "logo": str, "suggestedPrompts": list, "suggested_prompts": list, "skills": (str, list),
    "author": (str, dict), "homepage": str, "repository": str, "license": str, "keywords": list,
    "extensions": dict, "source": str, "sourcePath": str, "source_path": str,
}
ANTIGRAVITY_SET_BY_IMPORTS = {"source", "sourcePath", "source_path"}       # the schema: "Don't set it yourself."
ANTIGRAVITY_AUTHOR_KEYS = {"name", "email", "url"}
ANTIGRAVITY_SCHEMA_NAME = re.compile(r"^[a-zA-Z0-9_-]+$")                  # the schema
ANTIGRAVITY_KEBAB_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")           # the field table; anything else is a warning
ANTIGRAVITY_MAX_PROMPTS = 3                                                # the schema: "maxItems": 3
ANTIGRAVITY_DESCRIPTION_CHARS = (120, 160)                                 # the field table: "120-160 characters recommended"
ANTIGRAVITY_LOGO = re.compile(r"\.(png|svg|jpe?g|webp)$", re.I)
ANTIGRAVITY_SCHEMA_URL = "https://antigravity.google/schemas/v1/plugin.json"


def load_json(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def check_antigravity_only_allowed_keys():
    assert os.path.isfile(ANTIGRAVITY_MANIFEST), ".antigravity-plugin/plugin.json is missing"
    m = load_json(".antigravity-plugin", "plugin.json")
    assert isinstance(m, dict)
    for key, value in m.items():
        assert key in ANTIGRAVITY_KEYS, f"{key}: Google's schema does not allow this key"
        assert isinstance(value, ANTIGRAVITY_KEYS[key]) and not (ANTIGRAVITY_KEYS[key] is str and isinstance(value, bool)), \
            f"{key}: wrong type (a known key of the wrong type stops the plugin from loading)"
        assert key not in ANTIGRAVITY_SET_BY_IMPORTS, f"{key} is set by plugin imports only"
    assert m.get("$schema") == ANTIGRAVITY_SCHEMA_URL, "names the schema, so that an editor checks the file"
    author = m.get("author")
    if isinstance(author, dict):
        assert set(author) <= ANTIGRAVITY_AUTHOR_KEYS and all(isinstance(v, str) for v in author.values()), author
    for key in ("keywords", "suggestedPrompts", "suggested_prompts"):
        assert all(isinstance(v, str) for v in m.get(key, [])), key
    assert all(k == k.lower() for k in m.get("keywords", [])), "keywords are lowercase"
    assert "skills" not in m, "skills/ is loaded by default; the key is for extra folders only"
    assert m.get("disabled", False) is False, "disabled: true makes the plugin start switched off when installed"


def check_antigravity_name_and_version():
    m = load_json(".antigravity-plugin", "plugin.json")
    name = m.get("name")
    assert name and ANTIGRAVITY_SCHEMA_NAME.match(name) and ANTIGRAVITY_KEBAB_NAME.match(name), f"name is not kebab-case: {name!r}"
    version = m.get("version")
    assert isinstance(version, str) and version.strip(), "a manifest without a version gets a warning"
    project = os.path.join(REPO, "pyproject.toml")
    if os.path.isfile(project):
        with open(project, "rb") as fh:
            stated = tomllib.load(fh).get("project", {}).get("version")
        if stated is not None:
            assert version == stated, f"version {version!r} differs from pyproject.toml ({stated!r})"


def check_antigravity_same_plugin_as_the_other_manifests():
    """One plugin for three tools: the same name, author, repository and licence. The description is shorter
    here (Google asks for 120 to 160 characters), so it is not compared."""
    m = load_json(".antigravity-plugin", "plugin.json")
    claude = load_json(".claude-plugin", "plugin.json")
    codex = load_json(".codex-plugin", "plugin.json")
    for key in ("name", "author", "repository", "license"):
        assert m.get(key) == claude.get(key) == codex.get(key), f"{key} differs from the other plugin.json files"
    website = (codex.get("interface") or {}).get("websiteURL")
    if website and "homepage" in m:
        assert m["homepage"] == website, "homepage is the address the Codex manifest gives"
    for key in ("homepage", "repository"):
        assert m.get(key, "https://").startswith("https://"), key


def check_antigravity_description_and_prompts():
    m = load_json(".antigravity-plugin", "plugin.json")
    low, high = ANTIGRAVITY_DESCRIPTION_CHARS
    n = len(m.get("description", ""))
    assert low <= n <= high, f"description is {n} characters; Google recommends {low} to {high}"
    prompts = m.get("suggestedPrompts", [])
    assert len(prompts) <= ANTIGRAVITY_MAX_PROMPTS and "suggested_prompts" not in m, prompts
    readme = open(os.path.join(REPO, "README.md"), encoding="utf-8").read()
    for prompt in prompts:
        assert prompt.strip(), "an empty prompt"
        other = [a for a in re.findall(r"\b[a-zA-Z][a-zA-Z0-9+.-]*://", prompt) if a != "s3://"]
        assert not other, f"a Dataset is named by its full s3:// address, not by {other[0]}...: {prompt}"
        for address in re.findall(r"s3://\S+", prompt):
            address = address.rstrip("?.,")
            assert address.endswith("/catalog.yaml"), f"a Dataset is named by its full address: {address}"
            assert address in readme, f"the address is not one of the README's examples: {address}"
        assert "s3://" in prompt or not re.search(r"\b[a-z0-9]+(-[a-z0-9]+){2,}-\d{8}\b", prompt), \
            f"a Dataset is named by its full s3:// address, not by an id: {prompt}"


def check_antigravity_logo():
    """No picture is in the repository, so the manifest names none. When one is added, it must be there."""
    m = load_json(".antigravity-plugin", "plugin.json")
    if "logo" in m:
        assert ANTIGRAVITY_LOGO.search(m["logo"]) and not m["logo"].startswith("/"), m["logo"]
        assert os.path.isfile(os.path.join(REPO, m["logo"])), f"logo file is missing: {m['logo']}"


def main():
    checks = [check_every_skill_is_linked, check_links_are_not_hidden_from_git, check_agents_md, check_front_matter,
              check_skills_name_no_agent_variable, check_skills_find_the_folder, check_plugin_files_agree,
              check_skill_pages_name_files_that_exist, check_skill_commands_exist,
              check_every_option_is_on_the_page, check_every_column_is_on_the_page, check_the_figure_spec_on_the_page,
              check_the_layer_settings_on_the_page, check_the_bookmark_settings_on_the_page,
              check_the_browser_functions_exist,
              check_antigravity_only_allowed_keys, check_antigravity_name_and_version, check_antigravity_same_plugin_as_the_other_manifests,
              check_antigravity_description_and_prompts, check_antigravity_logo]
    for check in checks:
        check()
        print(f"  ok: {check.__name__[6:]}")
    print(f"PASS tests/test_agent_files.py ({len(checks)} checks)")


if __name__ == "__main__":
    sys.exit(main())
