# The same regions on every technology: the cartoagent-lite scripts

No install is needed: one script with three commands, run with `python3`. It needs the Python packages numpy,
pandas, matplotlib and Pillow (`python3 -m pip install numpy pandas matplotlib pillow`). How far marker genes
spread beyond a region is another script, with its own commands page in skill `boundary-spread`.

## Where the script is

Set `LITE` once to the cartoagent-lite folder, the one that holds `cartoagent_lite/platform_panels.py`:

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
test -f "$LITE/cartoagent_lite/platform_panels.py" || echo "Wrong folder: LITE must hold cartoagent_lite/ and AGENTS.md"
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
kept so that a second run reads nothing again). The box read for a field is widened to a grid of 100 µm, and an
earlier read that holds the box asked for is used: other dot sizes, or a field moved a little, read nothing again.
Reading the fields of many Datasets takes minutes; keep one `--work` folder for the session.

**Steps: two per figure.** One working step (the gene table, with the overview sheet drawn into the same step) and
one figure step. The first run of a step takes `--out-dir results --step NAME`: it gets a numbered folder
(`results/01-genes/`, `results/02-figure/`, ...), a line in `results/results.log.jsonl`, and a place on the
record page that `report.py` writes (skill `present-results`). Every further run of that step (the overview, a
crop, the figure drawn again) takes the step's numbered folder as `--out-dir` and no `--step`: it is then that
step again, with its number and title, and no step of its own. `<NN>` below is the number a step was given; the
run prints it. A file that no logged run wrote is not on the page.

**The defaults, and the option that states another value.** Each is an option of `genes` (for its advice) and of
`draw` (for its check). They apply only where the user did not say: a request that states another value is
followed by giving the option to both commands, and the figure is a result like any other.

| Option | Default | What it says |
|---|---|---|
| `--min-panels N` | 3 | a comparison of technologies has at least N panels, one per technology. With `--compare condition` or `day` the default is 2 |
| `--min-regions N` | 2 | a figure whose genes name regions has at least N regions |
| `--max-genes N` | 5 | a figure shows at most N genes. The script has 5 colours of its own; a sixth gene needs its `color` in the spec |
| `--genes-per-region N` | 1 | a region has at most N genes, each with a colour of its own. For a user who asks for two genes of one region (section 5) |
| `--compare technology` | technology | what differs between the panels. `condition`, `day` or `section`: two panels may be of one technology, and every panel says its condition, day or section (section 5) |
| `--survey-settings FILE` | the survey's own settings file, `$LITE/data/catalog_survey.yaml` | the settings file the user's catalog survey was run with: the technologies are named as that survey named them |

**Every run of `genes` and `draw` prints one line first:** "defaults applied, since no other value was stated:
..." with the option that states another, then "Stated: ..." for the values that an option or the spec gave. Tell
the user these before the work, and put them in the notes under "Rules applied". `settings.json` keeps the same
list under `rules`.

What is not a default and has no option: every gene measured on every panel, one field size, one dot size and
opacity per gene, a scale bar on every panel. Only `--draw-anyway` draws a picture that breaks one of these, as
working material (section 4).

## 1 · The gene table, by region (the working step)

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    s3://<bucket>/<path C>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>,<GENE4>; <region 3>=<GENE5>" \
    --out-dir results --work work --step genes
