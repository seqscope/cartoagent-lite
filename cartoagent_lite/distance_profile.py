#!/usr/bin/env python3
# Provenance: xform, Frame, Fields, structure_fields, Units, make_units, keep_units, subset_units, band_labels,
#   parse_bands, band_index, band_profile and the draws of the shuffled null (shuffled_masks) are moved 2026-12-02
#   from cartoagent cartoagent/profile_distance.py (MIT) at 4659b1c, which adapted an earlier private
#   project, scripts/islet_distance.py. Transform: adapt (no scipy: the image steps are the numpy functions of ImageOps and
#   can be handed in; counts are a dense array or whatever `matrix` builds; errors are DistanceProfileError).
#   cartoagent now takes this code from here through cartoagent/lite.py and hands in scipy's image steps and sparse
#   matrices. New here: ImageOps, structures from polygons, trend_table, the figures, captions, the settings file
#   and the script. See PROVENANCE.tsv.
"""distance_profile — how the expression of genes changes with the distance to a structure.

    python3 cartoagent_lite/distance_profile.py --dataset ADDRESS --genes G,G
        (--structure-genes G,G | --model MODEL --structure-factors K,K | --structure-file FILE)
        [--model MODEL --host-factors K,K] (--box xmin,ymin,xmax,ymax | --rois FILE) [--bands 0,20,..]
        [--null N] [--out-dir DIR] [--work DIR]

The question: does a gene of the surrounding tissue (the host, for example acinar tissue) change with the distance
to many small structures (islets, glomeruli, follicles)? This is about gene expression by distance. Which factors
lie near which factor, and how far apart two factors are, is another question, answered by punkst's own command
(shell_surface.py); nothing of that is computed here.

Steps (one region of one Sample; the molecules are read with punkst):
  1 grid        every molecule onto a square grid of GRID_UM (5 µm): all molecules, and the structure signal (the
                molecules of --structure-genes, or those whose most probable factor is one of --structure-factors).
  2 structures  smoothed signal density >= min_density per µm2 AND signal share of the local molecules >=
                min_fraction; closed once, holes filled; a piece with area >= min_area and >= min_count signal
                molecules is a structure, a smaller one is `small`. Or, with --structure-file, the polygons of a
                GeoJSON file as they are. The tissue is where the smoothed density of all molecules is above a share
                of its median. Distance of every grid cell to the nearest structure, in µm.
  3 units       square bins of --bin µm. A bin counts the host molecules per gene (those whose most probable factor
                is one of --host-factors; every molecule without them). A bin is kept when it holds >=
                --min-unit-count host molecules, its host share is >= --host-min-fraction, its centre is in the
                tissue and outside every structure, and none of its molecules lies in a structure.
  4 profile     per gene and distance band: the count, the host molecules (exposure), the bins, the count per 10,000
                host molecules and per bin.
  5 trend       per gene, stat_tests.poisson_trend_score of the bin counts against log2((d + 20) / 20): `frac`
                (exposure = host molecules: the share) and `dens` (exposure 1: the count per bin). beta < 0: lower
                farther from the structures. --null N moves the structures N times (a quarter turn and a shift),
                measures the distances again and repeats the tests: <name>_null_sd above 1 says neighbouring bins
                are not independent and the z is too large; <name>_p_perm is the p against the moved structures.

Why the distance is computed here and not taken from punkst: `tile-op --shell-surface` writes sums per pair of
factors (shell.tsv, surface.tsv) and no distance per pixel or molecule, so it cannot say where a gene's molecules
lie. punkst's factor masks (`tile-op --hard-factor-mask`, one outline per factor) can be given as the structures
(--structure-file, with --structure-file-factors); a structure defined by genes has no punkst mask.

Results (in --out-dir; <name> is --name, default `distance`): <name>.distance.bands.tsv (gene band d_start d_end
count exposure units per10k per_unit), <name>.distance.stats.tsv (one row per gene), <name>.distance.structures.tsv,
<name>.distance.units.tsv, the map of the structures <name>.distance.map.png (look at it first: wrong structures
make every number wrong), the profile figure <name>.distance.png and .pdf, a caption file beside each figure (no
caption text inside), and <name>.distance.settings.txt with every value used. Exit 0 done; 2 wrong usage or a stop
(one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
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

GRID_UM = 5.0
XFORM_OFFSET_UM = 20.0
FAR = 1e6                     # µm: the distance to a mask that does not exist
# The values below were tuned on one study (pancreas islets on CosMx and Xenium). They are options of the script with
# these defaults, and every value used is written to the settings file. Look at the map before trusting them.
DEFAULTS = {"structure_sigma_um": 8.0, "structure_min_fraction": 0.2, "structure_min_density": 0.02,
            "structure_min_area_um2": 500.0, "structure_min_count": 20.0, "unit_min_count": 30.0,
            "host_min_fraction": 0.75, "bin_um": 20.0, "min_units": 50,
            "bands_um": (0, 20, 40, 60, 80, 100, 150, 200, 300, 500)}
TISSUE_SIGMA_UM, TISSUE_REL = 20.0, 0.15
NULL_TRIES, NULL_MIN_IN_TISSUE, NULL_MIN_UNITS = 20, 0.5, 100
MAX_GENES = 12                # genes drawn in one figure
BAND_COLS = ["gene", "band", "d_start", "d_end", "count", "exposure", "units", "per10k", "per_unit"]
UNIT_COLS = ["unit", "x", "y", "n_all", "n_host", "host_frac", "n_cells"]
OTHER_GENES = "(other genes)"


class DistanceProfileError(ValueError):
    """An input or option is unusable; str(e) is one sentence."""


def xform(d, offset=XFORM_OFFSET_UM):
    """Distance covariate: log2((d + offset) / offset); beta = log change per doubling of (d + offset)."""
    return np.log2((np.asarray(d, float) + offset) / offset)


# ================================================================ image steps with numpy alone

class ImageOps:
    """The image steps of structure_fields with numpy alone, as scipy.ndimage does them with its defaults (pieces
    and holes joined along edges, not corners; outside the grid counts as empty). cartoagent hands in an object with
    the same methods made of scipy's functions. Arrays are 2-D; masks are boolean."""

    @staticmethod
    def gaussian(a, sigma, truncate=4.0):
        """scipy.ndimage.gaussian_filter(a, sigma) (mode 'reflect', truncate 4)."""
        a = np.asarray(a, float)
        r = int(truncate * float(sigma) + 0.5)
        if r < 1:
            return a.copy()
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / float(sigma)) ** 2)
        k /= k.sum()
        for axis in (0, 1):
            n = a.shape[axis]
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r, r)
            p = np.pad(a, pad, mode="symmetric")
            out = np.zeros_like(a)
            for i, w in enumerate(k):
                out += w * (p[i:i + n] if axis == 0 else p[:, i:i + n])
            a = out
        return a

    @staticmethod
    def _dilate(m):
        out = m.copy()
        out[1:] |= m[:-1]
        out[:-1] |= m[1:]
        out[:, 1:] |= m[:, :-1]
        out[:, :-1] |= m[:, 1:]
        return out

    @staticmethod
    def _erode(m):
        p = np.pad(m, 1, mode="constant", constant_values=False)
        return p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]

    @classmethod
    def closing(cls, mask):
        """scipy.ndimage.binary_closing(mask, iterations=1)."""
        return cls._erode(cls._dilate(np.asarray(mask, bool)))

    @classmethod
    def opening(cls, mask, iterations=1):
        """scipy.ndimage.binary_opening(mask, iterations=iterations)."""
        m = np.asarray(mask, bool)
        for _ in range(int(iterations)):
            m = cls._erode(m)
        for _ in range(int(iterations)):
            m = cls._dilate(m)
        return m

    @staticmethod
    def label(mask):
        """scipy.ndimage.label(mask): (labels, n); pieces are numbered in the order of their first cell, row by
        row."""
        m = np.asarray(mask, bool)
        if not m.any():
            return np.zeros(m.shape, np.int32), 0
        before = np.zeros_like(m)
        before[:, 1:] = m[:, :-1]
        start = m & ~before
        run = np.where(m, np.cumsum(start.ravel()).reshape(m.shape), 0)     # runs along a row, numbered from 1
        n_runs = int(start.sum())
        both = m[1:] & m[:-1]
        code = np.unique(run[:-1][both].astype(np.int64) * (n_runs + 1) + run[1:][both])
        parent = list(range(n_runs + 1))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for a, b in zip((code // (n_runs + 1)).tolist(), (code % (n_runs + 1)).tolist()):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
        root = np.array([find(i) for i in range(n_runs + 1)])
        roots = np.unique(root[1:])                    # the smallest run of a piece: its first cell, row by row
        new = np.zeros(n_runs + 1, np.int32)
        new[1:] = np.searchsorted(roots, root[1:]) + 1
        return new[run], len(roots)

    @classmethod
    def fill_holes(cls, mask):
        """scipy.ndimage.binary_fill_holes(mask)."""
        m = np.asarray(mask, bool)
        lab, n = cls.label(~m)
        if n == 0:
            return m.copy()
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        outside = np.zeros(n + 1, bool)
        outside[edge] = True
        outside[0] = True
        return m | ~outside[lab]

    @staticmethod
    def nearest(target):
        """(distance in cells, i, j): for every cell, the distance to the nearest True cell of `target` and that
        cell's indices; exact. None when `target` has no True cell. Of several cells equally near, one is taken."""
        t = np.asarray(target, bool)
        if not t.any():
            return None
        nx, ny = t.shape
        big = nx + ny + 1
        ii = np.arange(nx)[:, None]
        prev = np.maximum.accumulate(np.where(t, ii, -big), axis=0)
        nxt = np.minimum.accumulate(np.where(t, ii, 2 * big)[::-1], axis=0)[::-1]
        dp, dn = ii - prev, nxt - ii
        g = np.minimum(dp, dn).astype(float)
        gi = np.where(dp <= dn, prev, nxt)
        g2 = g * g
        best = g2.copy()
        bi = gi.copy()
        bj = np.broadcast_to(np.arange(ny), t.shape).copy()
        k = 1
        while k < ny and k * k < best.max():
            for lo, hi, src in ((slice(None, -k), slice(k, None), k), (slice(k, None), slice(None, -k), -k)):
                c = g2[:, hi] + k * k
                upd = c < best[:, lo]
                if upd.any():
                    best[:, lo][upd] = c[upd]
                    bi[:, lo][upd] = gi[:, hi][upd]
                    cols = np.broadcast_to(np.arange(ny)[lo] + src, upd.shape)
                    bj[:, lo][upd] = cols[upd]
            k += 1
        return np.sqrt(best), bi, bj

    @classmethod
    def distance(cls, target):
        """Distance (cells) of every cell to the nearest True cell of `target`
        (scipy.ndimage.distance_transform_edt(~target)); None when there is none."""
        res = cls.nearest(target)
        return None if res is None else res[0]

    @classmethod
    def nearest_index(cls, target):
        """(i, j) of the nearest True cell of `target` for every cell."""
        res = cls.nearest(target)
        return res[1], res[2]


# ================================================================ 1-2 grid, structures, distance fields

@dataclass
class Frame:
    """A square grid in µm: cell [ix, iy] covers x0 + ix * grid .. and y0 + iy * grid .. (arrays are [x, y])."""
    x0: float
    y0: float
    nx: int
    ny: int
    grid: float = GRID_UM

    @classmethod
    def around(cls, x, y, grid=GRID_UM):
        """The grid around points, with two empty cells of margin on each side."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        if not len(x):
            raise DistanceProfileError("There are no molecules to lay on a grid.")
        x0, y0 = float(x.min()) - 2 * grid, float(y.min()) - 2 * grid
        return cls(x0, y0, int((x.max() - x0) // grid) + 3, int((y.max() - y0) // grid) + 3, float(grid))

    @property
    def shape(self):
        return (self.nx, self.ny)

    def index(self, x, y):
        ix = ((np.asarray(x, float) - self.x0) // self.grid).astype(np.int64)
        iy = ((np.asarray(y, float) - self.y0) // self.grid).astype(np.int64)
        return ix, iy

    def hist(self, x, y, w=None):
        """Counts (or summed weights) per grid cell."""
        ix, iy = self.index(x, y)
        ok = (ix >= 0) & (iy >= 0) & (ix < self.nx) & (iy < self.ny)
        H = np.zeros(self.shape)
        np.add.at(H, (ix[ok], iy[ok]), np.asarray(w, float)[ok] if w is not None else 1.0)
        return H

    def lookup(self, arr, x, y):
        """Values of a grid array at points (clipped to the grid)."""
        ix, iy = self.index(x, y)
        return arr[np.clip(ix, 0, self.nx - 1), np.clip(iy, 0, self.ny - 1)]

    def centres(self):
        """(x, y) of every cell centre, as two [x, y] arrays."""
        cx = self.x0 + (np.arange(self.nx) + 0.5) * self.grid
        cy = self.y0 + (np.arange(self.ny) + 0.5) * self.grid
        return np.broadcast_to(cx[:, None], self.shape), np.broadcast_to(cy[None, :], self.shape)

    def to_dict(self):
        return {"x0": self.x0, "y0": self.y0, "nx": self.nx, "ny": self.ny, "grid_um": self.grid}


@dataclass
class Fields:
    """The result of structure_fields: masks, labels and distance fields on the frame, plus tables."""
    frame: Frame
    structure_lab: np.ndarray
    small_lab: np.ndarray
    tissue: np.ndarray
    d_structure: np.ndarray
    d_small: np.ndarray
    d_edge: np.ndarray
    near_id: np.ndarray
    near_diam: np.ndarray
    signal_density: np.ndarray
    cov_masks: dict = field(default_factory=dict)
    cov_dist: dict = field(default_factory=dict)
    structures: pd.DataFrame = None
    qc: dict = field(default_factory=dict)

    def distances(self, x, y):
        """{d_structure, d_small, d_edge, d_<cov>.., near_id, near_diam} at points."""
        f = self.frame
        out = {"d_structure": f.lookup(self.d_structure, x, y), "d_small": f.lookup(self.d_small, x, y),
               "d_edge": f.lookup(self.d_edge, x, y)}
        for name, d in self.cov_dist.items():
            out[f"d_{name}"] = f.lookup(d, x, y)
        out["near_id"] = f.lookup(self.near_id, x, y)
        out["near_diam"] = f.lookup(self.near_diam, x, y)
        return out

    def in_structure(self, x, y):
        return self.frame.lookup(self.structure_lab, x, y) > 0

    def in_tissue(self, x, y):
        return self.frame.lookup(self.tissue, x, y) > 0

    def arrays(self):
        """Every grid array, for an npz."""
        out = {"structure_lab": self.structure_lab.astype(np.int32), "small": self.small_lab.astype(np.uint8),
               "tissue": self.tissue.astype(np.uint8), "d_structure": self.d_structure.astype(np.float32),
               "d_small": self.d_small.astype(np.float32), "d_edge": self.d_edge.astype(np.float32),
               "near_id": self.near_id.astype(np.int32), "near_diam": self.near_diam.astype(np.float32),
               "signal_density": self.signal_density.astype(np.float32)}
        for name in self.cov_masks:
            out[f"mask_{name}"] = self.cov_masks[name].astype(np.uint8)
            out[f"d_{name}"] = self.cov_dist[name].astype(np.float32)
        return out


def _edt(mask, grid, ops=ImageOps):
    """Distance (µm) of every cell to the nearest True cell of mask; FAR everywhere when the mask is empty."""
    d = ops.distance(mask) if mask.any() else None
    if d is None:
        return np.full(mask.shape, FAR)
    return d * grid


def _label_sum(values, lab, n):
    """Sum of `values` per label 1..n."""
    return np.bincount(lab.ravel(), weights=np.asarray(values, float).ravel(), minlength=n + 1)[1:n + 1]


def structure_fields(frame, H_all, H_signal, sigma_um, min_fraction, min_density, min_area_um2, min_count,
                     tissue_sigma_um=TISSUE_SIGMA_UM, tissue_rel=TISSUE_REL, covariates=None, cov_min_fraction=None,
                     cov_min_density=None, signal_parts=None, ops=ImageOps, given_mask=None):
    """Structure mask, pieces, tissue mask and distance fields from raw count grids ([x, y] arrays on frame).

    H_all: every molecule; H_signal: the structure signal; covariates: {name: count grid} of covariate masks
    (smoothed share of the local molecules >= cov_min_fraction and density >= cov_min_density, opened once);
    signal_parts: {name: count grid} (for example one per structure gene) whose in-structure shares go to the QC.
    ops: the image steps (ImageOps, numpy; cartoagent hands in scipy's). given_mask: a boolean grid taken as the
    structures as it is (polygons laid on the grid): no threshold, no closing, every piece is a structure."""
    g = frame.grid
    sig = sigma_um / g
    Hall_s = ops.gaussian(H_all, sig)
    Hsig_s = ops.gaussian(H_signal, sig)
    dens = Hsig_s / g ** 2
    if given_mask is None:
        frac = Hsig_s / np.maximum(Hall_s, 1e-9)
        mask = (dens >= min_density) & (frac >= min_fraction)
        mask = ops.closing(mask)
        mask = ops.fill_holes(mask)
    else:
        mask = np.asarray(given_mask, bool)
    lab, n = ops.label(mask)
    ones = np.ones_like(H_all)
    areas = _label_sum(ones, lab, n) * g ** 2 if n else np.zeros(0)
    sums = _label_sum(H_signal, lab, n) if n else np.zeros(0)
    keep = (areas >= min_area_um2) & (sums >= min_count) if given_mask is None else np.ones(n, bool)
    new_id = np.zeros(n + 1, dtype=lab.dtype)
    new_id[1:][keep] = np.arange(1, int(keep.sum()) + 1)
    structure_lab = new_id[lab]
    small_lab = ((lab > 0) & (structure_lab == 0)).astype(lab.dtype)
    parts = signal_parts or {}
    psum = {name: _label_sum(Hp, lab, n) for name, Hp in parts.items()} if n else {}
    if n:
        cnt = np.maximum(_label_sum(ones, lab, n), 1)
        ix, iy = np.indices(lab.shape)
        com0, com1 = _label_sum(ix, lab, n) / cnt, _label_sum(iy, lab, n) / cnt
    rows, j = [], 0
    for i in range(n):
        if keep[i]:
            j += 1
            rows.append({"structure": j, "x_um": round(frame.x0 + com0[i] * g, 1),
                         "y_um": round(frame.y0 + com1[i] * g, 1), "area_um2": round(float(areas[i]), 0),
                         "diameter_um": round(2 * np.sqrt(areas[i] / np.pi), 1),
                         "signal_count": int(round(float(sums[i]))),
                         **{f"count_{name}": int(round(float(psum[name][i]))) for name in psum}})
    structures = pd.DataFrame(rows, columns=["structure", "x_um", "y_um", "area_um2", "diameter_um", "signal_count"]
                              + [f"count_{name}" for name in parts])
    # tissue mask and edge distance
    tis = ops.gaussian(H_all, tissue_sigma_um / g)
    thr = tissue_rel * np.median(tis[tis > 0]) if (tis > 0).any() else 0
    tissue = ops.fill_holes(tis > thr)
    tissue = ops.opening(tissue, 2)
    d_structure = _edt(structure_lab > 0, g, ops)
    d_small = _edt(small_lab > 0, g, ops)
    d_out = ops.distance(~tissue) if (~tissue).any() else None
    d_edge = d_out * g if d_out is not None else np.full(frame.shape, FAR)
    if j:
        i0, i1 = ops.nearest_index(structure_lab > 0)
        near = structure_lab[i0, i1]
    else:
        near = np.zeros(frame.shape, dtype=structure_lab.dtype)
    diam = np.zeros(j + 1)
    if j:
        diam[1:] = structures["diameter_um"].to_numpy()
    near_diam = diam[near]
    cov_masks, cov_dist = {}, {}
    for name, Hc in (covariates or {}).items():
        Hc_s = ops.gaussian(Hc, sig)
        mc = (Hc_s / np.maximum(Hall_s, 1e-9) >= cov_min_fraction) & (Hc_s / g ** 2 >= cov_min_density)
        mc = ops.opening(mc, 1)
        cov_masks[name] = mc
        cov_dist[name] = _edt(mc, g, ops)
    inside, insmall = structure_lab > 0, small_lab > 0
    n_sig = float(H_signal.sum())
    qc = {"n_structures": int(j), "n_small_components": int((~keep).sum()),
          "structure_area_mm2": round(float(areas[keep].sum() / 1e6), 4) if j else 0.0,
          "tissue_area_mm2": round(float(tissue.sum() * g ** 2 / 1e6), 4),
          "signal_molecules": int(round(n_sig)),
          "signal_in_structures": round(float(H_signal[inside].sum() / max(n_sig, 1)), 4),
          "signal_in_small": round(float(H_signal[insmall].sum() / max(n_sig, 1)), 4),
          "all_in_structures": round(float(H_all[inside].sum() / max(float(H_all.sum()), 1)), 5),
          "median_structure_diameter_um": float(structures["diameter_um"].median()) if j else None,
          "covariate_area_mm2": {k: round(float(m.sum() * g ** 2 / 1e6), 4) for k, m in cov_masks.items()}}
    for name, Hp in parts.items():
        qc[f"{name}_in_structures"] = round(float(Hp[inside].sum() / max(float(Hp.sum()), 1)), 4)
    return Fields(frame, structure_lab, small_lab, tissue, d_structure, d_small, d_edge, near, near_diam, dens,
                  cov_masks, cov_dist, structures, qc)


def polygon_mask(frame, rings):
    """The grid cells whose centre lies inside any of the rings (closed (n, 2) arrays in µm; holes are not read)."""
    from matplotlib.path import Path as MplPath
    cx, cy = frame.centres()
    pts = np.column_stack([cx.ravel(), cy.ravel()])
    out = np.zeros(len(pts), bool)
    for r in rings:
        r = np.asarray(r, float)
        lo, hi = r.min(axis=0), r.max(axis=0)
        near = (pts[:, 0] >= lo[0]) & (pts[:, 0] <= hi[0]) & (pts[:, 1] >= lo[1]) & (pts[:, 1] <= hi[1]) & ~out
        if near.any():
            idx = np.flatnonzero(near)
            out[idx[MplPath(r).contains_points(pts[idx])]] = True
    return out.reshape(frame.shape)


# ================================================================ 3 units

@dataclass
class Units:
    """Analysis units: a table (one row per unit), host gene counts X (units x genes), the exposure t (host total
    per unit over every gene), host-factor counts F (units x strata factors) and the strata factor ids."""
    table: pd.DataFrame
    X: object
    t: np.ndarray
    F: np.ndarray
    strata: list
    kind: str


def dense_matrix(w, rows, cols, shape):
    """A dense units x genes array of summed weights (the default `matrix` of make_units)."""
    X = np.zeros(shape)
    np.add.at(X, (rows, cols), w)
    return X


def make_units(kind, x, y, gene, count, fields, n_genes, host=None, strata_code=None, strata=(), cell=None,
               bin_um=20.0, matrix=dense_matrix):
    """Units of one kind ('bins' or 'cells') from the molecules.

    gene: gene code per molecule (0..n_genes-1); host: bool per molecule (None = every molecule); strata: the host
    factor ids, strata_code: the index into strata (-1 = none) per molecule; cell: cell index per molecule (-1 = no
    cell). bins: X = host molecules per gene, exposure = their total. cells: X = every molecule of the cell,
    exposure = the cell's total. The table carries the distances at the unit centre (cell: count-weighted centroid)
    and `base_keep` (centre outside structures, no molecule of the unit inside one, bins: centre in tissue).
    matrix(weights, rows, cols, shape) builds X: a dense array here; cartoagent hands in a sparse one."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    cnt = np.asarray(count, float)
    gene = np.asarray(gene, np.int64)
    strata = list(strata or [])
    n_strata = len(strata)
    host = np.ones(len(x), bool) if host is None else np.asarray(host, bool)
    sc = np.full(len(x), -1) if strata_code is None else np.asarray(strata_code, np.int64)
    in_struct = fields.in_structure(x, y)
    f = fields.frame
    if kind == "bins":
        bx = ((x - f.x0) // bin_um).astype(np.int64)
        by = ((y - f.y0) // bin_um).astype(np.int64)
        nby = int(by.max()) + 1 if len(by) else 1
        ub, inv = np.unique(bx * nby + by, return_inverse=True)
        inv = inv.ravel()
        nu = len(ub)
        n_cells = np.zeros(nu)
        if cell is not None and (np.asarray(cell) >= 0).any():
            c = np.asarray(cell, np.int64)
            mc = c >= 0
            ncell = int(c.max()) + 1
            pair = np.unique(inv[mc] * ncell + c[mc])
            n_cells = np.bincount(pair // ncell, minlength=nu).astype(float)
        cx = f.x0 + (ub // nby + 0.5) * bin_um
        cy = f.y0 + (ub % nby + 0.5) * bin_um
        sel = host
        Xg_rows, Xg_cols, Xg_w = inv[sel], gene[sel], cnt[sel]
        centre_ok = ~fields.in_structure(cx, cy) & fields.in_tissue(cx, cy)
    elif kind == "cells":
        if cell is None or not (np.asarray(cell) >= 0).any():
            raise DistanceProfileError("--units cells: the molecules carry no cell ids (a platform without "
                                       "segmentation, or no cell model); use --units bins:UM")
        c = np.asarray(cell, np.int64)
        mc = c >= 0
        x, y, cnt, gene, host, sc, in_struct = x[mc], y[mc], cnt[mc], gene[mc], host[mc], sc[mc], in_struct[mc]
        ub, inv = np.unique(c[mc], return_inverse=True)
        inv = inv.ravel()
        nu = len(ub)
        tot = np.bincount(inv, weights=cnt, minlength=nu)
        cx = np.bincount(inv, weights=x * cnt, minlength=nu) / np.maximum(tot, 1e-12)
        cy = np.bincount(inv, weights=y * cnt, minlength=nu) / np.maximum(tot, 1e-12)
        n_cells = np.ones(nu)
        Xg_rows, Xg_cols, Xg_w = inv, gene, cnt
        centre_ok = ~fields.in_structure(cx, cy)
    else:
        raise DistanceProfileError(f"unknown unit kind '{kind}' (bins or cells)")
    n_all = np.bincount(inv, weights=cnt, minlength=nu)
    n_host = np.bincount(inv[host], weights=cnt[host], minlength=nu)
    n_struct = np.bincount(inv[in_struct], weights=cnt[in_struct], minlength=nu)
    X = matrix(Xg_w, Xg_rows, Xg_cols, (nu, n_genes))
    t = np.asarray(X.sum(axis=1)).ravel()
    Fm = np.zeros((nu, n_strata))
    if n_strata:
        m = host & (sc >= 0)
        Fm = matrix(cnt[m], inv[m], sc[m], (nu, n_strata))
        Fm = Fm.toarray() if hasattr(Fm, "toarray") else np.asarray(Fm)
    D = fields.distances(cx, cy)
    tab = pd.DataFrame({"unit": ub if kind == "cells" else np.arange(nu), "x": cx, "y": cy, "n_all": n_all,
                        "n_host": n_host, "host_frac": n_host / np.maximum(n_all, 1), "n_cells": n_cells, **D,
                        "base_keep": centre_ok & (n_struct == 0)})
    return Units(tab, X, t, Fm, strata, kind)


def keep_units(units, min_count, min_host_fraction=None):
    """The kept units (a boolean per row): base_keep, >= min_count host molecules and host share >=
    min_host_fraction (None: no share floor, every molecule is host)."""
    T = units.table
    keep = T["base_keep"].to_numpy() & (T["n_host"].to_numpy() >= min_count)
    if min_host_fraction is not None:
        keep &= T["host_frac"].to_numpy() >= min_host_fraction
    return keep


def subset_units(units, mask):
    """Units restricted to the rows of a boolean mask."""
    mask = np.asarray(mask, bool)
    return Units(units.table[mask].reset_index(drop=True), units.X[mask], units.t[mask], units.F[mask],
                 units.strata, units.kind)


# ================================================================ 4 band profiles

def band_labels(edges):
    """'0-20', .., '>500' for edges e0..en (the last band is open)."""
    e = [float(v) for v in edges]
    return [f"{a:g}-{b:g}" for a, b in zip(e[:-1], e[1:])] + [f">{e[-1]:g}"]


def parse_bands(spec):
    """'0,40,100,200' -> [0, 40, 100, 200] (increasing, starting at 0; the last band is open-ended)."""
    try:
        v = [float(s) for s in str(spec).split(",") if s.strip()]
    except ValueError:
        v = []
    if len(v) < 2 or v[0] != 0 or any(b <= a for a, b in zip(v, v[1:])):
        raise DistanceProfileError(f"--bands needs increasing distances in um starting at 0, e.g. 0,40,100,200; got "
                                   f"'{spec}'")
    return v


def band_index(d, edges):
    """Band of each distance: i for edges[i] <= d < edges[i+1], len(edges) - 1 for d >= edges[-1]."""
    return np.digitize(np.asarray(d, float), np.asarray(edges[1:], float))


def band_profile(Xr, t, d, gene_names, edges):
    """Long table BAND_COLS: per gene and band, the count, the host exposure, the units, per10k (per 10,000 host
    molecules: composition) and per_unit (mean count per unit: density, or per cell). Empty bands are left out."""
    labels = band_labels(edges)
    b = band_index(d, edges)
    e = list(edges) + [np.inf]
    out = []
    for i, lab in enumerate(labels):
        s = b == i
        if not s.any():
            continue
        c = np.asarray(Xr[s].sum(axis=0)).ravel()
        n = float(t[s].sum())
        out.append(pd.DataFrame({"gene": gene_names, "band": lab, "d_start": e[i], "d_end": e[i + 1], "count": c,
                                 "exposure": n, "units": int(s.sum()), "per10k": c / max(n, 1) * 1e4,
                                 "per_unit": c / s.sum()}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=BAND_COLS)


# ================================================================ 5 the trend and the moved-structure null

def score(Xr, t, x, rows=None, min_count=20):
    """stat_tests.poisson_trend_score on the rows (bool mask or None) with exposure > 0, as a DataFrame."""
    from cartoagent_lite import stat_tests
    t = np.asarray(t, float)
    x = np.asarray(x, float)
    ok = t > 0 if rows is None else (np.asarray(rows, bool) & (t > 0))
    return pd.DataFrame(stat_tests.poisson_trend_score(Xr[ok], t[ok], x[ok], min_count=min_count))


def shuffled_masks(lab, tissue, n, tries=NULL_TRIES, min_in_tissue=NULL_MIN_IN_TISSUE, seed=0):
    """Yield n moved copies of the structure mask `lab` (boolean grid): per draw the mask is turned by k x 90
    degrees (k = 2 when a quarter turn would change the grid shape) and rolled by a random shift, accepted when >=
    min_in_tissue of it lies in `tissue` (else the last of `tries` draws is used)."""
    rng = np.random.default_rng(seed)
    lab = np.asarray(lab, bool)
    tis = np.asarray(tissue, bool)
    for _ in range(int(n)):
        L2 = lab
        for _try in range(int(tries)):
            sh = rng.integers(-lab.shape[0] // 2, lab.shape[0] // 2, 2)
            k = int(rng.integers(0, 4))
            R = np.rot90(lab, k)
            if R.shape != lab.shape:
                R = np.rot90(lab, 2)
            L2 = np.roll(np.roll(R, sh[0], 0), sh[1], 1)
            if (L2 & tis).sum() >= min_in_tissue * lab.sum():
                break
        yield L2


def trend_table(units, gene_names, fields=None, offset=XFORM_OFFSET_UM, null_n=0, seed=0, null_tries=NULL_TRIES,
                null_min_in_tissue=NULL_MIN_IN_TISSUE, null_min_units=NULL_MIN_UNITS, ops=ImageOps):
    """One row per gene (the columns of units.X named by gene_names): total, phi, and for `frac` (exposure = host
    molecules) and `dens` (exposure 1) beta, se, z, p of the trend with log2((d + offset) / offset). With null_n
    and fields: <name>_null_sd, <name>_p_perm and n_perm from structures moved null_n times."""
    from cartoagent_lite import stat_tests
    T = units.table
    X, t = units.X, units.t
    xc = xform(T["d_structure"].to_numpy(float), offset)
    ones = np.ones(len(T))
    S = pd.DataFrame({"gene": list(gene_names)})
    tests = {"frac": score(X, t, xc), "dens": score(X, ones, xc)}
    S["total"], S["phi"] = tests["frac"]["total"].to_numpy(), tests["frac"]["phi"].to_numpy()
    for name, res in tests.items():
        for c in ("beta", "se", "z", "p"):
            S[f"{name}_{c}"] = res[c].to_numpy()
    if null_n and fields is not None and (fields.structure_lab > 0).any():
        f = fields.frame
        ux, uy = T["x"].to_numpy(), T["y"].to_numpy()
        null = {"frac": [], "dens": []}
        for L2 in shuffled_masks(fields.structure_lab > 0, fields.tissue > 0, null_n, null_tries,
                                 null_min_in_tissue, seed):
            dd = f.lookup(_edt(L2, f.grid, ops), ux, uy)
            ok = ~f.lookup(L2, ux, uy)
            if ok.sum() < null_min_units:
                continue
            xn = np.zeros(len(T))
            xn[ok] = xform(dd[ok], offset)
            null["frac"].append(score(X, t, xn, ok)["z"].to_numpy())
            null["dens"].append(score(X, ones, xn, ok)["z"].to_numpy())
        for name, zs in null.items():
            if zs:
                Zn = np.array(zs).reshape(-1, X.shape[1])
                S[f"{name}_null_sd"] = np.nanstd(Zn, axis=0)
                S[f"{name}_p_perm"] = stat_tests.empirical_p(Zn, S[f"{name}_z"].to_numpy())
        S["n_perm"] = len(null["frac"])
    S["n_units"] = len(T)
    return S


# ================================================================ figures and texts

def draw_map(fields, units, prefix, dpi=200):
    """The map of the structures: tissue (light grey), structures (orange), small pieces (dark red), kept bins
    (dots), distance contours at 50, 100 and 200 µm; y up as CartoScope shows the tissue. No title and no caption
    text. Writes <prefix>.png; returns the path."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    from cartoagent_lite import figstyle as fs
    fs.style()
    f = fields.frame
    ext = [f.x0, f.x0 + f.nx * f.grid, f.y0, f.y0 + f.ny * f.grid]
    rgb = np.ones((f.ny, f.nx, 3))
    rgb[fields.tissue.T > 0] = (0.85, 0.85, 0.85)
    rgb[fields.small_lab.T > 0] = (0.55, 0.1, 0.1)
    rgb[fields.structure_lab.T > 0] = (0.95, 0.55, 0.1)
    w = (ext[1] - ext[0]) / max(ext[3] - ext[2], 1e-9)
    fig, ax = plt.subplots(figsize=(min(7.0, max(2.5, 3.5 * w)), 3.5))
    ax.imshow(rgb, origin="lower", extent=ext, interpolation="nearest")
    handles = [Line2D([], [], marker="s", ls="", color=c, label=lab) for c, lab in
               (((0.95, 0.55, 0.1), "structure"), ((0.55, 0.1, 0.1), "small piece"), ((0.85, 0.85, 0.85), "tissue"))]
    d = np.where(fields.d_structure >= 1e5, np.nan, fields.d_structure)
    if np.isfinite(d).any():
        ax.contour(d.T, levels=[50, 100, 200], extent=ext, colors="#3366aa", linewidths=0.3, linestyles="--")
        handles.append(Line2D([], [], color="#3366aa", lw=0.4, ls="--", label="50, 100, 200 µm"))
    handles.append(Line2D([], [], marker="o", ls="", ms=1.5, color="#222222", label="kept bin"))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1))
    k = units["keep"].to_numpy() if "keep" in units else np.ones(len(units), bool)
    ax.scatter(units["x"].to_numpy()[k], units["y"].to_numpy()[k], s=0.15, c="#222222", lw=0, rasterized=True)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    return fs.save_figure(fig, prefix, dpi=dpi, formats=("png",))[0]


def draw_bands(bands, prefix, genes=None, value="per10k", font_size=None, dpi=300, formats=("png", "pdf")):
    """The plain profile figure: one panel per gene, the distance bands on x and the gene's count per 10,000 host
    molecules (`per10k`) or per bin (`per_unit`) on y. No title and no caption text. Returns (paths, genes drawn)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from cartoagent_lite import figstyle as fs
    font_size = font_size or fs.FONT_SIZE
    fs.style(font_size)
    genes = [g for g in (genes or list(dict.fromkeys(bands["gene"]))) if g in set(bands["gene"])][:MAX_GENES]
    if not genes:
        raise DistanceProfileError("No gene has a row in the band table, so there is nothing to draw.")
    order = bands.drop_duplicates("band").sort_values("d_start")
    labels = list(order["band"])
    pos = {b: i for i, b in enumerate(labels)}
    n = len(genes)
    ncol = min(3, n)
    nrow = -(-n // ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=fs.mm(14 + 52 * ncol, 12 + 38 * nrow), squeeze=False)
    ylabel = "per 10,000 host molecules" if value == "per10k" else "molecules per bin"
    for i, gname in enumerate(genes):
        ax = axes[i // ncol][i % ncol]
        d = bands[bands["gene"] == gname].sort_values("d_start")
        ax.plot([pos[b] for b in d["band"]], d[value], marker="o", ms=2.5, color="#1f77b4")
        ax.set_title(str(gname), style="italic")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=60, ha="right")
        ax.set_ylim(0, max(float(d[value].max()), 1e-9) * 1.12)
        if i % ncol == 0:
            ax.set_ylabel(ylabel)
        if i // ncol == nrow - 1 or i + ncol >= n:
            ax.set_xlabel("distance to the nearest structure (µm)")
    for j in range(n, nrow * ncol):
        axes[j // ncol][j % ncol].set_visible(False)
    fig.tight_layout()
    return fs.save_figure(fig, prefix, dpi=dpi, formats=formats), genes


def _fmt(v, spec="{:.2f}"):
    return "not tested" if v is None or not np.isfinite(v) else spec.format(v)


def trend_words(S):
    """One short line per gene of a trend table."""
    out = []
    for r in S.to_dict("records"):
        z = r.get("frac_z")
        if z is None or not np.isfinite(z):
            out.append(f"{r['gene']}: too few molecules for the trend ({r['total']:.0f})")
            continue
        way = "lower" if r["frac_beta"] < 0 else "higher"
        line = (f"{r['gene']}: {way} farther away, {np.exp(r['frac_beta']) - 1:+.1%} per doubling of the distance + "
                f"{XFORM_OFFSET_UM:g} µm (z {z:.1f}")
        if "frac_null_sd" in r and np.isfinite(r.get("frac_null_sd", np.nan)):
            line += f"; moved structures: sd of z {r['frac_null_sd']:.1f}, p {r['frac_p_perm']:.3g}"
        out.append(line + ")")
    return out


def profile_caption(genes, struct_words, host_words, area, qc, n_units, bin_um, bands, S, dataset):
    return (f"**Genes by the distance to {struct_words}.** One panel per gene: the gene's molecules per 10,000 "
            f"{host_words}, in bands of the distance from a bin's centre to the nearest structure (the last band is "
            f"open). {qc['n_structures']} structures were found in {area} (see the map beside this figure); "
            f"{n_units:,} bins of {bin_um:g} µm outside the structures are counted. Trend of the share with "
            f"the distance (a Poisson score test over the bins; bins next to each other are not independent, so "
            f"read z with the moved-structure null when it was run): " + "; ".join(trend_words(S)) + ". One region "
            f"of one Sample is one observation. Dataset: {dataset}.\n")


def map_caption(struct_words, area, qc, n_units, bin_um, dataset):
    med = qc.get("median_structure_diameter_um")
    return (f"**The structures the distances are measured to.** Orange: the {qc['n_structures']} structures "
            f"({struct_words}; median " + (f"{med:g}" if med is not None else "-") + " µm across); dark red: "
            f"{qc['n_small_components']} smaller pieces that are not counted as structures; grey: tissue; dots: the "
            f"{n_units:,} kept bins of {bin_um:g} µm; dashed lines: 50, 100 and 200 µm from a structure. "
            f"{qc['signal_in_structures']:.0%} of the structure signal lies inside the structures. Area: {area}. "
            f"y runs up, as CartoScope shows the tissue. Dataset: {dataset}.\n")


# ================================================================ the script

def _parser():
    D = DEFAULTS
    tuned = "a value tuned on pancreas islets: look at the map and change it for another tissue"
    p = argparse.ArgumentParser(
        prog="distance_profile.py",
        description="How genes change with the distance to many small structures of one region (islets, glomeruli, "
                    "follicles): the structures are found from genes or factors (or given as polygons), the tissue "
                    "around them is cut into square bins, and each gene is summed by distance band and tested for a "
                    "trend. Writes the band table, the trend table, a map of the structures, a plain figure, "
                    "caption files and a settings file. Which factors lie near which is shell_surface.py.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a "
                        "CartoStore id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--genes", required=True, metavar="G,G", help="the genes to profile")
    st = p.add_mutually_exclusive_group(required=True)
    st.add_argument("--structure-genes", metavar="G,G",
                    help="genes whose molecule density marks the structures (for example hormone genes for islets)")
    st.add_argument("--structure-factors", metavar="K,K",
                    help="factors of --model whose molecules (most probable factor) mark the structures")
    st.add_argument("--structure-file", metavar="FILE",
                    help="a GeoJSON file of polygons taken as the structures as they are: ROI files, or the factor "
                         "outlines punkst writes (tile-op --hard-factor-mask)")
    p.add_argument("--structure-file-factors", metavar="K,K",
                   help="with --structure-file: keep only the polygons whose property Factor is one of these")
    p.add_argument("--model", metavar="MODEL", help="the factor model whose factors mark the structures or the host")
    p.add_argument("--host-factors", metavar="K,K",
                   help="the host tissue: only molecules whose most probable factor of --model is one of these are "
                        "counted (default: every molecule)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--box", metavar="xmin,ymin,xmax,ymax", help="the region: a box in µm")
    g.add_argument("--rois", metavar="FILE", help="the region: the ROIs of a GeoJSON file, taken together")
    p.add_argument("--bands", default=",".join(f"{v:g}" for v in D["bands_um"]), metavar="0,D1,D2",
                   help="distance bands in µm, starting at 0; the last is open (default "
                        + ",".join(f"{v:g}" for v in D["bands_um"]) + ")")
    p.add_argument("--bin", type=float, default=D["bin_um"], metavar="UM",
                   help=f"side of the square bins, µm (default {D['bin_um']:g})")
    p.add_argument("--null", type=int, default=0, metavar="N",
                   help="move the structures N times and repeat the trend tests (default 0: no null)")
    p.add_argument("--seed", type=int, default=0, help="random seed of the null (default 0)")
    t = p.add_argument_group("values tuned on one study (each is written to the settings file)")
    t.add_argument("--structure-sigma", type=float, default=D["structure_sigma_um"], metavar="UM",
                   help=f"smoothing of the structure signal, µm (default {D['structure_sigma_um']:g}; {tuned})")
    t.add_argument("--structure-min-fraction", type=float, default=D["structure_min_fraction"], metavar="F",
                   help=f"least share of the structure signal among the local molecules (default "
                        f"{D['structure_min_fraction']:g}; {tuned})")
    t.add_argument("--structure-min-density", type=float, default=D["structure_min_density"], metavar="PER_UM2",
                   help=f"least smoothed structure signal per µm2 (default {D['structure_min_density']:g}; {tuned})")
    t.add_argument("--structure-min-area", type=float, default=D["structure_min_area_um2"], metavar="UM2",
                   help=f"smallest structure, µm2 (default {D['structure_min_area_um2']:g}; {tuned})")
    t.add_argument("--structure-min-count", type=float, default=D["structure_min_count"], metavar="N",
                   help=f"signal molecules a structure needs (default {D['structure_min_count']:g}; {tuned})")
    t.add_argument("--min-unit-count", type=float, default=D["unit_min_count"], metavar="N",
                   help=f"host molecules a bin needs (default {D['unit_min_count']:g}; {tuned})")
    t.add_argument("--host-min-fraction", type=float, default=D["host_min_fraction"], metavar="F",
                   help=f"least host share of a bin's molecules, when host factors are given (default "
                        f"{D['host_min_fraction']:g}; {tuned})")
    t.add_argument("--min-units", type=int, default=D["min_units"], metavar="N",
                   help=f"fewer kept bins than this stop the run (default {D['min_units']})")
    f = p.add_argument_group("figure")
    f.add_argument("--value", choices=("per10k", "per_unit"), default="per10k",
                   help="what the figure shows: per 10,000 host molecules (default) or molecules per bin")
    f.add_argument("--no-plot", action="store_true", help="no figure")
    f.add_argument("--font-size", type=float, default=6.5, help="font size in pt (default 6.5)")
    f.add_argument("--dpi", type=int, default=300, help="PNG resolution (default 300)")
    p.add_argument("--allow-partial-labels", action="store_true",
                   help="go on when most molecules came back without a label (say so in the report)")
    p.add_argument("--out-dir", default="results/distance", metavar="DIR",
                   help="the results folder (default results/distance)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--name", default="distance", help="first part of the file names (default distance)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    return p


def _names(spec):
    return list(dict.fromkeys(g.strip() for g in str(spec or "").split(",") if g.strip()))


def _ks(spec, what, n):
    try:
        v = list(dict.fromkeys(int(x) for x in str(spec or "").split(",") if x.strip()))
    except ValueError:
        v = []
    if not v:
        raise DistanceProfileError(f"{what} takes factor numbers separated by commas, for example 3,7.")
    bad = [k for k in v if not 0 <= k < n]
    if bad:
        raise DistanceProfileError(f"{what}: {bad[0]} is outside 0 to {n - 1} of the model.")
    return v


def structure_rings(path, factors=None):
    """The outer rings of the polygons of a GeoJSON file; with factors, only features whose property Factor (as
    punkst's mask file names it) is one of them."""
    from cartoagent_lite import regions as R
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise DistanceProfileError(f"The structure file {path} could not be read ({e}).") from None
    feats = doc.get("features") if isinstance(doc, dict) and doc.get("type") == "FeatureCollection" else [doc]
    rings = []
    for ft in feats or []:
        geom = ft.get("geometry", ft) if isinstance(ft, dict) else None
        if not isinstance(geom, dict) or geom.get("type") not in ("Polygon", "MultiPolygon"):
            continue
        if factors is not None and (ft.get("properties") or {}).get("Factor") not in factors:
            continue
        rings += R.rings_of(geom)
    if not rings:
        raise DistanceProfileError(f"The structure file {path} holds no polygon"
                                   + (" of the factors given." if factors is not None else "."))
    return rings


def _run(args):
    from cartoagent_lite import composition as C
    from cartoagent_lite import molecules as M
    from cartoagent_lite import regions as R
    from cartoagent_lite.tables import write_tsv
    genes = _names(args.genes)
    sgenes = _names(args.structure_genes)
    edges = parse_bands(args.bands)
    if (args.structure_factors or args.host_factors) and not args.model:
        raise DistanceProfileError("--structure-factors and --host-factors need --model MODEL.")
    if args.structure_file_factors and not args.structure_file:
        raise DistanceProfileError("--structure-file-factors goes with --structure-file.")
    if args.bin <= 0 or args.structure_sigma <= 0 or args.null < 0:
        raise DistanceProfileError("--bin and --structure-sigma must be above 0, and --null 0 or more.")
    for v, what in ((args.structure_min_fraction, "--structure-min-fraction"),
                    (args.host_min_fraction, "--host-min-fraction")):
        if not 0 <= v <= 1:
            raise DistanceProfileError(f"{what} must lie between 0 and 1.")
    catalog, dataset = C._open(args.dataset, args.catalog_dir)
    K, sfac, host = 0, [], []
    if args.model:
        K = C.layer_of(catalog, args.model).n_labels
        C.decode_id(catalog, args.model)
        sfac = _ks(args.structure_factors, "--structure-factors", K) if args.structure_factors else []
        host = _ks(args.host_factors, "--host-factors", K) if args.host_factors else []
    models = [args.model] if (sfac or host) else []
    if args.box:
        box = C.parse_box(args.box)[1]
        feats, area = [C.box_feature("area", box)], "the box " + ",".join(f"{v:g}" for v in box) + " µm"
    else:
        from cartoagent_lite.region_counts import read_roi_features
        feats = read_roi_features(args.rois)
        area = f"the {len(feats)} ROIs of {Path(args.rois).name}" if len(feats) != 1 else \
            f"the ROI of {Path(args.rois).name}"
    regions = [("area", [f if isinstance(f, tuple) else ("area", f) for f in feats])]
    binary = M.reader(args.work, args.punkst)
    df = C.molecule_table(binary, catalog, models, regions, args.work, allow=args.allow_partial_labels,
                          say=lambda m: print(m, flush=True))
    if df.empty:
        raise DistanceProfileError("No molecule lies in the region given; check its coordinates (µm).")
    x, y = df["x"].to_numpy(float), df["y"].to_numpy(float)
    cnt = df["count"].to_numpy(float)
    gene = df["gene"].astype(str).to_numpy()
    have = set(np.unique(gene))
    missing = [g_ for g_ in genes if g_ not in have]
    report = [g_ for g_ in genes if g_ in have]
    if missing:
        print(f"note: no molecule of {', '.join(missing)} in the region (is it on the panel?); left out",
              file=sys.stderr)
    if not report:
        raise DistanceProfileError(f"None of the genes {', '.join(genes)} has a molecule in the region.")
    k1 = df[f"{args.model}_K1"].to_numpy() if models else None
    frame = Frame.around(x, y, GRID_UM)
    H_all = frame.hist(x, y, cnt)
    given, parts = None, {}
    if sgenes:
        absent = [g_ for g_ in sgenes if g_ not in have]
        if len(absent) == len(sgenes):
            raise DistanceProfileError(f"None of the structure genes {', '.join(sgenes)} has a molecule in the "
                                       "region.")
        sig = np.isin(gene, sgenes)
        parts = {g_: frame.hist(x[gene == g_], y[gene == g_], cnt[gene == g_]) for g_ in sgenes if g_ in have}
        struct_words = f"structures marked by {', '.join(sgenes)}"
    elif sfac:
        sig = np.isin(k1, sfac)
        parts = {f"K{k}": frame.hist(x[k1 == k], y[k1 == k], cnt[k1 == k]) for k in sfac}
        struct_words = f"structures marked by the factors {', '.join(map(str, sfac))} of {args.model}"
    else:
        ff = [int(v) for v in _names(args.structure_file_factors)] if args.structure_file_factors else None
        given = polygon_mask(frame, structure_rings(args.structure_file, ff))
        if not given.any():
            raise DistanceProfileError("No polygon of the structure file lies in the region; check that both are "
                                       "in µm of the same Sample.")
        sig = frame.lookup(given, x, y)
        struct_words = f"the polygons of {Path(args.structure_file).name}" + (
            f" (factors {', '.join(map(str, ff))})" if ff else "")
    H_sig = frame.hist(x[sig], y[sig], cnt[sig])
    fields = structure_fields(frame, H_all, H_sig, args.structure_sigma, args.structure_min_fraction,
                              args.structure_min_density, args.structure_min_area, args.structure_min_count,
                              signal_parts=parts, given_mask=given)
    qc = fields.qc
    if qc["n_structures"] == 0:
        raise DistanceProfileError(f"No structure passes the thresholds ({qc['signal_molecules']:,} signal "
                                   "molecules); check the structure genes or factors, or lower "
                                   "--structure-min-density, --structure-min-fraction, --structure-min-area or "
                                   "--structure-min-count.")
    # gene codes: the reported genes, then one column for every other gene (the exposure needs their sum)
    code = np.full(len(gene), len(report), np.int64)
    for i, g_ in enumerate(report):
        code[gene == g_] = i
    host_m = np.isin(k1, host) if host else None
    units = make_units("bins", x, y, code, cnt, fields, len(report) + 1, host=host_m, bin_um=args.bin)
    keep = keep_units(units, args.min_unit_count, args.host_min_fraction if host else None)
    units.table["keep"] = keep
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{out / args.name}.distance"
    paths = [str(write_tsv(fields.structures, f"{stem}.structures.tsv")),
             str(write_tsv(units.table.drop(columns=["base_keep", "n_cells"]), f"{stem}.units.tsv"))]
    host_words = (f"host molecules (most probable factor {', '.join(map(str, host))} of {args.model})" if host
                  else "molecules")
    n_units = int(keep.sum())
    if not args.no_plot:
        paths.append(draw_map(fields, units.table, f"{stem}.map"))
        cap = Path(f"{stem}.map.caption.md")
        cap.write_text(map_caption(struct_words, area, qc, n_units, args.bin, dataset), encoding="utf-8")
        paths.append(str(cap))
    if n_units < args.min_units:
        for p_ in paths:
            print(p_)
        raise DistanceProfileError(f"Only {n_units} bins are kept (fewer than --min-units {args.min_units}), so "
                                   "nothing is profiled; look at the map, then check --min-unit-count, "
                                   "--host-min-fraction and the host factors.")
    Uk = subset_units(units, keep)
    Uk.X = Uk.X[:, :len(report)]
    d = Uk.table["d_structure"].to_numpy(float)
    bands = band_profile(Uk.X, Uk.t, d, report, edges)
    S = trend_table(Uk, report, fields, null_n=args.null, seed=args.seed)
    S.insert(1, "dataset", catalog.address.catalog_id)
    paths += [str(write_tsv(bands, f"{stem}.bands.tsv")), str(write_tsv(S, f"{stem}.stats.tsv"))]
    if not args.no_plot:
        figs, drawn = draw_bands(bands, stem, report, args.value, args.font_size, args.dpi)
        cap = Path(f"{stem}.caption.md")
        cap.write_text(profile_caption(drawn, struct_words, host_words, area, qc, n_units, args.bin, edges,
                                       S[S["gene"].isin(drawn)], dataset), encoding="utf-8")
        paths += figs + [str(cap)]
    lines = [f"dataset: {dataset}", f"region: {area}",
             f"structures: {struct_words}",
             f"host: {host_words}", f"genes: {', '.join(report)}"
             + (f"; no molecule in the region: {', '.join(missing)}" if missing else ""),
             f"grid: {GRID_UM:g} µm; bins: {args.bin:g} µm (--bin)",
             f"bands: {','.join(f'{v:g}' for v in edges)} µm, the last open (--bands)"]
    if given is None:
        lines += [f"structure sigma: {args.structure_sigma:g} µm (--structure-sigma)",
                  f"structure least share: {args.structure_min_fraction:g} (--structure-min-fraction)",
                  f"structure least density: {args.structure_min_density:g} per µm2 (--structure-min-density)",
                  f"structure least area: {args.structure_min_area:g} µm2 (--structure-min-area)",
                  f"structure least count: {args.structure_min_count:g} (--structure-min-count)"]
    else:
        lines += ["structure thresholds: none (the polygons are taken as they are; holes are not read)"]
    lines += [f"bin least host molecules: {args.min_unit_count:g} (--min-unit-count)",
              "bin least host share: " + (f"{args.host_min_fraction:g} (--host-min-fraction)" if host
                                          else "not used (no --host-factors)"),
              f"least kept bins: {args.min_units} (--min-units)",
              f"tissue: smoothed density (sigma {TISSUE_SIGMA_UM:g} µm) above {TISSUE_REL:g} of its median",
              f"trend: log2((d + {XFORM_OFFSET_UM:g}) / {XFORM_OFFSET_UM:g}); a gene needs 20 molecules",
              f"null: {args.null} moved structures, seed {args.seed} (--null, --seed); a draw needs "
              f"{NULL_MIN_IN_TISSUE:g} of the structures in tissue and {NULL_MIN_UNITS} bins",
              f"molecules read: {len(df):,}; structures: {qc['n_structures']} (median "
              f"{qc['median_structure_diameter_um']} µm across), small pieces: {qc['n_small_components']}; "
              f"signal inside structures: {qc['signal_in_structures']:.1%}",
              f"bins: {len(units.table):,}, kept {n_units:,}",
              f"punkst: {binary or 'none (the molecules were read with Python)'}", "",
              "The values of the structure and bin thresholds were tuned on pancreas islets; look at the map "
              "before reading the profile. The trend is a test over bins of one region: bins next to each other "
              "are not independent (see the null columns), and one region of one Sample is one observation. "
              "Distances between factors are not computed here: that is punkst's tile-op --shell-surface "
              "(shell_surface.py)."]
    st = Path(f"{stem}.settings.txt")
    st.write_text("\n".join(lines) + "\n", encoding="utf-8")
    paths.append(str(st))
    print(f"{qc['n_structures']} structures in {area}; {n_units:,} of {len(units.table):,} bins kept")
    for line in trend_words(S):
        print("  " + line)
    for p_ in paths:
        print(p_)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: distance_profile.py needs the Python packages {', '.join(_MISSING)}; install them with "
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
    except (DistanceProfileError, C.CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, TilesError: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Gene expression by distance to a structure"))
