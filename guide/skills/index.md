# The skills

A skill is a written procedure for one kind of request. You do not call a skill yourself: you ask in plain
words, and the agent picks the skill that fits. The tables below say what each of the 23 skills is for, with one
request you could type. Each request is an example of the wording, not a tested prompt: in your own request, name
the Dataset by its full address ([How to write a request](../ask/how-to-ask.md)). Where a worked example uses the
skill, the row links it. The name of a skill links to its page.

The skills are grouped by where they run:

- **Anywhere** means your own computer, a server, or a hosted session of your agent, as long as it can read
  [CartoStore](../reference/glossary.md#cartostore) over the internet.
- **Your own browser** means a web browser on your computer with [CartoScope](../reference/glossary.md#cartoscope)
  open. These skills do not work in a hosted session.
- **A server** means a machine that holds the data as local files.

If a request does not say which Dataset to use, start with `find-datasets`.
[How to write a request](../ask/how-to-ask.md) shows how to name one.

## Skills that run anywhere

Some of these skills read the molecules of a Dataset with [punkst](../reference/glossary.md#punkst). The
scripts find punkst or download it by themselves; [When something goes wrong](../help/troubleshooting.md) says
what to do where that fails.

| Skill | What it does | Ask, for example |
|---|---|---|
| [`find-datasets`](find-datasets.md) | Finds a Dataset by words, tissue, platform, organism or disease. Opens one by its address and lists its Samples, its models and whether your genes were measured. | "Which Datasets of normal human kidney are in CartoStore, and what is the full address of each?" ([example](../examples/map-genes.md)) |
| [`spatial-maps`](spatial-maps.md) | Draws a map of the factors of one model, or of up to 4 genes, for a region or a box, with a scale bar and a legend. Stacks several layers in one picture: the DAPI or H&E image, factors, genes, cell outlines, region outlines. | "Draw the genes Prox1, Gad1 and Aqp4 in the hippocampus of this Dataset, and the factors of one model in the same field." ([example](../examples/map-genes.md)) |
| [`marker-dotplot`](marker-dotplot.md) | Draws the marker-gene dot plot of one model, for the whole Sample or inside regions. | "Draw the marker-gene dot plot of the model t12-f24 of this Dataset." ([example](../examples/marker-genes.md)) |
| [`define-regions`](define-regions.md) | Finds compact structures or hot spots where chosen factors dominate, such as glomeruli, follicles or immune infiltrates. Writes them as region files with a table and a review figure. | "Find the glomeruli of this Dataset as regions, and show them on a figure so I can check them." ([example](../examples/regions.md)) |
| [`compare-conditions`](compare-conditions.md) | Says what regions are made of: the share of each factor or cell cluster in each region. Tests which genes differ between two regions. | "Which factors and genes differ between the glomeruli and the tissue around them?" ([example](../examples/regions.md)) |
| [`compare-annotations`](compare-annotations.md) | Puts two layers of one Sample side by side on the same molecules, for example pixel factors against segmented cells: a crosstab, the agreement, and flows between the two. | "Put the factors of the model t12-f24 beside the segmented cells of this Dataset: where do they agree, and what does the segmentation miss?" |
| [`compare-models`](compare-models.md) | Finds which factors of one model match those of another, with a similarity heatmap and matched colours. Also reports on the published models to help you choose [K](../reference/glossary.md#k), the number of factors. | "Do the models t12-f24 and t12-f48 of this Dataset find the same programs?" ([example](../examples/compare-models.md)) |
| [`characterize-programs`](characterize-programs.md) | Works out what one or a few factors or clusters are: size, marker genes, where they lie, what they sit next to, and a draft name. | "What is factor 27 of the model t12-f48: which genes mark it, where does it lie, and what does it sit next to?" |
| [`annotate-factors`](annotate-factors.md) | Names every factor or cluster of one model at once, from the published tables. Every name is a draft until you approve it. | "Give every factor of the model t12-f24 a draft name, with the genes each name rests on." ([example](../examples/marker-genes.md)) |
| [`gradient-profiles`](gradient-profiles.md) | Shows how factors, cell clusters and genes change along a line through the tissue, or with the distance to small structures such as islets or follicles. | "How do the factors change along a line from the cortex to the medulla of this kidney section?" |
| [`section-identification`](section-identification.md) | Finds the tissue sections on a slide that holds several, rejoins torn pieces and numbers them, with a review figure. | "How many tissue sections are on this slide? Number them and show me a figure to check." |
| [`visium-hd`](visium-hd.md) | Explains and handles what is different on a Visium HD Dataset: 2 µm bins, square bins and cells as layers, the H&E image, coverage. | "This Dataset is Visium HD: what is different about it, and which of its layers should I use?" |
| [`catalog-survey`](catalog-survey.md) | Surveys the whole CartoStore catalog for tissues that have comparable Datasets on two or more technologies. Every rule is a setting you can change, and each run lists the rules it applied. | "Which tissues in CartoStore have normal samples on three or more technologies?" ([example](../examples/catalog-benchmark.md)) |
| [`cross-platform-benchmark`](cross-platform-benchmark.md) | Shows the same regions of a tissue on several technologies in one figure: one field per technology at one size, the same few genes on every panel, a scale bar on each. | "Show the glomerulus, the thick ascending limb and the collecting duct of the human kidney on Xenium and on Visium HD in one figure." ([example](../examples/cross-platform.md)) |
| [`boundary-spread`](boundary-spread.md) | Measures how far the molecules of marker genes spread beyond the outline of their region, per technology. | "How far do the molecules of UMOD and AQP2 lie beyond the outline of their tubules, on each technology?" |
| [`present-results`](present-results.md) | Keeps the results of an analysis of several steps in order and hands them over as two files: one summary page and one ZIP. The agent uses it in every analysis of two or more steps. | "Build the summary page and the ZIP of this analysis, and give me the two files." ([what you get back](../ask/results.md)) |

## Skills that need your own browser

These skills work in CartoScope, in a web browser on your computer that the agent drives. The agent never signs
in for you, and it never types or reads a password. Before it uploads, renames or deletes regions, or saves a
Bookmark online, it lists what will change and waits for your yes.

| Skill | What it does | Ask, for example |
|---|---|---|
| [`cartoscope-roi-geojson`](cartoscope-roi-geojson.md) | Gets the regions you drew in CartoScope out as files, puts region files in, and renames or deletes regions. | "Download the regions I drew in CartoScope as a file." |
| [`cartoscope-annotate-roi`](cartoscope-annotate-roi.md) | Reads what a region is made of, and which genes are enriched in it, from an open CartoScope session. | "What is the region I just drew in CartoScope made of, and which genes are enriched in it?" |
| [`cartoscope-burst-draw`](cartoscope-burst-draw.md) | Lets you draw many regions quickly: each polygon you finish becomes a named, numbered region. | "Let me draw many regions quickly in CartoScope, and number each one when I finish it." |
| [`cartoscope-xr-segmentation`](cartoscope-xr-segmentation.md) | Turns the cell outlines of Xenium Ranger into CartoScope regions, keeping only the cells inside a region you choose. The browser is needed only to read that region and to upload the result. | "Turn the Xenium Ranger cell outlines inside the region I drew into CartoScope regions." |
| [`cartoscope-bookmark`](cartoscope-bookmark.md) | Keeps a CartoScope view as a Bookmark file. Writing, checking and reading such a file runs anywhere; uploading it to CartoScope or downloading it needs the browser, with no account. | "Write a Bookmark file of this view with the regions we made, so that I can open it in CartoScope." |

## Skills that need a server

These skills need the data of a slide as local files, on a machine that can run long jobs. Each has a short
route that runs anywhere, on a Dataset of CartoStore.

| Skill | What it does | Ask, for example |
|---|---|---|
| [`tissue-domains`](tissue-domains.md) | Maps the tissue domains of one Sample. The quick route cuts the published factor map into domains and runs anywhere. The full route makes new fits and needs a server. | "Cut the factor map of this Dataset into tissue domains with the quick route, and show me the map." |
| [`spatial-annotation`](spatial-annotation.md) | Names tissue regions, the fine domains inside them and the factors behind both, round by round, each name resting on cited genes and an anatomy reference. The full loop needs the model fits as local files. A short route names the regions of a quick domain map and runs anywhere. | "Give the tissue domains of the quick domain map draft names, with the genes each name rests on." |

## If you want to see the commands

You never need them: the agent runs the scripts. If you are curious, the page of each skill ends with the text
the agent reads, folded. The options of every script are in the
[README](https://github.com/seqscope/cartoagent-lite/blob/main/README.md) of the repository and, for most
skills, in the skill's commands page (`skills/<name>/reference/lite.md`).