```

`--regions` takes the candidate genes grouped by the region each marks: `region=GENE,GENE`, the groups separated by
`;`, the preferred gene of a region first. A region is a short name of at most 40 characters, as it is written
into the legend; two names that differ only in capitals are one region, and `--regions` names each once. `--genes
G1,G2` adds genes to the table that belong to no region; without `--regions` the command only makes the table and
starts a spec of all genes (at most `--max-genes`).

**One Dataset per technology.** A Dataset given twice is counted once (a line says so). The technology of each
Dataset is named as skill `catalog-survey` names it (platform, chemistry and preparation), by the rules of the
survey's settings file; `--survey-settings FILE` takes the settings file of the user's own survey, so that the
panels are named as that survey named them (the file is copied beside the spec as `survey_settings.yaml`, and the
spec names it). Of two Datasets of one technology the first given is used, and a line names the other: give that
one first to use it instead. The advice counts technologies. With `--compare condition` or `--compare day` every
Dataset is kept, also two of one technology (section 5). The line that names the second Dataset of a technology
also says how to show the two side by side: `--compare section`.

**A Dataset whose name does not state its preparation** (fresh frozen, FFPE) may be of the same technology as a
Dataset of its platform that does. It stays: a line names it, its panel in the started spec gets `mark:
preparation not stated`, and it adds no technology to the count that `--min-panels` asks for, as the catalog
survey counts them. The advice then reads "one figure on 3 technologies (4 panels: ...)". Where the preparation
is known, write the panel's `technology:` in the spec. Where the user's survey counts such a Dataset
(`unstated_preparation_counts: true` under `technology` in its settings file), give that file with
`--survey-settings`.

Give every Dataset whose section holds the regions, part sections included. However many technologies there are,
they all go into one call.

It prints one row per Dataset with the molecules of each gene (or "not on it"; "0 (listed)" for a gene the Dataset
lists without any molecule; "no counts" where the Dataset gives no number), then, **per region, the genes measured
on every Dataset and, for each other gene, the Datasets that lack it**, and then one line that starts with
`advice:`. The advice follows this rule, with the numbers of the table above:

1. for each region the first listed gene that is measured on every Dataset (with `--genes-per-region N` the
   first N; a line after the advice names the further genes of a region that every Dataset measures, which were
   not taken). A gene that a Dataset lists without
   counts ("counts not available") passes, after a gene with counts on every Dataset, and the line names it: look
   at the overview before you rely on it. It is never taken for a gene the Dataset lacks;
2. while fewer than `--min-regions` regions have such a gene, the Datasets that lack the gene of one more region
   are left out, each by name, as long as `--min-panels` Datasets stay (the gene that costs the fewest Datasets).
   The reason of each names every chosen gene it lacks, and a Dataset that has all the chosen genes is not left
   out. When the user named the regions, give `--min-regions` their number: the advice then keeps all of them
   and leaves out the Datasets that lack a gene;
3. a region that still has no gene on every Dataset that stays is dropped; the line says when leaving named
   Datasets out would keep it, so that you can choose that way and say so;
4. with fewer than `--min-regions` regions, or fewer than `--min-panels` Datasets, the line reads "no figure" and
   gives the reason. Where the number is a default, the line says so and names the option and the number that
   give the figure of this set: use it only where the user asked for that figure. No spec is started then:
   report the set in one line.

It writes:

- `gene_table.tsv`: per Dataset and gene: `on_panel`, `name_in_dataset` (the Dataset's spelling), `molecules`,
  `rank` (1 = the Dataset's most abundant gene), with the Dataset's `platform`, `organism`, `disease`, `n_genes`
  and `n_molecules`, `state`: "measured", "not on the panel", "listed, no molecules" or "counts not
  available" (only "measured" counts for "on every Dataset"), and `region`;
- `SELECTION.md`, started: the Datasets considered, and empty tables for the Dataset chosen per technology, the
  genes with their regions and references, and the fields. You complete it;
- `panels.yaml`, started: the spec that `draw` reads, with the chosen gene of each region and its `region`, a panel
  for every Dataset that stays, and a comment line for every Dataset left out with the reason. The lines to fill
  in are marked TODO, and every centre is `[0, 0]`: `draw` does not draw the spec until these are filled in. A
  gene beyond the script's 5 colours (with `--max-genes` above 5) gets `color: TODO`. Each panel's label is the
  technology as skill `catalog-survey` names it (platform, chemistry and preparation, such as "CosMx-SMI 1k
  FFPE"), followed by the organism and the disease where these differ between the Datasets of the set. Two panels
  that would still share a label get their Dataset id after it.

A `SELECTION.md` or `panels.yaml` that is already there is left as it is. All three stay in the step's folder
(`results/<NN>-genes/`), so the record page lists them with the step; complete `SELECTION.md` there.

## 2 · Find the fields: the overview sheet, in the same step

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --spec results/<NN>-genes/panels.yaml \
    --out-dir results/<NN>-genes --work work
python3 "$LITE/cartoagent_lite/platform_panels.py" overview --dataset s3://<bucket>/<path A>/catalog.yaml \
    --genes <GENE1>,<GENE3> --box <x0>,<y0>,<x1>,<y1> --name <dataset>-crop --out-dir results/<NN>-genes \
    --work work
```

