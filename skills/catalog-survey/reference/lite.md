# Survey the catalog: the cartoagent-lite script

No install is needed: one script, run with `python3`, that needs nothing but Python (3.11 or newer). No punkst.

## Where the script is

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/catalog_survey.py`:

- cartoagent-lite as an installed plugin, or a checkout of it: two folders above this skill's folder
  (`<this skill's folder>/../..`);
- inside a cartoagent checkout: its `lite/` folder. Use the checkout's `.venv/bin/python` in place of `python3`.

The cartoagent-lite folder is the one that holds `cartoagent_lite/` and `AGENTS.md`. When this skill's folder was
reached through a link (`.agents/skills/<name>` is one), resolve the link first, and never cut folder names off the
path as text: `(cd -P "<this skill's folder>/../.." && pwd)` works on macOS and Linux and prints the full path of
the folder two above the real skill folder. If the check below fails, find the folder that holds both and set
`LITE` to its full path.

```bash
LITE=<that folder>
test -f "$LITE/cartoagent_lite/catalog_survey.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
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

It prints the number of Datasets included and excluded, the top ranked sets (`--top N`, 10 unless given), and a
few lines on the figure rule: how many sets have the minimum number of technologies, the sets that meet the figure
rule with their numbers, and the sets that do not, each with the reason. It writes into `--out-dir`:

| File | What it holds |
|---|---|
| `survey.tsv` | one row per Dataset: `dataset`, `name`, `platform`, `technology`, `organism_group`, `tissue` (as merged), `stage` ("not stated" when the name and id state none), `set_stage` (the stage of the set it is in), `decision` (included or excluded), `counts_for_figure` (yes when the figure rule of its set counts it: a normal sample, a section of the whole organ or of one part of it, of the set's `figure_day` in an embryonic or fetal set; the panels start from these, and another Dataset becomes a panel when the user asks for it. "yes:" is followed by what to keep in mind: "a section of one part of the organ (hippocampus)", a panel where it holds the regions of the figure, and "stage not stated, taken as adult", a panel to mark so. Otherwise "no:" and why), `disease`, `likely_duplicates` (the Datasets it is likely a copy of), `organ_part` (the part of the organ, when the section holds one part only; such a section counts for the figure rule unless whole organs only were asked for), `day` (the day of an embryonic or fetal Dataset, such as E14.5; empty when none is stated, or several), `platform_chemistry`, `preparation`, `organism`, `tissue_given`, `n_genes_index`, `n_rna_genes`, `n_protein_channels`, `n_molecules`, `rule` (which rule excluded it), `reason` (one sentence), `address` (the Catalog address), `stage_from` (the word that gave the stage; empty when the stage is not stated), `set_rank` (the rank of its set, when the set qualifies). The Datasets of the ranked sets come first, in rank order |
| `survey_sets.tsv` | one row per set: `rank`, `tissue`, `stage`, `organism_group`, `qualifies` (at least the minimum number of technologies), `meets_figure_rule` (yes or no), `n_technologies`, `n_figure_technologies` (technologies that each have a normal sample, a section of the whole organ or of one part of it (whole organ only with `--figure-whole-organ-only`), on `figure_day` in an embryonic or fetal set: the number the figure rule counts), `figure_day` (in an embryonic or fetal set, the day with the most such technologies, the one the rule counts), `same_region`, `figure_rule_failed` (which part of the figure rule the set fails, in plain words; empty when it meets it), `figure_technologies` (their names), `figure_datasets` (the Datasets that count: the panels start from these), `figure_technologies_part_only` (technologies the figure rule counts that only a section of one part of the organ gives: check on the overview that it holds the regions), `days` (for an embryonic or fetal set: one day or several, and which), `n_technologies_normal_whole_organ` (technologies with a normal section of the whole organ, over all days), `n_stage_not_stated` (its Datasets whose stage is not stated), `n_likely_extra_copies` (its Datasets that are likely extra copies of another), `n_technologies_whole_organ` (technologies with a section of the whole organ, normal or not), `n_technologies_normal` (technologies with a normal sample, of the whole organ or not), `n_datasets`, `technologies_normal_whole_organ`, `technologies_part_only` (technologies that only sections of one part give), `whole_transcriptome_reference`, `clear_structures`, `structures`, `technologies`, `note`, `datasets`. The columns of the figure rule come first, so that a summary page, which shows the first 12 columns, shows them |
| `SURVEY.md` | a few lines first: the sets with the minimum number of technologies, those that meet the figure rule with the technologies (and day) that count, and those that do not with the reason; then the rules applied; then the counts per reason, the ranked sets, the Datasets of each ranked set and of each set that meets the figure rule (also one under the listing minimum, marked "Not ranked") with their stage, day, whether each counts for the figure rule, and addresses, the likely duplicate deposits, the sets that do not qualify, the reads that failed |
| `rules_applied.tsv` | one line per rule (about 15): `rule` (in plain words), `value`, `from` (`default (data/catalog_survey.yaml)`, `option --...` or `settings file <path>`, decided value by value: a value of the user's settings file that equals the default is a default), then three numbers of Datasets, of which a rule has one and 0 in the others: `left_out` (excluded from the survey), `no_figure` (kept in their set, but not counted for a figure, or in a set this rule gives no figure) and `marked_only` (kept and counted as before: renamed, taken as adult, marked as a likely copy, or listed without a rank), `effect` (what it did to them), `setting` (the key). `SURVEY.md` holds the same table near its top, under *Rules applied*: copy it into the notes of the session under `## Rules applied` (a value the table marks as from an option or a settings file is "the user's request", one it marks as a default is "a default"; only `left_out` is "left out", and the three numbers are never added together) |
| `survey_settings.yaml` | every setting this run used |

