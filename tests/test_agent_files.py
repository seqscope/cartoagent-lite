#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (cartoagent-lite for Codex as well as Claude Code). Transform:
#   author; the checks of the links and of the front matter follow cartoagent's tests/test_agent_files.py
#   (cartoagent, Apache-2.0). See PROVENANCE.tsv.
"""The files through which a coding agent gets cartoagent-lite's instructions and skills: AGENTS.md, the skill
links in .agents/skills (Codex), the front matter every agent accepts, and the plugin files of Claude Code
(.claude-plugin/) and Codex (.codex-plugin/, .agents/plugins/), which must agree; and the lines by which every
skill finds the scripts, also from a skill folder reached through a link. Reads the checkout only. The manifest
for Google Antigravity has its own test, tests/test_antigravity_plugin.py.

Run: python3 tests/test_agent_files.py   (needs pyyaml)
"""

import json
import os
import re
import subprocess
import sys

import yaml

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS_DIR)
SKILLS = os.path.join(REPO, "skills")
LINKS = os.path.join(REPO, ".agents", "skills")
MAX_INSTRUCTIONS_BYTES = 8_000       # Codex reads up to 32 KiB of AGENTS.md files in all; this one stays far below
MAX_DESCRIPTION_CHARS = 1024         # one skill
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
    """Short, with the ground rules and every skill named; and no second instructions file that an agent would
    read as well (a CLAUDE.md here would also be read inside a cartoagent checkout, whose lite/ this is)."""
    data = open(os.path.join(REPO, "AGENTS.md"), "rb").read()
    assert len(data) < MAX_INSTRUCTIONS_BYTES, f"AGENTS.md is {len(data)} bytes; keep it under {MAX_INSTRUCTIONS_BYTES}"
    text = data.decode("utf-8")
    assert text.startswith("# cartoagent-lite: instructions for the agent\n")
    for heading in ("## Skills", "## How to run a script", "## Rules"):
        assert f"\n{heading}\n" in text, heading
    for rule in ("Public data only", "Results stay local", "Never upload or publish", "Never sign in for the user",
                 "Names are drafts", "Where files go", "punkst is found or downloaded", "skills/<name>/SKILL.md",
                 "python3 <root>/cartoagent_lite/<script>.py --help", "s3://<bucket>/<path>/catalog.yaml",
                 "cartostore.s3.amazonaws.com", "github.com"):
        assert rule in text, f"AGENTS.md lost: {rule}"
    # the user's request comes first: the first of the rules, with its five parts; and no script around a script
    plain = " ".join(text.split())
    rules = plain[plain.index("## Rules"):plain.index("## Results in order")]
    assert rules.startswith("## Rules - **The user's request comes first.**"), rules[:80]
    for part in ("A skill's defaults apply only where the user said nothing.",
                 "which defaults that shape the result you apply and how to state another",
                 "No default removes or reshapes what was asked.",
                 "Never make a rule stricter than it is written: keep a doubtful case and say the doubt.",
                 "Do what was asked even when you would advise otherwise, and say your advice.",
                 "Do not wrap a lite script in a script of your own to change what it does: use its options, and if "
                 "an option is missing, say so."):
        assert part in rules, f"AGENTS.md, Rules, lost: {part}"
    assert "`## Rules applied`" in plain and "its kind (the user's request, a default, or always kept)" in plain, \
        "AGENTS.md: the rules in the notes, with their three kinds"
    # a rule or a setting of the package is never called "shipped": nothing here stands for a rule nobody stated
    assert not re.search(r"\bshipped\b", text, re.I), "AGENTS.md: say 'a default', not 'shipped'"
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
        assert 1 <= len(description) <= MAX_DESCRIPTION_CHARS, f"{name}: description is {len(description)} characters"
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


def check_readme_says_how():
    text = read("README.md")
    assert "\n## Use with Codex\n" in text
    for needle in (".agents/skills", "$HOME/.agents/skills", "codex plugin marketplace add seqscope/cartoagent-lite",
                   "codex plugin add cartoagent-lite@cartoagent-lite", "cartostore.s3.amazonaws.com",
                   "release-assets.githubusercontent.com", "AGENTS.md"):
        assert needle in text, f"README, Use with Codex: {needle}"
    assert "\n## Use with Google Antigravity\n" in text
    part = text[text.index("\n## Use with Google Antigravity\n"):]
    part = part[:part.index("\n## ", 4)]
    for needle in (".antigravity-plugin/plugin.json", "agy plugin install https://github.com/seqscope/cartoagent-lite",
                   "agy plugin validate", "antigravity.google.com", "Not yet tried", "git archive",
                   "https://antigravity.google/docs/"):
        assert needle in part, f"README, Use with Google Antigravity: {needle}"
    for invented in ("Antigravity Web", "Antigravity Cloud"):
        assert invented not in part, f"README, Use with Google Antigravity: {invented}"
    # Google recommends validate without --strict for a repository that serves several tools: no command line
    # (in a code block or in backticks, with any path) may pass it
    strict = re.search(r"agy plugin validate[^\n`]*--strict", text)
    assert not strict, f"README: {strict.group(0)!r}; run agy plugin validate without --strict here"
    # facts that rest on Google's pages, kept as they are (each was once missing or linked to the wrong page)
    for needle in ("rolling out gradually", "build-plugins#publish-to-the-antigravity-marketplace",
                   "select your fork", "`cartoagent-lite/skills/<name>/`"):
        assert needle in part, f"README, Use with Google Antigravity: {needle}"
    assert "attach `seqscope/cartoagent-lite` or" not in part, "Google's page does not say another owner's repository can be attached"


def main():
    checks = [check_every_skill_is_linked, check_links_are_not_hidden_from_git, check_agents_md, check_front_matter,
              check_skills_name_no_agent_variable, check_skills_find_the_folder, check_plugin_files_agree,
              check_readme_says_how]
    for check in checks:
        check()
        print(f"  ok: {check.__name__[6:]}")
    print(f"PASS tests/test_agent_files.py ({len(checks)} checks)")


if __name__ == "__main__":
    sys.exit(main())
