# The same structure in every platform: the cartoagent-lite scripts

No install is needed: one script with three commands, run with `python3`. It needs the Python packages numpy,
pandas, matplotlib and Pillow (`python3 -m pip install numpy pandas matplotlib pillow`). How far marker genes
spread beyond a region is another script, with its own commands page in skill `boundary-spread`.

## Where the script is

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/platform_panels.py`:

- cartoagent-lite as an installed plugin, or a checkout of it: two folders above this skill's folder
  (`<this skill's folder>/../..`);
- inside a cartoagent checkout: its `lite/` folder. Use the checkout's `.venv/bin/python` in place of `python3`.

```bash
LITE=<that folder>
test -f "$LITE/cartoagent_lite/platform_panels.py" || echo "LITE is not the cartoagent-lite folder"
```

## What it needs

- **Network:** anonymous https reads from `cartostore.s3.amazonaws.com` (each Dataset's Catalog, its gene count
  table and the gene tile files of the fields).
- **punkst** reads the molecules. The script looks at `--punkst`, the variable `CARTOAGENT_PUNKST`, an earlier
  download in `<work>/punkst/` and `PATH`, and otherwise downloads the release build (hosts `github.com` and
  `release-assets.githubusercontent.com`). Where no punkst can run, the molecules are read with Python and one
  line says so; reading is then much slower, most of all for a whole-Sample overview.
- A Dataset is given by the full address of its Catalog, `s3://<bucket>/<path>/catalog.yaml`.

Every command takes `--out-dir` (results) and `--work` (working files: punkst, and the molecules read, which are
kept so that a second run reads nothing again).

**Steps.** Give every new step `--out-dir results --step NAME`, as the commands below do: each run then gets a
numbered folder (`results/01-genes/`, `results/02-overview/`, ...), a line in `results/results.log.jsonl`, and a
place on the summary page that `report.py` writes (skill `present-results`). `<NN>` below is the number a step was
given; the run prints it. A file that no logged run wrote, such as a gene table written without `--step` before
the first step, is not on the page.

## 1 · Which genes each Dataset has

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    --genes <GENE1>,<GENE2>,<GENE3> --out-dir results --work work --step genes
```

It prints one row per Dataset with the molecules of each gene (or "not on it"; "0 (listed)" for a gene the Dataset
lists without any molecule; "no counts" where the Dataset gives no number), names the genes that are on every
panel, and writes:

- `gene_table.tsv`: per Dataset and gene: `on_panel`, `name_in_dataset` (the Dataset's spelling), `molecules`,
  `rank` (1 = the Dataset's most abundant gene), with the Dataset's `platform`, `organism`, `disease`, `n_genes`
  and `n_molecules`, and `state`: "measured", "not on the panel", "listed, no molecules" or "counts not
  available". Only "measured" counts for "on every panel";
- `SELECTION.md`, started: the Datasets considered, and empty tables for the Dataset chosen per technology, the
  genes with their references, and the fields. You complete it;
- `panels.yaml`, started: the spec that `draw` reads, with the lines to fill in marked TODO. Each panel's label is
  the technology as skill `catalog-survey` names it (platform, chemistry and preparation, such as "CosMx-SMI 1k
  FFPE"), followed by the organism and the disease where these differ between the Datasets of the set. Two panels
  that would still share a label get their Dataset id after it.

A `SELECTION.md` or `panels.yaml` that is already there is left as it is. All three stay in the step's folder
(`results/<NN>-genes/`), so the summary page lists them with the step; complete `SELECTION.md` there.

## 2 · Find the field

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" overview \
    --dataset s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    --genes <GENE1>,<GENE2> --out-dir results --work work --step overview
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --dataset s3://<bucket>/<path A>/catalog.yaml \
    --genes <GENE1>,<GENE2> --box <x0>,<y0>,<x1>,<y1> --name <dataset>-crop --out-dir results/<NN>-overview \
    --work work
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --spec results/<NN>-genes/panels.yaml \
    --out-dir results --work work --step fields
```

- **The first run of a step takes `--step`; further runs of the same step** (a crop at full detail, other genes)
  take `--out-dir results/<NN>-<name>`, the step's numbered folder, and no `--step`. They are then that step
  again, with its number and title, and the summary page shows them together.
- **Several Datasets** after `--dataset` are drawn on one sheet, each under its technology and id: one picture
  (`overview.png`, or `--name`) and one step for the whole set. A Dataset with none of the genes is left out and
  named in the note beside the picture.
