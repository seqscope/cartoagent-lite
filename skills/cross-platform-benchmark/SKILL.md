---
name: cross-platform-benchmark
description: >
  Show the same structure in every platform at one magnification with the same few genes: a gene table, panels
  with scale bars, one grid figure and its caption. Also measure how far marker genes spread beyond the outline
  of their structure in each platform. Use for "compare platforms on this tissue", "cross-platform gene figure",
  "lateral diffusion", "signal outside the layer".
---

<!-- This file is kept in cartoagent-lite (skills/cross-platform-benchmark/). -->

# The same structure in every platform

The input is a set of Datasets of one tissue, measured with different technologies. The output is one figure: a
panel per Dataset, each showing the same structure, in a field of the same size in µm, with the same few genes in
the same colours and dot sizes, and a scale bar on every panel. The reader sees what each platform makes of one
piece of anatomy.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. The molecules of each field are read with punkst;
where no punkst can run they are read with Python, which is slower.

**What it does not do.** No browser and no screenshot: every panel is drawn from the data. Nothing is published
and no git commit is made. The skill draws no page of its own: the session's results are handed over as the
agent's instructions say for every analysis (in cartoagent-lite: one summary page and one ZIP, skill
`present-results`). The caption is a text file beside the figure, never text inside it.

**A measure, too.** Section 8 measures, per platform, how far the molecules of marker genes lie beyond the outline
of the structure they belong to. It is a table and a line figure, not a panel.

**Whose judgement.** The script counts and draws. Which Dataset stands for a technology, which structure, which
genes and which field are choices you make with the user, from references and from looking at the tissue. There is
no standard score for "a good spatial marker", and this skill does not offer one. Write each choice and its
reason into the selection file that the first command starts.

## 1 · The Datasets: one group of organisms, one Dataset per technology

- **Compare only closely related organisms:** human with other primates, mouse with rat and other rodents. Never
  put distant organisms in one figure, even for the same organ. Inputs that span both groups become two
  comparisons, each with its own genes and figure, and the two are not compared with each other.
- **A technology is a platform, its chemistry and its preparation.** Two chemistries of one platform, or fresh
  frozen and FFPE, are two technologies. Skill `catalog-survey` lists the technologies of a tissue.
- **Keep one Dataset per technology:** the section that holds the same region as the others, with the structure
  whole. Prefer a whole structure over more molecules, unless the difference in molecules is large. Prefer a
  normal sample.
- **Drop a Dataset whose tissue does not hold the structure,** and say so.
- **Check that each section is the tissue its label says.** Look at its most abundant genes and at an overview. A
  section labelled as one organ can hold its neighbour, and that decides what the set can compare.
- **When the stage is not stated, read it from the genes** (embryonic against adult globins, late
  differentiation markers). When stages differ, put the stage in every panel's label.
- **One Dataset can hold several sections** (serial sections, tissue microarray cores). Choose the field in one
  intact, normal-looking section.
- **Expansion assays.** Some assays expand the tissue, and their coordinates are tissue µm times the factor. The
  script has a small table of such platforms. Check every Dataset against it before you choose fields: read the
  field's centre in the Dataset's own coordinates, and the script draws the same tissue area as in the other
  panels. Check that the larger field still lies inside the tissue.

## 2 · The structure and the candidate genes

- Choose a structure that every section holds and that spans about 0.3 to 1.5 mm. A smaller one needs a higher
  magnification than the rest; a larger one does not fit a panel.
- List, from the literature, genes known to mark a structure of this tissue. For each, write the structure it
  marks, how strongly it is expressed, and one reference.
- Include one **context** gene: a gene that outlines a neighbouring boundary. It gives every panel a shared
  landmark and is still there when the main gene is sparse.
- A well-known marker helps the figure read well, but it is not required.

## 3 · Which genes each Dataset has

Make the gene table (commands page): for each Dataset and candidate gene, whether the gene is on the panel and how
many molecules it has.

- **Targeted panels** (a few hundred to a few thousand genes) often lack a gene. That is the usual failure. Note
  it; the Dataset can still be a panel.
- **Whole-transcriptome platforms:** a gene with a few thousand molecules in the whole section gives a faint but
  recognisable shape. A few hundred usually does not.
