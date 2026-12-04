#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-04 (the plugin manifest for Google Antigravity). Transform:
#   author. The facts about the manifest are copied from Google's schema and field table (addresses below).
"""The plugin manifest Google Antigravity reads, .antigravity-plugin/plugin.json: valid JSON, only the keys
Google's schema allows, the same plugin as the manifests of Claude Code and Codex, and the version of
pyproject.toml. Reads the checkout only: no network. The links of .agents/skills and the front matter of the
skills are checked by tests/test_agent_files.py, not here.

The facts below were copied on 2026-12-04 from
  https://antigravity.google/schemas/v1/plugin.json   (the schema; it allows no other key)
  https://antigravity.google/docs/build-plugins        (the field table)
When Google changes the schema, change the copy here.

Run: python3 tests/test_antigravity_plugin.py
"""

import json
import os
import re
import sys
import tomllib

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS_DIR)
MANIFEST = os.path.join(REPO, ".antigravity-plugin", "plugin.json")

# the schema: every key it allows, with the type it asks for ("additionalProperties": false)
ALLOWED = {
    "$schema": str, "name": str, "displayName": str, "display_name": str, "description": str, "version": str,
    "disabled": bool, "logo": str, "suggestedPrompts": list, "suggested_prompts": list, "skills": (str, list),
    "author": (str, dict), "homepage": str, "repository": str, "license": str, "keywords": list,
    "extensions": dict, "source": str, "sourcePath": str, "source_path": str,
}
SET_BY_IMPORTS = {"source", "sourcePath", "source_path"}       # the schema: "Don't set it yourself."
AUTHOR_KEYS = {"name", "email", "url"}
SCHEMA_NAME = re.compile(r"^[a-zA-Z0-9_-]+$")                  # the schema
KEBAB_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")           # the field table; anything else is a warning
MAX_PROMPTS = 3                                                # the schema: "maxItems": 3
DESCRIPTION_CHARS = (120, 160)                                 # the field table: "120-160 characters recommended"
LOGO = re.compile(r"\.(png|svg|jpe?g|webp)$", re.I)
SCHEMA_URL = "https://antigravity.google/schemas/v1/plugin.json"


def load(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
        return json.load(fh)


def check_only_allowed_keys():
    assert os.path.isfile(MANIFEST), ".antigravity-plugin/plugin.json is missing"
    m = load(".antigravity-plugin", "plugin.json")
    assert isinstance(m, dict)
    for key, value in m.items():
        assert key in ALLOWED, f"{key}: Google's schema does not allow this key"
        assert isinstance(value, ALLOWED[key]) and not (ALLOWED[key] is str and isinstance(value, bool)), \
            f"{key}: wrong type (a known key of the wrong type stops the plugin from loading)"
        assert key not in SET_BY_IMPORTS, f"{key} is set by plugin imports only"
    assert m.get("$schema") == SCHEMA_URL, "names the schema, so that an editor checks the file"
    author = m.get("author")
    if isinstance(author, dict):
        assert set(author) <= AUTHOR_KEYS and all(isinstance(v, str) for v in author.values()), author
    for key in ("keywords", "suggestedPrompts", "suggested_prompts"):
        assert all(isinstance(v, str) for v in m.get(key, [])), key
    assert all(k == k.lower() for k in m.get("keywords", [])), "keywords are lowercase"
    assert "skills" not in m, "skills/ is loaded by default; the key is for extra folders only"
    assert m.get("disabled", False) is False, "disabled: true makes the plugin start switched off when installed"


def check_name_and_version():
    m = load(".antigravity-plugin", "plugin.json")
    name = m.get("name")
    assert name and SCHEMA_NAME.match(name) and KEBAB_NAME.match(name), f"name is not kebab-case: {name!r}"
    version = m.get("version")
    assert isinstance(version, str) and version.strip(), "a manifest without a version gets a warning"
    project = os.path.join(REPO, "pyproject.toml")
    if os.path.isfile(project):
        with open(project, "rb") as fh:
            stated = tomllib.load(fh).get("project", {}).get("version")
        if stated is not None:
            assert version == stated, f"version {version!r} differs from pyproject.toml ({stated!r})"


def check_same_plugin_as_the_other_manifests():
    """One plugin for three tools: the same name, author, repository and licence. The description is shorter
    here (Google asks for 120 to 160 characters), so it is not compared."""
    m = load(".antigravity-plugin", "plugin.json")
    claude = load(".claude-plugin", "plugin.json")
    codex = load(".codex-plugin", "plugin.json")
    for key in ("name", "author", "repository", "license"):
        assert m.get(key) == claude.get(key) == codex.get(key), f"{key} differs from the other plugin.json files"
    website = (codex.get("interface") or {}).get("websiteURL")
    if website and "homepage" in m:
        assert m["homepage"] == website, "homepage is the address the Codex manifest gives"
    for key in ("homepage", "repository"):
        assert m.get(key, "https://").startswith("https://"), key


def check_description_and_prompts():
    m = load(".antigravity-plugin", "plugin.json")
    low, high = DESCRIPTION_CHARS
    n = len(m.get("description", ""))
    assert low <= n <= high, f"description is {n} characters; Google recommends {low} to {high}"
    prompts = m.get("suggestedPrompts", [])
    assert len(prompts) <= MAX_PROMPTS and "suggested_prompts" not in m, prompts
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


def check_logo():
    """No picture is in the repository, so the manifest names none. When one is added, it must be there."""
    m = load(".antigravity-plugin", "plugin.json")
    if "logo" in m:
        assert LOGO.search(m["logo"]) and not m["logo"].startswith("/"), m["logo"]
        assert os.path.isfile(os.path.join(REPO, m["logo"])), f"logo file is missing: {m['logo']}"


def main():
    checks = [check_only_allowed_keys, check_name_and_version, check_same_plugin_as_the_other_manifests,
              check_description_and_prompts, check_logo]
    for check in checks:
        check()
        print(f"  ok: {check.__name__[6:]}")
    print(f"PASS tests/test_antigravity_plugin.py ({len(checks)} checks)")


if __name__ == "__main__":
    sys.exit(main())
