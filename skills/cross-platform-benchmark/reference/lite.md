# The same structure in every platform: the cartoagent-lite scripts

No install is needed: one script with three commands for the panels (sections 1 to 4) and one with two commands
for the spread of marker genes beyond a region (section 5), run with `python3`. They need the Python packages
numpy, pandas, matplotlib and Pillow (`python3 -m pip install numpy pandas matplotlib pillow`); the spread script
is faster with scipy and runs without it.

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

## 5 · How far marker genes spread beyond a region

Skill section 8 says when to use this and how to read it. One run per Dataset, then one run that puts them
together. Each Dataset needs an outline file of the regions in its own coordinates (GeoJSON; a CartoScope ROI
file, a Feature or a FeatureCollection; holes and several parts are read), with the same region names in every
Dataset.

```bash
python3 "$LITE/cartoagent_lite/boundary_spread.py" measure --dataset s3://<bucket>/<path A>/catalog.yaml \
    --rois regions_A.geojson --region-genes "<region 1>=<GENE1>,<GENE2>" --region-genes "<region 2>=<GENE3>,<GENE4>" \
    --pool --control-genes <GENE5> --mask-others --out-dir results --work work --step spread-A \
    --title "<platform A>: marker genes by the distance from their region"
python3 "$LITE/cartoagent_lite/boundary_spread.py" measure --dataset s3://<bucket>/<path B>/catalog.yaml \
    --rois regions_B.geojson --region-genes "<region 1>=<GENE1>,<GENE2>" --region-genes "<region 2>=<GENE3>,<GENE4>" \
    --pool --control-genes <GENE5> --mask-others --pixel 2 --out-dir results --work work --step spread-B \
    --title "<platform B>: marker genes by the distance from their region"
python3 "$LITE/cartoagent_lite/boundary_spread.py" compare \
    --table "<platform A>=results/01-spread-A/01-spread-A.bands.tsv" \
    --table "<platform B>=results/02-spread-B/02-spread-B.bands.tsv" \
    --out-dir results --step spread-platforms --title "Marker genes by the distance from their region, per platform"
```

`measure` reads the molecules of one box around each region (its bounds plus the distance measured; boxes that
overlap are read once) and keeps the table in `--work`, so a second run reads nothing again. Only the tiles of
that box are fetched; how long the reading takes depends on the box and the network. The measuring itself takes
seconds once the molecules are read: about 1 s for a square region 2 mm across, about 10 s for a round one 3 mm
across. Where no punkst can run the molecules are read with Python (about 25,000 a second) and one line says so.
`--punkst PATH` names the punkst program.

| Option of `measure` | Default | What it does |
|---|---|---|
| `--rois FILE` | required | the outline file; repeat for more files. `--regions NAME,NAME` measures only those |
| `--genes G,G` | none | marker genes measured in every region |
| `--region-genes NAME=G,G` | none | marker genes of one region; repeat per region |
| `--pool` | off | adds the line `(markers together)`: the marker genes of a region counted as one |
| `--control-genes G,G` | none | genes that do not belong to the regions. The line `(all molecules)` is always added |
| `--mask-others` | off | leaves the other regions of the outline files out of the area and of the counts |
| `--mask FILE` | none | more regions to leave out (a neighbour that also expresses the gene); repeat. `--mask-margin UM` widens every masked region (default 0) |
| `--band UM` | 5 | the width of a distance band |
| `--max-distance UM` | 100 | how far outside the outline to measure; a whole number of bands. `--inside-distance UM` limits how deep the bands of the table and the figure go (default: the same); the summary does not change with it |
| `--background-from UM` | 60 % of `--max-distance` | the background is the density from here to `--max-distance` |
| `--near UM` | 10 | the strip just outside whose density is reported |
| `--pixel UM` | 0 | the side of the platform's squares or bins (2 for Visium HD at full detail). Each molecule is placed at random inside its square (`--seed`, default 0), and `--band` must be at least this wide. 0: molecules have their own places |
| `--cell UM` | 1 | the grid on which the areas are counted, at most half of `--band`; each cell is measured at one random point inside it, so a band's area is right whatever the band and the cell. A region larger than about 4 mm across gets 2 µm cells by itself, with a note; no edge narrower than about one cell can be measured |
| `--tissue-cell UM` | 20 | a square of this size without any molecule is not tissue and has no area; 0: everything is tissue |
| `--value` | `relative` | y of the figure: `relative` (density / core density), `excess` (the background taken off first) or `density` (molecules per 100 µm²) |
| `--no-plot`, `--pdf`, `--font-size`, `--dpi` | | tables only; a PDF beside each line figure; the figure's text size and resolution |
| `--name NAME` | the numbered folder's name (such as `01-spread-A`), else `spread` | the first part of the file names; two steps never write files of one name |

