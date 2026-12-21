# Provenance: adapted 2026-12-02 from an earlier private project, scripts/gene_panels.py (render_tiles, assemble, the
#   expansion rule) and scripts/gene_locate.py (catalog, plot) of the cross-platform gene benchmark (2026-10-05).
#   Transform: adapt: no browser (every panel is drawn from the gene tiles), the field is a centre with an
#   optional turn and flip in place of three landmarks, molecules are read with punkst or lite's Python reader,
#   the discs are composited with one convolution per gene, the caption is a file beside the figure, the spec is
#   YAML. See PROVENANCE.tsv.
"""platform_panels — the same regions in every platform at one magnification, with the same few genes.

    python3 cartoagent_lite/platform_panels.py genes --datasets <address> <address> <address> \
        --regions "<region 1>=G1,G2; <region 2>=G3,G4"
    python3 cartoagent_lite/platform_panels.py overview --spec results/01-genes/panels.yaml --out-dir results/01-genes
    python3 cartoagent_lite/platform_panels.py draw --spec results/01-genes/panels.yaml --out-dir results --step figure

genes     which candidate genes each Dataset has and how many molecules (gene_table.tsv). One Dataset per
          technology: a Dataset given twice counts once, and of two Datasets of one technology the first given is
          used and the other named. With --regions (the candidate genes grouped by the region each marks) it
          prints, per region, the genes measured on every Dataset and, for the others, the Datasets that lack
          them, then one line of advice: for each region a gene measured on every Dataset (a gene listed without
          counts passes, and is named, to be looked at on the overview); while fewer than --min-regions regions
          (default 2) have one, the Datasets that lack the gene of one more region are left out, each by name, as
          long as --min-panels technologies stay (default 3); a region that still has none is dropped, and the
          line says when leaving Datasets out would keep it; with fewer than --min-regions regions there is no
          figure. It also starts SELECTION.md (the Datasets, for the reasons of the choice) and panels.yaml (the
          spec `draw` reads, with the chosen genes and their regions), when they are not there yet.
overview  a working picture of a few genes over a whole Sample (a thinned zoom level) or over a box (every
          molecule), with axes in the Dataset's µm, to find the field that holds the regions. Several Datasets,
          or the Datasets of a spec, are drawn on one sheet, each under its own title.
draw      one panel per Dataset: the same field size in tissue µm, the same dot size per gene and a scale bar on
          every panel; the panels in <out-dir>/out/, the grid as figure.png (at most --max-megapixels million
          pixels, default 100: a larger grid is made at a coarser pixel size, the panels in out/ keep theirs)
          and figure_preview.png (2000 px wide), coverage.tsv (per panel and gene: its region, whether it is measured, how much of each
          field the dots and the tissue cover), figure.caption.md, settings.json, and field_locations.png (each
          Dataset's whole Sample with the field drawn as a box). It stops when the spec still holds a TODO or a
          centre of [0, 0] (the values the gene table leaves to be filled in). It does not draw, and says why with
          one sentence per rule, unless every gene of the figure, whatever its role, is measured (listed, with
          molecules) on every panel; the panels are one per technology (the catalog survey names it; a panel's
          `technology:` overrules) and at least --min-panels of them (default 3); a spec whose genes name regions
          names at least --min-regions of them (default 2), each with one gene (--genes-per-region states
          another number); every panel has two of the genes
          (one, for a spec of one gene); and, once the fields are read, every field holds molecules of the genes
          and every gene has molecules in the fields of at least --min-panels panels. A gene is never swapped from
          one panel to the next. The numbers are defaults for when the user did not say: a figure the user
          asked for (two technologies, one region, two genes of one region) is drawn with the option that states
          the number, as a result like any other. A panel whose Dataset does not state its preparation, beside a
          panel of the same platform whose preparation is stated, stays in the figure and adds no technology, as
          the catalog survey counts them: the title then reads "on N technologies (M panels)". --draw-anyway overrules the rules (not the TODO values), the caption then begins by
          saying so and the step is working material. A figure that is not drawn writes nothing, and takes away
          the figure an earlier run left in its folder. Several specs are drawn in one call. A spec that lies
          outside the figure's folder is copied beside the figure (figure.spec.yaml), with the survey settings
          file of the draw (figure.survey_settings.yaml), so that the copy can be drawn again as it is.

--compare condition | day | section (or `compare:` in the spec) is for a figure whose panels differ in something
other than the technology: diseased beside normal, several days of an embryo, or two sections of one technology,
on one technology or on several. Two panels may then be of one technology (and of one Dataset, with a field each),
every panel says its `condition:`, `day:` or `section:`, which is written into its label, and two panels are
enough unless --min-panels says otherwise. A panel's `condition:`, `day:` or `section:` is written into its label
also where the spec does not say `compare:`; one line then says that the figure is checked as a comparison of
technologies.
--survey-settings FILE (or `survey_settings:` in the spec) names the technologies as the user's catalog survey
named them. Every run prints one line: the defaults it applied because no other value was stated, each with the
option that states another, and the values that were stated.

The spec (panels.yaml):

    tissue: <tissue>              # the title and the caption begin with it
    field_um: [1500, 1000]        # width and height of every panel, in tissue µm
    um_per_px: 0.5                # default 0.5
    scalebar_um: 200              # default: a round length of at most a quarter of the width
    columns: 3                    # default: chosen from the number of panels, so that the grid is about the
                                  # shape of a page (15 panels of 3:2 make 3 columns and 5 rows)
    compare: technology           # default; condition, day or section: the panels differ in that, see above
    survey_settings: <file>       # the settings file of the user's survey, a path beside the spec or a full path
    genes:                        # at most 5 (--max-genes); the first is drawn on top
      - gene: <GENE>
        region: <region>          # the region it marks, a short name: the legend reads "region: GENE"
        color: "#ff00ff"          # default: magenta, yellow, cyan, white, orange, in this order
        radius_um: 4              # default 3; one value for every panel
        opacity: 0.9              # default 0.85
        role: main                # main (default) or context; the rules treat every role alike
        marks: <a longer description of what it marks, for the caption>
        reference: <where that is known from>
    panels:
      - label: <technology, as the panel is titled>
        dataset: s3://<bucket>/<path>/catalog.yaml
        technology: <name>        # only to overrule the technology the survey's rules give (one panel each)
        mark: stage not stated    # a few words written into the panel's label in brackets, and into the caption:
                                  # "stage not stated", "part section: hippocampus" (at most 40 characters)
        condition: normal         # with compare: condition, what this panel is; written into its label
        day: E12.5                # with compare: day
        section: section 1        # with compare: section (two sections of one technology)
        center: [<x>, <y>]        # the field's centre, in the Dataset's own µm (as `overview` and maps.py show them)
        rotate: 0                 # degrees the picture is turned, counter-clockwise as seen (default 0)
        flip: false               # mirrored left to right after the turn (default false)
        expansion: 3              # only to overrule data/expansion.tsv (expansion assays)
        bin_um: 2                 # only to overrule what the script finds: the side of the platform's squares,
                                  # in the Dataset's coordinates (0: the molecules have places of their own)

A spec without regions (structure: <one structure>, genes without region) is still read: its legend names the
genes only, and its title and caption are built from `structure`.

An expansion assay's coordinates are tissue µm times its factor (data/expansion.tsv): its panel covers factor x the
field in its own coordinates, which is the same tissue area, at the same pixels, and the scale bar is in tissue µm.
Needs numpy, pandas, matplotlib and Pillow; punkst reads the molecules, or Python where no punkst can run.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import io
import json
import math
import os
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script invocation: put the cartoagent-lite folder on sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = Path(__file__).resolve().parent.parent
EXPANSION_TABLE = ROOT / "data" / "expansion.tsv"
MAX_GENES = 5                    # every colour must be told apart at a glance (option --max-genes)
MIN_PANELS = 3                   # a comparison of technologies needs this many panels (option --min-panels)
MIN_REGIONS = 2                  # a figure whose genes name regions needs this many regions (option --min-regions)
REGION_MAX_CHARS = 40            # a region is a short name: it is written into the legend
COLOURS = ("#ff00ff", "#ffff00", "#00ffff", "#ffffff", "#ff8c00")     # magenta, yellow, cyan, white, orange
ROLES = ("main", "context", "added")
DEFAULTS = {"um_per_px": 0.5, "radius_um": 3.0, "opacity": 0.85}
PAGE_SHAPE = 1.3                 # without `columns` in the spec: the fewest columns, from 2, at which the grid is
#                                  no taller than this many times its width (about the shape of a page)
COMPARE = ("technology", "condition", "day", "section")   # what differs between the panels (spec key compare,
#                                  option --compare); section: two sections of one technology side by side
SAID = COMPARE[1:]               # what a panel may say of itself (condition:, day:, section:); written into its label
MIN_PANELS_BY = {"technology": MIN_PANELS, "condition": 2, "day": 2, "section": 2}   # the default of --min-panels
GENES_PER_REGION = 1             # a region has this many genes, each with a colour (option --genes-per-region)
SURVEY_COPY = "figure.survey_settings.yaml"   # the survey settings file, copied beside a copied spec
MARK_MAX_CHARS = 40              # a panel's mark is a few words: it is written into the panel's label
PREVIEW_WIDTH = 2000
MAX_MEGAPIXELS = 100.0           # figure.png stays under this many million pixels (option --max-megapixels; 0: no
#                                  limit): a larger picture is hard to open, and report.py cannot put it into the page
MAX_PANEL_PIXELS = 40_000_000
OVERVIEW_LEVELS_UP = 4           # a whole Sample is read this many zoom levels above the deepest one
GENE_TABLE = ("dataset", "platform", "organism", "disease", "n_genes", "n_molecules", "gene", "on_panel",
              "name_in_dataset", "molecules", "rank", "state", "region")
COVERAGE = ("panel", "dataset", "gene", "role", "on_panel", "name_in_dataset", "molecules_in_dataset",
            "molecules_in_field", "relies_on", "state", "field_share_dots", "field_share_tissue", "panel_notes",
            "region")

# What a gene is in a Dataset. Only MEASURED counts for "on every panel".
MEASURED = "measured"                    # listed, with molecules
NOT_LISTED = "not on the panel"          # the Dataset does not list the gene
NO_MOLECULES = "listed, no molecules"    # listed, but its count in the Dataset is 0
NO_COUNTS = "counts not available"       # listed, but the Dataset's count table gives no number for it

# What a panel shows of its field. Every value is a share of the field's area, 0 to 1.
DOT_SHOWS = 0.5                  # a pixel is covered by a gene when at least this part of one dot's opacity is on it
FULL_SHARE = 0.50                # "full": the dots of one gene cover at least this share of the field
EMPTY_SHARE = 0.05               # "nearly empty": the dots of all genes together cover less than this share
TISSUE_CELL_UM = 50.0            # the field is cut into squares of this side; a square with a molecule is tissue
TISSUE_MIN_SHARE = 0.90          # "field partly outside tissue": tissue in less than this share of the field
TISSUE_MIN_PER_CELL = 10.0       # ... said only when the tissue squares hold this many molecules on average,
#                                  so that an empty square means no tissue and not a thin Dataset
LATTICE_MIN_UM = 0.4             # molecules on a regular lattice of at least this step are a platform of squares
LATTICE_SEED = 0                 # the random places inside the squares are the same in every run
FIELD_BOX_COLOUR = "#00ff00"     # the field's box on the Sample overviews: none of the gene colours
SHEET_COLUMNS = 3
COLOUR_WORDS = {"#ff00ff": "magenta", "#ffff00": "yellow", "#00ffff": "cyan", "#ffffff": "white",
                "#ff8c00": "orange"}
TITLES = {"genes": "Candidate genes in each Dataset", "overview": "Working picture of a few genes",
          "draw": "The same regions in every platform", None: "Cross-platform panels"}   # run-time titles replace these
STEP_ROLES = {"draw": "result", "overview": "working", "genes": "working"}   # what a step of each command is on the page


class PanelsError(ValueError):
    """Something the user can fix; str(e) is one plain sentence."""


# ---------------------------------------------------------------- small helpers

def safe_name(s):
    out = "".join(c if c.isalnum() or c in "-." else "_" for c in str(s))
    return "_".join(p for p in out.split("_") if p).lower() or "x"


def match_genes(genes, available):
    """{asked gene: the Dataset's spelling or None}: the exact name first, then without regard to case (some
    panels write mouse genes in capitals)."""
    avail = [str(g) for g in available]
    exact, lower = set(avail), {}
    for g in avail:
        lower.setdefault(g.lower(), g)
    return {g: g if g in exact else lower.get(g.lower()) for g in genes}


def expansion_table(path=None):
    """{('platform' | 'dataset', key in lower case): (factor, source)} of data/expansion.tsv."""
    out = {}
    p = Path(path or EXPANSION_TABLE)
    if not p.is_file():
        return out
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        cells = line.split("\t")
        if n == 0 or len(cells) < 3 or not line.strip() or line.startswith("#"):
            continue
        try:
            out[(cells[0].strip(), cells[1].strip().lower())] = (float(cells[2]), cells[3] if len(cells) > 3 else "")
        except ValueError:
            raise PanelsError(f"Line {n + 1} of {p} has a factor that is not a number.") from None
    return out


def expansion_factor(dataset_id, platform=None, given=None, table=None):
    """(factor, where it came from): the value given, else the table by Dataset id, then by platform, else 1."""
    if given is not None:
        try:
            e = float(given)
        except (TypeError, ValueError):
            e = 0
        if not e > 0:
            raise PanelsError(f"The expansion factor must be a number above 0, got {given}.")
        return e, "given in the spec"
    table = expansion_table() if table is None else table
    for kind, key in (("dataset", dataset_id), ("platform", platform)):
        hit = table.get((kind, str(key or "").lower()))
        if hit:
            return hit[0], f"data/expansion.tsv, {kind} {key}"
    return 1.0, ""


# ---------------------------------------------------------------- Datasets

def open_dataset(ref, fetcher=None):
    """The Catalog of a Dataset given by address (or by a CartoStore id, which is looked up and printed)."""
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    address = cartostore.resolve_for_script(ref)
    return bf.load_catalog(address, fetcher, sample_of_multi=True)


def index_row(catalog, index=None):
    """The row of the CartoStore index for a Catalog, or {} when the index does not list it or cannot be read."""
    from cartoagent_lite import cartostore
    try:
        hit = (index or cartostore.load_index()).lookup_uri(catalog.address.uri)
    except cartostore.StoreError:
        return {}
    return hit[1] if hit and hit[0] == "dataset" else {}


def dataset_counts(catalog):
    """{gene: molecules} of the Dataset's published gene count table."""
    from cartoagent_lite import datasets as D
    try:
        return D.gene_counts(catalog.address, catalog.data, catalog.fetcher)
    except D.DatasetsError as e:
        raise PanelsError(str(e)) from None


def gene_state(name, count, in_field=None):
    """What a gene is in a Dataset: name is the Dataset's spelling (None: not listed), count its number in the
    Dataset's count table (None: no number there), in_field the molecules read in a field when one was read. A
    gene without a number that has molecules in the field is measured."""
    if not name:
        return NOT_LISTED
    if count is None:
        return MEASURED if in_field else NO_COUNTS
    return MEASURED if count > 0 else NO_MOLECULES


def gene_rows(catalog, genes, row=None):
    """One dict of GENE_TABLE per asked gene, for one Dataset."""
    counts = dataset_counts(catalog)
    ranked = sorted(counts, key=lambda g: (-(counts[g] or 0), g))
    rank = {g: i + 1 for i, g in enumerate(ranked)}
    found = match_genes(genes, counts)
    row = row or {}
    N = row.get("N") if isinstance(row.get("N"), dict) else {}
    base = {"dataset": catalog.address.catalog_id, "platform": str(row.get("platform") or ""),
            "organism": str(row.get("organism") or ""), "disease": str(row.get("disease") or "").strip(),
            "n_genes": len(counts), "n_molecules": int(sum(c or 0 for c in counts.values()) or N.get("n_count") or 0)}
    out = []
    for g in genes:
        name = found[g]
        out.append(dict(base, gene=g, on_panel="yes" if name else "no", name_in_dataset=name or "",
                        molecules=int(counts[name] or 0) if name else 0, rank=rank[name] if name else "",
                        state=gene_state(name, counts.get(name) if name else None)))
    return out


def tile_source(catalog, file):
    """The link punkst or the Python reader opens for one gene tile file of a Catalog."""
    return catalog.link(file)


def read_points(catalog, names, box, work, binary, zoom=None, say=print, everything=None):
    """{gene: (x, y, count) arrays} of the genes `names` (the Dataset's spellings) inside box = (xmin, ymin, xmax,
    ymax) in the Dataset's µm (None: the whole Sample), from the gene tile files that hold them. Each file is
    read once per box and zoom and kept in <work>/platform-panels/<dataset>/. everything: a list that gets one
    (x, y, count) per file read, the molecules of every gene of that file inside the box."""
    import numpy as np
    import pandas as pd
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import molecules as M
    from cartoagent_lite import pmtiles_read
    from cartoagent_lite import punkst_run as pr
    from cartoagent_lite import region_counts as rc
    files = {}
    for g in names:
        try:
            _, f = catalog.gene_bin(g)
        except bf.BookmarkFileError as e:
            raise PanelsError(str(e)) from None
        files.setdefault(f, []).append(g)
    out = {g: (np.zeros(0), np.zeros(0), np.zeros(0)) for g in names}
    folder = Path(work) / "platform-panels" / catalog.address.catalog_id
    for f, gs in files.items():
        tag = "all" if box is None else "box_" + "_".join(f"{v:.1f}" for v in box)
        ztag = f"z{'max' if zoom is None else int(zoom)}"
        prefix = folder / f"{Path(f).stem}.{tag}.{ztag}"
        if box is not None and not (Path(f"{prefix}.tsv").exists() and Path(f"{prefix}.done").exists()):
            prefix = _read_that_holds(folder, Path(f).stem, box, ztag) or prefix    # an earlier, larger read
        if not (Path(f"{prefix}.tsv").exists() and Path(f"{prefix}.done").exists()):
            say(f"reading {catalog.address.catalog_id} {Path(f).name}"
                + (" (whole Sample)" if box is None else f", box {', '.join(f'{v:g}' for v in box)}"))
            sys.stdout.flush()
            Path(f"{prefix}.done").unlink(missing_ok=True)
            try:
                M.export(binary, tile_source(catalog, f), prefix, box=box, zoom=zoom)
            except (pr.PunkstError, pmtiles_read.TilesError) as e:
                raise PanelsError(str(e)) from None
            Path(f"{prefix}.done").write_text("complete\n")
        df = pd.read_csv(f"{prefix}.tsv", sep="\t", dtype=str, keep_default_na=False)
        df.columns = rc.header(c.lstrip("#") for c in df.columns)     # ct, punkst's name of the count, is `count`
        if not {"x", "y", "gene"} <= set(df.columns):
            raise PanelsError(f"{Path(f).name} of {catalog.address.catalog_id} has no x, y and gene columns.")
        x, y = df["x"].to_numpy(float), df["y"].to_numpy(float)
        c = pd.to_numeric(df["count"], errors="coerce").fillna(1).to_numpy(float) if "count" in df else np.ones(len(x))
        gene = df["gene"].to_numpy(str)
        inbox = np.ones(len(x), bool) if box is None else \
            (x >= box[0]) & (x <= box[2]) & (y >= box[1]) & (y <= box[3])
        if everything is not None:
            everything.append((x[inbox], y[inbox], c[inbox]))
        for g in gs:
            m = (gene == g) & inbox
            out[g] = (x[m], y[m], c[m])
    return out


