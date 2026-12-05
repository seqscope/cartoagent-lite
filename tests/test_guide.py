#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-04 (the guide, a MkDocs site in guide/). Transform: author.
#   See PROVENANCE.tsv.
"""The guide (mkdocs.yml and guide/): what can be checked without mkdocs and without the network.

- mkdocs.yml reads guide/, writes site/ (git-ignored), and keeps the hook and requirements.txt out of the pages;
- every entry of the navigation is a file, and every page of guide/ is in the navigation;
- every relative link and picture of a page leads to a page, a place on a page, or a file of guide/;
- every picture is a JPG under guide/assets/, at most 350 kB and 1600 px wide, with alt text, and is used;
- every skill folder has a row in guide/skills/index.md with one whole request in quotes, and no row names a
  skill that is not there;
- the hook makes a page for every skill: its title, what it does and where it runs from that row, the box with
  the row's request, the skill's own text folded, and links that lead somewhere;
- no page says "This page is being written";
- no page holds a home folder, a scratch path, an e-mail address, the word "shipped", an internal ticket number,
  or a link to a repository outside the public ones listed below;
- a code block marked as a request to paste (```text title="Type this") holds the request and no comment line.

Every check runs; the failures are printed together. Reads the checkout only and writes nothing.

Run: python3 tests/test_guide.py   (needs pyyaml)
"""

import importlib.util
import os
import pathlib
import re
import sys
import unicodedata

import yaml

sys.dont_write_bytecode = True       # importing the hook must not leave a __pycache__ in guide/hooks/

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS_DIR)
GUIDE = os.path.join(REPO, "guide")
SKILLS = os.path.join(REPO, "skills")
HOOK = os.path.join(GUIDE, "hooks", "skill_pages.py")
NOT_PAGES = ("hooks/",)              # under guide/, never a page (mkdocs.yml: exclude_docs)
MAX_PICTURE_BYTES = 350_000
MAX_PICTURE_WIDTH = 1600
PLACEHOLDER = "This page is being written"
PROMPT_TITLE = 'title="Type this'    # the fence line of a request to paste: ```text title="Type this"
REPOSITORY = "https://github.com/seqscope/cartoagent-lite"
# the repositories a page may link to: all public (README.md names each of them)
PUBLIC_REPOSITORIES = {"seqscope/cartoagent-lite", "seqscope/cartostore", "seqscope/cartoscope-issue-only",
                       "seqscope/cartloader", "yichen-si/punkst"}
PRIVATE = [
    ("a home folder", re.compile(r"(?<![\w.-])/Users/[A-Za-z]|(?<![\w.-])/home/(?!antigravity\b)[A-Za-z]|[A-Za-z]:\\Users\\")),
    ("a scratch path", re.compile(r"/private/tmp|/private/var|/var/folders|(?<![\w.])/tmp/|scratchpad")),
    ("an e-mail address", re.compile(r"[\w.+-]+@[\w-]+\.[A-Za-z][\w.-]*")),
    ('the word "shipped"', re.compile(r"\bshipped\b", re.I)),
    ("an internal ticket number", re.compile(r"\b(?:issue|ticket|PR)\s+#\d+", re.I)),
]
_GITHUB = re.compile(r"github\.com[/:]([\w.-]+)/([\w.-]+)")
_FENCE = re.compile(r"^\s*(```+|~~~+)(.*)$")
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1)[^\n]|`(?!\1))*?\1(?!`)")
_MD_LINK = re.compile(r"(!?)\[((?:[^\]`]|`[^`]*`)*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_HTML_LINK = re.compile(r"<(img|a|source)\b[^>]*?\s(?:src|href|srcset)=\"([^\"]*)\"[^>]*>", re.I | re.S)
_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def rel(path):
    return os.path.relpath(path, REPO).replace(os.sep, "/")


def settings():
    return yaml.safe_load(read(os.path.join(REPO, "mkdocs.yml")))


