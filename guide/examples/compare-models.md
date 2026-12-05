# Example: do two models find the same programs

This example takes two [models](../reference/glossary.md#model) of one
[Dataset](../reference/glossary.md#dataset), says which [factor](../reference/glossary.md#factor) of one
matches which factor of the other, shows it as a heatmap, and lists the factors that have no match.

The Dataset is a human kidney with IgA nephropathy, measured with Xenium. It has a model with 24 factors
(`t12-f24`) and one with 48 (`t12-f48`). A factor number belongs to one model: factor 5 of one model has
nothing to do with factor 5 of the other, so the two must be matched before they can be compared.

Run as written: yes, the request, the answer and the follow-up. The run had no person at the keyboard: the
answer to the agent's question was given by the writer of this page.

## What you type

```text title="Type this"
Use cartoagent-lite. For the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, compare two of its models: which factors of one match which of the other, shown as a heatmap, and which factors have no match.
```

This request does not say which two models. The Dataset has five, so the agent lists them and asks. You
answer with one line:

```text title="Type this as the answer"
Use t12-f24 and t12-f48.
```

You can skip the question by naming the two models in the first message.

The first answer rests on the genes of each factor only. To see whether matched factors also lie in the same
places, send one more message:

```text title="Type this as a follow-up"
Do the matched factors also lie in the same places? Check it in the box x 500 to 1500 µm, y 3500 to 4500 µm, and draw both models there with matched colours.
```

## What happens

1. **The agent opens the Dataset and lists its models** (skill [`find-datasets`](../skills/find-datasets.md)).
   Here it found three factor models (`t12-f10`, `t12-f24`, `t12-f48`), one model with labels from a
   single-cell reference (`scres1`, 31 labels) and one with clusters of segmented cells (`xeniumranger`, 24
   clusters). Which two to compare is your choice, so it asks.
2. **It compares the two models by their genes** (skill [`compare-models`](../skills/compare-models.md)).
   Each model publishes a small table that says how much each factor uses each gene. The agent reads the two
   tables and computes how similar every factor of one model is to every factor of the other. The number is
   the cosine similarity, from 0 to 1: 1 means the two factors use the genes in the same proportions. Then it
   picks the one-to-one pairs. It writes a table of every pair, a table of the matched and
   unmatched factors, the heatmap and its caption. No molecules are read; this took 3 seconds.
3. **It checks that the pairs hold** (the same skill). It repeats the comparison with another way of scaling
   the gene tables and counts how many pairs stay the same. The skill calls this other scaling the clr
   transform; you do not need the name to read the result.
4. **For the follow-up, it reads the molecules of the box** (the same skill). Both models label the same
   molecules, so the agent can count, for each factor of one model, which factor of the other sits on the
   same molecules. This needs [punkst](../reference/glossary.md#punkst); the script downloaded it by itself
   and read 473,154 molecules in 7 seconds.
5. **It makes a colour table and draws two maps** (skills [`compare-models`](../skills/compare-models.md)
   and [`spatial-maps`](../skills/spatial-maps.md)). A factor of `t12-f48` takes the colour of its partner
   in `t12-f24`, or a shade of the colour of a close factor, or a new colour. Then it draws both models on
   the same box.
6. **It writes its notes and builds the two files** (skill
   [`present-results`](../skills/present-results.md)).

Before it starts, the agent tells you which [defaults](../reference/glossary.md#default) it applies, because
you said nothing about them: all genes that both tables share (362 here), the similarity computed on the gene
tables as they are published, and a pair counts as a match only at a similarity of 0.5 or more. The same list is on the summary
page under [Rules applied](../reference/glossary.md#rules-applied).

## What you get back

The answer of this run, as the agent wrote it on the summary page:

- Of the 24 factors of `t12-f24`, 23 have a one-to-one partner in `t12-f48` at a similarity of 0.5 or more.
  The middle value of these similarities is 0.96, and in 21 pairs each factor is the other's best partner.
- One factor of `t12-f24` has no match: factor 22. Its forced partner is at 0.25. Factor 20 is doubtful
  (0.53, and its partner is not its best).
- `t12-f48` has 24 factors left over, as it must with 48 against 24. Of these, 13 are close to a factor of
  `t12-f24` (0.5 or more) and read as a second or third part of it. The other 11 are below 0.5 and have no
  counterpart: factors 37 to 47.
- With the other scaling, 19 of the 24 pairs stay the same.
- In the box, 17 of the 23 matched pairs are also the pair that shares most molecules.

<figure markdown="span">
  ![A heatmap with the 24 factors of one model in rows and the 48 factors of the other in columns; dark boxed cells run along the diagonal](../assets/compare-models/similarity-heatmap.jpg)
  <figcaption>The similarity heatmap. Rows are the factors of t12-f24, columns those of t12-f48. A dark cell
  means the two factors use the same genes (cosine similarity over 362 genes). A box marks a one-to-one
  pair. A column without a box is a factor of t12-f48 that was left over; it sits next to the row it is most
  similar to. The coloured strips show each factor's colour in its own model. The factor names come from the
  Dataset: they were written by an AI and reviewed by nobody, so they are draft names.</figcaption>
</figure>

Read the rows as well as the boxes. Where one row has two or three dark cells side by side, the larger model
split that factor: row 0 is dark under columns 1 and 7, row 12 under 24 and 28. At the lower right the
proximal tubule factors form a dark block, three rows against seven columns. Inside such a block the genes do
not settle which factor pairs with which. Row 22 has a box on a pale cell: that is the pair below 0.5, forced
by the one-to-one rule and not a match. The columns at the far left and in the middle that are pale from top
to bottom are the factors of `t12-f48` with no counterpart.

<figure markdown="span">
  ![A second heatmap of the same two models; most rows have one dark boxed cell and the rest of the row is nearly white](../assets/compare-models/same-molecules-heatmap.jpg)
  <figcaption>The same two models, now by place. Each cell is the share of the row factor's molecules that
  also carry the column factor, in one box of 1 mm with 473,154 molecules. A box marks the one-to-one pairs
  with the largest summed share. The shares hold for this box only, not for the whole tissue. The names are
  draft names.</figcaption>
</figure>

This picture is sharper than the first, because two factors can use similar genes and still lie in different
places. For 17 of the 23 matched pairs, the partner by genes is also the factor that shares most molecules.
It is not so for factors 1, 3, 4, 13, 20 and 23 of `t12-f24`. Three of them are immune factors (3, 4 and 13),
which share more molecules with a neighbouring immune factor of `t12-f48` than with their partner by genes.
Factor 23 has almost no molecules in this box, so the box says nothing about it.

<figure markdown="span">
  ![A map of kidney tissue coloured by the 24 factors of the first model, with tubules in green, yellow and pink, and a round blue lymphoid area](../assets/compare-models/map-t12-f24.jpg)
  <figcaption>The factor map of t12-f24 in the box, in the Dataset's own colours. Each dot is one molecule,
  coloured by its factor. The scale bar is 200 µm. The black area on the left is outside the tissue. The
  legend shows draft names.</figcaption>
</figure>

<figure markdown="span">
  ![The same piece of kidney tissue coloured by the 48 factors of the second model, in nearly the same colours as the first map](../assets/compare-models/map-t12-f48-matched-colours.jpg)
  <figcaption>The factor map of t12-f48 in the same box, with the matched colours: 23 factors take the colour
  of their partner, 15 a shade of the colour of a close factor, and 10 a new colour. The legend shows draft
  names.</figcaption>
</figure>

Put the two maps side by side. The tubules, the tissue between them and the round lymphoid area keep their
colours, which is what matching factors should look like. The area at the lower left turns from olive and
blue to dark olive: there `t12-f48` uses its factor 13, which is not the one-to-one partner of anything and
so got a shade.

At the end the agent hands over two files:

- `compare-models-results-20261204-1806-summary.html`, the
  [summary page](../reference/glossary.md#summary-page) (5.0 MB, with the figures inside);
- `compare-models-results-20261204-1806-results.zip`, the [results ZIP](../reference/glossary.md#results-zip)
  (7.8 MB, 38 files).

The name is made from the name of the results folder and the time of the first step, so yours will differ.
The table to open first in the ZIP is the one whose name ends in `.compare-models.matched.tsv`, in the folder
of step 2. It has one row per pair with the similarity, the runner-up, and the top genes the two factors
share.

## What to check

- **The names are drafts.** Every name on these figures comes from the Dataset, was written by an AI and was
  not reviewed. In this run two well-matched pairs carry names that disagree: factor 14, called
  "ProximalTubuleEpithelium", pairs with factor 11, called "DistalTubuleEpithelium", at 0.99. At least one of
  the two names is wrong. Judge a pair by the genes the two factors share, which the matched table lists. A
  match never renames a factor.
- **A similarity is a description.** It is not a test and has no p-value.
- **A close runner-up means the pair is not settled.** The matched table has a column `margin`: the
  similarity of the partner minus the similarity of the next best factor. Seven factors of `t12-f24` had a margin under 0.05 here (0, 1, 2, 3,
  7, 12 and 23). For these, report both partners.
- **"No match" does not mean "absent".** A factor without a partner may be split or merged in the other
  model. Of the 24 left-over factors of `t12-f48`, 13 are parts of a factor of `t12-f24`.
- **Some pairs changed with the scaling.** The partners of factors 1, 4, 20, 22 and 23 of `t12-f24` were
  different in the second run. Do not rely on those five pairs.
- **The panel is small.** The two model tables share 362 genes (the panel has 377), and every similarity
  rests on these.
- **The places were checked in one box.** About the left third of that box is outside the tissue. Another
  box may give other shares.
- **The cut-offs come from another study.** 0.5 for a match and 0.3 for a colour were set on one other kidney
  study. They are a starting point. The settings file in the ZIP states the values used.

Not verified in this run: the names against the genes, and the agreement by place outside the one box.

## Change it

Other models of the same Dataset, here a factor model against the clusters of segmented cells:

```text title="Type this"
Use cartoagent-lite. For the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, which factors of the model t12-f24 match which cell clusters of the model xeniumranger? Show the similarity heatmap and list the factors and the clusters that have no match.
```

Models of two Datasets:

```text title="Type this"
Use cartoagent-lite. Compare the model t12-f24 of the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml with the model t18-f24 of the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-hkidney-nondiseased-section-20251228/catalog.yaml. Use only the genes that are on both panels. Which programs of the first are found in the second, and which are not?
```

Your own genes:

```text title="Type this"
Use cartoagent-lite. Compare the models t12-f24 and t12-f48 of the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml using only these genes: PTPRC, CD3E, CD8A, MS4A1, CD79A, MZB1, CD14, MRC1, AIF1, KIT. Show the heatmap.
```

A region and a rule of your own:

```text title="Type this"
Use cartoagent-lite. Compare the models t12-f24 and t12-f48 of the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml. Count a pair as a match only at a similarity of 0.8 or more. Then check whether the matched factors lie on the same molecules in the box x 900 to 1100 µm, y 4000 to 4200 µm.
```

The four requests above were not run in full. For the first three, the comparison itself was tried once
without a figure, and it ran. With the ten genes, nearly every factor looked like some other factor (24 pairs
at 0.8 or more), which is what a short gene list does: the fewer the genes, the less a similarity tells
factors apart. Agreement by place works only for two models of one Dataset; the scripts refuse it for models
of two Datasets.

[Your request comes first](../ask/rules-and-defaults.md) explains how a rule you state replaces a default.

## How long it took

About 2 minutes from the first step to the two files, on a laptop (a Mac). The scripts themselves ran for
about 35 seconds: 3 seconds for the comparison by genes, 5 for the check, 7 for the molecules of the box
(with the download of punkst), 16 and 3 for the two maps. The rest was the agent reading tables and looking
at figures.

The comparison by genes reads only two small tables, so its time does not grow with the size of the Dataset.
Here the tables hold 362 genes, with 24 and 48 factors. The steps that read molecules depend on the size of
the box: this one was 1 mm on each side and held 473,154 molecules. The number of molecules of the whole
Dataset was not read in this run.
