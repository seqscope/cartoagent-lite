#!/usr/bin/env python3
# Provenance: the weights of a molecule (slots), the composition table and its one-line summary are moved from
#   cartoagent cartoagent/summaries.py (slots, composition, composition_summary), and the choice of the
#   bar segments from cartoagent/commands/plot.py (composition_bars), MIT, at 4c064bee. Transform: adapt (errors
#   are CompositionError, notes go to a `note` callback, a layer is the small Layer below instead of cartoagent's
#   Dataset layer). The several-layer molecule table read with punkst, the plain bar figure, the caption, the
#   settings file and the script are new. The join of a cell model's cluster labels to the molecules (attach_cells,
#   NO_CELL, CELL_MARGIN) is moved from cartoagent/molecules.py (attach_cell_layer) at 345257e. See PROVENANCE.tsv.
"""composition — what regions are made of: the share of molecules each factor of a model has inside each region.

    python3 cartoagent_lite/composition.py --dataset ADDRESS --models MODEL[,MODEL] \
        --rois FILE [FILE ..] [--box NAME=xmin,ymin,xmax,ymax ..] [--out-dir DIR] [--work DIR]

A region is an ROI of an ROI file (CartoScope GeoJSON, µm; every ROI of every file is one region, named by its
title) or a box.

Which route (the settings file names the one used):
- pixel models only, no --groups: one `punkst tiles2rois` call sums every region and model (punkst v0.1.6 or newer;
  cartoagent_lite.roi_sums). No molecule table is downloaded. Which molecules are inside a region is punkst's
  decision (a 0.01 µm grid, the outline included, holes left out). Without any punkst the molecules are read with
  Python by the same rule, so the sums are the same.
- a `-cell` layer, --groups, or a punkst v0.1.5: the molecule table, as below. That table is cut by a region's
  outer outline only (corners and molecules on a 0.1 µm grid), so for a region with a hole it also counts the
  molecules inside the hole; for a region without a hole a few molecules can differ: on the outline, or exactly on
  the edge of a PMTiles tile (punkst v0.1.6 tiles2rois, and the Python reader by its rule, leave those out).
One line `sums per region: ...` says which route was used. On every route the same label check runs: when fewer than
half of the molecules of a region carry a label of a model the run stops, unless --allow-partial-labels (then a note,
and a line in the settings file).

The molecule table: the molecules inside each region are read with punkst from the Dataset's molecule file, with
the labels of every model asked for (`molecule_table`: one table, columns x y gene count roi and, per model,
<model>_K1 <model>_P1 .. _K3 _P3: the three most probable factors of the molecule's pixel and their
probabilities). A model decoded per pixel is read from those columns (factor models, and the pixel layer of a
cell model). The clusters of segmented cells are the layer `<cell model>-cell`: each molecule takes the cluster of
the cell it lies in (columns <layer>_K1 and _P1 only). The molecule file gives each molecule's cell id; the cluster
of each cell is read with punkst from the cell model's file of cells (its column topK), for the box of the region
plus 60 µm. A molecule in no cell, or in a cell that has no cluster, has no label of that layer.

Weights (the same as cartoagent's `composition`):
- weighted (default): a molecule adds count x P to each of its up to three factors;
- --hard: a molecule adds its count to its most probable factor only.

Table <name>.composition.tsv, one row per region, model and factor (zero rows included, so regions line up):
roi layer K name color mass n_molecules fraction coverage total_count labeled_mass.
mass = the summed weight of factor K; fraction = mass / labeled_mass (the share shown); labeled_mass = the mass of
all factors; total_count = the molecules of the region; coverage = labeled_mass / total_count; n_molecules = the
molecules whose most probable factor is K. Every share rests on these counts: read them with the share.

--groups GROUPS.tsv merges the labels into label groups first (groups.py has the file's form): a molecule's labels
that fall in one group are added up, and the table has one row per group (K = the group's number, name and colour
the group's) with the columns groups, members (the layer's own K in the group) and background.

Some of the molecules, and parts of a region (both read the molecule table; select_molecules):
- --mask LAYER:K,K keeps the molecules whose top label (K1) in LAYER is one of K, --mask-not leaves them out. The mask
  is always by top label, also when the table is weighted by probabilities; every sum, share and coverage is then over
  the kept molecules (total_count = the kept molecules).
- --by COLUMN[:CUT,CUT] splits every region by a property of the molecule: one block of rows per region and part,
  `roi` = '<region> <part>', with the columns region, by and part at the end. The parts add up to the region.
- --pool NAME puts all regions together as one; a molecule in several of them counts once, or with --count-overlaps once
  in every region that holds it (the sum over the regions). Where the molecule table is read a note says how many
  molecules lie in more than one region; punkst's own sums do not tell it, so there the rule is stated.
With any of these three the molecules inside a hole of a region are taken out of the molecule table (punkst
tiles2rois' rule), so the sums are those of the route without a table, up to the few molecules on an outline or a
tile edge named above.

--exclude-labels LAYER:K,K and --within LAYER:K,K add a relative share beside `fraction`: fraction_rel = mass / the
mass of the labels that stay, empty for the labels left out, and fraction_rel_of says what it is a share of
(add_relative). `fraction` stays the share of all labelled mass.

stack, pool_samples, share_names and label_lists are the tables of several Samples and the label lists of
cartoagent's `composition`, kept here because they are pure table work; this script opens one Sample.

Other results (plain files in --out-dir): <name>.composition.summary.tsv (per region and model the top factors),
<name>.composition.{png,pdf} (bars, no caption text in the figure), <name>.composition.caption.md and
<name>.composition.settings.txt (the values used). Working files (punkst's tables) go to --work.
Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).

Shares describe; they are not tests. Two regions of one Sample are one observation each.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas", "matplotlib")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

COMPOSITION_COLS = ["roi", "layer", "K", "name", "color", "mass", "n_molecules", "fraction", "coverage"]
SUMMARY_COLS = ["roi", "layer", "top_factors", "classified_pct", "unassigned_pct", "total_count", "n_genes"]
MISSING_HEX = "#808080"
SLOTS = ("K1", "P1", "K2", "P2", "K3", "P3")
BASE_COLS = ["x", "y", "gene", "count"]
DEFAULT_TOP = 10              # factors drawn per model before the rest is one grey 'other' segment
DEFAULT_MIN_FRACTION = 0.01   # a factor below this share in every region goes to 'other'
BAR_KINDS = ("stacked", "grouped")
NO_CELL = ("UNASSIGNED", "", "nan", "NA", "-1")   # cell_id values that mean "in no cell"
CELL_MARGIN = 60.0            # µm around a region when the cells are read (a cell can straddle the edge)
CELL_SUFFIX = "-cell"         # '<cell model>-cell': the clusters of segmented cells
REGION_COLORS = ("#4477aa", "#ee6677", "#228833", "#ccbb44", "#66ccee", "#aa3377", "#bbbbbb", "#222222")
ALLOW_OPTION = "--allow-partial-labels"   # the option that lets a run go on when most molecules carry no label


class CompositionError(ValueError):
    """A stop with one sentence for the user."""


def _quiet(fmt, *args):
    pass


def _note(fmt, *args):
    sys.stdout.flush()
    print("note: " + (fmt % args if args else fmt), file=sys.stderr)


@dataclass
class Layer:
    """One set of labels in a molecule table: id (the columns are <id>_K1 ..), the number of labels, {K: name} and
    {K: '#rrggbb'}."""
    id: str
    n_labels: int = 0
    names: dict = field(default_factory=dict)
    colors: dict = field(default_factory=dict)


# ---------------------------------------------------------------- the sums

def slots(df, lid, hard=False):
    """[(K int array, w float array)] per label slot of a layer; w = 0 where missing. Weighted (default): w_i =
    count * P_i for K_i >= 0 and P_i > 0, over the slots the table has (up to 3). hard: one slot, w = count for
    K1 >= 0."""
    cnt = df["count"].to_numpy(dtype=float)
    if f"{lid}_K1" not in df.columns:
        raise CompositionError(f"molecule table has no columns for layer '{lid}'")
    out = []
    for i in ((1,) if hard else (1, 2, 3)):
        kc, pc = f"{lid}_K{i}", f"{lid}_P{i}"
        if kc not in df.columns:
            break
        k = df[kc].to_numpy().astype(np.int64)
        if hard:
            w = np.where(k >= 0, cnt, 0.0)
        else:
            p = df[pc].to_numpy(dtype=float)
            w = np.where((k >= 0) & (p > 0), cnt * p, 0.0)
        out.append((np.where(w > 0, k, -1), w))
    return out


def gene_mass(table, slot_list, n):
    """Genes by labels of a molecule table from weights: gene, '0' .. 'n-1' (floats), each (K, w) pair of
    slot_list (slots(...)) adding w to the molecule's gene and label K. Every gene of the table is a row; genes
    sorted. Moved from cartoagent/summaries.py (pseudobulk)."""
    genes = table["gene"].astype(str).to_numpy()
    uniq, gi = np.unique(genes, return_inverse=True)
    mat = np.zeros(len(uniq) * n)
    for k, w in slot_list:
        ok = k >= 0
        mat += np.bincount(gi[ok] * n + k[ok], weights=w[ok], minlength=len(uniq) * n)
    t = pd.DataFrame(mat.reshape(len(uniq), n), columns=[str(k) for k in range(n)])
    t.insert(0, "gene", uniq)
    return t


def n_labels(lay, ks, note=_quiet):
    """Label count of a layer: its declared n_labels, widened to the largest K seen (with a note)."""
    n = lay.n_labels or 0
    kmax = max((int(k.max()) for k in ks if len(k)), default=-1)
    if kmax >= n:
        note("%s: label %d >= n_labels %d; widening", lay.id, kmax, n)
        n = kmax + 1
    return n


def names_colors(lay, n):
    """([name of K], [colour of K]) for K = 0..n-1: str(K) and grey where the layer gives none."""
    names, col = lay.names or {}, lay.colors or {}
    return [names.get(k, str(k)) for k in range(n)], [col.get(k, MISSING_HEX) for k in range(n)]


def composition(table, layers, hard=False, identity=None, note=_quiet):
    """Long table roi layer K name color mass n_molecules fraction coverage total_count labeled_mass (+ the
    `identity` columns, the same value in every row) of a molecule table (columns count, roi, <layer>_K1 ..) for
    `layers` (Layer objects). One row per K in 0..n_labels-1 (zero mass included, so regions line up);
    n_molecules = rows with K1 == K."""
    rows = []
    for ly in layers:
        if f"{ly.id}_K1" not in table.columns:
            raise CompositionError(f"molecule table has no columns for layer '{ly.id}'")
    for roi_name, g in table.groupby("roi", sort=False, observed=True):
        total = float(g["count"].sum())
        for ly in layers:
            sl = slots(g, ly.id, hard)
            n = n_labels(ly, [k for k, _ in sl], note)
            mass = np.zeros(n)
            for k, w in sl:
                ok = k >= 0
                mass += np.bincount(k[ok], weights=w[ok], minlength=n)
            k1 = g[f"{ly.id}_K1"].to_numpy().astype(np.int64)
            nmol = np.bincount(k1[k1 >= 0], minlength=n)
            lab = mass.sum()
            names, colors = names_colors(ly, n)
            rows.append(pd.DataFrame({
                "roi": roi_name, "layer": ly.id, "K": np.arange(n), "name": names, "color": colors,
                "mass": mass, "n_molecules": nmol, "fraction": mass / lab if lab > 0 else np.nan,
                "coverage": lab / total if total > 0 else np.nan, "total_count": total, "labeled_mass": lab,
                **(identity or {})}))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=COMPOSITION_COLS)


def composition_from_sums(sums, layers, hard=False, identity=None, note=_quiet):
    """The composition table (as `composition` gives it) from the sums of one `punkst tiles2rois` call
    (cartoagent_lite.roi_sums.Sums; the model names of the sums are the layer ids): mass = soft_mass (count x P
    over the three most probable factors), or hard_count with hard; n_molecules = hard_count. A region without
    molecules has no rows. attrs: n_genes {region: genes with a molecule}, labelled {region: {layer: share}},
    empty [regions without molecules]."""
    rows, ngen, labelled, empty = [], {}, {}, []
    fac = sums.factors
    for region in sums.regions:
        total = sums.total(region)
        if total <= 0:
            empty.append(region)
            continue
        ngen[str(region)] = sum(1 for v in sums.genes[region].values() if v > 0)
        for ly in layers:
            g = fac[(fac["roi"] == region) & (fac["model"] == ly.id)]
            un = float(g["unassigned_count"].iloc[0]) if len(g) else total
            g = g[g["K"] >= 0]
            ks = g["K"].to_numpy(dtype=np.int64)
            n = n_labels(ly, [ks], note)
            mass, nmol = np.zeros(n), np.zeros(n, dtype=np.int64)
            mass[ks] = g["hard_count" if hard else "soft_mass"].to_numpy(dtype=float)
            nmol[ks] = np.rint(g["hard_count"].to_numpy(dtype=float)).astype(np.int64)
            lab = mass.sum()
            names, colors = names_colors(ly, n)
            labelled.setdefault(region, {})[ly.id] = round((total - un) / total, 6)
            rows.append(pd.DataFrame({
                "roi": region, "layer": ly.id, "K": np.arange(n), "name": names, "color": colors,
                "mass": mass, "n_molecules": nmol, "fraction": mass / lab if lab > 0 else np.nan,
                "coverage": lab / total, "total_count": total, "labeled_mass": lab, **(identity or {})}))
    out = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=COMPOSITION_COLS)
    out.attrs.update(n_genes=ngen, labelled=labelled, empty=empty)
    return out


def add_regions(sums, name):
    """The roi_sums.Sums of several regions added up as one region `name`: a molecule in several of them counts once per
    region (--count-overlaps). To count it once, let punkst tiles2rois read the regions as one (its pool id)."""
    from cartoagent_lite import roi_sums as RS
    genes, fac, gf = {}, sums.factors, sums.gene_factors
    for r in sums.regions:
        for g, n in sums.genes.get(r, {}).items():
            genes[g] = genes.get(g, 0.0) + n
    total, rows = float(sum(genes.values())), []
    for model in dict.fromkeys(fac["model"]):
        f = fac[fac["model"] == model]
        first = f.drop_duplicates("roi").set_index("roi")["unassigned_count"]
        t = f.groupby("K", sort=True)[["hard_count", "soft_mass", "p1_mass"]].sum().reset_index()
        rows.append(t.assign(roi=name, model=model, total_count=total,       # no row of a region: nothing labelled there
                             unassigned_count=sum(float(first.get(r, sums.total(r))) for r in sums.regions)))
    fac = pd.concat(rows, ignore_index=True)[RS.FACTOR_COLS] if rows else pd.DataFrame(columns=RS.FACTOR_COLS)
    if len(gf):
        gf = gf.groupby(["model", "K", "gene"], sort=False)[["hard_count", "soft_mass", "p1_mass"]].sum().reset_index()
        gf = gf.assign(roi=name)[RS.GENE_FACTOR_COLS]
    return RS.Sums([name], {name: genes}, fac, gf, sums.route, sums.files)


def summary(comp, table=None, top=3, genes=None, n_genes=5, roi_genes=None):
    """One row per (roi, layer) of a composition table: top_factors = the `top` labels by mass as 'K:name=pct%'
    joined by ' | ' (pct = 100 * fraction; zero-mass labels left out), classified_pct = 100 * coverage and
    unassigned_pct = 100 - classified_pct (shares of the region's total count), total_count, n_genes (distinct
    genes of the region in `table`, when given; else roi_genes {roi: n}). genes: {layer: {K: [genes]}} adds
    top_genes = 'K: g1,g2 | K: ..' for the same labels, n_genes genes each."""
    ngen = ({str(r): int(g["gene"].nunique()) for r, g in table.groupby("roi", sort=False, observed=True)}
            if table is not None and len(table) else {str(k): v for k, v in (roi_genes or {}).items()})
    rows = []
    for (roi, lid), g in comp.groupby(["roi", "layer"], sort=False):
        t = g[g["mass"] > 0].sort_values(["mass", "K"], ascending=[False, True]).head(top)
        cov = float(g["coverage"].iloc[0]) if len(g) else float("nan")
        row = {"roi": roi, "layer": lid,
               "top_factors": " | ".join(f"{int(r.K)}:{r.name}={100 * r.fraction:.1f}%" for r in t.itertuples()),
               "classified_pct": 100 * cov, "unassigned_pct": 100 - 100 * cov,
               "total_count": float(g["total_count"].iloc[0]) if "total_count" in g else np.nan,
               "n_genes": ngen.get(str(roi), np.nan)}
        if genes is not None:
            gl = genes.get(lid) or {}
            row["top_genes"] = " | ".join(f"{int(r.K)}: {','.join(gl.get(int(r.K), [])[:n_genes])}"
                                          for r in t.itertuples())
        rows.append(row)
    cols = SUMMARY_COLS + (["top_genes"] if genes is not None else [])
    return pd.DataFrame(rows, columns=cols)


# ---------------------------------------------------------------- shares of some of the labels (--exclude-labels, --within)

RELATIVE_COLS = ["fraction_rel", "fraction_rel_of"]


def parse_relative(exclude=(), within=()):
    """{layer: (option, {K})} of the texts 'LAYER:K,K' of --exclude-labels and --within; one of them, once, per
    layer."""
    from cartoagent_lite import molecules as M
    try:
        specs = M.parse_masks(within, exclude, names=("--within", "--exclude-labels"))
    except M.MoleculesError as e:
        raise CompositionError(str(e)) from None
    out = {}
    for lid, ks, keep in specs:
        if lid in out:
            raise CompositionError(f"--exclude-labels / --within name the layer {lid} twice; give one of them, once, "
                                   "per layer")
        out[lid] = ("--within" if keep else "--exclude-labels", ks)
    return out


def relative_text(option, ks):
    """What a relative share is a share of: 'labelled mass without labels 4, 21' or 'labelled mass of label 7'."""
    return ("labelled mass " + ("of" if option == "--within" else "without") + f" label{'s' if len(ks) != 1 else ''} "
            + ", ".join(str(k) for k in sorted(ks)))


def _kept_labels(lid, option, ks, valid, groups=None):
    """The K of the table that stay in a relative share. valid: the layer's labels; groups: {K: group number} when
    the rows are label groups, which stay or go whole."""
    given = f"{option} {lid}:{','.join(str(k) for k in sorted(ks))}"
    bad = sorted(set(ks) - set(valid))
    if bad:
        raise CompositionError(f"{given}: {', '.join(map(str, bad))} is not a label of {lid} "
                               f"({min(valid)}..{max(valid)})")
    kept = set(ks) if option == "--within" else set(valid) - set(ks)
    if groups is not None:
        for g in sorted({groups[k] for k in valid}):
            mine = {k for k in valid if groups[k] == g}
            if mine & kept and mine - kept:
                raise CompositionError(f"{given}: with --groups a group stays or goes whole, and one group holds the "
                                       f"labels {', '.join(map(str, sorted(mine)))}; name all of them or none")
        kept = {groups[k] for k in kept}
    if not kept:
        raise CompositionError(f"{given}: no label is left to take a share of")
    return kept


def add_relative(comp, spec, groups=None):
    """A composition table with the columns fraction_rel (a label's share of the mass of the labels that stay; empty
    for the labels left out and for a layer `spec` does not name) and fraction_rel_of (what it is a share of, in
    words). `fraction`, the share of all labelled mass, stays as it is. spec: parse_relative's, with the layer ids of
    the table; groups: {layer: {K: group number}} for a table of label groups (`--groups`)."""
    if not spec:
        return comp
    comp = comp.copy()
    for lid in spec:
        if lid not in set(comp["layer"]):
            raise CompositionError(f"{spec[lid][0]} {lid}:..: {lid} is not one of the layers of the table "
                                   f"({', '.join(dict.fromkeys(comp['layer'].astype(str)))})")
    rel, text = np.full(len(comp), np.nan), np.full(len(comp), "", dtype=object)
    layer, k, mass = comp["layer"].astype(str).to_numpy(), comp["K"].to_numpy(dtype=int), comp["mass"].to_numpy(float)
    bar = comp.groupby([c for c in ("dataset", "sample", "roi", "layer") if c in comp.columns], sort=False,
                       observed=True, dropna=False).ngroup().to_numpy()
    for lid, (option, ks) in spec.items():
        mine = layer == lid
        gmap = (groups or {}).get(lid)
        kept = _kept_labels(lid, option, ks, sorted(gmap) if gmap else sorted(set(k[mine].tolist())), gmap)
        stay = mine & np.isin(k, sorted(kept))
        total = np.bincount(bar[stay], weights=mass[stay], minlength=int(bar.max()) + 1)[bar]
        ok = stay & (total > 0)
        rel[ok] = mass[ok] / total[ok]
        text[mine] = relative_text(option, ks)
    comp["fraction_rel"], comp["fraction_rel_of"] = rel, text
    return comp


# ---------------------------------------------------------------- the tables of several Samples

def share_names(df, k, name, color=None, by=()):
    """Fill a name that is only the number of its label (and a colour that is MISSING_HEX) from the first row of the
    same label, and the same `by` columns, that has a real one: the Samples of one fit share their labels, but a
    Sample's Catalog may name only some of them."""
    df = df.copy()
    keys = [*by, k]
    key = pd.MultiIndex.from_frame(df[keys].astype(str))
    for col, bare in ((name, df[name].astype(str) == df[k].astype(str)),
                      (color, df[color].isna() | (df[color] == MISSING_HEX) if color else None)):
        if col is None or not bare.any() or bare.all():
            continue
        real = pd.Series(df[col].to_numpy()[~bare], index=key[~bare])
        real = real[~real.index.duplicated()]
        found = real.reindex(key[bare]).to_numpy()
        df.loc[bare, col] = np.where(pd.isna(found), df.loc[bare, col].to_numpy(), found)
    return df