- **Into the gene table's folder, with no `--step`.** The run prints "step <NN> again": the sheet is a file of the
  gene table's step, and the set keeps one working step. Do not give an overview a `--step` of its own.
- **With `--spec`** (the started spec as it is, TODO values and all, with every gene it lists) the Datasets, the
  genes, the gene colours and the panel labels come from the spec: one sheet
  (`overview.png`, or `--name`) with every Dataset of the set under its technology. A panel whose `center` is
  filled in gets its field drawn as a box, so the same command, run again with another `--name`, checks the
  fields. A Dataset with none of the genes is left out and named in the note beside the picture.
- **Without a spec,** `--dataset` takes one Dataset or several (one sheet), and `--genes` 1 to 5 genes; with a
  spec the two overrule what the spec says.
- Without `--box` it draws the whole Sample from a thinned zoom level (4 levels above the deepest; `--zoom` sets
  another). Use it to find the place, never to count.
- With `--box` (one Dataset) it draws every molecule of the box.
- The axes are the Dataset's own µm, y growing downwards. Read the field's centre off them. For an expansion assay
  these are the expanded coordinates: give the centre as you read it.
- `--dot` sets the dot size of the picture. It is a working picture: it is not a result and has no scale bar. Its
  legend names the genes, without counts.

## 3 · The spec

Complete `panels.yaml`:

```yaml
tissue: <tissue>              # the title and the caption begin with it
field_um: [1500, 1000]        # width and height of every panel, in µm of tissue: large enough for all regions
um_per_px: 0.5                # default 0.5
scalebar_um: 200              # default: a round length of at most a quarter of the width
columns: 3                    # default: chosen from the number of panels (see below)
compare: technology           # default; condition, day or section: section 5
genes:                        # at most 5; the first is drawn on top
  - gene: <GENE1>
    region: <region 1>        # the region it marks, a short name: the legend reads "<region 1>: <GENE1>"
    color: "#ff00ff"          # default order: magenta, yellow, cyan, white, orange
    radius_um: 4              # default 3; one value for every panel
    opacity: 0.9              # default 0.85
    role: main                # main (default) or context
    marks: <a longer description of what it marks, for the caption>
    reference: <where that is known from>
  - gene: <GENE3>
    region: <region 2>
panels:
  - label: <technology, as the panel is titled>
    dataset: s3://<bucket>/<path A>/catalog.yaml
    technology: <technology>  # only where the survey's rules name it wrongly: one panel per technology
    mark: stage not stated    # a few words for the panel's label, at most 40 characters
    center: [<x>, <y>]        # the field's centre, in this Dataset's µm
    rotate: 0                 # degrees the picture is turned, counter-clockwise as seen (default 0)
    flip: false               # mirrored left to right after the turn (default false)
```

