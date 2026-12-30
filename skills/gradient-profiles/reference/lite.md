# Gradient profiles: the cartoagent-lite scripts

No install is needed: the scripts run with `python3`. They need the Python packages numpy, pandas and matplotlib
(when one is missing they stop and say so; install them with `python3 -m pip install numpy pandas matplotlib`), and
`axis_trace.py` and `edge_profile.py` also scipy. `axis_profile.py` reads the molecules of the box around the band with the program
punkst; `axis_trace.py` reads the Dataset's hexagon file with Python alone. The scripts write plain files into one
results folder and keep no record of how a result was made.

- `axis_profile.py`: the labels and genes along an axis, the summary, the band and zone ROI files, a plain figure
  with its caption file and a settings file.
- `axis_trace.py options` and `axis_trace.py pick`: candidate axes through the hexagons of chosen factors, and the
  picked one as an axis file.
- `distance_profile.py`: genes by the distance to many small structures of one region, with the band table, the
  trend tests, the null of moved structures, a map of the structures, a plain figure and a settings file.
- `edge_profile.py`: labels by the distance from the edge of a structure, inside and outside, with named zones and
  their log2 ratios, a check map, one small panel per label and a settings file.

What the scripts do not do yet is listed under *Not done by the scripts yet*.

## Where the scripts are

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/axis_profile.py`:

- cartoagent-lite as an installed plugin, or a checkout of it: two folders above this skill's folder
  (`<this skill's folder>/../..`);
- inside a cartoagent checkout: its `lite/` folder (`<this skill's folder>/../../lite`, or `$CARTOAGENT_HOME/lite`
  when the skill was copied into a Workspace). Use the checkout's `.venv/bin/python` in place of `python3`.

The cartoagent-lite folder is the one that holds `cartoagent_lite/` and `AGENTS.md`. When this skill's folder was
reached through a link (`.agents/skills/<name>` is one), resolve the link first, and never cut folder names off the
path as text: `(cd -P "<this skill's folder>/../.." && pwd)` works on macOS and Linux and prints the full path of
the folder two above the real skill folder. If the check below fails, find the folder that holds both and set
`LITE` to its full path.

```bash
LITE=<that folder>
test -f "$LITE/cartoagent_lite/axis_profile.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
```

Every script lists its options with `--help`. `--catalog-dir DIR` reads the Dataset's small files from a local copy
of its folder instead of the network.

## punkst

`axis_profile.py` looks for punkst in this order: `--punkst PATH`; the variable `CARTOAGENT_PUNKST`; an earlier
download in the working folder (`<work>/punkst/bin/punkst`); `punkst` on `PATH`; when there is none, it downloads the
punkst release build for this machine into `<work>/punkst/` and uses it only when it matches the release's checksums;
when no working punkst can be had (the release has no build for this machine, the download fails, or the punkst
found is older than v0.1.5), it reads the molecules of the band with Python instead: slower, the same numbers, and
one line of the log says so and why. The skill `spatial-maps` (its `reference/lite.md`, section *punkst*) has the
details.

## 1 · An axis drawn by hand

Draw a map of the region first (skill `spatial-maps`), read the vertices in µm from the map's sidecar, and save them
as a GeoJSON LineString, for example `axis.geojson`:

```json
{"type": "Feature", "properties": {"name": "axis"},
 "geometry": {"type": "LineString", "coordinates": [[<x0>, <y0>], [<x1>, <y1>], [<x2>, <y2>]]}}
```

Or give the vertices directly with `--axis X0,Y0,X1,Y1,..` (µm; position 0 is the first vertex).

## 2 · An axis traced through a factor mask

```bash
python3 "$LITE/cartoagent_lite/axis_trace.py" options --dataset s3://<bucket>/<path>/catalog.yaml \
    --model <model> --factors <K>,<K> --links <L1>,<L2>,<L3> --min-points <N> \
    --rois <one section>.geojson --out-dir results/axis --name <name>
```

- The mask: the hexagons of `--model` whose most probable factor is one of `--factors`; with `--min-posterior P`,
  those whose probabilities over `--factors` add up to P or more. `--rois` keeps the hexagons inside the ROI files
  (give one tissue section at a time).
- `--links` (µm) and `--min-points` have no default: they are choices for each tissue. Ask the user, or try a few
  link distances and look. Pieces below `--min-points` are counted on the screen, never dropped silently.