def skill_names():
    return sorted(d for d in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md")))


def generated_pages():
    """The pages the hook makes at build time, as paths from guide/: they are not files."""
    return {f"skills/{name}.md" for name in skill_names()}


def pages():
    """Every page of guide/ that is a file, as a path from guide/."""
    out = []
    for folder, dirs, files in os.walk(GUIDE):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(files):
            uri = os.path.relpath(os.path.join(folder, f), GUIDE).replace(os.sep, "/")
            if f.endswith(".md") and not uri.startswith(NOT_PAGES):
                out.append(uri)
    return out


def nav_entries(nav=None):
    """The paths the navigation of mkdocs.yml names, in order."""
    nav = settings()["nav"] if nav is None else nav
    out = []
    for item in nav:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            for value in item.values():
                out += [value] if isinstance(value, str) else nav_entries(value)
    return out


def blocks(text):
    """(prose, fenced): `prose` is the text with every fenced block and code span blanked, line for line;
    `fenced` is a list of (line number of the fence, the words after the fence, the lines inside)."""
    prose, fenced, fence, current = [], [], None, None
    for number, line in enumerate(text.split("\n"), 1):
        m = _FENCE.match(line)
        if fence is None and m:
            fence, current = m.group(1), (number, m.group(2).strip(), [])
            prose.append("")
        elif fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fenced.append(current)
                fence, current = None, None
            else:
                current[2].append(line)
            prose.append("")
        else:
            prose.append(line)
    if current is not None:
        fenced.append(current)
    return _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), "\n".join(prose)), fenced


def links(text):
    """[(line number, target, is a picture, alt text or None)] of the links and pictures outside code."""
    prose, _ = blocks(text)
    out = []
    for m in _MD_LINK.finditer(prose):
        out.append((prose.count("\n", 0, m.start()) + 1, m.group(3), bool(m.group(1)), m.group(2)))
    for m in _HTML_LINK.finditer(prose):
        alt = re.search(r'\salt="([^"]*)"', m.group(0))
        out.append((prose.count("\n", 0, m.start()) + 1, m.group(2).split()[0] if m.group(2).split() else "",
                    m.group(1).lower() != "a", alt.group(1) if alt else ""))
    return out


def slug(heading):
    """The anchor Python-Markdown's toc gives a heading (its default slugify)."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).replace("`", "").replace("*", "")
    text = re.sub(r"\s*\{[^}]*\}\s*$", "", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[-\s]+", "-", re.sub(r"[^\w\s-]", "", text).strip().lower())


def anchors(text):
    prose, _ = blocks(text)
    raw = text.split("\n")
    seen, out = {}, set()
    for i, line in enumerate(prose.split("\n")):
        if _HEADING.match(line):
            s = slug(_HEADING.match(raw[i]).group(2))
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(s if n == 0 else f"{s}_{n}")
    out |= set(re.findall(r'\{[^}]*#([\w-]+)[^}]*\}', text)) | set(re.findall(r'\sid="([^"]+)"', text))
    return out


def jpeg_width(path):
    """The width of a JPEG in pixels, read from its frame header (no Pillow needed)."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return int.from_bytes(data[i + 7:i + 9], "big")
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
            i += 2 if marker != 0xFF else 1
            continue
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return None


