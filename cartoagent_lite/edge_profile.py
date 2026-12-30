#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-30 (labels by the signed distance from the edge of a structure).
#   Transform: author. cartoagent's `profile edge` and the label panels of `plot profile` use the functions of this
#   file through cartoagent/lite.py. See PROVENANCE.tsv.
"""edge_profile — how the shares of labels (programs, cell clusters) change with the distance from an edge.

    python3 cartoagent_lite/edge_profile.py --dataset ADDRESS --models LAYER[,LAYER] \
        (--structure-file FILE | --structure-labels LAYER:K,K | --structure-genes G,G) \
        (--box xmin,ymin,xmax,ymax | --rois FILE ..) --bins=LO:HI:STEP [--zones "NAME=A:B,NAME=A:B"] \
        [--compare A/B ..] [--exclude-labels LAYER:K,K | --within LAYER:K,K ..] [--out-dir DIR] [--work DIR]

The structures are outlines of a file (nuclei, cells, a region drawn by hand), or the places where the smoothed share
of chosen labels or genes is high. Every transcript gets its distance to the nearest edge of a structure in µm: below
0 inside, above 0 outside. The labels are then summed per distance bin and per named zone. Only sums: no test.

Distance. Measured on a grid of squares (--grid; by default a quarter of the narrowest bin or zone, at most 5 µm; for
outlines of a file an eighth, and at most a twentieth of the side of a typical outline). Beside a slanted or curved edge
the distances come out a little short, so give half the --grid to see whether a ratio near the edge depends on it. An
edge runs between two neighbouring squares of which one is inside a structure; 0 is the line between them. For
structures made by labels or genes both squares must lie on tissue (enough units), so the rim of the tissue is not an
edge; a square without tissue takes the side of the nearest square with tissue. To outlines of a file, distances larger
than every typed distance are kept as `inf` / `-inf`.

The edge as outlines. Structures made by labels or genes are also written to <name>.edge.structure.geojson (µm, holes
kept, one feature per region), to look at, to correct and to give back with --structure-file; with the same --grid the
distances are the same. The outlines end at the tissue and a little beyond the largest distance around the region. These
ends are not edges, because each feature also holds the tissue that was found (property `tissue`); when another program
drops that property, the rim of the tissue counts as an edge, and a note says so. Each feature names its Sample and
region and is used for that region only.

Two kinds of shares, side by side:
- absolute (always): the label's mass / the mass of ALL labels of the layer, in that bin or zone (`fraction`);
- relative (only when asked, per layer): the label's mass / the mass of the labels that are kept, after some are left
  out (--exclude-labels; the word `structure` = the labels that make the structure) or only some are kept (--within)
  (`fraction_rel`). Labels left out keep their absolute values and have no relative ones.
A comparison A/B of two zones is log2(share in A / share in B): `log2_ratio` with the absolute shares, `log2_ratio_rel`
with the relative ones, and `log2_ratio_kept` for the kept labels as a whole, so that
log2_ratio_rel = log2_ratio - log2_ratio_kept. The structure's own labels change at the edge by construction and so
move every absolute share a little: read the relative values too. A label with less than one transcript (cell) in either
zone gets no ratio, and the column `note` says why: a share of almost nothing gives any number.

Weights are transcripts: a transcript adds count x probability to each of its up to three labels (--hard: its count to
the most probable one); a hexagon adds its transcripts x the probability of every label; a segmented cell counts one,
so a share of cells is a share of cells. (This script counts transcripts; cartoagent's `profile edge` also hexagons
and cells.) `per_mm2` is the mass per mm2: `area_mm2` counts the grid squares of the region in the bin, only those on
tissue where the structure is made by labels or genes (and then only the units on those squares), else all of them.

Results (in --out-dir; <name> is --name, default `labels`): <name>.edge.tsv (bins), <name>.edge.labels.tsv (where the
mass of each label lies: quantiles of its distances), <name>.edge.zones.tsv (--zones), <name>.edge.compare.tsv
(--compare), <name>.edge.regions.tsv (units_read in the region, units_kept after --mask, units_used within the bins),
<name>.edge.map[.<region>].png (look at it first), <name>.edge.structure.geojson (above), the figure
<name>.edge.{png,pdf} (one panel per label, one line per region) with <name>.edge.lines.tsv and
<name>.edge.caption.md, and <name>.edge.settings.txt. --blocks adds a 95 % interval to each comparison: the squares of
the region are drawn again with replacement. It describes this one section, not other sections, animals or patients.
Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).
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

PACKAGES = ("numpy", "pandas", "matplotlib", "scipy")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

EDGE_COLS = ["layer", "bin", "s_start", "s_mid", "s_end", "K", "name", "color", "mass", "fraction", "per1k",
             "n_molecules", "coverage", "bin_molecules", "bin_count", "labeled_mass", "weight", "sample", "dataset",
             "region", "units", "of_label", "log2_vs_all", "area_mm2", "per_mm2", "share_of"]
LABEL_COLS = ["sample", "dataset", "region", "layer", "K", "name", "color", "units", "mass", "n_molecules", "fraction",
              "d_q10", "d_q25", "d_q50", "d_q75", "d_q90", "inside", "share_of"]
ZONE_COLS = ["sample", "dataset", "region", "layer", "zone", "from_um", "to_um", "K", "name", "color", "mass",
             "fraction", "n_molecules", "bin_count", "labeled_mass", "log2_vs_all", "area_mm2", "per_mm2", "units",
             "share_of"]
COMPARE_COLS = ["sample", "dataset", "region", "layer", "K", "name", "color", "zone_a", "zone_b", "fraction_a",
                "fraction_b", "mass_a", "mass_b", "n_a", "n_b", "log2_ratio", "lo", "hi", "n_blocks", "units",
                "share_of", "note"]
REGION_COLS = ["sample", "dataset", "region", "layers", "units", "structure", "structures", "structure_mm2",
               "region_mm2", "grid_um", "units_read", "units_kept", "units_used", "units_inside", "signal_inside",
               "other_inside"]
# the columns the relative shares add, only when a layer asks for them
REL_COLS = {"bins": ["kept", "kept_mass", "fraction_rel", "log2_vs_all_rel", "share_of_rel"],
            "labels": ["kept", "fraction_rel", "share_of_rel"],
            "zones": ["kept", "kept_mass", "fraction_rel", "log2_vs_all_rel", "share_of_rel"],
            "compare": ["kept", "fraction_rel_a", "fraction_rel_b", "log2_ratio_rel", "lo_rel", "hi_rel",
                        "log2_ratio_kept", "share_of_rel"]}
QUANTILES = (0.10, 0.25, 0.50, 0.75, 0.90)
UNITS = ("molecules", "hexagons", "cells")
MAX_GRID = 100_000_000        # squares of the grid of one region
MAX_STEP = 5.0                # µm: the coarsest grid a run chooses by itself
BIN_PARTS = 4                 # grid squares in the narrowest bin or zone, for structures made by labels or genes
OUTLINE_BIN_PARTS = 8         # the same for outlines of a file, whose edge is known better than the squares
OUTLINE_PARTS = 20            # and at least this many in the side of a typical outline
LEAST = 1.0 - 1e-6            # one transcript (cell): a label with less in a zone gets no ratio (sums are rounded)
STRUCTURE_TITLE = "structure of "    # the titles of <name>.edge.structure.geojson: structure of SAMPLE/REGION
STRUCTURE_COLOR = "#f29938"
WRITE_DIGITS = 4              # decimals of µm in that file
TILE_CELLS = 2048             # side of the pieces an outline file is measured in, in grid squares
MAP_PX = 1500                 # longest side of the check map
MANY_LABELS = 12              # a list of more labels is given as their number
DEFAULT_MIN_COUNT, DEFAULT_TOP = 100.0, 8
VALUES = {"frac": "fraction", "frac-rel": "fraction_rel", "mass": "mass", "per1k": "per1k", "per-mm2": "per_mm2",
          "log2": "log2_vs_all", "log2-rel": "log2_vs_all_rel", "of-label": "of_label"}
LOG_VALUES = ("log2_vs_all", "log2_vs_all_rel")
XLABEL = "distance from the edge (µm; below 0 inside)"
LINE_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22",
               "#17becf"]


class EdgeProfileError(ValueError):
    """A stop with one sentence for the user."""


class NoEdge(EdgeProfileError):
    """A region without an edge or without a unit in the bins: left out when there are other regions."""


def _quiet(fmt, *args):
    pass


def _note(fmt, *args):
    sys.stdout.flush()
    print("note: " + (fmt % args if args else fmt), file=sys.stderr)


# ---------------------------------------------------------------- what the user types

def _number(text):
    v = float(text)
    if np.isnan(v):
        raise ValueError(text)
    return v


def parse_bins(spec):
    """'LO:HI:STEP' or 'E0,E1,..' (µm; inf at the two ends) -> the increasing bin edges."""
    stop = EdgeProfileError("--bins needs LO:HI:STEP with LO < HI and a whole number of steps, or increasing edges "
                            f"E0,E1,..; got '{spec}'")
    text = str(spec).strip()
    try:
        if ":" in text:
            lo, hi, step = (_number(t) for t in text.split(":"))
            if not (np.isfinite([lo, hi, step]).all() and lo < hi and step > 0):
                raise stop
            n = int(round((hi - lo) / step))
            if n < 1 or abs(n * step - (hi - lo)) > 1e-6 * (hi - lo):
                raise stop
            return np.round(lo + step * np.arange(n + 1), 9)
        e = np.array([_number(t) for t in text.split(",")])
    except (ValueError, OverflowError):
        raise stop from None
    if len(e) < 2 or not (np.diff(e) > 0).all() or not np.isfinite(e).any():
        raise stop
    return e


def parse_zones(spec):
    """'NAME=A:B,NAME=A:B' (µm, A included, B not) -> [(name, A, B)]."""
    out = []
    for part in [t.strip() for t in str(spec or "").split(",") if t.strip()]:
        name, sep, rng = part.partition("=")
        name = name.strip()
        try:
            a, b = (_number(t) for t in rng.split(":"))
        except ValueError:
            a, b = 1.0, 0.0
        if not sep or not name or "/" in name or ":" in name or not a < b or name in [z[0] for z in out]:
            raise EdgeProfileError("--zones needs NAME=A:B with A < B, each name once and without / , = or :; got "
                                   f"'{part}'")
        out.append((name, a, b))
    return out


def check_zones(zones, edges):
    """Stops when a zone reaches beyond the bins: units outside the bins are counted nowhere."""
    for name, a, b in zones:
        if a < edges[0] or b > edges[-1]:
            raise EdgeProfileError(f"zone {name} ({a:g} to {b:g}) reaches beyond --bins ({edges[0]:g} to "
                                   f"{edges[-1]:g})")


def parse_compare(specs, zones):
    """['A/B', ..] -> [(A, B)] of zone names."""
    names = [z[0] for z in zones]
    out = []
    for spec in specs or []:
        a, sep, b = (t.strip() for t in str(spec).partition("/"))
        if not sep or not a or not b:
            raise EdgeProfileError(f"--compare needs two zone names A/B, got '{spec}'")
        for n in (a, b):
            if n not in names:
                raise EdgeProfileError(f"--compare {a}/{b}: no zone {n} (there are: {', '.join(names) or 'none'})")
        if a == b:
            raise EdgeProfileError(f"--compare {a}/{b}: the two zones must differ")
        if (a, b) not in out:
            out.append((a, b))
    return out


def parse_labels(spec, what):
    """'LAYER:K,K' -> (layer, sorted [K])."""
    layer, sep, ks = str(spec).rpartition(":")
    try:
        vals = sorted({int(k) for k in ks.split(",") if k.strip()})
    except ValueError:
        vals = []
    if not sep or not layer.strip() or not vals:
        raise EdgeProfileError(f"{what} needs LAYER:K,K with integer K, got '{spec}'")
    return layer.strip(), vals


@dataclass
class Relative:
    """What the relative shares of one layer are a share of: every label but `ks` (mode 'exclude') or only `ks`
    (mode 'within')."""
    mode: str
    ks: list

    def kept(self, n):
        """(n,) True for the labels that count in the total."""
        listed = np.isin(np.arange(n), self.ks)
        return ~listed if self.mode == "exclude" else listed


def parse_relative(exclude, within, layers, structure=None, resolve=str):
    """{layer: Relative} from --exclude-labels and --within. layers: the profiled layers; structure: (layer, [K]) of
    --structure-labels, for the word `structure`; resolve: the layer id of a typed name."""
    out = {}

    def add(lid, rel, flag):
        if lid not in layers:
            raise EdgeProfileError(f"{flag}: {lid} is not a profiled layer (profiled: {', '.join(layers)})")
        if lid in out:
            raise EdgeProfileError(f"--exclude-labels and --within take one list per layer; {lid} has two")
        out[lid] = rel
    for spec in exclude or []:
        if str(spec).strip() == "structure":
            if structure is None:
                raise EdgeProfileError("--exclude-labels structure needs --structure-labels")
            add(structure[0], Relative("exclude", list(structure[1])), "--exclude-labels structure")
            continue
        lid, ks = parse_labels(spec, "--exclude-labels")
        add(resolve(lid), Relative("exclude", ks), "--exclude-labels")
    for spec in within or []:
        lid, ks = parse_labels(spec, "--within")
        add(resolve(lid), Relative("within", ks), "--within")
    return out


def check_relative(lid, rel, n):
    """Stops when a label is not in the layer or when fewer than two labels are kept."""
    bad = [k for k in rel.ks if not 0 <= k < n]
    flag = "--exclude-labels" if rel.mode == "exclude" else "--within"
    if bad:
        raise EdgeProfileError(f"{flag}: label(s) {bad} outside 0..{n - 1} of layer {lid}")
    left = int(rel.kept(n).sum())
    if left < 2:
        raise EdgeProfileError(f"{'no' if not left else 'only one'} label of {lid} is left to take a share of "
                               f"({flag})")


def label_words(ks, texts=None):
    """'label 4', 'labels 4, 21', or '30 labels' when there are more than MANY_LABELS. texts: {K: text}."""
    ks = list(ks)
    if len(ks) > MANY_LABELS:
        return f"{len(ks)} labels"
    return f"label{'' if len(ks) == 1 else 's'} " + ", ".join(str((texts or {}).get(k, k)) for k in ks)


def share_text(units="molecules", rel=None, texts=None):
    """What a share is a share of: 'labelled transcripts', 'transcripts without labels 4, 21', 'cells of labels 1,
    2'."""
    thing = "cells" if units == "cells" else "transcripts"
    if rel is None:
        return thing if units == "cells" else "labelled transcripts"
    return f"{thing} {'without' if rel.mode == 'exclude' else 'of'} {label_words(rel.ks, texts)}"


