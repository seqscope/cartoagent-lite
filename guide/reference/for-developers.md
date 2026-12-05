# For developers

This page is for people who change cartoagent-lite or this guide. To use cartoagent-lite you need none of it.

## The layout of the repository

| Path | What it holds |
|---|---|
| `skills/` | The skills, one folder each. `SKILL.md` is the procedure the agent reads; longer pages are in `reference/`, and the commands of most skills are in `reference/lite.md`. |
| `cartoagent_lite/` | The Python scripts that the skills run. |
| `js/` | The modules that the browser skills use inside CartoScope. |
| `scripts/` | Drivers for longer jobs, such as the templates for a compute cluster, and `link-skills.sh`. |
| `runbooks/` | Written procedures for longer work, such as preparing a Dataset or naming factors in stages. |
| `docs/` | The technical notes of the repository: design rules, file formats, studies. They are not part of this guide. |
| `data/` | Small files the scripts read: default settings, an example Bookmark settings file, records of examples. |
| `tests/` | The tests, each a script that runs by itself. |
| `guide/` | The pages of this guide, with `mkdocs.yml` at the root of the repository. |
| `AGENTS.md` | The ground rules every agent reads at the start. |
| `.claude-plugin/`, `.codex-plugin/`, `.agents/`, `.antigravity-plugin/` | The files through which Claude Code, Codex and Google Antigravity find the skills. |

The [README](https://github.com/seqscope/cartoagent-lite/blob/main/README.md) has the full table (section
*Layout*) and describes every script with its options. `python3 cartoagent_lite/<script>.py --help` lists the
options of one script.

## The scripts

The scripts need Python 3.11 or later. Most of them need numpy, scipy, pandas and matplotlib:

```bash
python3 -m pip install numpy scipy pandas matplotlib
```

[punkst](glossary.md#punkst) is the only program outside Python that a script may need. The scripts find it or
download it; the README says how (section *punkst*).

## The tests

Every test is a script of its own. It needs no network and no punkst, and it exits with 0 when it passes:

```bash
python3 tests/test_agent_files.py
python3 tests/test_guide.py
```

The tests need Python 3.11 with numpy, scipy, pandas, matplotlib and pyyaml.

`tests/test_guide.py` checks this guide without mkdocs: every entry of the navigation is a file and every page
is in the navigation, every link and picture between the pages leads somewhere, no picture is larger than
350 kB, every skill has a row in [the skills table](../skills/index.md) and a page that can be made, and no
page holds a private path.

## Skills

A skill's front matter holds `name` (the name of its folder) and `description`. After you add, rename or
remove a skill:

1. run `scripts/link-skills.sh`, which makes the links in `.agents/skills/`;
2. add or change its row in `guide/skills/index.md`.

The page of each skill in this guide is made when the site is built, from `skills/<name>/SKILL.md`, by
`guide/hooks/skill_pages.py`. It is not a file of the repository, so there is nothing to edit: change
`SKILL.md`. The top of the page comes from the skill's row in `guide/skills/index.md`: what the skill does, where
it runs (the heading of the table that holds the row), and the request in the box "Ask for it like this" (the
quoted sentence of the last cell, with the links of that cell). The text of `SKILL.md` follows, folded. A title
in plain words can be set in `PLAIN_TITLES` of the hook.

## How to build this guide

The guide is made with [MkDocs](https://www.mkdocs.org/) and the Material theme. The settings are in
`mkdocs.yml`, the pages in `guide/`, and the built site goes to `site/`, which git ignores.

```bash
python3 -m pip install -r guide/requirements.txt
mkdocs serve
```

`mkdocs serve` shows the guide at `http://127.0.0.1:8000` and builds it again when a page changes. Before you
hand a change over, build it once with every warning treated as an error:

```bash
mkdocs build --strict
python3 tests/test_guide.py
```

Not yet written: how the guide is put on the web. The owner of the repository does it; an agent never does
without being asked, because it publishes the site.

## How the pages are written

- One `#` heading per page, the title. Sections are `##`, and `###` below them. No deeper level.
- Plain words and short sentences. Say "you". Explain a term where it first appears, or link it to
  [Words](glossary.md).
- A request the reader can paste is a code block that begins with `` ```text title="Type this" `` and holds
  only the request. Notes come after the block. A request that can open a session starts with "Use
  cartoagent-lite"; one that only works after another is titled `Type this as a follow-up`. Under the first
  request of an example, say "Run as written: yes" or "no".
- An example names its Dataset by the full address, from `s3://` to `catalog.yaml`.
- A picture is a real result of cartoagent-lite, kept in `guide/assets/<page name>/` as a JPG of at most 1600
  pixels in width and 350 kB. No caption is drawn into the picture. It is written with alt text and a caption
  under it:

    ```markdown
    <figure markdown="span">
      ![What the picture shows, for a reader who cannot see it](../assets/<page name>/<file>.jpg)
      <figcaption>The caption: what was drawn, from which data, and what not to read into it.</figcaption>
    </figure>
    ```

- A name given to a factor, a cluster or a region is a draft: say so where it is shown.
- A link to another page of the guide is a relative link to its `.md` file. A link to a file of the repository
  goes to `https://github.com/seqscope/cartoagent-lite/blob/main/<path>`.
