# How to write a request

You ask for an analysis in plain words. A good request lets the agent start without guessing: it says which tool
to use, which data, what you want to see, and what to compare. This page shows how to write one, how to ask for a
change once you have a first result, and what the agent will ask you in return.

## Four things a request says

### 1. "Use cartoagent-lite"

Start the first request of a session with "Use cartoagent-lite", or name it somewhere in the first sentence.
A follow-up in the same session does not need it. The agent then reads
the instructions and the [skills](../skills/index.md) of cartoagent-lite before it starts. This matters most when
your agent has other tools for the same kind of work. For example, when cartoagent-lite sits inside a copy of its
sister package cartoagent, the agent follows cartoagent's instructions unless you ask for cartoagent-lite.

### 2. The Dataset, by its full address

Name the [Dataset](../reference/glossary.md#dataset) by its full catalog address: the text that starts with
`s3://` and ends with `catalog.yaml`. For example:

```text
s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml
```

A description such as "the IgA nephropathy kidney on Xenium" can fit several Datasets. CartoStore holds several
Datasets of one tissue on one platform, and some are copies of one section, or several
[Samples](../reference/glossary.md#sample) of one deposit. The address fits exactly one.

If you do not know the address yet, ask the agent to find it first. The skill
[find-datasets](../skills/find-datasets.md) searches CartoStore by words, tissue, platform, organism or disease,
and it opens a Dataset by its id, its address or its CartoScope link.

```text title="Type this"
Use cartoagent-lite. Find the Datasets of normal human kidney in CartoStore and list them with their platform and their full catalog address.
```

Then copy the address you want into your next request.

For a request about a whole tissue, such as "every technology of mouse brain", there is no single address: say
the tissue, the organism and what counts (normal samples only, or diseased samples too). The page
[Your request comes first](rules-and-defaults.md) shows how.

### 3. What you want to see

Say what the result should be: a map, a dot plot, a table, a figure that compares. Give what the figure needs:

- the genes, by their names (`PTPRC`, `CD3E`);
- the [model](../reference/glossary.md#model) of the Dataset, by its name (`t12-f24`), when the result is about
  factors;
- the part of the tissue: a [box](../reference/glossary.md#box) in µm, or regions you name ("the glomerulus, the
  thick ascending limb and the collecting duct");
- the layers to show together ("over the DAPI image and the cell outlines").

### 4. What to compare

When the question is a comparison, say both sides: two models, two regions, two technologies, a diseased sample
beside a normal one. Name each side as exactly as the Dataset: by its model name, its region name, its technology
or its address.

## Vague requests and better ones

| A vague request | What the agent has to guess | What to add |
|---|---|---|
| "Show me the kidney data." | Which Dataset, which part, which genes or factors, what kind of picture | The address, the genes or the model, a box, the kind of figure |
| "Draw some immune genes." | Which genes, in which Dataset, where in the section | The gene names, the address, a box in µm |
| "Compare Xenium and Visium HD." | Which tissue, which Datasets (one platform name can cover several technologies), which regions, which genes | The tissue, the two addresses, the regions you want to see |
| "Which platform is best?" | What "best" means; a figure of fields chosen by eye cannot rank platforms | The regions and genes to show side by side, and what you will judge by eye |
| "Analyse this region." | Which region, which question (what it is made of, which genes differ) | The region by name or box, and the question |

Two of these requests written out in full:

```text title="Type this"
Open the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml with cartoagent-lite. Tell me which models it has. Then draw the genes PTPRC and CD3E over the DAPI image and the cell outlines in the box x 900 to 1100 µm, y 4000 to 4200 µm.
```

```text title="Type this"
Use cartoagent-lite. Show the glomerulus, the thick ascending limb and the collecting duct of the human kidney on Xenium and on Visium HD in one figure, with the same genes on both panels. The Datasets are s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml and s3://cartostore/data/batch=2026_01/visiumhd-public-dataset-collection/visium-hd-human-kidney-ffpe-20260102/catalog.yaml.
```

The second one is worked through on the page
[The same regions on several technologies](../examples/cross-platform.md). The first one was not run as
written for this guide; a picture of the same box is the third one on the [home page](../index.md).

A short request still works. "Compare platforms on human colon" gave a figure of four technologies (it is the
third part of the same page). The agent then fills in every choice you did not make with a
[default](../reference/glossary.md#default), and lists them. Read [Your request comes first](rules-and-defaults.md)
to see which defaults there are and how to state your own rule.

## Ask for a change after the first result

The agent numbers its steps (step 1, step 2, ...) and its figures ("Figure 2.1"). Use these numbers when you ask
for a change, and ask for one change at a time:

```text title="Type this as a follow-up"
Draw step 2 again with the field moved 300 µm to the left in the Visium HD panel. Keep everything else as it is.
```

```text title="Type this as a follow-up"
Add one more step: the marker-gene dot plot of the model t12-f24 of the same Dataset.
```

A step drawn again keeps its number, so the figure stays with its note. When you are done, ask for the two files
again: the agent builds the summary page and the ZIP anew after a change (see [What you get back](results.md)).

To change a rule rather than one figure (more technologies, diseased samples too), say the rule in words, as
[Your request comes first](rules-and-defaults.md) shows.

## What the agent will ask you

The agent stops and asks when a choice is scientific or unclear and your request does not settle it: which
Dataset, which model, which region, which name. It gives the evidence and a recommendation, then waits for your
answer. It also stops when a step needs your eye: a region to pick, a name to approve, a figure that may be wrong.

**Names are drafts.** A name the agent gives to a factor, a cluster or a region is a
[draft](../reference/glossary.md#draft-name) until you approve it in your own words. The agent says so wherever it
shows the name. To approve a name, say which one and that you approve it.

**When you do not want to be asked.** For a long run that you will read at the end, say so in the request. The
whole-catalog example uses these sentences:

```text title="Type this as part of a request"
Run fully: do not ask me to confirm intermediate steps. Stop only when a choice changes the result and my rules do not settle it, and then give me the options.
```

The agent still lists, at the end, every choice it made in your place.

## Rules the agent always keeps

Some things the agent does not do, whatever the request says, unless you ask for that one thing:

- It reads public data only, without an account, and never asks you for a key.
- It uploads and publishes nothing: no hosted page, no shared document, no commit or push.
- It never signs in for you. Work in CartoScope happens only in your own browser, and before it uploads, renames
  or deletes ROIs, or saves a Bookmark online, it lists what will change and waits for your yes.

These come from the agent's instructions in the repository,
[AGENTS.md](https://github.com/seqscope/cartoagent-lite/blob/main/AGENTS.md).