## Change a rule

The settings file is `$LITE/data/catalog_survey.yaml`: its values are defaults, for what the user did not say.
Each rule is explained there and in [rules.md](rules.md), whose table *How a prompt states a rule* gives the
option or the key for each rule. Do not edit that file for an analysis. Copy it, or write a file with only the keys you change, and give it:

```bash
python3 "$LITE/cartoagent_lite/catalog_survey.py" --settings my_survey.yaml --out-dir results/catalog-survey-mine
```

A top-level key of your file replaces the whole of the same key of `data/catalog_survey.yaml` (give the complete
list or table for that key: `figure_rule` with its four required keys `minimum_technologies`, `same_region`,
`one_day_stages` and `day_patterns`, `ranking` with all four of its keys; one given in part stops the run and names
what is missing). In such a key, only the values you changed are marked as yours in `rules_applied.tsv`; the
others stay defaults.

`figure_rule` has a fifth key, `whole_organ_only`, that may be left out: the default (false) then applies, a
section of one part of the organ counts for a figure, and the run prints one line that says so. A
`survey_settings.yaml` written before this key existed has no such line in its `figure_rule`, and that run counted
sections of the whole organ only: to get its result again, add `whole_organ_only: true` to its `figure_rule`, or
give `--figure-whole-organ-only`.

These values also have options:

- `--min-technologies N`: the fewest technologies for a set to be listed and ranked (2 in the settings file);
- `--figure-min-technologies N`: the fewest technologies, each with a normal sample (a section of the whole organ
  or of one part of it), for a set to meet the figure rule (3 in the settings file; a user who names two
  technologies gets 2);
- `--figure-whole-organ-only`: count only sections of the whole organ for the figure rule (in the settings file a
  section of one part, such as a hippocampus, counts);
- `--figure-same-region VALUE ...`: the `same_region` values that pass the figure rule (`same` in the settings
  file; `"not judged"` is the value of a set nobody judged);
- `--figure-one-day-stages STAGE ...`: the stages whose Datasets must be of one day (embryonic and fetal in the
  settings file; give the option with no stage to compare all days together); a word that is not a stage of the
  settings, like a same-region value that no set can have, stops the run;
- `--normal-disease VALUE ...`: the values of the disease field that count as a normal sample, for the figure rule
  and the ranking (normal in the settings file; for diseased beside normal, give their disease values too);
- `--wt-min-genes N`: the fewest RNA genes of a whole-transcriptome reference (10000 in the settings file).

```bash
python3 "$LITE/cartoagent_lite/catalog_survey.py" --figure-min-technologies 3 --figure-same-region same partly --out-dir results/catalog-survey
```

Other options:

- `--tissue <merged tissue>` keeps only the Datasets of one merged tissue; the rules do not change.
- `--no-gene-counts` reads no gene count file: protein channels are then not seen, and the number of genes is the
  index's.
- `--jobs N` and `--timeout SECONDS` set how many gene count files are read at a time and how long one read may
  take.
- `--index DIR|URL` reads the index from another folder or link (also the variable `CARTOAGENT_LITE_INDEX`).

## Not here

The script writes no page of its own (at the end of the session, `report.py` builds the summary page, the
record page and the ZIP: skill `present-results`), uploads nothing and makes no git commit. It does not draw anything: to look at a
section, use skill `spatial-maps` or the overview of skill `cross-platform-benchmark`.