- **Very highly expressed genes** are often left off imaging panels. Expect them on sequencing platforms only.
- A gene that is not on a panel has no molecules there. Never read its absence as low expression.

### 3b · A Dataset lacks the textbook marker

Do not write that panel off, and do not swap genes panel by panel. Instead:

1. **Draw the structure in the most complete Dataset** of the same group of organisms: a whole-transcriptome
   section that shows the structure clearly with its textbook marker. This is the reference. Where there is no
   whole-transcriptome section, take the reference from another targeted panel that has the marker.
2. **Find other genes of that structure** that are on the lacking panel: from the literature, and by looking at
   which of the lacking panel's genes fall on the structure in the reference.
3. **Check each candidate in the Dataset with the fewest genes.** It must draw the structure's shape (round
   bodies, a band, a layer), not scattered dots. Prefer the candidate with the most molecules there. Distrust a
   candidate that rests on a few hundred molecules in the reference.
4. **Check it in every other Dataset** (the gene table, then a look):
   - localized everywhere: add it to the common gene set, beside or in place of the textbook marker;
   - localized only where the textbook marker is missing, faint elsewhere: still add it to every panel, so that
     the gene set stays the same, and say in the caption which panel relies on it;
   - not localized in its own panel: drop it and try the next candidate.
5. **Look at that panel's field again.** The added marker shows the structure only if the field holds it. Move
   the field to a place rich in the structure if needed.

Give the added marker the role "added" in the spec. The coverage table then says which panel relies on it.

### At most 4 to 5 genes

A figure shows at most 4 to 5 genes, counting added markers. Every colour must be told apart at a glance: magenta,
yellow, cyan and white; a fifth (orange) only if it stays distinct.

- If an added marker would go over the limit, drop the weakest context gene first.
- Otherwise split the content into two figures.
- Draw an added marker in a colour of its own, never one used for another structure.

## 4 · Which gene sets to draw

For each gene set that is left, count the Datasets where every gene is present and abundant, and the Datasets
where the structure has the same shape. Rank the gene sets by:

1. the number of Datasets covered (all is best);
2. the number where the structure is whole at the chosen magnification;
3. whether the genes are well-known markers.

- Each option should be a different structure or gene set, not a small variant of another.
- Sequencing and imaging platforms often split: a gene set that covers every sequencing platform and not the
  imaging ones is a fair option, and its caption says which panels lack the gene.
- Show the user the options and let them choose.

## 5 · One field per Dataset

- **One field size for all panels,** in µm of tissue: the largest instance of the structure fits whole, and the
  smallest still fills a good part of the panel.
- **Find the field on an overview** of each Dataset (commands page), then on a crop at full detail. The whole-
  section overview is a thinned copy: use it to find the place, never to count.
- **Turn and mirror a panel** so that the structure faces the same way in all of them. Where the structure is too
  faint to orient, use anatomy (which side is the capsule, the midline, the lumen).
- **Similar place, not similar size:** take the same position in the organ in every section.

## 6 · Dots and colours

- Each gene has one dot radius in µm and one opacity, the same in every panel. Tune them on three panels: the
  densest, the sparsest and one in between. The dense panel must not fill up, and the sparse one must stay
  visible.
- List the genes top first: the sparsest marker on top, the context gene last, smaller and more transparent.
- **Depth can differ 70-fold between platforms.** With one setting per gene the deep panel looks nearly full and
  the shallow one sparse. That contrast is part of the comparison: keep one setting per gene, and say so in the
  caption. Do not scale dots per panel unless the user asks for it.

## 7 · Draw, look, choose

1. Draw the figure (commands page).
2. **Look at every panel and at the grid.** Check that the scale bars have the same length, that every gene of
   the legend is drawn, that each panel holds the structure, and that the coverage table lists as missing only
   genes the platform lacks.
3. Draw one panel again after moving its field; the others are kept.
4. Show the user the preview picture with the caption and the coverage table, and let them choose among options.
5. Complete the selection file: the Datasets chosen and not chosen, the genes with their references, the fields,
   and what the user decided.

## 8 · How far a marker gene spreads beyond its structure

Use this when the question is the lateral spread of a platform: a marker gene belongs to one structure (a cell
layer, a nucleus, a gland), and on a perfect platform its molecules would stop at the structure's outline. How
much of the signal lies just outside, and how fast does it fall off? Together with the density inside the
structure (the sensitivity), this is a number per platform to set beside the panels.

