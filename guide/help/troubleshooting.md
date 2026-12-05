# When something goes wrong

Each section below is one problem: what you see, why it happens, and what to do. When the agent stops with a
message, it should tell you the message and what it needs from you. It should not work around a problem in a way
you did not ask for.

Your tool for most of these problems is the agent itself, so most sections have a request to paste. Questions
that are not problems (your own data, how long a request takes, cost, licence) are on
[Common questions](common-questions.md).

## The network is blocked

**What you see.** The agent stops and says that a file "could not be read" and names a host. Two messages that a
script prints:

```text
https://cartostore.s3.amazonaws.com/.../catalog.yaml could not be read (...): check the address; if it is right, the network settings of this session must allow cartostore.s3.amazonaws.com.
```

```text
The CartoStore index (https://cartostore.s3.amazonaws.com/metadb/datasets.parquet) could not be read (...): allow the host cartostore.s3.amazonaws.com, or give the Dataset's s3:// address.
```

The part in brackets is the reason, for example a refused connection or `HTTP 404`.

**Why.** Your tool, your session or your network does not let commands reach the host. The scripts read the data
from `cartostore.s3.amazonaws.com`; to download punkst they also need `github.com` and
`release-assets.githubusercontent.com`. An `HTTP 404` instead means the address is wrong: check every character of
the `s3://` address.

**What to do.**

- Ask the agent what was refused:

    ```text title="Type this as a follow-up"
    Tell me which host was refused and the exact message. Then tell me which setting of this tool I must change so that commands can reach it. Do not work around it.
    ```

- Allow the host the message names. The hosts are:

    | Host | What for |
    |---|---|
    | `cartostore.s3.amazonaws.com` | the data |
    | `github.com`, `release-assets.githubusercontent.com` | the download of punkst |
    | `pypi.org` | the install of Python packages, where the session installs them |