def stack(tables, shared=()):
    """The composition tables of several Samples, one after the other. For the layers in `shared` (their labels mean
    the same in every Sample) each block of rows gets every K up to the largest number of labels of any Sample: an
    added row has mass 0, n_molecules 0 (missing when the block's are missing), fraction 0 and the block's own
    coverage, total_count and labeled_mass; names go through share_names. Tables of label groups are only joined."""
    tables = [t for t in tables if len(t)]
    if not tables:
        return pd.DataFrame(columns=COMPOSITION_COLS)
    if any("groups" in t.columns for t in tables) or not shared:
        return pd.concat(tables, ignore_index=True)
    n = {lay: max((int(t.loc[t["layer"] == lay, "K"].max()) + 1 for t in tables if (t["layer"] == lay).any()),
                  default=0) for lay in shared}
    blocks = []
    for t in tables:
        if all(set(range(n[lay])) <= set(g["K"]) for (_, lay), g in
               t.groupby(["roi", "layer"], sort=False, observed=True) if lay in n):
            blocks.append(t)
            continue
        for (_, lay), g in t.groupby(["roi", "layer"], sort=False, observed=True):
            blocks.append(g)
            miss = sorted(set(range(n.get(lay, 0))) - set(g["K"]))
            if miss:
                add = g.iloc[[0] * len(miss)].copy()
                add["K"], add["name"], add["color"] = miss, [str(k) for k in miss], MISSING_HEX
                add["mass"], add["fraction"] = 0.0, 0.0 if float(g["labeled_mass"].iloc[0]) > 0 else np.nan
                if g["n_molecules"].notna().any():
                    add["n_molecules"] = 0
                blocks.append(add)
    out = pd.concat(blocks, ignore_index=True)
    sel = out["layer"].isin(list(shared))
    named = share_names(out[sel], "K", "name", "color", by=("layer",))
    out.loc[sel, "name"], out.loc[sel, "color"] = named["name"], named["color"]
    return out


