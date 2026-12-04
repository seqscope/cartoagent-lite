---
name: cross-platform-benchmark
description: >
  Show the same tissue regions on three or more technologies in one figure per tissue: one field per technology
  at one size in µm, 2 to 4 named neighbouring regions with one marker gene and colour each, the same genes on
  every panel, a scale bar, a legend that names each region, and a caption file. Use for "compare platforms on
  this tissue", "cross-platform gene figure", "the same regions on every technology".
---

<!-- This file is kept in cartoagent-lite (skills/cross-platform-benchmark/). -->

# The same regions on every technology

The input is a set of Datasets of one tissue, measured with different technologies. The output is **exactly one
figure per set**: a panel per technology, each showing the same few named regions that lie next to each other, in
a field of the same size in µm, with the same genes in the same colours and dot sizes, and a scale bar on every
panel. What differs between two panels is then the technology, and not the region, the stage or the genes.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. The molecules of each field are read with punkst;
where no punkst can run they are read with Python, which is slower.

**What it does not do.** No browser and no screenshot: every panel is drawn from the data. Nothing is published
and no git commit is made. The skill draws no page of its own: the session's results are handed over as the
agent's instructions say for every analysis (in cartoagent-lite: one summary page and one ZIP, skill
`present-results`). The caption is a text file beside the figure, never text inside it.

**A measure, too.** How far the molecules of marker genes lie beyond the outline of their structure, per platform,
is measured by skill `boundary-spread`: a table and a line figure, not a panel.

**Whose judgement.** The script counts, checks and draws. Which Dataset stands for a technology, which regions,
which genes and which field are choices you make with the user, from references and from looking at the tissue.
There is no standard score for "a good spatial marker", and this skill does not offer one. Write each choice and
its reason into the selection file that the first command starts.

## The rules of a figure, and their numbers

A set gets a figure only when all of these hold. Every number is the default of a setting with a name; the
commands page gives the option that states another number, and a prompt that states one is followed.

| Rule | Default | Name of the setting |
|---|---|---|
| The same regions are shown on at least this many technologies | 3 | minimum panels |
| The figure combines at least this many named regions | 2 | minimum regions |
| The figure shows at most this many genes, one colour each | 5 | maximum genes |

- **Normal samples only.** A diseased, injured, inflamed, reactive or mutant sample is never a panel.
- **One stage.** Adult with adult, and embryonic or fetal sections only when they are of the same day. When the
  stages differ there is no figure.
- **One group of organisms:** human with other primates, mouse with rat and other rodents. The two groups are
  never in one figure. Species of one group share a figure unless the user asks for one species per figure; when
  a figure mixes species, every panel's label names its species, and the summary line says so.
- **Every gene on every panel.** Each gene of the figure, whatever its role, is measured (listed, with
  molecules) in every Dataset of the figure. A gene is never swapped for another on one panel. No gene is
  kept on the side to outline the tissue where a panel lacks it.
- **One panel per technology.** Never two panels of one Dataset or of one technology in a figure; the minimum
  counts technologies.
- **Exactly one figure per set.** It combines the regions. Make no figure options, no second figure for the same
  field with other genes, and no second figure for another region of the same tissue: that region goes into the
  one figure, or it is left out.

**A set that cannot give such a figure gets one line, and no steps.** The line names the tissue, the group of
organisms, the number of technologies and the rule that failed. Decide first what the survey's tables already
tell (skill `catalog-survey`: the number of technologies with a normal section of the whole organ, the stage,
whether the sections hold the same region; its table of sets says yes or no in the column `meets_figure_rule` and
gives the reason in `figure_rule_failed`): a set that fails there gets no gene table, no overview and no figure.
A set that fails later, at the gene table or on the overview, keeps that one working step and gets the same one
line. "No figure" is a result. Never use the draw command's override to get a picture for such a set.

## 1 · The Datasets: one per technology

- **A technology is a platform, its chemistry and its preparation.** Two chemistries of one platform, or fresh
  frozen and FFPE, are two technologies. Skill `catalog-survey` lists the technologies of a tissue.
- **Choose only among the Datasets the survey counts for the figure** (its column `counts_for_figure` is yes;
  for an embryonic or fetal set these are the Datasets of one day, `figure_day`).
- **Keep one Dataset per technology:** the normal section that holds the same regions as the others, cut the same
  way. Prefer whole regions over more molecules, unless the difference in molecules is large.
- **Drop a Dataset whose tissue does not hold the regions,** and say so.
- **Check that each section is the tissue its label says.** Look at its most abundant genes and at the overview.
  A section labelled as one organ can hold its neighbour, and that decides what the set can compare.