- `--max-chains N` chains are drawn per panel (default 10); the table lists all.
- It writes `<name>.options.tsv` (section link_um chain n_points length_um x0 y0 x1 y1), the figure
  `<name>.options.png` (one panel per link distance, y up as CartoScope shows the tissue; each chain starts at an
  open circle and carries its number), and `<name>.options.npz` and `<name>.options.json` for `pick`.

Show the user the figure and the options, and let them pick the link distance and the chains in axis order. Then:

```bash
python3 "$LITE/cartoagent_lite/axis_trace.py" pick --options results/axis/<name> --link <L> --chains <I>,<J> \
    --out results/axis/<name>.axis.geojson
```

`pick` writes one LineString (its properties hold the length, the chains and the straight bridges between them) and
`<name>.axis.png` (the chosen chains and the written axis, from the square at position 0, with an arrow in the
direction of travel). `--reverse` runs the axis the other way.

## 3 · The profile

```bash
python3 "$LITE/cartoagent_lite/axis_profile.py" --dataset s3://<bucket>/<path>/catalog.yaml \
    --models <model>,<cell model>-cell --axis-file axis.geojson --band 150 \
    --bin 25 --depth-bin 25 --genes <G1>,<G2> --zones 0,<S1>,<S2>,end --smooth 3 \
    --out-dir results/profile --work work --name <name>
```

- `--models`: the layers to profile, one panel each: factor models, and `<cell model>-cell` for the clusters of
  segmented cells (each molecule takes the cluster of the cell it lies in; a molecule in no cell has no label).
- `--axis-file FILE` (one LineString) or `--axis X0,Y0,X1,Y1,..`.
- The window: `--band B` keeps the molecules within B µm of the axis (default 100); `--depth-range DMIN,DMAX` keeps
  DMIN ≤ d ≤ DMAX instead (write `--depth-range=-50,100` when DMIN is negative). d > 0 is on the left of the
  direction of travel as CartoScope shows the tissue.
- `--mask LAYER:K,K` keeps the molecules whose most probable label of LAYER is one of K (repeatable; all must hold).
  The layer of a mask is read even when it is not in `--models`. Report the mask: the zone files cannot carry it.
- `--rois FILE ..` keeps only the molecules inside the ROI files (the band and zone files are not cut to them).
- `--bin` is the bin width along the axis in µm (default 25); `--depth-bin` adds bins by distance from the axis
  (the table `<name>.profile2d.tsv`).
- `--hard` counts each molecule for its most probable label only; the default adds count × probability to each of
  its three most probable labels.
- `--genes G,G` adds gene counts per bin (`<name>.profile.genes.tsv`) and a gene figure. A gene with no molecule
  near the axis gets a note: check that it is on the panel.
- `--zones S0,S1,..,end` writes the band between consecutive positions (µm; `end` = the axis length) as ROI files.
- `--peak-min-count N`: in the summary, the bin of a label's largest fraction is looked for among bins with at least
  N molecules (default 100; a near-empty bin can have any fraction).
- The figure: `--keep [LAYER:]K,K` names the labels to draw (repeatable; default the `--top` heaviest of each layer,
  8); the rest is one grey dashed line. `--stacked` draws stacked shares instead of lines. `--smooth N` is a rolling
  mean over N bins, for display only (default 1); `--min-count N` blanks bins with fewer molecules (default 100; a
  grey band). `--label-mode` (`K`, `name`, `K:name`), `--font-size`, `--dpi`, `--no-plot`.
- `--allow-partial-labels` goes on when most molecules came back without a label (say so in the report).
- `--out-dir` (default `results/profile`) holds the results, `--work` (default `work`) punkst's tables and the
  downloaded punkst; `--name` (default `axis`) is the first part of the file names; `--punkst PATH` as above.

### What it writes

- `<name>.profile.tsv`: one row per bin, layer and label (zero rows included): layer bin s_start s_mid s_end K name
  color mass fraction per1k n_molecules coverage bin_molecules bin_count labeled_mass weight sample dataset.
- `<name>.profile.summary.tsv`: per layer and label: mass share mean_s s_q10 s_q50 s_q90 peak_mass_s peak_mass
  peak_fraction_s peak_fraction.
- `<name>.profile2d.tsv` (`--depth-bin`): the same by position bin and distance bin (dbin d_start d_mid d_end); only
  cells that hold molecules.
- `<name>.profile.genes.tsv` (`--genes`): bin s_start s_mid s_end gene count per1k bin_count.
- `<name>.profile.axis.geojson` (the axis) and `<name>.profile.band.geojson` (the band as a CartoScope ROI). Draw the
  band on a map before reading any curve: `maps.py factors ... --roi results/profile/<name>.profile.band.geojson`
  (skill `spatial-maps`).
