---
name: present-results
description: >
  Keep the results of an analysis of more than one step in order and hand them over on one local page. Load it
  before the first step of any analysis that runs two or more scripts. Use for "analyse this region", "run the
  analysis", "show me the results", "summarize what you found", "make a report of this session".
---

<!-- This file is kept in cartoagent-lite (skills/present-results/). It is a lite-only skill: the installed
     cartoagent package has its own rules for Runbooks and Reports. -->

# Present results in order

Use this for every analysis of more than one step, together with the skill that does the analysis. It says where
the files go, how to show them in the chat, and how to hand them over. The full page is
[docs/presenting_results.md](../../docs/presenting_results.md); read it when a case here is not clear.

**Where it runs.** Anywhere. The scripts are in `cartoagent_lite/`; no network is needed for the page.

## 1 · Number the steps

Give every script the same results folder and a step name:

```bash
python3 cartoagent_lite/<script>.py ... --out-dir results --work work --step NAME --title "One line on what this makes"
```

- The files of that run go to `results/01-NAME/`, the next run to `results/02-.../`, and so on.
- Each run adds one line to `results/results.log.jsonl`. Do not edit that file.
- Run one step at a time. The number comes from the log.
- A few scripts already had `--step` or `--title` for something else (`dotplot.py`, `sample_views.py windows`,
  `sections.py detect` and `points`, `bookmark_file.py script download`). There, write `--session-step` and
  `--session-title`, which work on every script.
- A run that fails writes no line. Run the step again.

## 2 · One figure at a time

- Look at each figure as soon as it is made. If you cannot view images, say so and give the path.
- Show it with its number and title ("Figure 2.1, DAPI and cell outlines") and one or two sentences on what it
  shows. Never send several pictures in one batch without labels.
- Give the one or two caveats that change how the figure is read. The rest are in the caption file beside it.

## 3 · Keep the chat short

- Do not paste long tables or long lists of caveats. Give the path of the table and the few rows that matter.
- Give every path in full, from the root. In Claude Code on the web the user downloads files from the session.

## 4 · Stop when a step needs the user's eye

A region to pick, a name to approve, a figure that may be wrong: show it, ask, and wait. Names of factors, clusters
and regions are drafts until the user approves them.

## 5 · At the end: one page

Write your judgement into `results/notes.md`:

```markdown
# A title for the page

Two or three sentences on what the analysis found.

## Step 2
What this step shows.

## Not verified
- What was not checked, what is a draft, what not to trust.
```

Then build the page and look at its text:

```bash
python3 cartoagent_lite/report.py results
```

It writes `results/index.html` (one local file with every figure, its caption, the first rows of the small tables
and the command of each step) and `results/index.md`. Nothing is uploaded. Run it again after a new step or a change
of the notes.

Then, in the chat, in this order:

1. the full path of `index.html`;
2. the numbered list of the steps, one line each;
3. what not to trust, and plainly what was not verified.
