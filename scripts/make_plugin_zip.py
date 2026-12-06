#!/usr/bin/env python3
"""Make the ZIP of cartoagent-lite for "Upload plugin" in ChatGPT.

    python3 scripts/make_plugin_zip.py OUT.zip [--version 0.1.1]

Why not the ZIP that GitHub or "git archive" makes: the upload refuses it. It needs a version in the manifest
of Codex (.codex-plugin/plugin.json), which the repository leaves out on purpose so that an install from the
repository follows the repository, and it takes no links (.agents/skills/ holds one link per skill).

What goes in: the files and folders named in TAKE below, under one top folder "cartoagent-lite/". Tests, the
links of .agents/ and the files of GitHub stay out: an uploaded plugin does not need them. The manifest of Codex inside the ZIP gets the version: the one given, else the
version of pyproject.toml. Nothing in the repository is changed. Python's standard library only.
"""
import argparse
import json
import os
import re
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = "cartoagent-lite/"
MANIFEST = ".codex-plugin/plugin.json"
TAKE = ("AGENTS.md", "README.md", "LICENSE", "pyproject.toml", ".codex-plugin", ".claude-plugin", ".antigravity-plugin",
        "assets", "cartoagent_lite", "data", "docs", "js", "runbooks", "scripts", "skills")
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")


def files():
    """The files of the folders and files named in TAKE, as paths from the repository root; no links, no caches."""
    out = []
    for entry in TAKE:
        path = os.path.join(REPO, entry)
        if os.path.isfile(path):
            out.append(entry)
        for root, dirs, names in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not os.path.islink(os.path.join(root, d)))
            out += [os.path.relpath(os.path.join(root, n), REPO).replace(os.sep, "/") for n in sorted(names)
                    if n != ".DS_Store" and not n.endswith(".pyc") and not os.path.islink(os.path.join(root, n))]
    return sorted(out)


def pyproject_version():
    with open(os.path.join(REPO, "pyproject.toml"), encoding="utf-8") as fh:
        found = re.search(r'(?m)^version\s*=\s*"([^"]+)"', fh.read())
    return found.group(1) if found else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Make the ZIP of cartoagent-lite for 'Upload plugin' in ChatGPT.")
    ap.add_argument("out", help="the ZIP to write, outside the repository")
    ap.add_argument("--version", help="version for the manifest in the ZIP, like 0.1.1 (default: pyproject.toml)")
    args = ap.parse_args(argv)
    version = args.version or pyproject_version()
    if not version or not SEMVER.match(version):
        sys.exit(f"The version must have the form 1.2.3; got {version!r}.")
    out = os.path.abspath(args.out)
    if out.startswith(REPO + os.sep):
        sys.exit("Write the ZIP outside the repository, for example ../cartoagent-lite.zip.")
    with open(os.path.join(REPO, MANIFEST), encoding="utf-8") as fh:
        manifest = json.load(fh)
    manifest["version"] = version
    names = files()
    if MANIFEST not in names:
        sys.exit(f"{MANIFEST} is missing.")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            if name == MANIFEST:
                z.writestr(TOP + name, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
            else:
                z.write(os.path.join(REPO, name), TOP + name)
    print(f"{out}: {len(names)} files, {os.path.getsize(out) / 1e6:.1f} MB, version {version}")


if __name__ == "__main__":
    main()