- `region` is what makes the figure a combined one: the legend entry of the gene reads "region: GENE", the
  legend takes as many rows as the width of the figure asks for (an entry wider than the figure is wrapped onto
  lines of its own), `coverage.tsv` has the region of each gene, and
  the title and the first sentence of the caption are built from the regions ("<tissue>: <region 1>, <region 2>
  on N technologies"). `marks` stays the longer description, printed in the caption only.
- **One gene and one colour per region.** Two genes that name one region stop `draw`. This is a default:
  `--genes-per-region 2` draws both, each in its own colour, and the legend reads "<region 1>: <GENE1>" and
  "<region 1>: <GENE2>".
- `condition`, `day` or `section` on a panel is a few words on what that panel is. With `compare:` set to the
  same word it is what the panels differ in (section 5). Without it the words are still written into the
  panel's label, the title and the caption name them where two panels differ, and one line of the run says that
  the figure was checked as a comparison of technologies.
- `mark` on a panel is a few words (at most 40 characters) that the reader must see with the panel: "stage not
  stated", "part section: hippocampus". It is written after the label in brackets ("<technology> (stage not
  stated)"), into the caption and into the `panel` column of `coverage.tsv`.
- `columns`: leave it out. The script then takes the fewest columns, from 2, at which the grid is no taller than
  1.3 times its width, which is about the shape of a page: 5 panels of 3:2 make 2 columns, 9 make 3, 15 make 3
  columns and 5 rows, 20 make 4 columns. The label above a panel and the scale bar are sized to the panel, a
  label wider than its panel is wrapped, and the legend takes as many rows as it needs. A spec that gives
  `columns` keeps them.
- `survey_settings: <file>` names the settings file of the user's catalog survey (a path beside the spec, or a
  full path); `--survey-settings` overrules it.
- `role: context` marks a gene that only outlines the tissue, in the caption. It is held to the same rule as every
  other gene: measured on every panel (section 4). The neighbouring regions are usually outline enough.
- **A spec in the earlier form** is still read: `structure: <one structure>` with genes that have no `region`.
  Its legend names the genes only and its title is "<structure> on N technologies". Its role `added` and a
  panel's `relies_on: <GENE>` (a marker added for a panel that lacks the main gene) are read too, but change
  nothing in a figure that is drawn by default: every gene must be measured on every panel, so no panel relies on
  a gene of its own. Only a picture drawn with `--draw-anyway` says which added gene a panel relies on.
- `expansion: <factor>` on a panel overrules the table of expansion assays, `$LITE/data/expansion.tsv` (looked up
  by Dataset id, then by platform; every other Dataset is 1). With a factor the panel covers factor times the
  field in the Dataset's own coordinates, which is the same tissue area, and its scale bar is in tissue µm. The
  caption says that the panel is expansion-corrected; nothing is written into the picture.
- `bin_um: <side>` on a panel gives the side of the platform's squares in the Dataset's coordinates, for a
  platform that reports counts per square (0: the molecules have places of their own). Without it the script
  looks: when the places read lie on a regular lattice of 0.4 µm or more, the panel is treated as squares. The
  molecules of a square are then drawn at random places inside it (the same places in every run), because a dot
  smaller than the square, drawn at every centre, leaves a regular mesh of dark lines.
- More genes than `--max-genes`, two genes with one colour, a region of more than 40 characters, or a panel
  without a centre stop the script with one sentence. So does a spec that still holds what the gene table left to
  be filled in: a value TODO, or a centre of `[0, 0]`; `--draw-anyway` does not overrule this.

## 4 · Draw (the figure step)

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
beside the figure as `figure.spec.yaml` (or `.json`), and the survey settings file of the draw with it, as
`figure.survey_settings.yaml`: `draw --spec <figure folder>/figure.spec.yaml` then draws the same figure again,
with the same names.

