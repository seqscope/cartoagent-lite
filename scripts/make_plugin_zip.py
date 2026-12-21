#!/usr/bin/env python3
"""Make the ZIP of cartoagent-lite for "Upload plugin" in ChatGPT or Claude. Commit first, then run it.

    python3 scripts/make_plugin_zip.py ..            # writes ../cartoagent-lite-0.2.1-g1a2b3c4.zip
    python3 scripts/make_plugin_zip.py OUT.zip       # the same ZIP under a name of your own

The version in the ZIP names the commit it was made from: the version of pyproject.toml, a plus sign, "g" and
the first seven characters of the commit, like 0.2.1+g1a2b3c4. So two ZIPs of different commits never carry
the same version, also when nobody raised the number in pyproject.toml. The script refuses to run while files
that git tracks have changes that are not committed, because the commit would then not say what is in the ZIP;
--allow-uncommitted makes the ZIP anyway and ends the version with ".dirty". The version stands in three
places: the name of the ZIP (with "-" for "+"), the manifest of Codex inside it, and the file VERSION inside it,
which also gives the whole commit and its date. --version sets another version by hand.

Why not the ZIP that GitHub or "git archive" makes: the upload refuses it. It needs a version in the manifest
of Codex (.codex-plugin/plugin.json), which the repository leaves out on purpose so that an install from the
repository follows the repository, and it takes no links (.agents/skills/ holds one link per skill).

What goes in: the files and folders named in TAKE below, under one top folder "cartoagent-lite/". Tests, the
links of .agents/ and the files of GitHub stay out: an uploaded plugin does not need them. Nothing in the
repository is changed. Python's standard library and git only.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = "cartoagent-lite/"
MANIFEST = ".codex-plugin/plugin.json"
VERSION_FILE = "VERSION"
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


def git(*args):
    """The output of one git command in the repository, or None when git or the repository is missing."""
    try:
        done = subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip("\n") if done.returncode == 0 else None


def commit_version(allow_uncommitted=False):
    """(version, commit, date of the commit): the version of pyproject.toml with the commit, like 0.2.1+g1a2b3c4."""
    base = pyproject_version()
    if not base:
        sys.exit("pyproject.toml gives no version.")
    commit = git("rev-parse", "HEAD")
    if not commit:
        sys.exit("This folder is not a git clone, so the commit is not known. Run the script in a clone of the "
                 "repository, or give the version yourself with --version.")
    changed = git("status", "--porcelain", "--untracked-files=no")
    if changed and not allow_uncommitted:
        lines = changed.splitlines()
        shown = "\n".join("  " + line for line in lines[:10]) + ("\n  ..." if len(lines) > 10 else "")
        sys.exit(f"{len(lines)} file(s) have changes that are not committed:\n{shown}\n"
                 "Commit them first, so that the commit in the version says what is in the ZIP. "
                 "For a trial ZIP of the files as they are, add --allow-uncommitted.")
    version = f"{base}+g{commit[:7]}" + (".dirty" if changed else "")
    return version, commit, git("show", "-s", "--format=%cI", "HEAD") or ""


def version_text(version, commit, date):
    lines = [f"cartoagent-lite {version}"]
    if commit:
        lines += [f"commit: {commit}", f"commit date: {date}"]
        if version.endswith(".dirty"):
            lines.append("made with changes that were not committed: the commit does not say all that is in this ZIP")
        lines.append("")
        lines.append("Is this the latest? Compare the commit with the newest one at")
        lines.append("https://github.com/seqscope/cartoagent-lite/commits/main and with the releases at")
        lines.append("https://github.com/seqscope/cartoagent-lite/releases")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Make the ZIP of cartoagent-lite for 'Upload plugin' in ChatGPT or "
                                             "Claude. Commit first: the version in the ZIP names the commit.")
    ap.add_argument("out", help="the ZIP to write, or a folder to write cartoagent-lite-<version>.zip into; "
                                "outside the repository")
    ap.add_argument("--version", help="set the version by hand, like 0.2.1 (default: the version of "
                                      "pyproject.toml with the commit, like 0.2.1+g1a2b3c4)")
    ap.add_argument("--allow-uncommitted", action="store_true",
                    help="make the ZIP also when files have changes that are not committed; the version then "
                         "ends with .dirty")
    args = ap.parse_args(argv)
    commit = date = ""
    if args.version:
        version = args.version
    else:
        version, commit, date = commit_version(args.allow_uncommitted)
    if not version or not SEMVER.match(version):
        sys.exit(f"The version must have the form 1.2.3; got {version!r}.")
    out = os.path.abspath(args.out)
    if os.path.isdir(out) or args.out.endswith(("/", os.sep)):
        out = os.path.join(out, f"cartoagent-lite-{version.replace('+', '-')}.zip")
    if out == REPO or out.startswith(REPO + os.sep):
        sys.exit("Write the ZIP outside the repository, for example into the folder above it: "
                 "python3 scripts/make_plugin_zip.py ..")
    with open(os.path.join(REPO, MANIFEST), encoding="utf-8") as fh:
        manifest = json.load(fh)
    manifest["version"] = version
    names = files()
    if MANIFEST not in names:
        sys.exit(f"{MANIFEST} is missing.")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(TOP + VERSION_FILE, version_text(version, commit, date))
        for name in names:
            if name == MANIFEST:
                z.writestr(TOP + name, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
            else:
                z.write(os.path.join(REPO, name), TOP + name)
    print(f"{out}: {len(names) + 1} files, {os.path.getsize(out) / 1e6:.1f} MB, version {version}")


if __name__ == "__main__":
    main()