def _read_that_holds(folder, stem, box, ztag):
    """The prefix of a complete earlier read of the same file and zoom whose box holds `box`, or None: a field
    that was moved a little inside what was read, or drawn with other dots, reads nothing again."""
    for done in sorted(Path(folder).glob(f"{stem}.box_*.{ztag}.done")):
        name = done.name[len(stem) + 5:-len(ztag) - 6]
        try:
            b = [float(v) for v in name.split("_")]
        except ValueError:
            continue
        if len(b) == 4 and b[0] <= box[0] and b[1] <= box[1] and b[2] >= box[2] and b[3] >= box[3] \
                and Path(str(done)[:-5] + ".tsv").exists():
            return Path(str(done)[:-5])
    return None


READ_GRID_UM = 100.0             # the box read for a field is widened to this grid, in the Dataset's coordinates


def read_box(box, grid=READ_GRID_UM):
    """The box that is read for a field: `box` widened outwards to a grid, so that a change of the dot size, or a
    small move of the field, falls inside what was read before and reads nothing again."""
    return (math.floor(box[0] / grid) * grid, math.floor(box[1] / grid) * grid,
            math.ceil(box[2] / grid) * grid, math.ceil(box[3] / grid) * grid)


# ---------------------------------------------------------------- the spec

def load_spec(path, max_genes=MAX_GENES, draft=False, compare=None):
    """The spec with every default filled in; PanelsError names what is wrong in one sentence. draft: the spec
    as the gene table started it may still hold its TODO values (for overview, which helps to fill them in)."""
    from cartoagent_lite import miniyaml
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8")) if p.suffix == ".json" else miniyaml.loads_file(str(p))
    except OSError:
        raise PanelsError(f"The spec {path} was not found.") from None
    except (ValueError, miniyaml.YamlError) as e:
        raise PanelsError(f"The spec {path} is not read: {e}.") from None
    return normalize_spec(raw, max_genes, draft, compare)


TODO = "TODO"                    # what the started spec writes where a value is still to be filled in
UNSET_CENTER = (0.0, 0.0)        # the centre the started spec writes for every panel, to be filled in


def _is_todo(v):
    return isinstance(v, str) and v.strip().upper() == TODO


def todo_problems(raw):
    """Where a spec still holds a value the gene table left to be filled in: TODO, or a centre of [0, 0]. One
    sentence, or ''."""
    where = [k for k in ("tissue", "structure", "field_um", "um_per_px", "scalebar_um", "columns")
             if _is_todo(raw.get(k))]
    for g in raw.get("genes") or []:
        if isinstance(g, dict):
            where += [f"{k} of {g.get('gene')}" for k in ("gene", "region", "color", "marks", "reference")
                      if _is_todo(g.get(k))]
    centres = []
    for pn in raw.get("panels") or []:
        if isinstance(pn, dict):
            where += [f"{k} of panel '{pn.get('label')}'" for k in ("label", "dataset", "technology", "mark")
                      + SAID
                      if _is_todo(pn.get(k))]
            c = pn.get("center")
            if _is_todo(c):
                centres.append(str(pn.get("label")))
            else:
                try:
                    if tuple(float(v) for v in c) == UNSET_CENTER:
                        centres.append(str(pn.get("label")))
                except (TypeError, ValueError):
                    pass
    out = []
    if centres:
        out.append(f"The centre of {', '.join(repr(c) for c in centres)} is still [0, 0], the value the gene table "
                   "leaves to be filled in: give each field's centre in its Dataset's µm, read off the overview")
    if where:
        out.append(f"the spec still says TODO for {', '.join(where)}: fill these in, or delete the lines of marks "
                   "and reference")
    if not out:
        return ""
    text = "; ".join(out)
    return text[0].upper() + text[1:] + "."


def _pair(v, what):
    try:
        a, b = (float(x) for x in v)
    except (TypeError, ValueError):
        raise PanelsError(f"{what} must be two numbers, such as [1500, 1000].") from None
    return [a, b]


def normalize_spec(raw, max_genes=MAX_GENES, draft=False, compare=None):
    """The spec with every default filled in. max_genes None: no limit (overview shows every gene of a spec).
    draft: TODO values and centres of [0, 0] are let through (overview); otherwise they stop with one sentence.
    compare: what differs between the panels when the spec does not say (option --compare; default technology)."""
    if not isinstance(raw, dict):
        raise PanelsError("The spec holds no settings (it must be a list of 'key: value').")
    known = {"tissue", "structure", "field_um", "um_per_px", "scalebar_um", "columns", "genes", "panels",
             "compare", "survey_settings"}
    extra = sorted(set(raw) - known - {"compare_from", "columns_used", "figure_made"})     # those a settings.json adds
    if extra:
        raise PanelsError(f"The spec has a key this script does not know ({extra[0]}); the keys are "
                          f"{', '.join(sorted(known))}.")
    unfilled = todo_problems(raw)
    if unfilled and not draft:
        raise PanelsError(unfilled)
    if draft:          # what overview needs of a started spec: its genes, colours, Datasets and labels
        raw = dict(raw)
        for k in ("tissue", "structure"):
            if _is_todo(raw.get(k)):
                raw[k] = ""
        if _is_todo(raw.get("field_um")):
            raw["field_um"] = [1500, 1000]
        raw["genes"] = [dict(g, color=None) if isinstance(g, dict) and _is_todo(g.get("color")) else g
                        for g in raw.get("genes") or []]
        raw["panels"] = [dict(pn, center=list(UNSET_CENTER)) if isinstance(pn, dict) and _is_todo(pn.get("center"))
                         else pn for pn in raw.get("panels") or []]
    S = {"tissue": str(raw.get("tissue") or ""), "structure": str(raw.get("structure") or "")}
    S["field_um"] = _pair(raw.get("field_um"), "field_um (the width and height of every panel in tissue µm)")
    if min(S["field_um"]) <= 0:
        raise PanelsError("field_um must be above 0.")
    S["um_per_px"] = float(raw.get("um_per_px") or DEFAULTS["um_per_px"])
    S["columns"] = max(1, int(raw["columns"])) if raw.get("columns") else None     # None: chosen from the grid
    S["compare_from"] = str(raw.get("compare_from") or "") or (
        "the spec" if raw.get("compare") else "the option --compare" if compare else "default")
    S["compare"] = str(raw.get("compare") or compare or COMPARE[0]).strip().lower()
    if S["compare"] not in COMPARE:
        raise PanelsError(f"compare must be one of {', '.join(COMPARE)} (what differs between the panels), not "
                          f"{S['compare']}.")
    S["survey_settings"] = str(raw.get("survey_settings") or "").strip()
    if S["um_per_px"] <= 0:
        raise PanelsError("um_per_px must be above 0.")
    w, h = (int(round(v / S["um_per_px"])) for v in S["field_um"])
    if w * h > MAX_PANEL_PIXELS or min(w, h) < 16:
        raise PanelsError(f"A panel would be {w} x {h} pixels; change field_um or um_per_px.")
    bar = raw.get("scalebar_um")
    S["scalebar_um"] = float(bar) if bar else nice_length(S["field_um"][0] * 0.25)
    genes = raw.get("genes") or []
    if not isinstance(genes, list) or not genes:
        raise PanelsError("The spec lists no genes.")
    if max_genes is not None and len(genes) > max_genes:
        raise PanelsError(f"The spec lists {len(genes)} genes; a figure shows at most {max_genes} (option "
                          "--max-genes), so that every colour can be told apart: take out a region, or the "
                          "weakest context gene.")
    S["genes"] = []
    for i, g in enumerate(genes):
        g = {"gene": g} if isinstance(g, str) else dict(g or {})
        if not g.get("gene"):
            raise PanelsError(f"Gene {i + 1} of the spec has no name (gene: ...).")
        role = str(g.get("role") or "main")
        if role not in ROLES:
            raise PanelsError(f"The role of {g['gene']} must be one of {', '.join(ROLES)}, not {role}.")
        if not g.get("color") and i >= len(COLOURS) and not draft:
            raise PanelsError(f"{g['gene']} is gene {i + 1} of the spec and the script has {len(COLOURS)} colours "
                              "of its own: give it a colour (color: \"#rrggbb\").")
        own = g.get("color") or (COLOURS[i] if i < len(COLOURS) else "")
        if draft and _is_todo(own):
            own = ""
        entry = {"gene": str(g["gene"]), "color": str(own).lower(),
                 "radius_um": float(g.get("radius_um") or DEFAULTS["radius_um"]),
                 "opacity": float(g["opacity"] if g.get("opacity") is not None else DEFAULTS["opacity"]),
                 "role": role, "region": " ".join(str(g.get("region") or "").split()),
                 "marks": str(g.get("marks") or ""), "reference": str(g.get("reference") or "")}
        if len(entry["region"]) > REGION_MAX_CHARS:
            raise PanelsError(f"The region of {entry['gene']} has {len(entry['region'])} characters; a region is a "
                              f"short name of at most {REGION_MAX_CHARS}, as it is written into the legend (the "
                              "longer description goes into marks).")
        if not (len(entry["color"]) == 7 and entry["color"][0] == "#") and not (draft and not entry["color"]):
            raise PanelsError(f"The colour of {entry['gene']} must be written as #rrggbb, not {entry['color']}.")
        if not 0 < entry["opacity"] <= 1 or entry["radius_um"] <= 0:
            raise PanelsError(f"{entry['gene']}: opacity must be above 0 and at most 1, radius_um above 0.")
        S["genes"].append(entry)
    names = [g["gene"].lower() for g in S["genes"]]
    cols = [g["color"] for g in S["genes"] if g["color"]]
    if len(set(names)) < len(names) or len(set(cols)) < len(cols):
        raise PanelsError("Each gene of the spec must be listed once and have a colour of its own.")
    panels = raw.get("panels") or []
    if not isinstance(panels, list) or not panels:
        raise PanelsError("The spec lists no panels.")
    S["panels"] = []
    for i, pn in enumerate(panels):
        pn = dict(pn or {})
        if not pn.get("dataset") or not pn.get("label"):
            raise PanelsError(f"Panel {i + 1} of the spec needs a label and a dataset.")
        if pn.get("center") is None:
            raise PanelsError(f"Panel '{pn['label']}' has no center: give the field's centre in the Dataset's µm.")
        words = {k: " ".join(str(pn.get(k) or "").split()) for k in ("mark",) + SAID}
        if draft:
            words = {k: "" if _is_todo(v) else v for k, v in words.items()}
        if len(words["mark"]) > MARK_MAX_CHARS:
            raise PanelsError(f"The mark of panel '{pn['label']}' has {len(words['mark'])} characters; a mark is a "
                              f"few words of at most {MARK_MAX_CHARS}, such as \"stage not stated\", as it is "
                              "written into the panel's label.")
        entry = {"label": str(pn["label"]), "dataset": str(pn["dataset"]),
                 "center": _pair(pn["center"], f"The center of panel '{pn['label']}'"),
                 "rotate": float(pn.get("rotate") or 0), "flip": bool(pn.get("flip")),
                 "expansion": pn.get("expansion"), "relies_on": str(pn.get("relies_on") or ""),
                 "technology": " ".join(str(pn.get("technology") or "").split()),
                 "bin_um": _bin_um(pn.get("bin_um"), pn["label"]), **words}
        entry["title"] = panel_title(entry, S["compare"])
        # two panels of one technology that differ in condition or day may share a label: the file name of each
        # is then built from the label with what differs
        entry["tag"] = safe_name(pn.get("tag") or (entry["label"] if S["compare"] == "technology"
                                                   else panel_title(dict(entry, mark=""), S["compare"])))
        S["panels"].append(entry)
    tags = [p["tag"] for p in S["panels"]]
    if len(set(tags)) < len(tags):
        twice = next(p["label"] for i, p in enumerate(S["panels"]) if p["tag"] in tags[:i])
        key = S["compare"]
        if key in SAID and all(p[key] for p in S["panels"]):
            both = next(p for i, p in enumerate(S["panels"]) if p["tag"] in tags[:i])
            raise PanelsError(f"Two panels of the spec have the same label and the same {key} ('{twice}', "
                              f"{both[key]}); give each a label of its own, such as the technology with the donor "
                              "or the number of the section.")
        raise PanelsError(f"Two panels of the spec have the same label ('{twice}', or one that differs only in "
                          "capitals or signs); give each its own, such as the technology with its chemistry and "
                          "preparation"
                          + (f", or the {key} of each panel ({key}: ...)" if key in SAID else "") + ".")
    return S


def panel_title(pn, compare=""):
    """The line above a panel: its label, then what the panel says of itself (`condition:`, `day:`, `section:`;
    what the figure compares first; each unless the label says it already), then the panel's mark in brackets. A
    panel's condition is written also in a figure that compares technologies: what a spec says of a panel is
    never dropped."""
    out = pn["label"]
    for key in sorted(SAID, key=lambda k: k != compare):
        said = pn.get(key)
        if said and said.lower() not in out.lower():
            out += f", {said}"
    if pn.get("mark") and pn["mark"].lower() not in out.lower():
        out += f" ({pn['mark']})"
    return out


def columns_for(n, width, height, extra=0):
    """The number of columns of a grid of n panels of width x height pixels when the spec gives none: the fewest,
    from 2, at which the grid is no taller than PAGE_SHAPE times its width, so that a figure of many panels has
    about the shape of a page and each panel stays as large as it can. extra: pixels of text per row."""
    if n <= 2:
        return max(1, n)
    for cols in range(2, n + 1):
        rows = (n + cols - 1) // cols
        if rows * (height + extra) <= PAGE_SHAPE * cols * width:
            return cols
    return n


def _bin_um(v, label):
    """None (the script looks) or the side of the platform's squares in µm (0: none)."""
    if v is None or v == "":
        return None
    try:
        b = float(v)
        assert b >= 0
    except (TypeError, ValueError, AssertionError):
        raise PanelsError(f"bin_um of panel '{label}' must be a number of µm, 0 or above.") from None
    return b


def nice_length(span):
    """A round length (1, 2 or 5 times a power of ten) of at most `span`."""
    p = 10 ** math.floor(math.log10(span))
    return float(next(m * p for m in (5, 2, 1) if m * p <= span))


# ---------------------------------------------------------------- one panel

def field_box(center, field_um, expansion=1.0, rotate=0.0, margin_um=0.0):
    """(xmin, ymin, xmax, ymax) in the Dataset's µm that holds the field: field_um x the expansion factor around
    the centre, the bounding box of the turned field, plus a margin (tissue µm) for the dots at the edge."""
    w, h = (v * expansion for v in field_um)
    t = math.radians(rotate)
    hw = 0.5 * (abs(w * math.cos(t)) + abs(h * math.sin(t))) + margin_um * expansion
    hh = 0.5 * (abs(w * math.sin(t)) + abs(h * math.cos(t))) + margin_um * expansion
    return (center[0] - hw, center[1] - hh, center[0] + hw, center[1] + hh)


def to_pixels(x, y, center, size, um_per_px, expansion=1.0, rotate=0.0, flip=False):
    """Pixel positions (column, row; row 0 at the top) of points in the Dataset's µm. Unturned, x grows to the
    right and y downwards, as maps.py draws a box. `rotate` turns the picture counter-clockwise as seen; `flip`
    mirrors it left to right after the turn."""
    import numpy as np
    dx = (np.asarray(x, float) - center[0]) / expansion
    dy = (np.asarray(y, float) - center[1]) / expansion
    t = math.radians(rotate)
    sx = dx * math.cos(t) + dy * math.sin(t)
    sy = -dx * math.sin(t) + dy * math.cos(t)
    if flip:
        sx = -sx
    return size[0] / 2 + sx / um_per_px, size[1] / 2 + sy / um_per_px


def disc(radius_px):
    """The weights of one dot: 1 inside the radius, falling to 0 over one pixel at its edge."""
    import numpy as np
    k = int(math.ceil(radius_px + 0.5))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return np.clip(radius_px + 0.5 - np.hypot(yy, xx), 0.0, 1.0)


def coverage(counts, radius_px, opacity):
    """How much of each pixel the dots of one gene cover (0..1), for a grid of molecule counts per pixel: a dot
    of opacity a covers a x its weight, and dots on top of each other multiply what shows through,
    1 - prod(1 - a w) = 1 - exp(sum(count x log(1 - a w))). The sum is one convolution of the grid."""
    import numpy as np
    kern = np.log(np.maximum(1e-6, 1.0 - opacity * disc(radius_px)))
    k = kern.shape[0] // 2
    H, W = counts.shape
    shape = (H + 2 * k, W + 2 * k)
    f = np.fft.rfft2(counts, shape) * np.fft.rfft2(kern, shape)
    lt = np.fft.irfft2(f, shape)[k:k + H, k:k + W]
    return 1.0 - np.exp(np.minimum(lt, 0.0))