`compare` takes `--table LABEL=FILE` once per Dataset (the band table of a `measure` run and the label of its
line; the summary table beside it is read too), `--genes G,G` (default: every marker gene; give
`"(markers together)"` for the pooled line), `--regions NAME,NAME` (default: every region), and `--value`, `--pdf`,
`--font-size`, `--dpi`, `--name` and `--out-dir` as above. Regions and genes are matched by name, without regard
to case.

| File of `measure` | What it holds |
|---|---|
| `<name>.<region>.map.png`, `.map.caption.md` | the measured area: the region (orange), 0 to the background distance (pale orange), the background ring (pale blue), tissue (grey), no tissue or masked (white), masked outlines (red). Look at it first |
| `<name>.<region>.png`, `.caption.md` | density against the distance from the outline, one line per gene: markers solid, the markers together black, controls dashed, all molecules dotted. Bands that hold less than 3 % of the region's area are not drawn |
| `<name>.bands.tsv` | per region, gene and band: `region gene role band d_start d_end d_mid area_um2 count density relative relative_excess`. `role`: marker, pooled, control or all. `density`: molecules per 100 µm². `relative` = density / core density; `relative_excess` = (density − background) / (core − background) |
| `<name>.summary.tsv` | per region and gene: `region_area_um2 inside_count inside_density core_density near_density background_density contrast step_z near_ratio outside_count outside_share outside_share_se outside_share_raw outside_width_um d90_um d50_um d10_um edge_width_um edge_width_se band_um pixel_um` |
| `<name>.settings.txt` | every value used, the definitions, and the notes of the run |

In the summary: `step_z` is the core density above the background in standard errors of counting noise. The
numbers of a step (`near_ratio` to `edge_width_se`) are left empty unless `step_z` is at least 3, so a gene spread
evenly gets none of them by chance. `near_ratio` is the density of the near strip above background over that of
the core;
`outside_share` counts molecules above background from 0 to `--background-from`, and `outside_share_raw` counts
all of them; `outside_width_um` is the strip width of skill section 8; `d90_um`, `d50_um` and `d10_um` are read
from bands of about 1 µm (at least one grid cell) after the profile is made to fall steadily outward, from
`--max-distance` inside to `--max-distance` outside, so they change neither with `--band` nor with
`--inside-distance`;
`edge_width_um` = `d10_um` − `d90_um`. The two `_se` columns say how much the number moves when every count is
drawn again 200 times (counting noise only, not the outline). The line of all molecules places the molecules of a
grid cell at the cell's random point, not each at its own place. Distances are exact within 20 µm of the outline;
farther out they can be up to about two grid cells too far near curved or sharp parts of the outline, nearly
always less than half a cell, the same for the areas and the molecules.

`compare` writes, per region and gene, `<name>.<region>.<gene>.png` (one line per Dataset) with its
`.caption.md`, and `<name>.bands.tsv` and `<name>.summary.tsv` with the column `dataset` (the label) in front. It
prints the summaries side by side. A figure draws at most 10 lines; with more tables the rest are named in the
caption and in a note.

Notes the script prints: a gene with no molecule near a region (not on the panel, or spelled another way; names
are matched without regard to case), a region so large that the areas are counted on larger cells, molecules
that sit on a regular lattice when `--pixel` was not given (a tilted lattice is not noticed: know the platform), a
region not measured because no part of it lies in tissue that counts (outside the section, or masked; the other
regions are measured), more than 10 marker genes (the figure draws 10, the tables hold all), and a control gene
or the line of all molecules that is not flat across the outline (the same sentence is in the caption). Two
regions whose names give the same file name get `_2`, `_3`. The script stops with one sentence when the parts of
a region overlap (merge them into one outline), when `--max-distance` is not a whole number of bands, and when
the grid cell is more than half a band.

## Not here

No upload and no git commit. The scripts of this skill write no page of their own: give each run `--out-dir results
--step NAME`, and at the end hand over the summary page and the ZIP that `report.py` writes (skill
`present-results`). No score of how localized a gene is: which genes to use is your
choice from references and from the overviews. Panels of several figures on one page, fields from an ROI file and
whole-organ fields are not drawn by the panel script. The spread script places no outline: the regions come from
you. It does not line the Datasets up with each other, and it runs no test.