def pool_samples(tables, name, shared=(), rois=None):
    """The composition tables of several Samples added up: mass, n_molecules, total_count and labeled_mass summed per
    (roi, layer, K), fraction = mass / labeled_mass, coverage = labeled_mass / total_count. Molecules of different
    Samples are different molecules, so this is the table of all of them together. `sample` = name; every other column
    from the first row of the label; n_molecules is missing when one Sample's is. rois: the order of the regions."""
    df = stack([t.assign(_t=i) for i, t in enumerate(tables)], shared)
    if not len(df):
        return df
    bar, keys = ["roi", "layer"], ["roi", "layer", "K"]
    for c in bar:
        df[c] = df[c].astype(str)
    tot = df.drop_duplicates(["_t", *bar]).groupby(bar, sort=False)[["total_count", "labeled_mass"]].sum()
    g = df.groupby(keys, sort=False)
    out = df.drop_duplicates(keys).drop(columns="_t")
    at = pd.MultiIndex.from_frame(out[keys])
    out["mass"] = g["mass"].sum().reindex(at).to_numpy()
    if df["n_molecules"].notna().all():
        out["n_molecules"] = g["n_molecules"].sum().reindex(at).to_numpy().astype(np.int64)
    else:
        missing = df["n_molecules"].isna().groupby([df[c] for c in keys], sort=False).any().reindex(at).to_numpy()
        added = pd.array(g["n_molecules"].sum().reindex(at).to_numpy(), dtype="Int64")
        added[missing] = pd.NA
        out["n_molecules"] = added
    tot = tot.reindex(pd.MultiIndex.from_frame(out[bar]))
    total, lab = tot["total_count"].to_numpy(float), tot["labeled_mass"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out["fraction"] = np.where(lab > 0, out["mass"].to_numpy(float) / lab, np.nan)
        out["coverage"] = np.where(total > 0, lab / total, np.nan)
    out["total_count"], out["labeled_mass"] = total, lab
    if "sample" in out.columns:
        out["sample"] = name
    order_r = {r: i for i, r in enumerate([str(r) for r in rois or []] or dict.fromkeys(df["roi"]))}
    order_l = {lay: i for i, lay in enumerate(dict.fromkeys(df["layer"]))}
    rank = pd.DataFrame({"r": out["roi"].map(order_r), "l": out["layer"].map(order_l), "k": out["K"]})
    return out.loc[rank.sort_values(["r", "l", "k"], kind="stable").index].reset_index(drop=True)


def label_lists(comp, least):
    """Rows name, ks, n: per (roi, layer) of a composition table the labels whose `fraction` is at least `least`,
    largest first (ties by K), as a named list 'K,K,K'. name = the layer, or '<roi> <layer>' when the table has
    several roi."""
    several = comp["roi"].astype(str).nunique() > 1
    rows = []
    for (roi, lay), g in comp.groupby(["roi", "layer"], sort=False, observed=True):
        g = g[(g["K"] >= 0) & (g["fraction"] >= least)].sort_values(["fraction", "K"], ascending=[False, True])
        rows.append({"name": f"{roi} {lay}" if several else str(lay), "ks": ",".join(str(int(k)) for k in g["K"]),
                     "n": len(g)})
    return pd.DataFrame(rows, columns=["name", "ks", "n"])


def bars(df, layers, rois, top, min_fraction, missing=False, keep=None, sort_k=False, order=None, last=None,
         note=_quiet):
    """The segments of each bar of a composition table. Returns (bars, kept, lumped): bars = [(roi, layer,
    coverage, [(K | 'other' | 'missing', width)])], kept = {layer: [K by total fraction]}, lumped = {layer: {K:
    max fraction}}. A label is kept when its largest fraction reaches min_fraction, the `top` first of them by
    summed fraction (0: all); the others are one 'other' segment. missing: widths are shares of all molecules and
    the unlabelled rest is a 'missing' segment. keep = {layer or '*': [K]}: labels always kept. order: None = by
    total fraction (by K with sort_k); 'given' = the order of the labels in `df`; 'share' = by total fraction with
    the K of last = {layer: {K}} at the end."""
    kept, lumped = {}, {}
    keep = keep or {}
    for lay in layers:
        d = df[df.layer == lay]
        mx = d.groupby("K")["fraction"].max()
        tot = d.groupby("K")["fraction"].sum().sort_values(ascending=False)
        auto = [k for k in tot.index if mx[k] >= min_fraction][:top] if top else \
            [k for k in tot.index if mx[k] >= min_fraction]
        forced = [k for k in keep.get(lay, []) + keep.get("*", []) if k in tot.index]
        absent = [k for k in keep.get(lay, []) if k not in tot.index]
        if absent:
            note("%s: --keep label(s) %s not in the table", lay, absent)
        keep_set = set(auto) | set(forced)
        keep_l = [k for k in tot.index if k in keep_set]
        if order == "given":
            kept[lay] = [int(k) for k in dict.fromkeys(d["K"]) if k in keep_set]
        elif order == "share":
            back = (last or {}).get(lay, set())
            kept[lay] = [int(k) for k in keep_l if int(k) not in back] + [int(k) for k in keep_l if int(k) in back]
        else:
            kept[lay] = sorted(int(k) for k in keep_l) if sort_k else [int(k) for k in keep_l]
        lumped[lay] = {int(k): float(mx[k]) for k in tot.index if k not in keep_set and mx[k] > 0}
    out = []
    for roi in rois:
        for lay in layers:
            d = df[(df.roi == roi) & (df.layer == lay)]
            if d.empty:
                continue
            cov = float(d["coverage"].iloc[0])
            scale = cov if missing else 1.0
            frac = d.groupby("K")["fraction"].sum()
            segs = [(k, float(frac.get(k, 0.0)) * scale) for k in kept[lay]]
            other = float(frac[[k for k in frac.index if int(k) in lumped[lay]]].sum()) * scale
            if other > 0:
                segs.append(("other", other))
            if missing and cov < 1:
                segs.append(("missing", 1 - cov))
            out.append((roi, lay, cov, segs))
    return out, kept, lumped


# ---------------------------------------------------------------- the molecule table of several models

def decode_id(catalog, model):
    """The prefix of a model's label columns in the molecule file (the Catalog entry's decode_id), or a stop when
    the model was not decoded per pixel."""
    entry = catalog.factor(model)
    dec = entry.get("decode_id")
    if not dec:
        raise CompositionError(f"Model {model} has no per-pixel labels in this Dataset's molecule file, so its "
                               "composition cannot be read here; give a factor model.")
    return str(dec)


def cell_model(catalog, layer):
    """The cell or square-bin model of the layer '<model>-cell', or None for another layer. Stops when the Catalog
    names no file of cells for that model (a square-bin model needs its file of squares, `boundaries`)."""
    from cartoagent_lite import position_labels as PL
    lid = str(layer)
    if not lid.endswith(CELL_SUFFIX):
        return None
    mid = lid[:-len(CELL_SUFFIX)]
    entry = catalog.factor(mid)
    pm = entry.get("pmtiles") if isinstance(entry.get("pmtiles"), dict) else {}
    have = pm.get("boundaries") if PL.family(entry) == "square" else (pm.get("cells") or pm.get("boundaries"))
    if not have:
        raise CompositionError(f"The Catalog names no file of cells for model {mid}, so the layer {lid} cannot be "
                               "read here.")
    return mid


def by_position(catalog, model, has_cell_ids):
    """True when the clusters of a '-cell' layer reach the molecules by position (position_labels): always for a
    square-bin model, and for a cell model when the molecules carry no cell id (Visium HD) or the Catalog names no
    file of cells. Otherwise they are joined on the molecule's cell id."""
    from cartoagent_lite import position_labels as PL
    entry = catalog.factor(model)
    pm = entry.get("pmtiles") if isinstance(entry.get("pmtiles"), dict) else {}
    if PL.family(entry) == "square":
        return True
    return bool(pm.get("boundaries")) and (not has_cell_ids or not pm.get("cells"))


def layer_of(catalog, model):
    """The Layer of a model, or of '<cell model>-cell': its id, the number of labels, names and colours from the
    Catalog's small tables."""
    from cartoagent_lite import datasets as D
    from cartoagent_lite import regions as R
    mid = cell_model(catalog, model) or model
    entry = catalog.factor(mid)
    names, _, colours = R.names_colours(catalog, mid)
    n = entry.get("n_factors")
    if not (isinstance(n, int) and not isinstance(n, bool) and n > 0):
        n = D.k_from_id(mid) or ((max(colours) + 1) if colours else 0)
    return Layer(str(model), int(n), dict(names), dict(colours))


# ---------------------------------------------------------------- the clusters of segmented cells

def in_cell(df):
    """Boolean array: the molecule's cell_id is a real id (NO_CELL lists the values that mean 'in no cell')."""
    if "cell_id" not in df.columns:
        return np.zeros(len(df), dtype=bool)
    return (df["cell_id"].notna() & ~df["cell_id"].astype(str).isin(NO_CELL)).to_numpy()


def attach_cells(df, lid, labels):
    """Add <lid>_K1 and <lid>_P1 to a molecule table from each molecule's cell: `labels` is a table cell_id, K
    (the cluster of each cell; rows without a K are dropped, the first row of a cell counts). A molecule in no
    cell, or in a cell without a cluster, gets K = -1 and P = 0. Returns {n_molecules, in_cell, labeled,
    unresolved_cells: molecules in a cell that has no cluster}."""
    lab = labels.dropna().drop_duplicates("cell_id")
    lut = pd.Series(pd.to_numeric(lab["K"], errors="coerce").values, index=lab["cell_id"].astype(str))
    cid = df["cell_id"].astype(str)
    k = cid.map(lut)
    inc = ~cid.isin(NO_CELL) & df["cell_id"].notna()
    unresolved = int((inc & k.isna()).sum())
    k = k.fillna(-1).astype("int16")
    df[f"{lid}_K1"] = k.values
    df[f"{lid}_P1"] = (k.values >= 0).astype("float32")
    return {"n_molecules": len(df), "in_cell": int(inc.sum()), "labeled": int((k >= 0).sum()),
            "unresolved_cells": unresolved}


def region_box(feats, pad=0.0):
    """(xmin, ymin, xmax, ymax) of a region's outlines ((title, feature) pairs), widened by pad µm."""
    from cartoagent_lite import regions as R
    pts = np.concatenate([r for _, f in feats for r in R.rings_of(f["geometry"])])
    return (float(pts[:, 0].min() - pad), float(pts[:, 1].min() - pad),
            float(pts[:, 0].max() + pad), float(pts[:, 1].max() + pad))


def cell_labels(binary, catalog, model, box, prefix, log=None, note=_quiet):
    """The cluster of each cell of a cell model inside a box: a table cell_id, K. `punkst export-pmtiles` of the
    model's file of cells (one point per cell with its id and its cluster, the column topK; binary None: the same
    table read with Python, cartoagent_lite.molecules) into <prefix>.tsv; a
    table left by an earlier run (<prefix>.done) is not read again. A cell the file gives no cluster has K empty,
    and a note says how many. Returns (table, info) with info = {source, cells, no_cluster}."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite.tables import read_tsv
    entry = catalog.factor(model)
    src = catalog.link(entry["pmtiles"]["cells"])
    done = Path(f"{prefix}.done")
    if not (done.exists() and Path(f"{prefix}.tsv").exists()):
        M.export(binary, src, prefix, box=box, log=log)
        done.write_text("complete\n")
    info = {"source": src, "cells": 0, "no_cluster": 0}
    if Path(f"{prefix}.tsv").stat().st_size == 0:
        return pd.DataFrame({"cell_id": [], "K": []}), info
    df = read_tsv(f"{prefix}.tsv", dtype={"cell_id": str})
    if "cell_id" not in df.columns:
        raise CompositionError(f"The file of cells of model {model} has no cell ids, so its clusters cannot be "
                               "joined to the molecules.")
    k = pd.to_numeric(df["topK"], errors="coerce") if "topK" in df.columns else pd.Series(np.nan, index=df.index)
    info.update(cells=len(df), no_cluster=int(k.isna().sum()))
    if info["no_cluster"]:
        note("%d of %d cells of %s near this region have no cluster; their molecules have no label",
             info["no_cluster"], info["cells"], model)
    return pd.DataFrame({"cell_id": df["cell_id"].astype(str).to_numpy(), "K": k.to_numpy(dtype=float)}), info


def parse_box(text):
    """'NAME=xmin,ymin,xmax,ymax' or 'xmin,ymin,xmax,ymax' (µm) -> (name, (xmin, ymin, xmax, ymax)); the name of
    an unnamed box is 'box'."""
    name, _, rest = str(text).rpartition("=")
    try:
        v = [float(x) for x in rest.split(",")]
    except ValueError:
        v = []
    if len(v) != 4 or v[0] >= v[2] or v[1] >= v[3]:
        raise CompositionError(f"--box must be NAME=xmin,ymin,xmax,ymax in µm with min < max, got '{text}'.")
    return (name.strip() or "box"), tuple(v)


def box_feature(name, box):
    """(title, GeoJSON feature) of a box, the form region_counts.plan_regions gives for an ROI."""
    x0, y0, x1, y1 = box
    ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
    return name, {"type": "Feature", "properties": {"title": name, "name": name},
                  "geometry": {"type": "MultiPolygon", "coordinates": [[ring]]}}


def plan(roi_files=(), boxes=()):
    """[(region name, [(title, feature)])]: one region per ROI of the ROI files, then one per box ((name, box)
    pairs). Two regions with one name are refused."""
    from cartoagent_lite import region_counts as rc
    out = rc.plan_regions(list(roi_files), pool=False) if roi_files else []
    for name, box in boxes:
        out.append((name, [box_feature(name, box)]))
    names = [n for n, _ in out]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise CompositionError(f"Two regions are named {dup[0]}; give each region its own name.")
    if not out:
        raise CompositionError("Give at least one region: --rois FILE or --box NAME=xmin,ymin,xmax,ymax.")
    return out


def read_layers(path, decodes, columns=BASE_COLS):
    """The molecules of one punkst table with the label columns of several models: `columns` (of x y gene count),
    then per model <model>_K1 <model>_P1 .. _K3 _P3. decodes: {model: prefix of its columns in the file}. A model
    the file keeps one label for gets K2, K3 = -1 and P2, P3 = 0. Stops when a model's columns are missing."""
    from cartoagent_lite import region_counts as rc
    from cartoagent_lite.tables import read_header
    hdr = [rc.RENAME.get(h, h) for h in read_header(path)]
    miss = [m for m, d in decodes.items() if f"{d}_K1" not in hdr]
    if miss:
        have = sorted({h[:-3] for h in hdr if h.endswith("_K1")})
        raise CompositionError(f"The molecule file has no labels of {', '.join(miss)}; it has "
                               f"{', '.join(have) or 'none'}.")
    want = list(columns) + [f"{d}_{s}" for d in decodes.values() for s in SLOTS if f"{d}_{s}" in hdr]
    df = rc.read_export(path, list(dict.fromkeys(want)))
    out = df[[c for c in columns if c in df.columns]].copy()     # a file without cell ids has no cell_id column
    for m, d in decodes.items():
        for s in SLOTS:
            src = f"{d}_{s}"
            out[f"{m}_{s}"] = df[src].to_numpy() if src in df.columns else (
                np.full(len(df), -1, dtype=np.int16) if s[0] == "K" else np.zeros(len(df), np.float32))
    return out


def _safe(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s)) or "region"