- With `--zones`: `<name>.zones.rois.geojson` (all zones, one ROI each), `<name>.zone01.geojson` .. (one zone per
  file) and `<name>.zones.tsv` (zone s_start s_end d_min d_max area_um2 n_molecules count file).
- `<name>.profile.png` and `.pdf` (one panel per layer; no caption text in it) with `<name>.profile.caption.md`, and
  with `--genes` `<name>.profile.genes.png`, `.pdf` and `.caption.md`.
- `<name>.profile.settings.txt`: every value used (axis, window, bins, weights, mask, genes, zones, the box read, the
  molecules kept at each step, punkst, what the figure shows).

The installed command writes the same rows and numbers for the same axis, window and layers (it names the Dataset
by its Catalog id in `dataset`, as these tables do), and its band and zone outlines are the same.

## 4 · Tests on zones

The zone files go to the scripts of skill `compare-conditions`:

```bash
python3 "$LITE/cartoagent_lite/composition.py" --dataset s3://<bucket>/<path>/catalog.yaml --models <model> \
    --rois results/profile/<name>.zones.rois.geojson --out-dir results/zones --work work
python3 "$LITE/cartoagent_lite/region_de.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --a results/profile/<name>.zone01.geojson --b results/profile/<name>.zone03.geojson \
    --out-dir results/zones --work work
```

Read them as that skill says (direction, false discovery rate, the low-count flag). The mask is not in the zone files.

## 5 · Genes by the distance to structures

```bash
python3 "$LITE/cartoagent_lite/distance_profile.py" --dataset s3://<bucket>/<path>/catalog.yaml \
    --genes <G1>,<G2>,<G3> --structure-genes <S1>,<S2> --model <model> --host-factors <K>,<K> \
    --box <xmin>,<ymin>,<xmax>,<ymax> --null 200 --out-dir results/distance --work work --name <name>
```

It reads the molecules of the region with punkst (or with Python where no punkst can run), finds the structures,
cuts the tissue around them into square bins, and sums and tests each gene by the distance to the nearest structure.
It needs no scipy. Look at `<name>.distance.map.png` before any number.

The structures, one of:

- `--structure-genes G,G`: genes whose molecules mark the structures;
- `--structure-factors K,K` (with `--model`): the molecules whose most probable factor is one of these;
- `--structure-file FILE`: polygons of a GeoJSON file taken as the structures as they are (ROI files, for example
  from skill `define-regions`; or the outlines punkst writes with `tile-op --hard-factor-mask`, one feature per
  factor: `--structure-file-factors K,K` keeps the features of these factors). Holes are not read.

| Option | Default | Meaning |
|---|---|---|
| `--genes G,G` | | the genes to profile; a gene with no molecule in the region is named and left out |
| `--model MODEL` | | the factor model of `--structure-factors` and `--host-factors` |
| `--host-factors K,K` | every molecule | only molecules whose most probable factor is one of these are counted |
| `--box xmin,ymin,xmax,ymax`, `--rois FILE` | | the region: a box in µm, or the ROIs of a file taken together. One of them is needed; a whole Sample is the installed command's |
| `--bands 0,D1,D2` | `0,20,40,60,80,100,150,200,300,500` | the distance bands in µm, starting at 0; the last is open |
| `--bin UM` | 20 | side of the square bins |
| `--null N`, `--seed` | 0, 0 | move the structures N times and repeat the tests; the seed of the moves |
| `--structure-sigma UM` | 8 | smoothing of the structure signal |
| `--structure-min-fraction F` | 0.2 | least share of the signal among the local molecules |
| `--structure-min-density PER_UM2` | 0.02 | least smoothed signal per µm² |
| `--structure-min-area UM2`, `--structure-min-count N` | 500, 20 | the smallest structure and the signal molecules it needs; smaller pieces are set aside |
| `--min-unit-count N` | 30 | host molecules a bin needs |
| `--host-min-fraction F` | 0.75 | least host share of a bin's molecules (with `--host-factors`) |
| `--min-units N` | 50 | fewer kept bins than this stop the run |
| `--value` | `per10k` | what the figure shows: `per10k` (per 10,000 host molecules) or `per_unit` (molecules per bin) |
| `--no-plot`, `--font-size`, `--dpi` | | no figure; font size in pt (6.5); PNG resolution (300) |
| `--allow-partial-labels` | | go on when most molecules came back without a label (say so) |
| `--out-dir DIR`, `--work DIR`, `--name NAME`, `--punkst PATH` | `results/distance`, `work`, `distance` | folders, first part of the file names, the punkst program |

