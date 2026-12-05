---
name: present-results
description: >
  Keep the results of an analysis of more than one step in order and hand them over as two files: one summary
  page to view and one ZIP with everything. Load it before the first step of any analysis that runs two or more
  scripts. Use for "analyse this region", "run the analysis", "show me the results", "summarize what you found",
  "make a report of this session", "give me the files", "how do I download the results".
---

<!-- This file is kept in cartoagent-lite (skills/present-results/). It is a lite-only skill: the installed
     cartoagent package has its own rules for Runbooks and Reports. -->

# Present results in order

Use this for every analysis of more than one step, together with the skill that does the analysis. It says where
the files go, how to show them in the chat, and how to hand them over. The full page is
`docs/presenting_results.md` of the cartoagent-lite folder (`$LITE` below); read it when a case here is not clear.

**Where it runs.** Anywhere. The scripts are in `cartoagent_lite/`; no network is needed for the page.

**Paths.** Set `LITE` once to the cartoagent-lite folder, two folders above this skill's folder
(`<this skill's folder>/../..`).

The cartoagent-lite folder is the one that holds `cartoagent_lite/` and `AGENTS.md`. When this skill's folder was
reached through a link (`.agents/skills/<name>` is one), resolve the link first, and never cut folder names off the
path as text: `(cd -P "<this skill's folder>/../.." && pwd)` works on macOS and Linux and prints the full path of
the folder two above the real skill folder. If the check below fails, find the folder that holds both and set
`LITE` to its full path.

```bash
LITE=<that folder>
test -f "$LITE/cartoagent_lite/report.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
```

## 1 · Number the steps

Give every script the same results folder and a step name:

```bash
python3 "$LITE/cartoagent_lite/<script>.py" ... --out-dir results --work work --step NAME --title "One line on what this makes"
```

- The files of that run go to `results/01-NAME/`, the next run to `results/02-.../`, and so on.
- Each run adds one line to `results/results.log.jsonl`. Do not edit that file.
- Run one step at a time. The number comes from the log, and a run that starts while another is still going
  prints a warning.
- `--role result` marks a figure the reader came for, `--role working` what you made on the way (an overview to
  find a field, a trial picture). The page lists results under "Main figures" and folds working steps. A script
  that knows what it makes sets the role itself; without a mark, a step whose figure has a caption file is a
  result, and a step with pictures from a script of your own without a caption is working material (folded and
  made small first). Give a final figure of your own script `--role result` or a caption file.
