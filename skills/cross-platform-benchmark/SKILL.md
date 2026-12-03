---
name: cross-platform-benchmark
description: >
  Show the same structure in every platform at one magnification with the same few genes: a gene table, panels
  with scale bars, one grid figure and its caption. Use for "compare platforms on this tissue", "cross-platform
  gene figure".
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

**What it does not do.** No browser and no screenshot: every panel is drawn from the data. No HTML report, nothing
is published, and no git commit is made. The caption is a text file beside the figure, never text inside it.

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

## Pitfalls

- **A broad marker cannot single out a structure.** A gene that fills half the tissue (zones, acini, alveoli) is
  context, not a main gene.
- **A strong, compact signal can be an artefact:** a tissue edge, a fold, a bright spot. Check the shape.
- **Gene names differ in case between platforms.** The script matches without regard to case and reports the
  spelling each Dataset uses.
- **The fields are chosen by eye.** They are not registered to each other; say so with the figure.
- **Two panels never show the same piece of tissue.** Differences between panels mix the platform, the sample and
  the place.
