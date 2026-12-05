# Google Antigravity and other coding agents

cartoagent-lite is not tied to one product. Its rules are in one file, `AGENTS.md`, and each
[skill](../reference/glossary.md#skill) is a plain text file, `skills/<name>/SKILL.md`, with the Python scripts it
runs. A coding agent that can read files, run commands and reach the internet can use it. This page covers Google
Antigravity first, then any other coding agent.

## What you need

- the coding agent;
- **git**, to get a copy of the repository;
- **Python 3.11 or newer**, with the packages numpy, scipy, pandas and matplotlib. To see which Python you
  have, type `python3 --version` in a terminal: it must say 3.11 or more. If it says less, see
  [The system Python is too old](../help/troubleshooting.md#the-system-python-is-too-old);
- **network access** from the computer that runs the analysis to `cartostore.s3.amazonaws.com` (the data), and to
  `github.com` and `release-assets.githubusercontent.com` (the copy of the repository and the download of
  [punkst](../reference/glossary.md#punkst)).

## Google Antigravity

!!! warning "Not tried yet"
    What follows is what Google's documentation says, as the README records it (read on 2026-12-04). Nothing here
    was run in Antigravity yet.

### Way 1: open the repository as a workspace

This works in the Antigravity App, the Antigravity CLI (`agy`) and the IDE. Until the checks at the end of this
section are made, use this way.

```bash
git clone https://github.com/seqscope/cartoagent-lite.git
cd cartoagent-lite
python3 -m pip install numpy scipy pandas matplotlib
agy
```

Antigravity reads `AGENTS.md` in the workspace folder and the skills in `.agents/skills/`. In the CLI, `/skills`
lists the skills it loaded; there are 23.

### Way 2: install as a plugin

```bash
agy plugin install https://github.com/seqscope/cartoagent-lite
```

An installed plugin does not read the `AGENTS.md` of the repository: Google loads the rules of a plugin only from
a folder `rules/`, which this repository does not have. So the ground rules (your request comes first, public data
only, results stay local) reach the agent in way 1, not in way 2. The plugin is not in Google's Antigravity
Marketplace.

### Way 3: Remote Agents

A remote agent runs on a computer that Google manages, not on yours.

1. Make a fork of `seqscope/cartoagent-lite` on GitHub.
2. Make a remote project (**New Remote Project**).
3. Click **Add Resource**, choose GitHub, authorize your GitHub account and select your fork.

A conversation of the project then copies the repository into its workspace. Remote Agents is for Google AI Pro
and Google AI Ultra subscribers who sign in with a personal Google Account, and it is rolling out gradually.

Google's pages do not say whether a remote conversation loads the skills of an attached repository, nor which
Python and which network access the remote computer has. The skills that work in CartoScope in your browser are
not for a remote computer.

If you cannot attach the repository, the README describes uploading it as a ZIP and asking the agent to unpack it
and read `AGENTS.md` first. That was not tried either.

### Not yet tried

These checks are open. If you run one, please report what you saw in an issue of
[seqscope/cartoagent-lite](https://github.com/seqscope/cartoagent-lite/issues):

1. Does a remote project list the 23 skills of an attached repository? Ask it "Which skills do you have?".
2. Does `/skills` in `agy`, started in a copy of the repository, show the 23 skills?
3. What does the remote computer have? Ask it for `python3 --version`, to install the four packages, and to read
   `https://cartostore.s3.amazonaws.com/metadb/datasets.parquet`.
4. Does a plugin install copy the scripts beside the skills?
5. Does an installed plugin leave out the rules of `AGENTS.md`?

The README section
[Use with Google Antigravity](https://github.com/seqscope/cartoagent-lite/blob/main/README.md#use-with-google-antigravity)
gives the exact commands of each check and the links to Google's pages.

### The Gemini app

The Gemini app cannot run these skills. It takes one skill per ZIP, and it does not support scripts that need the
internet. Every analysis skill here reads its Dataset from CartoStore over the internet.

## Any other coding agent

Make a copy of the repository and install the packages:

```bash
git clone https://github.com/seqscope/cartoagent-lite.git
cd cartoagent-lite
python3 -m pip install numpy scipy pandas matplotlib
```

Start your agent in that folder. Codex and Antigravity read `AGENTS.md` by themselves and look for skills in
`.agents/skills/`, where every skill of the repository is linked. If your agent does not, ask it to read the files
first:

```text title="Type this"
Read AGENTS.md in this folder and follow it. Then read skills/find-datasets/SKILL.md. Open the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, tell me which models it has, and whether the genes PTPRC and NPHS2 are on the panel.
```

This is also the check that the setup works. The skill [find-datasets](../skills/find-datasets.md) reads the
Dataset's [Catalog](../reference/glossary.md#catalog) and its table of gene counts with Python alone; it draws
nothing and needs no punkst. When we ran the script behind this request, it listed five
[models](../reference/glossary.md#model) (`t12-f10`, `t12-f24`, `t12-f48`, `scres1` and `xeniumranger`). It said
that PTPRC is on the panel, with 21,743 molecules, and that NPHS2 is not.

For a later request, name the skill the agent should read: the [skills page](../skills/index.md) says which skill
does what. Write the results into the folder `local/` of the copy (git ignores it), or ask for another folder of
your own.

## How the results reach you

At the end of an analysis of several steps the agent hands over [two files](../ask/results.md): a
[summary page](../reference/glossary.md#summary-page) and a [ZIP of all results](../reference/glossary.md#results-zip).

- **On your own computer**, the files are on your disk. The agent gives their full paths.
- **In a cloud session or a chat sandbox**, the agent should use the product's own private way to give you a file
  (a download link or an attached file) and give only a link the tool returned. If there is none, it says so and
  gives the paths. A branch, a pull request or a hosted page needs your yes first.

Not yet written: how a remote agent of Antigravity gives you a file.

If the agent cannot reach CartoStore, or a skill seems not to be loaded, see
[When something goes wrong](../help/troubleshooting.md).