- To add to a step or draw it again, give `--out-dir results/<NN>-<NAME>` (the step's own folder) and no
  `--step`: the run keeps that step's number and title, and the figure stays with its note. A result made by
  another command (a comparison grid from a spec in the gene table's folder) gets a step of its own there; better,
  give it `--out-dir results --step NAME`.
- A script of your own that makes a step is saved inside the results folder (for example `results/scripts/`),
  never in `work/`: working folders are not in the ZIP, and `report.py` warns when a step's script is missing.
- A few scripts already had `--step` or `--title` for something else (`dotplot.py`, `sample_views.py windows`,
  `sections.py detect` and `points`, `bookmark_file.py script download`). There, write `--session-step` and
  `--session-title`, which work on every script (as does `--session-role`).
- A run that fails is not a step: run the step again, it gets the same number. If the failed run had written
  files, they are kept apart in `results/failed-<NN>-<NAME>/` (with `--step`), or marked as written by a run that
  failed (without `--step`). Do not use them as results.

## 2 · One figure at a time

- Look at each figure as soon as it is made. If you cannot view images, say so and give the path.
- Show it with its number and title ("Figure 2.1, DAPI and cell outlines") and one or two sentences on what it
  shows. Never send several pictures in one batch without labels.
- Give the one or two caveats that change how the figure is read. The rest are in the caption file beside it.

## 3 · Keep the chat short

- Do not paste long tables or long lists of caveats. Give the path of the table and the few rows that matter.
- Give every path in full, from the root, and only of files that exist: list the folder before you name a file.
- Do not list the files of a step. Many carry the same name in different step folders. Name the one file you are
  talking about; everything else is handed over in the two files of section 5.
- Do not write a path as a link unless your tool gave you that link.

## 4 · Stop when a step needs the user's eye

A region to pick, a name to approve, a figure that may be wrong: show it, ask, and wait. Names of factors, clusters
and regions are drafts until the user approves them.

## 5 · At the end: two files

Every session ends with exactly two files: one page to view and one ZIP with everything. A third file, the
compact ZIP, is added only when the user wants to share or host the results (`--compact`, below).

Write your judgement into `results/notes.md`, with a `## Step N` part for every step (it is the short finding a
reader sees first):

```markdown
# A title for the page

The answer to what was asked, in one or two sentences.

- First question or set: the answer in one line (step 4).
- Second question or set: the answer in one line, and what could not be compared (step 7).

## Rules applied
- Normal samples only (the user's request): left out 41 Datasets.
- At least 3 technologies for a tissue (a default; state another number to change it): left out 6 Datasets.
- The same genes on every panel (always kept): left out 2 technologies.

## Step 4
What this step shows.

## Not verified
- What was not checked, what is a draft, what not to trust.
```

**The summary gives the answer.** Write one line for each question the user asked; in a comparison of sets, one
line for each set with a figure (what it is, the answer, and the step that shows it) and one line for each set
without a figure, with the reason (the rule it failed). For a comparison, say where the thing is clear,
where it is faint, and where it is absent or was not compared. Counts of a search, settings, code and file paths
do not belong in the summary; put them in the note of their step.

**Rules applied.** When rules decided which Datasets were used (a survey of the catalog, a comparison across
technologies), list them under `## Rules applied` in `notes.md`. One line per rule: the rule, where it came from,
and how many Datasets it left out. There are three kinds of rule, and each line says which it is:

- **The user's request**: a rule the user stated. It is the user's also when it says the same as a default and
  no setting had to change. Read the request again for this, line by line.
- **A default**: a rule that applied because the user said nothing. Say how to state another.
- **Always kept**: a rule that a skill keeps because a comparison is not sound without it (the same genes on
  every panel, one field size, one dot size per gene). Do not say that it can be changed, and do not call it a
  default. The skill says which rules these are.

Where a default gave way to the request, say so in the line of that rule. Keep the list short: a count per rule,
not the Datasets; a rule that left out none still gets its line. The page shows the list as a block of its own
directly under the summary, above "Main figures". When the survey wrote a table `rules_applied.tsv` in its step
folder, take the counts from it, but not the kind: the table says where each value was set (the settings file,
an option, a file of the user's), so a rule that the user stated with the value of a default reads as a default
there. Until you write the section, the page shows that table in its place. After a survey or a comparison
figure, `report.py` prints one line when the section is missing; the page is written all the same.

Then build the two files and read what the script prints:

```bash
python3 "$LITE/cartoagent_lite/report.py" results
```

- `results/<name>-summary.html`: the page to view. One file with your summary, the rules applied, a list of the main
  figures, the Datasets, and the steps in the order of their numbers: every figure once and inside the file, its caption, the
  first rows of the small tables and the commands of each step. Working steps are folded. It opens without a
  network.
- `results/<name>-results.zip`: all the results under one top folder, with the page, `index.md` and
  `MANIFEST.tsv`, the list of every file with its size.
- `<name>` is the folder's name and the date and minute of the first step; `--name NAME` sets another.
- The page stays under 20 MB (`--max-mb N`) and uses the room it has: main figures (of result steps and of
  steps without a mark) are shown as large as fits, up to their own size and up to 6000 pixels; working pictures
  come after, are made small first and then only named. One note at the top says what was done. The Datasets
  under the summary are those of the main figures; those named only in other steps follow in a fold.
- A very large figure. A picture above 100 million pixels cannot be made smaller for the page. The page then
  shows its preview (`figure_preview.png`), or the picture without its frame, in its place, and one line under
  it says that the full picture is in the ZIP, with its size in pixels. Only a picture with no preview is named and not shown. `report.py` prints a
  line in both cases: tell the user. `platform_panels.py draw` keeps `figure.png` under that size by itself.
- Files above 50 MB and working folders (`work`, `tiles`, `tmp`, `cache`, `punkst`) are left out of the ZIP and
  named in it; `--include-large` puts them in. Tell the user when files were left out.
- A compact ZIP, to share or to host. When the user wants to send the results to others or put them on a web
  page, add `--compact`. It writes `results/<name>-compact.zip` beside the other two: the page, the notes, every
  preview picture and every other file up to 1.5 MB (`--compact-mb N`). Tables, captions, settings and spec
  files are as a rule that small. It leaves out the single panels of a figure and every larger file, a table
  too, such as a full-size figure whose preview is inside. Its `MANIFEST.tsv` names what was left out, with the
  size and the path in the full ZIP, and its page says where such a file is. Give it as a third file, say what
  it leaves out, and say that the full ZIP holds everything. Sharing or hosting it is still the user's step, or
  needs the user's yes.
- Inside the ZIP a file whose name is used in two step folders gets its folder's name in front, so no two
  files download under one name. Nothing on disk is renamed.
- `index.html` (the same page under its old name) and `index.md` are written too. Do not hand them over.
- Run it again after a new step or a change of the notes. Nothing is uploaded.

## 6 · Hand the two files over

Never upload or publish to an outside or hosted service, and never commit, push or open a pull request, unless
the user said yes to that one thing. A private download inside the product the user is talking to you in is not
an upload: do it. You often cannot tell which product you run in, so do this everywhere:

1. Check that both files exist and are not empty.
2. If your tool has its own way to give a file to the user (attach it to the chat, a download link the tool
   makes, the user's own private file library in this product), use it for these two files in the same turn.
   Give only a link the tool returned. Where you can, check that it opens; say "checked" only when you did.
3. If there is no such way, or it failed, say so in one sentence and give the two full paths. Never write a link
   you made up, and never present a path inside your sandbox as something the user can click.
4. Then offer what needs the user's yes (for example a branch with the two files), and wait.

On the user's own computer the two full paths are enough. In a cloud session or a chat sandbox the files are on
a computer that is cleared after a time without use: hand them over at once and say so.
`$LITE/docs/presenting_results.md` says what is known about each product.

Then, in the chat, in this order:

1. the two files, each with its full path and size, and how the user gets them;
2. the numbered list of the steps, one line each;
3. what not to trust, and plainly what was not verified.

Name no other file, unless the user asks for one.