def molecule_table(binary, catalog, models, regions, work, allow=False, note=_quiet, log=None, say=None,
                   rule="export", option=ALLOW_OPTION, columns=()):
    """The molecules inside each region with the labels of every layer in `models`: columns x y gene count roi and
    <model>_K1 .. <model>_P3 per model decoded per pixel (read_layers); a molecule inside two regions appears once
    per region. A layer '<cell model>-cell' adds the column cell_id (after count) and <layer>_K1, _P1: the cluster
    of the molecule's cell (cell_labels over the region's box plus CELL_MARGIN, attach_cells).
    regions: plan(...). One `punkst export-pmtiles` per region over the Catalog's genes_all.pmtiles (binary None:
    the same table read with Python, cartoagent_lite.molecules) into
    <work>/regions/<catalog id>/; a region read before (the same outline) is not read again. The label check
    (region_counts.check_export_labels, the same as on the route of the sums) stops when most molecules of a region
    carry no label of a model, unless allow (`option` names the script's option in the stop).
    rule="rois": where Python reads (binary None), the molecules `punkst tiles2rois` counts (pmtiles_read).
    columns: further columns of the molecule file to keep, after the labels (cell_id: after count).
    attrs: layers (the models), exports {region: file}, labelled {region: {model: share}}, label_counts {region:
    {model: (labelled molecules, molecules)}} (what the label check saw; region_counts.partial_lines), empty
    [regions with no molecule], cells {region: {layer: the counts of attach_cells and cell_labels}}."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import position_labels as PL
    from cartoagent_lite import region_counts as rc
    from cartoagent_lite import regions as R
    from cartoagent_lite.tables import read_header
    models = [str(m) for m in models]
    tool = "punkst" if binary else "Python"
    cell_layers = {m: cell_model(catalog, m) for m in models}
    cell_layers = {m: c for m, c in cell_layers.items() if c}
    decodes = {m: decode_id(catalog, m) for m in models if m not in cell_layers}
    base_cols = BASE_COLS + (["cell_id"] if cell_layers or "cell_id" in columns else [])
    columns = [c for c in columns if c not in base_cols]
    cells = {}
    src = R.molecules_source(catalog)
    base = Path(work) / "regions" / _safe(catalog.address.catalog_id)
    parts, exports, labelled, label_counts, empty = [], {}, {}, {}, []
    for name, feats in regions:
        prefix = base / _safe(name)
        geo = Path(rc._region_file(feats, base / f"{_safe(name)}.new.geojson"))
        kept, done = base / f"{_safe(name)}.geojson", Path(f"{prefix}.done")
        mark, holed = "complete\n", None                  # which inside rule read it
        if rule == "rois" and not binary:   # tiles2rois' rule reads the holes: they key the read too
            from cartoagent_lite import roi_sums as rs
            holed = rs.region_file(feats, base / f"{_safe(name)}.rois.geojson")
            mark = "complete rois\n" + Path(holed).read_text()
        same = kept.exists() and done.exists() and Path(f"{prefix}.tsv").exists() and \
            kept.read_text() == geo.read_text() and done.read_text() == mark
        if same:
            geo.unlink()
            if say:
                say(f"molecules of {name}: {prefix}.tsv (read earlier)")
        else:
            done.unlink(missing_ok=True)
            geo.replace(kept)
            if say:
                say(f"reading the molecules of {name} with {tool} from {src}")
            roi_for_read = holed or kept               # holed: punkst tiles2rois' inside rule, holes read
            M.export(binary, src, prefix, roi_file=roi_for_read, log=log, rule=rule if not binary else "export")
            done.write_text(mark)
            for c in set(cell_layers.values()):      # the region changed: its cells are read again
                Path(f"{prefix}.{_safe(c)}-cells.box{int(CELL_MARGIN)}.done").unlink(missing_ok=True)
        path = f"{prefix}.tsv"
        exports[name] = path
        if Path(path).stat().st_size == 0:
            empty.append(name)
            continue
        if columns:
            have = rc.header(read_header(path))
            miss = [c for c in columns if c not in have]
            if miss:
                more = [c for c in have if c and c not in BASE_COLS + ["cell_id"] and not re.search(r"_[KP][123]$", c)]
                raise CompositionError(f"The molecule file has no column {', '.join(miss)}; besides x, y, gene, count "
                                       f"and the labels it has {', '.join(more) or 'none'}.")
        df = read_layers(path, decodes, base_cols + columns)
        if not len(df):
            empty.append(name)
            continue
        has_ids = "cell_id" in {rc.RENAME.get(h, h) for h in read_header(path)}
        if cell_layers and "cell_id" not in df.columns:
            raise CompositionError("The molecules of this Dataset carry no cell ids, so the clusters of cells "
                                   "cannot be joined to them here.")
        sh = rc.label_shares(df.rename(columns={f"{m}_K1": f"{d}_K1" for m, d in decodes.items()}),
                             list(decodes.values())) if decodes else {}
        try:
            shares = rc.check_export_labels(sh, f"region {name}", allow=allow, note=note, option=option) \
                if decodes else {}
        except R.RegionsError as e:
            raise CompositionError(str(e)) from None
        labelled[name] = {m: shares.get(d) for m, d in decodes.items()}
        label_counts[name] = {m: sh[d] for m, d in decodes.items() if d in sh}
        placed = False
        for lid, c in cell_layers.items():
            if by_position(catalog, c, has_ids):
                if say:
                    say(f"reading the outlines of {c} around {name}")
                try:
                    polys = PL.boundary_polygons(catalog, c, region_box(feats, 1.0))
                except PL.PositionError as e:
                    raise CompositionError(str(e)) from None
                idx, st = PL.attach(df, lid, polys)
                if not has_ids and not placed:     # the first layer placed by position stands for 'in a cell'
                    ids = np.asarray(polys["ids"] + ["UNASSIGNED"], dtype=object)
                    df["cell_id"] = pd.Categorical(ids[np.where(idx >= 0, idx, len(polys["ids"]))])
                    placed = True
                cells.setdefault(name, {})[lid] = st
                if say:
                    say(f"{lid} [{name}]: {st['how']}; {st['positions_inside']:,} of {st['n_positions']:,} "
                        f"positions inside, {st['labeled']:,} of {st['n_molecules']:,} molecules labelled")
                continue
            if not has_ids:
                raise CompositionError(f"The molecules of this Dataset carry no cell id and the Catalog names no "
                                       f"cell outlines for model {c}, so the layer {lid} cannot be read here.")
            if say:
                say(f"reading the cells of {c} around {name} with {tool}")
            lab, info = cell_labels(binary, catalog, c, region_box(feats, CELL_MARGIN),
                                    f"{prefix}.{_safe(c)}-cells.box{int(CELL_MARGIN)}", log=log, note=note)
            cells.setdefault(name, {})[lid] = {**attach_cells(df, lid, lab), **info}
        df.insert(len(base_cols), "roi", pd.Categorical.from_codes(np.zeros(len(df), dtype=np.int8), [name]))
        df = df[base_cols + ["roi"] + [f"{m}_{s}" for m in models for s in SLOTS if f"{m}_{s}" in df.columns] + columns]
        parts.append(df)
    if not parts:
        raise CompositionError("There is no molecule inside the regions given; check their coordinates (µm).")
    out = parts[0] if len(parts) == 1 else pd.concat(parts, ignore_index=True)
    out.attrs.update(layers=models, exports=exports, labelled=labelled, label_counts=label_counts, empty=empty,
                     cells=cells)
    return out


# ---------------------------------------------------------------- some of the molecules, or parts of a region

MASK_HELP = ("keep only the molecules whose top label (K1) in LAYER is one of K, e.g. --mask CELLMODEL-cell:2 (molecules "
             "in cells of cluster 2). LAYER may be any layer of the Dataset, also one that is not in the table. Every "
             "total, fraction and coverage is then over the kept molecules. Repeatable: a molecule must pass every "
             "--mask and --mask-not. K are the layer's own labels, also with --groups")
MASK_NOT_HELP = ("leave out the molecules whose top label (K1) in LAYER is one of K, e.g. --mask-not CELLMODEL-cell:2. "
                 "Molecules without a label in LAYER are kept. Repeatable")


def add_part_args(p):
    """--mask, --mask-not and --by of the scripts that read a molecule table (composition.py, crosstab.py)."""
    p.add_argument("--mask", action="append", default=[], metavar="LAYER:K,K", help=MASK_HELP)
    p.add_argument("--mask-not", action="append", default=[], metavar="LAYER:K,K", help=MASK_NOT_HELP)
    p.add_argument("--by", metavar="COLUMN[:CUT,CUT]",
                   help="split every region by a property of the molecule: one block of rows per region and part. "
                        "COLUMN is in_cell (yes / no: the molecule has a cell id) or a further column of the Dataset's "
                        "molecule file. Give cut points for a measured value: nucleus_distance:0,5 makes the parts <0, "
                        "0..5 and >=5 (a value equal to a cut goes to the upper part). Molecules without a value are "
                        "the part NA. The `roi` of a block names region and part; the columns region, by and part hold "
                        "them apart")


@dataclass
class Selection:
    """What --mask, --mask-not and --by ask for: masks (molecules.parse_masks), column and cuts (parse_by)."""
    masks: list
    column: str = None
    cuts: list = field(default_factory=list)

    def __bool__(self):
        return bool(self.masks or self.column)

    @property
    def layers(self):
        return list(dict.fromkeys(lid for lid, _, _ in self.masks))

    @property
    def columns(self):
        """The columns to read besides the labels (in_cell needs the cell ids)."""
        return [{"in_cell": "cell_id"}.get(self.column, self.column)] if self.column else []


def selection(args, catalog, has_genes=False):
    """The Selection of a script's --mask, --mask-not and --by, with the stops that need no molecule."""
    from cartoagent_lite import molecules as M
    sel = Selection(M.parse_masks(args.mask, args.mask_not), *M.parse_by(args.by))
    if sel.column == M.GENE and not has_genes:
        raise CompositionError("--by gene makes one part per gene, and this script reads every gene; cartoagent's "
                               "crosstab and composition do it for the genes named with --genes.")
    if sel.column and (sel.column.endswith(CELL_SUFFIX) or sel.column in map(str, catalog.factor_ids())):
        raise CompositionError(f"--by {sel.column}: that is a layer. Cross two layers with crosstab.py, or keep some of "
                               f"its labels with --mask {sel.column}:K,K")
    return sel


