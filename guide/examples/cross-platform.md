# Example: the same regions on several technologies

A figure of this kind puts one panel per technology side by side. Every panel shows the same few named regions of
one tissue, in a field of the same size, with the same genes in the same colours and dot sizes, and a scale bar.
What differs between two panels is then the technology, and not the region or the genes. It is made by the skill
[cross-platform-benchmark](../skills/cross-platform-benchmark.md), drawn from the data with no browser.

This page has three real runs. Go to the one that is closest to what you want:

| Part | What it shows | Was the request run as written? |
|---|---|---|
| [Two technologies you name](#two-technologies-you-name) | Xenium and Visium HD on human kidney | No: the run used shorter words, without the addresses |
| [Every technology that holds the regions](#every-technology-that-holds-the-regions) | The mouse hippocampus on 16 panels | No: the run was a test made while the skill was built |
| [A request with no rules](#a-request-with-no-rules) | "Compare platforms on human colon", and the defaults the agent filled in | Yes |

None of the three runs had a person to answer the agent's questions.

The end of the page says [what such a figure can and cannot show](#what-such-a-figure-can-and-cannot-show).

## Two technologies you name

### What you type

```text title="Type this"
Use cartoagent-lite. Show the glomerulus, the thick ascending limb and the collecting duct of the human kidney on Xenium and on Visium HD in one figure, with the same genes on both panels. The Datasets are s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml and s3://cartostore/data/batch=2026_01/visiumhd-public-dataset-collection/visium-hd-human-kidney-ffpe-20260102/catalog.yaml.
```

Run as written: no. The run shown here was asked in shorter words, with no addresses:

> Use cartoagent-lite. Compare Xenium and Visium HD on normal human kidney: glomerulus, thick ascending limb and
> collecting duct in one figure.

The agent then looked for normal human kidney Datasets in CartoStore itself and chose the two above. Naming the
two addresses, as in the request above, makes the agent use exactly these two. The run had no person to answer
its questions, so it went on where it would otherwise have asked, and marked those choices as drafts.

This is the same run that [Your first request](../start/first-request.md) walks through step by step. If you
have read that page, go on to [What to check](#what-to-check).

### What happens

The run has two steps.

1. **The gene table** (working material). The agent lists candidate marker genes for each region, 14 in all, and
   checks which of them both Datasets measure. Every podocyte gene it offered for the glomerulus (NPHS2, NPHS1,
   PODXL, PTPRO) and SLC12A1 for the thick ascending limb are not on the Xenium panel of 377 genes. Because every
   gene must be measured on every panel, the agent looks for a glomerulus gene that both have. It takes PTGDS and
   checks it on two more pictures: in the Visium HD section PTGDS lies on the same round bodies as NPHS2, in the
   Xenium section on the same bodies as PDPN. An overview of both sections and two closer views are used to choose
   the fields.
2. **The figure.** One field of 1500 x 1000 µm per panel, a scale bar of 200 µm, the same dot size and opacity
   for every gene.

The steps of this run took about six minutes, from the first to the last.

### What you get back

<figure markdown="span">
  ![Two panels of human kidney, Xenium on the left and Visium HD on the right. Magenta round bodies are glomeruli, yellow and cyan shapes are tubules](../assets/cross-platform/human-kidney-xenium-visium-hd.jpg)
  <figcaption>Human kidney on Xenium V1 (FFPE, left) and Visium HD probe (FFPE, right). PTGDS marks the
  glomerulus (magenta), UMOD the thick ascending limb (yellow), AQP2 the collecting duct (cyan). Each field is
  1500 x 1000 µm; the scale bar is 200 µm. "Glomerulus: PTGDS" is a draft choice: PTGDS was chosen from the data,
  not from a published marker list.</figcaption>
</figure>

The agent's reading of each panel, region by region:

| Region (gene, colour) | Xenium V1 FFPE | Visium HD probe FFPE |
|---|---|---|
| Glomerulus (PTGDS, magenta) | seen: about 7 round bodies of loose dots, some ring-like | seen: 4 round, evenly filled bodies |
| Thick ascending limb (UMOD, yellow) | seen: dense tubules with sharp edges | seen: compact clumps with looser dots around some |
| Collecting duct (AQP2, cyan) | seen: tubules, some with an open lumen | seen, faint: small clumps and loose streaks; outlines look blurred in this picture |

The summary page and the ZIP hold the gene table, the overview, the closer views, the two pictures that check
PTGDS, a picture of where each field lies in its section, the coverage table and the caption file.

### What to check

- **The glomerulus gene is a draft.** PTGDS rests on what was seen in these two sections; no reference for it was
  read. The references for UMOD and AQP2 were written from memory and not opened.
- **The markers are not exclusive.** AQP2 also marks the connecting tubule, and UMOD reaches the early distal
  convoluted tubule, so not every cyan or yellow tubule is the region its legend names.
- **Two panels cannot separate technology from sample.** The sections come from different donors, and the fields
  were chosen by eye. The tubules are cut more along in the Xenium field and more across in the Visium HD field.
- **On Visium HD a record is a square of 2 µm.** Its molecules are drawn at random places inside the square. That
  is a way of drawing, not data.
- **Molecules in the field** (Xenium / Visium HD): PTGDS 3043 / 1737, UMOD 25266 / 3206, AQP2 7835 / 1074. These
  numbers describe the two fields, not the sensitivity of either platform.
- **Two other Xenium Datasets** were taken as copies of the section used, only because their gene and molecule
  counts are the same.

### Change it

The rules applied of this run say that a third technology, Singular G4X, has normal human kidney too. To add it:

```text title="Type this as a follow-up"
Add the Singular G4X Dataset s3://cartostore/data/batch=2026_02/g4x-public-data-collection/singular-g4x-human-kidney-normal-agbt26-20260211/catalog.yaml as a third panel, with the same three regions.
```

To measure the haze around the Visium HD tubules that the figure only describes:

```text title="Type this as a follow-up"
Measure how far the molecules of UMOD and AQP2 lie beyond the outline of their tubules, on both technologies.
```

This is the skill [boundary-spread](../skills/boundary-spread.md): a table and a line figure, not a panel.

## Every technology that holds the regions

### What you type

```text title="Type this"
Use cartoagent-lite. Show the dentate gyrus, CA1 and CA3 of the adult mouse hippocampus in one figure, on every technology in CartoStore whose section holds them, part sections included.
```

Run as written: no. This run was made while the skill was being tested, from an instruction with this content:
the three regions, every technology of adult mouse brain whose section holds them, part sections included. The
request above says the same in a user's words.

This request names no Dataset by its address, and it cannot: it asks for every Dataset of a tissue, so there is
no single address to give. Say the organism, the tissue and the stage instead, as here ("adult mouse
hippocampus"). [How to write a request](../ask/how-to-ask.md#2-the-dataset-by-its-full-address) says more.

### What happens

1. **The gene table** (working material) for 20 Datasets, one per technology, with two or three candidate genes
   per region: Prox1 and Calb1 for the dentate gyrus, Fibcd1, Wfs1 and Satb2 for CA1, Cpne4, Bok and Nectin3 for
   CA3. The agent draws overview sheets of the sections, chooses one field in each, and writes every choice and
   its reason in a selection file.
2. **The figure**: one field of 3000 x 2100 µm per Dataset, a scale bar of 500 µm, the same dot size per gene.

Four Datasets have no panel, each with its reason:

- CosMx-SMI 1k and MERFISH: their panels lack the three genes of the figure (Prox1, Fibcd1 and Cpne4). A gene
  that is not on a panel was not measured, so the panel cannot be drawn with the genes of the others.
- Pixel-seq: its section is an olfactory bulb, with no hippocampus.
- One Dataset that is a crop of a section already shown.

The time this run took is not a guide: it was made while the drawing script was still being changed.

### What you get back

<figure markdown="span">
  ![Sixteen panels of the mouse hippocampus in four rows. In most panels a yellow arc (CA1), a magenta V shape (dentate gyrus) and a cyan arc (CA3) can be seen; some panels have few dots](../assets/cross-platform/mouse-hippocampus-16-panels.jpg)
  <figcaption>The mouse hippocampus in 16 Datasets, one panel each. Fibcd1 marks CA1 (yellow), Prox1 the dentate
  gyrus (magenta), Cpne4 CA3 (cyan); Cpne4 also marks neurons of the cortex and other regions outside the
  hippocampus. Each field is 3000 x 2100 µm; the scale bar is 500 µm. Panels marked "stage not stated" are of
  Datasets whose name gives no age; they were taken as adult.</figcaption>
</figure>

All three regions are seen on 13 panels. On Open-ST, Seq-Scope and the Stereo-seq part section one or two regions
cannot be told; these panels stay in the figure, because a faint region is a finding about that technology on
that sample. Two panels are part sections of the hippocampus, and nine are marked "stage not stated".

### What to check

- **16 panels are not 16 technologies.** Three panels (Stereo-seq, VisiumHD probe and Xenium-V1 with no
  preparation in the label) are Datasets whose preparation is not stated. The survey of the catalog does not count
  such a Dataset as a technology of its own when its platform has Datasets with a stated preparation. A later run
  of the [whole-catalog benchmark](catalog-benchmark.md), which stated that rule, drew 13 panels of the same
  regions.
- **The panels differ many-fold in molecules.** The caption marks seven panels as nearly empty (the dots of all
  genes cover less than 5 % of the field). That describes these fields, not the sensitivity of a platform.
- **The cutting planes differ.** The shape of the hippocampus differs between panels because the sections are cut
  differently, not only because the technologies differ.
- **The fields were placed by eye** and are not registered to each other.

### Change it

The same gene table and fields give other figures, each as a figure step of its own. From this run's settings
file, the dentate gyrus alone on every technology and the three regions on two technologies were also drawn. To
ask for them:

```text title="Type this as a follow-up"
Draw a second figure with the dentate gyrus only, on every technology of the first figure.
```

```text title="Type this as a follow-up"
Draw the three regions on Xenium-V1 FF and VisiumHD probe FF only, as a figure of two panels.
```

## A request with no rules

### What you type

```text title="Type this"
Use cartoagent-lite. Compare platforms on human colon.
```

Run as written: yes. This is the whole request of the run, apart from the name of the folder for the results. It names no Dataset, no
region, no gene and no rule, so the agent filled in every choice with a
[default](../reference/glossary.md#default) or its own judgement. The run had no person to answer its questions,
so the agent could not say its defaults before it started; it listed them in its notes. In a session where you
are there, it says them first, and you can change any of them before the work starts.

### What happens

1. **A survey of the catalog for colon** ([catalog-survey](../skills/catalog-survey.md)). Of 33 colon Datasets,
   14 are kept (12 human, 2 mouse) and 19 are left out: 18 as cancer, 1 because its labels contradict each other.
   The human set has four technologies with a normal sample.
2. **The gene table** of 43 candidate genes for four regions of the mucosa, chosen by the agent, on six normal
   Datasets, with an overview and a closer view of each section.
3. **The figure**: four panels of 1200 x 1000 µm with a 200 µm scale bar.

The steps of this run took about eight minutes, from the first to the last.

### What you get back

<figure markdown="span">
  ![Four panels of human colon mucosa: CosMx, Singular G4X, Visium HD and Xenium. Magenta marks the crypt tops, yellow the crypt bases and cyan plasma cells](../assets/cross-platform/human-colon-four-technologies.jpg)
  <figcaption>Human colon on CosMx-SMI 1k, Singular-G4X, VisiumHD probe and Xenium-V1 FFPE. CEACAM1 marks the
  crypt top (magenta), OLFM4 the crypt base (yellow), TNFRSF17 plasma cells of the lamina propria (cyan). Each
  field is 1200 x 1000 µm; the scale bar is 200 µm. The region names and the choice of genes are drafts made by
  the agent.</figcaption>
</figure>

| Panel | Crypt top (CEACAM1) | Crypt base (OLFM4) | Lamina propria (TNFRSF17) |
|---|---|---|---|
| Xenium-V1 FFPE | yes: dense band of crypt profiles | yes: line of clusters under it | yes: dots between the crypts |
| CosMx-SMI 1k | yes: sharp surface line | yes, faint: a few clusters | cannot tell: scattered dots |
| VisiumHD probe | yes, faint: sparse dots along the upper edge | yes, faint: loose clusters along the lower edge | yes: sparse dots between the two |
| Singular-G4X | cannot tell: a cloud with no band | yes: compact bright clusters at the edge | cannot tell: scattered dots |

The G4X section seems cut obliquely, so its layers are not stacked as in the others; nothing about G4X and the
crypt top or the lamina propria should be concluded from it.

### The defaults that shaped this result

From the run's list "Rules applied", in short:

- **Cancer and tumour samples are left out** (a default): 18 human colon Datasets. Human colon cancer is in
  CartoStore on five more technologies, which this figure does not show.
- **Only a normal sample is a panel** (a default): 6 CosMx Datasets of Crohn's disease and ulcerative colitis
  stay in the set and are not drawn.
- **One panel per technology** (a default): 2 more normal CosMx Datasets are not drawn.
- **A stage that is not stated is taken as adult** (a default): all four panels are marked "stage not stated".
- **A region seen on fewer than 3 panels is taken out** (a default): not applied to the lamina propria, which is
  seen on 2 panels and cannot be told on 2; the agent kept it as a doubtful case and said so.
- **The same genes on every panel** (always kept): the Xenium panel measures no smooth-muscle gene that was tried,
  so the fourth region, the muscularis mucosae, was dropped. Leaving Xenium out would have kept it, with MYH11, on
  three technologies.

### Change it

Each default above can be stated otherwise in words. For example:

```text title="Type this"
Use cartoagent-lite. Compare platforms on human colon. Use the cancer samples too, beside the normal ones, and label every panel with its condition.
```

```text title="Type this as a follow-up"
Keep the muscularis mucosae with MYH11 and leave Xenium out of the figure.
```

The page [Your request comes first](../ask/rules-and-defaults.md) lists the defaults you most often want to change.

## What such a figure can and cannot show

It shows the same named regions side by side, drawn the same way on every technology: whether each region can be
seen, how sharp it looks, and how the molecules lie around it.

It cannot show:

- **Which platform is more sensitive.** A ratio of molecule counts between two panels describes those two fields.
  The fields come from different samples, often different donors, and were chosen by eye; they are not registered
  and never show the same piece of tissue.
- **Why a structure looks blurred.** A halo or a blur is described as seen. A picture cannot tell spread from a
  thick section, a large structure or dense dots. The skill [boundary-spread](../skills/boundary-spread.md) gives
  a number for the spread.
- **Absence of a gene in a tissue.** A targeted panel measures only the genes on its list. A gene that is not
  there was not measured.
- **A difference between technologies, with two panels.** With two panels, a difference between the technologies
  cannot be told from a difference between the two samples or the two fields.

What the agent always keeps, so that the panels can be compared at all: the same genes on every panel (a gene is
never swapped on one panel), one field size, one dot size and opacity per gene, and a scale bar of the same length
on every panel. A request that would break one of these is drawn only as a picture whose caption says that it is
not a comparison.
