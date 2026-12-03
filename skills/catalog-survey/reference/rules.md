# The rules of the catalog survey

Each rule is one setting of `data/catalog_survey.yaml` in the cartoagent-lite folder. The value written here is
the shipped one. A run writes the values it used as `survey_settings.yaml`.

How words are matched, everywhere (case is ignored): `words` fit also as part of a longer word; `whole_words` fit
only standing alone; `patterns` are regular expressions; `id_parts` fit one part of the Dataset id, which is cut
at `-` and `_`.

## What is read

| Setting | The rule | Shipped value |
|---|---|---|
| `gene_counts_file` | The genes of a Dataset and their molecule counts come from this file of its folder. | `genes_bin_counts.json` |

## What is excluded

The exclusion rules are tried in the order below. The first one that fits decides, and its sentence is the
Dataset's reason.

| Setting | The rule | Shipped value |
|---|---|---|
| `exclude.cancer.words`, `whole_words` | A Dataset is excluded as cancer when its disease field holds one of these words. | cancer, tumor, tumour, carcinoma, glioblastoma, glioma, melanoma, leukemia, leukaemia, lymphoma, sarcoma, hnscc, nsclc, metasta, xenograft, neoplas, adenoma; whole word: crc |
| the same lists | It is also excluded as cancer when its name holds one of these words. | the same words |
| `exclude.cancer.not_the_sample` | These phrases name a gene panel or a Collection, not the sample; they are taken out of the name before the words are looked for. | multi-tissue cancer panel, cancer panel, pan-cancer multi-sample analysis, colorectal cancer collection, tumor benchmark dataset, immuno-oncology, cancer imaging archive |
| `exclude.cancer.id_last_part_words` | A Dataset whose id ends in a part with one of these words, while its name and disease do not say cancer, is excluded as a label conflict. | crc, cancer, tumor, tumour, hcc, luad, lusc, coad |
| `exclude.protein.platforms` | A Dataset of a protein-only platform is excluded. | CODEX |
| `exclude.protein.name_words` | A Dataset whose name holds one of these words is excluded as a protein sample. | proteom |
| `exclude.protein.channel_prefix` | A gene name that starts with this is a protein channel and is not counted as a gene; a Dataset with RNA genes and protein channels is kept for its RNA part, and one with no RNA gene is excluded. | `p-` |
| `organism_groups`, `mixed_organism_mark` | A Dataset whose organism fits no group, or whose organism field holds the mark of a mix, is excluded. | groups below; mark `+` |

A Dataset that no rule excludes is included. A disease that is not cancer does not exclude it; the reason then
says "not a normal sample".

## Which organisms are compared

| Setting | The rule | Shipped value |
|---|---|---|
| `organism_groups` | Datasets are compared only inside one group of organisms; the first group whose words fit the organism field is taken. | `human_primate`: homo sapiens, macaca, rhesus, cynomolgus, primate, marmoset. `mouse_rodent`: mus musculus, rattus, rodent, hamster, peromyscus; whole word: rat |

## Which tissue names are merged

| Setting | The rule | Shipped value |
|---|---|---|
| `tissue_merge` | The tissue field, in lower case, is replaced by the merged name listed for it; a name that is not listed is kept as it is. | hippocampus, forebrain, olfactory bulb, cortex, cerebellum → brain; embryo → whole embryo; whole pup → whole body (neonate) |

## Stage

| Setting | The rule | Shipped value |
|---|---|---|
| `stages` | The stage is read from the name and id, the first that fits; a rule with `organism_groups` is tried only for those groups, and a rule with `unless_words` is skipped when the name or id holds one of them standing alone (the reason then says which text was not read, and why). The word or text that gave the stage is the column `stage_from` of `survey.tsv`, and the reason says it. A number is read whole: "postnatal day 14" is not "postnatal day 1", "21 days" is not "1 day". Ages written as numbers are read only for mouse_rodent (in human names weeks are mostly a gestational age, and "P3" a patient), and not when the name makes the number a time since something ("day 14 after ischemia", "organoid day 30", "8 week treatment"). Datasets of different stages are never in one set. | fetal: fetal, foetal, "GW" and a number; whole words pcw, gestational, post conception. embryonic: embryo, "E" and a day. neonate: neonat, newborn, postnatal day 0 or 1, PND0 or PND1; whole word: pup; for mouse_rodent "1 day", "1-day-old", "day 1", "P0", "P1". adult: whole words adult, aged; for mouse_rodent an age of 6 weeks or more ("8wk"), 2 months or more ("18mo old"), day 42 or later. postnatal: postnatal, juvenile, "PND" and a number; for mouse_rodent "day" and a number from 2 to 41 ("day 5"), "21 days old", "1mo old", 2 to 5 "weeks old", and "P7" (P and 2 to 41) standing alone, not just after slide, panel, patient, sample, section, chip or donor, and not when the name holds a word that makes it a gene (knockout, reporter, null and the like). P42 and later is not read (mostly a gene: p53, p63). A gene such as p21 with no such word is still read as a day: read the reason. Otherwise not stated |
| `stage_not_stated_grouped_with` | A Dataset whose stage is not stated goes into the sets of this stage (column `set_stage`), and stays marked "not stated" in the column `stage` of `survey.tsv` and in `SURVEY.md`, so that the sets do not fall apart: most names state no stage, and most of those are adult. It must name a stage of `stages`; a stage that is not there stops the run. Empty (`""`): such Datasets form sets of their own; then the `same_region` lines, which name the stage adult, do not apply to those sets, so they are "not judged" and rank lower. | adult |