def _region_polygons(feats):
    """[[outer ring, hole, ..], ..] of the outlines of one region ([(title, feature)])."""
    from cartoagent_lite import roi_sums as rs
    return [p for _title, f in feats for p in rs._polygons(f["geometry"])]


def select_molecules(table, sel, regions, layers=(), note=_note, pool=None, apart=None):
    """(table, info): a molecule table of `molecule_table` after the options of `add_part_args`, in this order: the
    molecules in a hole of their region go (molecules.outside_holes, the rule of punkst tiles2rois), then those a mask
    leaves out, then the regions become one region `pool`, then every region is split into parts. regions: the plan
    the table was read with; layers: the Layer objects of the masks (their labels are checked). pool: with `apart` (the
    regions as given) the table was read by their union, so a molecule is in it once; without, `regions` are the
    regions as given and a molecule stays once per region (--count-overlaps). info: {holes_left_out, selection {step:
    molecules}, parts, overlap: the molecules in more than one region}. The counts a mask is checked against are those
    of the regions given."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import roi_sums as rs
    attrs = dict(table.attrs)
    keep = np.ones(len(table), dtype=bool)
    roi = table["roi"].astype(str).to_numpy() if rs.with_holes(regions) else None
    for name in rs.with_holes(regions):
        polys = [p for n, feats in regions if n == name for p in _region_polygons(feats)]
        at = np.flatnonzero(roi == name)
        keep[at] = M.outside_holes(table["x"].to_numpy()[at], table["y"].to_numpy()[at], polys)
    info = {"holes_left_out": float(table["count"].to_numpy(dtype=float)[~keep].sum()), "parts": {}, "overlap": 0.0}
    if not keep.all():
        table = table[keep].reset_index(drop=True)
    n = {ly.id: ly.n_labels for ly in layers}
    for lid, ks, flag in sel.masks:
        seen = table[f"{lid}_K1"].to_numpy()
        for k in sorted(ks):
            if not (seen == k).any():
                text = M.mask_text(lid, {k}, flag)
                if k < 0 or k >= (n.get(lid) or 0):
                    raise CompositionError(f"{text}: not a label of {lid} (0..{(n.get(lid) or 1) - 1})")
                note("%s: no molecule of these regions has this label", text)
    table, info["selection"] = M.restrict(table, sel.masks)
    if not len(table):
        raise CompositionError(f"No molecule of the regions passes {' '.join(M.mask_text(*m) for m in sel.masks)}: "
                               "nothing to sum.")
    if pool and apart:
        many = M.in_several(table["x"], table["y"], [_region_polygons(feats) for _n, feats in apart])
        info["overlap"] = float(table["count"].to_numpy(dtype=float)[many].sum())
    elif pool:
        table, _, info["overlap"] = M.pool_regions(table, pool, per_region=True)
    if info["overlap"]:
        note("%s", M.overlap_text("--pool", info["overlap"], not apart))
    if sel.column:
        table, info["parts"], empty = M.split(table, sel.column, sel.cuts)
        for part in empty:
            note("%s holds no molecule: no rows for it", part)
    table.attrs = attrs
    return table, info


def selection_lines(sel, info):
    """The settings lines of select_molecules."""
    from cartoagent_lite import molecules as M
    out = []
    if info["holes_left_out"]:
        out.append(f"molecules inside the holes of the regions, left out: {info['holes_left_out']:,.0f}")
    out += [f"{step}: {n:,.0f} molecules" for step, n in info["selection"].items()] if sel.masks else []
    if sel.masks:
        out.append("a mask looks at the most probable label (K1) of a molecule; every total, share and coverage is over "
                   "the kept molecules")
    if sel.column:
        out.append(f"--by {sel.column}" + (":" + ",".join(M._text(c) for c in sel.cuts) if sel.cuts else "")
                   + ": every region is split into parts (columns region, by, part); the parts add up to the region")
    return out


def selection_caption(sel):
    """One sentence per mask for a caption, and one for the split; '' when there is none."""
    out = [f"Only molecules whose top label in {lid} {'is' if keep else 'is not'} "
           f"{' or '.join(str(k) for k in sorted(ks))}." for lid, ks, keep in sel.masks]
    if sel.column:
        out.append(f"Each region is split by {sel.column}.")
    return " ".join(out)


# ---------------------------------------------------------------- the figure

def _text_color(hexcolor):
    h = str(hexcolor).lstrip("#")
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return "#222222"
    return "white" if 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.5 else "#222222"


def draw_bars(comp, prefix, kind="stacked", top=DEFAULT_TOP, min_fraction=DEFAULT_MIN_FRACTION, label_mode="K:name",
              font_size=None, dpi=300, formats=("png", "pdf")):
    """The bar figure of a composition table, one block per model. stacked: one horizontal bar per region, its
    segments the factors' shares of the labelled molecules, the factors beyond `top` or below `min_fraction` as
    one grey segment, the region's molecule count at the right, the factors' key beside the bars. grouped: one
    group of bars per factor kept, one bar per region. A segment holds its factor's number where it fits, unless
    label_mode is 'name' (label groups). No title and no caption text in the figure. Writes
    <prefix>.png and .pdf; returns (paths, info) with info = {kept, lumped, rois, layers}."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    from cartoagent_lite import figstyle as fs
    if kind not in BAR_KINDS:
        raise CompositionError(f"The bars are {' or '.join(BAR_KINDS)}, not {kind}.")
    font_size = font_size or fs.FONT_SIZE
    fs.style(font_size)
    df = comp[comp["K"].astype(int) >= 0].copy()
    df["K"] = df["K"].astype(int)
    df["roi"] = df["roi"].astype(str)
    rois, layers = list(dict.fromkeys(df["roi"])), list(dict.fromkeys(df["layer"]))
    segs, kept, lumped = bars(df, layers, rois, top, min_fraction)
    small = max(font_size - 0.5, 5)
    char = 0.5 * font_size * 0.3528 * 1.05                      # mm per character, roughly
    left = max(len(r) for r in rois) * char + 4 if kind == "stacked" else 10
    keys = {}
    for lay in layers:
        d = df[df.layer == lay].drop_duplicates("K").set_index("K")
        keys[lay] = [(fs.label_text(k, d["name"].get(k), label_mode), d["color"].get(k, MISSING_HEX))
                     for k in kept[lay]] + ([(f"other factors ({len(lumped[lay])})", fs.OTHER_COLOR)]
                                            if lumped[lay] else [])
    line = font_size * 0.3528 * 1.35
    if kind == "stacked":
        plot_w, bar_h, step = 60.0, 3.2, 4.4
        heights = [max(len(rois) * step, (len(keys[lay]) + 1) * line) for lay in layers]
        key_w = max(len(t) for lay in layers for t, _ in keys[lay] + [(lay, "")]) * char + 6
        n_w = max(len(f"n = {v:,.0f}") for v in df["total_count"]) * char + 3
        W = left + plot_w + n_w + key_w + 2
    else:
        nbar = max(len(kept[lay]) + bool(lumped[lay]) for lay in layers)
        plot_w = max(30.0, nbar * (len(rois) * 2.2 + 2.0))
        heights = [30.0] * len(layers)
        key_w = max(len(f"{r} (n = {v:,.0f})") for r, v in zip(df["roi"], df["total_count"])) * char + 6
        W = left + plot_w + key_w + 2
    gap, bottom = 12.0, 9.0
    H = bottom + sum(heights) + gap * (len(layers) - 1) + 5
    fig = plt.figure(figsize=fs.mm(W, H))
    y_top = H - 5
    for lay, h in zip(layers, heights):
        ax = fig.add_axes([left / W, (y_top - h) / H, plot_w / W, h / H])
        y_top -= h + gap
        mine = [b for b in segs if b[1] == lay]
        d = df[df.layer == lay]
        cmap = dict(zip(d["K"], d["color"]))
        tot = {r: float(v) for r, v in zip(d["roi"], d["total_count"])}
        if kind == "stacked":
            for i, (roi, _, _, ss) in enumerate(mine):
                x = 0.0
                for k, w in ss:
                    c = fs.OTHER_COLOR if isinstance(k, str) else cmap.get(k, MISSING_HEX)
                    ax.barh(i, 100 * w, left=100 * x, height=bar_h / step, color=c, edgecolor="white", lw=0.4)
                    if not isinstance(k, str) and w * plot_w >= 3.5 and label_mode != "name":
                        ax.text(100 * (x + w / 2), i, str(k), ha="center", va="center", fontsize=small,
                                color=_text_color(c))
                    x += w
                ax.text(102, i, f"n = {tot.get(roi, 0):,.0f}", ha="left", va="center", fontsize=small,
                        color=fs.MUTED)
            ax.set_yticks(range(len(mine)), [b[0] for b in mine])
            ax.set_ylim(len(mine) - 0.5, -0.5)
            ax.set_xlim(0, 100)
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.set_xlabel("% of labelled molecules")
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", length=0)
            handles = [Patch(facecolor=c, edgecolor="none", label=t) for t, c in keys[lay]]
            ax.legend(handles=handles, title=lay, loc="upper left", alignment="left",
                      bbox_to_anchor=(1 + (n_w + 2) / plot_w, 1.0))
        else:
            ks = kept[lay] + (["other"] if lumped[lay] else [])
            width = 0.8 / max(len(mine), 1)
            for j, (roi, _, _, ss) in enumerate(mine):
                vals = dict(ss)
                ax.bar([i + (j - (len(mine) - 1) / 2) * width for i in range(len(ks))],
                       [100 * vals.get(k, 0.0) for k in ks], width=width,
                       color=REGION_COLORS[j % len(REGION_COLORS)], edgecolor="white", lw=0.3,
                       label=f"{roi} (n = {tot.get(roi, 0):,.0f})")
            ax.set_xticks(range(len(ks)), [str(k) for k in ks])
            ax.set_xlim(-0.6, len(ks) - 0.4)
            ax.set_xlabel(f"factor of {lay}")
            ax.set_ylabel("% of labelled molecules")
            ax.legend(loc="upper left", alignment="left", bbox_to_anchor=(1 + 3 / plot_w, 1.0))
    paths = fs.save_figure(fig, str(prefix), dpi=dpi, formats=formats)
    return paths, {"kept": kept, "lumped": {k: sorted(v) for k, v in lumped.items()}, "rois": rois,
                   "layers": layers, "width_mm": round(W, 1), "height_mm": round(H, 1)}