- **With `--spec`** the Datasets, the genes, the gene colours and the panel labels come from the spec
  (`--dataset` and `--genes` still overrule), and the field of each panel that has a centre is drawn as a box.
- Without `--box` it draws the whole Sample from a thinned zoom level (4 levels above the deepest; `--zoom` sets
  another). Use it to find the place, never to count.
- With `--box` (one Dataset) it draws every molecule of the box.
- The axes are the Dataset's own µm, y growing downwards. Read the field's centre off them. For an expansion assay
  these are the expanded coordinates: give the centre as you read it.
- `--dot` sets the dot size of the picture. It is a working picture: it is not a result and has no scale bar. Its
  legend names the genes, without counts.
- The default title of the step is built from the options, such as "Overview: <technology> · <dataset>
  (<GENE1>, <GENE2>)" or "Overview: <tissue>, 4 Datasets (<GENE1>, <GENE2>)".

## 3 · The spec

Complete `panels.yaml`:

```yaml
tissue: <tissue>
structure: <the structure the panels show>
field_um: [1500, 1000]        # width and height of every panel, in µm of tissue
um_per_px: 0.5                # default 0.5
scalebar_um: 200              # default: a round length of at most a quarter of the width
columns: 2                    # default 2
genes:                        # at most 5; the first is drawn on top
  - gene: <GENE1>
    color: "#ff00ff"          # default order: magenta, yellow, cyan, white, orange
    radius_um: 4              # default 3; one value for every panel
    opacity: 0.9              # default 0.85
    role: main                # main, context, or added (a marker added for a panel that lacks the main gene)
    marks: <the structure it marks>
    reference: <where that is known from>
panels:
  - label: <technology, as the panel is titled>
    dataset: s3://<bucket>/<path A>/catalog.yaml
    center: [<x>, <y>]        # the field's centre, in this Dataset's µm
    rotate: 0                 # degrees the picture is turned, counter-clockwise as seen (default 0)
    flip: false               # mirrored left to right after the turn (default false)
```

- `relies_on: <GENE>` on a panel names the added marker it relies on; without it, a panel that has none of the
  main genes relies on the first added gene it has.
- `expansion: <factor>` on a panel overrules the table of expansion assays, `$LITE/data/expansion.tsv` (looked up
  by Dataset id, then by platform; every other Dataset is 1). With a factor the panel covers factor times the
  field in the Dataset's own coordinates, which is the same tissue area, and its scale bar is in tissue µm. The
  caption says that the panel is expansion-corrected; nothing is written into the picture.
- `bin_um: <side>` on a panel gives the side of the platform's squares in the Dataset's coordinates, for a
  platform that reports counts per square (0: the molecules have places of their own). Without it the script
  looks: when the places read lie on a regular lattice of 0.4 µm or more, the panel is treated as squares. The
  molecules of a square are then drawn at random places inside it (the same places in every run), because a dot
  smaller than the square, drawn at every centre, leaves a regular mesh of dark lines.
- More than 5 genes, two genes with one colour, or a panel without a centre stop the script with one sentence.

## 4 · Draw

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml \
    --out-dir results --work work --step figure
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml \
    --out-dir results/<NN>-figure --work work --only "<label of one panel>"
python3 "$LITE/cartoagent_lite/platform_panels.py" draw \
    --spec results/<NN>-<set 1>-genes/panels.yaml results/<NN>-<set 2>-genes/panels.yaml \
    --out-dir results --work work --step figure
```

Keep every spec inside the results folder (the `genes` step starts it there), so that the ZIP holds it and the
step's command can be run again from the hand-over. A spec that lies outside the folder of its figure is copied
beside the figure as `figure.spec.yaml` (or `.json`).

The figure is a step of its own (`--step figure`), with the role of a result: the summary page lists it under
"Main figures". To draw it again, or one panel of it (`--only`), give that step's folder as `--out-dir` and no
`--step`. A draw with no `--out-dir` and no `--step` writes beside the spec; when the spec lies in the folder of
another step (the gene table's), draw stops with one sentence instead of filing the figure as part of that step.

**When it does not draw.** The command stops with one sentence and writes nothing when

- the spec has one panel only (a comparison needs two Datasets or more),
- no gene of role main or added is measured in every Dataset of the spec, or
- a Dataset has fewer than two of the genes (for a spec of one gene: not that gene).

"Measured" means listed with molecules: a gene listed with zero molecules does not count. Most stops come before
any field is read; a gene whose counts are not available is judged after its field was read (molecules there
count as measured), and the stop then still writes no panel. A figure that an earlier run drew into the same
folder is removed with its panels at the stop (one line says so), so that no figure stays behind that looks like a comparison
of the changed spec. Choose genes that every panel has, or drop the panel; otherwise name the set as not
compared. `--draw-anyway` draws the figure all the same. Its caption then begins with
"Not a comparison of like with like", one line of the run says so, and the step is filed as working material,
not as a result, with the title "<structure>: N panels, not a comparison (drawn anyway)".

**Several specs** after `--spec` are drawn one after the other, so no script of your own is needed for many sets.
With `--step NAME` each spec becomes a step of its own, named `NAME-<the spec's folder>`; without it each spec
writes beside itself, or into a folder of its own inside `--out-dir`. A spec that is not drawn does not stop the
others and gets no step: its error line starts with the spec's path, and the command ends with exit 2 and a last
line that names every spec not drawn. Write each such set into the notes as not compared, with the reason, so
that the summary page says it. The default title of a step is "<structure> on N technologies", and the Datasets
of the spec are recorded with the step.

