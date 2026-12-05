# Example: marker genes as a dot plot

This example draws the marker-gene dot plot of one [model](../reference/glossary.md#model) of a
[Dataset](../reference/glossary.md#dataset), gives every [factor](../reference/glossary.md#factor) a
[draft name](../reference/glossary.md#draft-name) with the genes the name rests on, and says which names are
the least sure.

Everything on this page comes from one real run, on a public Xenium Dataset of a human kidney with IgA
nephropathy.

Run as written: yes. The run had no person at the keyboard: the answer to the agent's question (below) was
given by the writer of this page.

## What you type

```text title="Type this"
Use cartoagent-lite. For the Dataset s3://cartostore/data/batch=2026_05/xenium-geo-public-dataset-collection/xenium-human-kidney-igan-bull2024-20260615-sc/catalog.yaml, draw the marker-gene dot plot of one of its models, and give me a draft name for each factor with the genes it rests on. Tell me which names you are least sure of.
```

The request names the Dataset by its full address. It leaves the model open ("one of its models"), and it
does not say what the tissue is.

The agent does not guess the organism or the tissue: the naming skill tells it to ask. It also lists the
models before it picks one. So expect one question before the names are written. In this run the answer
was:

```text title="Type this as a follow-up"
It is human kidney with IgA nephropathy. The model t12-f24 is fine.
```

You can save the question by putting both facts into the first message.

## What happens

1. **The agent opens the Dataset and lists its models**
   (skill [find-datasets](../skills/find-datasets.md)). This Dataset has five: three factor models,
   `t12-f10`, `t12-f24` and `t12-f48` (10, 24 and 48 factors); `scres1`, 31 labels brought from elsewhere;
   and `xeniumranger`, 24 clusters of segmented cells. The agent proposed `t12-f24`, the middle one, and
   asked for the organism and the tissue.

2. **It collects the evidence for every factor**
   (skill [annotate-factors](../skills/annotate-factors.md)). For each of the 24 factors it reads, from two
   small tables that the Dataset publishes, the marker genes, the factor's share of all counts, and how
   specific each marker gene is to the factor. No molecules and no map are read, so this takes about a
   second.

3. **It writes a name for every factor, before it looks at the names the Dataset already carries.** The
   skill tells it to keep those names closed until its own answer is written, so that it does not copy
   them. Each answer holds a name, a confidence (high, medium or low), three to six key genes, other
   readings the genes also support, and one sentence of reasons.

4. **A script checks the answer.** It stops when a factor is missing or named twice, or when a key gene was
   not among the genes shown for that factor. Here it passed with 0 errors and 0 warnings, and it raised
   7 flags: 5 names with low confidence and 2 factors left as "Unresolved". It then writes the names table,
   in which every row has the status `draft`.

5. **It draws the dot plot with the draft names**
   (skill [marker-dotplot](../skills/marker-dotplot.md)). The genes are not chosen by the agent: for each
   factor the script takes the two genes with the smallest p-value in the Dataset's published marker table.

6. **It draws a second dot plot for the least sure names** (the same skill, this time with a gene list):
   the key genes of the seven factors whose names were flagged, so that you can see how much of each gene
   the factor really holds.

7. **It writes the notes and builds the two files**
   (skill [present-results](../skills/present-results.md)).

## What you get back

<figure markdown="span">
  ![Dot plot with 24 factors in rows and 48 genes in columns; most factors have two large red dots of their own on the diagonal](../assets/marker-genes/dotplot-t12-f24-draft-names.jpg)
  <figcaption>Figure of step 3. The 24 factors of the model t12-f24 (rows, with draft names) and two marker
  genes per factor (columns; the number above a pair is the factor it was picked for). The size of a dot is
  the share of that gene's counts that the factor holds. The colour is the enrichment of the gene in the
  factor against all other factors (red: enriched, blue: depleted).</figcaption>
</figure>

Most factors have their own pair of large red dots. UMOD is the clearest: factor 2 holds 96 % of its
counts. A dot is never the fraction of cells that express a gene; the published tables do not hold that.

<figure markdown="span">
  ![Dot plot with the same 24 rows and 38 genes in seven groups, one group for each of the factors 9, 11, 14, 16, 20, 22 and 23](../assets/marker-genes/key-genes-least-sure-factors.jpg)
  <figcaption>Figure of step 4. The key genes of the seven least sure factors (9, 11, 14, 16, 20, 22
  and 23), over all 24 factors. The names in the rows are drafts.</figcaption>
</figure>

This figure shows where a doubtful name is thin. Of the five genes behind the name of factor 22, only two
(HMGCS2 and ADH4) are large there, and HMGCS2 is larger in factor 8, the collecting duct (73 % against
22 %). Factor 9 shares LIF and MET with factor 11, and TNC with factor 18.

The draft names of this run, with the genes each rests on:

| Factor | Draft name | Genes it rests on | Confidence |
|---|---|---|---|
| 0 | Interstitial fibroblasts (C7+ PDGFRA+) | C7, PDGFRA, CRISPLD2, FBLN1, PTN | high |
| 1 | Proximal tubule (SLC22A8+ CYP3A4+) | SLC22A8, CYP3A4, GATM, TMEM174, ANPEP | high |
| 2 | Thick ascending limb (UMOD+) | UMOD, PPP1R1A, CDH16, KNG1 | high |
| 3 | Myeloid cells: macrophages, dendritic cells and mast cells | CD14, CD163, MRC1, CD1C, CPA3, MS4A2 | medium |
| 4 | B cells with lymphoid-aggregate genes (CCL19, CCR7, LILRA4) | MS4A1, BANK1, CD19, CD79A, CCL19, LILRA4 | high |
| 5 | Proximal tubule, THY1+ PCP4+ state | THY1, PCP4, SMIM24, DPEP1, GATM | medium |
| 6 | Distal convoluted tubule (PVALB+ TMEM52B+) | PVALB, TMEM52B, KNG1, FXYD2, PROX1 | medium |
| 7 | Endothelium, venular and activated (ACKR1+ SELE+) | ACKR1, SELE, DNASE1L3, VWF, ADGRL4, PECAM1 | high |
| 8 | Collecting duct principal cells (AQP2+ AQP3+) | AQP2, AQP3, ELF5, GATA2, STC1 | high |
| 9 | Injured or stressed tubular epithelium program (MET+ LIF+ CXCL6+) | LIF, CXCL6, MYC, TNC, MET, SCGN | low |
| 10 | Endothelium, capillary and arterial (SOX17+ BTNL9+) | SOX17, BTNL9, TCF15, RAMP2, CD34, PECAM1 | high |
| 11 | KRT7+ epithelium with a cell-cycle part (AGR3+ SFTA2+; TOP2A, CENPF) | KRT7, AGR3, SFTA2, MLPH, TOP2A, CENPF | low |
| 12 | Vascular smooth muscle (MYH11+ DES+) | MYH11, DES, ACTA2, CNN1, RERGL | high |
| 13 | T cells and NK cells, cytotoxic (CD8A+ GZMK+ NKG7+) | TRAC, CD3E, CD8A, GZMK, NKG7, IL7R | high |
| 14 | Tubular epithelium program, CA4+ FGL2+ (segment not settled) | CA4, FGL2, RAPGEF3, PPP1R1B, BBOX1 | low |
| 15 | Proximal tubule (ACE2+ GLYATL1+) | NAT8, ANPEP, ACE2, GLYATL1, BBOX1 | high |
| 16 | PTGDS+ PDPN+ program: adventitial fibroblasts and lymphatics, possibly glomerular cells | PTGDS, PDPN, MMRN1, MFAP5, DPT, IGF1 | low |
| 17 | Plasma cells (MZB1+ TNFRSF17+) | MZB1, TNFRSF17, TENT5C, DERL3, PRDM1, SLAMF7 | high |
| 18 | Activated fibroblasts, matrix program (SFRP2+ VCAN+ THBS2+) | SFRP2, VCAN, SFRP4, THBS2, TNC, FBN1 | medium |
| 19 | Intercalated cells (SLC4A1+ FOXI1+) | SLC4A1, FOXI1, HEPACAM2, KIT, CFTR | high |
| 20 | Unresolved (MEST+ COL17A1+) | MEST, COL17A1, GKN2, SNTN, GDF15 | low |
| 21 | Pericytes and mesangial-like mural cells (PDGFRB+ TBX3+) | PDGFRB, TBX3, FHL2, IL1RL1, INMT, RGS16 | medium |
| 22 | HMGCS2+ tubular epithelium program (minor) | HMGCS2, CDH16, ADH4, GATA2, ADH1C | low |
| 23 | Unresolved (FGFBP1+ LGR5+) | FGFBP1, LGR5, SERPINB2, HIGD1B, AQP9 | low |

Every name in this table is a draft, written by the agent from marker genes alone. Nobody has approved
one. The figures show a short form of each name without spaces, for example `ThickAscendingLimbUMOD+`.

**The names the agent was least sure of:**

- **Factors 20 and 23** were left as "Unresolved": their most specific genes fit no single kidney cell
  type. Factor 23 holds 0.1 % of all counts.
- **Factors 9, 11, 14, 16 and 22** have names with low confidence. For factor 16 the agent gave three
  readings (fibroblasts around vessels, lymphatic vessels, or cells of the glomerulus) and could not choose
  between them, because no podocyte gene is on the panel.
- For **factors 1, 5 and 15** (three proximal tubule factors), **7 and 10** (two endothelial factors),
  **6** and **21**, the agent was sure of the broad cell type and not of the subtype.

At the end the agent handed over two files:

- `marker-genes-results-20261204-1806-summary.html` (1.8 MB): the
  [summary page](../reference/glossary.md#summary-page), with both figures, their captions and the notes of
  every step.
- `marker-genes-results-20261204-1806-results.zip` (2.8 MB, 30 files): the
  [results ZIP](../reference/glossary.md#results-zip), with the names table (`t12-f24.names.tsv`), the
  table behind each dot plot and both figures as PNG and PDF.

[What you get back](../ask/results.md) explains the two files.

## What to check

- **Every name is a draft.** A name becomes approved only when you say so in your own words, row by row.
  The agent does not approve a name because it looks right.
- **The names rest on marker genes only.** No map was drawn in this run, so nobody looked at where a factor
  lies in the tissue. Before you rely on a name, ask for a map of that factor, or for one factor in depth
  (skill [characterize-programs](../skills/characterize-programs.md)).
- **Look at what the panel lacks.** The model's tables hold 362 of the 377 genes on the panel. The panel has
  no podocyte gene and not the
  transporters SLC12A1 and SLC12A3, so no factor could be named a cell of the glomerulus, and "thick
  ascending limb" rests on UMOD.
- **Look for a gene that two rows share.** In the first figure KNG1 was picked for factor 2, and factor 6
  holds almost as much of it (55 % and 43 %). MEST was picked for factor 14 and is also large in factor 20.
  PECAM1 was picked for factor 10 and is as large in factor 7. Such a gene does not tell the two factors
  apart.
- **Look at the counts behind a small factor.** The genes behind factor 23 have fewer than 260 counts each
  in the whole model; two of the genes behind factor 20 have 132 and 95. The table of each dot plot has
  the numbers.
- **The Dataset carries names of its own, written by an AI and reviewed by nobody.** The run compares the
  new names with them in a table (`t12-f24.diff.tsv`). Here three differ in what the factor is: factor 2
  (the Dataset says distal convoluted tubule; the genes say thick ascending limb, by UMOD), factor 7 (the
  Dataset says glomerular endothelium; the genes mark venules) and factor 16 (the Dataset says lymphatic
  endothelium; the genes also hold fibroblast genes and PTGDS). Agreement with the Dataset's names is not
  approval either.
- **Not checked in this run:** the other models of the Dataset, a single-cell reference, and the
  literature. The counts are those of the model fit, which are close to the molecule counts and not the
  same.

## Change it

Another Dataset and model. Say the organism and the tissue in the same message, so the agent does not have
to ask:

```text title="Type this"
Use cartoagent-lite. For the Dataset s3://cartostore/data/batch=2025_12/xenium-public-dataset-collection/xenium-v1-ff-mouse-brain-coronal-subset-ctx-hp-20251228/catalog.yaml, draw the marker-gene dot plot of the model t18-f24 and give every factor a draft name with the genes it rests on. It is a coronal section of a normal mouse brain.
```

Your own genes in place of the genes from the marker table:

```text title="Type this as a follow-up"
Draw the dot plot of the model t12-f24 again with my genes, in this order: UMOD, AQP2, SLC4A1, PTGDS, PTPRC, CD3E, MS4A1, MZB1. Keep the draft names in the rows.
```

Inside regions in place of the whole Sample:

```text title="Type this as a follow-up"
In the same Dataset, find the places where factor 4 or factor 13 of the model t12-f24 dominates, show them to me on a review figure, and then draw the marker-gene dot plot for the molecules inside those regions only.
```

This one reads the molecules of the regions with [punkst](../reference/glossary.md#punkst), so it takes
longer and needs more than the two small tables. The example [Regions](regions.md) shows how regions are
made.

A rule of your own for the names:

```text title="Type this as a follow-up"
Name the factors of t12-f24 again with this rule: name a cell type only when at least two genes that are exclusive to the factor agree on it; otherwise write Unresolved. List the names that change.
```

[Your request comes first](../ask/rules-and-defaults.md) explains how a rule you state replaces a default.

Of these four, the first two were tried as plain dot plots (without new names) and drew a figure. The
last two were not run for this page.

## How long it took

About 3 minutes from the request to the two files. The scripts ran for under 10 seconds together; the rest
was the agent reading the evidence and writing the 24 names.

It is this fast because nothing large is read: the model's two tables hold 362 genes (of the 377 on the
panel) by 24 factors and
2.93 million counts, and the run never opens the map or the molecules. A dot plot inside regions, or a
Dataset with many more factors, takes longer.
