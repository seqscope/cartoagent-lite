# Your first request

This page follows one real analysis from the line you type to the two files you keep. The question: are three
structures of the normal human kidney seen on two technologies, Xenium and Visium HD? The agent answered it in two
[steps](../reference/glossary.md#step) and handed over a summary page and a ZIP.

Set up cartoagent-lite first: [Claude Code](claude-code.md), [ChatGPT and Codex](chatgpt.md), or
[another coding agent](other-agents.md).

!!! note "This is a middle-sized request"
    The analysis on this page took about seven minutes and reads two Datasets. If you want something smaller
    first, do the check request on your setup page, which has a known answer, or the
    [map example](../examples/map-genes.md), which took about two minutes. Come back here to see what a whole
    analysis looks like, from the request to the two files.

    Run as written: no. The run was asked in shorter words (shown under the request), and no person answered
    the agent's questions.

## 1. Type the request

```text title="Type this"
Compare Xenium and Visium HD on normal human kidney with cartoagent-lite. Show the glomerulus, the thick ascending limb and the collecting duct in one figure, with the same genes on both panels. Use the Datasets s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml and s3://cartostore/data/batch=2026_01/visiumhd-public-dataset-collection/visium-hd-human-kidney-ffpe-20260102/catalog.yaml.
```

The request says three things: the [Datasets](../reference/glossary.md#dataset), by their full addresses; what to
show (three structures, two technologies, one figure); and one rule that matters to you (the same genes on both
panels). [How to write a request](../ask/how-to-ask.md) explains each part.

The run on this page was asked in shorter words:

> Use cartoagent-lite. Compare Xenium and Visium HD on normal human kidney: glomerulus, thick ascending limb and
> collecting duct in one figure.

It named the tissue, the two technologies and the three structures, but not the two addresses, so the agent
looked the Datasets up in CartoStore itself and chose these two. Naming the addresses, as above, makes the agent
use exactly these two. The request above has not been run as written.

## 2. The agent says which defaults it will use

A [default](../reference/glossary.md#default) is a choice the agent makes where your request said nothing.
Before the work starts, the agent says in a few lines which defaults it will apply, and how to state another.
This run had no person to answer, so the agent wrote its defaults into its notes instead; in a session with you
it says them first. In this run they were:

- one Dataset per technology;
- one gene and one colour per structure, at most five genes.

Your request comes first; a default only fills a gap. If a default is not what you want, say so in plain words
and the agent changes it: [Your request comes first](../ask/rules-and-defaults.md).

## 3. Step 1: which genes both Datasets measure

The agent made a table of 14 candidate genes for the three structures and looked up which of them each Dataset
measures. This step is working material: it is folded on the summary page.

What it found:

- UMOD (thick ascending limb) and AQP2 (collecting duct) are measured in both Datasets.
- The usual genes of the glomerulus (NPHS2, NPHS1, PODXL, PTPRO) are not on the Xenium panel, so no figure could
  use them on both panels.
- The agent took PTGDS for the glomerulus instead. It is measured in both, and in two check pictures it lay on the
  same round bodies as NPHS2 in the Visium HD Dataset and as PDPN in the Xenium Dataset.

**What to check here.** PTGDS is the agent's choice, made from these two sections, not from a published marker
list. It is a draft until you accept it. An agent may stop at a point like this and ask you, because the choice is
a scientific one; this run went on and marked the choice as a draft.

## 4. Step 2: the figure

The agent showed the figure as soon as it was made, with its number, its title and a few sentences on what it
shows.

<figure markdown="span">
  ![Two panels of human kidney, Xenium on the left and Visium HD on the right, with magenta round bodies for PTGDS, yellow tubules for UMOD and cyan tubules for AQP2](../assets/start/kidney-xenium-visiumhd-figure.jpg)
  <figcaption>Figure 2 of the run: normal human kidney on Xenium (left) and Visium HD (right). Each dot is one
  molecule: PTGDS for the glomerulus (magenta), UMOD for the thick ascending limb (yellow) and AQP2 for the
  collecting duct (cyan). Every panel shows a field of 1500 x 1000 µm, and the scale bar is 200 µm. On Visium HD a
  record is a square of 2 µm, and its molecules are drawn at random places inside it. The fields were chosen by eye
  and are not registered to each other. PTGDS for the glomerulus is a draft choice (step 1).</figcaption>
</figure>

What the agent said of it, in short:

- glomerulus: clear on both (round bodies);
- thick ascending limb: clear on both;
- collecting duct: clear on Xenium, faint on Visium HD.

It also said what the figure cannot tell: with one section per technology, a difference between the technologies
cannot be told apart from a difference between the two samples or the two fields.

## 5. The two files

At the end the agent wrote its summary and a note for each step, then built the two files and handed them over:

| File | In this run | What it is |
|---|---|---|
| `<name>-summary.html` | 7.0 MB | the [summary page](../reference/glossary.md#summary-page): one file to open in a web browser |
| `<name>-results.zip` | 10.6 MB, 30 files | the [ZIP of all results](../reference/glossary.md#results-zip): every figure, table and settings file |

`<name>` is the name of the results folder and the date and minute of the first step. After the two files the
agent listed the steps, one line each, and then what not to trust and what was not checked.

In this run the whole analysis, from the first step to the two files, took about seven minutes.

## 6. Open the summary page

Open the summary page in a web browser. It is one file: every figure is inside it, and it opens without a
network. This is the top of the page of this run:

<figure markdown="span">
  ![The top of the summary page: the title, a Summary section with five lines, a Rules applied section with six lines, a box of main figures, the two Dataset addresses and a contents list](../assets/start/summary-page-top.jpg)
  <figcaption>The top of the summary page of this run. Below it come the steps in the order of their numbers, each
  with its figures, captions, first rows of tables and the commands that were run, and at the end the list "Not
  verified".</figcaption>
</figure>

From the top:

- **Summary**: the answer, one line per structure, each with the step that shows it.
- **Rules applied**: each rule that decided which Datasets were used, whether it was your request, a default or a
  rule that is always kept, and how many Datasets it left out. See
  [Rules applied](../reference/glossary.md#rules-applied).
- **Main figures**: links to the figures you came for. Working steps are folded below their title.
- **Datasets**: the addresses of the Datasets of the main figures.
- **Contents**, then the steps, then **Not verified**.

## 7. What to check

Before you use a result, read three parts of the page again:

1. **Rules applied.** Is every line marked "the user's request" what you meant? In this run, "Normal human
   kidney" left out four Datasets of IgA nephropathy or cancer and one rhesus Dataset, and "Xenium and Visium HD
   only" left out two Datasets of a third technology.
2. **Drafts.** A gene chosen for a structure, and any name the agent gives to a factor, a cluster or a region, is a
   [draft](../reference/glossary.md#draft-name) until you approve it in your own words.
3. **Not verified.** In this run, among others: PTGDS as a glomerulus gene rests on what was seen in these two
   sections; AQP2 also marks the connecting tubule, and UMOD also reaches the early distal convoluted tubule; and
   the counts of molecules describe the two fields, not the sensitivity of a technology.

[What you get back](../ask/results.md) says more about the two files and about what not to trust.

## Getting the two files where you work

| Where the agent runs | How the two files reach you |
|---|---|
| On your own computer (a terminal, an editor, a desktop app working in a local folder) | They are on your disk. The agent gives the two full paths. |
| Claude Code on the web | No download of a loose file is described. The ways out are a pushed branch, a pull request or `--teleport`, and each needs your yes. See [Set up in Claude Code](claude-code.md#how-the-results-reach-you). |
| Codex cloud | No download of a loose file is described; a pull request needs your yes. See [Set up in ChatGPT and Codex](chatgpt.md#how-the-results-reach-you). |
| ChatGPT with a sandbox (cartoagent-lite has not been shown to run there) | A file made in the chat can be downloaded in the chat at once, or later from your Library under "Generated". A sandbox link stops working after a time without use. |

In a cloud session or a chat sandbox, the files are on a computer that is cleared after a time without use:
download them as soon as they are handed over.

You can ask for all of this at the start of any analysis. Add this paragraph to your request:

```text title="Type this as part of a request"
At the end, build the summary page and the ZIP of all results as the skill present-results says, and hand me exactly these two files. Make both downloadable for me inside this product (attach them, or save them privately to my own file library here) and check that the downloads work before you give them. If you cannot, say so and give the two full paths. Name no other files in the chat. Upload nothing to outside services, publish nothing, and commit nothing unless I say yes.
```

## Next

- [How to write a request](../ask/how-to-ask.md)
- [Your request comes first](../ask/rules-and-defaults.md)
- [The same regions on several technologies](../examples/cross-platform.md): this kind of analysis in more depth