def lattice_step(x, y, limit=1500):
    """The step, in the units of x and y, when the places sit on a regular lattice of squares (a platform that
    reports counts per square: every place has its nearest neighbour at one and the same distance), else 0. The
    lattice may be turned. Looked at on at most `limit` places around the middle one."""
    import numpy as np
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 200:
        return 0.0
    if len(x) > limit:
        mx, my = np.median(x), np.median(y)
        keep = np.argsort(np.maximum(np.abs(x - mx), np.abs(y - my)))[:limit]
        x, y = x[keep], y[keep]
    p = np.unique(np.round(np.c_[x, y], 2), axis=0)
    if len(p) < 200:
        return 0.0
    d2 = (p[:, None, 0] - p[None, :, 0]) ** 2 + (p[:, None, 1] - p[None, :, 1]) ** 2
    np.fill_diagonal(d2, np.inf)
    nn = np.sqrt(d2.min(axis=1))
    step = float(np.quantile(nn, 0.05))
    # squares: no two places are closer than the step, and many are exactly one step apart (not all: a thin
    # Dataset leaves squares empty). Molecules with places of their own come as close as they like.
    if step <= 0 or nn.min() < 0.9 * step or np.mean(np.abs(nn - step) <= 0.05 * step) < 0.3:
        return 0.0
    # the widest of the one-step distances: a lattice that is turned a little has rows that shift by a part of a
    # square, and squares drawn at the narrowest step would leave thin dark seams there
    return float(np.ceil(100 * np.quantile(nn[np.abs(nn - step) <= 0.05 * step], 0.95)) / 100)


def spread_in_squares(x, y, c, step, rng):
    """One place per molecule for records that are squares of side `step`: a record with a count of n becomes n
    molecules, each at a random place inside its square. A way of drawing, not data: a disc smaller than the
    square, drawn at every square's centre, leaves a regular mesh of dark lines over the panel."""
    import numpy as np
    n = np.maximum(1, np.rint(np.asarray(c, float))).astype(int)
    xs, ys = np.repeat(np.asarray(x, float), n), np.repeat(np.asarray(y, float), n)
    return (xs + (rng.random(len(xs)) - 0.5) * step, ys + (rng.random(len(ys)) - 0.5) * step,
            np.ones(len(xs)))


def tissue_share(x, y, center, size, um_per_px, expansion=1.0, rotate=0.0, flip=False, cell_um=TISSUE_CELL_UM):
    """(share of the field that is tissue, molecules per tissue square): the field is cut into squares of
    cell_um, and a square that holds a molecule of any gene read is tissue."""
    import numpy as np
    W, H = size
    cell = max(1.0, cell_um / um_per_px)
    nx, ny = max(1, int(round(W / cell))), max(1, int(round(H / cell)))
    px, py = to_pixels(x, y, center, size, um_per_px, expansion, rotate, flip)
    inside = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    col = np.minimum(nx - 1, (px[inside] * nx / W).astype(int))
    row = np.minimum(ny - 1, (py[inside] * ny / H).astype(int))
    grid = np.zeros((ny, nx))
    np.add.at(grid, (row, col), 1.0)
    filled = int((grid > 0).sum())
    return filled / float(nx * ny), (float(grid.sum()) / filled if filled else 0.0)


