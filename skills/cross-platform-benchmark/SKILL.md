---
name: cross-platform-benchmark
description: >
  Show the same structure in every platform at one magnification with the same few genes: a gene table, panels
  with scale bars, one grid figure and its caption. Use for "compare platforms on this tissue", "cross-platform
  gene figure", "the same structure on every technology".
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

**A measure, too.** How far the molecules of marker genes lie beyond the outline of their structure, per platform,
is measured by skill `boundary-spread`: a table and a line figure, not a panel.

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
- **Likely copies and unstated stages.** Where the survey (skill `catalog-survey`) marks Datasets as likely
  copies of one deposit, use one of each group. Where it gives the stage as "not stated", the panel's label says
  how the stage is known: the stage read from the genes with "by genes" ("adult by genes"), or "stage not
  stated" when the genes do not tell. Never a bare "adult" for such a panel.
- **One Dataset can hold several sections** (serial sections, tissue microarray cores). Choose the field in one
  intact, normal-looking section.
- **Expansion assays.** Some assays expand the tissue, and their coordinates are tissue µm times the factor. The
  script has a small table of such platforms. Check every Dataset against it before you choose fields: read the
  field's centre in the Dataset's own coordinates, and the script draws the same tissue area as in the other
  panels. Check that the larger field still lies inside the tissue.

## 2 · The structure and the candidate genes

- Choose a structure that every section holds and that spans about 0.3 to 1.5 mm. A smaller one needs a higher
  magnification than the rest; a larger one does not fit a panel.
- **A structure is one named piece of anatomy at one place:** the glomeruli of the outer cortex, the granule
  layer of the dentate gyrus, the crypts of the distal colon. A kind of tissue ("cartilage", "muscle",
  "epithelium") is not a structure: two sections can both hold it and still show different things.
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
- **Listed is not measured.** A gene can be listed for a Dataset and have no molecule at all, or the Dataset can
  give no counts for it. The gene table shows both as states of their own, and neither counts as "on every
  panel". Treat a gene listed with no molecules like a gene the panel lacks: an empty panel then says nothing
  about the tissue. Where the counts are not available, look at an overview before you rely on the gene.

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

**First look for a gene that every panel has.** A figure compares only when at least one main or added gene is
measured in every Dataset, and every Dataset has at least two of the genes. The gene table names the genes that
are on every panel. With none, try other markers of the structure (section 3b), or drop the Dataset that lacks
them. If there is still none, **do not draw the figure**: name the set as not compared, with the reason, in one
sentence. The draw command refuses such a figure and says why. It can be overruled (commands page) for a picture
that is wanted all the same; its caption then begins by saying that it is not a comparison, and you must not
describe it as one.

For each gene set that is left, count the Datasets where every gene is present and abundant, and the Datasets
where the structure has the same shape. Rank the gene sets by:

1. the number of Datasets covered (all is best);
2. the number where the structure is whole at the chosen magnification;
3. whether the genes are well-known markers.

- Each option should be a different structure or gene set, not a small variant of another.
- Sequencing and imaging platforms often split. A gene that only the sequencing platforms have is a fair main
  gene only when the imaging panels still share another main or added gene with the rest (section 3b), and the
  caption then says which panels lack it. Without such a shared gene, either leave the imaging panels out (a
  figure of the sequencing platforms, the others named as not compared) or draw nothing.
- **With the user there:** show the options and let them choose.
- **In a run without stops** (nobody to ask): draw one figure per set of Datasets, the option that ranks first.
  Draw a second figure only for a different structure that every kept section holds, never for a variant of the
  first. Say in the notes that the choice was yours.
- **"Not drawn" is a result.** When fewer than two sections hold the structure (section 7), or no gene is shared,
  write one sentence that says so and draw nothing.

## 5 · One field per Dataset

- **One field size for all panels,** in µm of tissue: the largest instance of the structure fits whole, and the
  smallest still fills a good part of the panel.
