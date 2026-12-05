# What you get back

While it works, the agent shows each figure as soon as it is made. At the end of an analysis of several steps it
hands over exactly two files: one page to view and one ZIP with everything. This page shows what is in them, using
a real run as the example: the request with two named technologies on human kidney
([the example](../examples/cross-platform.md)).

## In the chat, while the agent works

- **One figure at a time.** Each figure comes with its number and title ("Figure 2.1") and a sentence or two on
  what it shows, with the one or two caveats that change how you read it.
- **Short.** Long tables are not pasted into the chat. The agent gives the path of the table and the few rows that
  matter.
- **A stop when a step needs your eye.** A region to pick, a name to approve, a figure that may be wrong: the agent
  shows it, asks, and waits.

## At the end: the two files

| File | What it is |
|---|---|
| `<name>-summary.html` | The [summary page](../reference/glossary.md#summary-page). One file that you open in a web browser. Every figure is inside it, and it opens without a network. |
| `<name>-results.zip` | The [results ZIP](../reference/glossary.md#results-zip). All results under one top folder: the page, every step folder with its tables and figures at full size, and `MANIFEST.tsv`, the list of every file with its size. |

`<name>` is the name of the results folder and the date and minute of the first step, for example
`kidney-results-20261204-1520`. Both files are on the computer where the agent ran. On your own computer the
agent gives the two full paths. In a cloud session (Codex cloud, Claude Code on the web), it uses the product's
own way to give you a file, if there is one; [Your first request](../start/first-request.md#getting-the-two-files-where-you-work)
says how to get the files in each product.

The agent then lists the steps, one line each, and says what not to trust and what was not verified.

## The summary page, from top to bottom

<figure markdown="span">
  ![The top of a summary page: the title, a note that the figures are shown smaller than their files, the Summary with five lines, the Rules applied with six lines, a box Main figures, the two Datasets, and a folded Contents list](../assets/ask/summary-page-top.jpg)
  <figcaption>The top of the summary page of the human kidney run: the answer, the rules applied, the main
  figures, the Datasets and the contents. A screenshot of the page that the run made.</figcaption>
</figure>

1. **The title and one line** on how many steps there are, and that every path on the page is the file's place
   inside the ZIP. A note follows when figures are shown smaller than their files; the full pictures are in the
   ZIP.
2. **Summary.** The answer to what you asked, written by the agent: one line per question, or one line per set
   that was compared, each with the step that shows it.
3. **Rules applied.** When rules decided which Datasets were used: one line per rule, its kind (your request, a
   default, or always kept) and how many Datasets it left out.
   [Your request comes first](rules-and-defaults.md#the-list-rules-applied) explains how to read it.
4. **Main figures.** A link to each step whose figure you came for.
5. **Datasets.** The full addresses of the Datasets of the main figures. Datasets named only in other steps
   (candidates, overviews) follow in a fold.
6. **Contents.** The steps in order. A working step is marked "working material".
7. **The steps**, in the order of their numbers (below).
8. **Not verified.** At the end: what was not checked, what is a draft, and what not to trust.

## Numbered steps

Every script the agent runs writes into one results folder, and each run is a step with a number:
`01-genes/`, `02-figure/` and so on. A plain listing of the folder reads in the order of the work. A step that is
drawn again keeps its number, so a figure stays with its note.

<figure markdown="span">
  ![Two steps of a summary page: step 1, Candidate genes, with its note and three folded lines; step 2, the figure of two kidney panels, with its note, the figure and its caption](../assets/ask/summary-page-steps.jpg)
  <figcaption>The two steps of the same page. Step 1 is working material: its note is shown, and its five
  pictures, its texts and its commands are folded. Step 2 is the result: its note, the figure and the text of its
  caption file.</figcaption>
</figure>

Each step on the page has:

- its number and title, the script that made it, the time, and the folder of its files in the ZIP;
- the agent's note on the step: what it shows, in a few sentences;
- its figures, each with a number ("Figure 2.1"), and the caption under it;
- the first rows of its small tables;
- folded: the list of all its files and the commands that were run.

**Working material is folded.** A working step holds what the agent made on the way: an overview to find a field,
a trial picture, a crop to check a gene. You can open it with one click. On a large page these pictures are made
smaller first, so the main figures stay large.

**Commands.** The commands of each step are on the page and in the ZIP. A step made by a script the agent wrote
itself has that script saved in the results folder, so the step can be made again.

## Words to read with care

**Draft.** A name the agent gave to a factor, a cluster or a region, or a choice it made in your place (a gene, a
field), until you approve it in your own words. In the kidney run, the summary says: *Treat "glomerulus: PTGDS" as
a draft choice.* See [Draft name](../reference/glossary.md#draft-name).

**Not verified.** Something the agent did not check: a reference written from memory and not opened, a label of
the catalog that was not compared with the sample sheet, a judgement made by eye on a reduced picture. It may be
right; it has not been checked. The section "Not verified" at the end of the page lists these.

**Cannot tell.** A judgement that could not be made from the figure. In a figure that compares technologies, the
agent writes for every panel and region "seen: yes", "yes, faint", "no" or "cannot tell". "Cannot tell" is not
"no": the region may be there, but this picture does not show it clearly enough to say.

**What a figure does not show.** The captions say it: fields chosen by eye are not registered to each other, so
two panels never show the same piece of tissue; a ratio of molecule counts between two panels describes those two
fields, not the sensitivity of a platform; a halo or a blur is described as seen, with no cause.

## Ask for one more step or a redraw

Name the step or the figure by its number and say the one change:

```text title="Type this as a follow-up"
Draw step 2 again with the dots of AQP2 smaller in both panels. Keep everything else as it is.
```

```text title="Type this as a follow-up"
Add one more step: measure how far the molecules of UMOD and AQP2 lie beyond the outline of their tubules, on both technologies.
```

The second request asks for the skill [boundary-spread](../skills/boundary-spread.md). The page of the kidney run
describes a haze around the Visium HD tubules and says under "Not verified" that no spread was measured.

After a new step or a redraw, ask for the two files again. The agent writes its note for the new step and builds
the page and the ZIP anew:

```text title="Type this as a follow-up"
Update the notes for the new step and build the summary page and the ZIP again. Give me the two files.
```

## What the ZIP leaves out

Files above 50 MB, and working folders (downloaded tiles, the working files of [punkst](../reference/glossary.md#punkst)),
are left out of the ZIP. They are named on the page and in `MANIFEST.tsv`, and the agent tells you when files were
left out. A picture above 100 million pixels is not put into the page: the page names it, and the file is in the
ZIP. In the whole-catalog trial, the full-size figure of 13 brain panels was such a picture; the page showed its
preview.

The full rules for the page and the ZIP are in the skill [present-results](../skills/present-results.md) and in
[docs/presenting_results.md](https://github.com/seqscope/cartoagent-lite/blob/main/docs/presenting_results.md).
