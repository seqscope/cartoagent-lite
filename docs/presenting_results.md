# Presenting results in order

This page is for the agent. It says how to keep the results of an analysis in order, on disk and in the chat, and
how to hand them over: the user's request is saved at the start, and every session ends with a summary page to
read, a record page beside it, and one ZIP with everything. It holds for every skill.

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
  for: the record page lists it under "Main figures" and keeps it large. Working material is what you made on the way
  (an overview to find a field, a trial picture): the record page shows it folded and makes it small first. A script
  that knows what it makes sets the role itself (a comparison grid is a result, an overview is working
  material), so give `--role` only to change that. Without any mark the page decides: a step whose figure has a
  caption file is a result; a step with pictures made by a script of your own without a caption file is working
  material (folded, left out of "Main figures", and made small first when the page is too large). So a final
  figure from a script of your own needs `--role result` or a caption file beside it (`<name>.caption.md`).
  A step of a lite script without a mark and without a caption (a map) is shown open and kept large. The role
  does not put a figure on the summary page: that page shows the figures that `notes.md` names.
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
  steps on the record page, and in a fold of its own those named only in other steps (candidates, overviews,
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
  folders. Name the one file you are talking about. Everything else is handed over in the files below.

## At the start: the request

Before the first step, save the user's request word for word as `<results folder>/request.md`. Copy it as
written; do not correct, shorten or summarize it. When the user adds to the request later, add the new words
below, under a line that says when. The summary page shows the request in a fold "The request, as written", the
record page shows it first, and it goes into both ZIPs (with the home folder written as `~`). When there is no
`request.md`, `report.py` warns. If you write it after the fact, say so in its first line.

## At the end: the pages and the ZIP

Every session ends with the same files: a summary page to read, a record page beside it, and one ZIP with
everything. The user is handed the summary page and the ZIP; the record page lies beside the summary page and is
also inside the ZIP. A compact ZIP is added only when the user wants to share or host the results (`--compact`,
below).

Write your judgement into `<results folder>/notes.md`, then build:

```bash
python3 cartoagent_lite/report.py results
```

### What the two pages show

`<name>-summary.html`, the summary page, is for a scientist who was not in the session: what was asked, what
was found, how sure it is, and what to ask next. From top to bottom:

1. **The summary.** A short line above the headline (`Kicker:`), the headline (the question that was asked), one
   sentence on what was compared with what (`Standfirst:`), and the answer in one short paragraph, with its key
   phrases in the accent colour. Below it a strip with one row per finding (or per claim that was checked), with
   its tags and one sentence, each linked to the finding; then the key counts and the source (a citation or a
   link).
2. **The introduction.** "The question", "The approach" and "What follows"; then two folds, "Terms used on this
   page" and "The request, as written".
3. **An overview figure**, only when the notes give one.
4. **The findings.** Each with its number in the margin, a heading that states the result, its tags (and the
   claim that was checked, when there is one), two to four sentences, one figure at full width on a white plate
   (a click enlarges it; "Actual size" shows it pixel for pixel), the line of what to look at, and a fold
   "Details".
5. **Look for yourself**, when the notes give it: pictures to switch between (one set at a time, all of them, or
   two side by side), a table to sort and filter, and "More figures", each in a fold under a readable title.
6. **What these results do not show.**
7. **Next steps**: each a prompt in a box with a Copy button, and one line on what it would establish.
8. One quiet line with a link to the record page and the name of the ZIP.

`<name>-record.html`, the record page, is quieter: the request; the Datasets (folded when there are more than
three; those of the main figures first, those named only in other steps in a fold of their own); the rules
applied; then the steps, with a list of the main figures and a contents list, and every step in the order of its
number with its title, what was run, your note, the figures that the summary page does not show, the first rows of
its small tables, its files with their paths inside the ZIP, and its command lines in a fold. Working steps are
folded. A figure that the summary page shows is not put in twice: its step names it with a link to the summary
page. After the steps come the other sections of the notes (such as "Not verified"), the runs that failed, and
"About this page": what was done to keep the page under its size, the files left out of the ZIP, and the steps
whose script is missing.

Both pages:

- Each is one file that holds everything it shows: its style, its script and its pictures. It loads nothing from
  the network. The only links lead to a place on the page, to the other page, or to an `https://` address that
  the notes or a caption give. A file is named by its path inside the ZIP, as plain text.
- The summary page links to the record page by its file name, so the two must stay in one folder, as they are in
  the ZIP.
- A button switches between a light and a dark look. The first look follows the computer's setting, the choice
  is kept, and the link to the other page carries it; `?theme=dark` or `?theme=light` after the file name sets
  it. Figures stay on white in both.
- The script is the same for every session; you write none. With the script switched off the page is still
  complete: a fold opens on a click, a table is a table, and the switcher shows its first set. A page prints
  with every fold open.

### notes.md

`notes.md` is plain Markdown, read by its headings. Every part is optional; a part that is missing is left off
the page, and a warning says which parts a reader will miss. `python3 cartoagent_lite/report.py --help` gives
the same list in short.

````markdown
# Do microglia change state in the lesion core compared with the tissue around it?
Kicker: Microglia · mouse spinal cord · spatial transcriptomics
Standfirst: A comparison of the lesion core with the tissue 500 µm around it, in six sections of three animals.
Source: Preprint: <authors> <year>, "<title>", https://doi.org/<doi>

In all three animals, microglia in the lesion core **shifted toward a complement-rich state** while their number
was unchanged. Astrocytes around the core were **fewer, not more**, as had been expected.

## Key counts
- 6 | sections
- 3 | animals

## Introduction
### The question
The background a newcomer needs, then the questions that were asked.
### The approach
The data, then the steps taken, as prose.
### What follows
The story of the findings: Finding 1 ..., Finding 2 ...

## Terms
- **Program**: a group of genes found together in the same small spots of tissue.

## Overview
Title: Where the programs lie
Figure: 03-overview/overview.png
One line under the figure.

## Findings
### Microglia shift toward a complement-rich state without a change in number
Tags: Holds in part; Suggestive (three animals)
Claim: Inflammatory microglia increase in the lesion
Glance: Microglia changed in state, not in number.
Figure: 05-fields/microglia.fields.png
Crop: 0-0.55
Look: #22d3ee cyan = the complement-rich program; grey = the rest.
Two to four sentences.
#### Details
- Numbers and source tables, shown in a fold.

## Look for yourself
### Fields: One field per section
Folder: 05-fields/microglia.fields.panels | Microglial programs
Groups: core, rim
Legend: cyan = the complement-rich program
One line under it.
### Table: Programs that differ
File: 06-tables/programs_that_differ.tsv
Columns: program=Program, name=Draft name, log2fc=log2 fold
Sort: -log2fc
One line under it.
### More figures
- 04-abundance/abundance.png | Share of each program per section | Core against rim, every program.

## Limits
- **Sample size.** Three animals; the q values treat sections as independent.

## Next steps
1. Settles: whether the shift depends on the age of the lesion.
   Prompt: Repeat the core against rim comparison on the sections taken at 7 and 28 days.

## Rules applied
- Normal samples only (the user's request): left out 41 Datasets.
- At least 3 technologies for a tissue (a default; state another number to change it): left out 6 Datasets.
- The same genes on every panel (always kept): left out 2 technologies.

## Step 4
What this step did and found.

## Not verified
- What was not checked, what is a draft, what not to trust.
````

How each part is read:

- **The headline** is the first `# ` line (`--title` wins). The lines `Kicker:`, `Standfirst:` and `Source:`
  follow it, one line each; a bare `https://` address in the source is a link. **The answer** is the text before
  the first `## ` heading; `**bold**` sets a phrase in the accent colour.
- **`## Key counts`**: one line per count, `- <number> | <what>`.
- **`## Introduction`** holds `### The question`, `### The approach` and `### What follows`. "Finding 2" in any
  text of the summary page becomes a link to that finding.
- **`## Terms`** (also "Terms used on this page"): `- **Term**: what it means`.
- **`## Overview`**: `Figure: <path>`, an optional `Title:`, a line of caption. It is a figure only.
- **`## Findings`**: one `### ` heading per finding. Under it, each optional: `Tags:`, `Claim:`, `Glance:` (the
  sentence for the strip; without it the heading is used), `Figure:` (a path inside the results folder),
  `Crop:` (the part of the figure's width to show, two numbers from 0 to 1; a click opens the whole figure) and
  `Look:` (what to look at, or the legend). Then the text, and `#### Details` for the fold. When any finding has
  a `Claim:`, the strip is titled "The claims, at a glance", else "The findings, at a glance".
- **Tags** are separated by `;`, and a note in brackets at the end of one is shown beside the tags. The words
  (in any case) `Holds`, `Holds in part`, `Runs the other way`, `Cannot be checked` and `New` or `Not in the
  study` are verdicts; `Solid`, `Suggestive` and `Exploratory` are strengths (three dots, filled 3, 2 or 1). Any
  other text is a plain outlined tag. When no finding has a verdict, the strength tags carry the colour. A
  colour is never shown without its word.
- **Legends**: in a `Look:` or `Legend:` line, a colour written as `#hex` in front of an entry
  (`#22d3ee cyan = ...`) draws a small patch of that colour; a colour word alone draws none.
- **`## Look for yourself`** holds three kinds of part:
  - `### Fields: <title>` (also `Switcher:`, `Figure switcher:` or `Pictures:`): one line
    `Folder: <folder> | <name of the set>` per set of pictures; `Groups:` with parts of the file names that put
    the pictures into rows (such as `control, treated`); `Legend:` for every set, or `Legend[<name of a set>]:`
    for one; a line of caption. A picture is named from its file name. A set shows at most 60 pictures.
  - `### Table: <title>`: `File:` (a `.tsv` or `.csv` in the results folder), `Columns:` (which columns, as
    `column=Label`), `Sort:` (a column; `-` in front for the largest first; without it the rows stay in the order
    of the file), a line of caption. The page holds at most 500 rows, and at most 14 columns when `Columns:` is
    not given.
  - `### More figures`: one line per figure, `- <path> | <title> | <one line on what it shows>`.
- **`## Limits`** (also "What these results do not show"): a list, or a text.
- **`## Next steps`**: a numbered list. Each item is what the step would establish (a leading `Settles:` is
  set as a small label), then a line `Prompt: <the prompt>`, or `Prompt:` with a fenced block on the lines below
  it for a long prompt.
- **For the record page**: `## Rules applied` (below), a `## Step N` for every step, and any other `## ` heading,
  shown after the steps. `## Step N` is shown with step N: a few sentences on what the step did and found (the
  script prints which steps have none). A `## Step N` for a step that the log does not have is shown after the
  steps under a heading that says so, with a warning. The script only lays the pages out; the words are yours.
- **Notes in the earlier form**, without `## Findings`, still build: the summary page then shows the headline,
  the text before the first `## ` heading as the answer, and the link to the record page; every figure is on the
  record page. One warning names the parts that are missing.

### How to write it

The skill `present-results` holds the full rules; in short:

- Write as the Results section and the abstract of a good paper: plain scientific English, connected sentences,
  the past tense for what was observed, "we" where it is natural, the biology as the subject. One or two numbers
  per sentence; "in four of the five donors", not "4/5 donors".
- No tally of verdicts as prose ("Of five claims tested, two hold, one holds in part ..."): the strip shows it.
  No telegraphic fragments, no step numbers, file names, model ids or other codes in the running text, no "the
  dataset" or "the model" before saying which, no procedure where a result should be, no stacked hedges.
- The headline is the question. The introduction says what was asked, what was done and what story follows, for
  a reader who was not in the session. Define the terms a biologist outside the group would not know.
- Three to six findings, each with a heading that states the result and one figure that shows it. Negative
  results are findings. Strength comes from independent donors, animals or sections, not from small p values
  over units that are not independent. Check every statement of absence and every "most", "every" or "never"
  against the tables.
- Limits say what the results do not show, and once that names written by the agent are drafts no one has
  reviewed. Next steps are prompts the reader can paste, each with what it would establish.
- The codes, ids and full numbers belong in `#### Details` and in the `## Step N` notes of the record page.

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
not the Datasets; a rule that left out none still gets its line. The record page shows the list as a block of
its own, after the Datasets and above the steps. When the survey wrote a table `rules_applied.tsv` in its step
folder, take the counts from it, but not the kind: the table says where each value was set (the settings file,
an option, a file of the user's), so a rule that the user stated with the value of a default reads as a default
there. Until you write the section, the page shows that table in its place. After a survey or a comparison
figure, `report.py` prints one line when the section is missing; the page is written all the same. The script
also takes a heading that reads "Rules" or "Applied rules", or one with more `#` signs, and its text runs to the
next `## ` heading.

### What report.py writes and prints

| File | What it is |
| --- | --- |
| `<name>-summary.html` | The summary page (above). One file that opens without a network. |
| `<name>-record.html` | The record page (above). It must stay beside the summary page. |
| `<name>-results.zip` | All the results under one top folder `<name>-results/`: the summary page, the record page, `index.md`, `results.log.jsonl`, `notes.md`, `request.md`, `MANIFEST.tsv` (every file with its size and step, and the files left out), then the step folders in order. |
| `<name>-compact.zip` | Only with `--compact` (below). |
| `index.html` | A copy of the summary page under its old name. Not in the ZIP. Do not hand it over. Not written when the results folder holds an `index.html` that `report.py` did not write: that file is left as it is, goes into the ZIP, and a warning says so (the same for `index.md`). |
| `index.md` | The same words as Markdown, for reading in a terminal. |

The script prints, in this order: `summary page:`, `record page:` and `full results:` with the full path, the
size and the number of figures inside; `compact results:` with `--compact`; `also written:`; then one line:
"Hand over the summary page and the ZIP, by these full paths. The summary page links to the record page, which
must stay in the same folder (both pages are also inside the ZIP). Nothing was uploaded." After it come `note:`
lines (what was done for the size, files left out) and `warning:` lines.

The options:

| Option | What it does |
| --- | --- |
| `RESULTS` | The results folder that holds `results.log.jsonl` (default `results`). |
| `--title TEXT` | The headline of the pages (default: the first `# ` line of the notes, else the folder's name). |
| `--notes FILE` | Another notes file (default `<RESULTS>/notes.md`). |
| `--name NAME` | The session name in front of `-summary.html`, `-record.html` and `-results.zip`. |
| `--max-mb N` | The summary page stays under this size (default 20). |
| `--record-mb N` | The record page stays under this size (default: the value of `--max-mb`). |
| `--no-zip` | Write the pages only, with paths from the results folder. |
| `--large-mb N` | A file above this size is left out of the ZIP and named (default 50). |
| `--include-large` | Put every file into the ZIP, also the large ones and those in working folders. |
| `--compact` | Also write `<name>-compact.zip` (below). Not with `--no-zip`. |
| `--compact-mb N` | With `--compact`: a file above this size is left out of the compact ZIP, a preview excepted (default 1.5). |

- `<name>` is the name of the results folder (with the folder above it when the folder is called `results`) and
  the date and minute of the first step, for example `kidney-20261203-1405`. Two sessions get the same name only
  when their results folders have the same name and their first steps began in the same minute; then give
  `--name NAME`. The script never overwrites a file of that name that it did not write: it stops (exit 2) with
  "The results folder already holds <file>, which report.py did not write: give another session name with
  --name."
- **The figures of the summary page** are those the notes name (`Figure:` of the overview and the findings, the
  pictures of the switchers, "More figures"). They go in at full quality within the size limit. The figures of
  the steps that the summary page does not use are on the record page.
- **Each figure once.** A step shows the figure, not its other forms: a preview of it (`figure_preview.png`), the
  bare picture beside `<name>.figure.png`, and the single panels of a comparison (the pictures in `out/` beside
  `figure.png`) are named in the step's list of files and are in the ZIP.
- **Size of the pages.** The summary page stays under 20 MB (`--max-mb N`) and the record page under the same
  (`--record-mb N`), whatever the figures weigh, and each uses the room it has. A picture with a side above 2000
  pixels, or a file above 1.5 MB, goes in reduced at first. On the summary page the figures of the findings stay
  the largest: the pictures of a switcher are made small first and then left out, and as the last resort the
  figures at the end are named and not shown. If the summary page had to drop a picture, the record page shows
  it. On the record page the main figures (those of result steps, and of steps without a mark) stay the largest
  (1400 pixels on the longer side), the working pictures (those of working steps, and pictures beside a figure,
  such as where its fields lie) are made small and then only named, and after that the main figures are made
  smaller step by step. A working picture keeps 600 pixels (where the axis numbers of an overview can still be
  read) until the main figures are down to 1200. Then the room that is left under the limit is given out: each
  main figure is made as large as its share allows, up to its own size (the file itself when it fits) and up to
  6000 pixels on the longer side; what is still left goes to the working pictures, up to 2000 pixels. So a page
  with few figures shows them whole, and a page with many ends close to the limit. Without the Python package
  Pillow no picture can be made smaller or larger: the working pictures are then only named. "About this page"
  at the end of the record page says what was done. `--max-mb 40` gives the figures more room when the user can
  open a larger page.
- **A very large figure.** A picture above 100 million pixels (10,000 × 10,000), or a large file that cannot be
  read, cannot be made smaller for the page. When the step holds another form of it, the page shows that form
  in its place: its preview (`figure_preview.png`), or the bare picture beside `<name>.figure.png`; of several,
  the largest that can be read. One line under it says what is shown, that the full picture is in the ZIP at the
  path above, and its size in pixels. Only a picture with no such form is named under its number and not shown.
  `report.py` prints one line for each case. `platform_panels.py draw` keeps `figure.png` under 100 million
  pixels by itself (`--max-megapixels`), so a new comparison figure is shown from its own file.
- **An unpacked ZIP.** Run on the folder of an unpacked results ZIP, `report.py` first gives the files that got
  their folder's name in front inside the ZIP back the names the log has (`MANIFEST.tsv` lists both), so that the
  pages show them again.
- **Labels.** On the record page a figure is labelled with its number and the title of its step, its path in
  small text below; in a step of several pictures, the pictures beside its figure are labelled with their file
  names. The full pictures are in the ZIP.
- **Words meant for you are not shown.** A line that a script wrote for the agent as an HTML comment
  (`<!-- ... -->`) in a caption or a text file is left off the page.
- **What the ZIP leaves out.** A file above 50 MB (`--large-mb N`) and every file inside a folder named `work`,
  `tiles`, `tmp`, `cache` or `punkst` (downloaded tiles, the working files of punkst). They are named on the
  record page and in `MANIFEST.tsv`, and the script prints how many there are. `--include-large` puts them in. A
  figure from such a folder that a page shows is marked "in the results folder only, not in the ZIP". A link to
  a file or a folder is always left out and named. Working files kept outside the results folder (`--work work`)
  are never in the ZIP.
- **A compact ZIP, to share or to host.** The full ZIP of a large session can be hundreds of MB, most of it
  full-size figures and single panels. When the user wants to send the results to others or to put them on a web
  page, run `report.py results --compact`. Beside the other files it writes `<name>-compact.zip`, under the top
  folder `<name>-compact/`: both pages, `index.md`, the notes, the request, the log, `MANIFEST.tsv`, every
  preview picture, and every other file up to 1.5 MB (`--compact-mb N`). Tables, captions, settings and spec
  files are as a rule that small and so are in. It leaves out the single panels of a figure (the pictures in
  `out/` beside `figure.png`) and every larger file, whatever its kind: a full-size figure whose preview is
  inside, and also a table above the size. Its `MANIFEST.tsv` lists each file that was left out, with its size,
  the reason and its path inside the full ZIP (there a file name can have its folder's name in front). Its pages
  are written for it: a path is the file's place inside the compact ZIP, and a file that is not inside is marked
  "not in this compact ZIP". The files of the hand-over stay as they are: the pages in the results folder are the
  same with and without `--compact`. Since it holds both pages, it is larger than the pages alone. Give the
  compact ZIP as a further file, say what it leaves out, and say that the full ZIP holds everything. Without
  `--compact`, a compact ZIP of an earlier run is removed, since its pages would be older ones. `--compact`
  cannot be given with `--no-zip`.
- **Your home folder.** The pages, `index.md` and the copies of the log, the notes and the request in the ZIP
  write the home folder as `~` and a script's full path as `cartoagent_lite/<name>.py`. The files of the steps
  are as the scripts wrote them: a settings file may still hold a full path.
- **File names.** When a file of a step folder has the same name as a file elsewhere in the session, every file
  of that step folder gets the folder's name in front inside the ZIP (`02-overlay/map.png` becomes
  `02-overlay/02-overlay.map.png`), so no two files download under one name. The files on disk keep their names.
- A figure made by code of your own is on the pages only when a run logged it (see *A script of your own*
  above), or when the notes name it. Put such files into a step folder; they are in the ZIP either way.
- Run `report.py` again after a new step or a change of the notes: the pages are built anew, the same way for
  the same files. Nothing is uploaded.

### The warnings

`report.py` warns on screen (`warning: ...`) and never stops or cuts for them; `build()` also returns them under
`advice`. Read each, fix what it names in `notes.md` and run the script again, or tell the user why you left it.

- **The writing**, as advice: the answer is longer than about 110 words; there are more than 6 findings; the
  text of a finding is longer than about 90 words; the headline is longer than 120 characters; there is no
  headline, no answer, no introduction or one of its three parts is missing; there is no `request.md`; there is
  no `## Limits` or no `## Next steps`, or no next step has a `Prompt:` line; a headline, the heading of a
  finding, or a title under "Look for yourself" or "More figures" reads like a file name. A finding without a
  figure gets no warning.
- **Notes in the earlier form**: one warning names what is missing (`## Introduction`, `## Findings`,
  `## Limits`, `## Next steps`, `request.md`).
- **Files the notes name.** A figure that is not in the results folder, lies outside it, or is not a PNG, JPEG or
  GIF; a `Crop:` that is not two numbers from 0 to 1 (the whole figure is then shown); an overview without a
  `Figure:` line; a part of "Look for yourself" that is none of the three kinds; a switcher without a `Folder:`,
  a folder that is missing, outside the results folder or holds no picture, a folder of more than 60 pictures
  (the first 60 are shown), a `Legend[...]` that names no set; a table that is missing, outside the folder or
  cannot be read, a column of `Columns:` or `Sort:` that the file does not have. That part is left off (or
  shown in full, or in the order of the file), and the rest is built.
- **As before**: a note for a step that the log does not have; a page above its limit that holds no picture
  that could be left off; a step made by a script that is not in the ZIP; files the log lists that are no longer
  there; file names that are still shared inside the ZIP; a page that is not one file that opens anywhere; an
  `index.html` that `report.py` did not write.

Then, in the chat, in this order:

1. the summary page and the ZIP, each with its full path and size, handed over as the next section says; the
   record page lies beside the summary page and is also inside the ZIP;
2. the answer in two or three sentences, as on the page;
3. what not to trust, and plainly what was not verified.

Name no other file there, unless the user asks for one.

## How the user gets the files

The rule that never changes: **never upload or publish to an outside or hosted service, never commit, push or
open a pull request, unless the user said yes to that one thing.** Giving the user a private download inside the
product they are already talking to you in is not an upload: do it.

You often cannot tell which product you run in. So do this, in order, everywhere:

1. Build the files and check that the summary page, the record page and the ZIP exist and are not empty
   (`report.py` prints path and size).
2. If your tool has its own way to give a file to the user (attach a file to the chat, a download link the tool
   makes, a private file library of the user's own account in this product), use it for the summary page and the
   ZIP, in the same turn in which you made them, and for the record page too: the summary page links to it by
   its file name, so it works when both are downloaded into one folder. Give only a link that the tool returned to you. Where you can, check that
   it opens; say "checked" only when you did.
3. If there is no such way, or it failed, say so in one sentence and give the full paths. Never write a
   link you made up, and never present a path inside your sandbox as if the user could click it.
4. Then offer what needs the user's yes, and wait: for example committing the files to a branch and pushing
   it, or a private page in the product. Do nothing of the kind before the yes.

What is known about each product (read from the official pages on 2026-12-03; products change, so trust what
you see over this list):

| Where you run | How the user gets the files |
| --- | --- |
| On the user's own computer (a terminal, an editor, a desktop app working in a local folder) | The files are on their disk. Give the full paths. |
| Claude Code on the web (a cloud session) | The session's computer is not the user's, and it is cleared after a time without use. The official page describes three ways out: a pushed branch, a pull request, and `--teleport`, which brings the conversation and a pushed branch to a terminal, not loose files. All three need the user's yes here. It describes no download button for a file outside git. If the session shows the files you name as downloads, good: that is why the names are unique. Do not promise it. |
| ChatGPT with a sandbox (also ChatGPT Work on the web) | A file made in the chat can be reviewed and downloaded in the chat, and the product saves eligible files to the user's own Library (some accounts call it Space), from where they can be downloaded later. A sandbox link stops working after a time without use, so hand the files over at once and tell the user to download them now, or from the Library under "Generated". Whether an HTML file or a ZIP is kept in the Library is not stated: say what you saw. |
| Codex cloud | The official pages describe reviewing changed files and opening a pull request, and no download of a loose file. Follow steps 2 to 4. |
| Codex in a terminal or an editor | The files are in the working folder on the user's disk. Give the full paths. |

Not confirmed on that day: a download of loose files in Claude Code on the web and in Codex cloud; which file
types the ChatGPT Library keeps; how long a sandbox link lasts.

A user can ask for all of this in one paragraph:

> Save my request word for word as `request.md` in the results folder first. At the end, run `report.py` on the
> results folder and hand me the summary page (`<name>-summary.html`) to read, the record page beside it
> (`<name>-record.html`) and the ZIP (`<name>-results.zip`) with all results. Make them downloadable for me
> inside this product (attach them, or save them privately to my own file library here) and check that the
> downloads work before you give them. If you cannot, say so and give the full paths. Name no other
> files in the chat. Upload nothing to outside services, publish nothing, and commit nothing unless I say yes.