- In Codex cloud, the settings to change are on [Set up in ChatGPT and Codex](../start/chatgpt.md#way-3-codex-cloud).
- Not yet written: where Claude Code, the ChatGPT app and Antigravity set which hosts a command may reach.
- When only the index cannot be read, give the Dataset by its full `s3://` address: a Dataset opened by its
  address needs no index.

## A Python package is missing

**What you see.** The agent shows a message like this one, from the script that draws maps:

```text
Drawing maps needs the Python packages numpy, pandas and matplotlib, and pandas, matplotlib cannot be imported here. Install them with: python3 -m pip install numpy pandas matplotlib
```

**Why.** Most scripts need numpy, scipy, pandas and matplotlib. A script says which package it cannot import.

**What to do.** Install the four packages for the Python that runs the scripts:

```bash
python3 -m pip install numpy scipy pandas matplotlib
```

You can also ask the agent to do it:

```text title="Type this as a follow-up"
Install the Python packages numpy, scipy, pandas and matplotlib for the Python that runs the cartoagent-lite scripts, then run the step again.
```

In Codex cloud, put the install line in the environment's install script.

## The system Python is too old

**What you see.** The agent says that `python3 --version` is older than 3.11. Or a script fails although the
packages are installed.

**Why.** The scripts are run with Python 3.11 or newer. Some computers have an older Python under the name
`python3`; on one Mac we checked, the built-in `python3` was 3.9.6. With that Python, the map script stopped with
the message about missing packages above, not with a message about the version.

**What to do.**

- Ask the agent which Python versions the computer has, and to run the scripts with one that is 3.11 or newer.
  Install the packages for that same Python:

    ```text title="Type this as a follow-up"
    Find a Python 3.11 or newer on this computer and tell me which ones you found. Use it for the cartoagent-lite scripts from now on, and tell me which of numpy, scipy, pandas and matplotlib it lacks.
    ```

- If there is none, install Python 3.11 or newer. Not yet written: how to do that on each system.

## punkst cannot be downloaded or run

**What you see.** A script that draws a map or runs a test stops with one sentence, for example:

```text
Reading the molecules of a Dataset needs punkst, and none was found; the punkst release v0.1.6 has no build for ... Install punkst and set CARTOAGENT_PUNKST to it.
```

Other sentences say that the downloaded punkst does not run on this computer, that it needs a newer glibc, or that
the punkst found is too old.

**Why.** [punkst](../reference/glossary.md#punkst) is the one program outside Python that the scripts may need.
A script looks for it on the computer first, and otherwise downloads the release build for this computer. The
download fails when:

- the hosts `github.com` or `release-assets.githubusercontent.com` are blocked;
- the release has no build for this computer. There are builds for Linux x86_64 (glibc 2.17 or newer) and for
  macOS (arm64 and x86_64). There is none for Windows, and none for a Linux without glibc (such as Alpine);
- a proxy stands between you and GitHub and its certificates are not known.

**What to do.**

- Ask the agent for the sentence and what it means here:

    ```text title="Type this as a follow-up"
    Show me the exact sentence the script printed about punkst, and tell me which of these it is: the download was blocked, there is no build for this computer, or the punkst that was found is too old.
    ```

- Allow the two hosts (section [The network is blocked](#the-network-is-blocked)).
- Behind a proxy, set `SSL_CERT_FILE` or `CURL_CA_BUNDLE` to the certificate bundle of the proxy.
- On Windows, or where there is no build, install punkst yourself from
  [its repository](https://github.com/Yichen-Si/punkst) and set the variable `CARTOAGENT_PUNKST` to the program.
  Not yet written: the steps to build punkst.
- Where no punkst can run, the scripts that only count the molecules of regions read them with Python instead, and
  say so. The scripts that draw maps or run tests stop.

The [README](https://github.com/seqscope/cartoagent-lite/blob/main/README.md#punkst) has the details, with the
order in which a script looks for punkst.

## A read times out

**What you see.** A step stops after a long wait, with a message that a read timed out or failed.

**Why.** Every read goes over the internet. A slow connection or a busy server can make one read too slow.

**What to do.**

- Ask the agent to run the step again:

    ```text title="Type this as a follow-up"
    Run the step that failed once more, with nothing changed, and tell me the message if it fails again.
    ```

    A run that fails is not a step: the next run gets the same number. Files a
  failed run had written are kept apart in a folder named `failed-<number>-<name>/`; they are not results.
- A survey of the whole catalog reads many files. Its script waits 60 seconds per read by default; you can ask for
  a longer wait. See the skill [catalog-survey](../skills/catalog-survey.md).

## A long run is cut off

**What you see.** A command stops before it is done, or the session ends in the middle of an analysis.

**Why.** Your tool may limit how long one command can run. A cloud session or a chat sandbox is cleared after a
time without use. Not yet written: how long each product lets a command run.

**What to do.**

- Ask the agent to run one step at a time, as the skill [present-results](../skills/present-results.md) asks. Each
  finished step is kept in its own numbered folder, so you lose at most the step that was cut off.

    ```text title="Type this as a follow-up"
    Run one step at a time. Tell me which steps are finished and which one was cut off, and run only that one again.
    ```

- Run the step that was cut off again. If the working folder is still there, the punkst downloaded before is used
  again and not downloaded a second time.
- In a cloud session, ask for the two files as soon as a result matters to you, and download them at once.
- Some work is for a server, not for a chat: the full tissue-domain map takes hours per Sample. See the third table
  on the [skills page](../skills/index.md).

## The files cannot be downloaded from a cloud session

**What you see.** The agent gives two paths, but you cannot open them: they are on the session's computer, not on
yours.

**Why.** Each product gives files in its own way, and some describe no download of a loose file.

| Where you run | What is known |
|---|---|
| Claude Code on the web | No download button for a file outside git is described. The ways out are a pushed branch, a pull request, and `--teleport`, which brings the conversation and a pushed branch to a terminal. |
| Codex cloud | Reviewing changed files and opening a pull request; no download of a loose file is described. |
| ChatGPT with a sandbox (cartoagent-lite has not been shown to run there) | A file made in the chat can be downloaded in the chat, and eligible files are saved to your Library under "Generated". A sandbox link stops working after a time without use. |

**What to do.**

- Ask the agent to give the two files in the product's own private way, if it has one:

    ```text title="Type this as a follow-up"
    I cannot open those paths: they are on your computer, not on mine. Give me the summary page and the ZIP as downloads inside this product, and check that the downloads work. If you cannot, say so and tell me the ways out that need my yes. Upload nothing to outside services.
    ```

- Otherwise, say yes to one way out that keeps the files private to you, for example a branch with the two files
  in your own repository. The agent does nothing of the kind without your yes.
- Download at once: the session's computer is cleared after a time without use.

[Your first request](../start/first-request.md#getting-the-two-files-where-you-work) has a paragraph you can add to
any request so that the agent does this from the start.

## A skill needs your browser

**What you see.** The agent says it cannot do the request in this session, because it needs your browser with
CartoScope open.

**Why.** Five skills work in a live [CartoScope](../reference/glossary.md#cartoscope) page: they get the
[ROIs](../reference/glossary.md#roi) you drew out of CartoScope, put ROIs in, rename or delete them, read what an
ROI is made of, turn each polygon you draw into a numbered ROI, upload Xenium Ranger cell outlines as ROIs, or
upload and download a Bookmark. They need a browser on your own computer, driven by Playwright (an MCP server) or
by Claude in Chrome. A cloud session or a chat sandbox has no browser of yours.

**What to do.**

- Run the request on your own computer, with CartoScope open in your browser. Sign in yourself: the agent never
  signs in for you, and it never types or reads a password.
- Before it uploads, renames or deletes ROIs, or saves a Bookmark online, the agent lists what will change and
  waits for your yes.
- Much of the work needs no browser. A Bookmark file can be written and checked without one, and the analyses read
  the data directly. The [skills page](../skills/index.md) says where each skill runs.
- Not yet written: how to connect Playwright or Claude in Chrome to your agent.

## The agent did not load a skill by itself

**What you see.** The agent answers from its own knowledge, writes plotting code of its own, or does not seem to
know the skill that does what you asked.

**Why.** Each skill starts with a short description of the requests it is for. Not every tool loads a skill by
itself, and a vague request may not match any description.

**What to do.**

- Ask which skills it has. In Codex and in the Antigravity CLI, `/skills` lists them; in any tool you can ask:

    ```text title="Type this"
    Which cartoagent-lite skills do you have?
    ```

    There are 23. When fewer or none appear, check the setup page of your tool.

- Name the skill in your request, and ask the agent to read it first:

    ```text title="Type this"
    Read the cartoagent-lite skill find-datasets before you start, and follow it.
    ```

    The [skills page](../skills/index.md) says which skill does what.

- If Codex lists every skill twice, two ways of setup are in use at once. Keep one
  ([Set up in ChatGPT and Codex](../start/chatgpt.md)).

## The agent applied a default you did not want

**What you see.** The result leaves out something you wanted, or uses a setting you would not have chosen: one
Dataset per technology where you wanted several sections, a field size, a model.

**Why.** Where your request says nothing, a skill fills the gap with a [default](../reference/glossary.md#default).
Your request always comes first: a default never removes or changes what you asked for. The agent should say which
defaults it applies before the work starts, and the [Rules applied](../reference/glossary.md#rules-applied) list
on the summary page marks each rule as your request, a default, or a rule that is always kept.

**What to do.**

- Say what you want in plain words, and ask the agent to run the affected step again. For example, "show all
  three sections side by side" or "use the model t12-f48".
- Check the list "Rules applied" afterwards: your rule should now be marked as your request.
- A rule marked "always kept" is not a default. It keeps a comparison sound (for example, the same genes on every
  panel), and the agent will not drop it.
- If the agent kept a default although you stated another, that is a fault; please report it in an issue of
  [seqscope/cartoagent-lite](https://github.com/seqscope/cartoagent-lite/issues).

[Your request comes first](../ask/rules-and-defaults.md) explains defaults and how to state your own rule.

## Still stuck

Open an issue in [seqscope/cartoagent-lite](https://github.com/seqscope/cartoagent-lite/issues). Give the tool
you use, what you typed, and the message the agent showed. Do not include a password or a key.
