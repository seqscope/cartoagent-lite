# Words

The words this guide uses, each with one meaning. A word with a capital letter (Dataset, Sample, Catalog) is
written the same way in the skills and in what the agent tells you.

## The data

### Dataset

One tissue section, or one run, with its molecules, its models and its images. A Dataset has an id and an
address.

### Catalog

The file `catalog.yaml` of a Dataset. It names every other file of the Dataset. The address of a Dataset is the
address of its Catalog. It starts with `s3://` and ends with `catalog.yaml`:

```text
s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml
```

Give the agent this address when you name a Dataset: CartoStore can hold an older and a newer copy of the
same tissue under different ids, and the address names exactly one. [How to write a request](../ask/how-to-ask.md) shows how to find it.

### Sample

One of several tissue sections that were analysed together. A **Multi-sample dataset** is several Samples
fitted together, so they share their models and their factor numbers. Each Sample is also a Dataset of its
own, with its own id and Catalog. The Catalog of a Multi-sample dataset is a file named `multi-catalog.yaml`.

### Collection

A list of separate Datasets, for example the public data of one platform or the data of one paper. The
Datasets of a Collection share no model and no factor numbers. A Collection has no Catalog, so the agent can
open one of its Datasets but not the Collection.

### CartoStore

The public store of spatial-omics Datasets. cartoagent-lite reads it over the internet, without an account and
without a key. Nothing is ever written into it. Its internet host is `cartostore.s3.amazonaws.com`.

### CartoScope

The web application that shows the Datasets of CartoStore as maps you can zoom and draw on:
[main.cartoscope.app](https://main.cartoscope.app/summary/). Most skills do not
need it. A few work inside it, in your own browser: see [the skills](../skills/index.md#skills-that-need-your-own-browser).

### Platform, technology

A **platform** is the instrument or method a Dataset was measured with, such as Xenium, Visium HD, Stereo-seq
or CosMx. A **technology** is a platform with its chemistry and its sample preparation: Xenium V1 on FFPE
tissue and Xenium V1 on fresh frozen tissue are two technologies of one platform. The difference decides how
many panels a figure that compares technologies has.

### Panel

The set of genes a platform measured in a Dataset. A gene that is not on the panel has no molecules in the
Dataset. Ask whether your marker genes are on the panel before you rely on them.

## Models and their labels

### Model

One way the molecules of a Dataset were labelled. A Dataset usually has several models. Each model has an id,
such as `t12-f24`, and belongs to one of four kinds:

| Kind | What its labels are |
|---|---|
| `lda` (ids such as `t12-f24`) | Programs learned from the molecules on small hexagons, without cell outlines. Its labels are called factors. |
| `cell` | Clusters of segmented cells. |
| `square` | Clusters of square bins of a fixed size. |
| `external` | Labels brought from elsewhere, for example the clusters of a single-cell reference. |

### K

The number of labels of a model. The model `t12-f24` has K = 24, and `t12-f48` has K = 48. Several `lda`
models of one Dataset are separate fits of the same molecules with a different K. A small K suits regions and
overviews; a larger K shows finer structure. You choose K, and the agent says with every result which K it
used.

### Factor

One label of an `lda` model. A factor is a transcriptional program: often a cell type, sometimes a state, a
part of a cell or a disease program. Factors have numbers. The guide also says **program** for what a factor
stands for.

### Cluster

One label of a model of segmented cells or of square bins.

### Label

A factor, a cluster or an external label: any one of the K labels of a model.

### Layer

One model read molecule by molecule: every molecule carries the label the model gives it. Skills that compare
"two layers" put two models side by side on the same molecules.

### Hexagon

A small six-sided area of tissue. An `lda` model is fitted on the molecules of hexagons, and a Dataset
publishes a file with the factors of every hexagon. A hexagon holds neighbouring cells, so two factors in the
same hexagons are in the same place, not necessarily in the same cells.

### Draft name

A name that somebody or something gave to a factor, a cluster or a region and that you have not approved. The
factor names that come with a Dataset were written by an AI and reviewed by nobody: they are drafts. A name
the agent gives is a draft as well, until you approve it in your own words.

## Regions

### ROI

A region of interest: a region of one Sample, given in micrometres in the coordinates that CartoScope shows.
It is kept as a file that both CartoScope and the scripts read. An ROI can be drawn by you in CartoScope or
found by the agent (skill [`define-regions`](../skills/define-regions.md)).

### Box

A rectangle given by its corners in micrometres, such as x 900 to 1100 µm, y 4000 to 4200 µm. A box is the
quickest way to name a small piece of tissue for a map.

### Field

The piece of tissue that one panel of a figure shows. In a figure that compares technologies, every panel has
a field of the same size.

### Bookmark

A saved view of CartoScope: the Dataset, the layers that are shown, and the ROIs. A **Bookmark file** is such
a view as a file on your computer. The agent can write one without a browser, and you can open it in
CartoScope.

## The tools

### Coding agent

The program you talk to: Claude Code, Codex, Google Antigravity or another one. It can read files, run
commands and reach the internet. The guide calls it "the agent". It reads the skills, runs the scripts and
shows you the results. A chat of the ChatGPT app has not been shown to work as one
([Set up in ChatGPT and Codex](../start/chatgpt.md#what-is-known-about-chatgpt)).

### Skill

A written procedure for one kind of request, with the scripts it runs. cartoagent-lite has 23 skills:
[the list](../skills/index.md). You ask in plain words; the agent picks the skill.

### punkst

The one program outside Python that the scripts may need. It reads the molecules of a Dataset over the
internet and draws maps. You do not install it: a script finds it on the machine or downloads it by itself.
[When something goes wrong](../help/troubleshooting.md) says what to do where that fails. punkst (FICTURE 2)
is also the program that `lda` models are fitted with.

### cartloader

The program that puts a Dataset into CartoStore, so that CartoScope can show it. You do not need it to use cartoagent-lite.

### cartoagent

A separate package that is installed on a laptop or a server. It builds on cartoagent-lite and adds model
fits, pipelines, notebooks and reports. This guide is about cartoagent-lite only.

## Requests and results

### Request

What you type. It comes first: the agent does what you asked, also where it would advise otherwise, and it
says its advice.

### Default

A value or a rule that a skill uses where your request says nothing. Before the work starts, the agent says in
a few lines which defaults it applies and how to state another. A default never removes or changes what you
asked for. [Your request comes first](../ask/rules-and-defaults.md) has examples.

### Rules applied

A list on the summary page. It names each rule that decided which Datasets were used, says whether the rule
was your request, a default, or a rule that is always kept, and says how many Datasets it left out.

### Step

One part of an analysis, with its own number, title and folder of results (`01-...`, `02-...`), in the order
the work was done.

### Summary page

The file `<name>-summary.html`: one page that you open in a web browser, with the answer, the rules applied,
the figures and every step. It is one of the two files the agent hands over at the end.

### Results ZIP

The file `<name>-results.zip`: all results of the analysis in one file. It is the other of the two files.
[What you get back](../ask/results.md) describes both.