It writes beside the spec (or into `--out-dir`):

| File | What it holds |
|---|---|
| `out/<panel>.png` | one panel, with its scale bar on a dark box; `out/<panel>.json` says what was drawn (the field, the molecules of each gene inside it, the genes not on the panel) |
| `figure.png` | the grid at full size: the label above each panel, in grey the genes that panel lacks or lists without molecules, one legend row |
| `figure_preview.png` | the same, 2000 pixels wide, for looking and sending |
| `coverage.tsv` | per panel and gene: `on_panel`, `name_in_dataset`, `molecules_in_dataset`, `molecules_in_field`, `role`, `relies_on` (yes for the added marker a panel relies on), `state` (as in the gene table; a gene without counts that has molecules in the field is "measured"), `field_share_dots` (the share of the field its dots cover, 0 to 1), `field_share_tissue` (the share of the field that is tissue) and `panel_notes` |
| `figure.caption.md` | the caption. First what the reader needs: the field, the scale bar, the genes with their colours and what they mark, and panel by panel what it lacks and what was noted. Then, under the heading "Settings", every value: colours as numbers, radii, each panel's Dataset address and field, the molecules in each field |
| `field_locations.png`, `field_locations.caption.md` | every Dataset's whole Sample (a thinned copy) with the field of its panel as a box. Look at it to check that each field lies where you meant. `--no-field-picture` leaves it out (it reads a thinned copy of every Sample) |
| `settings.json` | every value used, the defaults and the thresholds below included |
| `figure.spec.yaml` | a copy of the spec, only when the spec lies outside this folder |

**What it says about each panel.** One line per panel gives the molecules of each gene in the field, the share of
the field under dots and the share that is tissue, and one of these notes where it applies (the same words are in
`panel_notes` and in the caption):

| Note | When | Setting in the script |
|---|---|---|
| full | the dots of one gene cover 50 % of the field or more | `FULL_SHARE` |
| nearly empty | the dots of all genes together cover less than 5 % of the field | `EMPTY_SHARE` |
| field partly outside tissue | tissue in less than 90 % of the field. The field is cut into squares of 50 µm; a square with a molecule of any gene in the files read is tissue. Not said for a thin Dataset (fewer than 10 molecules per tissue square) | `TISSUE_MIN_SHARE`, `TISSUE_CELL_UM`, `TISSUE_MIN_PER_CELL` |

A pixel counts as covered by a gene when at least half of one dot's opacity lies on it (`DOT_SHOWS`). The notes
are prompts to look, not verdicts. A ratio of `molecules_in_field` between two panels describes those two fields;
it is not the sensitivity of a platform.

How a panel is drawn: black background; each molecule is a disc of the gene's radius and opacity (a record that
carries a count, as on a spot platform, is drawn as that many discs in one place, or, on a platform of squares,
at random places inside its square); the first gene of the spec is on top. `--only` draws the panel with that
label again and keeps the others; give it once per panel, with one spec.

## Not here

No upload and no git commit. The script of this skill writes no page of its own: give each new step `--out-dir
results --step NAME` (a run into a step again: that step's folder and no `--step`), and at the end hand over the
summary page and the ZIP that `report.py` writes (skill `present-results`). No score of how localized a gene is: which genes to use is your
choice from references and from the overviews. Panels of several figures on one page, fields from an ROI file and
whole-organ fields are not drawn by the panel script. It proposes no field: you choose each centre from the
overviews. It does not line the Datasets up with each other, and it runs no test.
