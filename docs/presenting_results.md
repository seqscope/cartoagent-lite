# Presenting results in order

This page is for the agent. It says how to keep the results of an analysis in order, on disk and in the chat, and
how to hand them over: every session ends with one page to view and one ZIP with everything. It holds for every
skill.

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
- A run that fails is not a step. Run the step again: it gets the same number. When a failed run with `--step`
  had already written files, its folder is renamed `failed-<NN>-<NAME>/` and kept apart, the log gets one line
  marked as failed, and the page lists it at the end under "Runs that failed". A failed run without `--step`
  (logged) cannot move its files, which share a folder with others: the log gets one line marked as failed that
  lists them, the page names them under "Runs that failed", `MANIFEST.tsv` marks them, and no later run takes
  them as its own. Do not use those files as results.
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
- **Give paths in full**, from the root (`/home/.../results/02-overlay/map.overlay.figure.png`), never a bare
  file name, and only of files that exist: list the folder before you name a file. Do not write a path as a
  link unless your tool gave you that link.
- **Do not list the files.** A session writes dozens of files, and many carry the same name in different step
  folders. Name the one file you are talking about. Everything else is handed over in the two files below.

## At the end: two files

Every session ends with exactly two files to hand over: one page to view and one ZIP with everything.

Write your judgement into `<results folder>/notes.md`, then build them:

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

The text before the first `## ` heading is the summary. `## Step N` is shown with step N: write one for every
step, since it is the short finding a reader sees first (the script prints which steps have none, also when no
step has one). Any other `## `
heading is shown at the end of the page. A `## Step N` for a step that the log does not have is shown at the end
under a heading that says so, with a warning. The script only lays the page out; the words are yours.

`report.py` prints the full paths of what it wrote into the results folder:

| File | What it is |
| --- | --- |
| `<name>-summary.html` | The page to view. One file: the steps in order with title, what was run and your note, every figure inside the file, its caption under it, the first rows of the small tables with the number of rows, and the command of each step. It opens without a network and runs no script. It has no link to a file: a file is named by its path inside the ZIP. |
| `<name>-results.zip` | All the results under one top folder `<name>-results/`: the page, `index.md`, `notes.md`, the log, the step folders in order, and `MANIFEST.tsv`, which lists every file with its size and step. |
| `index.html` | The same page under its old name. Not in the ZIP. Do not hand it over. Not written when the results folder holds an `index.html` that `report.py` did not write: that file is left as it is, goes into the ZIP, and a warning says so (the same for `index.md`). |
| `index.md` | The same content as Markdown, for reading in a terminal. |

- `<name>` is the name of the results folder (with the folder above it when the folder is called `results`) and
  the date and minute of the first step, for example `kidney-20261203-1405`. Two sessions get the same name only
  when their results folders have the same name and their first steps began in the same minute; then give
  `--name NAME`. The script never overwrites a file of that name that it did not write: it stops and asks for
  `--name`.
- **Size of the page.** A picture with a side above 2000 pixels, or a file above 1.5 MB, goes into the page
  reduced, and the page says so under the figure's number. When the figures together are still above 20 MB
  (`--max-mb N`), smaller previews are used and the page says so at the top. A picture above 100 million pixels
  (10,000 × 10,000), or a large file that cannot be read to make it smaller, is not put into the page: the page
  names it under its number and says where the file is. The full pictures are in the ZIP.
- **What the ZIP leaves out.** A file above 50 MB (`--large-mb N`) and every file inside a folder named `work`,
  `tiles`, `tmp`, `cache` or `punkst` (downloaded tiles, the working files of punkst). They are named on the
  page and in `MANIFEST.tsv`, and the script prints how many there are. `--include-large` puts them in. A
  figure from such a folder that the page shows is marked "in the results folder only, not in the ZIP". A link
  to a file or a folder is always left out and named. Working files kept outside the results folder
  (`--work work`) are never in the ZIP.
