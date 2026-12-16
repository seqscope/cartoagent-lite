---
name: present-results
description: >
  Keep the results of an analysis of more than one step in order and hand them over: a summary page that answers
  the question for a reader who was not there, a record page of every step, and one ZIP with everything. Load it
  before the first step of any analysis that runs two or more scripts. Use for "analyse this region", "run the
  analysis", "show me the results", "summarize what you found", "make a report of this session", "give me the
  files".
---

<!-- This file is kept in cartoagent-lite (skills/present-results/). It is a lite-only skill: the installed
     cartoagent package has its own rules for Runbooks and Reports. -->

# Present results in order

Use this for every analysis of more than one step, together with the skill that does the analysis. It says what
to save at the start, where the files go, how to show them in the chat, how to write the page at the end, and how
to hand it over. The full description is `docs/presenting_results.md` of the cartoagent-lite folder (`$LITE`
below); read it when a case here is not clear. How to make a figure (a lite script, a starter plot, or a plot of
your own, in one style) is in `reference/plots.md` beside this file.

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

## 0 · At the start: save the request

Before the first step, save the user's request word for word as `results/request.md` (the results folder of
the session). Copy it as written: do not correct, shorten or summarize it. When the user adds to it later, add
the new words below, under a line that says when. The summary page shows it in a fold "The request, as
written", the record page shows it first, and it goes into the ZIP. If the request was not saved and you write
it afterwards, say so in its first line.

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
  find a field, a trial picture). The record page lists results under "Main figures" and folds working steps. A
  script that knows what it makes sets the role itself; without a mark, a step whose figure has a caption file
  is a result, and a step with pictures from a script of your own without a caption is working material (folded
  and made small first). Give a final figure of your own script `--role result` or a caption file. The summary
  page shows only the figures that `notes.md` names (section 6).
