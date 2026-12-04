# How far a marker gene spreads beyond its structure: the cartoagent-lite script

No install is needed: one script with two commands, run with `python3`. It needs the Python packages numpy,
pandas, matplotlib and Pillow (`python3 -m pip install numpy pandas matplotlib pillow`); it is faster with scipy
and runs without it.

## Where the script is

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/boundary_spread.py`:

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
test -f "$LITE/cartoagent_lite/boundary_spread.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
```

## What it needs

- **Network:** anonymous https reads from `cartostore.s3.amazonaws.com` (each Dataset's Catalog and the tiles of
  the box around each region).
- **punkst** reads the molecules. The script looks at `--punkst`, the variable `CARTOAGENT_PUNKST`, an earlier
  download in `<work>/punkst/` and `PATH`, and otherwise downloads the release build (hosts `github.com` and
  `release-assets.githubusercontent.com`). Where no punkst can run, the molecules are read with Python and one
  line says so.
- A Dataset is given by the full address of its Catalog, `s3://<bucket>/<path>/catalog.yaml`.

## Measure, then compare

The skill says when to use this and how to read the numbers. One run per Dataset, then one run that puts
them together. Each Dataset needs an outline file of the regions in its own coordinates (GeoJSON; a CartoScope ROI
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
all of them; `outside_width_um` is the strip width of the skill; `d90_um`, `d50_um` and `d10_um` are read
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

No upload and no git commit. The script writes no page of its own: give each run `--out-dir results --step NAME`,
and at the end hand over the summary page and the ZIP that `report.py` writes (skill `present-results`). It places
no outline: the regions come from you. It does not line the Datasets up with each other, and it runs no test.