def render(points, genes, center, size, um_per_px, expansion=1.0, rotate=0.0, flip=False, shares=None,
           bin_units=0.0, seed=LATTICE_SEED):
    """(RGB array of `size` (W, H), {gene: molecules inside the field}). points: {gene: (x, y, count)}; genes:
    the spec's gene entries that this Dataset has, each with `name` (the Dataset's spelling); the first is drawn
    on top. Black background. shares: a dict that gets, per gene, the share of the field its dots cover, and under
    the key None the share covered by the dots of any gene. bin_units: the side of the platform's squares in the
    Dataset's coordinates (0: none); the molecules of a square are then drawn at random places inside it."""
    import numpy as np
    W, H = size
    img = np.zeros((H, W, 3), dtype=np.float64)
    drawn = {}
    covered = np.zeros((H, W), dtype=bool)
    rng = np.random.default_rng(seed)
    for g in reversed(genes):
        x, y, c = points.get(g["name"], (np.zeros(0),) * 3)
        if bin_units and len(x):
            x, y, c = spread_in_squares(x, y, c, bin_units, rng)
        px, py = to_pixels(x, y, center, size, um_per_px, expansion, rotate, flip)
        col, row = np.floor(px).astype(int), np.floor(py).astype(int)
        inside = (col >= 0) & (col < W) & (row >= 0) & (row < H)
        drawn[g["gene"]] = int(round(float(c[inside].sum())))
        r_px = g["radius_um"] / um_per_px
        k = int(math.ceil(r_px + 0.5))
        near = (col >= -k) & (col < W + k) & (row >= -k) & (row < H + k)
        grid = np.zeros((H + 2 * k, W + 2 * k), dtype=np.float64)
        np.add.at(grid, (row[near] + k, col[near] + k), c[near])
        cov = coverage(grid, r_px, g["opacity"])[k:k + H, k:k + W]
        rgb = np.array([int(g["color"][i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float64)
        img = img * (1.0 - cov[..., None]) + rgb * cov[..., None]
        shows = cov >= DOT_SHOWS * g["opacity"] - 1e-9
        covered |= shows
        if shares is not None:
            shares[g["gene"]] = float(shows.mean())
    if shares is not None:
        shares[None] = float(covered.mean())
    return np.clip(np.rint(img), 0, 255).astype(np.uint8), drawn


class _Scale:
    """What maps.add_scalebar needs of a frame: the Dataset's units per pixel."""

    def __init__(self, scale):
        self.scale = scale


# ---------------------------------------------------------------- the figure

def assemble(spec, panels, out_png, max_pixels=None):
    """The grid: a line of text above each panel (its label; the genes it lacks, in grey), the panels with their
    scale bars, and the legend below: one entry per gene, "region: GENE" where the spec names the region the gene
    marks, on as many rows as the figure's width asks for. panels: [{"png", "label", "missing": [...], "note":
    str}]. No title and no caption are drawn. Returns (figure path, preview path).

    max_pixels: when the grid would hold more pixels than this, the panels are put into it smaller, so that it
    fits (the panel files are not changed). spec["figure_made"] then says so: {"size_px": [w, h], "um_per_px": the
    pixel size of the grid, "asked_px": [w, h] at the spec's um_per_px, "max_megapixels"}; without a limit, or
    when the grid fits, it holds "size_px" and "um_per_px" only. A panel is never put in smaller than 16 x 16
    pixels, and the text keeps a size that can be read: under a very small limit the grid therefore stays above
    it, and "above_limit": True says so."""
    from PIL import Image, ImageDraw
    from cartoagent_lite import maps as M
    with Image.open(panels[0]["png"]) as first:
        W0, H0 = first.size
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    cols, scale, asked = None, 1.0, None
    while True:
        W, H = max(16, round(W0 * scale)), max(16, round(H0 * scale))
        gap = max(6, W // 60)
        f_lab, _ = M._font(max(12, W // 36))
        f_note, _ = M._font(max(10, W // 48))

        def height(font):
            b = probe.textbbox((0, 0), "Ag", font=font)
            return int((b[3] - b[1]) * 1.45)

        hl, hn = height(f_lab), height(f_note)
        # a label or a note wider than its panel is wrapped, and every panel gets the room of the tallest
        labels = [wrap_text(p["label"], W, lambda s: probe.textlength(s, font=f_lab)) for p in panels]
        notes = [wrap_text(p["note"], W, lambda s: probe.textlength(s, font=f_note)) if p.get("note") else []
                 for p in panels]
        lab_h, note_h = max(len(x) for x in labels) * hl, max(len(x) for x in notes) * hn
        band = lab_h + note_h + gap // 2
        if cols is None:                                  # chosen once, at the size that was asked
            cols = min(spec.get("columns") or columns_for(len(panels), W, H, band + gap), len(panels))
        rows = (len(panels) + cols - 1) // cols
        FW = cols * W + (cols - 1) * gap
        sw = int(hl * 0.7)
        lead = sw + sw // 2
        # (lines, colour, x, first line): a new row when an entry does not fit beside the others, and an entry
        # wider than the figure is wrapped onto lines of its own, so that the gene name is never cut off
        legend, lx, top, tall = [], 0, 0, 1
        for text, colour in legend_entries(spec):
            lines = wrap_text(text, FW - lead, lambda s: probe.textlength(s, font=f_lab))
            wide = lead + int(max(probe.textlength(s, font=f_lab) for s in lines))
            if lx and lx + wide > FW:
                lx, top, tall = 0, top + tall, 1
            legend.append((lines, colour, lx, top))
            tall = max(tall, len(lines))
            lx += wide + 2 * sw
        leg_h = (top + tall) * hl + gap
        FH = rows * (band + H) + (rows - 1) * gap + gap + leg_h
        asked = asked or (FW, FH)
        if not max_pixels or FW * FH <= max_pixels or (W, H) == (16, 16):
            break
        scale *= min(0.99, (max_pixels / (FW * FH)) ** 0.5)
    spec["columns_used"] = cols
    spec["figure_made"] = {"size_px": [FW, FH], "um_per_px": float(f"{spec['um_per_px'] * W0 / W:.4g}")
                      if spec.get("um_per_px") else None}
    if (W, H) != (W0, H0):
        spec["figure_made"].update(asked_px=list(asked), max_megapixels=max_pixels / 1e6)
        if FW * FH > max_pixels:
            spec["figure_made"]["above_limit"] = True
    fig = Image.new("RGB", (FW, FH), "white")
    d = ImageDraw.Draw(fig)
    for k, p in enumerate(panels):
        x, y = (k % cols) * (W + gap), (k // cols) * (band + H + gap)
        for j, line in enumerate(labels[k]):
            d.text((x, y + j * hl), line, fill="black", font=f_lab)
        for j, line in enumerate(notes[k]):
            d.text((x, y + lab_h + j * hn), line, fill="#666666", font=f_note)
        with Image.open(p["png"]) as im:
            im = im.convert("RGB")
            fig.paste(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), (x, y + band))
    for lines, colour, x, top in legend:
        y = FH - leg_h + top * hl
        d.rectangle([x, y + (hl - sw) // 2, x + sw, y + (hl - sw) // 2 + sw], fill=colour, outline="black")
        for j, line in enumerate(lines):
            d.text((x + lead, y + j * hl), line, fill="black", font=f_lab)
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    fig.save(out_png)
    preview = str(Path(out_png).with_name(Path(out_png).stem + "_preview.png"))
    pv = fig
    if fig.width > PREVIEW_WIDTH:
        pv = fig.resize((PREVIEW_WIDTH, round(fig.height * PREVIEW_WIDTH / fig.width)), Image.LANCZOS)
    pv.save(preview)
    return str(out_png), preview


def max_pixels_of(args):
    """The most pixels figure.png may hold, from --max-megapixels (default MAX_MEGAPIXELS); None for no limit."""
    v = getattr(args, "max_megapixels", None)
    v = MAX_MEGAPIXELS if v is None else float(v)
    if v < 0:
        raise PanelsError("--max-megapixels must be 0 (no limit) or above.")
    return int(v * 1e6) or None


def coarser_line(spec):
    """One sentence when the grid was made at a coarser pixel size than the panels, else ""."""
    f = spec.get("figure_made") or {}
    if not f.get("asked_px"):
        return ""
    (aw, ah), (w, h) = f["asked_px"], f["size_px"]
    million = float(f"{aw * ah / 1e6:.3g}")               # 308 million, 0.447 million: never "0 million"
    line = (f"The grid at {spec['um_per_px']:g} µm per pixel would be {aw:,} x {ah:,} pixels "
            f"({million:g} million), above the limit of {f['max_megapixels']:g} million (--max-megapixels), "
            f"so figure.png is made at {f['um_per_px']:g} µm per pixel ({w:,} x {h:,} pixels).")
    if f.get("above_limit"):
        line += (f" That is still above the limit ({float(f'{w * h / 1e6:.3g}'):g} million): the grid cannot be "
                 "made smaller, because its panels and its text would no longer be readable.")
    return line + f" The single panels in out/ keep {spec['um_per_px']:g} µm per pixel."


def wrap_text(text, room, width):
    """The lines of `text` that each fit `room` pixels, width(s) giving the pixels of a string: broken between
    words, and a word wider than the room between its letters."""
    room = max(1, room)
    if width(text) <= room:
        return [text]
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}" if cur else word
        if cur and width(cand) > room:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    lines.append(cur)
    out = []
    for line in lines:
        while len(line) > 1 and width(line) > room:
            k = len(line) - 1
            while k > 1 and width(line[:k]) > room:
                k -= 1
            out.append(line[:k])
            line = line[k:]
        out.append(line)
    return out


def legend_entries(spec):
    """[(text, colour)] of the legend: "region: GENE" for a gene whose region the spec names, else the gene."""
    return [(f"{g['region']}: {g['gene']}" if g.get("region") else g["gene"], g["color"]) for g in spec["genes"]]


def regions_of(spec):
    """The regions the genes of a spec name, each once, in the order of the genes ([] for a spec without). Two
    names that differ only in capitals are one region, written as the first gene writes it."""
    seen = {}
    for g in spec["genes"]:
        if g.get("region"):
            seen.setdefault(g["region"].lower(), g["region"])
    return list(seen.values())


def region_problems(spec, most=GENES_PER_REGION):
    """A region named by more genes than `most` (default one), as sentences. One gene and one colour per region
    is a default for when the user did not say: the sentence names the option that states another number."""
    by = {}
    for g in spec["genes"]:
        if g.get("region"):
            by.setdefault(g["region"].lower(), []).append(g)
    out = []
    for gs in by.values():
        if len(gs) > most:
            names = sorted({g["region"] for g in gs})
            out.append(f"The region {gs[0]['region']} is named by {len(gs)} genes ({', '.join(g['gene'] for g in gs)})"
                       + (f", written {' and '.join(repr(n) for n in names)}" if len(names) > 1 else "")
                       + ("; a figure has one gene and one colour per region" if most == 1 else
                          f"; a region of this figure has at most {most} genes")
                       + " (option --genes-per-region): keep one, or give the other a region of its own.")
    return out


def what_it_shows(spec, short=False):
    """What the panels show, for the title and the caption: the regions ("<tissue>: dentate gyrus, CA1, CA3"),
    or, for a spec without regions, its structure."""
    regions = regions_of(spec)
    if regions:
        return (f"{spec['tissue']}: " if spec.get("tissue") else "") + ", ".join(regions)
    return spec.get("structure") or ("a structure" if short else "The same structure")


def relies_on(panel, spec, present):
    """The added marker a panel relies on (step 3b): the one the spec names for it, else, when the panel has
    none of the main genes, the first added gene it has; '' otherwise."""
    if panel.get("relies_on"):
        return panel["relies_on"]
    mains = [g["gene"] for g in spec["genes"] if g["role"] == "main"]
    if mains and not any(present.get(g) for g in mains):
        return next((g["gene"] for g in spec["genes"] if g["role"] == "added" and present.get(g["gene"])), "")
    return ""


def panel_states(spec, names, counts, drawn=None):
    """{gene of the spec: its state in one Dataset}. names: {gene: the Dataset's spelling or None}; counts: the
    Dataset's count table; drawn: {gene: molecules in the field}, once the field was read."""
    return {g["gene"]: gene_state(names.get(g["gene"]), counts.get(names.get(g["gene"])) if names.get(g["gene"])
                                  else None, (drawn or {}).get(g["gene"]))
            for g in spec["genes"]}


def shared_gene_problems(spec, panels, unknown_ok=False):
    """Why the panels do not show the same genes, as a list of sentences (empty: they do). panels: [(label,
    {gene: state})]. The two rules: every gene of the figure, whatever its role, is measured (listed, with
    molecules) on every panel, so no gene is swapped or missing from one panel to the next; every panel has at
    least two of the genes (one, for a spec of one gene). unknown_ok: a gene whose counts are not available
    passes, for the check made before the fields are read."""
    def ok(state):
        return state == MEASURED or (unknown_ok and state == NO_COUNTS)
    out = []
    for g in spec["genes"]:
        lacking = [f"'{label}' ({st.get(g['gene']) or NOT_LISTED})" for label, st in panels
                   if not ok(st.get(g["gene"]))]
        if lacking:
            out.append(f"{g['gene']}{' (' + g['region'] + ')' if g.get('region') else ''} is not measured on "
                       f"{' and '.join(lacking)}.")
    need = min(2, len(spec["genes"]))
    for label, st in panels:
        have = [g["gene"] for g in spec["genes"] if ok(st.get(g["gene"]))]
        if len(have) < need:
            out.append(f"'{label}' has {'only ' + have[0] if have else 'none'} of the {len(spec['genes'])} genes.")
    return out


def technology_problems(who, compare="technology"):
    """Why the panels are not one per technology, as sentences. who: [(label, Dataset id, technology, and, where
    known, the field's centre)]. In a figure that compares conditions or days, panels may share a technology and
    a Dataset; only two panels of one field of one Dataset are a problem."""
    def groups(i):
        by = {}
        for t in who:
            by.setdefault(str(t[i]).lower(), []).append(t)
        return [gs for gs in by.values() if len(gs) > 1]
    if compare != "technology":
        out = []
        for gs in groups(1):
            centres = [tuple(t[3]) for t in gs if len(t) > 3]
            twice = [t for t in gs if len(t) > 3 and centres.count(tuple(t[3])) > 1]
            if twice:
                out.append(f"{' and '.join(repr(t[0]) for t in twice)} show one field of one Dataset ({gs[0][1]}); "
                           "give each panel a field of its own.")
        return out
    out = [f"{' and '.join(repr(t[0]) for t in gs)} show one Dataset ({gs[0][1]}); a figure has one panel per "
           "technology." for gs in groups(1)]
    out += [f"{' and '.join(repr(t[0]) for t in gs)} are of one technology ({gs[0][2]}); a figure has one panel per "
            "technology (where the technology is named wrongly, write the panel's own in the spec: technology: "
            "<name>; to show two sections, conditions or days side by side on one technology, write compare: "
            "section, compare: condition or compare: day in the spec, with each panel's section:, condition: or "
            "day:)."
            for gs in groups(2) if len({t[1] for t in gs}) > 1]
    return out


def compare_problems(spec, compare):
    """What a figure that compares conditions or days lacks, as sentences: every panel says its condition (or
    day), and at least two of them differ."""
    if compare == "technology":
        return []
    lacking = [p["title"] for p in spec["panels"] if not p.get(compare)]
    if lacking:
        return [f"The spec compares {compare}s, and {' and '.join(repr(x) for x in lacking)} "
                f"do{'es' if len(lacking) == 1 else ''} not say {'its' if len(lacking) == 1 else 'their'} {compare}: "
                f"write {compare}: <a few words> into every panel."]
    said = sorted({p[compare].lower() for p in spec["panels"]})
    if len(said) < 2:
        return [f"The spec compares {compare}s, and every panel has the same {compare} ({spec['panels'][0][compare]}): "
                "a comparison needs two that differ."]
    return []


def figure_problems(spec, panels, unknown_ok=False, min_panels=MIN_PANELS, min_regions=MIN_REGIONS, who=None,
                    compare="technology", not_counted=(), genes_per_region=GENES_PER_REGION):
    """Why a spec gives no comparison of technologies, as a list of sentences (empty: it does). panels: [(label,
    {gene: state})]; who: [(label, Dataset id, technology)] of the same panels, when known. The rules: one panel
    per Dataset and per technology, and at least min_panels technologies; for a spec whose genes name regions, at
    least min_regions regions, each with one gene (genes_per_region); and the rules of shared_gene_problems.
    not_counted: one value per panel, true for a panel whose preparation is not stated beside panels of its
    platform whose preparation is (panels_not_counted): it stays in the figure and adds no technology."""
    out = []
    n = len(panels)
    aside = [bool(v) for v in not_counted] if len(not_counted) == n and compare == "technology" else [False] * n
    techs = (len({str(t[2]).lower() for t, a in zip(who, aside) if not a}) if who and compare == "technology"
             else n - sum(aside))
    if techs < min_panels:
        unstated = [panels[i][0] for i, a in enumerate(aside) if a]
        out.append(f"The spec has {'one panel' if n == 1 else f'{n} panels'}"
                   + (f" of {'one technology' if techs == 1 else f'{techs} technologies'}" if techs != n else "")
                   + (f" (the preparation of {' and '.join(repr(u) for u in unstated)} is not stated, and beside a "
                      "panel of the same platform whose preparation is stated it adds no technology, as the catalog "
                      "survey counts them)" if unstated else "")
                   + f", and a comparison of {'technologie' if compare == 'technology' else compare}s needs at least "
                   f"{min_panels} (option --min-panels).")
    if who:
        out += technology_problems(who, compare)
    out += compare_problems(spec, compare)
    regions = regions_of(spec)
    if regions and len(regions) < min_regions:
        out.append(f"The genes name {'one region' if len(regions) == 1 else f'{len(regions)} regions'} "
                   f"({', '.join(regions)}), and a figure that combines regions needs at least {min_regions} "
                   "(option --min-regions).")
    return out + region_problems(spec, genes_per_region) + shared_gene_problems(spec, panels, unknown_ok)


def field_problems(spec, done, min_panels=MIN_PANELS):
    """What the fields read show, as sentences: a panel whose field holds no molecule of any gene, and a gene that
    has molecules in the fields of fewer than min_panels panels (its region cannot be seen on enough of them).
    done: the panel dicts of draw (label, drawn)."""
    out = []
    for p in done:
        if not any((p.get("drawn") or {}).values()):
            out.append(f"The field of '{p.get('title') or p['label']}' holds no molecule of the genes: its centre lies outside the "
                       "tissue or away from the regions; move it (overview).")
    for g in spec["genes"]:
        if any(_states_of(p).get(g["gene"]) != MEASURED for p in done):
            continue                    # said already: the gene is not measured on every panel
        empty = [p.get("title") or p["label"] for p in done if not (p.get("drawn") or {}).get(g["gene"])]
        shown = len(done) - len(empty)
        if empty and shown < min_panels:
            out.append(f"{g['gene']}{' (' + g['region'] + ')' if g.get('region') else ''} has no molecule in the "
                       f"field of {' and '.join(repr(e) for e in empty)}, so it can be seen on {shown} panel"
                       f"{'' if shown == 1 else 's'}, and a comparison needs {min_panels} (option --min-panels): move "
                       "the fields, or take the region out.")
    return out


def refusal(problems):
    """The message of a figure that is not drawn: one sentence per rule that failed, then what to do. A number
    with an option beside it is a default, and the message says so."""
    default = any("(option --" in s for s in problems)
    return ("Not drawn. " + " ".join(problems)
            + (" A number with an option beside it is a default for when the user did not say: where the user asked "
               "for this figure, give the option with their number, and the figure is a normal result." if default
               else "")
            + " Mend the spec, or report this set as having no figure in one line; "
            "--draw-anyway draws it all the same, as working material that is not a comparison.")


def pct(v, digits=0):
    """A share as '12 %'."""
    return f"{100 * v:.{digits}f} %"


def panel_warnings(shares, tissue, per_cell):
    """What a panel shows of its field, as short notes: full, nearly empty, field partly outside tissue. shares:
    {gene: share of the field its dots cover, None: all genes}; tissue: the share of the field that is tissue
    (None: not known); per_cell: molecules per tissue square."""
    out = []
    full = [(g, v) for g, v in shares.items() if g is not None and v >= FULL_SHARE]
    if full:
        g, v = max(full, key=lambda t: t[1])
        out.append(f"full ({g} covers {pct(v)} of the field)")
    elif shares.get(None, 0.0) < EMPTY_SHARE:
        out.append(f"nearly empty (the dots of all genes cover {pct(shares.get(None, 0.0), 1)} of the field)")
    if tissue is not None and tissue < TISSUE_MIN_SHARE and per_cell >= TISSUE_MIN_PER_CELL:
        out.append(f"field partly outside tissue (tissue in {pct(tissue)} of the field)")
    return out


def _states_of(info):
    """The gene states of a panel; a panel file of an earlier version has none, and gets them from its names."""
    if isinstance(info.get("states"), dict):
        return info["states"]
    return {g: (MEASURED if n else NOT_LISTED) for g, n in (info.get("names") or {}).items()}


def panel_words(spec, p):
    """What the reader must know about one panel, as clauses (the grey line and the caption use them)."""
    st = _states_of(p)
    bits = []
    for state, words in ((NOT_LISTED, "no {} on this panel"), (NO_MOLECULES, "{} listed, but no molecules in this "
                                                                "Dataset"),
                         (NO_COUNTS, "counts not available for {}")):
        gs = [g["gene"] for g in spec["genes"] if st.get(g["gene"]) == state]
        if gs:
            bits.append(words.format(", ".join(gs)))
    drawn = p.get("drawn") or {}
    gs = [g["gene"] for g in spec["genes"] if st.get(g["gene"]) == MEASURED and g["gene"] in drawn
          and not drawn[g["gene"]]]
    if gs:
        bits.append(f"no molecule of {', '.join(gs)} in the field")
    return bits


def caption_text(spec, done, problems=()):
    """The caption, as Markdown: what the reader needs first, every setting under the heading 'Settings'. done:
    one dict per panel (label, dataset, address, expansion, missing, relies_on, drawn, and, from this version on,
    states, shares, tissue_share, warnings, bin_um). problems: why the panels do not show the same genes, for a
    figure drawn all the same."""
    w, h = spec["field_um"]
    L = ["# Caption", ""]
    regions = regions_of(spec)
    if problems:
        L += [f"**Not a comparison of like with like.** {' '.join(problems)} The figure was drawn all the same "
              "(--draw-anyway). Read each panel on its own; a difference between two panels can come from the "
              "genes alone.", ""]
    compare = spec.get("compare") or "technology"
    aside = [p for p in done if p.get("technology_counted") is False]
    if compare == "technology":
        how = '1 Dataset' if len(done) == 1 else f'{len(done)} Datasets' + (
            '' if problems else f' of {len(done) - len(aside)} technologies' if aside else ', one per technology')
    else:
        said = list(dict.fromkeys(p.get(compare) or "not said" for p in spec["panels"]))
        techs = list(dict.fromkeys(p.get("technology") or "" for p in done))
        how = (f"{len(done)} panels that differ in {compare} ({', '.join(said)})"
               + (f", all of one technology ({techs[0]})" if len(techs) == 1 and techs[0] else ""))
    L += [f"**{what_it_shows(spec)}"
          f"{' (' + spec['tissue'] + ')' if spec['tissue'] and not regions else ''} in {how}.** "
          f"Every panel shows a field of {w:g} x {h:g} µm of tissue; the scale bar is {spec['scalebar_um']:g} µm. "
          "Each dot is one molecule (on a platform that reports counts per spot or square, one record with its "
          "count). A gene has the same colour and the same dot size in every panel.", ""]
    for g in spec["genes"]:
        L.append(f"- **{g['region'] + ': ' if g.get('region') else ''}{g['gene']}** "
                 f"({COLOUR_WORDS.get(g['color'], g['color'])})" + (f": {g['marks']}" if g["marks"] else ""))
    notes = []
    for p in done:
        bits = panel_words(spec, p)
        if p["relies_on"]:
            bits.append(f"shows the structure through the added marker {p['relies_on']}")
        bits += list(p.get("warnings") or [])
        if p["expansion"] != 1:
            bits.append(f"an expansion assay, drawn at the same tissue size ({p['expansion']:g}x expansion "
                        "corrected)")
        if p.get("bin_um"):
            bits.append(f"a record is one square of {p['bin_um']:g} µm, and its molecules are drawn at random "
                        "places inside the square")
        if p.get("technology_counted") is False and compare == "technology":
            bits.insert(0, "preparation not stated: not counted as a technology of its own beside the other "
                        f"panel{'s' if len(done) > 2 else ''} of {p.get('platform_chemistry') or 'its platform'}")
        if p.get("mark"):
            bits.insert(0, p["mark"])
        if bits:
            notes.append(f"- **{p.get('title') or p['label']}**: " + "; ".join(bits) + ".")
    if notes:
        L += ["", "Panel by panel:"] + notes
    L += ["", f"The fields were chosen by eye to hold the same {'regions' if regions else 'structure'}; they are "
          "not registered to each other, and "
          "two panels never show the same piece of tissue. A ratio of counts between two panels describes these "
          "two fields: it is not the sensitivity of a platform, and the figure gives no cause for a difference."
          + ("" if compare == "technology" else f" A difference between two panels can come from the {compare}, "
             "from the sample or from the place of the field: the figure shows the panels side by side, and it "
             "tests nothing.")
          + "".join(f" The panels also differ in {k} ({', '.join(v)}): a difference between two panels can come "
                    "from that too." for k, v in also_said(spec, compare)), "",
          "## Settings", "",
          f"Drawn from the Datasets' gene tiles (every molecule of the field), with no browser, at "
          f"{spec['um_per_px']:g} µm per pixel." + (" " + coarser_line(spec) if coarser_line(spec) else ""), "",
          "Genes:"]
    for g in spec["genes"]:
        L.append(f"- {g['gene']}: {g['color']}, radius {g['radius_um']:g} µm, opacity {g['opacity']:g}; {g['role']}"
                 + (f"; region: {g['region']}" if g.get("region") else "")
                 + (f" [{g['reference']}]" if g["reference"] else ""))
    L += ["", "Panels:"]
    for p in done:
        bits = [f"`{p['address']}`", f"centre {p['center'][0]:g}, {p['center'][1]:g} µm"]
        if p["rotate"] or p["flip"]:
            bits.append(f"turned {p['rotate']:g}°" + (", mirrored" if p["flip"] else ""))
        if p["expansion"] != 1:
            bits.append(f"expansion-corrected ({p['expansion']:g}x): the field is {w * p['expansion']:g} x "
                        f"{h * p['expansion']:g} in the Dataset's own coordinates")
        if p["missing"]:
            bits.append(f"not on its panel: {', '.join(p['missing'])}")
        bits.append("molecules in the field: " + ", ".join(f"{g} {n}" for g, n in p["drawn"].items()))
        sh = p.get("shares") or {}
        if "all" in sh:
            bits.append(f"dots cover {pct(sh['all'], 1)} of the field")
        if p.get("tissue_share") is not None:
            bits.append(f"tissue in {pct(p['tissue_share'])} of the field")
        L.append(f"- **{p.get('title') or p['label']}**: " + "; ".join(bits) + ".")
    L += ["", f"A panel is called full when one gene's dots cover {pct(FULL_SHARE)} of the field or more, nearly "
          f"empty when all dots together cover less than {pct(EMPTY_SHARE)}, and partly outside tissue when fewer "
          f"than {pct(TISSUE_MIN_SHARE)} of the field's squares of {TISSUE_CELL_UM:g} µm hold a molecule of any "
          "gene read.", ""]
    return "\n".join(L)


def also_said(spec, compare=None):
    """[(key, [values])] for what the panels say of themselves beside what the figure compares (condition, day,
    section), where two panels say different things: the title and the caption name it."""
    compare = compare or spec.get("compare") or "technology"
    out = []
    for key in SAID:
        if key == compare:
            continue
        said = list(dict.fromkeys(p.get(key) or "" for p in spec["panels"]))
        if len(said) > 1:
            out.append((key, [v or "not said" for v in said]))
    return out


# ---------------------------------------------------------------- the three commands

def _reader(args):
    from cartoagent_lite import molecules as M
    return M.reader(args.work, args.punkst)


def field_corners(center, field_um, expansion=1.0, rotate=0.0):
    """The four corners of a field in the Dataset's µm, in drawing order (the turn undone)."""
    w, h = (v * expansion / 2 for v in field_um)
    t = math.radians(rotate)
    return [(center[0] + sx * math.cos(t) - sy * math.sin(t), center[1] + sx * math.sin(t) + sy * math.cos(t))
            for sx, sy in ((-w, -h), (w, -h), (w, h), (-w, h))]


def sample_zoom(catalog, name, zoom=None):
    """The zoom level a whole Sample is read at: the one given, else OVERVIEW_LEVELS_UP above the deepest."""
    from cartoagent_lite import pmtiles_read
    if zoom is not None:
        return zoom
    try:
        arc = pmtiles_read.open_archive(tile_source(catalog, catalog.gene_bin(name)[1]))
    except pmtiles_read.TilesError as e:
        raise PanelsError(str(e)) from None
    return max(arc.min_zoom, arc.max_zoom - OVERVIEW_LEVELS_UP)


def sample_points(catalog, names, work, binary, zoom=None):
    """(the molecules of `names` over the whole Sample from a thinned zoom level, that level). When punkst cannot
    read a thinned level of a file, the same level is read with Python, and one line says so."""
    z = sample_zoom(catalog, names[0], zoom)
    try:
        return read_points(catalog, names, None, work, binary, zoom=z), z
    except PanelsError as e:
        if not binary:
            raise
        print(f"note: punkst did not read zoom level {z} of {catalog.address.catalog_id} "
              f"({_last_line(e)}); reading it with Python")
        return read_points(catalog, names, None, work, None, zoom=z), z


def _last_line(e):
    """The line of a tool's long message that says what went wrong, without colour codes."""
    import re
    lines = [re.sub(r"\x1b\[[0-9;]*m", "", ln).strip() for ln in str(e).splitlines() if ln.strip()]
    hit = [ln for ln in lines if "ERROR" in ln or ln.lower().startswith("error")]
    return (hit[-1] if hit else lines[0] if lines else "no message")[:200].rstrip(".")


def draw_sheet(entries, out_png, dot=None, columns=SHEET_COLUMNS, order=None):
    """Working pictures of whole Samples or boxes, one per entry, on one sheet: each under its title, with axes
    in its Dataset's µm (y downwards), and one legend of the genes for the sheet, without counts. entries:
    [{"title", "layers": [(gene, colour, x, y)] with the first on top, "extent": (x0, y0, x1, y1) or None for
    the molecules' own extent, "field": corner list or None}]. A field is drawn as a box. order: the genes in the
    order of the legend (default: as they come)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.lines import Line2D
    exts = []
    for e in entries:
        ext = e.get("extent")
        if ext is None:
            ax_ = np.concatenate([l[2] for l in e["layers"]])
            ay_ = np.concatenate([l[3] for l in e["layers"]])
            ext = [ax_.min(), ay_.min(), ax_.max(), ay_.max()]
            for cx, cy in e.get("field") or []:            # a field outside the molecules read is still shown
                ext = [min(ext[0], cx), min(ext[1], cy), max(ext[2], cx), max(ext[3], cy)]
        if ext[2] - ext[0] < 1 or ext[3] - ext[1] < 1:        # a handful of molecules on one line
            ext = (ext[0] - 1, ext[1] - 1, ext[2] + 1, ext[3] + 1)
        exts.append(tuple(ext))
    n = len(entries)
    cols = max(1, min(columns, n))
    rows = (n + cols - 1) // cols
    side = 10.0 if n == 1 else 5.0
    shapes = [max(0.35, min(1.8, (x[3] - x[1]) / (x[2] - x[0]))) for x in exts]
    if n == 1 and shapes[0] > 1:
        side = max(2.5, side / shapes[0])
    heights = [side * max(shapes[r * cols:(r + 1) * cols]) + 0.9 for r in range(rows)]   # a row is as tall as it needs
    fig, axes = plt.subplots(rows, cols, figsize=(cols * (side + 0.9), sum(heights) + 0.4), dpi=200,
                             squeeze=False, gridspec_kw={"height_ratios": heights})
    legend = {g: None for g in (order or [])}
    for ax, e, ext in zip(axes.flat, entries, exts):
        ax.set_facecolor("black")
        total = sum(len(l[2]) for l in e["layers"])
        size = dot if dot else max(0.05, min(4.0, (2.0e5 if n == 1 else 6.0e4) / max(1, total)))
        for gene, colour, x, y in reversed(e["layers"]):
            ax.scatter(x, y, s=size, c=colour, linewidths=0, rasterized=True)
        for gene, colour, _, _ in e["layers"]:
            legend[gene] = legend.get(gene) or colour
        if e.get("field"):
            xs, ys = zip(*(list(e["field"]) + [e["field"][0]]))
            ax.plot(xs, ys, color=FIELD_BOX_COLOUR, linewidth=1.4, solid_joinstyle="miter")
        ax.set_xlim(ext[0], ext[2])
        ax.set_ylim(ext[3], ext[1])            # y grows downwards, as maps.py draws a box
        ax.set_aspect("equal")
        ax.grid(color="#666666", linewidth=0.3)
        ax.tick_params(labelsize=6)
        ax.set_xlabel("x (µm, the Dataset's coordinates)", fontsize=7)
        ax.set_ylabel("y (µm)", fontsize=7)
        if e.get("title"):
            ax.set_title(e["title"], fontsize=9, loc="left")
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    handles = [Line2D([], [], marker="o", linestyle="", markersize=6, markerfacecolor=c, markeredgecolor="none",
                      label=g) for g, c in legend.items() if c]
    if any(e.get("field") for e in entries):
        handles.append(Line2D([], [], color=FIELD_BOX_COLOUR, linewidth=1.4, label="the field of the panel"))
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), fontsize=8, frameon=True,
               facecolor="#444444", labelcolor="white", bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.6 / fig.get_figheight(), 1, 1))
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor="white")
    plt.close(fig)
    return str(out_png)


def field_locations(spec, done, out_png, work, binary, opener=open_dataset, zoom=None):
    """One sheet: every panel's whole Sample (a thinned zoom level) with its field drawn as a box. Returns the
    picture's path, or None when no panel has a gene to show."""
    entries, left_out = [], []
    for pn, info in zip(spec["panels"], done):
        names = info.get("names") or {}
        have = [g for g in spec["genes"] if names.get(g["gene"]) and _states_of(info).get(g["gene"]) != NO_MOLECULES]
        if not have:
            left_out.append(f"{info['label']} (it has none of the genes)")
            continue
        try:
            pts, _ = sample_points(opener(pn["dataset"]), [names[g["gene"]] for g in have], work, binary, zoom)
        except PanelsError as e:
            left_out.append(f"{info['label']} (its whole Sample was not read: {_last_line(e)})")
            continue
        layers = [(g["gene"], g["color"], pts[names[g["gene"]]][0], pts[names[g["gene"]]][1]) for g in have]
        if not sum(len(l[2]) for l in layers):
            left_out.append(f"{info['label']} (no molecule of the genes in the thinned copy)")
            continue
        entries.append({"title": info.get("title") or info["label"], "layers": layers, "extent": None,
                        "field": field_corners(info["center"], spec["field_um"], info["expansion"], info["rotate"])})
    for ln in left_out:
        print(f"note: where the field lies is not shown for {ln}")
    if not entries:
        print(f"note: {Path(out_png).name} was not drawn: no panel has a molecule of the genes to show")
        return None
    draw_sheet(entries, out_png, order=[g["gene"] for g in spec["genes"]])
    cap = Path(out_png).with_suffix(".caption.md")
    cap.write_text(
        f"Where the fields lie: the whole Sample of each of the {len(entries)} Datasets, with the field of its "
        f"panel as a box ({spec['field_um'][0]:g} x {spec['field_um'][1]:g} µm of tissue). The Samples are drawn "
        "from a thinned copy, each at its own magnification: the picture is for checking the place, never for "
        "counts. Axes in each Dataset's own µm, y downwards."
        + (" Not shown: " + "; ".join(left_out) + "." if left_out else "") + "\n", encoding="utf-8")
    return str(out_png)


def _spec_list(args):
    v = getattr(args, "spec", None)
    return [str(x) for x in (v if isinstance(v, (list, tuple)) else [v]) if x]


def _out_dirs(specs, out_dir):
    """Where each spec's results go: beside the spec, or <out-dir> for one spec; for several specs with
    --out-dir, or several specs in one folder, each gets a folder of its own named after the spec."""
    if len(specs) == 1:
        return [Path(out_dir or Path(specs[0]).resolve().parent)]
    homes = [Path(sp).resolve().parent for sp in specs]
    names = [h.name for h in homes] if len(set(h.name for h in homes)) == len(homes) else \
        [Path(sp).name.split(".")[0] for sp in specs]
    if len(set(names)) < len(names):
        names = [f"{n}-{i + 1}" for i, n in enumerate(names)]
    if out_dir:
        return [Path(out_dir) / safe_name(n) for n in names]
    return [h if homes.count(h) == 1 else h / safe_name(Path(sp).name.split(".")[0]) for h, sp in zip(homes, specs)]


SPEC_IN_ERRORS = False      # True while several specs with --step run as one command each: errors name the spec


def not_drawn_line(failed, total):
    """The closing sentence of a call with several specs of which some gave no figure."""
    return (f"{len(failed)} of the {total} specs gave no figure ({', '.join(failed)}); the reason of each is in the "
            "lines above. Report each such set as having no figure, in one line of the notes.")


def step_of_other_command(spec_path):
    """The log line of the step whose numbered folder holds the spec, when a command other than draw made that
    step (the gene table's step, say); None otherwise. A draw run there with no --out-dir and no --step would be
    filed as that step again, under its title and as its working material."""
    try:
        from cartoagent_lite import session_log as SL
        folder = Path(spec_path).resolve().parent
        root = SL.log_folder(folder)
        found = SL._step_again(folder, root) if root is not None else None
    except Exception:       # noqa: BLE001 - an older log, or none: nothing to say
        return None
    if not found or found.get("command") == "draw":
        return None
    return dict(found, root=str(root))


def run_draw(args, opener=open_dataset, binary=None):
    specs = _spec_list(args)
    if not specs:
        raise PanelsError("Give the spec with --spec panels.yaml.")
    if len(specs) > 1 and args.only:
        raise PanelsError("--only draws one panel of one spec again; give one spec with it.")
    if not args.out_dir and getattr(args, "session_step", None) is None:
        for sp in specs:
            other = step_of_other_command(sp)
            if other:
                root = os.path.relpath(other["root"])
                root = other["root"] if root.startswith("..") else root
                raise PanelsError(
                    f"{sp} lies in the folder of step {other['step']} ({other.get('title') or other.get('command')}), "
                    "so the figure would be filed there as part of that step: give --out-dir "
                    f"{root} --step figure to make the figure a step of its own, or --out-dir with the folder of the "
                    "step that holds the figure to draw it again there.")
    if not any(os.path.isfile(sp) for sp in specs):     # say so before punkst is looked for or downloaded
        raise PanelsError(f"The spec {specs[0]} was not found.")
    if binary is None:
        binary = _reader(args)
    outs = _out_dirs(specs, args.out_dir)
    drawn, addresses, failed = [], [], []
    for sp, out_dir in zip(specs, outs):
        try:
            spec, done, problems = draw_spec(sp, out_dir, args, opener, binary)
        except PanelsError as e:
            if len(specs) == 1:
                if SPEC_IN_ERRORS:
                    raise PanelsError(f"{sp}: {e}") from None
                raise
            failed.append(sp)
            sys.stdout.flush()
            print(f"error: {sp}: {e}", file=sys.stderr)
            continue
        drawn.append((spec, done, problems))
        addresses += [p["address"] for p in done if p["address"] not in addresses]
    STEP_ROLES["draw"] = "result"
    if drawn:
        TITLES["draw"] = draw_title(*drawn[0]) if len(drawn) == 1 else \
            f"{len(drawn)} figures: " + "; ".join(draw_title(*d, short=True) for d in drawn)
        if all(d[2] for d in drawn):        # drawn with --draw-anyway only: working material, not a main figure
            STEP_ROLES["draw"] = "working"
        args.datasets = addresses                    # the session log reads the Datasets of a run from here
        # a figure drawn again into its step's folder (a region taken out, a field moved) is titled by what it
        # shows now, not by the title the step had: the session log keeps a step's earlier title and role for a
        # run into its folder unless the run gives its own (--title, --role wins when given)
        if getattr(args, "session_title", None) is None:
            args.session_title = TITLES["draw"]
        if getattr(args, "session_role", None) is None:
            args.session_role = STEP_ROLES["draw"]
        if getattr(args, "session_step", None) is None:
            args.out_dir = str(outs[0] if len(outs) == 1 else Path(os.path.commonpath([str(o.resolve()) for o in outs])))
        tell_log(addresses, TITLES["draw"], STEP_ROLES["draw"])
    if failed:
        raise PanelsError(not_drawn_line(failed, len(specs)))
    return 0


def draw_title(spec, done, problems=(), short=False):
    """The default title of a draw step: "<tissue>: <region>, <region> on N technologies" (for a spec without
    regions: "<structure> on N technologies"), or, for a figure drawn with --draw-anyway, one that says it is not
    a comparison."""
    what = what_it_shows(spec, short)
    n = len(done)
    if short:                       # one of several figures in the title of one step
        return what + (" (not a comparison)" if problems else "")
    if problems:
        return f"{what}: {n} panel{'' if n == 1 else 's'}, not a comparison (drawn anyway)"
    compare = spec.get("compare") or "technology"
    if compare != "technology":
        said = list(dict.fromkeys(p.get(compare) or "" for p in spec["panels"]))
        return f"{what}: {n} panels by {compare} ({', '.join(s for s in said if s)})"
    t = n - sum(1 for p in done if p.get("technology_counted") is False)    # as the catalog survey counts them
    return (f"{what} on {t} technolog{'y' if t == 1 else 'ies'}" + (f" ({n} panels)" if t != n else "")
            + "".join(f" ({k}: {', '.join(v)})" for k, v in also_said(spec, compare)))


def tell_log(datasets, title, role=None):
    """Tell the session log the Datasets this run read, the title built from what it did and, for draw, whether
    the step is a result or working material, where the log has the functions for it (session_log.add_datasets,
    set_title, set_role); a log without them reads the same from the run's options, from TITLES and from
    STEP_ROLES, which the callers also set."""
    try:
        from cartoagent_lite import session_log
        told = [("add_datasets", list(datasets)), ("set_title", title)] + ([("set_role", role)] if role else [])
        for name, value in told:
            fn = getattr(session_log, name, None)
            if callable(fn):
                fn(value)
    except Exception:       # noqa: BLE001 - the log never fails a run
        pass


FIGURE_FILES = ("figure.png", "figure_preview.png", "figure.caption.md", "coverage.tsv", "settings.json",
                "field_locations.png", "field_locations.caption.md", "figure.spec.yaml",
                "figure.spec.json", SURVEY_COPY)    # what draw writes beside the panels


def remove_old_figure(out_dir):
    """The figure an earlier draw left in out_dir, removed with its panels (a spec that is now refused must not
    leave a figure that looks like its comparison). Only a folder whose settings.json says draw wrote it. Returns
    the names."""
    out_dir = Path(out_dir)
    try:
        old = json.loads((out_dir / "settings.json").read_text(encoding="utf-8"))
        made_by = old.get("made_by", "")
        tags = [str(pn.get("tag") or "") for pn in old.get("panels") or [] if isinstance(pn, dict)]
    except (OSError, ValueError, AttributeError):
        return []
    if "platform_panels.py draw" not in str(made_by):
        return []
    gone = []
    for name in list(FIGURE_FILES) + [f"out/{t}{ext}" for t in tags if t and "/" not in t for ext in (".png", ".json")]:
        try:
            (out_dir / name).unlink()
            gone.append(name)
        except OSError:
            pass
    return gone


def _refuse(problems, out_dir):
    gone = remove_old_figure(out_dir)
    if gone:
        print(f"note: the figure an earlier run drew in {out_dir} was removed ({', '.join(gone)}), because the spec "
              "as it is now gives no figure")
    raise PanelsError(refusal(problems))


def figure_limits(args, compare="technology"):
    """The numbers of a figure, from the options or their defaults: at least min_panels panels (default 3
    technologies; 2 for a figure that compares conditions, days or sections), at least min_regions regions (for a
    spec whose genes name regions), at most max_genes genes, at most genes_per_region genes for one region."""
    out = {}
    for key, default in (("min_panels", MIN_PANELS_BY.get(compare, MIN_PANELS)), ("min_regions", MIN_REGIONS),
                         ("max_genes", MAX_GENES), ("genes_per_region", GENES_PER_REGION)):
        v = getattr(args, key, None)
        out[key] = default if v is None else int(v)
        if out[key] < 1:
            raise PanelsError(f"--{key.replace('_', '-')} must be 1 or more.")
    return out


def stated_limits(args):
    """The numbers of a figure that an option of this run gave (the others are defaults)."""
    return [k for k in ("min_panels", "min_regions", "max_genes", "genes_per_region")
            if getattr(args, k, None) is not None]


def rules_in_use(limits, compare="technology", compare_from="default", survey_file="", stated=()):
    """What a run applied, each with where it came from, for the line a command prints and for settings.json:
    [{"rule": words, "option": how to state another, "from": "default" or who stated it}]. "default" means that
    nobody stated a value, so the value of this script was taken."""
    one = limits["min_panels"] == 1
    unit = (("technology" if one else "technologies") if compare == "technology" else
            f"panel{'' if one else 's'} that differ{'s' if one else ''} in {compare}")
    rows = [("min_panels", f"at least {limits['min_panels']} {unit}", "--min-panels N"),
            ("min_regions", f"at least {limits['min_regions']} region{'' if limits['min_regions'] == 1 else 's'}",
             "--min-regions N"),
            ("max_genes", f"at most {limits['max_genes']} gene{'' if limits['max_genes'] == 1 else 's'}",
             "--max-genes N")]
    out = [{"rule": words, "option": opt, "from": "the option" if key in stated else "default"}
           for key, words, opt in rows]
    out.append({"rule": "one panel per technology" if compare == "technology" else
                f"the panels differ in {compare}; two may be of one technology",
                "option": "--compare condition | day | section, or compare: in the spec", "from": compare_from})
    out.append({"rule": "technologies are named by " + (f"the survey settings file {survey_file}" if survey_file else
                                                         "the survey's own settings file, data/catalog_survey.yaml"),
                "option": "--survey-settings FILE, or survey_settings: in the spec",
                "from": "a settings file that was given" if survey_file else "default"})
    per = limits.get("genes_per_region", GENES_PER_REGION)
    out.append({"rule": "one gene per region" if per == 1 else f"at most {per} genes per region",
                "option": "--genes-per-region N", "from": "the option" if "genes_per_region" in stated else "default"})
    return out


def preparation_rule(naming, survey_file, panels):
    """The rule that left panels out of the count of technologies, for settings.json and the notes: a Dataset
    whose preparation is not stated adds no technology beside Datasets of its platform whose preparation is."""
    return {"rule": "a Dataset whose preparation is not stated stays in the figure and adds no technology beside "
                    f"Datasets of its platform whose preparation is stated ({', '.join(panels)})",
            "option": "the panel's technology: in the spec, or unstated_preparation_counts: true under technology "
                      "in a copy of the survey's settings file, given with --survey-settings",
            "from": "a settings file that was given" if survey_file else "default"}


def rules_line(rules):
    """One line for the run: the defaults that were applied because no other value was stated, with the option
    that states another, and the values that were stated."""
    d = [f"{r['rule']} ({r['option']})" for r in rules if r["from"] == "default"]
    s = [f"{r['rule']} (from {r['from']})" for r in rules if r["from"] != "default"]
    return ("defaults applied, since no other value was stated: " + ("; ".join(d) if d else "none")
            + (". Stated: " + "; ".join(s) if s else "") + ".")


_SURVEY_SETTINGS = {}


def survey_settings(path=None):
    """The settings of the catalog survey that name the technologies: the survey's own file, or the one a user's
    survey was run with (its keys in place of the same keys there)."""
    from cartoagent_lite import catalog_survey as CS
    key = str(Path(path).resolve()) if path else ""
    if key not in _SURVEY_SETTINGS:
        try:
            _SURVEY_SETTINGS[key] = CS.load_settings(path or None)
        except CS.SurveyError as e:
            raise PanelsError(str(e)) from None
    return _SURVEY_SETTINGS[key]


def spec_survey_file(spec_path, spec, args):
    """The survey settings file of a draw: the option --survey-settings, else the spec's survey_settings (a path
    beside the spec unless it is a full path), else ''. A spec that draw copied beside its figure (figure.spec.yaml
    or .json) has the settings file of that draw beside it (figure.survey_settings.yaml): it is used when the
    file the spec names is not there, or when the spec names none."""
    given = getattr(args, "survey_settings", None)
    if given:
        return str(given)
    folder = Path(spec_path).resolve().parent
    copy = folder / SURVEY_COPY if Path(spec_path).name.startswith("figure.spec.") else None
    if spec.get("survey_settings"):
        p = Path(spec["survey_settings"])
        p = p if p.is_absolute() else folder / p
        return str(copy if copy and copy.is_file() and not p.is_file() else p)
    return str(copy) if copy and copy.is_file() else ""


def draw_spec(spec_path, out_dir, args, opener, binary):
    """Draw the figure of one spec into out_dir. Returns (the spec, one dict per panel, the problems of a figure
    drawn with --draw-anyway). A figure that is not drawn writes nothing: the panels are kept in memory until
    the last check has passed."""
    from PIL import Image
    from cartoagent_lite import maps as M
    spec = load_spec(spec_path, figure_limits(args)["max_genes"], compare=getattr(args, "compare", None))
    compare = spec["compare"]
    limits = figure_limits(args, compare)
    survey_file = spec_survey_file(spec_path, spec, args)
    naming = survey_settings(survey_file) if survey_file else None
    rules = rules_in_use(limits, compare, spec["compare_from"], survey_file, stated_limits(args))
    print(rules_line(rules))
    asked = getattr(args, "compare", None)
    if asked and asked != compare:
        print(f"note: the spec says compare: {compare}, and that is used; the option --compare {asked} is not "
              "(to change what the panels differ in, change the key in the spec)")
    if compare == "technology":
        for key in SAID:
            said = list(dict.fromkeys(p[key] for p in spec["panels"] if p[key]))
            if said:
                print(f"note: the panels say their {key} ({', '.join(said)}), and the spec does not say compare: "
                      f"{key}: the figure is checked as a comparison of technologies, one panel per technology, "
                      f"and each panel's label says its {key}. Write compare: {key} in the spec where the panels "
                      f"are meant to differ in {key}")
    out_dir = Path(out_dir)
    anyway = bool(getattr(args, "draw_anyway", False))
    only = {safe_name(t) for t in (args.only or []) if t.strip()}
    unknown = only - {p["tag"] for p in spec["panels"]}
    if unknown:
        raise PanelsError(f"--only names a panel the spec does not have ({sorted(unknown)[0]}); the panels are "
                          f"{', '.join(p['tag'] for p in spec['panels'])}.")
    size = tuple(int(round(v / spec["um_per_px"])) for v in spec["field_um"])
    margin = max(g["radius_um"] for g in spec["genes"]) + spec["um_per_px"]
    max_pixels = max_pixels_of(args)
    # 1. what every Dataset has of the genes, before any field is read
    plan = []
    for pn in spec["panels"]:
        png = out_dir / "out" / f"{pn['tag']}.png"
        side = out_dir / "out" / f"{pn['tag']}.json"
        if only and pn["tag"] not in only and png.exists() and side.exists():
            info = json.loads(side.read_text())
            info.update({k: pn[k] for k in ("title", "mark") + SAID})   # the spec as it is now
            plan.append({"pn": pn, "kept": info, "states": _states_of(info),
                         "parts": None if pn["technology"] or not info.get("platform_chemistry") else
                         (info["platform_chemistry"], info.get("preparation") or ""),
                         "who": (pn["title"], info.get("dataset") or pn["dataset"],
                                 pn["technology"] or info.get("technology") or info.get("dataset") or pn["dataset"],
                                 pn["center"])})
            continue
        catalog = opener(pn["dataset"])
        counts = dataset_counts(catalog)
        found = match_genes([g["gene"] for g in spec["genes"]], counts)
        row = index_row(catalog) if opener is open_dataset else {}
        tech = pn["technology"] or technology_name(catalog, row, naming)
        plan.append({"pn": pn, "kept": None, "catalog": catalog, "counts": counts, "found": found, "png": png,
                     "parts": None if pn["technology"] else technology_parts(catalog, row, naming),
                     "side": side, "states": panel_states(spec, found, counts), "row": row,
                     "who": (pn["title"], catalog.address.catalog_id, tech, pn["center"])})
    who = [q["who"] for q in plan]
    # a panel whose preparation is not stated, beside panels of its platform whose preparation is: it stays, and
    # adds no technology (as the catalog survey counts them)
    aside = panels_not_counted([q["parts"] for q in plan], naming) if compare == "technology" else [False] * len(plan)
    if any(aside):
        names = [q["pn"]["title"] for q, a in zip(plan, aside) if a]
        rules.append(preparation_rule(naming, survey_file, names))
        print(f"note: the preparation of {', '.join(repr(x) for x in names)} is not stated. "
              f"{'It stays' if len(names) == 1 else 'They stay'} in the figure and add{'s' if len(names) == 1 else ''} "
              "no technology beside the panels of the same platform whose preparation is stated, as the catalog "
              "survey counts them. Where the preparation is known, write the panel's technology: in the spec")
    problems = figure_problems(spec, [(q["pn"]["title"], q["states"]) for q in plan], True,
                               limits["min_panels"], limits["min_regions"], who, compare, aside,
                               limits["genes_per_region"])
    if problems and not anyway:
        _refuse(problems, out_dir)
    # 2. the panels, in memory
    done, pictures = [], []
    for q, apart in zip(plan, aside):
        pn = q["pn"]
        if q["kept"] is not None:
            q["kept"]["technology_counted"] = not apart
            done.append(q["kept"])
            continue
        catalog, counts, found, png, row = q["catalog"], q["counts"], q["found"], q["png"], q["row"]
        e, e_src = expansion_factor(catalog.address.catalog_id, row.get("platform"), pn["expansion"])
        have = [dict(g, name=found[g["gene"]]) for g in spec["genes"]
                if found[g["gene"]] and q["states"][g["gene"]] != NO_MOLECULES]
        box = read_box(field_box(pn["center"], spec["field_um"], e, pn["rotate"], margin))
        every = []
        pts = read_points(catalog, [g["name"] for g in have], box, args.work, binary, everything=every) if have else {}
        tissue = per_cell = None
        step = pn["bin_um"]
        if every:
            import numpy as np
            ax_, ay_ = (np.concatenate([t[i] for t in every]) for i in (0, 1))
            tissue, per_cell = tissue_share(ax_, ay_, pn["center"], size, spec["um_per_px"], e, pn["rotate"],
                                            pn["flip"])
            if step is None:
                step = lattice_step(ax_, ay_)
                step = step if step / e >= LATTICE_MIN_UM else 0.0
        shares = {}
        img, drawn = render(pts, have, pn["center"], size, spec["um_per_px"], e, pn["rotate"], pn["flip"],
                            shares=shares, bin_units=step or 0.0)
        pictures.append((img, png, q["side"]))
        states = panel_states(spec, found, counts, drawn)
        present = {g: st == MEASURED for g, st in states.items()}
        warns = panel_warnings(shares, tissue, per_cell or 0.0)
        info = {"label": pn["label"], "title": pn["title"], "mark": pn["mark"], "condition": pn["condition"],
                "day": pn["day"], "section": pn["section"], "tag": pn["tag"], "dataset": catalog.address.catalog_id,
                "address": catalog.address.address, "platform": str(row.get("platform") or ""),
                "technology": q["who"][2], "platform_chemistry": (q["parts"] or ("", ""))[0],
                "preparation": (q["parts"] or ("", ""))[1], "technology_counted": not apart,
                "center": pn["center"], "rotate": pn["rotate"], "flip": pn["flip"], "expansion": e,
                "expansion_source": e_src, "box_read": [round(v, 2) for v in box], "size_px": list(size),
                "names": found, "molecules_in_dataset": {g: int(counts.get(n) or 0) if n else 0
                                                         for g, n in found.items()},
                "missing": [g for g, n in found.items() if not n], "states": states, "drawn": drawn,
                "shares": {("all" if g is None else g): round(v, 4) for g, v in shares.items()},
                "tissue_share": None if tissue is None else round(tissue, 4),
                "molecules_per_tissue_square": None if per_cell is None else round(per_cell, 1),
                "bin_um": step or 0.0, "warnings": warns,
                "relies_on": relies_on(pn, spec, present), "png": str(png)}
        words = panel_words(spec, info)
        print(f"panel {pn['tag']}: " + ", ".join(f"{g} {n}" for g, n in drawn.items())
              + (f"; dots cover {pct(shares.get(None, 0.0), 1)} of the field" if have else "")
              + (f", tissue {pct(tissue)}" if tissue is not None else "")
              + ("; " + "; ".join(words) if words else ""))
        for wn in warns:
            print(f"  warning, panel {pn['tag']}: {wn}")
        if step:
            print(f"  panel {pn['tag']}: its records are squares of {step:g} µm; the molecules of a square are "
                  "drawn at random places inside it")
        done.append(info)
    # 3. the same check once more, now that the fields were read (a gene without counts is known by then)
    problems = figure_problems(spec, [(p.get("title") or p["label"], _states_of(p)) for p in done], False,
                               limits["min_panels"], limits["min_regions"], who, compare, aside,
                               limits["genes_per_region"])
    problems += field_problems(spec, done, limits["min_panels"])
    if problems and not anyway:
        _refuse(problems, out_dir)
    # 4. the panels written, each with its scale bar (in tissue µm; that an expansion assay was corrected is said
    # in the caption, not in the picture)
    (out_dir / "out").mkdir(parents=True, exist_ok=True)
    for (img, png, side), info in zip(pictures, [d for q, d in zip(plan, done) if q["kept"] is None]):
        Image.fromarray(img).save(png)
        M.add_scalebar(png, _Scale(spec["um_per_px"]), spec["scalebar_um"], box=True)
        side.write_text(json.dumps(info, indent=1))
    if problems:
        print("warning: this figure is not a comparison of like with like. " + " ".join(problems)
              + " (Drawn with --draw-anyway; the caption begins by saying so.)")
    figure_panels, cov_rows = [], []
    for info in done:
        figure_panels.append({"png": info["png"], "label": info.get("title") or info["label"],
                              "note": "; ".join(panel_words(spec, info))})
        states, sh = _states_of(info), info.get("shares") or {}
        for g in spec["genes"]:
            name = info["names"].get(g["gene"])
            cov_rows.append({"panel": info.get("title") or info["label"], "dataset": info["dataset"], "gene": g["gene"], "role": g["role"],
                             "on_panel": "yes" if name else "no", "name_in_dataset": name or "",
                             "molecules_in_dataset": info["molecules_in_dataset"].get(g["gene"], 0),
                             "molecules_in_field": info["drawn"].get(g["gene"], 0),
                             "relies_on": "yes" if info["relies_on"] == g["gene"] else "",
                             "state": states.get(g["gene"], ""),
                             "field_share_dots": f"{sh[g['gene']]:.4f}" if g["gene"] in sh else "",
                             "field_share_tissue": "" if info.get("tissue_share") is None
                             else f"{info['tissue_share']:.4f}",
                             "panel_notes": "; ".join(w.split(" (")[0] for w in info.get("warnings") or []),
                             "region": g.get("region", "")})
    fig, preview = assemble(spec, figure_panels, out_dir / "figure.png", max_pixels)
    if coarser_line(spec):
        print("note: " + coarser_line(spec) + " --max-megapixels 0 makes the grid at the full size")
    _tsv(out_dir / "coverage.tsv", COVERAGE, cov_rows)
    (out_dir / "figure.caption.md").write_text(caption_text(spec, done, problems), encoding="utf-8")
    settings = {"made_by": "cartoagent-lite platform_panels.py draw", "date": datetime.date.today().isoformat(),
                "spec": str(spec_path), "reader": "punkst" if binary else "Python", "max_genes": limits["max_genes"],
                "min_panels": limits["min_panels"], "min_regions": limits["min_regions"],
                "genes_per_region": limits["genes_per_region"],
                "technologies": len(done) - sum(aside) if compare == "technology" else None,
                "regions": regions_of(spec), "compare": compare, "survey_settings": survey_file,
                "columns": spec.get("columns_used"), "figure": spec.get("figure_made"), "rules": rules,
                "defaults": dict(DEFAULTS, columns="chosen from the number of panels"), "settings": spec,
                "panels": done,
                "not_a_comparison": list(problems), "draw_anyway": anyway,
                "panel_notes": {"dot_shows": DOT_SHOWS, "full_share": FULL_SHARE, "empty_share": EMPTY_SHARE,
                                "tissue_cell_um": TISSUE_CELL_UM, "tissue_min_share": TISSUE_MIN_SHARE,
                                "tissue_min_per_cell": TISSUE_MIN_PER_CELL, "lattice_min_um": LATTICE_MIN_UM,
                                "lattice_seed": LATTICE_SEED}}
    (out_dir / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
    made = [fig, preview, out_dir / "coverage.tsv", out_dir / "figure.caption.md", out_dir / "settings.json"]
    made += keep_spec(spec_path, out_dir, survey_file)
    if not getattr(args, "no_field_picture", False):
        try:
            where = field_locations(spec, done, out_dir / "field_locations.png", args.work, binary, opener)
            if where:
                made += [where, str(Path(where).with_suffix(".caption.md"))]
        except Exception as e:      # noqa: BLE001 - the figure is there; a read that fails for this working
            #                         picture (a network time-out, say) is not worth a failed run
            print(f"note: the picture of where the fields lie was not drawn ({_last_line(e)}); the figure is "
                  "complete. Run the same command again to add it: nothing of the fields is read again")
    for f in made:
        print(f)
    return spec, done, problems


def keep_spec(spec_path, out_dir, survey_file=""):
    """A copy of the spec beside the figure (figure.spec.yaml or .json) when the spec lies outside the figure's
    folder: the results folder, and so its ZIP, then hold the spec the figure was drawn from. The survey settings
    file of the draw is copied with it (figure.survey_settings.yaml), so that the copy can be drawn again as it
    is. Returns the paths written ([] when the spec is in the folder already)."""
    import shutil
    src = Path(spec_path).resolve()
    if Path(out_dir).resolve() in src.parents:
        return []
    dst = Path(out_dir) / f"figure.spec{'.json' if src.suffix.lower() == '.json' else '.yaml'}"
    shutil.copyfile(src, dst)
    made = [str(dst)]
    beside = Path(out_dir) / SURVEY_COPY
    if survey_file and os.path.isfile(survey_file):
        if not (beside.exists() and os.path.samefile(survey_file, beside)):
            shutil.copyfile(survey_file, beside)
        made.append(str(beside))
    elif beside.exists():       # the copy of an earlier draw: this figure was named without it
        beside.unlink()
    return made


def _tsv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r[c]) for c in cols) + "\n")


def selection_text(tissue, rows_by_dataset, genes, table, region_of=None):
    region_of = region_of or {}
    L = [f"# Selection: {tissue or '<tissue>'}, the same regions in every platform", "",
         f"Started by platform_panels.py on {datetime.date.today().isoformat()}. The script wrote the tables; the "
         "choices and their reasons are for you to write.", "",
         "<!-- For the agent: fill in the lines in angle brackets; this line is not shown on the summary page. -->",
         "",
         "## Datasets considered", "",
         "| Dataset | Platform | Organism | Disease | Genes | Molecules | Expansion | Address |",
         "|---|---|---|---|---|---|---|---|"]
    for cat, row, e in rows_by_dataset:
        first = next(r for r in table if r["dataset"] == cat.address.catalog_id)
        L.append(f"| {first['dataset']} | {first['platform'] or '?'} | {first['organism'] or '?'} | "
                 f"{first['disease'] or '?'} | {first['n_genes']} | {first['n_molecules']} | {e:g} | "
                 f"`{cat.address.address}` |")
    L += ["", "## One Dataset per technology, and why", "",
          "| Technology | Dataset chosen | Others not used | Reason |", "|---|---|---|---|",
          "| <technology> | <dataset> | <datasets> | <same region, structure whole, normal sample ...> |", "",
          "## The regions", "", "<which neighbouring regions the field holds, how large they are together, and "
          "the reference they are known from>", "",
          "## Genes", "", "| Gene | Region it marks | Role (main, context) | Reference | Why it was chosen |",
          "|---|---|---|---|---|"]
    L += [f"| {g} | {region_of.get(g) or '<region>'} | <role> | <reference> | <reason> |" for g in genes]
    L += ["", "Molecules of each candidate gene per Dataset: `gene_table.tsv`. A gene that is not on a panel has "
          "no molecules there.", "", "## Fields", "",
          "| Panel | Centre (µm) | Turn, flip | What the field holds |", "|---|---|---|---|",
          "| <label> | <x, y> | <0, no> | <the regions, cut the same way as in the other panels> |", "",
          "## Checks", "", "- <each section is the tissue its label says: top genes, overview>",
          "- <Datasets left out because they lack a gene, each by name>",
          "- <after drawing, per panel and region: seen yes, no or cannot tell>", ""]
    return "\n".join(L)


LABEL_WORDS = ("organism", "disease")   # added to the panel labels of a new spec when they differ within the set


def technology_name(cat, row, naming=None):
    """The technology of a Dataset as the catalog survey names it (platform, chemistry, preparation: "CosMx-SMI
    1k FFPE"). naming: the settings of the user's survey (survey_settings(file)), so that a panel is named as that
    survey named it; without it the survey's own settings file (data/catalog_survey.yaml). The platform alone
    where the settings cannot be read, and the Dataset id where the index gives no platform."""
    platform = " ".join(str(row.get("platform") or "").split())
    if not platform:
        return cat.address.catalog_id
    try:
        from cartoagent_lite import catalog_survey as CS
        N = row.get("N") if isinstance(row.get("N"), dict) else {}
        return CS.technology_name(platform, row.get("name"), cat.address.catalog_id, N.get("n_genes"),
                                  naming) or platform
    except Exception:       # noqa: BLE001 - the label is a start the user edits; the platform will do
        return platform


def technology_parts(cat, row, naming=None):
    """(platform with chemistry, preparation) of a Dataset as the catalog survey reads them, the preparation ''
    when the Dataset's name and id do not state it. None where the index gives no platform or the settings cannot
    be read: such a Dataset is a technology of its own."""
    platform = " ".join(str(row.get("platform") or "").split())
    if not platform:
        return None
    try:
        from cartoagent_lite import catalog_survey as CS
        N = row.get("N") if isinstance(row.get("N"), dict) else {}
        try:
            n = int(float(N.get("n_genes") or 0))
        except (TypeError, ValueError):
            n = 0
        _, pc, prep = CS.technology(platform, row.get("name"), cat.address.catalog_id, n,
                                    naming if isinstance(naming, dict) else survey_settings())
        return (pc or platform, prep or "")
    except Exception:       # noqa: BLE001 - as technology_name: the platform alone will do
        return None


def panels_not_counted(parts, naming=None):
    """One value per Dataset: true when its preparation is not stated and another Dataset of the list is of the
    same platform and chemistry with a stated preparation. The catalog survey counts technologies so (its setting
    technology.unstated_preparation_counts is false): such a Dataset may be of the same technology as the other.
    parts: [technology_parts or None]. With the setting true in the user's settings file, none."""
    try:
        S = naming if isinstance(naming, dict) else survey_settings()
        if bool((S.get("technology") or {}).get("unstated_preparation_counts")):
            return [False] * len(parts)
    except Exception:       # noqa: BLE001 - settings that cannot be read: every Dataset counts
        return [False] * len(parts)
    stated = {pc.lower() for pc, prep in (x for x in parts if x) if prep}
    return [bool(x) and not x[1] and x[0].lower() in stated for x in parts]


def panel_labels(rows_by_dataset, naming=None, compare="technology"):
    """The label of each panel in a new spec: the technology (technology_name), followed by the organism and the
    disease where these differ between the Datasets of the set, so that a reader sees it under every panel. Two
    panels that would still get one label get their Dataset id after it, so that draw accepts the spec. In a
    spec that compares conditions the disease is not in the label: it is the panel's `condition:`."""
    def word(row, key):
        return " ".join(str(row.get(key) or "").split())
    differ = [k for k in LABEL_WORDS if len({word(r, k).lower() for _, r, _ in rows_by_dataset}) > 1
              and not (k == "disease" and compare == "condition")]
    labels = [", ".join([technology_name(cat, row, naming)] + [word(row, k) or f"{k} not given" for k in differ])
              for cat, row, _ in rows_by_dataset]
    tags = [safe_name(t + (" " + word(row, "disease") if compare == "condition" else ""))
            for t, (_, row, _) in zip(labels, rows_by_dataset)]
    return [f"{t}, {cat.address.catalog_id}" if tags.count(tag) > 1 else t
            for t, tag, (cat, _, _) in zip(labels, tags, rows_by_dataset)]


def spec_text(tissue, rows_by_dataset, genes, region_of=None, left_out=(), max_genes=MAX_GENES,
              compare="technology", survey_file="", naming=None, marks=None):
    """The started spec. region_of: {gene: the region it marks}, for genes chosen by region; left_out: [(Dataset
    address, why)], the Datasets that get no panel, each named in a comment line. compare: condition or day
    writes the key and, for every panel, its condition (the disease the index gives) or its day (to fill in);
    section writes the key and `section: TODO`. survey_file: the name of the survey settings file beside the
    spec, written as survey_settings. marks: {Dataset address: a mark for its panel}."""
    from cartoagent_lite import miniyaml
    region_of = region_of or {}
    gone = {a for a, _ in left_out}
    L = ["# Spec of platform_panels.py draw. Fill in the lines marked TODO, then run draw.",
         f"tissue: {miniyaml.dump(tissue or 'TODO').strip()}"]
    if not region_of:
        L.append("structure: TODO")
    L += ["field_um: [1500, 1000]     # TODO: one size for every panel, large enough to hold "
          + ("all the regions" if region_of else "the structure whole"),
          f"um_per_px: {DEFAULTS['um_per_px']:g}"]
    if compare != "technology":
        L.append(f"compare: {compare}        # the panels differ in {compare}; two may be of one technology")
    if survey_file:
        L.append(f"survey_settings: {miniyaml.dump(survey_file).strip()}     # the technologies are named as this "
                 "survey named them")
    L.append("genes:")
    for i, g in enumerate(genes[:max_genes]):
        c = f"\"{COLOURS[i]}\"" if i < len(COLOURS) else \
            f"{TODO}         # TODO: a colour of its own, \"#rrggbb\", told apart from the others at a glance"
        L += [f"  - gene: {g}", f"    color: {c}", f"    radius_um: {DEFAULTS['radius_um']:g}",
              f"    opacity: {DEFAULTS['opacity']:g}", "    role: main"]
        if region_of.get(g):
            L.append(f"    region: {miniyaml.dump(region_of[g]).strip()}")
        L += ["    marks: TODO", "    reference: TODO"]
    L.append("panels:")
    stay = [r for r in rows_by_dataset if r[0].address.address not in gone]
    for (cat, row, e), label in zip(stay, panel_labels(stay, naming, compare)):
        L += [f"  - label: {miniyaml.dump(label).strip()}",
              f"    dataset: {cat.address.address}"]
        if compare == "condition":
            said = " ".join(str(row.get("disease") or "").split())
            L.append(f"    condition: {miniyaml.dump(said).strip() if said else TODO + '      # TODO: normal, or the disease'}")
        elif compare == "day":
            L.append(f"    day: {TODO}                # TODO: the day or stage of this section, such as E12.5")
        elif compare == "section":
            L.append(f"    section: {TODO}            # TODO: which section this is, such as \"section 1\" or the donor")
        if (marks or {}).get(cat.address.address):
            L.append(f"    mark: {miniyaml.dump(marks[cat.address.address]).strip()}")
        L += [
              "    center: [0, 0]          # TODO: the field's centre in this Dataset's µm (see overview)",
              "    rotate: 0", "    flip: false"]
        if e != 1:
            L.append(f"    expansion: {e:g}")
    for address, why in left_out:
        L.append(f"# no panel: {address} ({why})")
    return "\n".join(L) + "\n"


def parse_regions(text):
    """{region: [genes]} of --regions "dentate gyrus=Prox1,Calb1; CA1=Wfs1,Fibcd1", in the order given."""
    out = {}
    for part in str(text or "").split(";"):
        if not part.strip():
            continue
        name, eq, genes = part.partition("=")
        name = " ".join(name.split())
        genes = list(dict.fromkeys(g.strip() for g in genes.split(",") if g.strip()))
        if not eq or not name or not genes:
            raise PanelsError("--regions is a list of 'region=GENE,GENE' separated by ';', such as \"dentate "
                              f"gyrus=Prox1,Calb1; CA1=Wfs1,Fibcd1\"; this part is not read: '{part.strip()}'.")
        if len(name) > REGION_MAX_CHARS:
            raise PanelsError(f"The region '{name}' has {len(name)} characters; give a short name of at most "
                              f"{REGION_MAX_CHARS}, as it is written into the legend.")
        twice = next((n for n in out if n.lower() == name.lower()), None)
        if twice is not None:
            raise PanelsError(f"--regions names the region '{name}' twice"
                              + (f" ('{twice}' and '{name}' differ only in capitals)" if twice != name else "")
                              + "; give each region its genes in one group.")
        out[name] = genes
    seen = {}
    for name, genes in out.items():
        for g in genes:
            if g.lower() in seen:
                raise PanelsError(f"--regions lists {g} for two regions ('{seen[g.lower()]}' and '{name}'); a "
                                  "gene marks one region of a figure.")
            seen[g.lower()] = name
    return out


def choose_by_region(regions, datasets, measured, min_panels=MIN_PANELS, min_regions=MIN_REGIONS,
                     max_genes=MAX_GENES, unsure=None, unit="technologies", genes_per_region=GENES_PER_REGION,
                     not_counted=None, stated=()):
    """Which gene to draw for each region, and which Datasets to leave out. regions: {region: [candidate genes,
    the preferred first]}; datasets: the Dataset ids in order, one per technology; measured(dataset, gene): is the
    gene listed there with molecules, or listed without counts; unsure(dataset, gene): is it listed without
    counts (it passes here, and is named in the advice, to be looked at on the overview).

    The rule: for each region take a gene measured on every Dataset (the first listed, one with counts on every
    Dataset before one without; with genes_per_region above 1, the first so many). While fewer than min_regions
    regions have such a gene, the Datasets that lack the gene of one more region are left out, each by name, as
    long as at least min_panels technologies stay (the gene that costs the fewest Datasets). A region that still
    has no gene on every Dataset that stays is dropped; when leaving Datasets out would keep it, the advice says
    which, so that the reader can choose the other way. Genes beyond max_genes are dropped, the further genes of
    a region before the first gene of another. With fewer than min_regions regions, or fewer than min_panels
    technologies, there is no figure.

    not_counted(datasets): those of a list that add no technology (a Dataset whose preparation is not stated,
    beside one of its platform whose preparation is): they stay as panels, and min_panels does not count them.
    stated: the limits that an option gave ("min_panels", "min_regions"); a "no figure" line says of the others
    that the number is a default, and the option that gives the figure the user asked for.

    Returns {"figure": bool, "chosen": [(region, gene)], "left_out": [(dataset, why)], "dropped": [(region,
    why)], "datasets": the Datasets that stay, "unsure": [(gene, [datasets])], "advice": one line}."""
    unsure = unsure or (lambda d, g: False)
    not_counted = not_counted or (lambda ds: [])
    kept, chosen, left_out, dropped = list(dict.fromkeys(datasets)), {}, [], []

    def count(ds):
        return len(ds) - len(not_counted(list(ds)))

    def cheapest(region):
        """(gene, the Datasets that lack it) for the candidate that costs the fewest Datasets, or None when
        fewer than min_panels would stay."""
        best = None
        for g in regions[region]:
            lack = [d for d in kept if not measured(d, g)]
            if count([d for d in kept if d not in lack]) >= min_panels and (best is None or len(lack) < len(best[1])):
                best = (g, lack)
        return best

    while count(kept) >= min_panels:
        chosen = {}
        for region, genes in regions.items():
            full = [g for g in genes if all(measured(d, g) for d in kept)]
            full.sort(key=lambda g: any(unsure(d, g) for d in kept))       # counts known on every Dataset first
            if full:
                chosen[region] = full[:max(1, genes_per_region)]
        if len(chosen) >= min_regions:
            break
        options = [(len(c[1]), i, r, c) for i, r in enumerate(regions) if r not in chosen
                   for c in [cheapest(r)] if c]
        if not options:
            break
        _, _, region, (gene, lack) = min(options)
        left_out += [(d, f"lacks {gene}, the gene of {region}") for d in lack]
        kept = [d for d in kept if d not in lack]
    for region in regions:
        if region in chosen or count(kept) < min_panels:
            continue
        c = cheapest(region)
        dropped.append((region, f"it can be kept with {c[0]} by leaving out {', '.join(c[1])}" if c else
                        f"no candidate gene is measured on {min_panels} of the {unit} that stay"))
    # at most max_genes genes: the first gene of every region comes before the second gene of any
    order = sorted((j, i, r, g) for i, r in enumerate(r for r in regions if r in chosen)
                   for j, g in enumerate(chosen[r]))
    stay = {(r, g) for _, _, r, g in order[:max_genes]}
    for region in [r for r in regions if r in chosen]:
        chosen[region] = [g for g in chosen[region] if (region, g) in stay]
        if not chosen[region]:
            dropped.append((region, f"a figure shows at most {max_genes} genes (--max-genes)"))
            del chosen[region]
    picked = [(r, g) for r in regions if r in chosen for g in chosen[r]]
    # the reason of each Dataset left out names the chosen genes it lacks; one that has them all comes back
    back = [d for d, _ in left_out if all(measured(d, g) for _, g in picked)] if picked else []
    kept = [d for d in dict.fromkeys(datasets) if d in kept or d in back]
    left_out = [(d, "lacks " + " and ".join(f"{g}, the gene of {r}" for r, g in picked if not measured(d, g)))
                if picked else (d, why) for d, why in left_out if d not in back]
    n = count(list(dict.fromkeys(datasets)))
    figure = n >= min_panels and len(chosen) >= min_regions
    doubt = [(g, [d for d in kept if unsure(d, g)]) for _, g in picked]
    doubt = [(g, ds) for g, ds in doubt if ds]
    one_unit = unit.replace("ies", "y").rstrip("s")
    aside = not_counted(list(dict.fromkeys(datasets)))
    if n < min_panels:
        line = (f"no figure: {n} {unit if n != 1 else one_unit}"
                + (f" (the preparation of {', '.join(aside)} is not stated, and beside a Dataset of the same "
                   "platform whose preparation is stated it adds no technology)" if aside else "")
                + f", and a comparison needs at least {min_panels} (--min-panels"
                + ("" if "min_panels" in stated or n < 1 else
                   f"; this number is a default: where the user asked for a figure of {'this' if n == 1 else 'these'} "
                   f"{n}, give --min-panels {n}") + ")")
    elif not figure:
        m = len(chosen)
        line = (f"no figure: {m} of the {len(regions)} regions "
                f"{'has' if m == 1 else 'have'} a gene measured on at least {min_panels} {unit}"
                + (f" ({', '.join(r + ': ' + g for r, g in picked)})" if picked else "")
                + f", and a figure needs at least {min_regions} regions (--min-regions"
                + ("" if "min_regions" in stated or m < 1 else
                   f"; this number is a default: where the user asked for a figure of {'this one region' if m == 1 else f'these {m} regions'}"
                   f", give --min-regions {m}") + ")")
    else:
        aside = not_counted(list(kept))
        line = (f"one figure on {count(kept)} {unit if count(kept) != 1 else one_unit}"
                + (f" ({len(kept)} panels: the preparation of {', '.join(aside)} is not stated, so "
                   f"{'it stays' if len(aside) == 1 else 'they stay'} in the figure and add{'s' if len(aside) == 1 else ''} "
                   "no technology)" if aside else "")
                + " with " + "; ".join(f"{r}: {g}" for r, g in picked)
                + ("; leave out " + ", ".join(f"{d} ({why})" for d, why in left_out) if left_out else "")
                + ("; region dropped: " + "; ".join(f"{r} ({why})" for r, why in dropped) if dropped else "")
                + ("; no counts for " + ", for ".join(f"{g} on {', '.join(ds)}" for g, ds in doubt)
                   + ": look at the overview before relying on it" if doubt else ""))
    return {"figure": figure, "chosen": picked, "left_out": left_out, "dropped": dropped, "datasets": kept,
            "unsure": doubt, "advice": line}


def run_genes(args, opener=open_dataset):
    regions = parse_regions(getattr(args, "regions", None))
    region_of = {g: r for r, gs in regions.items() for g in gs}
    listed = [g.strip() for g in (args.genes or "").split(",") if g.strip()]
    genes = list(dict.fromkeys(list(region_of) + listed))
    if not genes:
        raise PanelsError("Give the candidate genes with --regions \"region=G1,G2; region=G3\" or with --genes G1,G2.")
    compare = getattr(args, "compare", None) or COMPARE[0]
    limits = figure_limits(args, compare)
    survey_file = getattr(args, "survey_settings", None) or ""
    naming = survey_settings(survey_file) if survey_file else None
    print(rules_line(rules_in_use(limits, compare, "the option --compare" if compare != COMPARE[0] else "default",
                                  survey_file, stated_limits(args))))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    table, per, seen = [], [], set()
    for ref in args.datasets:
        cat = opener(ref)
        if cat.address.address in seen:
            print(f"note: {cat.address.address} is given twice; it is counted once")
            continue
        seen.add(cat.address.address)
        row = index_row(cat) if opener is open_dataset else {}
        e, _ = expansion_factor(cat.address.catalog_id, row.get("platform"))
        table += [dict(r, region=region_of.get(r["gene"], "")) for r in gene_rows(cat, genes, row)]
        per.append((cat, row, e))
    _tsv(out_dir / "gene_table.tsv", GENE_TABLE, table)
    width = max(len(r["dataset"]) for r in table)
    print(f"{'dataset':<{width}}  " + "  ".join(f"{g:>10}" for g in genes))
    shown = {NOT_LISTED: "not on it", NO_MOLECULES: "0 (listed)", NO_COUNTS: "no counts"}
    for cat, _, _ in per:
        mine = {r["gene"]: r for r in table if r["dataset"] == cat.address.catalog_id}
        print(f"{cat.address.catalog_id:<{width}}  " + "  ".join(
            f"{shown.get(mine[g]['state'], str(mine[g]['molecules'])):>10}" for g in genes))
    everywhere = [g for g in genes if all(r["state"] == MEASURED for r in table if r["gene"] == g)]
    print("on every panel: " + (", ".join(everywhere) or "none of the genes asked (with these genes the Datasets "
                                "cannot be compared in one figure: look for a gene that every panel has)"))
    for state, words in ((NO_MOLECULES, "listed, but with no molecules (not measured there)"),
                         (NO_COUNTS, "listed, but the Dataset gives no counts (look at an overview)")):
        hits = [f"{r['gene']} in {r['dataset']}" for r in table if r["state"] == state]
        if hits:
            print(f"{words}: " + ", ".join(hits))
    choice, spec_genes, left_out = None, genes, []
    address = {cat.address.catalog_id: cat.address.address for cat, _, _ in per}
    # one Dataset per technology: the first given of each, the others named, with no panel in the started spec
    tech, first, parts = {}, {}, {}
    for cat, row, _ in per:
        d = cat.address.catalog_id
        tech[d] = technology_name(cat, row, naming)
        parts[d] = technology_parts(cat, row, naming) if compare == COMPARE[0] else None
        first.setdefault(tech[d].lower() if compare == COMPARE[0] else d, d)     # conditions, days: every Dataset
    twins = [(d, first[tech[d].lower()]) for d in tech if compare == COMPARE[0] and first[tech[d].lower()] != d]
    for d, f in twins:
        print(f"note: {d} is of the same technology as {f} ({tech[d]}); a figure has one panel per technology, and "
              f"the advice uses {f}, the first given (give {d} first to use it; to show the two side by side as two "
              "sections of one technology, give --compare section)")
        left_out.append((address[d], f"another Dataset of {tech[d]}, as {f}; a figure has one panel per technology"))
    ids = [d for d in tech if d not in {x for x, _ in twins}]

    def aside(ds):
        """Those of a list of Datasets whose preparation is not stated, beside one of its platform whose is."""
        return [d for d, a in zip(ds, panels_not_counted([parts.get(d) for d in ds], naming)) if a]
    for d in aside(ids):
        print(f"note: the name of {d} does not state its preparation ({tech[d]}). It stays, with the mark "
              "\"preparation not stated\", and adds no technology beside the Datasets of the same platform whose "
              "preparation is stated, as the catalog survey counts them (where the preparation is known, write "
              "the panel's technology: in the spec)")
    if regions:
        state = {(r["dataset"], r["gene"]): r["state"] for r in table}
        print("by region:")
        for region, gs in regions.items():
            print(f"  {region}: measured on every Dataset: "
                  + (", ".join(g for g in gs if all(state[(d, g)] == MEASURED for d in ids)) or "none of its genes"))
            for g in gs:
                lack = [f"{d} ({state[(d, g)]})" for d in ids if state[(d, g)] not in (MEASURED, NO_COUNTS)]
                unknown = [d for d in ids if state[(d, g)] == NO_COUNTS]
                if lack:
                    print(f"    {g}: not measured on {', '.join(lack)}")
                if unknown:
                    print(f"    {g}: listed, counts not available on {', '.join(unknown)} (look at the overview)")
        choice = choose_by_region(regions, ids, lambda d, g: state[(d, g)] in (MEASURED, NO_COUNTS),
                                  limits["min_panels"], limits["min_regions"], limits["max_genes"],
                                  unsure=lambda d, g: state[(d, g)] == NO_COUNTS,
                                  unit="technologies" if compare == COMPARE[0] else "panels",
                                  genes_per_region=limits["genes_per_region"], not_counted=aside,
                                  stated=stated_limits(args))
        print("advice: " + choice["advice"])
        if choice["figure"]:
            took = {}
            for r, g in choice["chosen"]:
                took.setdefault(r, []).append(g)
            more = [f"{r}: {', '.join(x)}" for r, gs in regions.items() if r in took
                    for x in [[g for g in gs if g not in took[r]
                               and all(state[(d, g)] in (MEASURED, NO_COUNTS) for d in choice["datasets"])]] if x]
            if more:
                per_r = limits["genes_per_region"]
                print(f"note: the spec takes {'one gene' if per_r == 1 else f'at most {per_r} genes'} per region, "
                      "the first listed that every Dataset measures (--genes-per-region N takes more); also "
                      "measured on every Dataset: " + "; ".join(more))
        spec_genes = [g for _, g in choice["chosen"]]
        left_out += [(address[d], why) for d, why in choice["left_out"]]
    if (choice is None or choice["figure"]) and len(spec_genes) > limits["max_genes"]:
        print(f"note: panels.yaml lists the first {limits['max_genes']} of the {len(spec_genes)} genes (--max-genes)")
    beyond = spec_genes[len(COLOURS):limits["max_genes"]]
    if (choice is None or choice["figure"]) and beyond:
        print(f"note: {', '.join(beyond)} need{'s' if len(beyond) == 1 else ''} a colour of {'its' if len(beyond) == 1 else 'their'} own in "
              f"panels.yaml (color: TODO): the script has {len(COLOURS)} colours")
    TITLES["genes"] = f"Candidate genes in {len(per)} Datasets ({', '.join(regions or genes)})"
    args.datasets = [cat.address.address for cat, _, _ in per]
    tell_log(args.datasets, TITLES["genes"])
    print(out_dir / "gene_table.tsv")
    files = [("SELECTION.md", selection_text(args.tissue, per, spec_genes if choice and choice["figure"] else genes,
                                             table, region_of))]
    if choice is None or choice["figure"]:
        beside = ""
        if survey_file:        # kept beside the spec, so that the results folder holds what named the panels
            import shutil
            beside = "survey_settings.yaml"
            if not (out_dir / beside).exists() or not os.path.samefile(survey_file, out_dir / beside):
                shutil.copyfile(survey_file, out_dir / beside)
        gone = {a for a, _ in left_out}
        marks = {address[d]: "preparation not stated" for d in aside([d for d in ids if address[d] not in gone])}
        files.append(("panels.yaml", spec_text(args.tissue, per, spec_genes, region_of if regions else None,
                                               left_out, limits["max_genes"], compare, beside, naming, marks)))
    else:
        print(f"{out_dir / 'panels.yaml'} was not started: by the advice above this set gives no figure")
    for name, text in files:
        p = out_dir / name
        if p.exists():
            print(f"{p} is there already and was left as it is")
        else:
            p.write_text(text, encoding="utf-8")
            print(f"{p} (started; to be completed)")
    return 0


def run_overview(args, opener=open_dataset, binary=None):
    spec_path = getattr(args, "spec", None)
    spec = load_spec(spec_path, max_genes=None, draft=True) if spec_path else None   # the started spec, as it is
    given = getattr(args, "dataset", None)
    refs = [given] if isinstance(given, str) else list(given or [])
    asked = list(dict.fromkeys(g.strip() for g in (args.genes or "").split(",") if g.strip()))
    colours, most = {}, MAX_GENES
    if spec:
        colours = {g["gene"].lower(): g["color"] for g in spec["genes"] if g["color"]}
        asked = asked or [g["gene"] for g in spec["genes"]]
        refs = refs or [p["dataset"] for p in spec["panels"]]
        most = max(MAX_GENES, len(spec["genes"]))         # every gene of the spec, however many it lists
    if not refs:
        raise PanelsError("Give the Datasets with --dataset ADDRESS [ADDRESS ...], or a spec with --spec.")
    genes = asked
    if not genes or len(genes) > most:
        raise PanelsError(f"Give 1 to {most} genes with --genes G1,G2.")
    free = [c for c in COLOURS if c not in colours.values()]
    for g in genes:                                # a gene the spec does not colour takes the next free colour
        if g.lower() not in colours:
            colours[g.lower()] = free.pop(0) if free else COLOURS[len(colours) % len(COLOURS)]
    box = None
    if args.box:
        if len(refs) > 1:
            raise PanelsError("--box is in the µm of one Dataset; give one Dataset with it.")
        try:
            box = tuple(float(v) for v in args.box.replace(",", " ").split())
            assert len(box) == 4 and box[0] < box[2] and box[1] < box[3]
        except (ValueError, AssertionError):
            raise PanelsError("--box must be XMIN,YMIN,XMAX,YMAX in the Dataset's µm, with min < max.") from None
    if binary is None:
        binary = _reader(args)
    by_address = {p["dataset"]: p for p in spec["panels"]} if spec else {}
    entries, lines, cats, left_out, zoom = [], [], [], [], args.zoom
    for ref in refs:
        cat = opener(ref)
        counts = dataset_counts(cat)
        found = match_genes(genes, counts)
        empty = [g for g in genes if found[g] and gene_state(found[g], counts.get(found[g])) == NO_MOLECULES]
        have = [g for g in genes if found[g] and g not in empty]
        missing = [g for g in genes if not found[g]]
        if not have:
            if len(refs) == 1:
                raise PanelsError(f"None of the genes {', '.join(genes)} is on the panel of this Dataset"
                                  + (f" with molecules ({', '.join(empty)} listed without any)." if empty else "."))
            left_out.append(f"{cat.address.catalog_id} (none of the genes is on its panel)")
            continue
        zoom = args.zoom
        try:
            if box is None:
                pts, zoom = sample_points(cat, [found[g] for g in have], args.work, binary, args.zoom)
            else:
                pts = read_points(cat, [found[g] for g in have], box, args.work, binary, zoom=zoom)
        except PanelsError as e:
            if len(refs) == 1:
                raise
            left_out.append(f"{cat.address.catalog_id} (not read: {_last_line(e)})")
            continue
        if not sum(len(pts[found[g]][0]) for g in have):
            if len(refs) == 1:
                raise PanelsError("No molecule of these genes was read; give a box inside the tissue.")
            left_out.append(f"{cat.address.catalog_id} (no molecule of these genes was read)")
            continue
        row = index_row(cat) if opener is open_dataset else {}
        pn = by_address.get(ref) or by_address.get(cat.address.address)
        title = pn["title"] if pn else " · ".join(t for t in (str(row.get("platform") or ""),
                                                              cat.address.catalog_id) if t)
        field = None
        if pn and tuple(pn["center"]) != UNSET_CENTER and box is None:      # 0, 0 is the started spec's TODO
            e, _ = expansion_factor(cat.address.catalog_id, row.get("platform"), pn["expansion"])
            field = field_corners(pn["center"], spec["field_um"], e, pn["rotate"])
        entries.append({"title": title, "extent": box, "field": field,
                        "layers": [(g, colours[g.lower()], pts[found[g]][0], pts[found[g]][1]) for g in have]})
        cats.append(cat)
        lines.append(f"- {title}: `{cat.address.address}`: {', '.join(have)}"
                     + (f"; not on the panel: {', '.join(missing)}" if missing else "")
                     + (f"; listed, but no molecules in this Dataset: {', '.join(empty)}" if empty else ""))
    if not entries:
        raise PanelsError(f"None of the Datasets has a molecule of {', '.join(genes)} to show.")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or (f"{cats[0].address.catalog_id}.overview" if len(refs) == 1 else "overview")
    png = out_dir / f"{safe_name(name)}.png"
    draw_sheet(entries, png, dot=args.dot, order=genes)
    what = "every molecule of the box" if zoom is None else \
        f"zoom level {zoom}, a thinned copy: for finding the field only, never for counts"
    if len(refs) > 1:
        what = "whole Samples from a thinned copy: for finding the field only, never for counts"
    text = (f"Working picture of {len(entries)} Dataset{'s' if len(entries) != 1 else ''} ({what}). Axes in each "
            "Dataset's own µm, y downwards." + (" The box is the field of the spec." if any(
                e["field"] for e in entries) else "") + "\n\n" + "\n".join(lines) + "\n"
            + ("\nNot drawn: " + "; ".join(left_out) + ".\n" if left_out else ""))
    if len(refs) == 1:               # one Dataset: the sentence this command always wrote
        missing = [g for g in genes if g not in [l[0] for l in entries[0]["layers"]]]
        text = (f"Working picture of {cats[0].address.address}: "
                f"{', '.join(l[0] for l in entries[0]['layers'])} ({what}). Axes in the Dataset's µm, y downwards."
                + (f" Not on the panel: {', '.join(missing)}." if missing else "") + "\n")
        print(f"{png}  ({what})" + (f"; not on the panel: {', '.join(missing)}" if missing else ""))
    else:
        print(f"{png}  ({len(entries)} Dataset{'s' if len(entries) != 1 else ''} on one sheet; {what})")
        for ln in lines:
            print("  " + ln[2:])
        for ln in left_out:
            print(f"  not drawn: {ln}")
    (out_dir / f"{safe_name(name)}.md").write_text(text, encoding="utf-8")
    label = entries[0]["title"] if len(entries) == 1 else \
        ", ".join(t for t in ((spec or {}).get("tissue"), f"{len(entries)} Datasets") if t)
    TITLES["overview"] = f"Overview: {label} ({', '.join(genes)})"
    args.dataset = [c.address.address for c in cats]
    tell_log(args.dataset, TITLES["overview"])
    return 0


def _parser():
    p = argparse.ArgumentParser(description="The same regions in every platform at one magnification, with the "
                                            "same few genes: a gene table, working overviews and the panel figure.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(s, out):
        s.add_argument("--out-dir", default=out, help=f"where the results are written (default: {out})")
        s.add_argument("--work", default="work", help="working folder: punkst and the molecules read are kept "
                       "there (default: work)")
        s.add_argument("--punkst", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier download, "
                       "PATH, else a download; where none can run the molecules are read with Python)")

    def limits(s, where):
        s.add_argument("--min-panels", type=int, metavar="N", help=f"{where}: a comparison of technologies needs "
                       f"at least this many panels, one per technology (default {MIN_PANELS})")
        s.add_argument("--min-regions", type=int, metavar="N", help=f"{where}: a figure whose genes name regions "
                       f"needs at least this many regions (default {MIN_REGIONS})")
        s.add_argument("--max-genes", type=int, metavar="N", help=f"{where}: a figure shows at most this many "
                       f"genes (default {MAX_GENES}; the script has {len(COLOURS)} colours of its own)")
        s.add_argument("--genes-per-region", type=int, metavar="N", help=f"{where}: a region has at most this many "
                       f"genes, each with a colour of its own (default {GENES_PER_REGION}); for a user who asks "
                       "for two genes of one region")

    def naming(s, where):
        s.add_argument("--compare", choices=COMPARE, help=f"what differs between the panels (default: technology, "
                       f"one panel per technology). condition, day or section: {where} keeps every Dataset, two "
                       "panels may be of one technology, every panel says its condition, day or section in its "
                       "label, and --min-panels is 2 unless given. section is for two or more sections of one "
                       "technology side by side")
        s.add_argument("--survey-settings", metavar="FILE", help="the settings file a catalog survey was run with: "
                       "the technologies are then named as that survey named them (default: the survey's own "
                       "settings file, data/catalog_survey.yaml)")

    g = sub.add_parser("genes", help="which candidate genes each Dataset has, and how many molecules")
    g.add_argument("--datasets", nargs="+", required=True, metavar="ADDRESS",
                   help="the Datasets, each by the s3:// address of its catalog.yaml")
    g.add_argument("--regions", metavar="TEXT", help="candidate genes by the region each marks, the preferred "
                   "gene of a region first: \"dentate gyrus=Prox1,Calb1; CA1=Wfs1,Fibcd1\". The command then says, "
                   "per region, which genes are measured on every Dataset and which Datasets lack the others, "
                   "gives one line of advice, and starts panels.yaml with one gene per region")
    g.add_argument("--genes", help="candidate genes, comma-separated (with --regions: further genes for the "
                   "table, which belong to no region)")
    limits(g, "for the advice of --regions")
    naming(g, "the advice")
    g.add_argument("--tissue", default="", help="the tissue, for the first lines of SELECTION.md and panels.yaml")
    common(g, "results/cross-platform")
    o = sub.add_parser("overview", help="a working picture of a few genes, to find the field")
    o.add_argument("--dataset", nargs="+", metavar="ADDRESS", help="one Dataset, or several: they are drawn on "
                   "one sheet, each under its technology and id (default with --spec: the Datasets of the spec)")
    o.add_argument("--spec", help="a panels.yaml: its gene colours and panel labels are used, its Datasets and "
                   "genes are the default, and the field of each panel is drawn as a box once it has a centre")
    o.add_argument("--genes", help=f"1 to {MAX_GENES} genes, comma-separated (default with --spec: its genes)")
    o.add_argument("--box", help="XMIN,YMIN,XMAX,YMAX in the Dataset's µm: every molecule of the box "
                   "(default: the whole Sample, thinned)")
    o.add_argument("--zoom", type=int, help=f"the tile zoom level to read (default: the deepest for a box; "
                   f"{OVERVIEW_LEVELS_UP} levels above it for a whole Sample)")
    o.add_argument("--dot", type=float, help="dot size in points² (default: from the number of molecules)")
    o.add_argument("--name", help="file name of the picture (default: <dataset id>.overview; 'overview' for "
                   "several Datasets)")
    common(o, "results/cross-platform/overview")
    d = sub.add_parser("draw", help="the panels, the grid figure, the coverage table and the caption")
    d.add_argument("--spec", required=True, nargs="+", metavar="FILE", help="panels.yaml (see --help of this "
                   "script for its keys). Several specs are drawn one after the other; with --step each is a "
                   "step of its own, named after its folder")
    d.add_argument("--draw-anyway", action="store_true", help="draw although a rule of a comparison fails (a "
                   "gene is not measured on every panel, two panels of one technology, fewer technologies or fewer "
                   "regions than the minimum, more genes for one region than the limit, a field without "
                   "molecules of the genes); "
                   "the caption then begins by saying that the figure is not a comparison, and the step is working "
                   "material. A spec that still holds TODO values is never drawn")
    limits(d, "for the check before drawing")
    naming(d, "the check (for a spec that does not say compare:)")
    d.add_argument("--no-field-picture", action="store_true", help="do not draw field_locations.png (each "
                   "Dataset's whole Sample with the field as a box); it reads a thinned copy of every Sample")
    d.add_argument("--max-megapixels", type=float, metavar="N",
                   help=f"figure.png holds at most this many million pixels (default {MAX_MEGAPIXELS:g}; 0: no "
                        "limit). When the grid at the spec's um_per_px would be larger, the grid is made at a "
                        "coarser pixel size that fits, and one line, settings.json and the caption say so with "
                        "both sizes; the single panels in out/ keep the spec's um_per_px")
    d.add_argument("--only", action="append", metavar="LABEL", help="draw again only the panel with this label "
                   "(give the option once per panel); the others are kept")
    d.add_argument("--out-dir", help="where the results are written (default: the folder of the spec; with "
                   "several specs each gets a folder of its own inside)")
    d.add_argument("--work", default="work", help="working folder (default: work)")
    d.add_argument("--punkst", help="the punkst program (as for the other commands)")
    return p


def main(argv=None):
    """The script: exit 0 done, 2 a stop (one sentence on stderr after 'error: ')."""
    args = _parser().parse_args(argv)
    try:
        import numpy  # noqa: F401
        import pandas  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        print(f"error: This script needs numpy, pandas, matplotlib and Pillow ({e}); install them with pip.",
              file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import dotplot as dp
    from cartoagent_lite import maps as M
    from cartoagent_lite import punkst_run as pr
    try:
        return {"genes": run_genes, "overview": run_overview, "draw": run_draw}[args.cmd](args)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (PanelsError, cartostore.StoreError, bf.BookmarkFileError, pr.PunkstError, M.MapsError) as e:
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


def _one_step_per_spec(argv):
    """The command lines to run in place of `argv` when it is `draw` with several specs and --step: one per spec,
    so that each figure is a step of its own. None in every other case."""
    if not argv or argv[0] != "draw" or any(a in ("-h", "--help") for a in argv):
        return None
    try:            # quietly: a wrong command line is told once, by the run that follows
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            ns, rest = _parser().parse_known_args(argv)
    except SystemExit:
        return None
    step = next((i for i, a in enumerate(rest) if a.split("=", 1)[0] in ("--step", "--session-step")), None)
    if len(ns.spec) < 2 or step is None or ns.only:
        return None
    flag = rest[step].split("=", 1)[0]
    if "=" in rest[step]:
        name, rest = rest[step].split("=", 1)[1], rest[:step] + rest[step + 1:]
    elif step + 1 < len(rest) and not rest[step + 1].startswith("--"):
        name, rest = rest[step + 1], rest[:step] + rest[step + 2:]
    else:
        name, rest = "", rest[:step] + rest[step + 1:]
    homes = [Path(sp).resolve().parent.name for sp in ns.spec]
    tags = homes if len(set(homes)) == len(homes) else [Path(sp).name.split(".")[0] for sp in ns.spec]
    out = []
    for sp, tag in zip(ns.spec, tags):
        line = ["draw", "--spec", sp, "--work", ns.work] + (["--punkst", ns.punkst] if ns.punkst else []) \
            + (["--out-dir", ns.out_dir] if ns.out_dir else []) + (["--draw-anyway"] if ns.draw_anyway else []) \
            + (["--no-field-picture"] if ns.no_field_picture else []) \
            + [x for key in ("min_panels", "min_regions", "max_genes", "genes_per_region", "compare", "survey_settings")
               if getattr(ns, key) is not None
               for x in (f"--{key.replace('_', '-')}", str(getattr(ns, key)))] + rest \
            + [flag, "-".join(t for t in (name, safe_name(tag)) if t)]
        out.append(line)
    return out


def draw_as_steps(lines, run_one):
    """Run the command lines of _one_step_per_spec one after the other, run_one(line) giving each exit code. The
    error of a spec that gives no figure names the spec, and a last line names every such spec. Returns the worst
    exit code."""
    global SPEC_IN_ERRORS
    worst, failed = 0, []
    SPEC_IN_ERRORS = True
    try:
        for line in lines:
            TITLES["draw"] = "The same regions in every platform"
            STEP_ROLES["draw"] = "result"
            rc = run_one(line) or 0
            if rc:
                failed.append(line[2])
            worst = max(worst, rc)
    finally:
        SPEC_IN_ERRORS = False
    if failed:
        sys.stdout.flush()
        print(f"error: {not_drawn_line(failed, len(lines))}", file=sys.stderr)
    return worst


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    import inspect
    # a session log that knows what a step is on the page is told; an earlier one runs as before
    more = {"role": STEP_ROLES} if "role" in inspect.signature(session_log.run).parameters else {}
    lines = _one_step_per_spec(sys.argv[1:])
    if lines is None:
        sys.exit(session_log.run(main, TITLES, **more))

    def _run_one(line):                           # several specs with --step: each figure is a step of its own
        sys.argv[1:] = line
        return session_log.run(main, TITLES, **more)
    sys.exit(draw_as_steps(lines, _run_one))
