<!-- Provenance: authored for cartoagent-lite 2026-12-15 (the plotting guide of the results page). Transform: author. -->
# Figures: which command, starter plots, and a plot of your own

Every figure of a session is drawn in one style (`cartoagent_lite/figstyle.py`), made once, and reused on the
page. This page says which way to make a figure, the rules for a plot of your own, and how the page shows it.

## Which way

1. **A lite script that makes the figure.** Maps, dot plots, crosstabs, Sankey diagrams (`sankey.py`),
   composition bars, volcano plots of a DE table, profiles along an axis, model similarity heatmaps: use the
   script of the skill. Change how it looks with its options; never redraw its figure with code of your own.
2. **A starter plot** (`cartoagent_lite/plots.py`) for a common chart of a table that no script draws: bars
   with intervals, lines with bands, a forest plot, a heatmap, a volcano plot of your own table, box, violin
   or ridge plots, an UpSet plot, a scatter plot with labels that keep apart, a dot per replicate with the median.
   One command, the same style, PNG + PDF + a first caption file.
3. **Code of your own** only when neither does it. Follow the rules below.

## Rules for a plot of your own

- Call `figstyle.style(font_size=...)` before you draw, and save with `figstyle.save_figure(fig, prefix)`
  (PNG and PDF, white background). Save the script inside the results folder (`results/scripts/`) and end it
  with `session_log.run`, so that it takes `--step` and `--title` like the lite scripts.
- One plain, familiar form: bars, lines, points, a heatmap. No 3-D, no dual axes, no decoration.
- Colours by meaning, and the same meaning in every figure of the session: one colour per group, the same
  colour for the same group everywhere. Take them from `plots.CATEGORICAL` (`plots.colors_for(names)`), red
  `plots.UP` for higher and blue `plots.DOWN` for lower, grey `plots.NEUTRAL` for what is not called, and the
  maps `figstyle.DIV_CMAP` (around a centre) or `plots.SEQ_CMAP` (from low to high). Never colour alone: a
  legend or a label says what each colour is.
- Words in the figure are the words of the page: "Share of molecules (%)", "Distance from the plaque (µm)",
  "Control", never a column name, a code, a model id or a file name. Name a group, a factor or a cell type
  as the page does.
- Label lines and points directly where the names fit; a legend only when they do not.
- No title, or a title that states the claim ("Microglia gather near plaques"). The caption goes into
  `<prefix>.caption.md` beside the image, never into the picture.
- Many panels: prefer one panel per figure when one panel carries the claim. If a many-panel figure stays, say
  which panel matters (the notes can show only that slice, see below).
- Look at the PNG before you show it: cut labels, overlaps, unreadable text.

## Starter plots, one call each

Each kind reads a tab-separated table (a `.csv` name: comma-separated) and writes `<name>.<kind>.png`, `.pdf`
and `.caption.md` (a first caption: rewrite it). Add `--out-dir results --step NAME --title TEXT` like any
script. `--x-label`, `--y-label` and `--plot-title` take the words of the page; `--colors "control=#808080"`
fixes a colour by meaning; `--order` sets the order of groups. `--x-label ""` leaves an axis without a label
(a column name must never be shown). In `bars`, `--group` with one bar per label only sets the colour of each bar.

```bash
python3 "$LITE/cartoagent_lite/plots.py" bars shares.tsv --label cell_type --value pct --low lo --high hi --y-label "Share of molecules (%)"
python3 "$LITE/cartoagent_lite/plots.py" lines profile.tsv --x dist_um --y share --group program --low lo --high hi --x-label "Distance from the plaque (µm)"
python3 "$LITE/cartoagent_lite/plots.py" forest donors.tsv --label donor --estimate log2fc --low low --high high --x-label "log2 fold change"
python3 "$LITE/cartoagent_lite/plots.py" heatmap enrichment.tsv --row program --center 0 --annotate --value-label "log2 enrichment"
python3 "$LITE/cartoagent_lite/plots.py" volcano de.tsv --effect log2fc --p q --label gene --p-max 0.05 --up-label "higher in disease" --down-label "higher in control"
python3 "$LITE/cartoagent_lite/plots.py" box per_section.tsv --value share --group donor --y-label "Share (%)"
python3 "$LITE/cartoagent_lite/plots.py" violin per_cell.tsv --value count --group cell_type
python3 "$LITE/cartoagent_lite/plots.py" ridge per_cell.tsv --value count --group cell_type
python3 "$LITE/cartoagent_lite/plots.py" upset panels.tsv --member gene --sets Xenium,CosMx,MERSCOPE --y-label Genes
python3 "$LITE/cartoagent_lite/plots.py" scatter folds.tsv --x fold_a --y fold_b --label gene --diagonal --x-label "log2 fold, Xenium" --y-label "log2 fold, CosMx"
python3 "$LITE/cartoagent_lite/plots.py" points per_sample.tsv --label cell_type --value log2fc --show-n --vline 0 --x-label "log2 fold change"
```

`points` draws a dot per replicate and the median, a row per label. Further options:

- every kind: `--where COL=V,V` draws only these rows (repeatable; all must hold); where the axis holds numbers,
  `--xlim LO HI` and `--ylim LO HI` (the same ends for charts that stand side by side);
- `bars`, `forest`, `box`, `violin`, `ridge`, `points`: `--sort down` or `up` orders the labels by value (the median,
  where a label has several);
- `bars` and `lines`: `--spread COL`, half the width of the interval or band, in place of `--low` and `--high`;
  `lines` also takes texts on `--x`;
- `forest`: a row whose low or high is empty shows its estimate alone, and the caption says how many such rows there are;
- `volcano`: `--group COL` colours by a class of the table in place of `--p-max`;
- `scatter`: `--size COL` (`--size-scale`, `--size-max`, `--size-label`), and `--genes A,B` names only these points;
- `ridge`: `--weight COL`, `--bandwidth`, `--median`; `heatmap`: `--cmap`.

From Python, each kind is one call that takes arrays and returns a figure
(`plots.bars(labels, values, low=..., high=..., ylabel=...)`, `plots.scatter(x, y, labels, ...)`, ...), and
`plots.repel_labels(ax, x, y, texts, points=...)` places labels on a figure of your own. A Sankey diagram is
drawn by `sankey.py` from a crosstab table.

## How the page shows a figure, and what that means for size

- A finding's figure is shown at the full width of the page's text and figure column (about 900 pixels on a
  wide screen), on a white plate in both the light and the dark theme. A click opens it at full size.
- The page shrinks the whole image to that width. A wide figure therefore has small text: keep the font size
  in points at about the width in mm divided by 15 (the starter plots: 120 mm and 8 pt; 240 mm wants 16 pt).
  `--font-size`, `--width-mm` and `--height-mm` set them.
- Many panels in one image shrink with it. When one panel carries the claim, write `Crop: 0-0.5` under the
  finding in `notes.md`: the page shows that horizontal slice of the image, and a click opens the whole figure.
- Write a `Look:` line under the finding: what to look at and what the colours mean, in one sentence.
- Print sizing (widths of 85 or 180 mm, 6-7 pt, the size a journal asks for) only when the request is for a
  paper. Otherwise draw for reading on the page.