def caption(comp, info, kind, hard, top, min_fraction, dataset=None, names_note=None, numbers=True):
    """The caption of the bar figure, plain text. numbers: the segments hold their factor's number."""
    rois, layers = info["rois"], info["layers"]
    weight = ("each molecule counted once, for its most probable factor" if hard else
              "each molecule shared among its up to three most probable factors by their probabilities")
    n = comp.drop_duplicates("roi")
    counts = "; ".join(f"{r}: {float(v):,.0f} molecules" for r, v in zip(n["roi"].astype(str), n["total_count"]))
    shape = (("One bar per region; a segment is a factor's share"
              + (", with the factor's number in it where it fits." if numbers else ".")) if kind == "stacked" else
             "One group of bars per factor and one bar per region.")
    lump = [f"{len(info['lumped'][lay])} of {lay}" for lay in layers if info["lumped"].get(lay)]
    text = (f"Composition of {len(rois)} region{'s' if len(rois) != 1 else ''} ({', '.join(rois)})"
            + (f" of {dataset}" if dataset else "") + f" by the factors of {', '.join(layers)}: the share of the "
            f"labelled molecules of a region that each factor has, {weight}. {shape} Shown are the factors that "
            f"reach {100 * min_fraction:g} % in a region"
            + (f", at most the {top} largest per model" if top else "")
            + ("; the other factors (" + ", ".join(lump) + ") are one grey segment or bar" if lump else "")
            + f". Molecules read: {counts}. Shares describe one Sample; they are not tests.")
    if names_note:
        text += " " + names_note
    return text