- To add to a step or draw it again, give `--out-dir results/<NN>-<NAME>` (the step's own folder) and no
  `--step`: the run keeps that step's number and title, and the figure stays with its note. A result made by
  another command (a comparison grid from a spec in the gene table's folder) gets a step of its own there; better,
  give it `--out-dir results --step NAME`.
- A script of your own that makes a step is saved inside the results folder (for example `results/scripts/`),
  never in `work/`: working folders are not in the ZIP, and `report.py` warns when a step's script is missing.
  End it with `sys.exit(session_log.run(main, "what it makes"))` (`session_log` is in `$LITE/cartoagent_lite/`),
  so that it takes `--step`, `--title` and `--role` and its run is logged like any other.
- A few scripts already had `--step` or `--title` for something else (`dotplot.py`, `sample_views.py windows`,
  `sections.py detect` and `points`, `bookmark_file.py script download`). There, write `--session-step` and
  `--session-title`, which work on every script (as does `--session-role`).
- A run that fails is not a step: run the step again, it gets the same number. If the failed run had written
  files, they are kept apart in `results/failed-<NN>-<NAME>/` (with `--step`), or marked as written by a run that
  failed (without `--step`). Do not use them as results.

## 2 · One figure at a time

- Look at each figure as soon as it is made. If you cannot view images, say so and give the path.
- Show it with its number and title ("Figure <step>.1, DAPI and cell outlines") and one or two sentences on what
  it shows. Never send several pictures in one batch without labels.
- Give the one or two caveats that change how the figure is read. The rest are in the caption file beside it.

## 3 · Keep the chat short

- Do not paste long tables or long lists of caveats. Give the path of the table and the few rows that matter.
- Give every path in full, from the root, and only of files that exist: list the folder before you name a file.
- Do not list the files of a step. Many carry the same name in different step folders. Name the one file you are
  talking about; everything else is handed over at the end.
- Do not write a path as a link unless your tool gave you that link.

## 4 · Stop when a step needs the user's eye

A region to pick, a name to approve, a figure that may be wrong: show it, ask, and wait. Names of factors, clusters
and regions are drafts until the user approves them.

## 5 · How to write the page

The summary page is for a scientist who was not in the session. They read the headline and the answer, perhaps
the strip of findings, and then choose the next prompt. Write for that reader. Conciseness wins over
completeness: what does not change the answer goes into a fold ("Details") or onto the record page.

**The voice.** Write as the Results section and the abstract of a good paper: plain scientific English, connected
sentences, the past tense for what was observed, "we" where it is natural, and the biology as the subject of the
sentence ("Microglia shifted toward ...", not "The analysis of step 8 showed ..."). One or two numbers per
sentence. Write "in four of the five donors", not "4/5 donors".

**What not to write.**

- A tally of verdicts as prose. The user's own example of what not to write: "Of five claims tested, two hold,
  one holds in part, one runs the other way, and one cannot be checked with this dataset." The strip at the top
  already shows the verdicts; the answer says what the biology is.
- Telegraphic fragments ("Same number, 28 genes shifted"). Write full sentences.
- Codes and internal labels in running text: step numbers, file names, model ids, factor ids, mode names, column
  names. Say what a thing is ("a complement-rich microglial program"), and keep its code for the Details fold.
- "the preprint", "the dataset", "the model" before you have said which one.
- The procedure where a result should be ("We ran a test of abundance and then plotted ..."). The approach has
  its own place in the introduction.
- Stacked hedges ("may possibly suggest a potential trend"). Say once how strong the evidence is.

**Before and after.** A note written during the session, and the same result written for the page:

> Before: Abundance test done. No loss of neuron clusters (q = 0.88, 0.23); microglia flat (4.26% vs 4.36%);
> `<k>:<DraftName>` up (log2FC = +1.2), endothelial cluster down (log2FC = -1.32, q = 5.5e-4). See step 6.

> After: We found no reduction of any neuronal program or cell cluster in dementia. The proportion of microglia
> was similar in the two groups (4.3% and 4.4%), but within them a complement-rich program was about twice as
> abundant in dementia. A capillary endothelial program decreased from 3.2% to 0.5% of transcripts.

**Choosing the findings.** Three to six findings, each one result that can stand alone, with a heading that
states the result ("Microglia shift toward a complement-rich state without a change in number"), not a topic
("Microglia") and never a file name. Order them as the story goes, and say that story in "What follows".

- **Negative results are findings.** "No neuronal program was reduced" is a result, when it was tested.
- **Strength comes from independent units:** donors, animals, samples, sections from different blocks. A small
  p value over thousands of pixels or over sections of one donor is not strong evidence; say what the unit was.
- **Check before you write** every statement of absence ("no program was reduced") and every quantifier ("most",
  "every", "never", "all donors") against the tables. If you cannot check it, do not write it.
- **Tag each finding honestly.** When the session checked claims (of a paper, of the user), give each finding
  a `Claim:` line and a verdict: `Holds`, `Holds in part`, `Runs the other way`, `Cannot be checked`, or
  `Not in the study` (`New`) for a result no claim made. Give every finding a strength: `Solid` (holds across
  independent units, by more than one measure), `Suggestive` (consistent, but few units or one measure),
  `Exploratory` (seen, not tested); a claim that cannot be checked needs none. Any other short tag is shown plainly; use it for a second set of your own
  (a direction, a region). A note in brackets goes beside the tags: `Solid (for "no loss")`.
- A claim that cannot be checked with these data is still a finding: say in two sentences why not.

**The introduction**, in three parts, for the reader who was not there:

- **The question**: the background a newcomer needs (the tissue, the disease, the study being checked, in a few
  sentences), then the questions that were asked, restated faithfully from `request.md`.
- **The approach**: the data first (which Datasets, how many samples and donors, the platform and what it
  measures), then the steps taken, as prose, in the order of the reasoning, not of the step numbers.
- **What follows**: the story of the findings in a few sentences, naming them ("Finding 2" becomes a link).

**Terms.** List every word on the page that a biologist outside the group would not know (program, cell
cluster, share, q, a box or window you placed), each with one sentence. They are shown in a fold.

**Limits.** What the results do not show: the number of independent units, what was not checked, units that are
not independent, a difference in tissue make-up, genes missing from the panel. Say here, once, that names
written by you are drafts that no one has reviewed. Put here also what was not verified.

**Next steps.** Two to four prompts the researcher could paste as they are, each with one line on what it would
establish ("Settles: whether the difference is tissue make-up"). A good prompt names what to run and what to
show; a prompt that needs the user's decision says so.

**Lengths.** These are advice: `report.py` prints a warning, never cuts and never stops.

| Part | Advice |
| --- | --- |
| Headline | the question, under 120 characters; the rest goes into `Standfirst:` |
| Answer | one paragraph, about 110 words or fewer |
| Findings | at most 6; join those that belong together, or move some to "More figures" |
| Text of a finding | two to four sentences, about 90 words; the rest under `#### Details` |
| Headings and figure titles | words that state a result or say what is shown, never a file name |

A finding without a figure is fine. A missing introduction, request, limits or next steps gets a warning.

## 6 · Choosing the figure for a finding

- **One figure that shows the claim**, at full width. Choose the figure in which a reader sees the result at
  once; put the others under "More figures" or leave them on the record page.
- **A figure of many panels**: when only some panels carry the claim, show that slice with `Crop:` (a part of
  the figure's width, from 0 to 1, such as `0-0.55`); a click opens the whole figure. Better still, make a
  figure of one panel when only one matters (`reference/plots.md`).
- **A `Look:` line** says what to look at, or gives the legend. A colour in front (`#22d3ee cyan = <program>;
  grey = the rest`) draws a small patch; a colour word alone draws none.
- **Many comparable units** (one field per donor, one panel per sample): give them to a switcher under "Look
  for yourself" (`### Fields:`), one set per folder of pictures, with `Groups:` to put the pictures into rows
  (parts of the file names, such as `control, treated`). A picture is named by its file name without that
  part, so give the files names a reader understands. The finding then shows one figure that sums them up.
- **A table the reader will want to sort** (the programs that differ, with their numbers): `### Table:` with
  `Columns:` to pick and name the columns in the words of the page. The page shows every row of the file (the
  first 500): to show only some rows (those that differ), write a table that holds only them, in a step.
- **Every "More figures" entry has a readable title** and one line on what it shows:
  `- <path> | Share of each program per section | Control against treated, the 16 smallest q values.`
- All paths are inside the results folder. A missing file, a path outside the folder, or a file that is not a
  PNG, JPEG or GIF is left off with a warning; the rest is built.

## 7 · At the end: write notes.md, then build

Write `results/notes.md` in this form. Each part has a short example; replace it. Only the parts you need: a
part that is missing is left off the page (and a warning says which parts a reader will miss).

````markdown
# Do microglia change state in the lesion core compared with the tissue around it?
Kicker: Microglia · mouse spinal cord · spatial transcriptomics
Standfirst: A comparison of the lesion core with the tissue 500 µm around it, in six sections of three animals.
Source: Preprint: <authors> <year>, "<title>", https://doi.org/<doi>

In all three animals, microglia in the lesion core **shifted toward a complement-rich state** while their number
was unchanged. Astrocytes around the core were **fewer, not more**, as had been expected. Whether the shift
depends on the age of the lesion could not be examined, because all sections were taken at one time point.

## Key counts
- 6 | sections
- 3 | animals
- 480 | genes

## Introduction
### The question
<Background a newcomer needs, in a few sentences.> We asked whether microglia in the lesion core differ in
state or in number from those around it, and which genes mark the difference.
### The approach
We analysed <platform> data from six sections of three animals; the assay measures 480 genes and records where
each molecule lies. We described the tissue by gene programs fitted from the molecules, compared their share
between the core and the rim in each animal, and then looked at matched fields of both.
### What follows
Finding 1 describes the shift of microglial state, and Finding 2 the loss of astrocytes around the core.

## Terms
- **Program**: a group of genes found together in the same small spots of tissue.
- **Share**: the percentage of all RNA molecules in a region that belong to one program.

## Overview
Title: Where the programs lie
Figure: 03-overview/overview.png
All programs in their colours on one section; the lesion core is outlined.

## Findings
### Microglia shift toward a complement-rich state without a change in number
Tags: Holds in part; Suggestive (three animals)
Claim: Inflammatory microglia increase in the lesion
Glance: Microglia changed in state, not in number.
Figure: 05-fields/microglia.fields.png
Crop: 0-0.55
Look: #22d3ee cyan = the complement-rich program; #f59e0b amber = the resting program; grey = the rest.
The share of microglia was similar in the core and the rim (**4.3% and 4.4%**). Within them, however, a
complement-rich program was about twice as abundant in the core, in all three animals.
#### Details
- Complement-rich program: 1.0% in the rim, 2.3% in the core (medians of the animals).
- Source table: `06-tables/microglia_by_animal.tsv`.

## Look for yourself
### Fields: One field per section
Folder: 05-fields/microglia.fields.panels | Microglial programs
Groups: core, rim
Legend: cyan = the complement-rich program; amber = the resting program
One 500 µm field of each section.
### Table: Programs that differ
File: 06-tables/programs_that_differ.tsv
Columns: program=Program, name=Draft name, rim_pct=Rim %, core_pct=Core %, log2fc=log2 fold
Sort: -log2fc
Programs with q below 0.05. Names are drafts that no one has reviewed.
### More figures
- 04-abundance/abundance.png | Share of each program per section | Core against rim, every program.

## Limits
- **Sample size.** Three animals; the q values treat sections as independent, which they are not.
- **Names.** The program names were written by the agent and have not been reviewed.

## Next steps
1. Settles: whether the shift depends on the age of the lesion.
   Prompt: Repeat the core against rim comparison on the sections taken at 7 and 28 days, one value per animal.

## Rules applied
- Normal samples only (the user's request): left out 41 Datasets.
- At least 3 technologies for a tissue (a default; state another number to change it): left out 6 Datasets.
- The same genes on every panel (always kept): left out 2 technologies.

## Step 4
What this step did and found, in a few sentences, with the numbers and codes a record needs.

## Not verified
- Anything else for the record page.
````

- The headline, the lines `Kicker:`, `Standfirst:` and `Source:`, the answer (`**bold**` is set in the accent
  colour: two or three key phrases), `## Key counts`, `## Introduction`, `## Terms`, `## Overview`,
  `## Findings`, `## Look for yourself`, `## Limits` and `## Next steps` make the summary page. `## Rules
  applied`, every `## Step N` and any other `## ` section go to the record page.
- Under a finding the lines `Tags:`, `Claim:`, `Glance:`, `Figure:`, `Crop:` and `Look:` are each optional.
  With a `Claim:` on any finding the strip at the top reads "The claims, at a glance". `Glance:` is the one
  full sentence of the strip; without it the heading is used.
- A prompt may be a fenced block on the lines below `Prompt:` when it is long.
- `## Step N`: a few sentences per step, for the record page. They are no longer the main text; the codes, ids
  and numbers that the summary page leaves out belong here.
- Notes without `## Findings` (the earlier form) still build, with a warning: the summary page then shows only
  the headline, the answer and a link to the record page.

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
figure, `report.py` prints one line when the section is missing; the page is written all the same.

Then build the files and read what the script prints:

```bash
python3 "$LITE/cartoagent_lite/report.py" results
```

- `results/<name>-summary.html`: the page to read. The question, the answer, the findings at a glance, the
  introduction, the findings with their figures, "Look for yourself", what the results do not show, and the
  next steps with a Copy button. It links to the record page.
- `results/<name>-record.html`: the record. The request, the Datasets, the rules applied, then every step in
  order with its note, the figures page one does not show, the first rows of its tables, its files and its
  commands; working steps folded; at the end what was done to keep the pages under their size.
- `results/<name>-results.zip`: all the results under one top folder, with both pages, `index.md`, `notes.md`,
  `request.md`, the log and `MANIFEST.tsv`, the list of every file with its size.
- Each page is one file with its pictures inside; it opens without a network, in a light or a dark look. The
  summary page links to the record page by its file name, so the two stay in one folder.
- `<name>` is the folder's name and the date and minute of the first step; `--name NAME` sets another.
- The summary page stays under 20 MB (`--max-mb N`), the record page under the same (`--record-mb N`). The
  figures of the findings stay the largest; pictures of a switcher and working pictures are made small first.
- Read every `warning:` line. Fix what it names in `notes.md` (a missing file, a heading that reads like a file
  name, a text that is too long) and run it again. Tell the user of a warning you leave.
- Files above 50 MB and working folders (`work`, `tiles`, `tmp`, `cache`, `punkst`) are left out of the ZIP and
  named; `--include-large` puts them in. Tell the user when files were left out.
- A compact ZIP, to share or to host: add `--compact` when the user wants to send the results to others or put
  them on a web page. It writes `results/<name>-compact.zip` with both pages, the notes, every preview picture
  and every other file up to 1.5 MB (`--compact-mb N`). Give it as a further file, say what it leaves out, and
  say that the full ZIP holds everything. Sharing or hosting it is still the user's step, or needs the user's yes.
- `index.html` (a copy of the summary page) and `index.md` are written too. Do not hand them over.
- Run it again after a new step or a change of the notes: the pages and ZIPs of the run before are replaced,
  also when `--name` changed. Nothing is uploaded.

## 8 · Hand the files over

Never upload or publish to an outside or hosted service, and never commit, push or open a pull request, unless
the user said yes to that one thing. A private download inside the product the user is talking to you in is not
an upload: do it. You often cannot tell which product you run in, so do this everywhere:

1. Check that the summary page, the record page and the ZIP exist and are not empty.
2. If your tool has its own way to give a file to the user (attach it to the chat, a download link the tool
   makes, the user's own private file library in this product), use it in the same turn for the summary page
   and the ZIP, and for the record page too, so that the link between the pages works after a download into one
   folder. Give only a link the tool returned. Where you can, check that it opens; say "checked" only when you
   did.
3. If there is no such way, or it failed, say so in one sentence and give the full paths. Never write a link
   you made up, and never present a path inside your sandbox as something the user can click.
4. Then offer what needs the user's yes (for example a branch with the files), and wait.

On the user's own computer the full paths are enough. In a cloud session or a chat sandbox the files are on a
computer that is cleared after a time without use: hand them over at once and say so.
`$LITE/docs/presenting_results.md` says what is known about each product.

Then, in the chat, in this order:

1. the summary page and the ZIP, each with its full path and size, and how the user gets them; the record page
   lies beside the summary page and is also inside the ZIP;
2. the answer in two or three sentences, as on the page;
3. what not to trust, and plainly what was not verified.

Name no other file, unless the user asks for one.
