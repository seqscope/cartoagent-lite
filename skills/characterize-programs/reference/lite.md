# Characterize programs: the cartoagent-lite scripts

No install is needed: the scripts run with `python3`. They need the Python packages numpy and pandas, and
matplotlib for the figures (when one is missing they stop and say so; install them with `python3 -m pip install
numpy pandas matplotlib`). `programs.py` and `hosts.py` read only small tables and the hexagon file the Dataset
publishes. `coloc.py`, the maps, the composition and the crosstab read the molecules inside regions with the
program punkst. `shell_surface.py` has punkst itself measure what lies around a factor, and `gene_neighbours.py` has punkst count which genes lie near a gene. The scripts write plain files into one results folder and keep no record of how a result was made.

What the scripts do not do yet is listed under *Not done by the scripts yet*.

## Where the scripts are

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/programs.py`:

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
test -f "$LITE/cartoagent_lite/programs.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
```

Every script lists its options with `--help`. `--catalog-dir DIR` reads the Dataset's files from a local copy of
its folder instead of the network.

## punkst

The scripts that read molecules look for punkst in this order: `--punkst PATH`; the variable `CARTOAGENT_PUNKST`;
an earlier download in the working folder (`<work>/punkst/bin/punkst`); `punkst` on `PATH`; when there is none, they
download the punkst release build for this machine into `<work>/punkst/` and use it only when it matches the
release's checksums. When no working punkst can be had (the release has no build for this machine, the download
fails, or the punkst found is older than v0.1.5), the scripts that only count the molecules of regions (`coloc.py`,
`composition.py`, `crosstab.py`) read them with Python instead: slower, the same numbers, and one line of the log
says so and why. `maps.py` and `dotplot.py --rois` need punkst itself and stop with one sentence. The skill
`spatial-maps` (its `reference/lite.md`, section *punkst*) has the details.

## 1 · Every label, and the marker genes of some

```bash
python3 "$LITE/cartoagent_lite/programs.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --out-dir results/programs
python3 "$LITE/cartoagent_lite/programs.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --labels <K>,<K> --top 15 --out-dir results/programs
```

It reads the model's published marker table, its gene-by-label count table and its names, and prints one line per
label: number, name, share, first genes.

