#!/usr/bin/env python3
"""The ZIP for "Upload plugin" (scripts/make_plugin_zip.py): one top folder, a manifest with a version and the
fields the upload asks for, every skill, no links, no tests, and nothing written into the repository."""
import json
import os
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


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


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


def check_refusals():
    with tempfile.TemporaryDirectory() as tmp:
        assert run(os.path.join(tmp, "a.zip"), "--version", "1.2").returncode != 0, "not a version of three parts"
    inside = os.path.join(REPO, "plugin-zip-test.zip")
    assert run(inside).returncode != 0 and not os.path.exists(inside), "a ZIP inside the repository"


def check_the_repository_states_no_version():
    with open(os.path.join(REPO, ".codex-plugin", "plugin.json"), encoding="utf-8") as fh:
        assert "version" not in json.load(fh)


if __name__ == "__main__":
    checks = [check_the_zip, check_refusals, check_the_repository_states_no_version]
    for check in checks:
        check()
    print(f"PASS tests/test_plugin_zip.py ({len(checks)} checks)")