The seven values from `--structure-sigma` to `--host-min-fraction` were tuned on pancreas islets. They are defaults,
not truths: the settings file writes each value used with its option, and the map shows whether they fit.

| File | What |
|---|---|
| `<name>.distance.map.png`, `.map.caption.md` | the structures (orange), smaller pieces (dark red), tissue (grey), the kept bins (dots) and the lines at 50, 100 and 200 µm; y up |
| `<name>.distance.bands.tsv` | per gene and band: `gene band d_start d_end count exposure units per10k per_unit`. `exposure` = the host molecules of the band's bins; `units` = its bins |
| `<name>.distance.stats.tsv` | per gene: `total phi frac_beta frac_se frac_z frac_p dens_beta dens_se dens_z dens_p n_units`, and with `--null` `frac_null_sd frac_p_perm dens_null_sd dens_p_perm n_perm`. `frac`: the share (exposure = host molecules); `dens`: the count per bin. `beta` = log change per doubling of the distance + 20 µm |
| `<name>.distance.structures.tsv` | per structure: `structure x_um y_um area_um2 diameter_um signal_count` and the count of each structure gene or factor |
| `<name>.distance.units.tsv` | per bin: centre, molecules, host molecules, the distances, `keep` |
| `<name>.distance.png`, `.pdf`, `.caption.md` | the plain figure, one panel per gene (no caption text in it), and its caption |
| `<name>.distance.settings.txt` | every value used |

For the same region, structures, host and values the installed command writes the same rows and numbers in its band
table and the same `frac` and `dens` columns in its stats table.

This script does not say which factors lie near which, or how far apart two factors are: that is
`shell_surface.py` (skill `characterize-programs`), which has punkst measure it. punkst's shell and surface tables
hold sums per pair of factors and no distance per molecule, so they cannot place a gene's molecules; that is why
the distance to the structures is computed here.

## 6 · Labels across an edge

```bash
python3 "$LITE/cartoagent_lite/edge_profile.py" --dataset s3://<bucket>/<path>/catalog.yaml --models <model> \
    --structure-file <outlines>.geojson --rois <regions>.geojson --bins=-<IN>:<OUT>:<STEP> \
    --zones "in=-<A>:0,rim=<B>:<C>" --compare in/rim --exclude-labels <model>:<K>,<K> \
    --out-dir results/edge --work work --name <name>
```

Every molecule gets its distance to the nearest edge of a structure in µm, below 0 inside and above 0 outside. The
labels are summed per distance bin and per named zone. The script counts molecules only. Look at
`<name>.edge.map*.png` before any number.

The structures, one of:

- `--structure-file FILE`: the polygons of a GeoJSON file as they are (holes count as outside, overlapping ones are
  joined). Include the outlines just outside your regions: the nearest one may lie there. An outline with a property
  `sample` is used for that Sample only;
- `--structure-labels LAYER:K,K` (also written `--structure-factors`): the places where the smoothed share of these
  labels is high;
- `--structure-genes G,G`: the same for genes.

