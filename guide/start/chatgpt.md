# Set up in ChatGPT and Codex

The skills of cartoagent-lite work in OpenAI Codex: the Codex CLI in a terminal, the IDE extension of Codex,
and Codex cloud. This page says which way to set it up, how to check that it works, and how the results reach
you.

!!! warning "If you use the ChatGPT app, not Codex"
    Running cartoagent-lite in a chat of the ChatGPT app has not been shown to work. No way to give the skills
    to such a chat is known yet. Use Codex, as described below.

## Which way is for you

| Where you work | What to do |
|---|---|
| Codex in a terminal | [Way 1](#way-1-in-a-copy-of-the-repository-the-simplest). To work in folders of your own, way 2 or way 4, folded below it. |
| Codex cloud | [Way 3](#way-3-codex-cloud) |
| The IDE extension of Codex | Not yet written: its steps. Way 1 is the one to try: open the copy of the repository as the folder. |
| Codex on Windows | Way 4 (the plugin), folded below way 1: a copy made with git may not keep the links that ways 1 to 3 rely on. |
| The ChatGPT app | See the box above and [What is known about ChatGPT](#what-is-known-about-chatgpt). |

Use one way only. With two of them at once, Codex lists every skill twice.

## What is known about ChatGPT

What the repository's notes know about ChatGPT itself is short:

- The ChatGPT desktop app has a plugin browser. The
  [README](https://github.com/seqscope/cartoagent-lite/blob/main/README.md#use-with-codex) lists installing
  cartoagent-lite from it as not checked.
- A file made in a ChatGPT chat with a sandbox can be downloaded in the chat. This is from the notes on handing
  over results,
  [docs/presenting_results.md](https://github.com/seqscope/cartoagent-lite/blob/main/docs/presenting_results.md);
  it says how a file leaves such a chat, not that cartoagent-lite runs there.

Not yet written:

- how to give the skills of cartoagent-lite to a chat in the ChatGPT app (not Codex), if that can be done;
- whether a ChatGPT sandbox can reach `cartostore.s3.amazonaws.com`, and so read a Dataset at all;
- the steps in the plugin browser of the ChatGPT desktop app.

If you have done one of these, please share the session or a screenshot in an issue of
[seqscope/cartoagent-lite](https://github.com/seqscope/cartoagent-lite/issues).

## What you need

- **Codex**.
- **git**, to get a copy of the repository (for ways 1 to 3).
- **Python 3.11 or newer**, with the packages numpy, scipy, pandas and matplotlib. To see which Python you
  have, type `python3 --version` in a terminal: it must say 3.11 or more. If it says less, see
  [The system Python is too old](../help/troubleshooting.md#the-system-python-is-too-old). You can also ask
  Codex, once it runs:

    ```text title="Type this"
    Check that this computer has Python 3.11 or newer with the packages numpy, scipy, pandas and matplotlib. Tell me what is missing and how to install it, and wait for my yes before you install anything.
    ```

- **Network access** from the computer that runs the analysis to these hosts:

    | Host | What for |
    |---|---|
    | `cartostore.s3.amazonaws.com` | the data. Without it no Dataset can be read. |
    | `github.com` and `release-assets.githubusercontent.com` | the copy of the repository, and the download of [punkst](../reference/glossary.md#punkst), the one program outside Python that some scripts need |
    | `pypi.org` | the install of the Python packages, where Codex installs them for you (Codex cloud) |

## Way 1: in a copy of the repository (the simplest)

Type these four lines in a terminal. The first makes a copy of the repository, the third installs the Python
packages, and the last starts Codex in the copy:

```bash
git clone https://github.com/seqscope/cartoagent-lite.git
cd cartoagent-lite
python3 -m pip install numpy scipy pandas matplotlib
codex
```

Start Codex in that folder, or in any folder below it. Type `/skills` to see the 23 skills, or ask "Which
cartoagent-lite skills do you have?". Codex shows them as `cartoagent-lite:<skill>`.

Codex reads `AGENTS.md` of the copy (the ground rules, at the start of every session) and the skills in its
folder `.agents/skills/`.

The results then go into the folder `local/` of the copy, which git ignores. To keep results in a project folder
of your own, use way 2 or way 4:

??? note "Way 2: for every folder you work in"
    Codex also reads the skills in the folder `.agents/skills` of your home folder. Link the skills of a copy
    there:

    ```bash
    git clone https://github.com/seqscope/cartoagent-lite.git "$HOME/cartoagent-lite"
    mkdir -p "$HOME/.agents/skills"
    for d in "$HOME/cartoagent-lite"/skills/*/; do ln -sfn "${d%/}" "$HOME/.agents/skills/$(basename "$d")"; done
    ```

    Use links, not copies: a skill runs the scripts of the copy it belongs to, and a copied skill folder has no
    scripts. Then install the Python packages as in way 1.

    - To update all skills: `git -C "$HOME/cartoagent-lite" pull`
    - To remove them:

        ```bash
        for d in "$HOME/cartoagent-lite"/skills/*/; do rm "$HOME/.agents/skills/$(basename "$d")"; done
        ```

    `AGENTS.md` is not read this way; its rules are also written in the skills.

??? note "Way 4: as a plugin"
    The repository is its own Codex plugin marketplace:

    ```bash
    codex plugin marketplace add seqscope/cartoagent-lite
    codex plugin add cartoagent-lite@cartoagent-lite
    ```

    Then start a new session. In Codex, `/plugins` lists the plugin and can also install it. The skills run the
    scripts of the installed copy, from any folder. Install the Python packages as in way 1.

    - To take new versions later: `codex plugin marketplace upgrade cartoagent-lite`
    - To remove it:

        ```bash
        codex plugin remove cartoagent-lite@cartoagent-lite
        codex plugin marketplace remove cartoagent-lite
        ```

    Add the marketplace from GitHub, as above, not from a folder on your computer: a local folder is copied
    with its ignored files.

    In a workspace where an administrator manages plugins, the administrator imports the marketplace under
    Admin > Plugins, and may have switched off marketplaces that users add.

    On Windows a copy made with git may hold the links of `.agents/skills/` as small text files. Use the plugin
    there.

## Way 3: Codex cloud

In Codex cloud the session runs on a computer in the cloud. Choose a repository that holds these files for the
cloud environment: `seqscope/cartoagent-lite`, or your own fork of it. Codex checks it out, reads `AGENTS.md`, and
the skills stored in the repository are available in cloud tasks.

In the environment's settings:

- **Install script:** `python3 -m pip install numpy scipy pandas matplotlib`
- **Internet access:** either turn on **Enable all public internet access**, or leave it off and
    - allow the **Package managers** preset (it holds `pypi.org`, `github.com` and
      `release-assets.githubusercontent.com`), and
    - add `cartostore.s3.amazonaws.com` under **Additional allowed domains**.

In the older Codex Cloud settings the same is: agent internet access on, domain allowlist *Common dependencies*
plus `cartostore.s3.amazonaws.com` and `release-assets.githubusercontent.com`, methods `GET`, `HEAD` and
`OPTIONS`.

The punkst download has a build for Linux x86_64 (glibc 2.17 or newer). The skills that work in CartoScope in your
browser need your own signed-in browser and are not for the cloud.

## Check that it works

Start Codex as your way says and type:

```text title="Type this"
Open the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml with cartoagent-lite. Tell me which models it has, and whether the genes PTPRC and NPHS2 are on the panel.
```

This uses the skill [find-datasets](../skills/find-datasets.md). It reads the Dataset's
[Catalog](../reference/glossary.md#catalog) and its table of gene counts with Python alone, draws nothing and
needs no punkst: a quick test of the setup and of the network. In a cloud session it is also the check `AGENTS.md` asks the agent to make first,
together with `python3 --version` (3.11 or later) and whether the packages import.

When we ran the script behind this request, it listed five [models](../reference/glossary.md#model) (`t12-f10`,
`t12-f24`, `t12-f48`, `scres1` and `xeniumranger`). It said that PTPRC is on the panel, with 21,743 molecules,
and that NPHS2 is not.

If the agent says that a file "could not be read" and names a host, the network is blocked: see
[When something goes wrong](../help/troubleshooting.md#the-network-is-blocked).

Then go on to [your first request](first-request.md).

## How the results reach you

At the end of an analysis of several steps the agent hands over [two files](../ask/results.md): a
[summary page](../reference/glossary.md#summary-page) and a [ZIP of all results](../reference/glossary.md#results-zip).

| Where you run | How you get the two files |
|---|---|
| Codex in a terminal or an editor | The files are in the working folder on your disk. The agent gives their full paths. |
| Codex cloud | The documented ways are reviewing changed files and opening a pull request; no download of a loose file is described. The agent says so and gives the paths. A branch or a pull request needs your yes first. |
| ChatGPT with a sandbox (also ChatGPT Work on the web). Listed for completeness: cartoagent-lite has not been shown to run there. | A file made in the chat can be reviewed and downloaded in the chat. The product also saves eligible files to your own Library (some accounts call it Space), where you can download them later under "Generated". A sandbox link stops working after a time without use: download the files at once. Whether an HTML file or a ZIP is kept in the Library is not stated. |

The agent does not upload or publish anything unless you ask for that one item.

## What was checked

??? note "What was checked, and what was not"
    From the [README](https://github.com/seqscope/cartoagent-lite/blob/main/README.md#use-with-codex) (2026-12-02,
    Codex CLI 0.173.0 on macOS): Codex listed the skills from `.agents/skills/` in a copy of the repository and
    put `AGENTS.md` into its instructions; with the links of way 2 it listed them in an empty folder; and the
    plugin of way 4, installed from a local copy, listed them in an empty folder. These checks read what Codex
    would send to the model; no session was run.

    Not checked: a real session (whether the model picks the right skill and runs the scripts), the install from
    GitHub, the plugin browser of the ChatGPT desktop app, Codex cloud, and a workspace where an administrator
    manages plugins.
