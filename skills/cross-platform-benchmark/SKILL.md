---
name: cross-platform-benchmark
description: >
  Show the same tissue regions on several technologies in one figure: one field per technology at one size in
  µm, a few named neighbouring regions with one marker gene and colour each, the same genes on every panel, a
  scale bar, a legend and a caption file. Also two named technologies, or conditions or days side by side.
  Use for "compare platforms on this tissue", "cross-platform gene figure", "the same regions
  on every technology".
---

<!-- This file is kept in cartoagent-lite (skills/cross-platform-benchmark/). -->

# The same regions on every technology

The input is a set of Datasets of one tissue, measured with different technologies. The output is a figure: a
panel per technology, each showing the same few named regions that lie next to each other, in a field of the same
size in µm, with the same genes in the same colours and dot sizes, and a scale bar on every panel. What differs
between two panels is then the technology, and not the region or the genes.

**Commands.** If `reference/cartoagent.md` is in this folder, follow it. Otherwise follow `reference/lite.md`.

**Where it runs.** Anywhere that can read CartoStore over https. The molecules of each field are read with punkst;
where no punkst can run they are read with Python, which is slower.

**What it does not do.** No browser and no screenshot: every panel is drawn from the data. Nothing is published
and no git commit is made. The skill draws no page of its own: the session's results are handed over as the
agent's instructions say for every analysis (in cartoagent-lite: one summary page and one ZIP, skill
`present-results`). The caption is a text file beside the figure, never text inside it.

**A measure, too.** How far the molecules of marker genes lie beyond the outline of their structure, per platform,
is measured by skill `boundary-spread`: a table and a line figure, not a panel.

**Whose judgement.** The user's request comes first. The script counts, checks and draws. Which Dataset stands
for a technology, which regions, which genes and which field are choices you make from the request, from
references and from looking at the tissue. There is no standard score for "a good spatial marker", and this skill
does not offer one. Write each choice and its reason into the selection file that the first command starts.

## Before you start: say which defaults you apply

This skill has two kinds of rule, and they are kept apart below.

- **What makes the comparison sound** is always kept. Without it the panels cannot be compared at all.
- **Defaults** apply only where the user did not say. A request changes any of them, and the figure that results
  is a normal result.

