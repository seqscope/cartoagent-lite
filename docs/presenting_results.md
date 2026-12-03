# Presenting results in order

This page is for the agent. It says how to keep the results of an analysis in order, on disk and in the chat, and
how to hand them over. It holds for every skill.

## On disk: numbered steps

When the analysis has more than one step, give every script the results folder and `--step`:

```bash
python3 cartoagent_lite/datasets.py show s3://<bucket>/<path>/catalog.yaml --out-dir results --step dataset
python3 cartoagent_lite/overlay.py --dataset s3://<bucket>/<path>/catalog.yaml --box <x0>,<y0>,<x1>,<y1> \
    --layer dapi --layer cells --out-dir results --work work --step overlay --title "DAPI and cell outlines"
```

- `--step NAME` puts the files of that run into `<--out-dir>/<NN>-<NAME>/`: `results/01-dataset/`,
  `results/02-overlay/` and so on. `NN` is the next step number. A plain listing of the results folder then reads
  in the order of the work. Give the same `--out-dir` to every step.
- `--title TEXT` is one line that says what the run made. Without it the script's own words are used.
- Every run adds one line to `<--out-dir>/results.log.jsonl`: the step number, the time, the script, the command
  line, the title, the files written and the Dataset. Do not edit that file.
- A run that fails writes no line, and leaves no folder unless it had already written files. Run the step
  again.
- Without `--step` a script writes into `--out-dir` as before. Such a run is logged only when `--out-dir` is the
  results folder of a log, or a folder up to three levels inside it; it then gets the next number in the log but no numbered folder.
- Give `NAME`, or put `--step` last: a bare `--step` takes the next word as its name.
- A few scripts already had an option of the same name. There, write the long forms `--session-step` and
  `--session-title`, which work on every script: `sample_views.py windows` (its `--step` is the grid in µm),
  `dotplot.py` (its `--title` is drawn on the figure), `sections.py detect` and `points`, and
  `bookmark_file.py script download`.
- The `--help` of a script does not list the two options one by one; its last line points to this page.
- `datasets.py` prints and writes no file. With `--step` its printed text is also kept in the numbered folder.

Run one step at a time, not two at the same moment: the number comes from the log.

## In the chat

- **One figure at a time.** Show each figure as soon as it is made and you have looked at it. Give its number and
  title ("Figure 2.1, DAPI and cell outlines") and one or two sentences on what it shows. Never send several
  pictures in one batch without labels.
- **Keep the chat short.** Do not paste long tables or long lists of caveats. Give the path of the table and show
  the few rows that matter. Give the one or two caveats that change how the figure is read; the rest are in the
  caption file.
- **Stop when a step needs the user's eye.** A region to pick, a name to approve, a figure that may be wrong: show
  it, ask, and wait.
- **Give paths in full.** In Claude Code on the web the user downloads files from the session, so a path must be
  complete, from the root (`/home/.../results/02-overlay/map.overlay.figure.png`), never a bare file name.

## At the end: one page

Write your judgement into `<results folder>/notes.md`, then build the page:

```bash
python3 cartoagent_lite/report.py results
```

`notes.md` is plain Markdown:

```markdown
# A title for the page

Two or three sentences on what the analysis found.

## Step 2
What this step shows.

## Not verified
- What was not checked, what is a draft, what not to trust.
```

The text before the first `## ` heading is the summary. `## Step N` is shown with step N. Any other `## ` heading
is shown at the end of the page. The script only lays the page out; the words are yours.

`report.py` writes `index.html` and `index.md` into the results folder. `index.html` is one file with every figure
inside it, its caption under it, the first rows of the small tables and the command of each step (a figure's
legend table is only listed with the files, and a caption's first line is left out when it repeats the step's
title). It is a local
file: nothing is uploaded. Run `report.py` again after a new step or a change of the notes.

Then, in the chat, in this order:

1. the full path of `index.html`;
2. the numbered list of the steps, one line each;
3. what not to trust, and plainly what was not verified.
