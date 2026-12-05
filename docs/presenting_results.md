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
- `--role result` or `--role working` says what the step is on the page. A result is a figure the reader came
  for: the page lists it under "Main figures" and keeps it large. Working material is what you made on the way
  (an overview to find a field, a trial picture): the page shows it folded and makes it small first. A script
  that knows what it makes sets the role itself (a comparison grid is a result, an overview is working
  material), so give `--role` only to change that. Without any mark the page decides: a step whose figure has a
  caption file is a result; a step with pictures made by a script of your own without a caption file is working
  material (folded, left out of "Main figures", and made small first when the page is too large). So a final
  figure from a script of your own needs `--role result` or a caption file beside it (`<name>.caption.md`).
  A step of a lite script without a mark and without a caption (a map) is shown open and kept large.
- **The same step again.** To add to a step, or to draw it again, run the script without `--step` and with
  `--out-dir` set to that step's own folder (`--out-dir results/03-overview`). The run is that step again: it
  keeps the step's number, title and role, and the page shows all runs of one number as one step, so a figure
  stays with its note. Write the note under that number (`## Step 3`). One exception: a run of another command
  that is a result where the step is working material (a comparison grid drawn from a spec that lies in the
  folder of the gene table's step) is a step of its own, with the next number and its own title; its files stay
  in that folder. Better: give such a run `--out-dir results --step NAME`, so it gets a folder of its own.
- Every run adds one line to `<--out-dir>/results.log.jsonl`: the step number, the time, the script, the command
  line, the title, the files written and the Dataset. Do not edit that file.
- A run that fails is not a step. Run the step again: it gets the same number. When a failed run with `--step`
  had already written files, its folder is renamed `failed-<NN>-<NAME>/` and kept apart, the log gets one line
  marked as failed, and the page lists it at the end under "Runs that failed". A failed run without `--step`
  (logged) cannot move its files, which share a folder with others: the log gets one line marked as failed that
  lists them, the page names them under "Runs that failed", `MANIFEST.tsv` marks them, and no later run takes
  them as its own. Do not use those files as results.
- Without `--step` a script writes into `--out-dir` as before. Such a run is logged only when `--out-dir` is the
  results folder of a log, or a folder up to three levels inside it. Into the folder of a step it is that step
  again (above); elsewhere it gets the next number in the log but no numbered folder.
- Give `NAME`, or put `--step` last: a bare `--step` takes the next word as its name.
- A few scripts already had an option of the same name. There, write the long forms `--session-step` and
  `--session-title`, which work on every script (as does `--session-role`): `sample_views.py windows` (its `--step` is the grid in µm),
  `dotplot.py` (its `--title` is drawn on the figure), `sections.py detect` and `points`, and
  `bookmark_file.py script download`.
- The `--help` of a script does not list these options one by one; its last line points to this page.
- `datasets.py` prints and writes no file. With `--step` its printed text is also kept in the numbered folder.
- **Datasets.** The log keeps the Datasets of a run: those given as options, those named in a YAML or JSON file
  given as an option (a spec), and those a script reports itself. The page lists the Datasets of the result
  steps under the summary, and in a fold of its own those named only in other steps (candidates, overviews,
  screens).

Run one step at a time, not two at the same moment: the number comes from the log. A run that starts while
another is still going in the same results folder prints a warning; wait for the first to end.

**A script of your own.** Write one only for work no lite script does. If it makes a step, save it inside the
results folder (for example `results/scripts/`), never in `work/` or another working folder: the ZIP leaves
working folders out, and a step whose script is missing cannot be made again. `report.py` warns on screen and on
the page when a step's command ran a script that is not in the ZIP. End such a script the way the lite scripts
end (`sys.exit(session_log.run(main, "what it makes"))`), so that it takes `--step`, `--title` and `--role`; it
can report its Datasets with `session_log.add_datasets([...])`.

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

Every session ends with exactly two files to hand over: one page to view and one ZIP with everything. A third
file, the compact ZIP, is added only when the user wants to share or host the results (`--compact`, below).

Write your judgement into `<results folder>/notes.md`, then build them:

```bash
python3 cartoagent_lite/report.py results
```

`notes.md` is plain Markdown:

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

**The summary gives the answer.** It is the first thing read, and often the only thing. Write one line for each
question the user asked; in a comparison of sets, one line for each set with a figure (what it is, the answer, and
the number of the step that shows it) and one line for each set without a figure, with the reason (the rule it
failed). For a comparison across technologies the answer says where the structure is clear, where it is
faint, and where it is absent or was not compared. Do not fill the summary with how the work was done: counts of
a search, settings, code and file paths belong in the note of their step. The page puts a list "Main figures"
under the summary by itself, with a link to every result step.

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

The text before the first `## ` heading is the summary. `## Step N` is shown with step N: write one for every
step, since it is the short finding a reader sees first (the script prints which steps have none, also when no
step has one). `## Rules applied` is shown directly under the summary; the script also takes a heading that reads
"Rules" or "Applied rules", or one with more `#` signs, and its text runs to the next `## ` heading. Any other `## `
heading is shown at the end of the page. A `## Step N` for a step that the log does not have is shown at the end
under a heading that says so, with a warning. The script only lays the page out; the words are yours.

`report.py` prints the full paths of what it wrote into the results folder:

| File | What it is |
| --- | --- |
| `<name>-summary.html` | The page to view. One file: your summary, the rules applied, the list of the main figures, the Datasets, then the steps in the order of their numbers with title, what was run and your note, every figure inside the file, its caption under it, the first rows of the small tables with the number of rows, and the commands of each step. Working steps are folded. It opens without a network and runs no script. It has no link to a file: a file is named by its path inside the ZIP. |
| `<name>-results.zip` | All the results under one top folder `<name>-results/`: the page, `index.md`, `notes.md`, the log, the step folders in order, and `MANIFEST.tsv`, which lists every file with its size and step. |
| `index.html` | The same page under its old name. Not in the ZIP. Do not hand it over. Not written when the results folder holds an `index.html` that `report.py` did not write: that file is left as it is, goes into the ZIP, and a warning says so (the same for `index.md`). |
| `index.md` | The same content as Markdown, for reading in a terminal. |

- `<name>` is the name of the results folder (with the folder above it when the folder is called `results`) and
  the date and minute of the first step, for example `kidney-20261203-1405`. Two sessions get the same name only
  when their results folders have the same name and their first steps began in the same minute; then give
  `--name NAME`. The script never overwrites a file of that name that it did not write: it stops and asks for
  `--name`.
- **Each figure once.** A step shows the figure, not its other forms: a preview of it (`figure_preview.png`), the
  bare picture beside `<name>.figure.png`, and the single panels of a comparison (the pictures in `out/` beside
  `figure.png`) are named in the step's list of files and are in the ZIP.
- **Size of the page.** The page stays under 20 MB (`--max-mb N`), whatever the figures weigh, and it uses the
  room it has. A picture with a side above 2000 pixels, or a file above 1.5 MB, goes in reduced at first. When
  the page would be too large, the main figures (those of result steps, and of steps without a mark) stay the
  largest (1400 pixels on the longer side), the working pictures (those of working steps, and pictures beside a
  figure, such as where its fields lie) are made small and then only named, and after that the main figures are
  made smaller step by step; as the last resort the figures at the end are named and not shown, and the room
  they leave goes to the figures that stay. A working
  picture keeps 600 pixels (where the axis numbers of an overview can still be read) until the main figures are
  down to 1200. Then the room that is left under the limit is given out: each main figure is made as large as
  its share allows, up to its own size (the file itself when it fits) and up to 6000 pixels on the longer side;
  what is still left goes to the working pictures, up to 2000 pixels. A figure a little above 6000 pixels still
  goes in as its own file when that file fits and is smaller than the picture reduced to 6000 pixels would be. So a page with few figures shows them
  whole, and a page with many ends close to the limit. Without the Python package Pillow no picture can be made
  smaller or larger: the working pictures are then only named. One note at the top of the page says what was
  done. `--max-mb 40` gives the figures more room when the user can open a larger page. A main figure wider than
  the text of the page is shown as wide as the window.
- **A very large figure.** A picture above 100 million pixels (10,000 × 10,000), or a large file that cannot be
  read, cannot be made smaller for the page. When the step holds another form of it, the page shows that form
  in its place: its preview (`figure_preview.png`), or the bare picture beside `<name>.figure.png`; of several,
  the largest that can be read. One line under it says what is shown, that the full picture is in the ZIP at the
  path above, and its size in pixels; when the form shown was itself made smaller for the page, the line gives
  both of its sizes. A main figure is so never left off the page while a smaller form of it
  exists. Only a picture with no such form is named under its number and not shown. `report.py` prints one line
  for each case. `platform_panels.py draw` keeps `figure.png` under 100 million pixels by itself
  (`--max-megapixels`), so a new comparison figure is shown from its own file.
- **An unpacked ZIP.** Run on the folder of an unpacked results ZIP, `report.py` first gives the files that got
  their folder's name in front inside the ZIP back the names the log has (`MANIFEST.tsv` lists both), so that the
  page shows them again.
- **Labels.** A figure is labelled with its number and the title of its step, its path in small text below; in
  a step of several pictures, the pictures beside its figure are labelled with their file names. The full
  pictures are in the ZIP.
- **Words meant for you are not shown.** A line that a script wrote for the agent as an HTML comment
  (`<!-- ... -->`) in a caption or a text file is left off the page.
- **What the ZIP leaves out.** A file above 50 MB (`--large-mb N`) and every file inside a folder named `work`,
  `tiles`, `tmp`, `cache` or `punkst` (downloaded tiles, the working files of punkst). They are named on the
  page and in `MANIFEST.tsv`, and the script prints how many there are. `--include-large` puts them in. A
  figure from such a folder that the page shows is marked "in the results folder only, not in the ZIP". A link
  to a file or a folder is always left out and named. Working files kept outside the results folder
  (`--work work`) are never in the ZIP.
- **A compact ZIP, to share or to host.** The full ZIP of a large session can be hundreds of MB, most of it
  full-size figures and single panels. When the user wants to send the results to others or to put them on a web
  page, run `report.py results --compact`. Beside the two files it writes `<name>-compact.zip`, under the top
  folder `<name>-compact/`: the page, `index.md`, the notes, the log, `MANIFEST.tsv`, every preview picture, and
  every other file up to 1.5 MB (`--compact-mb N`). Tables, captions, settings and spec files are as a rule that
  small and so are in. It leaves out the single panels of a figure (the pictures in `out/` beside `figure.png`)
  and every larger file, whatever its kind: a full-size figure whose preview is inside, and also a table above
  the size. Its `MANIFEST.tsv` lists each file that was left out, with its size, the reason and its path inside
  the full ZIP (there a file name can have its folder's name in front). Its page is written for it: a path is
  the file's place inside the compact ZIP, and a file that is not inside is marked "not in this compact ZIP",
  with the name of the full ZIP that holds it. The two files of the hand-over stay as they are: the summary page
  is the same with and without `--compact`. Give the compact ZIP as a third file, say what it leaves out, and
  say that the full ZIP holds everything. Without `--compact`, a compact ZIP of an earlier run is removed, since
  its page would be an older one. `--compact` cannot be given with `--no-zip`.
- **Your home folder.** The page, `index.md` and the copies of the log and the notes in the ZIP write the home
  folder as `~` and a script's full path as `cartoagent_lite/<name>.py`. The files of the steps are as the
  scripts wrote them: a settings file may still hold a full path.
- **File names.** When a file of a step folder has the same name as a file elsewhere in the session, every file
  of that step folder gets the folder's name in front inside the ZIP (`02-overlay/map.png` becomes
  `02-overlay/02-overlay.map.png`), so no two files download under one name. The files on disk keep their names.
- A figure made by code of your own is in the page only when a run logged it (see *A script of your own*
  above). Put such files into a step folder; they are in the ZIP either way.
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