## Sections of one part of an organ

| Setting | The rule | Shipped value |
|---|---|---|
| `part_of_organ` | Per merged tissue: a section whose tissue field is one of `tissue_given`, or whose name holds one of `name_words`, holds one part of the organ only. It stays in its set, but the set's `n_technologies_whole_organ` does not count it, and `technologies_part_only` names the technologies that only such sections give. | brain: tissue field olfactory bulb, hippocampus, cerebellum, cortex; name words olfactory bulb, hippocampus, cerebellum, cortex, dlpfc |

## Likely duplicate deposits

| Setting | The rule | Shipped value |
|---|---|---|
| `likely_duplicates.same` | Datasets that agree on all these columns of `survey.tsv` are marked as likely copies of each other in the column `likely_duplicates`, and in their reason; none is dropped. `n_rna_genes` is the index's number of genes when the gene counts were not read; a Dataset with a molecule count of 0 is never marked. The set's `n_likely_extra_copies` is how many of its Datasets are extra copies. | platform, organism, tissue, n_rna_genes, n_molecules |

## What makes two Datasets different technologies

A technology is the platform, its chemistry and its preparation.

| Setting | The rule | Shipped value |
|---|---|---|
| `technology.chemistry` | Per platform, the first chemistry rule that fits gives the label; a rule with no condition always fits. | VisiumHD: `3'` when the id holds 3prime or the name 3-prime or 3 prime, else `probe`. CosMx-SMI: `WTx` with 15000 genes or more in the index, else `1k`. Seq-Scope-X: `proteome` when the name holds proteom, else `WTA` |
| `technology.preparation` | The preparation is read from the name and id, the first rule that fits. | `FFPE`: name holds ffpe, or an id part is ffpe. `fixed frozen`: name holds fixed frozen. `FF`: name holds fresh frozen or the whole word ff, or an id part is ff |
| `technology.unstated_preparation_counts` | Two preparations of one platform are two technologies; a Dataset whose preparation is not stated adds no technology beside Datasets of its platform whose preparation is stated. | false |

## Which sets qualify

| Setting | The rule | Shipped value |
|---|---|---|
| `minimum_technologies` | A set (one merged tissue, one stage, one organism group) qualifies with at least this many technologies among its included Datasets. | 2 |

## How the qualifying sets are ranked

| Setting | The rule | Shipped value |
|---|---|---|
| `ranking.order` | The sets are ranked by these criteria in this order; a later one only breaks ties of the earlier ones. `technologies_whole_organ` (the technologies with a section of the whole organ) may also be named. | technologies, same_region, whole_transcriptome_reference, clear_structures, technologies_with_normal_sample |
| `ranking.whole_transcriptome_min_genes` | A set has a whole-transcriptome reference when one of its included Datasets has at least this many RNA genes. | 10000 |
| `same_region`, `ranking.same_region_points` | Whether the Datasets of a set show the same anatomical region is a person's judgement, one line per set; a set with no line is "not judged" and gets no points. | same: 2 points; partly: 1; 19 sets judged on the catalog of 2026-10 |
| `known_structures` | Each merged tissue has a note of its known structures and how clear they are, from 0 to 2; a tissue that is not listed gets 0. | 2: brain, kidney, colon, small intestine, liver, pancreas, lymph node, tonsil, testis, skin, ovary, spleen, whole body (neonate). 1: lung, whole embryo, limb. 0: heart |
| `ranking.normal_disease` | A sample is normal when its disease field is exactly one of these; the last criterion counts the technologies that have a normal sample. | normal |