- **Your home folder.** The page, `index.md` and the copies of the log and the notes in the ZIP write the home
  folder as `~` and a script's full path as `cartoagent_lite/<name>.py`. The files of the steps are as the
  scripts wrote them: a settings file may still hold a full path.
- **File names.** When a file of a step folder has the same name as a file elsewhere in the session, every file
  of that step folder gets the folder's name in front inside the ZIP (`02-overlay/map.png` becomes
  `02-overlay/02-overlay.map.png`), so no two files download under one name. The files on disk keep their names.
- A figure made by code of your own is in the page only when a lite script logged it. Put such files into a step
  folder; they are in the ZIP either way.
- Run `report.py` again after a new step or a change of the notes. Nothing is uploaded.

Then, in the chat, in this order:

1. the two files, each with its full path and size, handed over as the next section says;
2. the numbered list of the steps, one line each;
3. what not to trust, and plainly what was not verified.

Name no other file there, unless the user asks for one.

## How the user gets the two files

The rule that never changes: **never upload or publish to an outside or hosted service, never commit, push or
open a pull request, unless the user said yes to that one thing.** Giving the user a private download inside the
product they are already talking to you in is not an upload: do it.

You often cannot tell which product you run in. So do this, in order, everywhere:

1. Build the two files and check that both exist and are not empty (`report.py` prints path and size).
2. If your tool has its own way to give a file to the user (attach a file to the chat, a download link the tool
   makes, a private file library of the user's own account in this product), use it for these two files, in the
   same turn in which you made them. Give only a link that the tool returned to you. Where you can, check that
   it opens; say "checked" only when you did.
3. If there is no such way, or it failed, say so in one sentence and give the two full paths. Never write a
   link you made up, and never present a path inside your sandbox as if the user could click it.
4. Then offer what needs the user's yes, and wait: for example committing the two files to a branch and pushing
   it, or a private page in the product. Do nothing of the kind before the yes.

What is known about each product (read from the official pages on 2026-12-03; products change, so trust what
you see over this list):

| Where you run | How the user gets the files |
| --- | --- |
| On the user's own computer (a terminal, an editor, a desktop app working in a local folder) | The files are on their disk. Give the two full paths. |
| Claude Code on the web (a cloud session) | The session's computer is not the user's, and it is cleared after a time without use. The official page describes three ways out: a pushed branch, a pull request, and `--teleport`, which brings the conversation and a pushed branch to a terminal, not loose files. All three need the user's yes here. It describes no download button for a file outside git. If the session shows the files you name as downloads, good: that is why the two names are unique. Do not promise it. |
| ChatGPT with a sandbox (also ChatGPT Work on the web) | A file made in the chat can be reviewed and downloaded in the chat, and the product saves eligible files to the user's own Library (some accounts call it Space), from where they can be downloaded later. A sandbox link stops working after a time without use, so hand the files over at once and tell the user to download them now, or from the Library under "Generated". Whether an HTML file or a ZIP is kept in the Library is not stated: say what you saw. |
| Codex cloud | The official pages describe reviewing changed files and opening a pull request, and no download of a loose file. Follow steps 2 to 4. |
| Codex in a terminal or an editor | The files are in the working folder on the user's disk. Give the two full paths. |

Not confirmed on that day: a download of loose files in Claude Code on the web and in Codex cloud; which file
types the ChatGPT Library keeps; how long a sandbox link lasts.

A user can ask for all of this in one paragraph:

> At the end, run `report.py` on the results folder and hand me exactly two files: the summary page
> (`<name>-summary.html`) to view and the ZIP (`<name>-results.zip`) with all results. Make both downloadable
> for me inside this product (attach them, or save them privately to my own file library here) and check that
> the downloads work before you give them. If you cannot, say so and give the two full paths. Name no other
> files in the chat. Upload nothing to outside services, publish nothing, and commit nothing unless I say yes.