def cell_lines(table, region):
    """The settings lines of the cell layers of one region: what was joined, and what was lost."""
    out = []
    for lid, c in (table.attrs.get("cells", {}).get(region) or {}).items():
        if "how" in c:            # placed by position (position_labels)
            out.append(f"region {region}, {lid}: clusters placed by position, {c['how']}, from the outlines in "
                       f"{c['source']} (column topK; outlines that meet the region's box); {c['positions_inside']:,} "
                       f"of {c['n_positions']:,} molecule positions lie inside one, {c['labeled']:,} of "
                       f"{c['n_molecules']:,} molecules got a cluster ({100 * c['labeled_count_frac']:.1f} % of the "
                       f"count), {c['unlabeled_polygon_molecules']:,} lie in one without a cluster"
                       + (f"; {c['positions_in_conflicting_polygons']:,} positions lie in two outlines of different "
                          "clusters (the first one listed was kept)" if c["positions_in_conflicting_polygons"] else ""))
            continue
        out.append(f"region {region}, {lid}: cell clusters read with punkst from {c['source']} (column topK, box of "
                   f"the region plus {CELL_MARGIN:g} µm; joined on cell_id); {c['in_cell']:,} of "
                   f"{c['n_molecules']:,} molecules lie in a cell, {c['labeled']:,} got a cluster, "
                   f"{c['unresolved_cells']:,} lie in a cell without a cluster; {c['no_cluster']:,} of {c['cells']:,} "
                   f"cells have no cluster")
    return out


def settings_text(dataset, layers, regions, hard, top, min_fraction, kind, table, punkst=None, extra=()):
    """The settings file: the values used, one per line (`extra`: more lines, such as the groups)."""
    lines = [f"dataset: {dataset}",
             "models: " + ", ".join(f"{ly.id} ({ly.n_labels} factors)" for ly in layers),
             "weights: " + ("hard (count, for the most probable factor K1 only)" if hard else
                            "weighted (count x P over the up to three most probable factors K1..K3; the "
                            "default)"),
             f"punkst: {punkst}" if punkst else "punkst: not run (the molecules were read with Python, or not "
             "read)"] + list(extra)
    how = table.attrs.get("route")
    if how:
        lines.append(f"sums per region: {how}")
    for name, feats in regions:
        ex = table.attrs.get("exports", {}).get(name)
        lab = table.attrs.get("labelled", {}).get(name, {})
        lines.append(f"region {name}: {len(feats)} outline(s); " + (f"molecule table {ex}; " if ex else "")
                     + "labelled share "
                     + (", ".join(f"{m} {v:.4f}" for m, v in lab.items() if v is not None) or "none read"))
        lines += cell_lines(table, name)
    lines += [f"bars: {kind}",
              f"factors drawn per model: at most {top} (--top; 0 = all), each reaching {min_fraction:g} of a "
              "region's labelled molecules (--min-fraction); the rest is one grey 'other' segment. These two only "
              "change the figure: the table holds every factor.",
              "",
              "fraction = mass / labeled_mass; coverage = labeled_mass / total_count. Shares describe; they are not "
              "tests."]
    return "\n".join(lines) + "\n"