**The whole region is measured.** Every molecule of the gene near the region counts, by its distance to the
nearest point of the region's outline: below 0 inside, above 0 outside. The area of each distance band is the true
area of that band around the region, whatever its shape, with holes and several parts. No strip is placed by
hand, so nothing depends on where a strip would have been put.

**What you need per Dataset.**

- The region as an outline file in that Dataset's own coordinates (skill `define-regions` makes one from factors;
  skill `cartoscope-roi-geojson` downloads one drawn in CartoScope). Each Dataset is another section, so each needs
  its own outline. Draw them by the same rule in every Dataset, and give the regions the same names.
- The marker genes of each region: a few genes known to be made by the cells of that structure and little
  elsewhere nearby. Prefer genes whose mRNA stays in the cell body. A gene whose mRNA travels into cell
  processes spreads for a biological reason.
- One or more control genes that do not belong to the structure.
- For a platform of squares or bins, the side of a square in µm.

**Steps.**

1. Measure each Dataset (commands page). Look at the map of the measured area first: the region, the ring
   around it, the background ring and the tissue. A wrong outline makes every number wrong.
2. Look at the line figure of each region: density against distance, one line per gene.
3. Put the Datasets into one figure per gene and region (commands page), and read the summaries side by side.

**How to read the numbers** (one row per region and gene):

| Number | What it says |
|---|---|
| density inside, density in the core | molecules per 100 µm²: the sensitivity. The core is the half of the region's area that lies deepest, away from the outline |
| background density | the density far outside (a ring you set; by default the outer 40 % of the measured distance) |
| contrast | core over background. When the core is not above the background by more than counting noise (3 standard errors), or is below it, the gene makes no step down at this outline, the numbers below are left empty, and the sentence says which |
| share outside | of the gene's molecules above background, the share that lies outside the outline |
| strip width | the width of the strip those outside molecules would fill at the core density, in µm. Unlike the share, it does not grow just because a region is thin |
| the 90 %, 50 % and 10 % places | where the density, with the background taken off, has fallen to that part of the core level; a place below 0 is inside the outline |
| edge width | the 10 % place minus the 90 % place, in µm: how wide the fall is. It comes with a standard error from counting noise |

- **More spread** shows as a wider edge, a wider strip and a larger share outside.
- **Trust the edge width most between platforms.** An outline drawn a few µm too wide or too narrow moves the
  share and the strip width, and it moves the 50 % place by the same amount. It does not move the edge width. A
  wobbly outline widens the edge in every platform.
- **A floor.** The edge is never sharper than the structure itself: cells sit across the outline, and the outline
  is drawn by hand or from a smoothed map. Compare platforms with each other, not with 0.
- **Squares and bins.** No spread below the side of a square can be measured.
- **Few molecules.** When the standard error of the edge width is as large as the difference between two
  platforms, there is no finding. Count the marker genes of a region together (commands page) and read that line.
- **A neighbour that also expresses the gene** raises the density outside. Leave the neighbour out of the measured
  area, or shorten the distance measured.
- **The control gene and the line of all molecules** should be flat across the outline. If they step at 0, the
  tissue itself changes there (more cells, more RNA), and part of the marker's step is not spread. The script
  says so in a note and in the caption. When all molecules fall with an edge about as wide as the markers', the
  markers' edge at this outline cannot be read as the platform's spread; compare platforms on it only side by
  side. A control gene far lower inside than outside (a gene of the cells around the structure) is not flat
  either: it shows that the tissue changes at the outline, not that it is a good control.
- The numbers describe. None is a test, and two platforms are never the same piece of tissue.

## Pitfalls

- **A broad marker cannot single out a structure.** A gene that fills half the tissue (zones, acini, alveoli) is
  context, not a main gene.
- **A strong, compact signal can be an artefact:** a tissue edge, a fold, a bright spot. Check the shape.
- **Gene names differ in case between platforms.** The script matches without regard to case and reports the
  spelling each Dataset uses.
- **The fields are chosen by eye.** They are not registered to each other; say so with the figure.
- **Two panels never show the same piece of tissue.** Differences between panels mix the platform, the sample and
  the place.
