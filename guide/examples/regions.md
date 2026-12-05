# Example: find structures and compare regions

This example shows how one request finds the glomeruli of a kidney biopsy as
[regions](../reference/glossary.md#roi), shows them on a figure you can check, and then says which
[factors](../reference/glossary.md#factor) and genes differ between the glomeruli and the tissue around them.

Everything on this page comes from one real run. The numbers are the numbers of that run.

Run as written: yes. The run had no person at the keyboard, so the agent never stopped to ask.

## What you type

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, find the glomeruli as regions, show them on a figure so I can check them, and then tell me which factors and genes differ between these regions and the tissue around them.
```

The Dataset is a human kidney biopsy with IgA nephropathy, measured with Xenium. The request names it by its
full address ([How to write a request](../ask/how-to-ask.md) says why).

The request leaves three things open: which [model](../reference/glossary.md#model) to use, how far "the tissue
around them" reaches, and whether the regions are right. In this run nobody answered, so the agent chose, and
wrote each choice down. In a session with you it should show the review figure and ask before it goes on. You
can also settle these points in the request itself: see [Change it](#change-it).

## What happens

!!! warning "This run had nobody to answer"
    The agent changed two detection values, chose the model and the ring width, and wrote a short script of its
    own, all without a pause, because nobody was there to ask. That is not how a session with you should go:
    with you there, the agent should stop at the review figure (step 3) and wait for your answer. To make sure
    it does, use the first request under [Change it](#change-it); it is the one we recommend.

1. **The agent opens the Dataset** and lists what it holds: one Sample with 3,266,118 molecules of a panel of
   377 genes, three factor models (10, 24 and 48 factors), one model of labels from a single-cell reference, and
   the clusters of the segmented cells. It also checks marker genes on the panel. The usual podocyte markers
   NPHS1, NPHS2, PODXL and WT1 are not on it; PECAM1 and PDGFRB are. Skill:
   [find-datasets](../skills/find-datasets.md).
2. **It chooses the factor that marks the glomeruli.** It prints the factors of the 48-factor model `t12-f48`
   with their names and top genes, and takes factor 27. The Catalog calls this factor
   "GlomerularEndothelialMesangialProgram"; its top genes are IL1RL1, TBX3, INMT, PDGFRB, CRHBP and PPARG. This
   name, like every factor name of this Dataset, is a [draft name](../reference/glossary.md#draft-name): an AI
   wrote it and nobody reviewed it. Skill: [define-regions](../skills/define-regions.md).
3. **It detects round regions where factor 27 dominates**, and looks at the review figure. The first try found
   3 regions and missed two glomeruli that can be seen on the map. The agent changed one value (the smallest
   radius, from 40 to 25 µm) and found 5. The circles then covered only part of two glomeruli, so it changed a
   second value (the least share of factor 27, from 0.5 to 0.3). The result is 6 regions. Both changes are
   named in the notes, with what was seen. Skill: [define-regions](../skills/define-regions.md).
4. **It draws each region close up** over the DAPI image, with factor 27 in colour and the outline on top, to
   check every circle against the nuclei. Skill: [spatial-maps](../skills/spatial-maps.md).
5. **It makes "the tissue around them"** as a ring from the edge of each circle to 75 µm outside it. No script
   of cartoagent-lite writes rings, so the agent wrote a short script of its own and kept it with the results.
   The region `glomeruli_02` sits on the same glomerulus as `glomeruli_06`, so it got no ring of its own, and
   the part of the neighbour's ring that holds it was left out. Skill:
   [define-regions](../skills/define-regions.md) (it says that a ring is one kind of control region).
6. **It counts what each region is made of**: the share of the molecules that each factor has, in the six
   regions and in the five rings. Skill: [compare-conditions](../skills/compare-conditions.md).
7. **It tests which genes differ within each factor**, the six regions together against the five rings
   together. [punkst](../reference/glossary.md#punkst) runs the test. Skill:
   [compare-conditions](../skills/compare-conditions.md).
8. **It draws two glomeruli with their rings** on the factor map, to see what the rings hold. Skill:
   [spatial-maps](../skills/spatial-maps.md).
9. **It writes its notes and builds the two files** to hand over. Skill:
   [present-results](../skills/present-results.md).

## What you get back

<figure markdown="span">
  ![Factor map of the upper part of a long, narrow kidney biopsy, with six labelled circles on five bright cyan patches](../assets/regions/glomeruli-review-figure.jpg)
  <figcaption>The review figure, upper part (the lower part of the biopsy has no region and is cut off here).
  Cyan is factor 27 over the dimmed factor map; each circle is one region. Axes are in µm.</figcaption>
</figure>

This is the figure to check the regions on. Six circles sit on five glomeruli; `glomeruli_02` and `glomeruli_06`
share one. The circles are 25 to 76 µm in radius and hold 1,420 to 13,446 molecules each.

<figure markdown="span">
  ![Close-up factor map of two glomeruli, each with an inner circle and an orange ring around it, and a legend of factor colours](../assets/regions/glomeruli-and-rings.jpg)
  <figcaption>Two glomeruli with their rings on the factor map of t12-f48. The inner edge of a ring is the
  region; the ring is the tissue around it. The scale bar is 100 µm. The factor names in the legend are draft
  names.</figcaption>
</figure>

The top glomerulus is the one with two regions: the gap in its ring is where `glomeruli_02` lies. Look at the
rim: some cyan (factor 27) and light yellow-green (factor 31) lie just outside the circles. The circles are
tighter than the glomeruli, so each ring holds a little glomerular tissue.

<figure markdown="span">
  ![Stacked bars, one per region: the six glomeruli are three colours, the five rings are many colours with a large grey part](../assets/regions/composition-bars.jpg)
  <figcaption>What each region is made of: the share of its molecules that each factor of t12-f48 has. The
  number at the right is the molecules in the region. Grey is 36 smaller factors together. The factor names are
  draft names.</figcaption>
</figure>

Three factors make up 97.5 % of the glomeruli. Taken together, the six regions against the five rings:

| Factor (draft name) | In the glomeruli | In the rings |
|---|---|---|
| 27 GlomerularEndothelialMesangialProgram | 51.9 % | 3.9 % |
| 5 CapillaryEndothelium | 30.1 % | 8.7 % |
| 31 StromalFibroblastProgram | 15.5 % | 7.4 % |

The tubule, fibroblast, smooth-muscle and immune factors are nearly absent inside (each below 0.6 %) and present
outside. The six glomeruli look alike. The five rings do not: one holds 25 % of a distal tubule factor, another
16 % of a proximal tubule factor.

<figure markdown="span">
  ![Four volcano panels, one per factor; a few named genes in blue on the left and red on the right, the fourth panel all grey](../assets/regions/genes-volcano.jpg)
  <figcaption>Genes that differ within a factor. Each point is a gene. Blue: higher in the glomeruli; red:
  higher in the rings; grey: not significant, or too little of the factor in the glomeruli to test (the fourth
  panel).</figcaption>
</figure>

Only factors 27, 5 and 31 have enough molecules on both sides to be tested. 40 pairs of a gene and a factor pass
a false discovery rate of 0.05: 24 in factor 5, 10 in factor 31 and 6 in factor 27. The strongest are in factor
5: BTNL9, TCIM and NTN4 are higher in the glomeruli; ACTA2, C7 and CD93 are higher around them. In factor 31,
GPRC5A is higher in the glomeruli.

At the end the agent hands over two files:

- `regions-results-20261204-1806-summary.html`, the [summary page](../reference/glossary.md#summary-page)
  (11.3 MB, 10 figures inside);
- `regions-results-20261204-1806-results.zip`, the [results ZIP](../reference/glossary.md#results-zip)
  (22.9 MB, 66 files). It holds the region files, which CartoScope can read, every table, and the agent's own
  script for the rings.

[What you get back](../ask/results.md) explains both files.

## What to check

- **The regions.** They were detected from the factor map, not drawn by hand, and no pathologist looked at
  them. The Dataset has a DAPI image but no H&E. Compare the circles with what you see in
  [CartoScope](../reference/glossary.md#cartoscope). A glomerulus with little of factor 27, for example a
  scarred one, would be missed.
- **The circles are tighter than the glomeruli.** The rings hold the rim of the glomeruli, so the two sides
  look more alike than they are. Part of the 3.9 % of factor 27 and of the 7.4 % of factor 31 in the rings is
  this rim.
- **The names are drafts.** Factor 31 is called "StromalFibroblastProgram", yet it is 15.5 % of the glomeruli
  and its top genes include PDPN. It may be a program of glomerular epithelial cells. That is a guess of the
  agent, not a result.
- **The choices nobody approved.** The 48-factor model, the two changed detection values and the 75 µm ring
  width were chosen by the agent. The comparison was not repeated with another width or another model.
- **Genes that belong to a neighbour.** ACTA2, C7, MYH11 and FBN1 are "higher around" within the capillary
  factor. They are markers of smooth muscle and fibroblasts, which lie next to the capillaries outside the
  glomerulus. They are more likely molecules of those neighbours than a change of the endothelium. This was not
  checked on a map.
- **How to read "higher".** The test compares a gene's share of a factor's molecules. A gene can be "higher
  around" and still have more molecules inside the glomeruli, because the factor has more molecules there.
- **One Sample of one patient.** The result says how these regions differ in this section. It says nothing
  about what IgA nephropathy does. The shares are descriptions, not tests.

## Change it

The recommended request: settle the model in the request, and ask the agent to stop at the review figure:

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, find the glomeruli as round regions with the model t12-f48. Show me the review figure and wait for my answer before you go on.
```

State your own rule for the regions and for the tissue around them:

```text title="Type this as a follow-up"
The circles are tighter than the glomeruli. Detect them again and grow each region by 15 µm. Treat glomeruli_02 and glomeruli_06 as one glomerulus. As the tissue around them, use a ring that starts at the edge of each region and is 50 µm wide.
```

Ask about one region instead of all of them:

```text title="Type this as a follow-up"
Compare the largest glomerulus alone with its own ring: what is each made of, and which genes differ within the factors 27, 5 and 31?
```

Another Dataset and another structure:

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml, list the factors of the largest model, find the glomeruli as regions, and show them on a figure so I can check them.
```

None of these four was run for this page. The first is how this example should go in a session with you.

## How long it took

About 8 minutes from the first command to the two files, on a laptop, with the agent's own reading and looking
included. The Dataset is small: one biopsy, 3,266,118 molecules. Reading all its molecules once took 54
seconds; every later step took between 4 and 25 seconds. A whole tissue section has many times more molecules,
and the first read then takes longer.
