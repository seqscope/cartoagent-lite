# Provenance: authored for cartoagent-lite 2026-12-04 (the guide). Transform: author; the idea of making skill
#   pages at build time follows cartoagent's docs/hooks/generated_pages.py. See PROVENANCE.tsv.
"""mkdocs hook: one page of the guide per skill, made at build time from skills/<name>/SKILL.md.

Nothing is written into the repository: the pages exist only in the build. A page is written for the person who
asks, not for the agent. It has

- a plain title: the first heading of SKILL.md, or the one in PLAIN_TITLES where that heading uses signs or
  abbreviations,
- what the skill does, in the words of its row in guide/skills/index.md ("What it does"),
- where it runs, from the heading of the table that holds the row,
- a box "Ask for it like this" with the whole request of the row ("Ask, for example") and the links of that cell
  (a worked example, where there is one),
- folded, the body of SKILL.md as the agent reads it, with its links rewritten so that they work on the site: a
  link or a code span that names another skill goes to that skill's page, one that names a file or folder of the
  repository goes to GitHub, and a link to a file that is not there becomes plain text,
- a last line with the address of the skill's folder on GitHub.

mkdocs.yml names `skills/index.md` as the single entry "Skills" of the navigation; on_config puts the skill pages
below it, so a new skill appears with no edit of mkdocs.yml.

The functions above the hooks need only the standard library and pyyaml, so tests/test_guide.py can call them
without mkdocs.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path

import yaml

GITHUB = "https://github.com/seqscope/cartoagent-lite"
INDEX = "skills/index.md"
HOW_TO_ASK = "../ask/how-to-ask.md"
TABLE = "guide/skills/index.md"
FOLD_TITLE = "The skill's text, as the agent reads it"
# a title in plain words, where the first heading of SKILL.md uses signs or abbreviations
PLAIN_TITLES = {
    "cartoscope-annotate-roi": "Read what a CartoScope region is made of",
    "cartoscope-burst-draw": "Draw many regions quickly in CartoScope",
    "cartoscope-roi-geojson": "Get regions out of CartoScope and put regions in",
    "cartoscope-xr-segmentation": "Turn Xenium Ranger cell outlines into CartoScope regions",
    "visium-hd": "Visium HD Datasets",
}
# the sentence on where a skill runs, by a word of the heading of its table in guide/skills/index.md
WHERE = (
    ("browser", "**Where it runs.** It needs [CartoScope](../reference/glossary.md#cartoscope) open in your own "
                "browser, on your own computer. It does not work in a cloud session. The agent never signs in for "
                "you, and before it uploads, renames or deletes anything it lists what will change and waits for "
                "your yes."),
    ("server", "**Where it runs.** Most of this skill is for a server that holds the data as local files. From a "
               "chat you can ask for the quick route only, which runs anywhere that can read "
               "[CartoStore](../reference/glossary.md#cartostore) over the internet."),
    ("anywhere", "**Where it runs.** Anywhere that can read [CartoStore](../reference/glossary.md#cartostore) over "
                 "the internet: your own computer, a server or a cloud session."),
)
_ROW = re.compile(r"^\|\s*\[`([^`]+)`\]\([^)]+\)\s*\|(.*)\|(.*)\|\s*$")
# never linked: folders that git ignores or that hold no file of the repository
NOT_LINKED = {"local", "work", "site", "results", ".venv", ".git"}
PATH_ENDINGS = (".md", ".py", ".yaml", ".yml", ".json", ".tsv", ".sh", ".js", ".sbatch", ".svg", ".toml")

_FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
_FENCE = re.compile(r"^\s*(```|~~~)")
_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
# a Markdown link or picture (its label may hold code spans), or a code span; scanned from the left, so a link
# is matched before the code spans inside its label
_LINK_OR_CODE = re.compile(r"(!?)\[((?:[^\]`]|`[^`]*`)*)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)|`([^`\n]+)`")
_COMMENT = re.compile(r"^<!--.*?-->[ \t]*\n?", re.S | re.M)       # an HTML comment that starts a line
_PATH = re.compile(r"^[A-Za-z0-9_.\-/]+$")
_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,2}[.)])\s+\S")
_CODE_SPAN = re.compile(r"(`+)(?:[^`\n]|\n(?![ \t]*\n)|`(?!\1))*?\1(?!`)")
_ANGLE = re.compile(r"<(?!!--)(/?)([^\s<>/]*)")
_AUTOLINK = re.compile(r"<(?:[A-Za-z][A-Za-z0-9+.-]*:[^\s<>]*|[^\s<>@]+@[^\s<>@]+)>")
_HTML_TAGS = set("a abbr b br code del details div em figcaption figure hr i img ins kbd li mark ol p picture pre "
                 "s small source span strong sub summary sup table tbody td th thead tr u ul".split())

_REPO: Path | None = None
_PAGES: dict[str, str] = {}      # uri of a page of the guide -> its Markdown
_SKILLS: list[str] = []          # the skill names, in order


def split_front(text: str) -> tuple[dict, str]:
    """The front matter of a SKILL.md as a dict, and the text below it."""
    m = _FRONT.match(text)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        meta = {}
    return (meta if isinstance(meta, dict) else {}), text[m.end():]


def skill_names(repo: Path) -> list[str]:
    return sorted(p.parent.name for p in (repo / "skills").glob("*/SKILL.md"))


def table_rows(repo: Path) -> dict[str, dict]:
    """The rows of guide/skills/index.md by skill name: `does` (the cell "What it does"), `ask` (the first quoted
    request of the cell "Ask, for example"), `more` (the links of that cell) and `where` (the sentence of WHERE
    for the heading of the table)."""
    out, where = {}, ""
    for line in (repo / TABLE).read_text(encoding="utf-8").split("\n"):
        if line.startswith("## "):
            where = next((text for word, text in WHERE if word in line.lower()), "")
            continue
        m = _ROW.match(line)
        if m:
            quoted = re.search(r'"([^"]+)"', m.group(3))
            out[m.group(1)] = {"does": m.group(2).strip(), "ask": quoted.group(1).strip() if quoted else "",
                               "more": re.findall(r"\[[^\]]+\]\([^)]+\)", m.group(3)), "where": where}
    return out


def _outside_fences(text: str, fn_line) -> str:
    out, fence = [], None
    for line in text.split("\n"):
        m = _FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1) == fence:
                fence = None
            out.append(line)
            continue
        out.append(line if fence else fn_line(line))
    return "\n".join(out)


def _github(repo: Path, repo_path: str, anchor: str = "") -> str:
    kind = "tree" if (repo / repo_path).is_dir() else "blob"
    return f"{GITHUB}/{kind}/main/{repo_path}{'#' + anchor if anchor else ''}"


def _place(repo: Path, skills: list[str], name: str, target: str,
           links_folder: bool = True) -> tuple[str, str] | None:
    """Where a path written in skills/<name>/SKILL.md leads: ("page", "<skill>.md") for another skill,
    ("github", address) for a file or folder of the repository, None when there is no such file. A path is read
    from the skill's own folder first, then from the root of the repository. With links_folder=False a folder is
    not a place (a code span such as `js/` stays as it is; only a written link to a folder is kept)."""
    path, _, anchor = target.partition("#")
    path = path.rstrip("/")
    if not path or path.startswith("/"):
        return None
    for base in (f"skills/{name}", ""):
        repo_path = posixpath.normpath(posixpath.join(base, path))
        if repo_path.startswith("..") or repo_path == "." or repo_path.split("/")[0] in NOT_LINKED:
            continue
        m = re.fullmatch(r"skills/([^/]+)(?:/SKILL\.md)?", repo_path)
        if m and m.group(1) in skills:
            if m.group(1) == name:
                return None
            return "page", f"{m.group(1)}.md"
        if (repo / repo_path).is_file() or (links_folder and (repo / repo_path).is_dir()):
            return "github", _github(repo, repo_path, anchor)
    return None


def rewrite_links(md: str, repo: Path, skills: list[str], name: str) -> str:
    """The body of skills/<name>/SKILL.md with links that work on the page skills/<name>.md of the guide."""

    def repl(m: re.Match) -> str:
        picture, label, target, code = m.group(1), m.group(2), m.group(3), m.group(4)
        if code is not None:                                   # a code span outside any link
            if code in skills and code != name:
                return f"[`{code}`]({code}.md)"
            if not _PATH.match(code) or not ("/" in code or code.endswith(PATH_ENDINGS)):
                return m.group(0)
            place = _place(repo, skills, name, code, links_folder=False)
            return f"[`{code}`]({place[1]})" if place else m.group(0)
        if target.startswith("#") or _SCHEME.match(target):
            return m.group(0)
        place = _place(repo, skills, name, target)
        if place is None:
            return f"{label} (`{target}`)" if label.strip("`") != target else f"`{target}`"
        address = place[1] + ("?raw=true" if picture and place[0] == "github" else "")
        return f"{picture}[{label}]({address})"

    return _outside_fences(md, lambda line: line if line.startswith("#") else _LINK_OR_CODE.sub(repl, line))


def blank_before_lists(md: str) -> str:
    """GitHub starts a list right under a paragraph; Python-Markdown wants an empty line first."""
    out, fence, prev, in_list = [], None, "", False
    for line in md.split("\n"):
        m = _FENCE.match(line)
        if m:
            fence = m.group(1) if fence is None else (None if m.group(1) == fence else fence)
            out.append(line)
            prev, in_list = line, False
            continue
        if fence is None:
            item = bool(_ITEM.match(line))
            if item and prev.strip() and not in_list and not prev.lstrip().startswith("|"):
                out.append("")
            if item:
                in_list = True
            elif line.strip() and not line[:1].isspace():
                in_list = False
        out.append(line)
        prev = line
    return "\n".join(out)


def escape_placeholders(md: str) -> str:
    """`<name>` outside code would be read as an HTML tag and vanish: write its `<` as `&lt;`."""

    def esc(text: str) -> str:
        def repl(m: re.Match) -> str:
            if m.group(2).lower() in _HTML_TAGS or _AUTOLINK.match(text, m.start()):
                return m.group(0)
            return "&lt;" + m.group(0)[1:]
        return _ANGLE.sub(repl, text)

    chunks, buf, fence = [], [], None
    for line in md.split("\n"):
        m = _FENCE.match(line)
        if m and (fence is None or m.group(1) == fence):
            if fence is None:
                chunks.append((False, "\n".join(buf)))
                buf, fence = [line], m.group(1)
            else:
                buf.append(line)
                chunks.append((True, "\n".join(buf)))
                buf, fence = [], None
            continue
        buf.append(line)
    chunks.append((fence is not None, "\n".join(buf)))
    out = []
    for is_code, text in chunks:
        if not is_code:
            pos, parts = 0, []
            for c in _CODE_SPAN.finditer(text):
                parts += [esc(text[pos:c.start()]), c.group(0)]
                pos = c.end()
            parts.append(esc(text[pos:]))
            text = "".join(parts)
        out.append(text)
    return "\n".join(out)


def _title_and_body(body: str, name: str) -> tuple[str, str]:
    """The first heading of the body (when it stands above every code block) and the body without it."""
    lines = body.split("\n")
    for i, line in enumerate(lines):
        if _FENCE.match(line):
            break
        if line.startswith("# "):
            return line[2:].strip(), "\n".join(lines[:i] + lines[i + 1:])
    return name, body


def _without_comments(body: str) -> str:
    """The body without the HTML comments above its first code block (notes for maintainers)."""
    lines = body.split("\n")
    first = next((i for i, line in enumerate(lines) if _FENCE.match(line)), len(lines))
    return "\n".join([_COMMENT.sub("", "\n".join(lines[:first]))] + lines[first:])


def skill_page(repo: Path, name: str, skills: list[str] | None = None,
               rows: dict[str, dict] | None = None) -> tuple[str, str]:
    """(title, Markdown) of the page of the guide for skills/<name>/SKILL.md."""
    skills = skill_names(repo) if skills is None else skills
    row = (table_rows(repo) if rows is None else rows).get(name, {})
    meta, body = split_front((repo / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))
    description = " ".join(str(meta.get("description") or "").split())
    own_title, body = _title_and_body(body, name)
    title = PLAIN_TITLES.get(name, own_title)
    lead = row.get("does") or re.split(r"\s+Use for\b|\s+Trigger phrases:", description)[0]
    lines = [f"# {title}", "", f"Skill `{name}`. {lead}" if lead else f"Skill `{name}`.", ""]
    if row.get("where"):
        lines += [row["where"], ""]
    if row.get("ask"):
        lines += ['!!! example "Ask for it like this"', "", f'    "{row["ask"]}"', ""]
        lines += ["    This shows the wording; it is not a tested prompt. In your own request, say \"Use "
                  "cartoagent-lite\" and name the Dataset by its full address: "
                  f"[How to write a request]({HOW_TO_ASK}).", ""]
        if row.get("more"):
            lines += ["    Worked through, with what came back: " + ", ".join(row["more"]) + ".", ""]
    lines += ["You do not need the rest of this page to use the skill. It is the skill's own text, written for the "
              "agent that does the work: it names scripts, options and files of the repository. It is folded; "
              "open it if you want to see what the agent is told.", ""]
    body = rewrite_links(_without_comments(body).strip("\n"), repo, skills, name)
    lines += [f'<details class="note" markdown="1"><summary>{FOLD_TITLE}</summary>', "", body, "", "</details>", "",
              "---", "", f"The skill's folder on GitHub: [`skills/{name}/`]({GITHUB}/tree/main/skills/{name})", ""]
    return title, escape_placeholders(blank_before_lists("\n".join(lines)))


# ---------------------------------------------------------------- the hooks

def _expand_nav(nav, entries):
    if not isinstance(nav, list):
        return nav
    out = []
    for item in nav:
        if isinstance(item, dict) and len(item) == 1:
            (title, value), = item.items()
            if value == INDEX:
                item = {title: [INDEX] + entries}
            elif isinstance(value, list):
                item = {title: _expand_nav(value, entries)}
        out.append(item)
    return out


def on_config(config):
    global _REPO
    _REPO = Path(config.config_file_path).resolve().parent
    _PAGES.clear()
    _SKILLS[:] = skill_names(_REPO)
    rows = table_rows(_REPO)
    for name in _SKILLS:
        # no table of contents beside the page: its entries would all be headings of the folded text
        _PAGES[f"skills/{name}.md"] = "---\nhide:\n  - toc\n---\n\n" + skill_page(_REPO, name, _SKILLS, rows)[1]
    config.nav = _expand_nav(config.nav, [{name: f"skills/{name}.md"} for name in _SKILLS])
    return config


def on_files(files, config):
    from mkdocs.structure.files import File

    for uri, content in _PAGES.items():
        if files.get_file_from_path(uri) is None:
            files.append(File.generated(config, uri, content=content))
    return files


def on_serve(server, config, builder):
    if _REPO is not None:
        server.watch(str(_REPO / "skills"))
        server.watch(str(_REPO / TABLE))
    return server
