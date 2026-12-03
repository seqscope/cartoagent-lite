---
name: boundary-spread
description: >
  Measure how far the molecules of marker genes spread beyond the outline of their structure, per platform: the
  density by the distance from the outline over the whole region, the share outside, the edge width, and one line
  figure with a line per Dataset. Use for "lateral diffusion", "signal outside the layer", "how far does this
  gene spread", "is the halo real", "compare spread between platforms".
---

<!-- This file is kept in cartoagent-lite (skills/boundary-spread/). -->

# How far a marker gene spreads beyond its structure

Use this when the question is the lateral spread of a platform: a marker gene belongs to one structure (a cell
layer, a nucleus, a gland), and on a perfect platform its molecules would stop at the structure's outline. How
much of the signal lies just outside, and how fast does it fall off? Together with the density inside the
structure (the sensitivity), this is a number per platform to set beside the panels of skill
`cross-platform-benchmark`. A set of panels in which a structure looks blurred or has a halo is a candidate for
this measure: a picture gives no distance, and this measure does.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. The molecules of a box around each region are
read with punkst; where no punkst can run they are read with Python, which is slower.

**What it does not do.** It places no outline: the regions come from you. No browser and no screenshot. Nothing is
published and no git commit is made. The skill draws no page of its own: the session's results are handed over as
the agent's instructions say for every analysis (in cartoagent-lite: one summary page and one ZIP, skill
`present-results`). The caption is a text file beside each figure, never text inside it. It does not line the
Datasets up with each other, and it runs no test.

**Whose judgement.** The script counts and draws. Which structure, which outline, which marker and control genes
are choices you make with the user, from references and from looking at the tissue. Write each choice and its
reason into the notes of the step.

## 1 · What it measures

**The whole region is measured.** Every molecule of the gene near the region counts, by its distance to the
nearest point of the region's outline: below 0 inside, above 0 outside. The area of each distance band is the true
area of that band around the region, whatever its shape, with holes and several parts. No strip is placed by
hand, so nothing depends on where a strip would have been put.

## 2 · What you need per Dataset

- The region as an outline file in that Dataset's own coordinates (skill `define-regions` makes one from factors;
  skill `cartoscope-roi-geojson` downloads one drawn in CartoScope). Each Dataset is another section, so each needs
  its own outline. Draw them by the same rule in every Dataset, and give the regions the same names.
- The marker genes of each region: a few genes known to be made by the cells of that structure and little
  elsewhere nearby. Prefer genes whose mRNA stays in the cell body. A gene whose mRNA travels into cell
  processes spreads for a biological reason.
- One or more control genes that do not belong to the structure.
- For a platform of squares or bins, the side of a square in µm.

## 3 · Steps

1. Measure each Dataset (commands page). Look at the map of the measured area first: the region, the ring
   around it, the background ring and the tissue. A wrong outline makes every number wrong.
2. Look at the line figure of each region: density against distance, one line per gene.
3. Put the Datasets into one figure per gene and region (commands page), and read the summaries side by side.

## 4 · How to read the numbers

One row per region and gene:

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