- **Likely copies and unstated stages.** Where the survey (skill `catalog-survey`) marks Datasets as likely
  copies of one deposit, use one of each group. Where it gives the stage as "not stated", read it from the genes
  (embryonic against adult globins, late differentiation markers) and let the panel's label say how the stage is
  known: "adult by genes", or "stage not stated" when the genes do not tell. Never a bare "adult" for such a
  panel.
- **One Dataset can hold several sections** (serial sections, tissue microarray cores). Choose the field in one
  intact, normal-looking section.
- **Expansion assays.** Some assays expand the tissue, and their coordinates are tissue µm times the factor. The
  script has a small table of such platforms. Check every Dataset against it before you choose fields: read the
  field's centre in the Dataset's own coordinates, and the script draws the same tissue area as in the other
  panels. Check that the larger field still lies inside the tissue.

## 2 · The regions and the candidate genes

- **One field holds 2 to 4 named regions that lie next to each other,** each a named piece of anatomy: the
  dentate gyrus, CA1 and CA3 of the hippocampus; the glomerulus, the proximal tubule and the collecting duct of
  the kidney cortex; the follicle, the germinal centre and the T-cell zone of a lymph node. A kind of tissue
  ("cartilage", "muscle", "epithelium") is not a region: two sections can both hold it and still show different
  things.
- **The neighbouring regions are each other's landmarks.** No extra gene is needed only to outline the tissue.
- **One marker gene and one colour per region.** Two cell types of one region are one region; choose the gene
  that draws its shape.
- The regions together span about 0.5 to 3 mm, so that one field holds them all and each is still wide enough to
  see.
- List, from the literature, two or more genes known to mark each region, the preferred first. For each, write
  the region it marks and one reference. A well-known marker helps the figure read well, but it is not required.
- **A broad marker cannot single out a region.** A gene that fills half the tissue is drawn last, small and
  transparent, or left out.

## 3 · Which genes each Dataset has: the gene table

Make the gene table from the candidate genes grouped by region (commands page). For each region it says which
genes are measured on every Dataset and, for the others, which Datasets lack them. Then it gives one line of
advice, by this rule:

1. For each region take a gene that is measured on every Dataset.
2. While fewer regions than the minimum have such a gene, a technology that lacks the gene of one more region is
   left out, named, as long as the minimum number of technologies stays.
3. A region that still has no gene on every Dataset that stays is dropped. The line says when leaving a named
   technology out would keep it. Unless the user asks otherwise, follow the advice as printed (it keeps the
   technologies once the minimum of regions is reached), and say in the summary that the other way was open.
4. With fewer regions than the minimum there is no figure: the set gets its one line.

The command starts the spec of the figure with the chosen genes, each with its region, and without a panel for a
Dataset that was left out. Name every technology that was left out, and why, in the selection file and in the
summary line of the set.

**What a targeted panel that lacks a marker means.** A targeted panel (a few hundred to a few thousand genes)
measures only the genes on its list. A gene that is not on the list has no molecules there because it was not
measured. That says nothing about the tissue and nothing about the sensitivity of the platform:

- never read the absence as low expression, and never draw that panel empty for the gene;
- never show the region on that one panel through another gene: the panels would then differ in the gene, and
  the reader could not tell that from a difference between technologies;
- choose another gene of the region that every panel has, or leave the technology out by name, or drop the
  region (the rule above).

More about what a Dataset has of a gene:

- **Whole-transcriptome platforms:** a gene with a few thousand molecules in the whole section gives a faint but
  recognisable shape. A few hundred usually does not.
- **Very highly expressed genes** are often left off imaging panels. Expect them on sequencing platforms only.
- **Listed is not measured.** A gene can be listed for a Dataset and have no molecule at all, or the Dataset can
  give no counts for it. The gene table shows both as states of their own. Treat a gene listed with no molecules
  like a gene the panel lacks. A gene listed without counts is not taken for a gene the Dataset lacks: the advice
  keeps it and names it, and you look at the overview before you rely on it; the draw command judges it on the
  molecules of the field.

## 4 · One field per Dataset

- **One field size for all panels,** in µm of tissue, large enough to hold all the regions. Fill in every value
  the started spec leaves open (the field size, every centre, what each gene marks); the draw command does not
  draw a spec that still holds them.
- **Find the fields on one overview sheet** of the set (commands page): all Datasets on one sheet, each under its
  technology, with the genes of the started spec. Draw it into the gene table's step, so that the set has one
  working step. The whole-section overview is a thinned copy: use it to find the place, never to count.
- **On the overview, check by eye before any figure:** every section is the organ its label says, and at least
  the minimum number of regions are each recognisable in the sections of the same technologies, at least the
  minimum number of them. If not, the set gets its one line and no figure.
- **Take the fields where the regions are cut the same way.** A structure cut along in one section and across in
  another does not compare. If the minimum number of technologies cannot be matched, the set gets its one line.