Before the first command, tell the user in a few lines which defaults you apply to this request, and how to state
another ("I show normal samples only, one stage, at least 3 technologies and 2 regions with one gene each, one
figure per tissue, and I take a region out when fewer than 3 panels show it; say so if you want something else").
Leave out the defaults that the request already settled. A default must not
silently remove or reshape what the user asked for: when a default and the request disagree, the request wins,
and you say where they differed.

**Do not be stricter than the rules.** Apply each rule as it is written. A Dataset that is doubtful under a rule
is kept, and the doubt is said. Do not add a rule of your own (a published age, whole organs only, one more check)
to what the user or this page says.

**In the notes, list the rules applied** under the heading `## Rules applied`: each rule that decided which Datasets or technologies are in the figure,
where it came from (the user's request, a default, or always kept for the rules of the next section) and how many Datasets it left out.

## What makes the comparison sound (always)

These hold for every figure, whatever the request. The draw command checks the first one.

1. **The same genes on every panel.** Each gene of the figure, whatever its role, is measured (listed, with
   molecules) in every Dataset of the figure. A gene is never swapped for another on one panel. No gene is
   kept on the side to outline the tissue where a panel lacks it.
2. **One field size in µm** for all panels.
3. **One dot size and one opacity per gene,** the same in every panel.
4. **A scale bar on every panel,** of the same length.
5. **No ratio of counts as sensitivity.** A ratio of counts between two panels describes those two fields. It is
   not the sensitivity or the depth of a platform.
6. **No cause for a halo or a blur.** Say what is seen in the picture. A picture cannot tell spread from a thick
   section, a large structure or dense dots.

A request that would break one of these (another gene on one panel, a larger field for one technology, dots
scaled per panel) is not a comparison. Say so before drawing, and offer the nearest figure that keeps the rule.
If the user still wants the picture, the draw command's override draws it: its caption begins by saying that it is
not a comparison, and it is working material. This override is for such a picture only. It is not the way to
change a default.

## Defaults, when the user did not say

| Default | Value | How a request changes it |
|---|---|---|
| Technologies in a figure | at least 3 | The user names two technologies, or asks for any other number: set the minimum of panels (commands page). The figure is a normal result. |
| Regions in a figure | at least 2, usually 2 to 4 | The user asks for one region, or names the regions: set the minimum of regions to the number asked for. |
| Genes in a figure | at most 5, one colour each | The user asks for more: set the maximum of genes, and give each further gene a colour. |
| Genes per region | one | The user asks for two or more genes of one region: set the number of genes per region (commands page). Each gene has a colour of its own, and the legend names the region with each. |
| Which regions | named pieces of anatomy that lie next to each other in one field, about 0.5 to 3 mm together | The user names the regions: take them as named, also a kind of tissue ("cartilage") or regions that lie farther apart. Make the field large enough for all of them, and say in one sentence what the figure then shows less well. |
| A region that few panels show | taken out when it is seen on fewer panels than the minimum of technologies, and the figure is drawn once more | The user names the regions, or says to keep it: it stays, and you say on how many panels it is seen. |
| Samples | normal only: not diseased, injured, inflamed, reactive or mutant | The user asks for diseased beside normal, or for a disease: those Datasets are panels, and each panel's label says its condition. |
| Stage | one stage: adult with adult, embryonic or fetal sections of the same day | The user asks for several days or stages: each panel's label says its day. |
| Organisms | one group: human with other primates, mouse with rat and other rodents; species of one group share a figure | The user asks for one species, or for the two groups side by side: do it, and let every panel's label name its species. |
| Panels per technology | one | The user asks for conditions, days or two sections side by side on one technology: the spec says which of these the panels differ in (commands page), and every panel's label says it. |
| Figures per tissue | one, with all regions together | The user asks for a figure per region, or for a second gene set: draw each as a figure step of its own. |
| How many technologies are shown | every technology that qualifies, however many | The user sets a limit, or names the technologies. |
| Section | any section that holds the regions, whole organ or part | The user asks for whole organs only. |
| A stage that is not stated | taken as adult, and the panel is marked "stage not stated" | The user says how to treat it. |
| Technology names | as the catalog survey names them (platform, chemistry, preparation), not split further | The user gives the settings file of their own survey, or asks for a finer split. |
| A preparation that is not stated | the Dataset stays as a panel, marked "preparation not stated"; beside a Dataset of the same platform whose preparation is stated it adds no technology to the count, as the survey counts them | The user says what the preparation is (write it as the panel's technology), or gives a settings file in which it counts. |

Where a figure mixes species, conditions or days, the summary line says so.

**A section can be a panel when it holds the regions of the figure,** whether it is the whole organ or a part of
it. A hippocampus-only section is a good panel for a hippocampus figure. Mark such a panel ("part section:
hippocampus"). Do not leave a Dataset out because its section is a half, a core, a strip or a capture area.

**A Dataset whose name states no stage** is taken as adult (the survey groups it so), unless its name, its genes
or its anatomy say otherwise. Mark its panel "stage not stated". Do not ask for a published source of the age.

**Technologies are named as the survey names them** (skill `catalog-survey`): two chemistries of one platform, or
fresh frozen and FFPE, are two technologies. Do not split them further (by chip, by run, by version of a kit)
unless the user asks. A Dataset whose name does not state the preparation may be of the same technology as a
Dataset of its platform that does. It is kept and shown, and it is not counted as one technology more: the title
then reads "on N technologies (M panels)", and the caption names the panels.

## What to do with a specific request

Each of these is done as asked, as a normal result and not as working material. Add one sentence on what the
figure can and cannot show. The commands page gives the options and spec keys for each.

- **Two named technologies.** Draw the two panels. *It shows the same regions side by side on the two; with two
  panels it cannot tell a difference between the technologies from a difference between the two samples.*
- **One region and one gene on every technology.** Draw it with every technology that measures the gene. *It
  shows where that gene's molecules lie in each; with no neighbouring region there is no second landmark for
  where the field sits.*
- **Diseased beside normal on one technology.** Two panels of one technology, each labelled with its condition.
  *It shows the two fields side by side; it is not a test of the disease, and a difference can come from the
  sample or the place of the field.*
- **Several days of an embryo.** One panel per day, on one technology or on several, each labelled with its day.
  *It shows the same genes at each day; the anatomy changes between days, so the fields match in place only
  roughly.*
- **Two sections of one technology.** One panel per section, each labelled with which section it is (the number
  of the section, the donor, the plane). *It shows how much two sections of one technology differ; it cannot
  tell a difference between sections from a difference between the two samples or fields.*

**When a name the user gave covers several technologies.** "Xenium" or "Visium HD" can each be several of the
survey's technologies (two chemistries, fresh frozen and FFPE). The number of panels the user asked for stands:
for "compare A and B" take one Dataset for A and one for B, the two that are most alike in preparation and that
hold the regions, say which you took, and name the others that exist. Do not turn two panels into five without a
word, and do not pick without saying. If the user wants every technology under the two names, show them all.

If a request cannot be met at all (no Dataset has the tissue, no gene of the region is measured on the
technologies named), say so in one line and give the nearest thing that can be done.

## 1 · The regions and the candidate genes, first

Choose the regions before the Datasets.

- **Take the regions the user named.** Otherwise choose the group of named regions that the most technologies
  hold: look at what the sections of the tissue hold (skill `catalog-survey` lists the Datasets of a tissue and
  the part of the organ each holds), and prefer a group that the part sections hold too.
- **Regions the user named are taken as named,** whatever the next three points say: those are for a choice of
  your own. If a named region is a kind of tissue, or the named regions lie far apart, draw them all the same, in
  a field large enough for all, and say what the figure shows less well for it.
- **When the choice is yours, one field holds the regions, next to each other,** each a named piece of anatomy:
  the dentate gyrus, CA1 and CA3 of the hippocampus; the glomerulus, the thick ascending limb and the collecting
  duct of the kidney; the follicle, the germinal centre and the T-cell zone of a lymph node. Do not choose a kind
  of tissue ("cartilage", "muscle", "epithelium") as a region of your own: two sections can both hold it and
  still show different things.
- **The neighbouring regions are each other's landmarks.** No extra gene is needed only to outline the tissue.
- **One marker gene and one colour per region.** Two cell types of one region are one region; choose the gene
  that draws its shape. This is a default: a user who asks for two genes of one region gets both.
- When the choice is yours, the regions together span about 0.5 to 3 mm, so that one field holds them all and
  each is still wide enough to see.
- List, from the literature, two or more genes known to mark each region, the preferred first. For each, write
  the region it marks and one reference. A well-known marker helps the figure read well, but it is not required.
- **A broad marker cannot single out a region.** A gene that fills half the tissue is drawn last, small and
  transparent, or left out.

## 2 · The Datasets: one per technology, among all whose section holds the regions

- **Consider every Dataset of the tissue whose section holds the regions,** part sections included. The survey's
  tables are a list to start from, not a filter: a column there that says a Dataset does not count for a figure
  was made with the survey's settings, and does not decide this figure.
- **By default one Dataset per technology:** a normal section that holds the regions, cut the same way as the
  others. Prefer whole regions over more molecules, unless the difference in molecules is large.
- **Show every technology that qualifies,** however many, unless the user set a limit.
- **Leave a Dataset out only when its section does not hold the regions at all,** or when it fails a rule above,
  and say which. When you cannot tell from the name, look at the overview before you decide.
- **Check that each section is the tissue its label says.** Look at its most abundant genes and at the overview.
  A section labelled as one organ can hold its neighbour.
- **Likely copies.** Where the survey marks Datasets as likely copies of one deposit, use one of each group.
- **One Dataset can hold several sections** (serial sections, tissue microarray cores). Choose the field in one
  intact section.
- **Expansion assays.** Some assays expand the tissue, and their coordinates are tissue µm times the factor. The
  script has a small table of such platforms. Read the field's centre in the Dataset's own coordinates, and the
  script draws the same tissue area as in the other panels. Check that the larger field still lies inside the
  tissue.

## 3 · Which genes each Dataset has: the gene table

Make the gene table from the candidate genes grouped by region (commands page). For each region it says which
genes are measured on every Dataset and, for the others, which Datasets lack them. Then it gives one line of
advice, by this rule:

1. For each region take a gene that is measured on every Dataset.
2. While fewer regions than the minimum have such a gene, a technology that lacks the gene of one more region is
   left out, named, as long as the minimum number of technologies stays.
3. A region that still has no gene on every Dataset that stays is dropped. The line says when leaving a named
   technology out would keep it.
4. With fewer regions than the minimum, the line reads "no figure" and gives the reason.

**Which way to go when a technology lacks a region's gene.** First look for another gene of that region that all
have, and add it to the candidates. If there is none, either a region or a technology has to go. The request
decides which:

- the request says which it prefers ("prefer keeping technologies", "all three regions on every panel"): do
  that;
- the user named the regions and did not name the technologies: keep the regions. Set the minimum of regions to
  their number, and the advice leaves out, by name, the technologies that lack a gene;
- the user named the technologies, or asked for every technology, and the regions were your choice: follow the
  advice as printed. It keeps the technologies once the minimum of regions is reached;
- the user named both and did not say which to prefer: this choice changes the result. Give the user the two
  ways, each with what it leaves out. If the user asked not to be stopped, follow the advice as printed, which
  keeps the technologies.

Whichever way, say near the top of the summary which technologies or regions were left out, why, and what the
other way would have kept. Never leave out a region or a technology the user named without saying so there.

The command starts the spec of the figure with the chosen genes, each with its region, and without a panel for a
Dataset that was left out.

**What a targeted panel that lacks a marker means.** A targeted panel (a few hundred to a few thousand genes)
measures only the genes on its list. A gene that is not on the list has no molecules there because it was not
measured. That says nothing about the tissue and nothing about the sensitivity of the platform:

- do not read the absence as low expression, and do not draw that panel empty for the gene;
- do not show the region on that one panel through another gene: the panels would then differ in the gene, and
  the reader could not tell that from a difference between technologies;
- choose another gene of the region that every panel has, or leave the technology out by name, or drop the
  region.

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
- **On the overview, check by eye:** every section is the organ its label says, and which sections hold the
  regions. A Dataset whose section does not hold them is left out, by name.
- **Take the fields where the regions are cut the same way.** A structure cut along in one section and across in
  another does not compare well: take the best field the section has, and say how it differs.
- **Check where each field lies.** The draw command also writes a picture of every Dataset's whole section with
  the field as a box. Look at it: it shows a field that sits in the wrong organ, on the edge of the tissue or in
  another part of the section than in the other panels.
- **Turn and mirror a panel** so that the regions face the same way in all of them. Where a region is too faint
  to orient, use anatomy (which side is the capsule, the midline, the lumen).
- **Similar place, not similar size:** take the same position in the organ in every section.
- **Mark a panel that needs a word:** "stage not stated", "part section: hippocampus". The mark is written into
  the panel's label and the caption.

## 5 · Dots and colours

- Each gene has one dot radius in µm and one opacity, the same in every panel. Tune them on three panels: the
  densest, the sparsest and one in between. The dense panel must not fill up, and the sparse one must stay
  visible.
- List the genes top first: the sparsest marker on top, the most abundant last, smaller and more transparent.
- Colours in this order: magenta, yellow, cyan, white, then orange. Every colour must be told apart at a glance.
- Write the region each gene marks into the spec as a short name. The legend then reads "region: GENE", and the
  title and the caption are built from the regions. By default two genes that name one region (in any capitals)
  stop the draw command; where the user asked for both, state the number of genes per region.
- **The number of molecules in a field can differ many-fold between panels.** Keep one setting per gene all the
  same.
- **The draw command says when a panel is full, nearly empty, or partly outside the tissue,** and the coverage
  table gives, per panel and gene, the share of the field under dots and the share that is tissue. A full panel
  shows a colour, not a region: make the dots smaller or more transparent for every panel. A field partly
  outside the tissue is moved where the section allows it. A nearly empty panel stays in the figure: say what it
  shows.
- **Many panels.** The grid takes as many columns as give it about the shape of a page. The labels and scale bars
  are sized to the panels, so a figure of 15 or 20 panels still reads.

## 6 · Draw, look, and check every panel and region

1. **Draw the figure** as a step of its own (commands page). The command first prints one line: the defaults it
   applied because no other value was stated, and the values that were stated. It then checks the spec and stops,
   with one sentence for each thing that fails: a gene that is not measured on every panel, more genes for a
   region than the number in use, fewer technologies or regions than the minimum, two panels of one technology
   in a spec that does not say what else differs; and, once the fields are read, a field with no molecule of the genes. When the stop
   names a default and the user asked for this figure, state the user's value with the option the sentence names
   and draw again. When it names a soundness rule, mend the spec by the rule of section 3, or move a field.
2. **Look at every panel and at the grid.** Check that the scale bars have the same length, that every entry of
   the legend is drawn, and that the coverage table shows every gene as measured on every panel.
3. **Write, for every panel and every region, "seen: yes", "no" or "cannot tell",** with a few words on what is
   there. Judge the named region, not the tissue around it.
   - A panel whose field misses the regions is moved and drawn again (the others are kept).
   - **A panel where a region is faint, or cannot be told, stays in the figure.** A faint region is a finding
     about that technology on that sample. Say it in the text.
   - By default, a region seen ("yes", faint or not; "cannot tell" does not count) on fewer panels than the minimum number of panels is taken out of the
     spec, and the figure is drawn once more. A region the user named stays, and you say on how many panels it
     is seen.
4. **A halo or a blur around a structure** is described as what is seen: "looks blurred in this picture", "has a
   halo in this picture". Give no distance, and no cause: not "diffusion", not "a large structure". Name the set
   as a candidate for the spread measure (skill `boundary-spread`), which is the place for a number.
5. Complete the selection file: the regions and genes with their references, the Datasets chosen and left out
   with the reason of each, the fields, the line per panel and region, and what the user decided or what you
   chose in their place.
6. **The summary line of a figure** names the tissue and the group of organisms, the technologies shown and those
   left out with the reason, the regions with gene and colour, and in one sentence what differs between the
   panels.

**When there is no figure.** A set gets one line in place of a figure when the request or the defaults in use
cannot be met: fewer technologies hold the regions than the minimum, or no gene is measured on enough of them.
The line names the tissue, the group of organisms, the number of technologies and what was missing, and says
which default could be changed to get a figure. "No figure" is a result.

## Steps

By default two per figure: one working step (the gene table, with the overview sheet drawn into the same step)
and one figure step. Do not give the overview, a crop or the check of the fields a step of its own. A second
figure the user asked for is a figure step of its own.

**Do not write a wrapper around the script.** Everything on this page is done with the options and the spec keys
of the commands page. If something cannot be done with them, say which option is missing; do not put a script of
your own around the script to change what it does.

## Pitfalls

- **A strong, compact signal can be an artefact:** a tissue edge, a fold, a bright spot. Check the shape.
- **Gene names differ in case between platforms.** The script matches without regard to case and reports the
  spelling each Dataset uses.
- **The fields are chosen by eye.** They are not registered to each other; say so with the figure.
- **Two panels do not show the same piece of tissue.** Differences between panels mix the platform, the sample
  and the place.
- **Records that are squares.** On a platform that reports counts per square, the script draws the molecules of a
  square at random places inside it, and the caption says so. It is a way of drawing, not data.
- **A spec in the earlier form** (one structure, genes without regions, a marker added for one panel, a fixed
  number of columns) is still read.