The figure is a step of its own (`--step figure`), with the role of a result: the record page lists it under
"Main figures", and the summary page shows it when a finding of the notes names it (`Figure:`). To draw it again (a region taken out, a field moved), or one panel of it (`--only`), give that
step's folder as `--out-dir` and no `--step`: the step keeps its number, and its title becomes what the figure
shows now (a region taken out leaves the title). A draw with no `--out-dir` and no `--step` writes beside the spec;
when the spec lies in the folder of another step (the gene table's), draw stops with one sentence instead of
filing the figure as part of that step.

**When it does not draw.** The command checks the spec against the Datasets first. It stops, writes nothing, and
says one sentence for each rule that fails, unless all of these hold:

- **every gene of the figure, whatever its role, is measured on every panel.** "Measured" means listed with
  molecules: a gene that is not on a panel, or listed with zero molecules, fails. The sentence names the gene, its
  region and the panels. No gene is ever swapped from one panel to the next, and none is missing on one;
- **one panel per technology,** unless the spec or `--compare` says that the panels differ in condition, day or
  section: two panels of one Dataset, or of one technology, stop it, and the sentence names the key to write. The
  technology is named as skill `catalog-survey` names it; a panel's `technology:` overrules it. Where the spec
  says `compare:`, the option `--compare` does not overrule it, and one line says so;
- **the spec has at least `--min-panels` panels** (default 3), each of another technology. This is a default: for
  a figure the user asked for with fewer, give the option. A panel whose Dataset does not state its preparation,
  beside a panel of the same platform whose preparation is stated, is drawn and is not counted: the title reads
  "... on N technologies (M panels)", the caption says "M Datasets of N technologies" and names the panel, and
  `settings.json` has the rule under `rules`;
- **a spec whose genes name regions names at least `--min-regions` of them** (default 2), each with one gene
  (`--genes-per-region` states another number). Names that differ only in capitals are one region. A spec
  without regions is not asked for this. These are defaults too;
- every panel has at least two of the genes (for a spec of one gene: that gene);
- once the fields are read: **every field holds molecules of the genes, and every gene has molecules in the fields
  of at least `--min-panels` panels.** A field without any is not on the regions; move it. A gene with no molecule
  in one field, while enough others have it, is drawn, and that panel's note says so.

Most stops come before any field is read; a gene whose counts are not available, and the molecules in the fields,
are judged after the fields were read (molecules there count as measured), and the stop then still writes no
panel. A figure that an earlier run
drew into the same folder is removed with its panels at the stop (one line says so), so that no figure stays
behind that looks like a comparison of the changed spec. A sentence that names an option (`--min-panels`,
`--min-regions`, `--genes-per-region`) is about a default: the message says so, and where the user asked for this figure you give the
option with their number and draw again. Otherwise mend the spec by the rule of the gene table (another gene that
every panel has, a technology left out by name, a region dropped), or report the set in one line as having no
figure.

`--draw-anyway` draws the figure all the same (not a spec with TODO values). Its caption then begins with "Not a
comparison of like with like",
followed by the sentences of the rules that failed; one line of the run says so, and the step is filed as working
material, not as a result, with the title "<what it shows>: N panels, not a comparison (drawn anyway)". It is
for a picture that breaks a rule of a sound comparison (a gene that one panel lacks), when the user still wants to
see it. Do not use it to change a default: the options above do that, and their figure is a result.

**Several specs** after `--spec` are drawn one after the other, so no script of your own is needed for many sets.
With `--step NAME` each spec becomes a step of its own, named `NAME-<the spec's folder>`; without it each spec
writes beside itself, or into a folder of its own inside `--out-dir`. A spec that is not drawn does not stop the
others and gets no step: its error line starts with the spec's path, and the command ends with exit 2 and a last
line that names every spec not drawn. Report each such set in one line of the notes as having no figure, with
the reason, so that the summary page says it (in the answer or under `## Limits`). The default title of a step is "<tissue>: <region>, <region> on N
technologies" (for a spec without regions: "<structure> on N technologies"), and the Datasets of the spec are
recorded with the step.

It writes beside the spec (or into `--out-dir`):

| File | What it holds |
|---|---|
| `out/<panel>.png` | one panel, with its scale bar on a dark box; `out/<panel>.json` says what was drawn (the field, the molecules of each gene inside it, the genes not on the panel) |
| `figure.png` | the grid, at the spec's `um_per_px` unless that would pass 100 million pixels (see below): the label above each panel, in grey a gene with no molecule in that field, or what a panel drawn with `--draw-anyway` lacks, and the legend below, one entry per gene ("region: GENE"), on as many rows as the width asks for |
| `figure_preview.png` | the same, 2000 pixels wide, for looking and sending |
| `coverage.tsv` | per panel and gene: `on_panel`, `name_in_dataset`, `molecules_in_dataset`, `molecules_in_field`, `role`, `relies_on` (yes for the added marker a panel relies on), `state` (as in the gene table; a gene without counts that has molecules in the field is "measured"), `field_share_dots` (the share of the field its dots cover, 0 to 1), `field_share_tissue` (the share of the field that is tissue), `panel_notes`, and `region` (the region the gene marks) |
| `figure.caption.md` | the caption. First what the reader needs: the regions and the number of technologies, the field, the scale bar, each region with its gene and colour and what the gene marks, and panel by panel what was noted. Then, under the heading "Settings", every value: colours as numbers, radii, each panel's Dataset address and field, the molecules in each field |
| `field_locations.png`, `field_locations.caption.md` | every Dataset's whole Sample (a thinned copy) with the field of its panel as a box. Look at it to check that each field lies where you meant. `--no-field-picture` leaves it out (it reads a thinned copy of every Sample). When a read for this picture fails, the figure is still complete and one line says so: run the same command again into the step's folder to add the picture |
| `settings.json` | every value used: `min_panels`, `min_regions`, `max_genes`, `genes_per_region`, `compare`, `survey_settings`, `technologies` (the number counted), the number of `columns`, under `rules` each rule of the run with where it came from ("default", or what stated it), the defaults and the thresholds below |
| `figure.spec.yaml` | a copy of the spec, only when the spec lies outside this folder; with it `figure.survey_settings.yaml`, the survey settings file of the draw, when there is one |

**A grid of many panels.** `figure.png` holds at most 100 million pixels (`--max-megapixels N`; 0 for no limit).
A larger picture is hard to open, and a page that `report.py` writes cannot show it. When the grid at the spec's `um_per_px`
would be larger (thirteen panels of 2 mm at 0.5 µm per pixel are about 300 million), `draw` makes the grid at a
coarser pixel size that fits. One printed line gives both sizes, and so do `settings.json` (under `figure`) and
the caption (under "Settings"). The single panels in `out/` keep the spec's `um_per_px`: use them when one panel
is needed at full detail. Nothing of the comparison changes: every panel is made smaller by the same factor,
with its scale bar. Tell the user when this happened, with both pixel sizes. A panel is never put in smaller than
16 × 16 pixels and the text keeps a size that can be read, so under a very small limit the grid stays above it;
the printed line then says so.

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

## 5 · A specific request

Each of these is drawn as a result, with options and spec keys alone. Write no script around this one. The gene
table, the overview and the spec are made as in sections 1 to 3.

**Two named technologies.** Give the two Datasets, and `--min-panels 2` to both commands:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --min-panels 2 \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml --min-panels 2 \
    --out-dir results --work work --step figure
```

**One region and one gene on every technology.** One group in `--regions`, and `--min-regions 1` to both
commands. The legend then has one entry, and the title names the one region:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --min-regions 1 \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    s3://<bucket>/<path C>/catalog.yaml s3://<bucket>/<path D>/catalog.yaml \
    --regions "<region 1>=<GENE1>" --out-dir results --work work --step genes
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml --min-regions 1 \
    --out-dir results --work work --step figure
```

**Diseased beside normal on one technology.** `--compare condition`: the gene table keeps both Datasets of the one
technology and starts a spec with `compare: condition` and, for every panel, `condition:` (the disease the
CartoStore index gives, to check; TODO where it gives none). The spec then says what differs, so `draw` needs no
option:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --compare condition \
    --datasets s3://<bucket>/<path normal>/catalog.yaml s3://<bucket>/<path diseased>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml \
    --out-dir results --work work --step figure
```

The label of each panel reads "<technology>, <condition>", the title "<tissue>: <regions>: 2 panels by condition
(normal, <disease>)", and the caption says that the panels differ in condition, that they are of one technology,
and that a difference can come from the condition, the sample or the place of the field. Every panel must say its
condition and two of them must differ. Two panels may be two fields of one Dataset (a slide with both samples),
not one field twice. Two is enough; `--min-panels` asks for more. The same key works across technologies: normal
and diseased on each of three technologies are six panels.

**Several days of an embryo.** `--compare day`: the spec starts with `compare: day` and `day: TODO` for every
panel; write each day ("E11.5"). The label reads "<technology>, <day>", and the title "... : 3 panels by day
(E11.5, E12.5, E13.5)":

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --compare day \
    --datasets s3://<bucket>/<path day 1>/catalog.yaml s3://<bucket>/<path day 2>/catalog.yaml \
    s3://<bucket>/<path day 3>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
```

A spec written by hand, or an older one, takes the same from the option: `draw --compare condition` or `draw
--compare day` for a spec without the key.

**Two sections of one technology.** `--compare section`: the gene table keeps both Datasets and starts a spec
with `compare: section` and `section: TODO` for every panel; write which section each is ("section 1", the donor,
the plane). The label reads "<technology>, <section>", the title "... : 2 panels by section (section 1, section
2)", and the caption says that the panels are of one technology. Two fields of one Dataset that holds two sections
are two panels with the same `dataset:`:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --compare section \
    --datasets s3://<bucket>/<path section 1>/catalog.yaml s3://<bucket>/<path section 2>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml \
    --out-dir results --work work --step figure