- **Find the field on an overview** (commands page), then on a crop at full detail. One command draws all
  Datasets of the set on one sheet, each under its technology, as one step: do that instead of one overview per
  Dataset. The whole-section overview is a thinned copy: use it to find the place, never to count.
- **Check where each field lies.** The draw command also writes a picture of every Dataset's whole section with
  the field as a box. Look at it: it shows a field that sits in the wrong organ, on the edge of the tissue or in
  another part of the section than in the other panels.
- **Turn and mirror a panel** so that the structure faces the same way in all of them. Where the structure is too
  faint to orient, use anatomy (which side is the capsule, the midline, the lumen).
- **Similar place, not similar size:** take the same position in the organ in every section.

## 6 · Dots and colours

- Each gene has one dot radius in µm and one opacity, the same in every panel. Tune them on three panels: the
  densest, the sparsest and one in between. The dense panel must not fill up, and the sparse one must stay
  visible.
- List the genes top first: the sparsest marker on top, the context gene last, smaller and more transparent.
- **The number of molecules in a field can differ many-fold between panels.** Keep one setting per gene all the
  same, and do not scale dots per panel unless the user asks for it.
- **The draw command says when a panel is full, nearly empty, or partly outside the tissue,** and the coverage
  table gives, per panel and gene, the share of the field under dots and the share that is tissue. A full panel
  shows a colour, not a structure: make the dots smaller or more transparent for every panel. A nearly empty
  panel shows nothing: say so, or drop it. A field partly outside the tissue is moved.
- **A ratio of counts between two panels describes those two fields.** Never write it as the sensitivity or the
  depth of a platform, and give no cause for it: the two fields differ in sample, place, section thickness and
  panel as well as in platform. Write "this field holds about N times the molecules of that one", and stop
  there.

## 7 · Draw, look, choose

1. Draw the figure (commands page).
2. **Look at every panel and at the grid.** Check that the scale bars have the same length, that every gene of
   the legend is drawn, and that the coverage table lists as missing only genes the platform lacks.
3. **Write one line per panel: "structure seen: yes", "no" or "cannot tell",** with a few words on what is
   there. Judge the structure named in section 2, not the tissue around it.
   - A "no" panel is moved to a field that holds the structure and drawn again (the others are kept), or it is
     dropped from the figure, and the notes say so.
   - "Cannot tell" stays in the figure and is said in the text.
   - **Fewer than two "yes" panels: there is no figure.** Write one sentence instead.
4. **A halo or a blur around a structure** is described as what is seen: "looks blurred in this picture", "has a
   halo in this picture". Give no distance, and no cause: not "diffusion", not "a large structure". A picture
   cannot tell spread from a thick section, a large structure or dense dots. Name the set as a candidate for the
   spread measure (skill `boundary-spread`), which is the place for a number.
5. With the user there, show the preview picture with the caption and the coverage table, and let them choose
   among options. In a run without stops, keep to one figure per set (section 4).
6. Complete the selection file: the Datasets chosen and not chosen, the genes with their references, the fields,
   the line per panel, and what the user decided or what you chose in their place.

## Pitfalls

- **A broad marker cannot single out a structure.** A gene that fills half the tissue (zones, acini, alveoli) is
  context, not a main gene.
- **A strong, compact signal can be an artefact:** a tissue edge, a fold, a bright spot. Check the shape.
- **Gene names differ in case between platforms.** The script matches without regard to case and reports the
  spelling each Dataset uses.
- **The fields are chosen by eye.** They are not registered to each other; say so with the figure.
- **Two panels never show the same piece of tissue.** Differences between panels mix the platform, the sample and
  the place. A ratio of counts between two panels is about those two fields, never about what a platform can
  detect.
- **Records that are squares.** On a platform that reports counts per square, the script draws the molecules of a
  square at random places inside it, and the caption says so. It is a way of drawing, not data.
