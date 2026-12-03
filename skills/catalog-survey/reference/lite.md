# Survey the catalog: the cartoagent-lite script

No install is needed: one script, run with `python3`, that needs nothing but Python (3.11 or newer). No punkst.

## Where the script is

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/catalog_survey.py`:

- cartoagent-lite as an installed plugin, or a checkout of it: two folders above this skill's folder
  (`<this skill's folder>/../..`);
- inside a cartoagent checkout: its `lite/` folder. Use the checkout's `.venv/bin/python` in place of `python3`.

```bash
LITE=<that folder>
test -f "$LITE/cartoagent_lite/catalog_survey.py" || echo "LITE is not the cartoagent-lite folder"
```

## What it reads, and the host to allow

Every read is an anonymous https GET to `cartostore.s3.amazonaws.com`:

- the index, two small files (about 125 KB together);
- for each Dataset its gene count file (`genes_bin_counts.json`, the setting `gene_counts_file`): 4 reads at a
  time, 60 seconds each at most, tried twice. The whole catalog takes about a minute the first time. A summary of
  each file (RNA genes, protein channels, molecules) is kept in `<work>/catalog-survey/genes/`, so a second run
  reads only the index.

A read that fails prints one line, `gene counts not read: <id> (<reason>)`, and the run goes on. When the index
itself cannot be read the script stops with one sentence that names the host to allow.

## Run it

```bash
python3 "$LITE/cartoagent_lite/catalog_survey.py" --out-dir results/catalog-survey --work work
```

It prints the number of Datasets included and excluded and the top ranked sets (`--top N`, 10 unless given), and
writes into `--out-dir`:

| File | What it holds |
|---|---|
| `survey.tsv` | one row per Dataset: `dataset`, `name`, `platform`, `technology`, `platform_chemistry`, `preparation`, `organism`, `organism_group`, `tissue_given`, `tissue` (as merged), `stage`, `disease`, `n_genes_index`, `n_rna_genes`, `n_protein_channels`, `n_molecules`, `decision` (included or excluded), `rule` (which rule excluded it), `reason` (one sentence), `address` (the Catalog address) |
| `survey_sets.tsv` | one row per set: `rank`, `tissue`, `stage`, `organism_group`, `qualifies`, `n_technologies`, `n_technologies_normal`, `n_datasets`, `whole_transcriptome_reference`, `same_region`, `clear_structures`, `structures`, `technologies`, `note`, `datasets` |
| `SURVEY.md` | the counts per reason, the ranked sets, the Datasets of each qualifying set with their addresses, the sets that do not qualify, the reads that failed |
| `survey_settings.yaml` | every setting this run used |

## Change a rule

The shipped settings are `$LITE/data/catalog_survey.yaml`; each rule is explained there and in
[rules.md](rules.md). Do not edit the shipped file for an analysis. Copy it, or write a file with only the keys
you change, and give it:

```bash
python3 "$LITE/cartoagent_lite/catalog_survey.py" --settings my_survey.yaml --out-dir results/catalog-survey-mine
```

A top-level key of your file replaces the whole of the same key of the shipped file (give the complete list or
table for that key). Two values also have options:

```bash
python3 "$LITE/cartoagent_lite/catalog_survey.py" --min-technologies 3 --wt-min-genes 15000
```

Other options:

- `--tissue <merged tissue>` keeps only the Datasets of one merged tissue; the rules do not change.
- `--no-gene-counts` reads no gene count file: protein channels are then not seen, and the number of genes is the
  index's.
- `--jobs N` and `--timeout SECONDS` set how many gene count files are read at a time and how long one read may
  take.
- `--index DIR|URL` reads the index from another folder or link (also the variable `CARTOAGENT_LITE_INDEX`).

## Not here

The script writes no page of its own (at the end of the session, `report.py` builds the summary page and the
ZIP: skill `present-results`), uploads nothing and makes no git commit. It does not draw anything: to look at a
section, use skill `spatial-maps` or the overview of skill `cross-platform-benchmark`.