def reach_of(edges, zones=()):
    """The largest finite distance typed."""
    v = np.abs(np.r_[edges, [t for z in zones for t in z[1:]]].astype(float))
    return float(v[np.isfinite(v)].max())


def breaks_of(edges, zones=()):
    """Every finite distance at which something begins or ends, and 0."""
    v = np.unique(np.r_[0.0, edges, [t for z in zones for t in z[1:]]].astype(float))
    return v[np.isfinite(v)]


def grid_step(edges, zones=(), cap=MAX_STEP, outlines=None):
    """The grid step in µm: a quarter of the narrowest finite bin or zone, at most `cap`; for outlines (polygons) an
    eighth, and at most 1 / OUTLINE_PARTS of the side of a typical one (the square root of the median area)."""
    w = np.r_[np.diff(edges), [b - a for _, a, b in zones]].astype(float)
    w = w[np.isfinite(w)]
    step = min([float(cap)] + ([float(w.min()) / (OUTLINE_BIN_PARTS if outlines else BIN_PARTS)] if len(w) else []))
    if outlines:
        area = [abs(_ring_area(p[0])) for p in outlines]
        step = min(step, float(np.sqrt(np.median(area))) / OUTLINE_PARTS)
    return step


def _ring_area(r):
    x, y = r[:, 0] - r[0, 0], r[:, 1] - r[0, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def member(d, a, b):
    """True where a <= d < b; a distance of inf (-inf) belongs to a range that is open at that end."""
    d = np.asarray(d, dtype=float)
    return (d >= a) & ((d < b) | (b == np.inf))


# ---------------------------------------------------------------- the distance

def label_mask(H_all, H_sig, cell, sigma_um, min_fraction, min_density, min_area_um2):
    """(inside, support) of the structures that labels or genes make: the smoothed weight of the signal is at least
    min_fraction of all weight, where all weight is at least min_density per µm2 (support). Pieces and holes smaller
    than min_area_um2 are dropped and filled; larger holes stay. H: weight per grid square, [ny, nx]."""
    from scipy import ndimage as ndi
    s = float(sigma_um) / cell
    A = ndi.gaussian_filter(np.asarray(H_all, dtype=float), s, mode="constant")
    T = ndi.gaussian_filter(np.asarray(H_sig, dtype=float), s, mode="constant")
    support = A / cell ** 2 >= min_density
    inside = support & (T >= min_fraction * np.maximum(A, 1e-12))

    def large(m):
        lab, _ = ndi.label(m)
        keep = np.bincount(lab.ravel()) * cell ** 2 >= min_area_um2
        keep[0] = False
        return keep[lab]
    inside = large(inside)
    return ~large(~inside), support


def _sides(inside, support):
    """`inside` with every square off the tissue on the side of the nearest square on it."""
    from scipy import ndimage as ndi
    if support is None or support.all() or not support.any():
        return inside
    return inside[tuple(ndi.distance_transform_edt(~support, return_distances=False, return_indices=True))]


def signed_field(inside, support, cell):
    """The distance of every grid square to the nearest edge (µm, below 0 inside), or None without an edge. An edge
    lies between two neighbouring squares, both on tissue (support; None: everywhere), of which one is inside; 0 is
    the line between their centres. A square off the tissue takes the side of the nearest square on it."""
    from scipy import ndimage as ndi
    inside = np.asarray(inside, dtype=bool)
    in_edge, out_edge = np.zeros(inside.shape, bool), np.zeros(inside.shape, bool)
    for a, b in ((np.s_[:-1], np.s_[1:]), (np.s_[:, :-1], np.s_[:, 1:])):
        pair = inside[a] != inside[b]
        if support is not None:
            pair &= support[a] & support[b]
        for side in (a, b):
            in_edge[side] |= pair & inside[side]
            out_edge[side] |= pair & ~inside[side]
    if not in_edge.any():
        return None
    inside = _sides(inside, support)
    d = ndi.distance_transform_edt(~in_edge) * cell - cell / 2
    return np.where(inside, -(ndi.distance_transform_edt(~out_edge) * cell - cell / 2), d)


class AreaCount:
    """Counts grid squares by their distance; between(a, b) is the area in mm2 with a <= distance < b, for a and b of
    `breaks` or infinite."""

    def __init__(self, breaks, cell):
        self.breaks, self.cell = np.asarray(breaks, dtype=float), float(cell)
        self.n = np.zeros(len(self.breaks) + 1)

    def add(self, d):
        self.n += np.bincount(np.searchsorted(self.breaks, np.asarray(d).ravel(), side="right"),
                              minlength=len(self.n))

    def between(self, a, b):
        i = 0 if a == -np.inf else int(np.searchsorted(self.breaks, a)) + 1
        j = len(self.n) if b == np.inf else int(np.searchsorted(self.breaks, b)) + 1
        return float(self.n[i:j].sum()) * self.cell ** 2 / 1e6


def _bounds(polys):
    return np.array([[r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max()] for r in (p[0] for p in polys)]
                    ).reshape(-1, 4)


def _index(v, v0, cell):
    return np.floor((np.asarray(v, dtype=float) - v0) / cell).astype(np.int64)


def polygon_distance(polys, x, y, cell, reach, tile_cells=TILE_CELLS, area=None, region=None, box=None, tissue=None,
                     on=None):
    """The signed distance of points to the nearest edge of outlines (polygons [[outer, hole, ..], ..]; overlapping
    ones are joined), in µm. Measured in tiles, so that thousands of small outlines on a fine grid fit in memory; a
    point farther than `reach` gets inf (outside) or -inf (inside). area: an AreaCount that gets every grid square of
    the region (polygons; None: the whole box (x0, y0, x1, y1)). tissue: polygons; only an edge between two squares of
    the tissue counts then (signed_field), `area` gets only squares on it, and `on` (a boolean array, one per point) is
    set to True for the points on it."""
    from cartoagent_lite import boundary_spread as BS
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    out = np.full(len(x), np.inf)
    ext = [] if box is None or area is None else [np.asarray(box, dtype=float)]
    if len(x):
        ext.append(np.array([x.min(), y.min(), x.max(), y.max()]))
    if not ext:
        return out
    ext = np.array(ext)
    x0, y0 = (np.floor(ext[:, i].min() / cell) * cell for i in (0, 1))
    nx, ny = (int(np.floor((ext[:, i].max() - o) / cell)) + 1 for i, o in ((2, x0), (3, y0)))
    pad = int(np.ceil(reach / cell)) + 2
    side = max(int(tile_cells), 2 * pad)
    ntx, nty = -(-nx // side), -(-ny // side)
    ix, iy = _index(x, x0, cell), _index(y, y0, cell)
    tile = (iy // side) * ntx + ix // side
    order = np.argsort(tile, kind="stable")
    cut = np.searchsorted(tile[order], np.arange(ntx * nty + 1))
    B = _bounds(polys)
    core_of = np.s_[pad:-pad, pad:-pad]
    for t in range(ntx * nty):
        pts = order[cut[t]:cut[t + 1]]
        if not len(pts) and area is None:
            continue
        a, b = (t % ntx) * side, (t // ntx) * side
        w, h = min(side, nx - a), min(side, ny - b)
        g = BS.Grid(x0 + (a - pad) * cell, y0 + (b - pad) * cell, cell, w + 2 * pad, h + 2 * pad)
        gx0, gy0, gx1, gy1 = g.box
        hit = np.flatnonzero((B[:, 0] <= gx1) & (B[:, 2] >= gx0) & (B[:, 1] <= gy1) & (B[:, 3] >= gy0))
        sup = BS.grid_inside(tissue, g) if tissue is not None else None
        core = np.full((h, w), np.inf)
        if len(hit):
            ins = BS.grid_inside([polys[i] for i in hit], g)
            d = signed_field(ins, sup, cell)
            if d is None:                      # no edge here: every square is far inside or far outside
                core[_sides(ins, sup)[core_of]] = -np.inf
            else:
                core = d[core_of]
                core = np.where(np.abs(core) > reach, np.sign(core) * np.inf, core)
        if len(pts):
            out[pts] = core[iy[pts] - b, ix[pts] - a]
            if on is not None and sup is not None:
                on[pts] = sup[core_of][iy[pts] - b, ix[pts] - a]
        if area is not None:
            here = np.ones((h, w), bool) if region is None else \
                BS.grid_inside(region, BS.Grid(x0 + a * cell, y0 + b * cell, cell, w, h))
            area.add(core[here if sup is None else here & sup[core_of]])
    return out


def outlines_in(polys, region, box, near=0.0):
    """(outlines that meet the region, outlines within `near` µm of its box). region: polygons, or None for the
    box."""
    from cartoagent_lite import boundary_spread as BS
    B = _bounds(polys)
    x0, y0, x1, y1 = box
    close = np.flatnonzero((B[:, 0] <= x1 + near) & (B[:, 2] >= x0 - near) & (B[:, 1] <= y1 + near)
                           & (B[:, 3] >= y0 - near))
    meet = [i for i in close if B[i, 0] <= x1 and B[i, 2] >= x0 and B[i, 1] <= y1 and B[i, 3] >= y0]
    if region is None or not meet:
        return len(meet), len(close)
    size = [len(polys[i][0]) for i in meet]
    pts = np.vstack([polys[i][0] for i in meet])
    ok = BS.inside(region, pts[:, 0], pts[:, 1])
    hit = np.logical_or.reduceat(ok, np.cumsum(size) - size)
    n = int(hit.sum())
    step = max(x1 - x0, y1 - y0) / 300
    g = BS.Grid(x0, y0, step, int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1)
    mask = None
    for i in [m for m, h in zip(meet, hit) if not h]:       # no corner in the region: it may still cross or hold it
        if (B[i, 2] - B[i, 0]) < 2 * step and (B[i, 3] - B[i, 1]) < 2 * step:
            continue
        mask = BS.grid_inside(region, g) if mask is None else mask
        n += bool((BS.grid_inside([polys[i]], g) & mask).any())
    return n, len(close)


@dataclass
class Structure:
    """What the distance is measured to: outlines (polys; tissue: polygons, only edges on them count), or units with all
    their weight and the part that is signal, with the rule {sigma_um, min_fraction, min_density, min_area_um2} of
    label_mask."""
    polys: list = None
    tissue: list = None
    x: object = None
    y: object = None
    all_w: object = None
    sig_w: object = None
    rule: dict = None


@dataclass
class Field:
    """The distances of one region: d and on (True on the tissue that counts as area; None: everywhere) per set of
    points, the areas, the numbers of the regions table and what the check map needs. outline: {'polys', 'tissue'} of a
    structure made by labels or genes, for write_structures."""
    d: list
    on: list
    area: AreaCount
    info: dict
    map: dict
    outline: dict = None


def measure(structure, region, box, sets, cell, reach, breaks, tile_cells=TILE_CELLS, name="region"):
    """Field of one region. region: polygons, or None for the whole box (x0, y0, x1, y1); sets: [(x, y)] arrays of
    points inside the region; structure: a Structure, whose units may lie around the region."""
    from cartoagent_lite import boundary_spread as BS
    if structure.polys is not None:
        return _measure_outlines(structure, region, box, sets, cell, reach, breaks, tile_cells, name)
    from scipy import ndimage as ndi
    sx, sy = np.asarray(structure.x, dtype=float), np.asarray(structure.y, dtype=float)
    if not len(sx):
        raise NoEdge(f"region {name}: nothing to make the structure from")
    ext = np.array([box] + [[u.min(), v.min(), u.max(), v.max()] for u, v in [(sx, sy)] + list(sets) if len(u)])
    x0, y0 = (np.floor(ext[:, i].min() / cell) * cell for i in (0, 1))
    nx, ny = (int(np.floor((ext[:, i].max() - o) / cell)) + 1 for i, o in ((2, x0), (3, y0)))
    if nx * ny > MAX_GRID:
        raise EdgeProfileError(f"the grid of region {name} would hold {nx * ny / 1e6:.0f} million squares of {cell:g} "
                               "µm; give a larger --grid or a smaller region")
    flat = _index(sy, y0, cell) * nx + _index(sx, x0, cell)
    H = [np.bincount(flat, weights=np.asarray(w, dtype=float), minlength=nx * ny).reshape(ny, nx)
         for w in (structure.all_w, structure.sig_w)]
    r = structure.rule
    inside, support = label_mask(*H, cell, r["sigma_um"], r["min_fraction"], r["min_density"], r["min_area_um2"])
    d = signed_field(inside, support, cell)
    if d is None:
        s = r["sigma_um"] / cell
        A, T = (ndi.gaussian_filter(h, s, mode="constant") for h in H)
        top = f"{(T[support] / A[support]).max():.2g}" if support.any() else "nowhere measured"
        raise NoEdge(f"region {name}: no edge found (the structures cover none or all of the tissue): check the "
                     f"structure and its four rule values. Here the smoothed density goes up to {A.max() / cell ** 2:.2g} "
                     f"per µm², and the smoothed share on the tissue up to {top}")
    g = BS.Grid(x0, y0, cell, nx, ny)
    in_region = np.ones((ny, nx), bool) if region is None else BS.grid_inside(region, g)
    area = AreaCount(breaks, cell)
    area.add(d[in_region & support])
    at = [(_index(v, y0, cell), _index(u, x0, cell)) for u, v in sets]
    here = np.ones(len(sx), bool) if region is None else BS.inside(region, sx, sy)
    ins_u = d.ravel()[flat] < 0
    sig, rest = np.asarray(structure.sig_w, float), np.asarray(structure.all_w, float) - structure.sig_w
    share = [float(w[here & ins_u].sum() / w[here].sum()) if w[here].sum() > 0 else np.nan for w in (sig, rest)]
    n = int(ndi.label(inside & in_region)[1])
    info = {"structures": n, "structure_mm2": area.between(-np.inf, 0.0), "region_mm2": area.between(-np.inf, np.inf),
            "signal_inside": share[0], "other_inside": share[1]}
    k = max(1, int(np.ceil(max(nx, ny) / MAP_PX)))
    # the outlines are cut a little farther from the region than any typed distance reaches
    i0, i1 = (int(np.clip(_index(v, x0, cell), 0, nx)) for v in (box[0] - reach - 2 * cell, box[2] + reach + 3 * cell))
    j0, j1 = (int(np.clip(_index(v, y0, cell), 0, ny)) for v in (box[1] - reach - 2 * cell, box[3] + reach + 3 * cell))
    cut = np.s_[j0:j1, i0:i1]
    outline = {what: trace(m[cut], x0 + i0 * cell, y0 + j0 * cell, cell) for what, m in (("polys", inside),
                                                                                         ("tissue", support))}
    return Field([d[i] for i in at], [support[i] for i in at], area, info,
                 {"x0": x0, "y0": y0, "cell": cell * k, "inside": inside[::k, ::k], "tissue": support[::k, ::k],
                  "d": d[::k, ::k], "region": region}, outline)


def _measure_outlines(structure, region, box, sets, cell, reach, breaks, tile_cells, name):
    from cartoagent_lite import boundary_spread as BS
    polys, tissue = structure.polys, structure.tissue
    n, close = outlines_in(polys, region, box, reach)
    if not close:
        raise NoEdge(f"region {name}: no outline of the structure file lies in it or within {reach:g} µm of it")
    if (box[2] - box[0]) * (box[3] - box[1]) / cell ** 2 > 400 * MAX_GRID:
        raise EdgeProfileError(f"region {name} is too large for a grid of {cell:g} µm; give a larger --grid or a "
                               "smaller region")
    area = AreaCount(breaks, cell)
    x, y = (np.concatenate([np.asarray(s[i], dtype=float) for s in sets]) for i in (0, 1))
    on = np.zeros(len(x), bool) if tissue is not None else None
    d = polygon_distance(polys, x, y, cell, reach, tile_cells, area, region, box, tissue, on)
    cut = np.cumsum([0] + [len(s[0]) for s in sets])
    info = {"structures": n, "structure_mm2": area.between(-np.inf, 0.0), "region_mm2": area.between(-np.inf, np.inf),
            "signal_inside": np.nan, "other_inside": np.nan}
    # the map also shows what lies around the region as far as a distance reaches: the nearest edge may be there
    mc = max(cell, (max(box[2] - box[0], box[3] - box[1]) + 2 * reach) / MAP_PX)
    gx0, gy0 = (np.floor((box[i] - reach) / mc) * mc for i in (0, 1))
    g = BS.Grid(gx0, gy0, mc, int((box[2] + reach - gx0) / mc) + 1, int((box[3] + reach - gy0) / mc) + 1)
    B = _bounds(polys)
    gx1, gy1 = g.box[2:]
    hit = np.flatnonzero((B[:, 0] <= gx1) & (B[:, 2] >= gx0) & (B[:, 1] <= gy1) & (B[:, 3] >= gy0))
    ins = BS.grid_inside([polys[i] for i in hit], g)
    sup = BS.grid_inside(tissue, g) if tissue is not None else None
    return Field([d[a:b] for a, b in zip(cut, cut[1:])],
                 [on[a:b] if on is not None else None for a, b in zip(cut, cut[1:])], area, info,
                 {"x0": g.x0, "y0": g.y0, "cell": mc, "inside": ins, "tissue": sup, "d": signed_field(ins, sup, mc),
                  "region": region})


# ---------------------------------------------------------------- the edge as outlines, written and read back

def trace(mask, x0, y0, cell):
    """The outlines [[outer, hole, ..], ..] (closed rings, µm) of the True squares of a grid. A line passes midway
    between the centre of a square and of its neighbour on the other side, so it follows straight edges of the squares
    and cuts their corners, and every centre stays on its side: the same grid gives the same squares back. Squares that
    touch at a corner only are apart. Corners on a straight line are left out; nothing else is simplified."""
    import contourpy
    ny, nx = mask.shape
    z = np.zeros((ny + 2, nx + 2))
    z[1:-1, 1:-1] = mask
    at = [o + (np.arange(-1, n + 1) + 0.5) * cell for o, n in ((x0, nx), (y0, ny))]
    pts, offsets = contourpy.contour_generator(*at, z, fill_type="OuterOffset").filled(0.5, 2.0)
    out = []
    for p, o in zip(pts, offsets):
        rings = []
        for a, b in zip(o, o[1:]):
            r = p[a:b - 1]
            step = np.round((np.roll(r, -1, axis=0) - r) / cell * 2).astype(int)
            turn = np.roll(step, 1, axis=0)
            r = r[step[:, 0] * turn[:, 1] != step[:, 1] * turn[:, 0]]
            rings.append(np.vstack([r, r[:1]]))
        out.append(rings)
    return out


def _coordinates(polys):
    return [[np.round(r, WRITE_DIGITS).tolist() for r in p] for p in polys]


def write_structures(path, items, cell):
    """The structures that labels or genes made, as a GeoJSON file in µm that CartoScope opens and --structure-file
    reads: one MultiPolygon per item {polys, tissue, sample, region, catalog}, holes kept. Its properties name the
    Sample, the region, the Catalog id and the grid, and hold the outlines of the tissue, so that the rim of the tissue
    is not an edge when the file is read. Returns the path, or None when no item has a structure near its region."""
    feats = []
    for it in items:
        if not it["polys"]:
            continue
        title = f"{STRUCTURE_TITLE}{it['sample']}/{it['region']}"
        feats.append({"type": "Feature", "properties": {
            "title": title, "name": title, "color": STRUCTURE_COLOR, "catalogId": it.get("catalog") or "",
            "sample": it["sample"], "region": it["region"], "grid_um": cell, "tissue": _coordinates(it["tissue"])},
            "geometry": {"type": "MultiPolygon", "coordinates": _coordinates(it["polys"])}})
    if not feats:
        return None
    Path(path).write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":"),
                                     ensure_ascii=False) + "\n", encoding="utf-8")
    return str(path)


@dataclass
class Outlines:
    """One feature of a structure file: its polygons, the Sample, Catalog id and region it names (None: it names none)
    and the outlines of the tissue it was found on. own: written by write_structures."""
    polys: list
    sample: str = None
    catalog: str = None
    region: str = None
    tissue: list = None
    own: bool = False


def outlines_of(title, props, polys):
    """Outlines of a feature. A file of write_structures that lost its properties (CartoScope keeps the title) is known
    by its title, 'structure of SAMPLE/REGION'; a title without the slash is that of a plain outline."""
    from cartoagent_lite.boundary_spread import polygons_of
    props, title = props or {}, str(title or "")
    own = title.startswith(STRUCTURE_TITLE) and "/" in title[len(STRUCTURE_TITLE):]
    sample, region = props.get("sample"), props.get("region")
    if own and region is None:
        sample, _, region = title[len(STRUCTURE_TITLE):].partition("/")
    tissue = props.get("tissue") if own else None
    return Outlines(polys, None if sample is None else str(sample), str(props.get("catalogId") or "") or None,
                    str(region) if own and region is not None else None,
                    polygons_of({"type": "MultiPolygon", "coordinates": tissue}) if tissue else None, own)


def read_outlines(path):
    """[Outlines] of a GeoJSON file. (cartoagent reads the file with its own reader and calls outlines_of.)"""
    from cartoagent_lite import boundary_spread as BS
    found = BS._read_regions([path])                       # stops with one sentence when the file is not an ROI file
    doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    feats = (doc.get("features") or [doc]) if isinstance(doc, dict) else doc
    props = [f.get("properties") or {} for f in feats if isinstance(f, dict)]
    by_title = {str(p.get("title", p.get("name"))): p for p in props if isinstance(p, dict)}
    return [outlines_of(title, by_title.get(title), polys) for title, polys in found]


def outlines_for(items, sample, region):
    """(Structure of one region, a note or None) of the features [Outlines] of a structure file. sample: the names of the
    Sample at hand (its id, its Catalog id). When a feature names this Sample, those of other Samples are left out; a
    feature of write_structures is used for its own region, when there is one."""
    names = {str(n) for n in sample if n}
    mine = [i.sample in names or i.catalog in names for i in items]
    use = [i for i, m in zip(items, mine) if m or not (i.sample or i.catalog)] if any(mine) else \
        [i for i in items if not i.sample]
    if not use:
        raise NoEdge(f"region {region}: the outlines of the structure file belong to other Samples "
                     f"({', '.join(sorted({i.sample for i in items}))})")
    made = [i for i in use if i.own]
    here = [i for i in made if i.region == region]
    said = None
    if here:
        use = here + [i for i in use if not i.own]
        made = here
    elif made:
        said = (f"region {region}: the structure file was made for other regions "
                f"({', '.join(dict.fromkeys(i.region for i in made))}); an edge farther from them than its distances "
                "reached is not in it")
    tissue = None
    if made and all(i.tissue for i in made):
        tissue = [p for i in made for p in i.tissue]
    elif made:
        said = (said + ". " if said else "") + (
            f"region {region}: the outlines have lost the tissue they were found on (the property `tissue`), so the rim "
            "of the tissue counts as an edge")
    return Structure(polys=[p for i in use for p in i.polys], tissue=tissue), said


# ---------------------------------------------------------------- the sums

class Weights:
    """The weights of the units of one layer: slots [(K, w)] (up to three labels per molecule, one per cell), or a
    matrix (units x labels) with the transcripts of each unit."""

    def __init__(self, slots=None, matrix=None, count=None):
        self.slots, self.matrix, self.count = slots, matrix, count

    def ks(self):
        return [np.array([self.matrix.shape[1] - 1])] if self.matrix is not None else [k for k, _ in self.slots]

    def mass(self, group, ng, n):
        """(ng, n) summed weight by group (-1: not counted) and label."""
        sel = np.flatnonzero(group >= 0)
        if self.matrix is not None:
            from scipy import sparse
            G = sparse.csr_matrix((np.asarray(self.count, float)[sel], (group[sel], sel)),
                                  shape=(ng, len(group)))
            m = np.zeros((ng, n))
            m[:, :self.matrix.shape[1]] = G @ self.matrix.astype(np.float64)
            return m
        out = np.zeros(ng * n)
        g = group[sel]
        for k, w in self.slots:
            ks, ws = k[sel], w[sel]
            ok = ks >= 0
            out += np.bincount(g[ok] * n + ks[ok], weights=ws[ok], minlength=ng * n)
        return out.reshape(ng, n)

    def by_label(self, sel):
        """Yields (K, indices of units, their weights) for the units `sel` with weight on K."""
        if self.matrix is not None:
            cnt = np.asarray(self.count, float)[sel]
            for k in range(self.matrix.shape[1]):
                w = self.matrix[sel, k] * cnt
                ok = w > 0
                yield k, sel[ok], w[ok]
            return
        K = np.concatenate([k[sel] for k, _ in self.slots])
        W = np.concatenate([w[sel] for _, w in self.slots])
        U = np.tile(sel, len(self.slots))
        ok = (K >= 0) & (W > 0)
        K, W, U = K[ok], W[ok], U[ok]
        o = np.argsort(K, kind="stable")
        ks, at = np.unique(K[o], return_index=True)
        for k, i, j in zip(ks, at, np.r_[at[1:], len(o)]):
            yield int(k), U[o[i:j]], W[o[i:j]]


@dataclass
class Points:
    """Units with their place, their count (transcripts; 1 for a cell), their weights and their most probable label
    (-1: none) per layer."""
    x: object
    y: object
    count: object
    weights: dict = field(default_factory=dict)
    top: dict = field(default_factory=dict)

    def __len__(self):
        return len(self.x)

    def take(self, m):
        i = np.flatnonzero(m) if np.asarray(m).dtype == bool else np.asarray(m)
        w = {lid: Weights([(k[i], v[i]) for k, v in o.slots]) if o.matrix is None
             else Weights(matrix=o.matrix[i], count=np.asarray(o.count)[i]) for lid, o in self.weights.items()}
        return Points(self.x[i], self.y[i], self.count[i], w, {lid: t[i] for lid, t in self.top.items()})


def points_from_molecules(df, layer_ids, hard=False):
    """Points of a molecule table (x y count <layer>_K1 ..): count x probability on each of up to three labels, or the
    count on the most probable one (hard)."""
    from cartoagent_lite.composition import slots
    return Points(df["x"].to_numpy(float), df["y"].to_numpy(float), df["count"].to_numpy(float),
                  {lid: Weights(slots(df, lid, hard)) for lid in layer_ids},
                  {lid: df[f"{lid}_K1"].to_numpy().astype(np.int64) for lid in layer_ids})


def points_from_hexagons(x, y, P, transcripts, lid, hard=False):
    """Points of hexagons: every label of the model with its probability x the transcripts of the hexagon (hard: all
    transcripts on the most probable label)."""
    P, n = np.asarray(P), np.asarray(transcripts, dtype=float)
    if not np.isfinite(n).all() or len(n) != len(P):
        raise EdgeProfileError(f"the hexagons of {lid} have no transcript count")
    top = np.where(P.max(axis=1) > 0, P.argmax(axis=1), -1).astype(np.int64) if len(P) else np.zeros(0, np.int64)
    w = Weights([(top, np.where(top >= 0, n, 0.0))]) if hard else Weights(matrix=P, count=n)
    return Points(np.asarray(x, float), np.asarray(y, float), n, {lid: w}, {lid: top})


def points_from_cells(x, y, K, lid):
    """Points of segmented cells: each counts one, for its cluster (K below 0: no cluster)."""
    K = np.asarray(K, dtype=np.int64)
    K = np.where(K >= 0, K, -1)
    return Points(np.asarray(x, float), np.asarray(y, float), np.ones(len(K)),
                  {lid: Weights([(K, (K >= 0).astype(float))])}, {lid: K})


def _log2(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.log2(np.asarray(a, dtype=float) / np.asarray(b, dtype=float))
    return np.where(np.isfinite(v), v, np.nan)


def _div(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.asarray(a, dtype=float) / np.asarray(b, dtype=float)
    return np.where(np.isfinite(v), v, np.nan)


def _of_kept(mass, kept):
    """(share among the kept labels (NaN for the others), the mass of the kept labels) of (.., n) sums."""
    if kept is None:
        return np.full(mass.shape, np.nan), np.full(mass.shape[:-1], np.nan)
    tot = (mass * kept).sum(axis=-1)
    return np.where(kept, _div(mass, tot[..., None]), np.nan), tot


def _middle(edges):
    a, b = np.asarray(edges[:-1], float), np.asarray(edges[1:], float)
    return np.where(np.isfinite(a) & np.isfinite(b), (np.where(np.isfinite(a), a, 0) + np.where(np.isfinite(b), b, 0))
                    / 2, np.where(np.isfinite(a), a, b))


def edge_tables(points, d, layers, edges, zones=(), pairs=(), relative=None, area=None, on=None, min_count=None,
                blocks_um=None, draws=2000, seed=0, weight="posterior", units="molecules", identity=None,
                first_layer=0, note=_quiet):
    """{'bins', 'labels', 'zones', 'compare'}: the tables of one region (module doc).

    points: Points; d: the signed distance of each; layers: objects with id, n_labels, names, colors
    (composition.Layer); zones: [(name, A, B)]; pairs: [(zone A, zone B)]; relative: {layer id: Relative}, None or
    empty: no relative columns; area: an AreaCount; on: True for the units on the area it counts (None: all);
    min_count: a ratio is left empty when the two zones hold less mass of the label together; blocks_um: side of the
    squares drawn again for the interval; seed: a number or a list of numbers (the place of the layer is added);
    identity: {sample, dataset, region}."""
    from cartoagent_lite import composition as C
    from cartoagent_lite.axis_profile import weighted_quantiles
    relative = relative or {}
    ident = {"sample": None, "dataset": None, "region": None, **(identity or {})}
    d = np.asarray(d, dtype=float)
    edges = np.asarray(edges, dtype=float)
    nb = len(edges) - 1
    used = member(d, edges[0], edges[-1])
    idx = np.where(used, np.clip(np.searchsorted(edges, d, side="right") - 1, 0, nb - 1), -1)
    s_mid = _middle(edges)
    bin_n = np.bincount(idx[used], minlength=nb)
    bin_count = np.bincount(idx[used], weights=points.count[used], minlength=nb)
    in_zone = {z: np.where(used & member(d, a, b), 0, -1) for z, a, b in zones}
    b_area = np.array([area.between(a, b) if area is not None else np.nan for a, b in zip(edges, edges[1:])])
    thing = "cells" if units == "cells" else "transcripts"
    out = {k: [] for k in ("bins", "labels", "zones", "compare")}
    if blocks_um:
        blk = np.full(len(d), -1, dtype=np.int64)
        if used.any():
            cells = np.floor(np.c_[points.x[used], points.y[used]] / float(blocks_um)).astype(np.int64)
            blk[used] = np.unique(cells, axis=0, return_inverse=True)[1].ravel()
        n_blocks = int(blk.max()) + 1 if len(blk) else 0
        if n_blocks < 2 and pairs:
            note("%s: the units lie in %d square(s) of %g µm, so no interval can be given", ident["region"], n_blocks,
                 float(blocks_um))
    for li, ly in enumerate(layers):
        W = points.weights[ly.id]
        n = C.n_labels(ly, W.ks() + [points.top[ly.id]], note)
        names, colors = C.names_colors(ly, n)
        rel = relative.get(ly.id)
        kept = rel.kept(n) if rel is not None else None
        texts = {"share_of": share_text(units)}
        rel_text = share_text(units, rel) if rel is not None else ""
        head = {"layer": ly.id, "K": np.arange(n), "name": names, "color": colors}
        kept_col = np.where(kept, 1, 0) if kept is not None else np.full(n, "", dtype=object)

        def top_counts(group, ng, t=points.top[ly.id], n=n):
            ok = (group >= 0) & (t >= 0)
            return np.bincount(group[ok] * n + t[ok], minlength=ng * n).reshape(ng, n)

        mass = W.mass(idx, nb, n)
        lab = mass.sum(axis=1)
        on_mass = mass if on is None else W.mass(np.where(on, idx, -1), nb, n)
        total = mass.sum(axis=0)
        frac, frac_all = _div(mass, lab[:, None]), _div(total, total.sum())
        frel, base = _of_kept(mass, kept)
        frel_all, _ = _of_kept(total, kept)
        nmol = top_counts(idx, nb)
        b, k = np.repeat(np.arange(nb), n), np.tile(np.arange(n), nb)
        t = pd.DataFrame({
            "layer": ly.id, "bin": b, "s_start": edges[b], "s_mid": s_mid[b], "s_end": edges[b + 1], "K": k,
            "name": np.tile(np.asarray(names, dtype=object), nb), "color": np.tile(np.asarray(colors, dtype=object), nb),
            "mass": mass.ravel(), "fraction": frac.ravel(), "per1k": 1000 * _div(mass, bin_count[:, None]).ravel(),
            "n_molecules": nmol.ravel(), "coverage": np.repeat(_div(lab, bin_count), n),
            "bin_molecules": np.repeat(bin_n, n), "bin_count": np.repeat(bin_count, n),
            "labeled_mass": np.repeat(lab, n), "weight": weight, **ident, "units": units,
            "of_label": _div(mass, total[None, :]).ravel(), "log2_vs_all": _log2(frac, frac_all[None, :]).ravel(),
            "area_mm2": np.repeat(b_area, n), "per_mm2": _div(on_mass, b_area[:, None]).ravel(), **texts})
        if relative:
            t = t.assign(kept=np.tile(kept_col, nb), kept_mass=np.repeat(base, n), fraction_rel=frel.ravel(),
                         log2_vs_all_rel=_log2(frel, frel_all[None, :]).ravel(), share_of_rel=rel_text)
        out["bins"].append(t)

        # the other direction: where the mass of each label lies
        q = np.full((n, len(QUANTILES)), np.nan)
        inside = np.full(n, np.nan)
        for kk, u, w in W.by_label(np.flatnonzero(used)):
            if len(u):
                q[kk] = weighted_quantiles(d[u], w, QUANTILES)
                inside[kk] = float(w[d[u] < 0].sum() / w.sum())
        t = pd.DataFrame({**ident, **head, "units": units, "mass": total, "n_molecules": nmol.sum(axis=0),
                          "fraction": frac_all,
                          **{f"d_q{int(100 * v):02d}": q[:, i] for i, v in enumerate(QUANTILES)},
                          "inside": inside, **texts})
        if relative:
            t = t.assign(kept=kept_col, fraction_rel=frel_all, share_of_rel=rel_text)
        out["labels"].append(t)

        Z, N = {}, {}
        for z, a, e in zones:
            g = in_zone[z]
            Z[z], N[z] = W.mass(g, 1, n)[0], top_counts(g, 1)[0]
            m_on = Z[z] if on is None else W.mass(np.where(on, g, -1), 1, n)[0]
            f, (fr, zb) = _div(Z[z], Z[z].sum()), _of_kept(Z[z], kept)
            za = area.between(a, e) if area is not None else np.nan
            t = pd.DataFrame({**ident, **head, "zone": z, "from_um": a, "to_um": e, "mass": Z[z], "fraction": f,
                              "n_molecules": N[z], "bin_count": float(points.count[g >= 0].sum()),
                              "labeled_mass": Z[z].sum(), "log2_vs_all": _log2(f, frac_all), "area_mm2": za,
                              "per_mm2": _div(m_on, za), "units": units, **texts})
            if relative:
                t = t.assign(kept=kept_col, kept_mass=float(zb), fraction_rel=fr, log2_vs_all_rel=_log2(fr, frel_all),
                             share_of_rel=rel_text)
            out["zones"].append(t)

        by_block = {}
        for pi, (a, e) in enumerate(pairs):
            fa, fb = _div(Z[a], Z[a].sum()), _div(Z[e], Z[e].sum())
            (ra, ka), (rb, kb) = _of_kept(Z[a], kept), _of_kept(Z[e], kept)
            whole = float(_log2(_div(ka, Z[a].sum()), _div(kb, Z[e].sum())))
            v = {"log2_ratio": _log2(fa, fb), "log2_ratio_rel": _log2(ra, rb)}
            why = np.where(Z[a] <= 0, f"no {thing} in {a}", np.where(Z[e] <= 0, f"no {thing} in {e}", np.where(
                Z[a] < LEAST, f"less than one {thing[:-1]} in {a}", np.where(
                    Z[e] < LEAST, f"less than one {thing[:-1]} in {e}", "")))).astype(object)
            few = why != ""                       # a share of almost nothing gives any ratio
            if min_count is not None:
                low = (Z[a] + Z[e] < min_count) & ~few
                why[low] = f"fewer than {min_count:g} {thing}"
                few |= low
            lim = {c: np.full(n, np.nan) for c in ("lo", "hi", "lo_rel", "hi_rel")}
            if blocks_um and n_blocks >= 2:
                for z in (a, e):
                    if z not in by_block:
                        by_block[z] = W.mass(np.where(in_zone[z] >= 0, blk, -1), n_blocks, n)
                rng = np.random.default_rng([*np.atleast_1d(seed).tolist(), first_layer + li, pi])
                lim.update(_interval(by_block[a], by_block[e], kept, rng, draws))
                why[(why == "") & ~np.isfinite(lim["lo"])] = (f"no interval: less than one {thing[:-1]} in a zone in more "
                                                              "than 2.5 % of the draws")
            for c in v:
                v[c] = np.where(few, np.nan, v[c])
            for c in lim:
                lim[c] = np.where(np.isfinite(v["log2_ratio_rel" if c.endswith("_rel") else "log2_ratio"]), lim[c],
                                  np.nan)
            t = pd.DataFrame({**ident, **head, "zone_a": a, "zone_b": e, "fraction_a": fa, "fraction_b": fb,
                              "mass_a": Z[a], "mass_b": Z[e], "n_a": N[a], "n_b": N[e],
                              "log2_ratio": v["log2_ratio"], "lo": lim["lo"], "hi": lim["hi"],
                              "n_blocks": n_blocks if blocks_um else pd.NA, "units": units, **texts, "note": why})
            if relative:
                t = t.assign(kept=kept_col, fraction_rel_a=ra, fraction_rel_b=rb, log2_ratio_rel=v["log2_ratio_rel"],
                             lo_rel=lim["lo_rel"], hi_rel=lim["hi_rel"],
                             log2_ratio_kept=np.where(kept, whole, np.nan) if kept is not None else np.nan,
                             share_of_rel=rel_text)
            out["compare"].append(t)
    return {kind: pd.concat(ts, ignore_index=True) if ts else pd.DataFrame(columns=table_columns(kind, relative))
            for kind, ts in out.items()} | {"n_used": int(used.sum())}


def _interval(A, B, kept, rng, draws, step=200):
    """{lo, hi, lo_rel, hi_rel}: the middle 95 % of the log2 ratio over `draws` draws of the blocks (rows of A and B,
    the summed weights of the two zones) with replacement. A draw with less than one transcript (cell) of the label in
    either zone has no ratio, as the table; when these are more than 2.5 % of the draws, the limits are unknown (NaN)."""
    nb = len(A)
    got = {"": [], "_rel": []}
    for i in range(0, int(draws), step):
        w = rng.multinomial(nb, np.full(nb, 1.0 / nb), min(step, int(draws) - i)).astype(float)
        a, b = w @ A, w @ B
        some = (a >= LEAST) & (b >= LEAST)
        got[""].append(np.where(some, _log2(_div(a, a.sum(1, keepdims=True)), _div(b, b.sum(1, keepdims=True))), np.nan))
        if kept is not None:
            got["_rel"].append(np.where(some, _log2(_of_kept(a, kept)[0], _of_kept(b, kept)[0]), np.nan))
    out = {}
    for tail, parts in got.items():
        if not parts:
            continue
        v = np.vstack(parts)
        ok = np.isfinite(v).mean(axis=0) >= 0.975
        lo, hi = np.full(v.shape[1], np.nan), np.full(v.shape[1], np.nan)
        if ok.any():
            lo[ok], hi[ok] = np.nanpercentile(v[:, ok], [2.5, 97.5], axis=0)
        out["lo" + tail], out["hi" + tail] = lo, hi
    return out


def table_columns(kind, relative):
    """The columns of a table in the order they are written; the relative ones only when a layer asks for them."""
    cols = {"bins": EDGE_COLS, "labels": LABEL_COLS, "zones": ZONE_COLS, "compare": COMPARE_COLS,
            "regions": REGION_COLS}[kind]
    return cols + (REL_COLS.get(kind, []) if relative else [])


def join_tables(parts, relative):
    """{kind: one table} of the edge_tables results of every region."""
    out = {}
    for kind in ("bins", "labels", "zones", "compare"):
        ts = [p[kind] for p in parts if len(p[kind])]
        cols = table_columns(kind, relative)
        out[kind] = pd.concat(ts, ignore_index=True)[cols] if ts else pd.DataFrame(columns=cols)
    return out


# ---------------------------------------------------------------- words

def structure_note(layer, ks):
    """The sentence for a structure whose own labels are profiled without a relative share."""
    return (f"The labels that make the structure ({layer}: {', '.join(map(str, ks))}) are also in the profiled layer, "
            "so they change at the edge by construction and move every other absolute share; read the relative values "
            "too (--exclude-labels structure)")


def no_ratio(compare):
    """True for the rows whose label has less than one transcript (cell) in either zone, and so no ratio."""
    return ((compare["mass_a"].astype(float) < LEAST) | (compare["mass_b"].astype(float) < LEAST)).to_numpy()


def used_words(used, kept, read, units, masked):
    """'N of M molecules within the bins', with a mask 'N of M molecules that pass --mask within the bins (R read)'."""
    if masked:
        return f"{used:,} of {kept:,} {units} that pass --mask within the bins ({read:,} read)"
    return f"{used:,} of {read:,} {units} within the bins"


def hole_words(holed, n, units):
    """What a printed line says of a region with a hole ('' without one); n: how many units were read there."""
    return f"; the {units} inside a hole of the region are left out" + (f" ({n:,})" if n else "") if holed else ""


def edge_file_words(path, cell):
    return (f"the structures as outlines: {Path(path).name}; after a correction by hand give it back with "
            f"--structure-file (and --grid {cell:g} for the same squares)")


def area_text(on_tissue, whole_box):
    """on_tissue: True, False, or 'file' when the outline file holds the tissue."""
    if on_tissue == "file":
        return ("Areas count the grid squares of the region on the tissue that the outline file holds, and the amounts per "
                "mm² only the units on them")
    if on_tissue:
        return ("Areas count the grid squares of the region on tissue (where the smoothed density of the counted units "
                "reaches the tissue limit), and the amounts per mm² only the units on them")
    return ("Areas count every grid square of the " + ("box around all units" if whole_box else "region")
            + ", with or without tissue")


def notes_text(info):
    """Sentences ready for a caption. info: structure (text), units, hard, layers, relative {layer: text},
    structure_labels (layer, [K]) or None, own (True when they are profiled without a relative share), rule or None,
    grid_um, on_tissue, whole_box, masks, holes [(region, units left out)], ratios (True with --compare), min_count,
    blocks_um, draws, regions [(sample, region)], draft [layer]."""
    u = info["units"]
    thing = "cells" if u == "cells" else "transcripts"
    out = [f"Distances are measured to the nearest edge of {info['structure']}: below 0 inside, above 0 outside."]
    if u == "cells":
        out.append("Each segmented cell counts one, for its cluster; shares are shares of cells.")
    elif u == "hexagons":
        out.append("Each hexagon counts its transcripts, " + ("all for its most probable label." if info["hard"] else
                                                                "divided over the labels by their probabilities."))
    else:
        out.append("Each transcript counts for its most probable label." if info["hard"] else
                   "Each transcript counts with its probability for each of its three most probable labels.")
    if info.get("masks"):
        out.append("Only transcripts whose most probable label is one of " + "; ".join(info["masks"])
                   + " are counted.")
    out.append(f"Absolute shares are shares of all {share_text(u)} of the layer.")
    for lid, text in (info.get("relative") or {}).items():
        out.append(f"Relative shares of {lid} are shares of the {text}.")
    if info.get("own"):
        out.append(structure_note(*info["structure_labels"]) + ".")
    r = info.get("rule")
    if r:
        out.append(f"The structures are the places where the smoothed share (Gaussian, {r['sigma_um']:g} µm) is at "
                   f"least {r['min_fraction']:g} and the smoothed density of all counted units at least "
                   f"{r['min_density']:g} per µm²; pieces and holes below {r['min_area_um2']:g} µm² are dropped.")
    out.append(f"Distances are measured on a grid of {info['grid_um']:g} µm; a run with half of it (--grid "
               f"{info['grid_um'] / 2:g}) shows whether a ratio near the edge depends on the grid.")
    out.append(area_text(info["on_tissue"], info["whole_box"]) + "."
               + (" The mask is a rule per transcript and does not make the area smaller." if info.get("masks") else ""))
    if info.get("holes"):
        out.append(f"The {u} inside a hole of a region are left out ("
                   + ", ".join(f"{name}: {n:,}" if n else name for name, n in info["holes"]) + ").")
    if info.get("ratios"):
        out.append(f"A label with less than one {thing[:-1]} in at least one of the two zones has no ratio.")
    if info.get("min_count") is not None:
        out.append(f"A ratio is left out when the two zones hold fewer than {info['min_count']:g} {thing} of the label.")
    if info.get("blocks_um"):
        out.append(f"The interval comes from drawing the {info['blocks_um']:g} µm squares of this region again "
                   f"({info['draws']} draws, middle 95 %). It describes this section only, not other sections, animals "
                   f"or patients. A label with less than one {thing[:-1]} in a zone in more than 2.5 % of the draws has "
                   "no interval.")
    else:
        out.append("No interval or test was computed.")
    samples = [s for s, _ in info.get("regions", [])]
    if len(samples) > len(set(samples)):
        out.append("Regions of one section are not independent; the counts describe these regions.")
    if info.get("draft"):
        out.append(f"The label names of {' and '.join(info['draft'])} are draft names.")
    return " ".join(out)


# ---------------------------------------------------------------- the lines of the label panels

def is_edge_table(df):
    """True for a table of bins of this module (OUT.edge.tsv)."""
    return {"region", "of_label", "s_mid"} <= set(df.columns)


def line_names(ids):
    """{(dataset, sample, region): name}: the shortest of region, sample, sample/region, dataset/sample/region that
    tells every line apart."""
    ids = list(dict.fromkeys(ids))
    text = [tuple("" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v) for v in i) for i in ids]
    for make in (lambda t: t[2], lambda t: t[1], lambda t: f"{t[1]}/{t[2]}", lambda t: "/".join(t)):
        got = [make(t) for t in text]
        if len(set(got)) == len(got) and all(got):
            return dict(zip(ids, got))
    return dict(zip(ids, ["/".join(t) for t in text]))


def edge_lines(tables):
    """(one table with the column `line`, the line names in order) of [(table, file)]. Two files that hold the same
    region of the same Sample are refused."""
    parts, where = [], {}
    for df, src in tables:
        d = df.copy()
        d["_id"] = list(zip(d["dataset"], d["sample"], d["region"].astype(str)))
        for i in dict.fromkeys(d["_id"]):
            key = tuple(str(v) for v in i)
            if where.get(key, src) != src:
                raise EdgeProfileError(f"{where[key]} and {src} both hold region {i[2]} of Sample {i[1]}; give each "
                                       "region once")
            where[key] = src
        parts.append(d)
    out = pd.concat(parts, ignore_index=True)
    names = line_names(out["_id"])
    out["line"] = out["_id"].map(names)
    return out.drop(columns="_id"), list(names.values())


def median_words(df):
    """'median of 8 regions (2 Samples)' for the lines of a table."""
    r = df[["dataset", "sample", "region"]].astype(str).drop_duplicates()
    n, m = len(r), len(r[["dataset", "sample"]].drop_duplicates())
    s = f"{m} Sample{'s' if m > 1 else ''}"
    return f"median of {s}" if n == m and m > 1 else f"median of {n} regions ({s})"


def log_drawn(values, mass):
    """The log2 values a figure draws: NaN where the bin holds less than one transcript (cell) of the label. A label
    with a mass near 0 has a log2 far below every other one (-100 and less), which would flatten the panel."""
    return np.where(np.asarray(mass, dtype=float) >= 1, np.asarray(values, dtype=float), np.nan)


def panel_lines(df, column, min_count=DEFAULT_MIN_COUNT, keep=None, top=DEFAULT_TOP, lines=None, median=False,
                layers=None, grouped=False, note=_quiet):
    """The values of the label panels: ([{layer, K, name, color, series: [(line, x, y)], median: (x, y) or None}],
    info). A bin with fewer than min_count units (bin_count) is a gap in that line, and for a log2 value also a bin with
    less than one transcript of the label (log_drawn); bins open at one end are not drawn. The median is given only at
    the distances where every line that has the layer has enough units. grouped: the labels are label groups (every
    group, in group order).
    info: lines, shown {layer: [K]}, blank {line: bins left blank}, open_bins, bins."""
    from cartoagent_lite.axis_profile import choose_labels
    lines = list(lines or dict.fromkeys(df["line"]))
    df = df[df["line"].isin(lines)]
    fin = np.isfinite(df["s_start"].to_numpy(float)) & np.isfinite(df["s_end"].to_numpy(float))
    info = {"lines": lines, "shown": {}, "blank": {}, "open_bins": 0, "bins": 0}
    ends = df.loc[~fin, ["line", "s_start", "s_end"]].drop_duplicates()
    info["open_bins"] = len(ends[["s_start", "s_end"]].drop_duplicates())
    df = df[fin]
    if not len(df):
        raise EdgeProfileError("no bin with two finite ends is left to draw")
    panels = []
    for lay in layers or list(dict.fromkeys(df["layer"])):
        g = df[df["layer"] == lay]
        have = [ln for ln in lines if (g["line"] == ln).any()]
        mids = np.unique(g["s_mid"].to_numpy(float))
        first = g.drop_duplicates(["line", "s_mid"]).set_index(["line", "s_mid"])["bin_count"].unstack("line")
        ok = {ln: first[ln].reindex(mids).to_numpy(float) >= min_count for ln in have}
        info["bins"] = max(info["bins"], len(mids))
        for ln in have:
            info["blank"][ln] = max(info["blank"].get(ln, 0), int((~ok[ln]).sum()))
        want = g if column != "fraction_rel" and column != "log2_vs_all_rel" else g[g[column].notna()]
        ks = choose_labels(want if len(want) else g, lay, keep or {}, top, grouped, note=note)
        info["shown"][lay] = ks
        for k in ks:
            r = g[g["K"].astype(int) == k]
            if column in LOG_VALUES:
                r = r.assign(**{column: log_drawn(r[column], r["mass"])})
            wide = r.set_index(["s_mid", "line"])[column].unstack("line").reindex(index=mids, columns=have)
            series = [(ln, mids, np.where(ok[ln], wide[ln].to_numpy(float), np.nan)) for ln in have]
            med = None
            if median:
                all_ok = np.logical_and.reduce([ok[ln] for ln in have])
                m = np.full(len(mids), np.nan)
                Y = np.vstack([y for _, _, y in series])
                use = all_ok & np.isfinite(Y).all(axis=0)
                m[use] = np.median(Y[:, use], axis=0)
                med = (mids, m)
            panels.append({"layer": lay, "K": int(k), "name": str(r["name"].iloc[0]), "color": r["color"].iloc[0],
                           "series": series, "median": med})
    return panels, info


def lines_table(panels):
    """What the panels draw, one row per point: layer K name line s_mid value (line `median` for the median)."""
    rows = []
    for p in panels:
        for ln, x, y in p["series"] + ([("median", *p["median"])] if p["median"] is not None else []):
            rows.append(pd.DataFrame({"layer": p["layer"], "K": p["K"], "name": p["name"], "line": ln, "s_mid": x,
                                      "value": y}))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(
        columns=["layer", "K", "name", "line", "s_mid", "value"])


def value_label(column, units, share_of=None, share_of_rel=None):
    """The y axis of a value column of the bins table."""
    thing = "cells" if units == "cells" else "transcripts"
    return {"fraction": f"share of {share_of or share_text(units)}", "fraction_rel": f"share of {share_of_rel}",
            "mass": thing, "per1k": f"per 1000 {thing}", "per_mm2": f"{thing} per mm²",
            "of_label": f"share of the label's own {thing}",
            "log2_vs_all": f"log2 share of {share_of or share_text(units)}, vs all distances",
            "log2_vs_all_rel": f"log2 share of {share_of_rel}, vs all distances"}[column]


def wrap_title(text, width_mm, size_pt, most=3):
    """The text on at most `most` lines of width_mm (bold, measured as drawn): broken at spaces, after : _ / - and
    before a capital inside a word (names such as FastSkeletalMuscle), and only where nothing else fits inside a
    word."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    font = FontProperties(weight="bold", size=size_pt)

    def width(s):
        return TextPath((0, 0), s, prop=font).get_extents().width * 25.4 / 72 if s.strip() else 0.0
    parts = [t for t in re.split(r"(?<=[:_/\-\s])|(?=\s)|(?<=[a-z)])(?=[A-Z])", str(text)) if t]
    lines, now = [], ""
    for part in parts:
        if not now or width((now + part).rstrip()) <= width_mm:
            now += part
        else:
            lines.append(now.strip())
            now = part.lstrip()
        while width(now) > width_mm and len(now) > 1:
            n = len(now) - 1
            while n > 1 and width(now[:n]) > width_mm:
                n -= 1
            lines.append(now[:n])
            now = now[n:]
    lines = [t for t in lines + [now.strip()] if t] or [""]
    return lines if len(lines) <= most else lines[:most - 1] + [lines[most - 1][:-1] + "…"]


def panels_figure(panels, line_colors, xlabel, ylabel, titles=None, width=26.0, height=24.0, ncol=4, share_y=False,
                  zero_line=False, breaks=(), median_label=None, title=None):
    """One small panel per label with one line per region or Sample; with median_label the lines take the colour of
    the label and the median is a thick pale line. line_colors: {line: hex}; a line that is not in it takes the colour
    of the label. Returns (figure, axes). Sizes in mm."""
    import textwrap

    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle

    from cartoagent_lite import figstyle as fs
    pt = plt.rcParams["font.size"]
    em, line_mm = pt * 0.3528, pt * 0.3528 * 1.25
    ncol = max(1, min(int(ncol), len(panels)))
    nrow = -(-len(panels) // ncol)
    gap_x = 5.0 if share_y else 9.0
    texts = [wrap_title(t, width + gap_x - 1.4 * em - 2.0, pt) for t in
             (titles or [f"{p['K']}:{p['name']}" for p in panels])]
    head = max(len(t) for t in texts) * line_mm + 1.5
    gap_y = head + 5.0
    tall = nrow * height + (nrow - 1) * gap_y
    ytext = textwrap.wrap(ylabel, max(18, int((tall + 8) / (0.52 * em))))
    left, bottom = 7.0 + len(ytext) * line_mm, 9.0
    W = left + ncol * width + (ncol - 1) * gap_x + 50
    H = bottom + tall + head + 1
    fig = plt.figure(figsize=fs.mm(W, H))
    vals = [np.concatenate([y for _, _, y in p["series"]]) for p in panels]

    def limits(v):
        v = v[np.isfinite(v)]
        if not len(v):
            return (0.0, 1.0)
        lo, hi = float(v.min()), float(v.max())
        if not zero_line:
            return 0.0, hi * 1.08 if hi > 0 else 1.0
        lo, hi = min(lo, 0.0), max(hi, 0.0)
        pad = 0.08 * (hi - lo or 1.0)
        return lo - pad, hi + pad
    common = limits(np.concatenate(vals)) if share_y else None
    axes = []
    for i, (p, text, v) in enumerate(zip(panels, texts, vals)):
        col, row = i % ncol, i // ncol
        x0, y0 = left + col * (width + gap_x), bottom + (nrow - 1 - row) * (height + gap_y)
        ax = fs.add_axes_mm(fig, x0, y0, width, height)
        axes.append(ax)
        xs = p["series"][0][1]
        half = float(np.median(np.diff(xs))) / 2 if len(xs) > 1 else 0.5
        ax.set_xlim(xs[0] - half, xs[-1] + half)
        if xs[0] - half < 0 < xs[-1] + half:
            ax.axvspan(xs[0] - half, 0, color="#f7f7f7", lw=0, zorder=-2)
            ax.axvline(0, color=fs.MUTED, lw=0.5, ls=(0, (3, 2)), zorder=0)
        for b in breaks:
            ax.axvline(b, color=fs.MUTED, lw=0.4, ls=(0, (1, 2)), zorder=0)
        if zero_line:
            ax.axhline(0, color=fs.MUTED, lw=0.4, zorder=0)
        if p["median"] is not None:
            ax.plot(*p["median"], color=p["color"], lw=2.6, alpha=0.35, solid_capstyle="round", zorder=1)
        for ln, x, y in p["series"]:
            c = p["color"] if median_label or ln not in line_colors else line_colors[ln]
            ax.plot(x, y, color=c, lw=0.6 if median_label else 0.9, zorder=2)
            gap = np.r_[True, ~np.isfinite(y), True]
            alone = np.isfinite(y) & gap[:-2] & gap[2:]
            if alone.any():                             # a bin between two gaps: a line alone would not show it
                ax.plot(x[alone], y[alone], ls="", marker="o", ms=1.4, color=c, zorder=2)
        ax.set_ylim(*(common or limits(v)))
        if share_y and col:
            ax.tick_params(labelleft=False)
        ytop = y0 + height + 1.2
        side = 0.75 * em
        fig.add_artist(Rectangle((x0 / W, (ytop + (len(text) - 1) * line_mm) / H), side / W, side / H,
                                 facecolor=p["color"], edgecolor=fs.swatch_edge(p["color"]), lw=0.3,
                                 transform=fig.transFigure))
        for j, tx in enumerate(text):
            fig.text((x0 + 1.4 * em) / W, (ytop + (len(text) - 1 - j) * line_mm) / H, tx, ha="left", va="baseline",
                     fontweight="bold", fontsize=pt)
    if title:
        fig.text(left / W, (H + 1.5) / H, title, ha="left", va="baseline", fontweight="bold", fontsize=pt + 0.5)
    fig.text((left + (ncol * width + (ncol - 1) * gap_x) / 2) / W, 2.0 / H, xlabel, ha="center", va="baseline")
    fig.text((0.5 + len(ytext) * line_mm / 2) / W, (bottom + tall / 2) / H, "\n".join(ytext), ha="center", va="center",
             rotation=90, linespacing=1.1)
    names = list(dict.fromkeys(ln for p in panels for ln, _, _ in p["series"]))
    if median_label:
        handles = [Line2D([], [], color=fs.MUTED, lw=0.6, label="one line per region" if "region" in median_label
                          else "one line per Sample"),
                   Line2D([], [], color=fs.MUTED, lw=2.6, alpha=0.35, label=median_label)]
    else:
        handles = [Line2D([], [], color=line_colors[ln], lw=0.9, label=ln) for ln in names] if len(names) > 1 else []
    if handles:
        fig.legend(handles=handles, loc="upper left", alignment="left",
                   bbox_to_anchor=((left + ncol * width + (ncol - 1) * gap_x + 3) / W, (bottom + tall) / H),
                   bbox_transform=fig.transFigure)
    return fig, axes


def draw_map(m, sets, breaks, path, title=None, dpi=200):
    """The check map of one region (Field.map): grey = units, pale grey = tissue (structures made by labels or genes),
    orange = structure, thin blue lines = the finite ends of the zones, black = the region; y up. Returns the path."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    from cartoagent_lite import figstyle as fs
    ins, c = np.asarray(m["inside"], bool), m["cell"]
    ny, nx = ins.shape
    seen = np.zeros(ny * nx, bool)
    for x, y in sets:
        i, j = _index(x, m["x0"], c), _index(y, m["y0"], c)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        seen[j[ok] * nx + i[ok]] = True
    seen = seen.reshape(ny, nx)
    rgb = np.ones((ny, nx, 3))
    if m.get("tissue") is not None:
        rgb[np.asarray(m["tissue"], bool)] = (0.93, 0.93, 0.93)
    rgb[seen] = (0.78, 0.78, 0.78)
    rgb[ins] = (0.98, 0.76, 0.50)
    rgb[ins & seen] = (0.95, 0.60, 0.22)
    d = m.get("d")
    drawn = [float(b) for b in breaks if np.isfinite(b)] if d is not None else []
    for b in drawn:
        low = d < b
        line = np.zeros((ny, nx), bool)
        line[:-1] |= low[:-1] != low[1:]
        line[:, :-1] |= low[:, :-1] != low[:, 1:]
        if m.get("tissue") is not None:                # beside the tissue a distance means nothing
            line &= np.asarray(m["tissue"], bool)
        rgb[line] = (0.12, 0.35, 0.75)
    ext = (m["x0"], m["x0"] + nx * c, m["y0"], m["y0"] + ny * c)
    fs.style(fs.FONT_SIZE)
    w = nx / max(ny, 1)
    fig, ax = plt.subplots(figsize=(min(8.0, max(2.5, 6 * w)), min(6.0, max(2.0, 8 / w))))
    ax.imshow(rgb, origin="lower", extent=ext, interpolation="nearest" if max(nx, ny) < 600 else "antialiased")
    for rings in m.get("region") or []:
        for r in rings:
            ax.plot(r[:, 0], r[:, 1], color="black", lw=0.5)
    keys = [((0.95, 0.60, 0.22), "structure"), ((0.78, 0.78, 0.78), "units counted")]
    if m.get("tissue") is not None:
        keys.append(((0.93, 0.93, 0.93), "tissue"))
    handles = [Line2D([], [], marker="s", ls="", color=k, label=t) for k, t in keys]
    if drawn:
        handles.append(Line2D([], [], color=(0.12, 0.35, 0.75), lw=0.8,
                              label=", ".join(f"{b:g}" for b in drawn) + " µm"))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    if title:
        ax.set_title(title, loc="left")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def map_breaks(edges, zones):
    """The distances drawn on the check map: the finite ends of the zones, else 0 alone."""
    v = sorted({float(t) for z in zones for t in z[1:] if np.isfinite(t)})
    return v or [0.0]


HEAVY = 20         # the labels a printed list of ratios looks at: a label with next to no mass has any ratio


def ratio_lines(compare, top=3, heavy=HEAVY):
    """Printable lines: per region, layer and comparison the highest and lowest ratios among the `heavy` labels with the
    most mass in the two zones, absolute then relative, and how many labels have no ratio because a zone holds less
    than one transcript (cell) of them."""
    out = []
    if not len(compare):
        return out
    keys = ["sample", "region", "layer", "zone_a", "zone_b"]
    for (s, r, lay, a, b), g in compare.groupby(keys, sort=False, dropna=False):
        for col, words in (("log2_ratio", "share_of"), ("log2_ratio_rel", "share_of_rel")):
            if col not in g or not g[col].notna().any():
                continue
            v = g[g[col].notna()]
            some = f" ({heavy} heaviest labels)" if len(v) > heavy else ""
            v = v.loc[(v["mass_a"] + v["mass_b"]).nlargest(heavy).index].sort_values(col, ascending=False, kind="stable")
            pick = v if len(v) <= 2 * top else pd.concat([v.head(top), v.tail(top)])
            out.append(f"{r} {lay} {a}/{b}, log2 of the share of {g[words].iloc[0]}{some}: "
                       + ", ".join(f"{int(q.K)}:{q.name_} {getattr(q, col):+.2f}"
                                   for q in pick.rename(columns={"name": "name_"}).itertuples()))
        n = int(no_ratio(g).sum())
        if n:
            out.append(f"{r} {lay} {a}/{b}: no ratio for {n} of {len(g)} labels (less than one "
                       f"{'cell' if g['units'].iloc[0] == 'cells' else 'transcript'} in at least one of the two zones)")
    return out


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        prog="edge_profile.py",
        description="How the shares of labels (programs, cell clusters) change with the distance from the edge of a "
                    "structure: outlines of a file (nuclei, cells, a drawn region), or the places where chosen labels "
                    "or genes are dense. Writes the tables, a check map, one small panel per label with a caption file, "
                    "and a settings file. Sums only, no test.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a CartoStore "
                        "id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--models", required=True, metavar="LAYER,LAYER",
                   help="the layers to profile: factor models, and CELLMODEL-cell for the clusters of segmented cells")
    st = p.add_mutually_exclusive_group(required=True)
    st.add_argument("--structure-file", metavar="FILE",
                    help="GeoJSON polygons taken as the structures (holes count as outside, overlapping ones are "
                         "joined). Include the outlines just outside your regions: the nearest one may lie there. A "
                         "<name>.edge.structure.geojson of an earlier run, as it is or corrected by hand, is used for "
                         "the regions it was made for; with the same --grid it gives the same distances")
    st.add_argument("--structure-labels", "--structure-factors", dest="structure_labels", metavar="LAYER:K,K",
                    help="labels that make the structures: where their smoothed share is at least "
                         "--structure-min-fraction")
    st.add_argument("--structure-genes", metavar="G,G",
                    help="genes that make the structures, by their smoothed share of all molecules")
    where = p.add_mutually_exclusive_group(required=True)
    where.add_argument("--box", metavar="XMIN,YMIN,XMAX,YMAX", help="one region: a box in µm")
    where.add_argument("--rois", nargs="+", default=[], metavar="FILE", help="ROI files; every ROI is one region")
    p.add_argument("--bins", required=True, metavar="LO:HI:STEP|E0,E1,..",
                   help="distance bins in µm, below 0 inside: a range with a step (--bins=-3:16:1) or the edges "
                        "(--bins=-inf,-50,0,50,inf). Molecules outside the bins are not used")
    p.add_argument("--zones", metavar="NAME=A:B,NAME=A:B",
                   help="named distance ranges in µm, A included, B not; inf allowed; zones may overlap")
    p.add_argument("--compare", action="append", default=[], metavar="A/B",
                   help="log2 ratio of the share in zone A to the share in zone B, for every label with at least one "
                        "transcript in both (repeatable)")
    p.add_argument("--exclude-labels", action="append", default=[], metavar="LAYER:K,K",
                   help="also give relative shares: of the labels left after these are left out. The word `structure` "
                        "means the labels of --structure-labels. One list per layer")
    p.add_argument("--within", action="append", default=[], metavar="LAYER:K,K",
                   help="also give relative shares: of these labels only. One list per layer")
    p.add_argument("--mask", action="append", default=[], metavar="LAYER:K,K",
                   help="count only molecules whose most probable label of LAYER is one of K (repeatable)")
    p.add_argument("--hard", action="store_true", help="count each molecule for its most probable label only")
    p.add_argument("--min-count", type=float, default=None, metavar="N",
                   help="leave a ratio empty when the two zones together hold fewer transcripts of the label (default: "
                        "only the rule of --compare)")
    p.add_argument("--blocks", type=float, default=None, metavar="UM",
                   help="also give each ratio a 95 %% interval, by drawing squares of UM µm of the region again. It "
                        "describes this section, not other sections or patients (default: no interval)")
    p.add_argument("--draws", type=int, default=None, help="draws of --blocks (default 2000)")
    p.add_argument("--seed", type=int, default=None, help="random seed of --blocks (default 0)")
    p.add_argument("--grid", type=float, default=None, metavar="UM",
                   help="the squares on which distances are measured (default: a quarter of the narrowest bin or zone, "
                        "at most 5 µm; for --structure-file an eighth, and at most a twentieth of the side of a typical "
                        "outline). Run again with half of it to see whether a ratio near the edge depends on it")
    r = p.add_argument_group("structures made by labels or genes (no default: look at the map)")
    r.add_argument("--structure-sigma", type=float, metavar="UM", help="width of the Gaussian smoothing")
    r.add_argument("--structure-min-fraction", type=float, metavar="F", help="least smoothed share of the signal")
    r.add_argument("--tissue-min-density", type=float, metavar="PER_UM2",
                   help="least smoothed density of all counted molecules: thinner tissue has no edge, so the rim of the "
                        "tissue is not an edge")
    r.add_argument("--structure-min-area", type=float, metavar="UM2", help="smaller pieces, and smaller holes, are "
                                                                             "dropped")
    f = p.add_argument_group("figure")
    f.add_argument("--keep", action="append", default=[], metavar="[LAYER:]K,K",
                   help="labels to draw (default: the --top heaviest of each layer)")
    f.add_argument("--top", type=int, default=DEFAULT_TOP, help=f"labels per layer (default {DEFAULT_TOP})")
    f.add_argument("--median", action="store_true",
                   help="also draw the median of the regions as a thick pale line, at the distances where every region "
                        "has enough molecules")
    f.add_argument("--value", choices=tuple(VALUES), default="frac",
                   help="y value: frac = absolute share (default), frac-rel = relative share, log2 and log2-rel = the "
                        "same against all distances together, of-label = where the label's own transcripts lie, mass, "
                        "per1k, per-mm2")
    f.add_argument("--plot-min-count", type=float, default=DEFAULT_MIN_COUNT,
                   help=f"leave a gap at bins with fewer molecules (default {DEFAULT_MIN_COUNT:g})")
    f.add_argument("--no-plot", action="store_true", help="no figure (the check map is still drawn)")
    f.add_argument("--font-size", type=float, default=6.5, help="font size in pt (default 6.5)")
    f.add_argument("--dpi", type=int, default=300, help="PNG resolution (default 300)")
    p.add_argument("--allow-partial-labels", action="store_true",
                   help="go on when most molecules came back without a label (say so in the report)")
    p.add_argument("--out-dir", default="results/edge", metavar="DIR", help="the results folder (default results/edge)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--name", default="labels", help="first part of the file names (default labels)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    p._negative_number_matcher = NEGATIVE
    return p


NEGATIVE = re.compile(r"^-(?:\d|\.\d|inf).*$")       # values such as -3:16:1 and -inf,0,inf are not options
RULE = (("structure_sigma", "sigma_um", "--structure-sigma"),
        ("structure_min_fraction", "min_fraction", "--structure-min-fraction"),
        ("tissue_min_density", "min_density", "--tissue-min-density"),
        ("structure_min_area", "min_area_um2", "--structure-min-area"))


def check_rule(rule):
    if not rule["sigma_um"] > 0 or not 0 < rule["min_fraction"] <= 1 or rule["min_density"] < 0 or \
            rule["min_area_um2"] < 0:
        raise EdgeProfileError("--structure-sigma must be above 0, --structure-min-fraction above 0 and at most 1, "
                               "--tissue-min-density and --structure-min-area 0 or more")
    return rule


def _run(args):
    from cartoagent_lite import axis_profile as AP
    from cartoagent_lite import boundary_spread as BS
    from cartoagent_lite import composition as C
    from cartoagent_lite import molecules as M
    from cartoagent_lite import regions as R
    from cartoagent_lite.tables import write_tsv
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not models or len(set(models)) != len(models):
        raise EdgeProfileError("Give each layer once in --models, separated by commas.")
    edges = parse_bins(args.bins)
    zones = parse_zones(args.zones)
    check_zones(zones, edges)
    pairs = parse_compare(args.compare, zones)
    if args.blocks is None and (args.draws is not None or args.seed is not None):
        raise EdgeProfileError("--draws and --seed belong to --blocks")
    if (args.blocks is not None and args.blocks <= 0) or (args.grid is not None and args.grid <= 0) or args.top < 1 \
            or (args.draws is not None and args.draws < 1):
        raise EdgeProfileError("--blocks and --grid must be above 0, --draws and --top at least 1")
    draws, seed = args.draws or 2000, args.seed or 0
    made_by = parse_labels(args.structure_labels, "--structure-labels") if args.structure_labels else None
    genes = [g.strip() for g in str(args.structure_genes or "").split(",") if g.strip()]
    relative = parse_relative(args.exclude_labels, args.within, models, made_by)
    masks = AP.parse_masks(args.mask)
    keep = AP.parse_keep(args.keep)
    if VALUES[args.value].endswith("_rel") and not relative and not args.no_plot:
        raise EdgeProfileError(f"--value {args.value} needs --exclude-labels or --within")
    given = [flag for attr, _, flag in RULE if getattr(args, attr) is not None]
    polys = items = rule = None
    if args.structure_file:
        if given:
            raise EdgeProfileError(f"{given[0]} belongs to structures made by labels or genes, not to "
                                   "--structure-file")
        items = read_outlines(args.structure_file)
        polys = [p for i in items for p in i.polys]
        if not polys:
            raise EdgeProfileError(f"{args.structure_file} holds no polygon; a line must be closed into a region first")
    else:
        lack = [flag for attr, _, flag in RULE if getattr(args, attr) is None]
        if lack:
            raise EdgeProfileError(f"structures made by labels or genes need {', '.join(lack)}; there is no default: "
                                   "choose per tissue and look at the map")
        rule = check_rule({key: float(getattr(args, attr)) for attr, key, _ in RULE})
    if args.box:
        try:
            _, box = C.parse_box(args.box)
        except C.CompositionError:
            raise EdgeProfileError(f"--box must be xmin,ymin,xmax,ymax in µm with min < max, got '{args.box}'") from None
        regions = C.plan([], [("box", box)])
    else:
        regions = C.plan(args.rois)
    reach = reach_of(edges, zones)
    cell = args.grid or grid_step(edges, zones, outlines=polys)
    catalog, dataset = C._open(args.dataset, args.catalog_dir)
    load = list(dict.fromkeys(models + ([made_by[0]] if made_by else []) + [m for m, _ in masks]))
    layers, draft = [], []
    for m in load:
        cm = C.cell_model(catalog, m)
        if not cm:
            C.decode_id(catalog, m)
        if m in models:
            layers.append(C.layer_of(catalog, m))
            if R.names_colours(catalog, cm or m)[1] == "alias_ai":
                draft.append(m)
    for ly in layers:
        if ly.id in relative and ly.n_labels:
            check_relative(ly.id, relative[ly.id], ly.n_labels)
    binary = M.reader(args.work, args.punkst)
    sid = catalog.address.catalog_id
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = str(out / args.name)
    tags = dict(zip([n for n, _ in regions], BS.file_tags([n for n, _ in regions])))
    parts, rows, paths, skipped, done, found, holes = [], [], [], [], [], [], []
    on_tissue = polys is None
    words = (f"the outlines of {Path(args.structure_file).name}" if polys else
             f"the structures of {made_by[0]} {label_words(made_by[1])}" if made_by else
             f"the structures of the genes {', '.join(genes)}")
    for ri, (name, feats) in enumerate(regions):
        shape = [p for _, f in feats for p in BS.polygons_of(f["geometry"])]
        x0, y0, x1, y1 = BS.bounds_of(shape)
        read = [(name, feats)]
        if polys is None:
            g = reach + 4 * rule["sigma_um"]
            read = [(f"{name}.around", [C.box_feature(f"{name}.around", (x0 - g, y0 - g, x1 + g, y1 + g))])]
        try:
            df = C.molecule_table(binary, catalog, load, read, args.work, allow=args.allow_partial_labels, note=_note,
                                  say=lambda m: print(m, flush=True))
            x, y = df["x"].to_numpy(float), df["y"].to_numpy(float)
            sel = BS.inside(shape, x, y)
            n_read = int(sel.sum())
            in_hole = int(BS.inside([p[:1] for p in shape], x, y).sum()) - n_read
            for lid, ks in masks:
                sel &= np.isin(df[f"{lid}_K1"].to_numpy(), list(ks))
            pts = points_from_molecules(df[sel], models, args.hard)
            if items is not None:
                st, said = outlines_for(items, [sid], name)
                if said:
                    _note("%s", said)
            else:
                cnt = df["count"].to_numpy(float)
                if made_by:
                    sl = C.slots(df, made_by[0], args.hard)
                    st = Structure(x=x, y=y, all_w=sum(w for _, w in sl), rule=rule,
                                   sig_w=sum(np.where(np.isin(k, made_by[1]), w, 0.0) for k, w in sl))
                else:
                    low = df["gene"].astype(str).str.lower()
                    hit = low.isin([g.lower() for g in genes]).to_numpy()
                    if not hit.any():
                        raise NoEdge(f"region {name}: no molecule of {', '.join(genes)} here (are they on the panel?)")
                    st = Structure(x=x, y=y, all_w=cnt, sig_w=np.where(hit, cnt, 0.0), rule=rule)
            fld = measure(st, shape, (x0, y0, x1, y1), [(pts.x, pts.y)], cell, reach, breaks_of(edges, zones),
                          name=name)
            t = edge_tables(pts, fld.d[0], layers, edges, zones, pairs, relative, fld.area, fld.on[0], args.min_count,
                            args.blocks, draws, [seed, ri], "top" if args.hard else "posterior", "molecules",
                            {"sample": sid, "dataset": sid, "region": name}, note=_note)
            if not t["n_used"]:
                raise NoEdge(f"region {name}: no unit lies within the bins")
        except (NoEdge, C.CompositionError) as e:
            if len(regions) == 1:
                raise
            _note("%s: left out", e)
            skipped.append(str(e))
            continue
        if polys is not None and not fld.info["structures"]:
            _note("region %s: no outline of the structure file meets it; its distances are to outlines around it", name)
        parts.append(t)
        done.append(name)
        if any(len(p) > 1 for p in shape):
            holes.append((name, in_hole))
        if fld.outline:
            found.append({**fld.outline, "sample": sid, "region": name, "catalog": sid})
        elif fld.on[0] is not None:
            on_tissue = "file"
        used = member(fld.d[0], edges[0], edges[-1])
        rows.append({"sample": sid, "dataset": sid, "region": name, "layers": ",".join(models), "units": "molecules",
                     "structure": words, **fld.info, "grid_um": cell, "units_read": n_read, "units_kept": len(pts),
                     "units_used": t["n_used"], "units_inside": int((used & (fld.d[0] < 0)).sum())})
        mp = f"{stem}.edge.map" + (f".{tags[name]}" if len(regions) > 1 else "") + ".png"
        paths.append(draw_map(fld.map, [(pts.x, pts.y)], map_breaks(edges, zones), mp, title=name))
        print(f"{name}: {fld.info['structures']} structure(s), "
              + used_words(t["n_used"], len(pts), n_read, "molecules", masks)
              + hole_words(any(len(p) > 1 for p in shape), in_hole, "molecules"), flush=True)
    if not parts:
        raise EdgeProfileError("no region is left: " + "; ".join(skipped))
    tabs = join_tables(parts, relative)
    names = [("bins", "edge"), ("labels", "edge.labels")] + ([("zones", "edge.zones")] if zones else []) \
        + ([("compare", "edge.compare")] if pairs else [])
    tpaths = [str(write_tsv(tabs[k], f"{stem}.{v}.tsv")) for k, v in names]
    tpaths.append(str(write_tsv(pd.DataFrame(rows)[REGION_COLS], f"{stem}.edge.regions.tsv")))
    edge_file = write_structures(f"{stem}.edge.structure.geojson", found, cell)
    if edge_file:
        tpaths.append(edge_file)
    own = made_by is not None and made_by[0] in models and made_by[0] not in relative
    if own:
        _note(structure_note(*made_by))
    notes = notes_text({
        "structure": words, "units": "molecules", "hard": args.hard, "structure_labels": made_by, "own": own,
        "relative": {lid: share_text("molecules", r) for lid, r in relative.items()}, "rule": rule, "grid_um": cell,
        "on_tissue": on_tissue, "whole_box": False, "min_count": args.min_count, "blocks_um": args.blocks,
        "holes": holes, "ratios": bool(pairs),
        "masks": [f"{m}: {', '.join(map(str, sorted(k)))}" for m, k in masks], "draws": draws,
        "regions": [(sid, n) for n in done], "draft": draft})
    figure = "none"
    if not args.no_plot:
        fpaths, figure, extra = draw_panels(tabs["bins"], f"{stem}.edge", args.value, args.plot_min_count, keep,
                                            args.top, args.median, args.font_size, args.dpi, _note)
        cap = Path(f"{stem}.edge.caption.md")
        cap.write_text(f"**Labels by the distance from an edge.** {extra} {notes} Dataset: {dataset}.\n",
                       encoding="utf-8")
        paths += fpaths + [str(cap)]
    sett = Path(f"{stem}.edge.settings.txt")
    lines = [f"dataset: {dataset}", "layers: " + ", ".join(models), f"structure: {words}",
             "structure rule: " + (", ".join(f"{k} {v:g}" for k, v in rule.items()) if rule else "outlines as given"),
             "regions: " + ", ".join(done) + (f"; left out: {'; '.join(skipped)}" if skipped else ""),
             "bins (µm): " + ", ".join(f"{e:g}" for e in edges),
             "zones (µm): " + (", ".join(f"{z} {a:g} to {b:g}" for z, a, b in zones) or "none"),
             "comparisons: " + (", ".join(f"{a}/{b}" for a, b in pairs) or "none"),
             "relative shares: " + ("; ".join(f"{lid}: {r.mode} {','.join(map(str, r.ks))}" for lid, r in
                                              relative.items()) or "none"),
             "mask: " + ("; ".join(args.mask) or "none"),
             "weights: " + ("count of the most probable label" if args.hard else "count x probability"),
             f"grid: {cell:g} µm", "least transcripts for a ratio: 1 in each zone"
             + ("" if args.min_count is None else f", {args.min_count:g} in the two together"),
             f"interval: {f'squares of {args.blocks:g} µm, {draws} draws, seed {seed}' if args.blocks else 'none'}",
             f"punkst: {binary}" if binary else "punkst: not run", f"figure: {figure}", "", notes]
    sett.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for line in ratio_lines(tabs["compare"]):
        print("  " + line)
    print("look at the map first: wrong structures give wrong distances")
    if edge_file:
        print(edge_file_words(edge_file, cell))
    for p_ in tpaths + paths + [str(sett)]:
        print(p_)
    return 0


def draw_panels(bins, prefix, value="frac", min_count=DEFAULT_MIN_COUNT, keep=None, top=DEFAULT_TOP, median=False,
                font_size=6.5, dpi=300, note=_quiet):
    """The plain figure of the script: <prefix>.{png,pdf} and <prefix>.lines.tsv. Returns (paths, one line for the
    settings file, sentences for the caption)."""
    import matplotlib
    matplotlib.use("Agg")
    from cartoagent_lite import figstyle as fs
    from cartoagent_lite.tables import write_tsv
    fs.style(font_size)
    df, lines = edge_lines([(bins, prefix)])
    col = VALUES[value]
    med = median and len(lines) > 1
    layers = [lay for lay in dict.fromkeys(df["layer"]) if df.loc[df["layer"] == lay, col].notna().any()]
    panels, info = panel_lines(df, col, min_count, keep, top, median=med, layers=layers, note=note)
    if not panels:
        raise EdgeProfileError("nothing to draw (none of the labels asked for is in the table)")
    rel = " / ".join(dict.fromkeys(df.loc[df["layer"].isin(layers), "share_of_rel"].astype(str))) \
        if "share_of_rel" in df else None
    ylab = value_label(col, df["units"].iloc[0], df["share_of"].iloc[0], rel)
    colors = {ln: LINE_COLORS[i % len(LINE_COLORS)] for i, ln in enumerate(lines)} if len(lines) > 1 else {}
    titles = [fs.label_text(p["K"], p["name"]) + (f" ({p['layer']})" if len(layers) > 1 else "") for p in panels]
    fig, _ = panels_figure(panels, colors, XLABEL, ylab, titles, zero_line=col in LOG_VALUES,
                           median_label=median_words(df) if med else None)
    paths = fs.save_figure(fig, prefix, dpi=dpi) + [str(write_tsv(lines_table(panels), f"{prefix}.lines.tsv"))]
    blank = sum(info["blank"].values())
    text = (f"One panel per label, one line per region; y: {ylab}. "
            + (f"The thick pale line is the {median_words(df)}. " if med else "")
            + f"Bins with fewer than {min_count:g} transcripts are gaps ({blank} left out)."
            + (f" {info['open_bins']} open-ended bin(s) are in the table and not drawn." if info["open_bins"] else ""))
    shown = "; ".join(f"{k}: {','.join(map(str, v))}" for k, v in info["shown"].items())
    return paths, f"value {value}; gaps below {min_count:g} transcripts; median {'yes' if med else 'no'}; {shown}", text


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: edge_profile.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    from cartoagent_lite import axis_profile as AP
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import boundary_spread as BS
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
    except (EdgeProfileError, AP.AxisProfileError, BS.BoundarySpreadError, C.CompositionError, dp.DotplotError,
            bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, TilesError: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError", "MoleculesError", "SumsError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Labels by distance from an edge"))