| Option | Default | Meaning |
|---|---|---|
| `--dataset` | | the Catalog address of one Sample, or a CartoStore id |
| `--model` | | the model (a factor model, or a cell model that publishes a marker table) |
| `--labels K,K` | all | the labels of the marker table and of the printed lines |
| `--top N` | 15 | marker genes per label |
| `--rank-by` | `log10p` | `log10p`: by p-value; `fc`: by fold change, which helps rare labels |
| `--min-fc`, `--max-pval` | 1.5, 0.001 | a marker row needs at least this fold change and at most this p-value (the installed command's defaults) |
| `--out-dir DIR` | `results/programs` | the results folder |
| `--name NAME` | the model | first part of the file names |

| File | What |
|---|---|
| `<name>.labels.tsv` | one row per label: `K name share n_markers top_genes`. `share` = the label's share of all counts of the count table; `n_markers` = its marker rows that pass the cutoffs; `top_genes` = its first `--top` genes, each with its fold change |
| `<name>.markers.tsv` | one row per label and marker gene: `layer K name rank gene fold_change log10p chi2 count gene_total frac_in_K share_of_gene`. `count` and `frac_in_K` are empty (the published table has no counts per label). `share_of_gene` = the label's share of the gene's counts in the count table |
| `<name>.programs.settings.txt` | the values used, the tables read, and whether the names are drafts |

The first eleven columns of the marker table are those the installed command writes for a published table, with
the same rows and numbers.

Is a gene on the panel (skill `find-datasets`):

```bash
python3 "$LITE/cartoagent_lite/datasets.py" show s3://<bucket>/<path>/catalog.yaml --genes <GENE>,<GENE>
```

One label against all others as a dot plot (skill `marker-dotplot`, whose `reference/lite.md` has the options).
Give the label's genes yourself, from `<name>.markers.tsv`: without `--genes` the plot picks genes for every label
of the model.

```bash
python3 "$LITE/cartoagent_lite/dotplot.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --rows <K>,others --genes '<GENE>,<GENE>,<GENE>' --out-dir results/marker-dotplot
python3 "$LITE/cartoagent_lite/dotplot.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --rows <K>,others --genes '<GENE>,<GENE>,<GENE>' --rois <regions>.geojson \
    --out-dir results/marker-dotplot --work work
```

The second runs punkst's marker test on the molecules inside the regions.

## 2 · Where, and in which cells

A map of the label alone in a box or a region (skill `spatial-maps`):

```bash
python3 "$LITE/cartoagent_lite/maps.py" factors --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --roi <regions>.geojson --factors <K> --others '#404040' --name <name> --out-dir results/maps --work work
```

Its share of regions (skill `compare-conditions`) and the cell clusters that carry it (skill
`compare-annotations`):

```bash
python3 "$LITE/cartoagent_lite/composition.py" --dataset s3://<bucket>/<path>/catalog.yaml --models <model> \
    --rois <regions>.geojson --box "control=<x0>,<y0>,<x1>,<y1>" --out-dir results/composition --work work
python3 "$LITE/cartoagent_lite/crosstab.py" --dataset s3://<bucket>/<path>/catalog.yaml \
    --a <cell model>-cell --b <model> --value frac_of_b --rois <regions>.geojson \
    --out-dir results/crosstab --work work
```

With two pixel models as `--a` and `--b`, the crosstab shows how one model splits the label of the other. The
label's share of the whole Sample is the column `share` of `<name>.labels.tsv` above.

## 3 · Hosts, and the labels that carry a gene

```bash
python3 "$LITE/cartoagent_lite/hosts.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --labels <K>,<K> --group <name>=<K>,<K> --genes <GENE>,<GENE> --out-dir results/hosts
```

No punkst. `--labels` reads the model's hexagon file (the whole Sample: a few seconds to a minute); `--genes` reads
the published count table. Give one of them or both.

| Option | Default | Meaning |
|---|---|---|
| `--labels K,K` | | the factors whose hosts to report |
| `--genes G1,G2` | | the genes whose host factors to report; a gene that is not in the table is named and left out |
| `--group NAME=K,K` | | a compartment: the hexagons whose lead factor is one of these (repeatable; the first group that lists a lead wins; every other hexagon is `other`) |
| `--high` | 0.3 | a hexagon counts in `n_hex_high` from this probability (the value of earlier reports; the installed command's default) |
| `--box xmin,ymin,xmax,ymax` | the whole Sample | only the hexagons whose centre is in this box (µm) |
| `--top N` | 5 | hosts printed per factor or gene; the tables hold all |
| `--out-dir DIR`, `--name NAME` | `results/hosts`, the model | the results folder and the first part of the file names |

| File | What |
|---|---|
| `<name>.hosts.tsv` | per factor and lead: `factor name roi n_hex share lead lead_name fraction hex_fraction enrichment lead_hexes rank` |
| `<name>.hosts.groups.tsv` | with `--group`, per factor and compartment: `compartment leads n_hex mean_posterior enrichment_vs_other n_hex_high signal_share` |
| `<name>.gene_hosts.tsv` | per gene and factor with counts: `gene per10k gene_count factor name count fraction rank` |
| `<name>.hosts.settings.txt` | the files read and the values used |

The numbers are those of the installed command for the same model. The count table of `--genes` is the published
pixel count table when the Dataset has one (overlapping pixels count a molecule more than once there: read the
shares, not the counts), else the model's own table; the settings file says which.

## 4 · Neighbours

```bash
python3 "$LITE/cartoagent_lite/coloc.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --rois <regions>.geojson --focus <K> --out-dir results/coloc --work work
```

It reads the molecules of each region with punkst once, then counts twice, with soft and with hard labels. Every
ROI of every file given to `--rois` is one region; `--box NAME=x0,y0,x1,y1` adds a box. A region wants to be several
windows wide: with the default window of 250 µm, at least about 750 µm across for a reliable interval. A layer of
cell clusters (`<cell model>-cell`) works like a pixel model, with one label per molecule.

| Option | Default | Meaning |
|---|---|---|
| `--model LAYER` | | a model decoded per pixel, or `<cell model>-cell` |
| `--rois FILE ..`, `--box NAME=x0,y0,x1,y1` | | the regions |
| `--labels` | `all` | the labels kept apart. Keep `all`: a shorter list merges the others into one label `other`, which changes the null |
| `--focus K` | | also write the calls for this label |
| `--radii R,R` | `7,15,30` | disk radii in µm; the rings between them are counted too |
| `--radius UM` | 15 | the disk of the figure and of the calls |
| `--ring A-B` | the ring that starts at `--radius` | the ring of the ring calls |
| `--band BAND` | the disk of `--radius` | the band of the figure, for example `ring:15-30` |
| `--self` | | add one row per label next to itself to the pairs tables (the contacts tables always hold them) |
| `--window-um`, `--pixel-um` | 250, 2 | window and pixel side in µm |
| `--boot`, `--seed` | 1000, 1 | resamples of the windows for the interval, and their seed |
| `--min-o`, `--min-e`, `--min-windows` | 20, 10, 3 | a row is `supported` with at least this many pairs seen, pairs expected and windows |
| `--min-points`, `--min-window-tokens`, `--min-window-area`, `--min-ci-windows` | 10, 20, 0.1, 8 | a window counts for a pair when both labels have this many pixels in it; a window is used with this many tokens and this share of its area inside the region; an interval is called reliable from this many windows |
| `--report-min-share` | 0 | leave labels below this share of a region out of the tables (they stay in the null) |
| `--call-min-windows`, `--min-log2-fold`, `--call-min-share`, `--replication-share`, `--min-testable` | 8, 0.5, 0.002, 2/3, 3 | the call rules: windows and share of the region a pair needs to be testable, the fold a clear call needs, and the share and number of testable regions for "replicated" |
| `--min-share` | 0.01 | a label below this share of the regions is not drawn (the tables keep it) |
| `--label-mode` | `K:name` | labels of the figure: `K:name`, `name` or `K` |
| `--no-plot`, `--font-size`, `--dpi` | | no figure; font size in pt (6.5); PNG resolution (300) |
| `--allow-partial-labels` | | as for `crosstab.py` (skill `compare-annotations`) |
| `--out-dir DIR`, `--work DIR`, `--name NAME`, `--punkst PATH` | `results/coloc`, `work`, the layer | folders, first part of the file names, the punkst program |

The gates and the call rules are the installed command's defaults, chosen in the earlier analyses they come from.

| File | What |
|---|---|
| `<name>.soft.pairs.tsv`, `<name>.hard.pairs.tsv` | one row per region, pair of labels and disk or ring: `roi a b name_a name_b radius band r_in r_out obs exp fold log2fold ci_lo ci_hi n_windows windows_used supported ci_reliable share_a share_b mode expect layer` |
| `<name>.soft.contacts.tsv`, `<name>.hard.contacts.tsv` | the directed table, a label with itself included: also `row_total`, `row_share` (the share of label a's neighbours that are label b) and `null` |
| `<name>.neighbours.png`, `.pdf` | the plain figure of the soft table for one band, all regions together, with no caption text in it |
| `<name>.neighbours.caption.md` | the caption: the band, the nulls, the labels not drawn, the cells that rest on few pairs, whether the names are drafts |
| `<name>.calls.tsv`, `<name>.replication.tsv` | with `--focus`: per partner and region the fold, the interval, the hard-label fold, the ring, `status` and `call`; per partner the regions with a clear call out of the testable ones, disk and ring |
| `<name>.coloc.settings.txt` | every value used, the regions with their windows, the regions left out |

`radius` is `15` for a disk and `ring:15-30` for a ring. `fold` = `obs` / `exp`. For the same regions, layer and
options the installed command writes the same rows and numbers; its tables also carry the columns `sample` and
`dataset`.

A region with no molecule, with fewer than four labels or with no usable window is left out with a note. The shell
figure is the same command with `--band ring:15-30` and another `--name`.

## 5 · Around a factor, and between two factors

```bash
python3 "$LITE/cartoagent_lite/shell_surface.py" --dataset s3://<bucket>/<path>/catalog.yaml --model <model> \
    --focal <K>,<K> --pair <A>,<B> --radii 10,20,50 --max-distance 100 \
    --out-dir results/shell_surface --work work
```

It runs `punkst tile-op --shell-surface` on the Dataset's molecule file over https and counts nothing itself: it
turns µm into punkst's pixels, reads punkst's two tables, adds factor names and shares, and draws. The whole Sample
is read unless `--box` or `--roi` is given; a Sample of a few million molecules takes well under a minute. punkst is
needed (v0.1.5 or newer); there is no Python stand-in for this measurement, and the script stops with one sentence
when no punkst can be had.

| Option | Default | Meaning |
|---|---|---|
| `--model MODEL` | | a factor model decoded per pixel |
| `--focal K,K` | | focal factors: one shell figure each. The table holds every factor either way |
| `--pair A,B` | | two factors: the figure of the distance between their outlines (repeatable) |
| `--radii UM,UM` | `10,20,50` | the shell radii in µm |
| `--max-distance UM` | 100 | the longest distance of the outline histogram, µm |
| `--pixel UM` | 5 | the raster pixel punkst measures on. Radii and distances are rounded to whole pixels; a note and the settings file say which lengths were used. A finer pixel leaves more pixels without a molecule |
| `--min-patch PIXELS` | 1 | the smallest patch of a factor whose outline counts (punkst's default: every patch) |
| `--box xmin,ymin,xmax,ymax`, `--roi FILE` | the whole Sample | only the molecules in a box (µm), or inside the ROIs of a file |
| `--top N` | 12 | other factors drawn per focal factor; the table holds all |
| `--label-mode` | `K:name` | labels of the figures: `K:name`, `name` or `K` |
| `--no-plot`, `--font-size`, `--dpi` | | no figure; font size in pt (6.5); PNG resolution (300) |
| `--threads N` | 4 | threads punkst uses |
| `--out-dir DIR`, `--work DIR`, `--name NAME`, `--punkst PATH` | `results/shell_surface`, `work`, the model | folders, first part of the file names, the punkst program |

| File | What |
|---|---|
| `<name>.shell.tsv` | per focal factor, other factor and radius: `focal focal_name other other_name radius_um radius_px n_within n_other_total share_in_shell share_overall enrichment fraction_of_other`. `n_within` = pixels of the other factor within the radius of an outline of the focal factor; `share_in_shell` = its share of those pixels over all other factors; `share_overall` = its share of all pixels with another factor; `enrichment` = their ratio; `fraction_of_other` = `n_within` / `n_other_total` |
| `<name>.surface.tsv` | per pair, direction and distance: `from from_name to to_name distance_um distance_px count share cumulative`. `count` = outline pixels of `from` whose nearest outline pixel of `to` is at that distance; `share` and `cumulative` are of the pixels counted for that pair and direction |
| `<name>.shell.F<K>.png`, `.pdf`, `.caption.md` | per `--focal` factor: the plain figure (no caption text in it) and its caption |
| `<name>.surface.<A>_<B>.png`, `.pdf`, `.caption.md` | per `--pair`: the two histograms and the caption |
| `<name>.shell_surface.settings.txt` | every value used, the lengths in µm and in pixels, the punkst command |

A row whose other factor is `(no molecule)` counts the pixels without a molecule: it keeps its counts and has no
share, and such pixels are left out of every share. punkst's own tables stay in the working folder.

## 6 · Genes near a gene

```bash
python3 "$LITE/cartoagent_lite/gene_neighbours.py" --dataset s3://<bucket>/<path>/catalog.yaml \
    --genes <GENE>,<GENE> --rois <regions>.geojson --radii 5 10 20 \
    --out-dir results/gene_neighbours --work work
```

It runs `punkst cooccurrence --radii` on the Dataset's molecule file over https, only the tiles the region needs,
and downloads no molecule table. punkst v0.1.6 or newer is needed; there is no Python stand-in, and the script
stops with one sentence when the punkst found is older or none can be had. A region of a few hundred micrometres
takes a few seconds. The region is the union of every ROI of the ROI files, or one `--box`.

| Option | Default | Meaning |
|---|---|---|
| `--genes GENE[,GENE]` | | the focal genes, at most 6: one figure each |
| `--rois FILE ..` or `--box xmin,ymin,xmax,ymax` | | the region: all ROIs of the files together, or one box in µm |
| `--radii R R ..` | `5 10 20` | the radii in µm, increasing. A radius holds every pair up to it, the radius itself included |
| `--window-size UM` | 500 | the width of punkst's square windows. Only pairs inside one window are counted; the grid starts at the lower left corner of the region's box. It must be at least 5 times the largest radius |
| `--min-pairs N` | 20 | a partner with fewer observed pairs is not ranked or drawn |
| `--min-molecules N` | 50 | a partner, or a focal gene, with fewer molecules in the region is not ranked or drawn |
| `--top N` | 15 | partners drawn per radius |
| `--threads N` | 4 | threads punkst uses |
| `--no-plot`, `--font-size`, `--dpi` | | no figure; font size in pt (6.5); PNG resolution (300) |
| `--out-dir DIR`, `--work DIR`, `--name NAME`, `--punkst PATH` | `results/gene_neighbours`, `work`, `region` | folders, first part of the file names, the punkst program |

| File | What |
|---|---|
| `<name>.gene_neighbours.tsv` | per focal gene, partner gene and radius: `focal partner radius_um observed expected fold log2_fold per_focal_molecule focal_molecules partner_molecules focal_pairs region_molecules ranked note` |
| `<name>.<GENE>.gene_neighbours.png`, `.pdf`, `.caption.md` | per focal gene with at least `--min-molecules`: one panel per radius with the ranked partners of highest fold, the observed and expected pairs beside each bar (no caption text in the figure), and the caption |
| `<name>.gene_neighbours.settings.txt` | every value used, the molecules of each focal gene, the windows, the punkst command |

- `observed` = the pairs from a molecule of the focal gene to a molecule of the partner within the radius. punkst
  pairs every molecule with itself too; the script takes one such pair per molecule of the focal gene out of the
  focal gene's own row.
- `focal_pairs` = the pairs from a molecule of the focal gene to any molecule within the radius.
  `expected` = `focal_pairs` × `partner_molecules` / (`region_molecules` − 1): the molecules found around the focal
  gene taken as a random draw from all molecules of the region. `fold` = `observed` / `expected`.
- `per_focal_molecule` = `observed` / `focal_molecules`: the mean number of partner molecules within the radius of
  a focal molecule.
- `ranked` is true when `observed` reaches `--min-pairs` and the partner has `--min-molecules`. The table holds
  every gene of the region.
- A focal gene with fewer than `--min-molecules` in the region is not ranked and has no figure: the script says so
  in one line, and the table has one row for it, with no partner, `ranked` false and `note` `too few molecules`.
  `note` is empty in every other row.
- Which molecules are inside the region is punkst's decision: corners and molecules on a 0.01 µm grid, a molecule
  on the outline is inside, a hole is left out.
- No test is run. For labels instead of genes use `coloc.py` (section 4) or `shell_surface.py` (section 5).

## Not done by the scripts yet

- The map, the composition or the crosstab of a whole Sample (the scripts read regions).
- A label against its most similar labels, and stand-in markers for a gene the panel lacks, from a
  whole-transcriptome reference.
- The grid figure of the calls, and the other forms of the neighbours figure (two bands side by side, the median
  over regions, marks for cells with few pairs, the heatmap).
- Hosts inside ROI outlines (a box works), and for every Sample of a Multi-sample dataset in one run.
- The vetting row of a factor, the projection onto a reference of cell types, the scope over Samples.
- Approving names and the Names table. The scripts never store a name: report the draft name with its evidence.

Say so in one sentence when the user asks for one of these, and do not replace it with code of your own.
