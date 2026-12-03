#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02. Transform: author. The pairs are counted by punkst
#   (`punkst cooccurrence --radii`, punkst v0.1.6); this file runs it on a region of a deployed Dataset, adds the
#   expected counts and draws one plain figure per focal gene. See PROVENANCE.tsv.
"""gene_neighbours — which genes are found near a gene more often than expected, within a few radii.

    python3 cartoagent_lite/gene_neighbours.py --dataset ADDRESS --genes GENE[,GENE] \
        (--rois FILE [FILE ..] | --box xmin,ymin,xmax,ymax) [--radii 5 10 20] [--window-size 500]
        [--min-pairs 20] [--min-molecules 50] [--top 15] [--out-dir DIR] [--work DIR]

The region is the union of every ROI of the ROI files (CartoScope GeoJSON, µm), or one box. The pairs are counted by
`punkst cooccurrence --radii` (punkst v0.1.6 or newer), which reads the Dataset's molecule file over https, only the
tiles the region needs. No molecule table is downloaded.

What a pair is (punkst's definition):
- a pair is two molecules of the region, taken in order: a focal molecule and a partner molecule;
- a radius R holds the pairs whose two molecules are at most R µm apart (R itself included);
- punkst also pairs every molecule with itself. This script takes those self pairs out again (one per molecule of
  the focal gene), so a molecule is never its own neighbour;
- punkst lays a grid of square windows over the tissue and keeps only pairs whose two molecules lie in the same
  window. The grid starts at the lower left corner of the region's box, so a region no wider than --window-size
  (default 500 µm) lies in one window and no pair is lost. In a wider region the pairs that cross a window edge
  are not counted (about 4 R / (3.14 x window) of them: 5 % at R = 20 µm and 500 µm windows). Observed and expected
  counts lose them alike;
- which molecules are inside the region is punkst's decision (corners and molecules on a 0.01 µm grid, the outline
  included, holes left out).

For a focal gene A, a partner gene B and a radius R:
- observed = the pairs from a molecule of A to a molecule of B within R;
- expected = (the pairs from a molecule of A to any molecule within R) x (molecules of B) / (all molecules of the
  region - 1). This is the count expected if the molecules found around A were drawn from all molecules of the
  region without regard to their gene: B takes its share of the region, wherever the molecules of A lie. For B = A
  one molecule fewer of A can be a partner;
- fold = observed / expected; per_focal_molecule = observed / molecules of A (the mean number of B molecules
  within R of a molecule of A).

Table <name>.gene_neighbours.tsv, one row per focal gene, partner gene and radius: focal partner radius_um observed
expected fold log2_fold per_focal_molecule focal_molecules partner_molecules focal_pairs region_molecules ranked
note. ranked is True when observed reaches --min-pairs (default 20) and the partner has at least --min-molecules
(default 50) in the region; only ranked rows are drawn. The two thresholds keep folds that rest on a handful of
molecules out of the figure; the table holds every row. A focal gene with fewer than --min-molecules in the region
is not ranked and not drawn: the script says so in one line, and the table has one row for it, with no partner
and note `too few molecules`. note is empty in every other row.

Other results (plain files in --out-dir): per focal gene <name>.<GENE>.gene_neighbours.{png,pdf} (per radius the
--top partners by fold, with observed and expected counts; no caption text in the figure), its caption file, and
<name>.gene_neighbours.settings.txt (every value used). punkst's files stay in --work.

No test is run. punkst gives none for these pairs, and molecules are not independent observations (the molecules
of one cell lie together), so a p-value from pair counts would be far too small. Read the fold with its counts. A
high fold says the two genes lie in the same or in neighbouring cells of this region; it does not say why.
For factors instead of genes use coloc.py (grid squares with a test against a null) or shell_surface.py.
Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas", "matplotlib")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

SUBCOMMAND = "cooccurrence"
DEFAULT_RADII = (5.0, 10.0, 20.0)   # µm: within a cell, the next cell, a small neighbourhood (a choice)
DEFAULT_WINDOW = 500.0              # µm: punkst's own default window width
MIN_WINDOW_RADII = 5                # the window must be at least this many times the largest radius
DEFAULT_MIN_PAIRS = 20              # observed pairs below this: not ranked
DEFAULT_MIN_MOLECULES = 50          # partner molecules in the region below this: not ranked
DEFAULT_TOP = 15                    # partners drawn per radius
MAX_GENES = 6                       # focal genes of one run
TABLE_COLS = ["focal", "partner", "radius_um", "observed", "expected", "fold", "log2_fold", "per_focal_molecule",
              "focal_molecules", "partner_molecules", "focal_pairs", "region_molecules", "ranked", "note"]
TOO_FEW = "too few molecules"       # the note of the row of a focal gene below --min-molecules
CHUNK = 2_000_000                   # rows of punkst's pair table read at a time


class NeighboursError(ValueError):
    """A stop of gene_neighbours; str(e) is the sentence."""


# ---------------------------------------------------------------- punkst's files

def read_marginals(path):
    """({gene: molecules}, {gene: records}) of the region from punkst's <prefix>.window_marginals.tsv (summed over
    the windows)."""
    try:
        m = pd.read_csv(path, sep="\t", dtype={"label": str}, keep_default_na=False)
        g = m.groupby("label")[["molecule_count", "n_records"]].sum()
    except (OSError, ValueError, KeyError) as e:
        raise NeighboursError(f"punkst's table {path} could not be read ({e}).") from None
    return g["molecule_count"].astype(float).to_dict(), g["n_records"].astype(float).to_dict()


def read_pairs(path, focal, chunk=CHUNK):
    """The pairs that start at a focal gene, from punkst's <prefix>.window_pairs.tsv (window_x window_y radius_min
    radius_max label_a label_b count; one row per window, distance ring and ordered gene pair), summed over the
    windows: a table focal partner radius_um (the ring's outer radius) count. The file is read in pieces, so a
    large region does not need the memory of the whole file."""
    focal = set(focal)
    parts = []
    try:
        for c in pd.read_csv(path, sep="\t", dtype={"label_a": str, "label_b": str}, keep_default_na=False,
                             usecols=["radius_max", "label_a", "label_b", "count"], chunksize=chunk):
            c = c[c["label_a"].isin(focal)]
            if len(c):
                parts.append(c.groupby(["label_a", "label_b", "radius_max"], as_index=False)["count"].sum())
    except (OSError, ValueError, KeyError) as e:
        raise NeighboursError(f"punkst's table {path} could not be read ({e}).") from None
    if not parts:
        return pd.DataFrame(columns=["focal", "partner", "radius_um", "count"])
    t = pd.concat(parts, ignore_index=True).groupby(["label_a", "label_b", "radius_max"], as_index=False)["count"].sum()
    t.columns = ["focal", "partner", "radius_um", "count"]
    return t.astype({"radius_um": float, "count": float})


# ---------------------------------------------------------------- observed, expected, fold

def neighbours(pairs, molecules, focal, radii, min_pairs=DEFAULT_MIN_PAIRS, min_molecules=DEFAULT_MIN_MOLECULES):
    """The table (TABLE_COLS) from read_pairs and {gene: molecules of the region}: for each focal gene and radius R
    (the rings up to R added up), per partner gene the observed pairs, the expected pairs and their ratio (module
    doc). Self pairs are taken out: one per molecule of the focal gene, in the row of the gene with itself. Every
    gene of the region is a row, also with no pair. A focal gene with fewer than min_molecules in the region is
    not ranked: it has one row, with no partner, ranked False and the note TOO_FEW."""
    genes = sorted(molecules)
    n = np.array([float(molecules[g]) for g in genes])
    total = float(n.sum())
    at = {g: i for i, g in enumerate(genes)}
    out = []
    for a in focal:
        if a not in at:
            continue
        na = n[at[a]]
        if na < min_molecules:
            out.append(pd.DataFrame({
                "focal": [a], "partner": [""], "radius_um": [np.nan], "observed": [np.nan], "expected": [np.nan],
                "fold": [np.nan], "log2_fold": [np.nan], "per_focal_molecule": [np.nan], "focal_molecules": [na],
                "partner_molecules": [np.nan], "focal_pairs": [np.nan], "region_molecules": [total],
                "ranked": [False], "note": [TOO_FEW]}))
            continue
        d = pairs[pairs["focal"] == a]
        for r in radii:
            obs = np.zeros(len(genes))
            dd = d[d["radius_um"] <= r + 1e-9]
            if len(dd):
                s = dd.groupby("partner")["count"].sum()
                idx = [at[g] for g in s.index if g in at]
                obs[idx] = [s[g] for g in s.index if g in at]
            obs[at[a]] = max(obs[at[a]] - na, 0.0)           # a molecule is not its own neighbour
            around = float(obs.sum())
            pool = n.copy()
            pool[at[a]] -= 1.0
            exp = around * pool / (total - 1.0) if total > 1 else np.zeros(len(genes))
            with np.errstate(divide="ignore", invalid="ignore"):
                fold = np.where(exp > 0, obs / exp, np.nan)
                l2 = np.where((obs > 0) & (exp > 0), np.log2(obs / exp), np.nan)
            out.append(pd.DataFrame({
                "focal": a, "partner": genes, "radius_um": float(r), "observed": obs, "expected": exp, "fold": fold,
                "log2_fold": l2, "per_focal_molecule": obs / na if na > 0 else np.nan, "focal_molecules": na,
                "partner_molecules": n, "focal_pairs": around, "region_molecules": total,
                "ranked": (obs >= min_pairs) & (n >= min_molecules), "note": ""}))
    if not out:
        return pd.DataFrame(columns=TABLE_COLS)
    t = pd.concat(out, ignore_index=True)[TABLE_COLS]
    return t.sort_values(["focal", "radius_um", "fold"], ascending=[True, True, False],
                         na_position="last").reset_index(drop=True)


def too_few(table, gene):
    """True when `gene` has the row of a focal gene below --min-molecules (not ranked, not drawn)."""
    return bool(((table["focal"] == gene) & (table["note"] == TOO_FEW)).any())


def top_rows(table, gene, radius, top=DEFAULT_TOP):
    """The ranked partners of one focal gene at one radius, highest fold first, at most `top`."""
    d = table[(table["focal"] == gene) & (table["radius_um"] == radius) & table["ranked"]]
    return d.sort_values("fold", ascending=False).head(top)


# ---------------------------------------------------------------- the figure

def _count(v):
    return f"{v:,.0f}" if v >= 10 else f"{v:.1f}"


def draw(table, gene, prefix, top=DEFAULT_TOP, font_size=None, dpi=300, formats=("png", "pdf")):
    """One panel per radius: the `top` ranked partners of `gene` by fold as horizontal bars, the observed and
    expected pair counts beside each bar, a line at fold 1. No caption text. Returns (paths, {radii, n_shown})."""
    from cartoagent_lite import figstyle as FS
    FS.style(font_size or FS.FONT_SIZE)
    import matplotlib.pyplot as plt
    radii = sorted(table.loc[table["focal"] == gene, "radius_um"].unique())
    shown = {r: top_rows(table, gene, r, top) for r in radii}
    rows = max((len(d) for d in shown.values()), default=0)
    if rows == 0:
        raise NeighboursError(f"No partner of {gene} reaches the thresholds, so there is no figure; lower "
                              "--min-pairs or --min-molecules, or take a larger region.")
    fig, axes = plt.subplots(1, len(radii), figsize=FS.mm(62 * len(radii) + 8, 12 + 3.6 * rows), squeeze=False)
    for ax, r in zip(axes[0], radii):
        d = shown[r].iloc[::-1]
        y = np.arange(len(d))
        ax.barh(y, d["fold"], color="#4477aa", height=0.7)
        ax.axvline(1.0, color="#444444", lw=0.6)
        ax.set_yticks(y)
        ax.set_yticklabels(d["partner"])
        xmax = float(d["fold"].max()) if len(d) else 1.0
        ax.set_xlim(0, max(xmax, 1.0) * 1.55)
        for yi, row in zip(y, d.itertuples()):
            ax.text(row.fold + 0.02 * xmax, yi, f"{_count(row.observed)} / {_count(row.expected)}", va="center",
                    ha="left", fontsize=(font_size or FS.FONT_SIZE) - 1, color="#333333")
        ax.set_xlabel(f"fold within {r:g} µm (observed / expected pairs)")
        ax.set_ylim(-0.6, max(len(d), 1) - 0.4)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout()
    paths = FS.save_figure(fig, prefix, dpi=dpi, formats=formats)
    return [str(p) for p in paths], {"radii": radii, "n_shown": {r: len(d) for r, d in shown.items()}}


def caption(table, gene, info, area, dataset, top, min_pairs, min_molecules, window, n_windows):
    """The caption of one focal gene's figure, plain text."""
    d = table[table["focal"] == gene]
    na, total = float(d["focal_molecules"].iloc[0]), float(d["region_molecules"].iloc[0])
    lost = (f" The region spans {n_windows} windows of {window:g} µm; pairs that cross a window edge are not counted, "
            "in the observed and the expected counts alike." if n_windows > 1 else "")
    return (f"Genes found near {gene} more often than expected, in {area} ({total:,.0f} molecules, {na:,.0f} of "
            f"{gene}). One panel per radius: the up to {top} partner genes with the highest fold, among those with at "
            f"least {min_pairs:g} observed pairs and {min_molecules:g} molecules in the region. A pair is a molecule "
            f"of {gene} and a molecule of the partner gene at most that many µm apart; the same molecule is never "
            "paired with itself. The numbers beside a bar are the observed and the expected pairs. Expected: the "
            f"molecules found around {gene} taken as a random draw from all molecules of the region, so each gene "
            "gets its share of the region. Fold = observed / expected; the line marks 1. The pairs are counted by "
            f"punkst (cooccurrence).{lost} No test: molecules of one cell lie together and are not independent, so "
            "read the fold with its counts. A high fold says the two genes lie in the same or in neighbouring cells "
            f"here, not why. Dataset: {dataset}.\n")


# ---------------------------------------------------------------- the script

def region_features(rois, box):
    """([(title, feature)], text for the caption, (xmin, ymin, xmax, ymax)) of the ROI files or the box."""
    from cartoagent_lite import composition as C
    from cartoagent_lite import regions as R
    if bool(rois) == bool(box):
        raise NeighboursError("Give the region once: --rois FILE or --box xmin,ymin,xmax,ymax.")
    try:
        if box:
            plan = C.plan((), [C.parse_box(f"box={box}")])
            area = f"the box {box} µm"
        else:
            plan = C.plan(rois, [])
            names = [n for n, _ in plan]
            area = (f"the region {names[0]}" if len(names) == 1 else
                    f"the {len(names)} regions {', '.join(names[:4])}{' ...' if len(names) > 4 else ''} taken together")
    except (C.CompositionError, R.RegionsError) as e:
        raise NeighboursError(str(e)) from None
    feats = [f for _n, fs in plan for f in fs]
    xs, ys = [], []
    for _t, f in feats:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            xs += [float(p[0]) for p in poly[0]]
            ys += [float(p[1]) for p in poly[0]]
    return feats, area, (min(xs), min(ys), max(xs), max(ys))


def _parser():
    p = argparse.ArgumentParser(
        prog="gene_neighbours.py",
        description="Which genes are found near a gene more often than expected, within a few radii, in a region of "
                    "a deployed Dataset. The pairs of molecules are counted by punkst (cooccurrence, punkst v0.1.6 "
                    "or newer); this script adds the expected counts and the fold. Writes a table, one plain figure "
                    "per focal gene with its caption file, and a settings file. No test is run.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a "
                        "CartoStore id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--genes", required=True, metavar="GENE[,GENE]",
                   help=f"the focal genes, at most {MAX_GENES} (a figure each)")
    p.add_argument("--rois", nargs="+", default=[], metavar="FILE",
                   help="ROI files (CartoScope GeoJSON, µm); all their ROIs together are the region")
    p.add_argument("--box", metavar="xmin,ymin,xmax,ymax", help="a box in µm as the region")
    p.add_argument("--radii", nargs="+", type=float, default=list(DEFAULT_RADII), metavar="R",
                   help="the radii in µm, increasing (default 5 10 20: within a cell, the next cell, a small "
                        "neighbourhood); a radius counts every pair up to it")
    p.add_argument("--window-size", type=float, default=DEFAULT_WINDOW, metavar="UM",
                   help=f"width of punkst's square windows in µm (default {DEFAULT_WINDOW:g}); only pairs inside "
                        "one window are counted, and the grid starts at the lower left corner of the region's box")
    p.add_argument("--min-pairs", type=float, default=DEFAULT_MIN_PAIRS,
                   help=f"a partner with fewer observed pairs is not ranked or drawn (default {DEFAULT_MIN_PAIRS})")
    p.add_argument("--min-molecules", type=float, default=DEFAULT_MIN_MOLECULES,
                   help="a focal or partner gene with fewer molecules in the region is not ranked or drawn "
                        f"(default {DEFAULT_MIN_MOLECULES})")
    p.add_argument("--top", type=int, default=DEFAULT_TOP,
                   help=f"partners drawn per radius (default {DEFAULT_TOP})")
    p.add_argument("--threads", type=int, default=4, help="threads for punkst (default 4)")
    p.add_argument("--no-plot", action="store_true", help="no figure")
    p.add_argument("--font-size", type=float, default=6.5, help="font size in pt (default 6.5)")
    p.add_argument("--dpi", type=int, default=300, help="PNG resolution (default 300)")
    p.add_argument("--out-dir", default="results/gene_neighbours", metavar="DIR",
                   help="the results folder (default results/gene_neighbours)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--name", default="region", help="first part of the file names (default region)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    return p


def _run(args):
    from cartoagent_lite import composition as C
    from cartoagent_lite import punkst_run as pr
    from cartoagent_lite import regions as R
    from cartoagent_lite import roi_sums as rs
    from cartoagent_lite.tables import write_tsv
    focal = list(dict.fromkeys(g.strip() for g in args.genes.split(",") if g.strip()))
    radii = [float(r) for r in args.radii]
    if not focal or len(focal) > MAX_GENES:
        raise NeighboursError(f"Give one to {MAX_GENES} focal genes in --genes, separated by commas.")
    if any(r <= 0 for r in radii) or any(b <= a for a, b in zip(radii, radii[1:])):
        raise NeighboursError("--radii must be positive and increasing, for example --radii 5 10 20.")
    if args.window_size < MIN_WINDOW_RADII * radii[-1]:
        raise NeighboursError(f"--window-size must be at least {MIN_WINDOW_RADII} times the largest radius "
                              f"({MIN_WINDOW_RADII * radii[-1]:g} µm here), or too many pairs cross a window edge.")
    if args.min_pairs < 0 or args.min_molecules < 0 or args.top < 1 or args.font_size <= 0:
        raise NeighboursError("--min-pairs and --min-molecules must be 0 or more, --top at least 1 and --font-size "
                              "above 0.")
    feats, area, bounds = region_features(args.rois, args.box)
    catalog, dataset = C._open(args.dataset, args.catalog_dir)
    binary = pr.require(pr.ensure(args.work, args.punkst, note=lambda m: print(m, flush=True)), [SUBCOMMAND])
    pr.require_v016(binary, SUBCOMMAND)
    src = R.molecules_source(catalog)
    wdir = Path(args.work) / "gene_neighbours" / C._safe(catalog.address.catalog_id)
    wdir.mkdir(parents=True, exist_ok=True)
    prefix = wdir / C._safe(args.name)
    geo = rs.region_file(feats, f"{prefix}.rois.geojson")
    for ext in (".window_pairs.tsv", ".window_marginals.tsv", ".windows.json"):
        Path(f"{prefix}{ext}").unlink(missing_ok=True)
    n_windows = (max(1, math.ceil((bounds[2] - bounds[0]) / args.window_size))
                 * max(1, math.ceil((bounds[3] - bounds[1]) / args.window_size)))
    if n_windows > 1:
        print(f"note: the region's box is wider than one window of {args.window_size:g} µm ({n_windows} windows); "
              "pairs that cross a window edge are not counted", file=sys.stderr)
    print(f"punkst counts the pairs of molecules within {', '.join(f'{r:g}' for r in radii)} µm in {area} from "
          f"{src}", flush=True)
    pargs = pr.cooccurrence_args(src, prefix, radii, args.window_size, roi_file=geo,
                                 window_origin=(bounds[0], bounds[1]), threads=args.threads, temp_dir=wdir)
    pr.run(binary, pargs, log=f"{prefix}.punkst.log")
    molecules, records = read_marginals(f"{prefix}.window_marginals.tsv")
    if not molecules:
        raise NeighboursError("There is no molecule inside the region given; check its coordinates (µm).")
    missing = [g for g in focal if g not in molecules]
    if len(missing) == len(focal):
        raise NeighboursError(f"The region holds no molecule of {', '.join(missing)}; check the gene names.")
    for g in missing:
        print(f"note: the region holds no molecule of {g}; no rows for it", file=sys.stderr)
    focal = [g for g in focal if g in molecules]
    unit = all(abs(molecules[g] - records[g]) < 0.5 for g in molecules)
    try:
        meta = json.loads(Path(f"{prefix}.windows.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    table = neighbours(read_pairs(f"{prefix}.window_pairs.tsv", focal), molecules, focal, radii, args.min_pairs,
                       args.min_molecules)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / C._safe(args.name)
    paths = [str(write_tsv(table, f"{stem}.gene_neighbours.tsv"))]
    total = float(sum(molecules.values()))
    mid = radii[len(radii) // 2]
    shown = []
    for g in focal:
        if too_few(table, g):
            print(f"note: {g} has only {molecules[g]:,.0f} molecules in the region, fewer than --min-molecules "
                  f"{args.min_molecules:g}: it is not ranked or drawn (its row in the table says {TOO_FEW})",
                  file=sys.stderr)
            continue
        d = top_rows(table, g, mid, 8)
        print(f"{g}: {molecules[g]:,.0f} molecules of {total:,.0f}; within {mid:g} µm: "
              + (", ".join(f"{r.partner} x{r.fold:.1f} ({_count(r.observed)}/{_count(r.expected)})"
                           for r in d.itertuples()) or "no partner reaches the thresholds"))
        if args.no_plot:
            continue
        try:
            figs, info = draw(table, g, f"{stem}.{C._safe(g)}.gene_neighbours", args.top, args.font_size, args.dpi)
        except NeighboursError as e:
            print(f"note: {e}", file=sys.stderr)
            continue
        cap = Path(f"{stem}.{C._safe(g)}.gene_neighbours.caption.md")
        cap.write_text(caption(table, g, info, area, dataset, args.top, args.min_pairs, args.min_molecules,
                               args.window_size, n_windows), encoding="utf-8")
        paths += figs + [str(cap)]
        shown.append(g)
    lines = [f"dataset: {dataset}", f"molecule file: {src}", f"region: {area} ({geo})",
             f"region's box: {', '.join(f'{v:g}' for v in bounds)} µm; molecules inside: {total:,.0f} of "
             f"{len(molecules)} genes",
             "focal genes: " + ", ".join(f"{g} ({molecules[g]:,.0f} molecules"
                                         + (f"; {TOO_FEW}, not ranked or drawn)" if too_few(table, g) else ")")
                                         for g in focal),
             "radii: " + ", ".join(f"{r:g}" for r in radii) + " µm (--radii); a radius holds every pair up to it, "
             "the radius itself included",
             f"window: {args.window_size:g} µm (--window-size), grid origin {bounds[0]:g}, {bounds[1]:g} (the lower "
             f"left corner of the region's box); windows with molecules: {meta.get('n_windows', 'not reported')}; "
             "only pairs inside one window are counted",
             f"ranked partners: at least {args.min_pairs:g} observed pairs (--min-pairs) and {args.min_molecules:g} "
             "molecules in the region (--min-molecules); the table holds every gene. A focal gene with fewer "
             "molecules than --min-molecules is not ranked or drawn",
             f"partners drawn per radius: {args.top} (--top); figures: " + (", ".join(shown) or "none"),
             "self pairs: punkst pairs each molecule with itself; one pair per molecule of the focal gene is taken "
             "out of the focal gene's own row" + ("" if unit else "; some records of this Dataset hold more than one "
                                                  "molecule, so that row is approximate"),
             "expected = (pairs from the focal gene to any molecule within the radius) x (molecules of the partner) "
             "/ (molecules of the region - 1)",
             "inside the region: " + rs.INSIDE_RULE.replace("inside a region ", ""),
             f"punkst: {binary}", "command: punkst " + " ".join(str(a) for a in pargs), "",
             "Counted by punkst; this script adds the expected counts and the fold. No test is run: molecules are "
             "not independent observations."]
    st = Path(f"{stem}.gene_neighbours.settings.txt")
    st.write_text("\n".join(lines) + "\n", encoding="utf-8")
    paths.append(str(st))
    for p_ in paths:
        print(p_)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: gene_neighbours.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import composition as C
    from cartoagent_lite import dotplot as dp
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except cartostore.StoreError as e:
        msg = str(e)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (NeighboursError, C.CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, SumsError: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError", "SumsError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Genes found near a gene"))