def load_hook():
    spec = importlib.util.spec_from_file_location("guide_skill_pages", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- the checks (each returns a list of failures)

def check_settings():
    cfg, bad = settings(), []
    if cfg.get("docs_dir") != "guide" or cfg.get("site_dir") != "site":
        bad.append("mkdocs.yml: docs_dir must be guide and site_dir must be site")
    if cfg.get("repo_url") != REPOSITORY:
        bad.append(f"mkdocs.yml: repo_url must be {REPOSITORY}")
    excluded = (cfg.get("exclude_docs") or "").split()
    for needed in ("hooks/", "requirements.txt"):
        if needed not in excluded:
            bad.append(f"mkdocs.yml: exclude_docs must name {needed}")
    if rel(HOOK) not in (cfg.get("hooks") or []):
        bad.append(f"mkdocs.yml: hooks must name {rel(HOOK)}")
    ignored = [ln.strip() for ln in read(os.path.join(REPO, ".gitignore")).split("\n")]
    if "site/" not in ignored and "site" not in ignored and "/site/" not in ignored:
        bad.append(".gitignore must name site/ (the built guide)")
    if not os.path.isfile(os.path.join(GUIDE, "requirements.txt")):
        bad.append("guide/requirements.txt is missing")
    return bad


def check_navigation():
    entries, have, made, bad = nav_entries(), pages(), generated_pages(), []
    for uri in entries:
        if uri in made:
            bad.append(f"mkdocs.yml: nav names {uri}, which the hook makes at build time: leave it out")
        elif uri not in have:
            bad.append(f"mkdocs.yml: nav names {uri}, and guide/{uri} is not a file")
    for uri in sorted(set(entries)):
        if entries.count(uri) > 1:
            bad.append(f"mkdocs.yml: nav names {uri} {entries.count(uri)} times")
    bad += [f"guide/{uri} is not in the nav of mkdocs.yml" for uri in have if uri not in entries]
    bad += [f"guide/{uri} is a file, and the hook makes a page of the same name: remove the file"
            for uri in have if uri in made]
    return bad


def check_links():
    have, made, bad = set(pages()), generated_pages(), []
    anchors_of = {uri: anchors(read(os.path.join(GUIDE, uri))) for uri in have}
    for uri in sorted(have):
        for line, target, picture, alt in links(read(os.path.join(GUIDE, uri))):
            where = f"guide/{uri}:{line}"
            if _SCHEME.match(target):
                continue
            if target.startswith("/"):
                bad.append(f"{where}: {target} starts with /; write a relative link")
                continue
            path, _, anchor = target.partition("#")
            dest = os.path.normpath(os.path.join(os.path.dirname(uri), path)).replace(os.sep, "/") if path else uri
            if dest.startswith(".."):
                bad.append(f"{where}: {target} leaves guide/; link a file of the repository as "
                           f"{REPOSITORY}/blob/main/<path>")
            elif picture:
                if not os.path.isfile(os.path.join(GUIDE, dest)):
                    bad.append(f"{where}: the picture {target} is not a file")
                elif not dest.startswith("assets/"):
                    bad.append(f"{where}: the picture {target} is not under guide/assets/")
                if not (alt or "").strip():
                    bad.append(f"{where}: the picture {target} has no alt text")
            elif dest in made:
                continue                      # a skill page; mkdocs build --strict checks a place on it
            elif dest not in have:
                if os.path.isfile(os.path.join(GUIDE, dest)) and not dest.endswith(".md"):
                    continue                  # a file of guide/ that is not a page (a picture linked by name)
                bad.append(f"{where}: {target} leads to no page of the guide")
            elif anchor and anchor not in anchors_of[dest]:
                bad.append(f"{where}: {target}: guide/{dest} has no heading with the anchor #{anchor}")
    return bad


def check_pictures():
    used, bad = set(), []
    for uri in pages():
        for _, target, picture, _ in links(read(os.path.join(GUIDE, uri))):
            if not _SCHEME.match(target):
                used.add(os.path.normpath(os.path.join(os.path.dirname(uri), target.partition("#")[0]))
                         .replace(os.sep, "/"))
    for folder, dirs, files in os.walk(os.path.join(GUIDE, "assets")):
        for f in sorted(files):
            if f == ".DS_Store":
                continue
            path = os.path.join(folder, f)
            uri = os.path.relpath(path, GUIDE).replace(os.sep, "/")
            if not f.lower().endswith((".jpg", ".jpeg")):
                bad.append(f"guide/{uri}: a picture of the guide is a JPG")
                continue
            size = os.path.getsize(path)
            if size > MAX_PICTURE_BYTES:
                bad.append(f"guide/{uri}: {size:,} bytes, above {MAX_PICTURE_BYTES:,}")
            width = jpeg_width(path)
            if width is None:
                bad.append(f"guide/{uri}: not a JPEG file")
            elif width > MAX_PICTURE_WIDTH:
                bad.append(f"guide/{uri}: {width} px wide, above {MAX_PICTURE_WIDTH}")
            if uri.count("/") != 2:
                bad.append(f"guide/{uri}: a picture is kept in guide/assets/<page name>/")
            if uri not in used:
                bad.append(f"guide/{uri}: no page shows this picture")
    return bad


def check_skills_table():
    text = read(os.path.join(GUIDE, "skills", "index.md"))
    rows = re.findall(r"^\|\s*\[`([^`]+)`\]\(([^)]+)\)\s*\|", text, re.M)
    names, bad = skill_names(), []
    for name in names:
        n = sum(1 for row, _ in rows if row == name)
        if n != 1:
            bad.append(f"guide/skills/index.md: the skill {name} has {n} rows; it needs one "
                       f"(| [`{name}`]({name}.md) | ... |)")
    for row, target in rows:
        if row not in names:
            bad.append(f"guide/skills/index.md: the row {row} names no skill folder")
        elif target != f"{row}.md":
            bad.append(f"guide/skills/index.md: the row {row} links {target}, not {row}.md")
    hook = load_hook()
    for name, row in hook.table_rows(pathlib.Path(REPO)).items():
        ask = row["ask"]
        if len(ask.split()) < 6 or not ask.endswith((".", "?")):
            bad.append(f"guide/skills/index.md: the row {name} needs one whole request in quotes, a sentence that "
                       f"ends with a full stop or a question mark; it has {ask!r}")
        if not row["does"] or not row["where"]:
            bad.append(f"guide/skills/index.md: the row {name} needs the cell \"What it does\" and a table whose "
                       f"heading says where it runs (anywhere, browser or server)")
    if f"{len(names)} skills" not in text:
        bad.append(f"guide/skills/index.md: the page must say there are {len(names)} skills")
    return bad


def check_skill_pages():
    hook, names, have, bad = load_hook(), skill_names(), set(pages()), []
    for name in names:
        title, page = hook.skill_page(pathlib.Path(REPO), name, names)
        row = hook.table_rows(pathlib.Path(REPO)).get(name, {})
        where = f"the page made for skills/{name}/SKILL.md"
        if not title or not page.startswith(f"# {title}\n"):
            bad.append(f"{where}: it does not start with its title")
        if page.count("\n# ") and any(ln.startswith("# ") for ln in blocks(page)[0].split("\n")[1:]):
            bad.append(f"{where}: a second heading of the first level")
        if "Ask for it like this" not in page or not row.get("ask") or f'"{row["ask"]}"' not in page:
            bad.append(f"{where}: the box \"Ask for it like this\" must hold the request of the skill's row in "
                       f"guide/skills/index.md")
        if not row.get("does") or row["does"] not in page.split("<details")[0]:
            bad.append(f"{where}: it must begin with what the skill does, from its row in guide/skills/index.md")
        if page.count("<details") < 1 or hook.FOLD_TITLE not in page or page.count("</details>") < 1:
            bad.append(f"{where}: the skill's own text must be folded under \"{hook.FOLD_TITLE}\"")
        if "Use for \"" in page.split("<details")[0] or "Trigger phrases" in page.split("<details")[0]:
            bad.append(f"{where}: the list of trigger phrases must not be shown above the fold")
        if f"]({REPOSITORY}/tree/main/skills/{name})" not in page.rstrip().split("\n")[-1]:
            bad.append(f"{where}: the last line must link the skill's folder on GitHub")
        for line, target, _, _ in links(page):
            if target.startswith(REPOSITORY + "/"):
                m = re.match(r"/(blob|tree)/main/([^#?]+)", target[len(REPOSITORY):])
                if not m or not os.path.exists(os.path.join(REPO, m.group(2))):
                    bad.append(f"{where}, line {line}: {target} names no file of the repository")
            elif not _SCHEME.match(target) and not target.startswith("#"):
                dest = os.path.normpath(os.path.join("skills", target.partition("#")[0])).replace(os.sep, "/")
                if dest not in have and dest not in generated_pages():
                    bad.append(f"{where}, line {line}: {target} leads to no page of the guide")
    return bad


def check_no_placeholder():
    return [f"guide/{uri}: still says \"{PLACEHOLDER}\"" for uri in pages()
            if PLACEHOLDER.lower() in read(os.path.join(GUIDE, uri)).lower()]


def check_nothing_private():
    files = [os.path.join(REPO, "mkdocs.yml"), os.path.join(GUIDE, "requirements.txt"), HOOK]
    files += [os.path.join(GUIDE, uri) for uri in pages()]
    bad = []
    for path in files:
        for number, line in enumerate(read(path).split("\n"), 1):
            for what, pattern in PRIVATE:
                m = pattern.search(line)
                if m:
                    bad.append(f"{rel(path)}:{number}: {what} ({m.group(0)!r})")
            for m in _GITHUB.finditer(line):
                name = f"{m.group(1)}/{re.sub(r'[.]git$', '', m.group(2).rstrip('.'))}".lower()
                if name not in PUBLIC_REPOSITORIES:
                    bad.append(f"{rel(path)}:{number}: a link to {m.group(0)}, which is not one of the public "
                               f"repositories this test lists")
    return bad


def check_prompts():
    bad, found = [], 0
    for uri in pages():
        for number, words, lines in blocks(read(os.path.join(GUIDE, uri)))[1]:
            if PROMPT_TITLE not in words:
                continue
            found += 1
            where = f"guide/{uri}:{number}"
            if not words.startswith("text "):
                bad.append(f"{where}: a request to paste starts with ```text title=\"Type this\"")
            if not any(ln.strip() for ln in lines):
                bad.append(f"{where}: an empty request")
            for ln in lines:
                if ln.strip().startswith(("#", "//", "<!--", "--")):
                    bad.append(f"{where}: a comment line inside a request to paste ({ln.strip()[:60]!r}); "
                               f"put the note under the block")
    if not found:
        bad.append(f"no page has a request to paste (a code block that starts with ```text {PROMPT_TITLE}\")")
    return bad


def check_the_checks():
    """The helpers of this test on small texts: what they must find and what they must leave."""
    text = ("# T\n\n[a](b.md#x) `[c](d.md)` ![alt](assets/p/q.jpg)\n\n```text title=\"Type this\"\nDraw it.\n"
            "# not a heading\n```\n\n## Two words {#own}\n### Fibcd1 in 3000 x 2100 µm\n")
    found = [(t, p) for _, t, p, _ in links(text)]
    assert found == [("b.md#x", False), ("assets/p/q.jpg", True)], found
    assert blocks(text)[1] == [(5, 'text title="Type this"', ["Draw it.", "# not a heading"])], blocks(text)[1]
    assert anchors(text) == {"t", "own", "two-words", "fibcd1-in-3000-x-2100-m"}, anchors(text)
    assert nav_entries([{"A": "a.md"}, {"B": ["b/index.md", {"C": "b/c.md"}]}]) == ["a.md", "b/index.md", "b/c.md"]
    for line, what in (("see /Users/" + "someone/x", "a home folder"), ("in /private/" + "tmp/x", "a scratch path"),
                       ("the rule is ship" + "ped", 'the word "shipped"'), ("write to a.b@" + "c.org", "an e-mail address")):
        assert [w for w, p in PRIVATE if p.search(line)] == [what], (line, what)
    for line in ("claude plugin install cartoagent-lite@cartoagent-lite", "put under /home/antigravity/upload",
                 "copied to ~/.codex/plugins/cache/"):
        assert not [w for w, p in PRIVATE if p.search(line)], line
    return []


def main():
    checks = [check_the_checks, check_settings, check_navigation, check_links, check_pictures, check_skills_table,
              check_skill_pages, check_prompts, check_nothing_private, check_no_placeholder]
    failed = 0
    for check in checks:
        bad = check()
        if bad:
            failed += 1
            print(f"  FAIL: {check.__name__[6:]} ({len(bad)})")
            for line in bad:
                print(f"    {line}")
        else:
            print(f"  ok: {check.__name__[6:]}")
    if failed:
        print(f"FAIL tests/test_guide.py ({failed} of {len(checks)} checks)")
        return 1
    print(f"PASS tests/test_guide.py ({len(checks)} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
