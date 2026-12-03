# The same structure in every platform: the cartoagent-lite script

No install is needed: one script with three commands, run with `python3`. It needs the Python packages numpy,
pandas, matplotlib and Pillow (`python3 -m pip install numpy pandas matplotlib pillow`).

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

## 1 · Which genes each Dataset has

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    --genes <GENE1>,<GENE2>,<GENE3> --out-dir results/cross-platform --work work
```

It prints one row per Dataset with the molecules of each gene (or "not on it"), names the genes that are on every
panel, and writes:

- `gene_table.tsv`: per Dataset and gene: `on_panel`, `name_in_dataset` (the Dataset's spelling), `molecules`,
  `rank` (1 = the Dataset's most abundant gene), with the Dataset's `platform`, `organism`, `disease`, `n_genes`
  and `n_molecules`;
- `SELECTION.md`, started: the Datasets considered, and empty tables for the Dataset chosen per technology, the
  genes with their references, and the fields. You complete it;
- `panels.yaml`, started: the spec that `draw` reads, with the lines to fill in marked TODO.

A `SELECTION.md` or `panels.yaml` that is already there is left as it is.

## 2 · Find the field

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --dataset s3://<bucket>/<path A>/catalog.yaml \
    --genes <GENE1>,<GENE2> --out-dir results/cross-platform/overview --work work
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --dataset s3://<bucket>/<path A>/catalog.yaml \
    --genes <GENE1>,<GENE2> --box <x0>,<y0>,<x1>,<y1> --name <dataset>-crop --out-dir results/cross-platform/overview
```

- Without `--box` it draws the whole Sample from a thinned zoom level (4 levels above the deepest; `--zoom` sets
  another). Use it to find the place, never to count.
- With `--box` it draws every molecule of the box.
- The axes are the Dataset's own µm, y growing downwards. Read the field's centre off them. For an expansion assay
  these are the expanded coordinates: give the centre as you read it.
- `--dot` sets the dot size of the picture. It is a working picture: it is not a result and has no scale bar.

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
  field in the Dataset's own coordinates, which is the same tissue area, and its scale bar is in tissue µm and
  says "expansion-corrected".
- More than 5 genes, two genes with one colour, or a panel without a centre stop the script with one sentence.

## 4 · Draw

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/cross-platform/panels.yaml --work work
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/cross-platform/panels.yaml --work work \
    --only "<label of one panel>"
```

It writes beside the spec (or into `--out-dir`):

| File | What it holds |
|---|---|
| `out/<panel>.png` | one panel, with its scale bar; `out/<panel>.json` says what was drawn (the field, the molecules of each gene inside it, the genes not on the panel) |
| `figure.png` | the grid at full size: the label above each panel, in grey the genes that panel lacks, one legend row |
| `figure_preview.png` | the same, 2000 pixels wide, for looking and sending |
| `coverage.tsv` | per panel and gene: `on_panel`, `name_in_dataset`, `molecules_in_dataset`, `molecules_in_field`, `role`, and `relies_on` (yes for the added marker a panel relies on) |
| `figure.caption.md` | the caption: the field, the scale bar, the genes with what they mark, each panel's Dataset address and field, which panels lack which gene |
| `settings.json` | every value used, the defaults included |

How a panel is drawn: black background; each molecule is a disc of the gene's radius and opacity (a record that
carries a count, as on a spot platform, is drawn as that many discs in one place); the first gene of the spec is
on top. `--only` draws the panel with that label again and keeps the others; give it once per panel.

## Not here

No HTML report, no upload and no git commit. No score of how localized a gene is: which genes to use is your
choice from references and from the overviews. Panels of several figures on one page, fields from an ROI file and
whole-organ fields are not drawn by this script.