def write_results(comp, table, out_dir, name, layers, regions, dataset, hard=False, kind="stacked", top=DEFAULT_TOP,
                  min_fraction=DEFAULT_MIN_FRACTION, draw=True, label_mode="K:name", font_size=None, dpi=300,
                  punkst=None, names_note=None, summary_top=3, extra_settings=()):
    """Write the result files into out_dir; returns their paths in order."""
    from cartoagent_lite.tables import write_tsv
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"{name}.composition"
    paths = [str(write_tsv(comp, f"{stem}.tsv")),
             str(write_tsv(summary(comp, table, top=summary_top, roi_genes=comp.attrs.get("n_genes")),
                           f"{stem}.summary.tsv"))]
    if draw:
        figs, info = draw_bars(comp, stem, kind=kind, top=top, min_fraction=min_fraction, label_mode=label_mode,
                               font_size=font_size, dpi=dpi)
        paths += figs
        cap = Path(f"{stem}.caption.md")
        cap.write_text(caption(comp, info, kind, hard, top, min_fraction, dataset, names_note,
                               numbers=label_mode != "name") + "\n",
                       encoding="utf-8")
        paths.append(str(cap))
    st = Path(f"{stem}.settings.txt")
    st.write_text(settings_text(dataset, layers, regions, hard, top, min_fraction, kind, table, punkst,
                                extra_settings), encoding="utf-8")
    paths.append(str(st))
    return paths


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        prog="composition.py",
        description="What regions are made of: the share of molecules each factor of a model has inside each ROI "
                    "or box of a deployed Dataset. The molecules are read with punkst. Writes the table (with the "
                    "counts each share rests on), a bar figure with its caption file and a settings file.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a "
                        "CartoStore id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--models", required=True, metavar="MODEL[,MODEL]",
                   help="one or several layers: models decoded per pixel (factor models), for example "
                        "MODEL_A,MODEL_B, and CELLMODEL-cell for the clusters of segmented cells")
    p.add_argument("--rois", nargs="+", default=[], metavar="FILE",
                   help="ROI files (CartoScope GeoJSON, µm); every ROI is one region, named by its title")
    p.add_argument("--box", action="append", default=[], metavar="NAME=xmin,ymin,xmax,ymax",
                   help="a box in µm as one more region (repeatable), for example a control region")
    p.add_argument("--hard", action="store_true",
                   help="count each molecule once, for its most probable factor (default: weighted by the "
                        "probabilities of its up to three most probable factors)")
    p.add_argument("--bars", choices=BAR_KINDS, default="stacked",
                   help="stacked: one bar per region (default); grouped: one group of bars per factor")
    p.add_argument("--top", type=int, default=DEFAULT_TOP,
                   help=f"factors drawn per model, the rest is one grey segment (default {DEFAULT_TOP}; 0 = all)")
    p.add_argument("--min-fraction", type=float, default=DEFAULT_MIN_FRACTION,
                   help=f"a factor below this share in every region is not drawn on its own (default "
                        f"{DEFAULT_MIN_FRACTION})")
    p.add_argument("--groups", metavar="GROUPS.tsv",
                   help="merge the labels into label groups first (a groups table; groups.py checks one)")
    add_part_args(p)
    p.add_argument("--pool", metavar="NAME",
                   help="put all regions together as one region NAME; a molecule in several (overlapping or nested) "
                        "regions is counted once")
    p.add_argument("--count-overlaps", action="store_true",
                   help="with --pool: count a molecule that lies in several regions once in every region that holds it, "
                        "so that the numbers are the sum over the regions (default: once)")
    p.add_argument("--exclude-labels", action="append", default=[], metavar="LAYER:K,K",
                   help="also give each label's share after leaving these labels of LAYER out: the column fraction_rel "
                        "(mass / mass of the labels that stay; empty for the labels left out), with fraction_rel_of "
                        "saying what it is a share of. `fraction` stays the share of all labelled mass. Repeatable, "
                        "once per layer")
    p.add_argument("--within", action="append", default=[], metavar="LAYER:K,K",
                   help="as --exclude-labels, but keep only these labels: their shares among themselves")
    p.add_argument("--label-mode", choices=("K", "name", "K:name"), default=None,
                   help="factor labels in the key (default K:name; name with --groups)")
    p.add_argument("--no-plot", action="store_true", help="no figure")
    p.add_argument("--allow-partial-labels", action="store_true",
                   help="go on when fewer than half of the molecules of a region carry a label of a model (the "
                        "default is a stop; the settings file then names the region; say so in the report)")
    p.add_argument("--font-size", type=float, default=6.5, help="font size in pt (default 6.5)")
    p.add_argument("--dpi", type=int, default=300, help="PNG resolution (default 300)")
    p.add_argument("--out-dir", default="results/composition", metavar="DIR",
                   help="the results folder (default results/composition)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--name", help="first part of the file names (default: the models, joined by _)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    return p


def _open(dataset, catalog_dir):
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    if not catalog_dir:
        dataset = cartostore.resolve_for_script(dataset)
    addr = bf.parse_address(dataset)
    fetch = bf.folder_fetcher(catalog_dir, addr.https_folder) if catalog_dir else bf.http_fetcher()

    def reading(url, start=None, length=None):
        print(f"read {url}", flush=True)
        return fetch(url, start, length)
    catalog = bf.load_catalog(addr, reading)
    catalog.local_dir = catalog_dir or None       # position_labels reads outline files from here when they are there
    return catalog, dataset


def _run(args):
    from cartoagent_lite import molecules as M
    from cartoagent_lite import region_counts as rc
    from cartoagent_lite import regions as R
    from cartoagent_lite import roi_sums as RS
    if args.top < 0 or not 0 <= args.min_fraction <= 1 or args.font_size <= 0:
        raise CompositionError("--top must be 0 or more, --min-fraction between 0 and 1 and --font-size above 0.")
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not models or len(set(models)) != len(models):
        raise CompositionError("Give each model once in --models, separated by commas.")
    regions = plan(args.rois, [parse_box(b) for b in args.box])
    groups = None
    if args.groups:
        from cartoagent_lite import groups as G
        groups = G.load_groups(args.groups, note=_note)
    relative = parse_relative(args.exclude_labels, args.within)
    for lid in relative:
        if lid not in models:
            raise CompositionError(f"{relative[lid][0]} {lid}:..: {lid} is not one of the --models "
                                   f"({', '.join(models)}).")
    M.parse_masks(args.mask, args.mask_not)       # the texts first: a wrong one stops before anything is read
    M.parse_by(args.by)
    if args.count_overlaps and not args.pool:
        raise CompositionError(f"{M.COUNT_OVERLAPS} {M.COUNT_OVERLAPS_NEEDS}: add --pool NAME.")
    catalog, dataset = _open(args.dataset, args.catalog_dir)
    sel = selection(args, catalog)
    apart = regions                               # the regions as given; with --pool they are read as one
    if args.pool and not args.count_overlaps:
        regions = [(args.pool, [f for _, feats in regions for f in feats])]
    layers, alias_ai = [], []
    for m in models:
        cm = cell_model(catalog, m)
        if not cm:
            decode_id(catalog, m)
        layers.append(layer_of(catalog, m))
        if R.names_colours(catalog, cm or m)[1] == "alias_ai":
            alias_ai.append(m)
    binary = M.reader(args.work, args.punkst)
    say = lambda m: print(m, flush=True)   # noqa: E731
    comp, how = None, RS.route(binary)
    need_table = [m for m in models if cell_model(catalog, m)] or groups is not None or bool(sel)
    info = None
    if not need_table and how != "molecules":     # one punkst call, or Python by the same inside rule
        say("sums per region: " + rc.route_text(how))
        try:
            sums = rc.region_sums(binary, catalog, models, apart, args.work, note=_note, say=say,
                                  pool_id=None if args.count_overlaps else args.pool,
                                  tag="composition." + "_".join(_safe(m) for m in models),
                                  n_factors={ly.id: ly.n_labels for ly in layers if ly.n_labels},
                                  allow=args.allow_partial_labels, option=ALLOW_OPTION)
        except R.RegionsError as e:
            raise CompositionError(str(e)) from None
        comp = composition_from_sums(add_regions(sums, args.pool) if args.count_overlaps else sums, layers,
                                     hard=args.hard, note=_note)
        if not len(comp):
            raise CompositionError("There is no molecule inside the regions given; check their coordinates (µm).")
        table = pd.DataFrame(columns=BASE_COLS + ["roi"])
        cached = RS.cache_text(sums)      # a weighted ROI cache of cache_roi.py was read: the settings file says so
        table.attrs.update(layers=models, exports={}, empty=[r for r in sums.regions if sums.total(r) <= 0],
                           labelled=rc.sums_labelled(sums, models) if args.count_overlaps else comp.attrs["labelled"],
                           label_counts=rc.sums_label_counts(sums, models), cells={},
                           route=rc.route_text(how, cached))
    else:
        why = "; ".join(w for w, on in (
            ("the clusters of cells need the cell of each molecule", any(cell_model(catalog, m) for m in models)),
            ("label groups are made molecule by molecule (--groups)", groups is not None),
            ("molecules are chosen one by one (--mask, --mask-not, --by)", bool(sel)),
            ("the punkst found is v0.1.5", not need_table)) if on)
        tidy = bool(sel) or bool(args.pool)       # then the molecules in a hole are taken out below
        if not tidy:
            RS.table_notes(regions, _note, old_punkst=not need_table)   # v0.1.5, or a hole the table counts
        route = rc.route_text("molecules" if binary else "python-table", why)
        say("sums per region: " + route)
        more = [m for m in sel.layers if m not in models]
        table = molecule_table(binary, catalog, models + more, regions, args.work, allow=args.allow_partial_labels,
                               note=_note, say=say, columns=sel.columns)
        table.attrs["route"] = route
        if tidy:
            table, info = select_molecules(table, sel, regions, [layer_of(catalog, m) for m in sel.layers],
                                           pool=args.pool, apart=None if args.count_overlaps else apart)
    for r in table.attrs["empty"]:
        _note("region %s holds no molecule of this Dataset: no rows for it", r)
    names_note = (f"The factor names of {' and '.join(alias_ai)} come from the Dataset's alias_ai table: written "
                  "by an AI, not reviewed (draft names).") if alias_ai else None
    extra = rc.partial_lines(table.attrs.get("label_counts", {}), ALLOW_OPTION) if args.allow_partial_labels else []
    if args.pool:
        extra.append(f"pooled: {', '.join(n for n, _ in apart)} as one region {args.pool}; a molecule in several of them "
                     "is counted once" + (f" in every region that holds it ({M.COUNT_OVERLAPS})" if args.count_overlaps
                                          else ""))
        if info is None:
            say(extra[-1])         # punkst's sums do not say how many molecules lie in several regions: the rule
        elif info["overlap"]:
            extra.append(f"molecules in more than one region: {info['overlap']:,.0f}")
    if info:
        extra += selection_lines(sel, info)
    maps = None
    if groups is not None:
        table, layers, maps = G.remap(table, layers, groups)
        extra += G.settings_lines(groups, maps)
        names_note = (f"The labels are merged into the groups of {Path(args.groups).name}; the settings file lists "
                      "the labels of each group." + (" " + names_note if names_note else ""))
    if comp is None:
        comp = composition(table, layers, hard=args.hard, note=_note)
    if groups is not None:
        comp = G.annotate_composition(comp, groups, maps)
    attrs = dict(comp.attrs)
    if relative:
        comp = add_relative(comp, relative, {lid: {k: groups.index(g) for k, g in mp.items()}
                                             for lid, mp in maps.items()} if maps else None)
        extra += [f"fraction_rel of {lid}: share of the {relative_text(*relative[lid])}" for lid in relative]
    comp = M.add_parts(comp, info["parts"] if info else {})
    comp.attrs = attrs
    if sel:
        names_note = " ".join(t for t in (selection_caption(sel), names_note) if t)
    name = args.name or "_".join(_safe(m) for m in models) + ("_groups" if groups is not None else "")
    paths = write_results(comp, table, args.out_dir, name, layers, regions, dataset, hard=args.hard, kind=args.bars,
                          top=args.top, min_fraction=args.min_fraction, draw=not args.no_plot,
                          label_mode=args.label_mode or ("name" if groups is not None else "K:name"),
                          font_size=args.font_size, dpi=args.dpi, punkst=binary, names_note=names_note,
                          extra_settings=extra)
    print(f"composition ({'hard: most probable factor only' if args.hard else 'weighted over the three most probable factors'})")
    for (roi, lid), g in comp.groupby(["roi", "layer"], sort=False):
        t = g.nlargest(3, "mass")
        print(f"  {str(roi):<14} {lid:<14} {float(g['total_count'].iloc[0]):>10,.0f} molecules, labelled "
              f"{float(g['coverage'].iloc[0]):.3f}; top: "
              + ", ".join(f"{int(r.K)}:{r.name} {r.fraction:.1%}" for r in t.itertuples() if r.mass > 0))
    for p_ in paths:
        print(p_)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: composition.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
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
    except (CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, TilesError: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError", "GroupsError", "MoleculesError",
                                    "SumsError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Factor composition of regions"))
