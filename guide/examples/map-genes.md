# Example: a map of genes and factors

This example opens one [Dataset](../reference/glossary.md#dataset) by its address, lists what it holds, and
draws two maps of the same field: three marker genes, and the [factors](../reference/glossary.md#factor) of
one [model](../reference/glossary.md#model).

Everything on this page comes from one real run, on a public Xenium Dataset of a mouse brain section.

Run as written: yes, the request and its follow-up. The run had no person at the keyboard, so nothing was
asked on the way.

## What you type

```text title="Type this"
Use cartoagent-lite. Open the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml and tell me what is in it: its Samples, models and layers. Then draw a map of three well-known marker genes of this tissue in one field, and a map of the factors of one model in the same field, with a scale bar and a legend.
```

The request names the Dataset by its full address. It leaves three choices open: which genes, which field
and which model. The agent makes those choices and tells you which ones it made, so that you can state
another.

After looking at the first two maps, a second message was sent:

```text title="Type this as a follow-up"
Factor 2 of t18-f12 covers both the dentate gyrus and the band above it. Draw the same field with the model t18-f24.
```

## What happens

1. **The agent opens the Dataset and lists what it holds**
   (skill [find-datasets](../skills/find-datasets.md)). The answer in this run:

    - It is one [Sample](../reference/glossary.md#sample), not several: a Xenium (V1) coronal section of a
      normal mouse brain, with 248 genes and 9,447,344 molecules.
    - It has five models. Three are factor models: `t18-f12`, `t18-f24` and `t18-f48`, with 12, 24 and 48
      factors. Two are models of segmented cells: `cartloader` (26 clusters) and `xeniumranger`
      (28 clusters).
    - Each factor model has one [layer](../reference/glossary.md#layer). Each cell model has two: for
      example `xeniumranger` and `xeniumranger-cell`.
    - The Dataset also has a DAPI image, and no H&E image.

2. **It checks which marker genes were measured** (the same skill). Of twelve brain marker genes it asked
   about, ten are on the panel. The myelin genes Mbp and Plp1 are not, so the agent did not offer a map of
   them.

3. **It says what it chose where you said nothing.** In this run: the genes Prox1 (granule cells of the
   dentate gyrus), Gad1 (inhibitory neurons) and Aqp4 (astrocytes); the model `t18-f12`, the smallest one,
   for an overview; and the hippocampus as the field.

4. **It draws the whole section at a coarse scale to choose the field**
   (skill [spatial-maps](../skills/spatial-maps.md)). The field is a box of 2000 x 1100 µm, x 2700 to
   4700 µm and y 2100 to 3200 µm. This picture is working material. No molecule is read for it.

5. **It draws the gene map of the field** (skill [spatial-maps](../skills/spatial-maps.md)). The first map
   of a session also downloads the program [punkst](../reference/glossary.md#punkst), which reads the
   molecules of the box. The box held about 1.67 million molecules.

6. **It prints the factors of the model with their names and top genes, then draws the factor map of the
   same box** (the factor table comes from the script of the skill
   [define-regions](../skills/define-regions.md), the map from
   [spatial-maps](../skills/spatial-maps.md)). The molecules were not read a second time.

7. **After the follow-up, it draws the factor map again with the model `t18-f24`.**

8. **It writes its notes and builds the two files to hand over**
   (skill [present-results](../skills/present-results.md)).

The agent looks at each figure before it shows it to you, and shows them one at a time.

## What you get back

<figure markdown="span">
  ![A coronal section of mouse brain coloured by twelve factors, with a yellow box around the hippocampus](../assets/map-genes/whole-section-with-field.jpg)
  <figcaption>Step 2, working material: the whole section, coloured by the 12 factors of the model t18-f12,
  at 4 µm per pixel. The yellow box is the field of the maps below. The scale bar is 1000 µm. The factor
  names in the legend are drafts.</figcaption>
</figure>

At this scale one pixel covers many cells. The picture shows where things lie, and nothing finer.

<figure markdown="span">
  ![The hippocampus field in grey with orange dots along the two blades of the dentate gyrus, and scattered blue and green dots](../assets/map-genes/three-genes.jpg)
  <figcaption>Step 3: the genes Prox1 (orange), Gad1 (blue) and Aqp4 (green) in the field, at 2 µm per pixel.
  The grey under them is every molecule of the box. The scale bar is 500 µm.</figcaption>
</figure>

Prox1 fills the two blades of the dentate gyrus and almost nothing else in the hippocampus. Gad1 lies in
scattered single cells, and Aqp4 is spread thinly between the cell layers. The grey is the density of all
molecules; it is not a stain such as DAPI.

<figure markdown="span">
  ![The same field coloured by twelve factors; one light green factor covers both the dentate gyrus and the curved band above it](../assets/map-genes/factors-12.jpg)
  <figcaption>Step 4: the 12 factors of the model t18-f12 in the same field, at 1 µm per pixel. The legend
  lists the factors with the most molecules first. The scale bar is 500 µm. The factor names are
  drafts.</figcaption>
</figure>

One factor (number 2, light green) covers the dentate gyrus and also the curved band of pyramidal cells
above it. Its draft name is "DentateGyrusGranuleCell_1". The gene map says otherwise for the upper band:
Prox1 is not there. So the name fits only part of what the factor covers.

<figure markdown="span">
  ![The same field coloured by twenty-four factors; the dentate gyrus is magenta and the curved band above it is light green](../assets/map-genes/factors-24.jpg)
  <figcaption>Step 5, after the follow-up: the 24 factors of the model t18-f24 in the same field, at 1 µm per
  pixel. The legend shows 14 factors; the other 10 are in the legend table. The scale bar is 500 µm. The
  factor names are drafts.</figcaption>
</figure>

With 24 factors the two structures are two factors. Factor 5 (magenta, top gene Prox1) is the dentate gyrus,
where the Prox1 dots are in the gene map. Factor 7 (light green) is the pyramidal band.

At the end the agent handed over two files:

- `map-genes-results-20261204-1806-summary.html` (3.1 MB): the [summary page](../reference/glossary.md#summary-page),
  with the answer, the five figures and the five steps in order.
- `map-genes-results-20261204-1806-results.zip` (10.2 MB, 24 files): the
  [results ZIP](../reference/glossary.md#results-zip), with every figure, the legend tables and the notes.

The first part of each file name is the name of your results folder, followed by the date and time.
[What you get back](../ask/results.md) describes both files.

## What to check

- **Every factor name is a [draft](../reference/glossary.md#draft-name).** The names in the legends come
  from the Dataset itself. They were written by an AI and reviewed by nobody. This run showed two doubtful
  ones: factor 2 of t18-f12 (above), and factor 12 of t18-f24, which is called "DentateGyrusGranuleCell_3"
  but lies below the hippocampus, outside the dentate gyrus. Compare a name with the top genes and with the
  map before you use it.
- **The genes were the agent's choice.** "Well-known marker genes" left the choice open. The agent could
  only choose from the 248 genes on the panel. If you have genes in mind, name them.
- **The field was chosen by eye.** The words "dentate gyrus" and "pyramidal band" are the agent's reading of
  the pictures. Nothing was matched to a brain atlas.
- **The two kinds of map have different pixel sizes.** The gene map is at 2 µm per pixel and the factor maps
  at 1 µm per pixel. They show the same box, but they do not lie on top of each other pixel for pixel.
- **A colour in a factor map can be a mix.** A pixel that holds molecules of two factors shows a blend of
  their colours. Black means no molecule.
- **y runs down the picture.** [CartoScope](../reference/glossary.md#cartoscope) shows y up, so the maps
  look flipped top to bottom next to it.
- **No numbers were computed.** These are pictures. Nothing was counted per region and nothing was tested.

## Change it

The four requests below are variations to start from. Only the first message on this page and its follow-up
were run as written.

Another Dataset:

```text title="Type this"
Use cartoagent-lite. Open the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml and tell me what is in it: its Samples, models and layers. Then draw a map of three well-known marker genes of this tissue in one field, and a map of the factors of one model in the same field, with a scale bar and a legend.
```

Your own genes. All three were on the panel in this run:

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml, draw the genes Fibcd1, Prox1 and Cpne4 in the box x 2700 to 4700 µm, y 2100 to 3200 µm.
```

Your own region, with the DAPI image under the genes:

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml, draw the genes Prox1 and Gad1 over the DAPI image in the box x 3500 to 4600 µm, y 2650 to 3050 µm.
```

A stated rule, in place of two choices the agent made:

```text title="Type this"
Use cartoagent-lite. In the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml, draw the genes Prox1, Gad1 and Aqp4 and the factors of the model t18-f48 in the box x 2700 to 4700 µm, y 2100 to 3200 µm. Draw both maps at 1 µm per pixel, so that they lie on top of each other.
```

A gene map shows at most four genes; ask for several maps when you have more.
[How to write a request](../ask/how-to-ask.md) and
[Your request comes first](../ask/rules-and-defaults.md) say more about stating your own choices.

## How long it took

About two minutes from the first message to the two files, on a laptop, with the follow-up included. The
steps themselves were short:

| Step | Time |
|---|---|
| Open the Dataset and check twelve genes | 1 second |
| The whole section, drawn twice (without and with the box) | 6 and 5 seconds |
| The gene map, with the download of punkst and the reading of the molecules | 17 seconds |
| Each factor map | 4 seconds |

The Dataset has 9,447,344 molecules of 248 genes, on a section of about 5.4 x 3.5 mm. Only the molecules of
the field were read, about 1.67 million. A larger field takes longer, because more molecules are read.