- **Check where each field lies.** The draw command also writes a picture of every Dataset's whole section with
  the field as a box. Look at it: it shows a field that sits in the wrong organ, on the edge of the tissue or in
  another part of the section than in the other panels.
- **Turn and mirror a panel** so that the regions face the same way in all of them. Where a region is too faint
  to orient, use anatomy (which side is the capsule, the midline, the lumen).
- **Similar place, not similar size:** take the same position in the organ in every section.

## 5 · Dots and colours

- Each gene has one dot radius in µm and one opacity, the same in every panel. Tune them on three panels: the
  densest, the sparsest and one in between. The dense panel must not fill up, and the sparse one must stay
  visible.
- List the genes top first: the sparsest marker on top, the most abundant last, smaller and more transparent.
- Colours in this order: magenta, yellow, cyan, white, then orange. Every colour must be told apart at a glance.
- Write the region each gene marks into the spec as a short name. The legend then reads "region: GENE", and the
  title and the caption are built from the regions. Two genes that name one region (in any capitals) stop the
  draw command.
- **The number of molecules in a field can differ many-fold between panels.** Keep one setting per gene all the
  same, and do not scale dots per panel unless the user asks for it.
- **The draw command says when a panel is full, nearly empty, or partly outside the tissue,** and the coverage
  table gives, per panel and gene, the share of the field under dots and the share that is tissue. A full panel
  shows a colour, not a region: make the dots smaller or more transparent for every panel. A nearly empty panel
  shows nothing: say so, or leave the technology out by name. A field partly outside the tissue is moved.
- **A ratio of counts between two panels describes those two fields.** Never write it as the sensitivity or the
  depth of a platform, and give no cause for it: the two fields differ in sample, place, section thickness and
  panel as well as in platform. Write "this field holds about N times the molecules of that one", and stop
  there.

## 6 · Draw, look, and check every panel and region

1. **Draw the figure** as a step of its own (commands page). The draw command checks the rules first and stops,
   with one sentence for each rule that fails: a gene that is not measured on every panel, two panels of one
   technology, fewer technologies than the minimum, fewer regions than the minimum, a region with two genes; and,
   once the fields are read, a field with no molecule of the genes, or a gene with molecules in the fields of
   fewer panels than the minimum. Mend the spec by the rule of section 3, move a field, or give the set its one
   line.
   The command has an override that draws all the same. Its picture is working material whose caption begins by
   saying that it is not a comparison: do not use it to make a figure for a set that fails, and never describe
   such a picture as a comparison.
2. **Look at every panel and at the grid.** Check that the scale bars have the same length, that every entry of
   the legend is drawn, and that the coverage table shows every gene as measured on every panel.
3. **Write, for every panel and every region, "seen: yes", "no" or "cannot tell",** with a few words on what is
   there. Judge the named region, not the tissue around it.
   - A panel whose field misses the regions is moved and drawn again (the others are kept).
   - **A region seen ("yes") on fewer panels than the minimum number of panels is taken out of the spec, and the
     figure is drawn once more.** Once, not in rounds.
   - **With fewer regions left than the minimum, there is no figure:** delete the figure's step folder, and give
     the set its one line.
   - "Cannot tell" stays in the figure and is said in the text.
4. **A halo or a blur around a structure** is described as what is seen: "looks blurred in this picture", "has a
   halo in this picture". Give no distance, and no cause: not "diffusion", not "a large structure". A picture
   cannot tell spread from a thick section, a large structure or dense dots. Name the set as a candidate for the
   spread measure (skill `boundary-spread`), which is the place for a number.
5. Complete the selection file: the Datasets chosen and left out, the regions and genes with their references,
   the fields, the line per panel and region, and what the user decided or what you chose in their place.
6. **The summary line of a figure** names the tissue and the group of organisms, the technologies shown and those
   left out, the regions with gene and colour, and in one sentence what differs between the technologies.

## Steps: two per set

One working step (the gene table, with the overview sheet drawn into the same step) and one figure step. A set
without a figure has at most the working step. Do not give the overview, a crop or the check of the fields a step
of its own.

## Pitfalls

- **A strong, compact signal can be an artefact:** a tissue edge, a fold, a bright spot. Check the shape.
- **Gene names differ in case between platforms.** The script matches without regard to case and reports the
  spelling each Dataset uses.
- **The fields are chosen by eye.** They are not registered to each other; say so with the figure.
- **Two panels never show the same piece of tissue.** Differences between panels mix the platform, the sample and
  the place. A ratio of counts between two panels is about those two fields, never about what a platform can
  detect.
- **Records that are squares.** On a platform that reports counts per square, the script draws the molecules of a
  square at random places inside it, and the caption says so. It is a way of drawing, not data.
- **A spec in the earlier form** (one structure, genes without regions, a marker added for one panel) is still
  read. It is drawn only when it meets the rules above, except the minimum of regions, which is asked only of a
  spec whose genes name regions.
