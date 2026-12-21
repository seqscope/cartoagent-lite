#!/usr/bin/env python3
"""The ZIP for "Upload plugin" (scripts/make_plugin_zip.py): one top folder, a manifest with a version and the
fields the upload asks for, every skill, no links, no tests, and nothing written into the repository. Without
--version the version names the commit, and files with changes that are not committed are refused."""
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "scripts", "make_plugin_zip.py")
CATEGORIES = ("Productivity", "Creativity", "Developer Tools", "Business & Operations", "Data & Analytics",
              "Communication", "Education & Research", "Security", "Finance", "Healthcare", "Travel",
              "Entertainment", "Other")


def run(*args, script=SCRIPT):
    return subprocess.run([sys.executable, script, *args], capture_output=True, text=True)


def pyproject_version(repo=REPO):
    with open(os.path.join(repo, "pyproject.toml"), encoding="utf-8") as fh:
        return re.search(r'(?m)^version\s*=\s*"([^"]+)"', fh.read()).group(1)


def check_the_zip():
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "plugin.zip")
        done = run(out, "--version", "1.2.3")
        assert done.returncode == 0, done.stderr
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            assert all(n.startswith("cartoagent-lite/") for n in names)
            assert not any(stat.S_ISLNK(i.external_attr >> 16) for i in z.infolist()), "a link in the ZIP"
            inner = [n[len("cartoagent-lite/"):] for n in names]
            assert not [n for n in inner if n.startswith(("tests/", ".agents/", ".github/"))]
            manifest = json.loads(z.read("cartoagent-lite/.codex-plugin/plugin.json"))
            assert manifest["version"] == "1.2.3" and manifest["author"]["name"] and manifest["description"]
            face = manifest["interface"]
            for key in ("displayName", "shortDescription", "longDescription", "developerName"):
                assert isinstance(face.get(key), str) and face[key].strip(), f"interface.{key}"
            assert face["category"] in CATEGORIES, face["category"]
            assert isinstance(face["capabilities"], list)
            for key in ("logo", "composerIcon"):
                assert "cartoagent-lite/" + face[key][2:] in names, f"interface.{key} names a file not in the ZIP"
            for skill in sorted(os.listdir(os.path.join(REPO, "skills"))):
                if os.path.isfile(os.path.join(REPO, "skills", skill, "SKILL.md")):
                    assert f"skills/{skill}/SKILL.md" in inner, skill
            assert "AGENTS.md" in inner and any(n.startswith("cartoagent_lite/") for n in inner)
            assert z.read("cartoagent-lite/VERSION").decode().splitlines()[0] == "cartoagent-lite 1.2.3"


def check_refusals():
    with tempfile.TemporaryDirectory() as tmp:
        assert run(os.path.join(tmp, "a.zip"), "--version", "1.2").returncode != 0, "not a version of three parts"
    inside = os.path.join(REPO, "plugin-zip-test.zip")
    assert run(inside, "--version", "1.2.3").returncode != 0 and not os.path.exists(inside), "a ZIP inside the repository"
    assert run(REPO, "--version", "1.2.3").returncode != 0, "a folder inside the repository"


def check_the_version_names_the_commit():
    """In a small clone of its own: the commit is in the version, the name of the ZIP and the file VERSION; a
    changed file is refused, and with --allow-uncommitted the version ends with .dirty."""
    if not shutil.which("git"):
        print("  SKIP check_the_version_names_the_commit: git is not installed")
        return
    with tempfile.TemporaryDirectory() as tmp:
        clone, out = os.path.join(tmp, "clone"), os.path.join(tmp, "out")
        os.makedirs(os.path.join(clone, "scripts"))
        os.makedirs(os.path.join(clone, ".codex-plugin"))
        os.makedirs(out)
        for name in ("pyproject.toml", "AGENTS.md", ".codex-plugin/plugin.json", "scripts/make_plugin_zip.py"):
            shutil.copy(os.path.join(REPO, name), os.path.join(clone, name))
        script = os.path.join(clone, "scripts", "make_plugin_zip.py")

        def git(*args):
            done = subprocess.run(["git", "-C", clone, "-c", "user.name=test", "-c", "user.email=test@example.org",
                                   "-c", "commit.gpgsign=false", *args], capture_output=True, text=True)
            assert done.returncode == 0, done.stderr
            return done.stdout.strip()

        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "first")
        commit = git("rev-parse", "HEAD")
        version = f"{pyproject_version(clone)}+g{commit[:7]}"
        done = run(out, script=script)
        assert done.returncode == 0, done.stderr
        path = os.path.join(out, f"cartoagent-lite-{version.replace('+', '-')}.zip")
        assert os.path.isfile(path), os.listdir(out)
        with zipfile.ZipFile(path) as z:
            assert json.loads(z.read("cartoagent-lite/.codex-plugin/plugin.json"))["version"] == version
            text = z.read("cartoagent-lite/VERSION").decode()
            assert text.splitlines()[0] == f"cartoagent-lite {version}" and f"commit: {commit}" in text
        assert git("status", "--porcelain") == "", "the script wrote into the clone"

        with open(os.path.join(clone, "AGENTS.md"), "a", encoding="utf-8") as fh:
            fh.write("\nchanged\n")
        refused = run(out, script=script)
        assert refused.returncode != 0 and "not committed" in refused.stderr and "AGENTS.md" in refused.stderr
        trial = os.path.join(out, "trial.zip")
        assert run(trial, "--allow-uncommitted", script=script).returncode == 0
        with zipfile.ZipFile(trial) as z:
            assert json.loads(z.read("cartoagent-lite/.codex-plugin/plugin.json"))["version"] == version + ".dirty"

        shutil.rmtree(os.path.join(clone, ".git"))
        no_clone = run(out, script=script)
        assert no_clone.returncode != 0 and "--version" in no_clone.stderr, "no git clone and no --version"


def check_the_versions_agree():
    """The version is written in two files of the repository; a release needs them equal."""
    with open(os.path.join(REPO, ".antigravity-plugin", "plugin.json"), encoding="utf-8") as fh:
        other = json.load(fh)["version"]
    assert other == pyproject_version(), f".antigravity-plugin/plugin.json {other} != pyproject.toml {pyproject_version()}"


def check_the_repository_states_no_version():
    with open(os.path.join(REPO, ".codex-plugin", "plugin.json"), encoding="utf-8") as fh:
        assert "version" not in json.load(fh)


if __name__ == "__main__":
    checks = [check_the_zip, check_refusals, check_the_version_names_the_commit, check_the_versions_agree,
              check_the_repository_states_no_version]
    for check in checks:
        check()
    print(f"PASS tests/test_plugin_zip.py ({len(checks)} checks)")