```

**Two genes of one region.** `--genes-per-region 2` to both commands: the gene table takes the first two genes
of each region that every Dataset measures, and `draw` accepts two genes with one `region`. Each has a colour of
its own:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" --genes-per-region 2 \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    s3://<bucket>/<path C>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
python3 "$LITE/cartoagent_lite/platform_panels.py" draw --spec results/<NN>-genes/panels.yaml \
    --genes-per-region 2 --out-dir results --work work --step figure
```

**Panels named as the user's survey named them.** Give the settings file the survey was run with:

```bash
python3 "$LITE/cartoagent_lite/platform_panels.py" genes --tissue "<tissue>" \
    --survey-settings results/<NN>-survey/survey_settings.yaml \
    --datasets s3://<bucket>/<path A>/catalog.yaml s3://<bucket>/<path B>/catalog.yaml \
    s3://<bucket>/<path C>/catalog.yaml \
    --regions "<region 1>=<GENE1>,<GENE2>; <region 2>=<GENE3>" --out-dir results --work work --step genes
```

**A part section, or a stage that is not stated.** Give the Dataset like any other, and write the panel's `mark:`
in the spec ("part section: hippocampus", "stage not stated"). A panel has one mark: join two in a few words
("stage and preparation not stated").

**Other requests** are settled in the spec: a second figure is a second spec and a figure step of its own; a
limit on the technologies is the list of Datasets you give; a label of your own wording is the panel's `label:`.

## Not here

No upload and no git commit. The script of this skill writes no page of its own: give each new step `--out-dir
results --step NAME` (a run into a step again: that step's folder and no `--step`), and at the end hand over the
pages and the ZIP that `report.py` writes (skill `present-results`). No score of how localized a gene is: which genes to offer for a region is
your choice from references and from the overviews; the gene table only says which of them every Dataset measures. Panels of several figures on one page, fields from an ROI file and
whole-organ fields are not drawn by the panel script. It does not check that the samples are normal or of one
stage: that is read from the survey's tables and said in the selection file. It proposes no field: you choose each centre from the
overviews. It does not line the Datasets up with each other, and it runs no test.