| Option | Default | Meaning |
|---|---|---|
| `--models LAYER,LAYER` | | the layers to profile: factor models, and `<cell model>-cell` |
| `--box xmin,ymin,xmax,ymax`, `--rois FILE ..` | | one region as a box in µm, or every ROI of the files as a region of its own |
| `--bins=LO:HI:STEP`, `--bins=E0,E1,..` | | distance bins in µm; `inf` is allowed at the two ends of a list; molecules outside them are not used |
| `--zones "NAME=A:B,NAME=A:B"` | | named distance ranges in µm, A included, B not; they may overlap |
| `--compare A/B` | | log2 of the share in zone A over the share in zone B, for every label with at least one molecule in both zones (the others: empty, with the reason in `note`); repeatable |
| `--exclude-labels LAYER:K,K` | | also give relative shares, of the labels left after these are left out; the word `structure` means the labels of `--structure-labels`; one list per layer |
| `--within LAYER:K,K` | | also give relative shares, of these labels only |
| `--mask LAYER:K,K` | | count only the molecules whose most probable label in LAYER is one of K; repeatable |
| `--hard` | soft | count each molecule for its most probable label only |
| `--min-count N` | none | leave a ratio empty when the two zones together hold fewer molecules of the label |
| `--blocks UM`, `--draws N`, `--seed N` | none, 2000, 0 | a 95 % interval for each ratio, from drawing squares of the region again; it describes this one section. No interval when more than 2.5 % of the draws hold less than one molecule of the label in a zone |
| `--grid UM` | from the bins | the squares on which distances are measured: a quarter of the narrowest bin or zone, an eighth for `--structure-file`. Run again with half of it to see whether a ratio near the edge depends on it |
| `--structure-sigma UM`, `--structure-min-fraction F` | none | structures made by labels or genes: the width of the smoothing, and the least smoothed share |
| `--tissue-min-density PER_UM2` | none | the least smoothed density of ALL molecules: thinner tissue has no edge. Not the `--structure-min-density` of `distance_profile.py`, which is the density of the structure signal alone |
| `--structure-min-area UM2` | none | smaller pieces, and smaller holes, are dropped |
| `--keep [LAYER:]K,K`, `--top N` | 8 heaviest | the labels drawn, one small panel each, one line per region |
| `--median` | off | also draw the median of the regions |
| `--value` | `frac` | `frac` (absolute share), `frac-rel` (relative share), `log2` and `log2-rel` (the same against all distances together), `of-label` (where the label's own molecules lie), `per-mm2`, `mass`, `per1k` |
| `--plot-min-count N` | 100 | the figure leaves a gap at bins with fewer molecules |
| `--no-plot`, `--font-size`, `--dpi` | | no figure (the map is still drawn); font size in pt (6.5); PNG resolution (300) |
| `--allow-partial-labels`, `--out-dir DIR`, `--work DIR`, `--name NAME`, `--punkst PATH`, `--catalog-dir DIR` | , `results/edge`, `work`, `labels` | as for the other scripts |

The four values of a structure made by labels or genes have no default: set them for the tissue and look at the map.
The molecules inside a hole of a region are left out; the printed line and the caption say so.

**Correct the edge by hand.** Structures made by labels or genes are also written to
`<name>.edge.structure.geojson`, one feature per region (title `structure of <Sample>/<region>`). Change it in a
GeoJSON editor and give it back with `--structure-file`, the same `--rois` or `--box`, and the `--grid` that was
printed. Unchanged, it gives the same distances. The outlines end at the tissue and a little beyond the largest
distance around the region; neither end is an edge, because the property `tissue` holds the tissue that was found.
CartoScope keeps the title and drops the other properties: the file still finds its region, but then the rim of the
tissue counts as an edge, and a note says so. An outline you add without these properties is used for every region.

| File | What |
|---|---|
| `<name>.edge.map.png` (`.map.<region>.png`) | the molecules, the structures and the zone limits |
| `<name>.edge.tsv` | per region, layer, bin and label: `mass`, `fraction` (the absolute share), `per_mm2`, `of_label`; with relative shares also `fraction_rel` |
| `<name>.edge.zones.tsv` | the same per zone, with `area_mm2` |
| `<name>.edge.compare.tsv` | per label and pair of zones: `log2_ratio`; with relative shares also `log2_ratio_rel` and `log2_ratio_kept` |
| `<name>.edge.labels.tsv` | per label: the quantiles of the distances of its own molecules, and its share inside |
| `<name>.edge.regions.tsv` | per region: the structures, their area, and the molecules read (`units_read`), left after `--mask` (`units_kept`), within the bins (`units_used`) and inside |
| `<name>.edge.structure.geojson` | the structures that labels or genes made, as outlines in µm |
| `<name>.edge.png`, `.pdf`, `.caption.md`, `.lines.tsv` | the figure, its caption and the values drawn |
| `<name>.edge.settings.txt` | every value used |

`log2_ratio_rel` = `log2_ratio` - `log2_ratio_kept`: the relative change is the absolute one minus the change of the
kept labels as a whole. Where a compartment ends, look at both before you call a label enriched, and say which one you
quote.

## Not done by the scripts yet

- Labels across an edge counted in hexagons or in segmented cells.
- The heatmap of one label by position and distance (the table `<name>.profile2d.tsv` is written), label groups and
  colour tables in the profile figure.
- Zone files cut to the ROIs given, and candidate axes for several tissue sections in one run (give one section's
  ROI instead).
- A curved band around a centre (relative depth, position along the arc).
- The distance to many small structures on a whole Sample, with segmented cells as units, covariate structures, the
  adjusted and subset trends, shape fits and the contrast per structure; and the meta-analysis across Samples and
  donors. They read gigabytes or several Samples and stay with the installed command.
- Keeping the axis and the choices in a Runbook with a Record of each run.

These need the installed command. Do not compute them with code of your own.
