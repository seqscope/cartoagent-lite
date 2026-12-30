#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-03 (how far a gene's molecules spread beyond the region they
#   belong to, over the whole region, for comparing platforms). Transform: author. See PROVENANCE.tsv.
"""boundary_spread — how far the molecules of a gene spread beyond the outline of the region they belong to.

    python3 cartoagent_lite/boundary_spread.py measure --dataset ADDRESS --rois FILE --genes G,G
        [--region-genes NAME=G,G] [--pool] [--control-genes G,G] [--regions NAME,NAME] [--mask-others]
        [--mask FILE]
        [--band 5] [--max-distance 100] [--background-from 60] [--pixel UM] [--out-dir DIR] [--work DIR]
    python3 cartoagent_lite/boundary_spread.py compare --table LABEL=FILE --table LABEL=FILE [--genes G,G]
        [--regions NAME,NAME] [--out-dir DIR]

The question: a marker gene belongs to one structure (a cell layer, a nucleus, a gland). On a perfect platform its
molecules stop at the structure's outline. How much of the signal lies just outside, and how fast does it fall
off? The answer is one way to compare the lateral spread of platforms on the same tissue. The whole region is
used: every molecule of the gene near the region counts, and no strip has to be placed by hand.

`measure`, per region of the ROI file (GeoJSON; a region may have holes and several parts):
  1 read      the molecules of one box around the region (the region's bounds plus --max-distance), with punkst,
              or with Python where no punkst can run. Only the tiles of that box are fetched.
  2 distance  every molecule of the chosen genes gets its distance to the nearest point of the region's outline
              (holes are outlines too), in µm: below 0 inside the region, above 0 outside. Exact within 20 µm
              of the outline; farther out a distance transform of the grid keeps it fast (class Outline).
  3 area      the same distance for one random point in each cell of a fine grid (--cell, 1 µm, at most half
              of --band). The area of a distance band is the number of grid cells in it times the cell area:
              the true area of that band around this region, whatever its shape and whatever the band and the
              cell size. Cells are left out where there is no tissue (a square of --tissue-cell µm
              without a molecule of any gene), inside the regions given to mask (--mask, --mask-others, widened
              by --mask-margin), and beyond the box. A molecule counts when its cell counts.
  4 bands     per gene and band of --band µm: molecules, area, density (molecules per 100 µm2), and the density
              relative to the core of the region.
  5 summary   per gene: the density inside, in the core (the half of the region's area that lies deepest), in the
              first --near µm outside and in the background (--background-from to --max-distance); the share of
              the gene's molecules above background that lie outside; the width of a strip those outside
              molecules would fill at the core density; and where the density has fallen to 90 %, 50 % and 10 %
              of the core level (read from narrow bands of about 1 µm, so --band does not change them). Edge
              width = the 10 % place minus the 90 % place. The edge width and the share outside come with a
              standard error from counting noise alone (every count drawn again 200 times). These numbers of a
              step are given only when the core is above the background by at least 3 standard errors of
              counting noise (step_z), so a gene spread evenly gets none by chance.

What makes platforms comparable, and what does not:
  - Levels are relative to the core and the background is taken off, so a platform that detects more is not
    judged to spread more.
  - The edge width does not move when an outline is drawn a few µm too wide or too narrow; the share outside and
    the strip width do. Draw the regions by the same rule in every Dataset.
  - A platform that reports squares or bins gives every molecule the place of its square. Give the square's side
    as --pixel: each molecule is then placed at random inside its square, and --band must be at least that side.
    No spread below the side of a square can be measured.
  - A neighbouring structure that also expresses the gene raises the density outside. Mask it (--mask-others for
    the other regions of the file, --mask FILE for more) or shorten --max-distance.
  - --control-genes: genes that do not belong to the region. Their line should be flat across the outline, like
    the line of all molecules, which is always added. A step at 0 in these lines says the tissue itself changes
    at the outline, and that part of a marker's step is not spread.
  - A platform that detects few molecules of one gene gives numbers with a large standard error. --pool adds a
    line for the marker genes of a region counted together.
  - Some spread is real: mRNA in cell processes, cells that sit across the outline. The numbers describe; none is
    a test.

Results (in --out-dir; <name> is --name; without it the name of the numbered folder, such as 03-xenium, else
`spread`):
<name>.bands.tsv, <name>.summary.tsv, per region <name>.<region>.png (density against distance, one line per gene)
and <name>.<region>.map.png (the region, the masked area and the tissue: look at it first), a caption file
beside each figure (no caption text inside), and <name>.settings.txt. `compare` reads the band tables of
several runs (one per Dataset) and draws one line per Dataset for each gene and region, with the summaries side
by side. A region with no tissue under it is left out with a note; the others are measured. Exit 0 done; 2 wrong
usage or a stop (one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas", "matplotlib")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

DEFAULTS = {"band_um": 5.0, "max_distance_um": 100.0, "background_from_um": 60.0, "near_um": 10.0,
            "cell_um": 1.0, "tissue_cell_um": 20.0, "mask_margin_um": 0.0}
MAX_CELLS = 16_000_000          # grid cells of one region; a larger grid gets larger cells, with a note
SAMPLE_UM = 0.2                 # spacing of the outline points the nearest-point search starts from
BRUTE = 4_000_000               # points x outline segments below which every pair is measured directly
SMALL_OUTLINE = 32              # an outline of at most this many edges: every point is measured to every edge
NEAR_CELLS = 3                  # points within this many grid cells of the outline get the exact search, and
NEAR_UM = 20.0                  #   at least those within this many µm
FAR_K = 4                       # outline points looked at around the nearest outline cell of a far point
CHUNK_POINTS = 1_000_000        # points searched at a time
CHUNK_ROWS = 2_000_000          # rows of the molecule table read at a time
DRAWS = 200                     # repeats with every count drawn again, for the two standard errors
FINE_UM = 1.0                   # the narrow bands from which the places of the 90, 50 and 10 % levels are read
ALL = "(all molecules)"
POOLED = "(markers together)"
LEVELS = (0.9, 0.5, 0.1)
STEP_Z = 3.0                    # a step counts when the core is above background by this many standard errors
SMALL_BAND = 0.03               # a band below this share of the region's area is in the table, not in the figure
MAX_LINES = 10                  # genes (or Datasets) drawn in one figure
MAP_MAX_MM = 160.0              # the height of the check map at most
BAND_COLS = ["region", "gene", "role", "band", "d_start", "d_end", "d_mid", "area_um2", "count", "density",
             "relative", "relative_excess"]
SUMMARY_COLS = ["region", "gene", "role", "region_area_um2", "inside_count", "inside_density", "core_density",
                "near_density", "background_density", "contrast", "step_z", "near_ratio", "outside_count",
                "outside_share",
                "outside_share_se", "outside_share_raw", "outside_width_um", "d90_um", "d50_um", "d10_um",
                "edge_width_um", "edge_width_se", "band_um", "pixel_um"]
COMPARE_SUMMARY_COLS = ["region", "gene", "role", "core_density", "background_density", "outside_share",
                        "outside_width_um", "d50_um", "edge_width_um", "edge_width_se"]
NAME_DTYPES = {"region": str, "gene": str, "role": str}      # a region named 1 stays a name
PER = 100.0                     # densities are molecules per this many µm2
COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf", "#8c564b", "#e377c2", "#bcbd22",
          "#7f7f7f"]


class BoundarySpreadError(ValueError):
    """A stop of this script; str(e) is the sentence."""


# ---------------------------------------------------------------- geometry

def polygons_of(geometry):
    """[[ring, ..], ..] of a GeoJSON Polygon or MultiPolygon: per polygon its outer ring first, then its holes;
    each ring a closed (n, 2) float array in µm."""
    t, c = geometry.get("type"), geometry.get("coordinates")
    if t == "Polygon":
        c = [c]
    elif t != "MultiPolygon":
        raise BoundarySpreadError(f"A region must be a Polygon or a MultiPolygon, not {t}.")
    out = []
    for poly in c:
        rings = []
        for r in poly:
            a = np.asarray(r, dtype=float)
            if a.ndim != 2 or a.shape[1] < 2:
                raise BoundarySpreadError("A region has an outline that is not a list of x, y corners.")
            a = a[:, :2]
            if len(a) and not np.array_equal(a[0], a[-1]):
                a = np.vstack([a, a[:1]])
            if len(a) < 4 or len(np.unique(a, axis=0)) < 3:
                raise BoundarySpreadError("A region has an outline of fewer than three corners (or corners that "
                                          "are all in one place).")
            rings.append(a)
        if rings:
            out.append(rings)
    if not out:
        raise BoundarySpreadError("A region has no outline.")
    return out


def bounds_of(polys):
    a = np.vstack([r for p in polys for r in p])
    return float(a[:, 0].min()), float(a[:, 1].min()), float(a[:, 0].max()), float(a[:, 1].max())


def inside(polys, x, y):
    """True where a point lies inside the region: inside the outer ring of one of its polygons and in none of
    that polygon's holes."""
    from matplotlib.path import Path as MplPath
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    out = np.zeros(len(x), dtype=bool)
    for rings in polys:
        x0, y0, x1, y1 = bounds_of([rings[:1]])
        near = np.flatnonzero((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
        if not len(near):
            continue
        pts = np.column_stack([x[near], y[near]])
        hit = MplPath(rings[0]).contains_points(pts)
        for hole in rings[1:]:
            hit &= ~MplPath(hole).contains_points(pts)
        out[near[hit]] = True
    return out


def _segments(polys):
    """Every edge of every ring: (a (m, 2), b (m, 2), previous edge of the ring, next edge of the ring)."""
    a, b, prev, nxt = [], [], [], []
    at = 0
    for rings in polys:
        for r in rings:
            keep = np.any(r[1:] != r[:-1], axis=1)             # no edge of length 0
            p, q = r[:-1][keep], r[1:][keep]
            n = len(p)
            a.append(p)
            b.append(q)
            idx = np.arange(n)
            prev.append(at + (idx - 1) % n)
            nxt.append(at + (idx + 1) % n)
            at += n
    return np.vstack(a), np.vstack(b), np.concatenate(prev), np.concatenate(nxt)


def _to_segments(px, py, a, b):
    """Distance of point i to segment i (all arrays of one length)."""
    dx, dy = b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]
    t = ((px - a[:, 0]) * dx + (py - a[:, 1]) * dy) / (dx * dx + dy * dy)
    t = np.clip(t, 0.0, 1.0)
    return np.hypot(px - (a[:, 0] + t * dx), py - (a[:, 1] + t * dy))


def grid_inside(polys, grid):
    """(ny, nx) array, True where the centre of a grid cell lies inside the region: one sweep per row of cells
    (a centre is inside a polygon when a line from it to the left crosses the polygon's rings an odd number of
    times; a region of several polygons is their union). Takes time in proportion to the cells, not to the cells
    times the corners; each polygon is swept only over the rows and columns its rings cross, so that thousands of
    small polygons (nuclei) on a large grid cost no more than their own cells."""
    out = np.zeros((grid.ny, grid.nx), dtype=bool)
    c = grid.cell
    for rings in polys:
        rows, cols = [], []
        for r in rings:
            p, q = r[:-1], r[1:]
            ylo, yhi = np.minimum(p[:, 1], q[:, 1]), np.maximum(p[:, 1], q[:, 1])
            # the rows whose centre y lies in [ylo, yhi): half open, so a corner is crossed once
            j0 = np.clip(np.ceil((ylo - grid.y0) / c - 0.5), 0, grid.ny).astype(np.int64)
            j1 = np.clip(np.ceil((yhi - grid.y0) / c - 0.5), 0, grid.ny).astype(np.int64)
            n = np.maximum(j1 - j0, 0)
            if not n.sum():
                continue
            e = np.repeat(np.arange(len(p)), n)
            j = np.repeat(j0, n) + (np.arange(int(n.sum())) - np.repeat(np.cumsum(n) - n, n))
            yc = grid.y0 + (j + 0.5) * c
            t = (yc - p[e, 1]) / (q[e, 1] - p[e, 1])
            xc = p[e, 0] + t * (q[e, 0] - p[e, 0])
            i = np.clip(np.ceil((xc - grid.x0) / c - 0.5), 0, grid.nx).astype(np.int64)   # first centre right of it
            rows.append(j)
            cols.append(i)
        if not rows:
            continue
        j, i = np.concatenate(rows), np.concatenate(cols)
        # a row is crossed an even number of times, so nothing is inside left of the first or right of the last
        # crossing: the window between them holds the whole polygon
        ja, jb, ia, ib = j.min(), j.max() + 1, i.min(), i.max()
        if ib == ia:
            continue
        toggle = np.zeros((jb - ja, ib - ia + 1), dtype=np.uint8)
        np.add.at(toggle, (j - ja, i - ia), 1)
        out[ja:jb, ia:ib] |= np.bitwise_xor.accumulate(toggle[:, :ib - ia] & 1, axis=1).astype(bool)
    return out


class Outline:
    """The outline of one region (outer rings and holes), and the distance of points to it.

    Small outlines (at most SMALL_OUTLINE edges) and exact=True: every point is measured to every edge. Otherwise
    (needs scipy) the nearest outline point is looked up among points placed every SAMPLE_UM along the outline and
    then measured to that edge and its two neighbours. Searching that way is slow for points far from the outline
    (deep inside a large region many outline points are almost equally far), so with a grid the far points take
    another way: a distance transform of the grid finds the grid cell nearest to each point that holds a piece of
    the outline, and the point is measured to the outline edges at that cell. That is exact where the outline near
    the nearest point is a straight edge, and elsewhere (far from curved or sharp parts of the outline, and where
    two parts of the outline are about equally far) at most about two grid cells too far, 99.9 % of points
    within half a cell; points within NEAR_UM µm (and NEAR_CELLS grid cells) of the outline
    always take the exact way."""

    def __init__(self, polys, grid=None):
        self.polys = polys
        self.a, self.b, self.prev, self.nxt = _segments(polys)
        self.grid = grid
        self.tree = self.seg = self.cells_in = self.feat_d = self.feat_ij = None
        self.near = max(NEAR_CELLS * grid.cell, NEAR_UM) if grid is not None else 0.0
        if len(self.a) > SMALL_OUTLINE and importlib.util.find_spec("scipy") is not None:
            from scipy.spatial import cKDTree
            a, b = self.a, self.b
            length = np.hypot(*(b - a).T)
            k = np.maximum(1, np.ceil(length / SAMPLE_UM).astype(int))
            self.seg = np.repeat(np.arange(len(a)), k)
            first = np.cumsum(k) - k
            frac = (np.arange(len(self.seg)) - np.repeat(first, k) + 0.5) / np.repeat(k, k)
            self.samples = a[self.seg] + frac[:, None] * (b - a)[self.seg]
            self.tree = cKDTree(self.samples)
        if grid is not None:
            self.cells_in = grid_inside(polys, grid).ravel()
            if self.tree is not None:
                from scipy.ndimage import distance_transform_edt
                idx, ok = grid.index(*np.vstack([self.samples, self.a]).T)
                feat = np.zeros(grid.nx * grid.ny, dtype=bool)
                feat[idx[ok]] = True                           # the cells that hold a piece of the outline
                if feat.any():
                    dist, ind = distance_transform_edt(~feat.reshape(grid.ny, grid.nx), sampling=grid.cell,
                                                       return_indices=True)
                    self.feat_d = dist.ravel()
                    self.feat_ij = ind.reshape(2, -1)

    def _brute(self, px, py):
        a, b = self.a, self.b
        out = np.empty(len(px))
        step = max(1, BRUTE // len(a))
        dx, dy = (b - a).T
        for i in range(0, len(px), step):
            x, y = px[i:i + step, None], py[i:i + step, None]
            t = np.clip(((x - a[:, 0]) * dx + (y - a[:, 1]) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
            out[i:i + step] = np.hypot(x - (a[:, 0] + t * dx), y - (a[:, 1] + t * dy)).min(1)
        return out

    def _near_segments(self, px, py, j):
        """Distance of each point to edge j, its neighbours, and the minimum."""
        d = _to_segments(px, py, self.a[j], self.b[j])
        for other in (self.prev[j], self.nxt[j]):
            d = np.minimum(d, _to_segments(px, py, self.a[other], self.b[other]))
        return d

    def _searched(self, px, py, qx=None, qy=None, k=1):
        """Distance of the points (px, py) to the outline edges nearest to (qx, qy) (default: the points)."""
        qx, qy = (px, py) if qx is None else (qx, qy)
        out = np.empty(len(px))
        for i in range(0, len(px), CHUNK_POINTS):
            s = slice(i, i + CHUNK_POINTS)
            nearest = self.tree.query(np.column_stack([qx[s], qy[s]]), k=k)[1]
            nearest = nearest.reshape(len(nearest), -1)
            d = np.full(len(nearest), np.inf)
            for col in range(nearest.shape[1]):
                d = np.minimum(d, self._near_segments(px[s], py[s], self.seg[nearest[:, col]]))
            out[s] = d
        return out

    def distance(self, x, y, exact=None):
        """Distance in µm of each point to the nearest point of the outline, 0 or more."""
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        if len(x) == 0:
            return np.zeros(0)
        if exact or self.tree is None or len(x) * len(self.a) <= BRUTE:
            return self._brute(x, y)
        if self.feat_d is None:
            return self._searched(x, y)
        g = self.grid
        idx, ok = g.index(x, y)
        far = ok & (self.feat_d[idx] > self.near)
        out = np.empty(len(x))
        out[~far] = self._searched(x[~far], y[~far])
        if far.any():
            fi = idx[far]
            fx = g.x0 + (self.feat_ij[1][fi] + 0.5) * g.cell       # the centre of the nearest cell of the outline
            fy = g.y0 + (self.feat_ij[0][fi] + 0.5) * g.cell
            out[far] = self._searched(x[far], y[far], fx, fy, k=FAR_K)
        return out

    def signed(self, x, y, exact=None):
        """The distance to the outline with a sign: below 0 inside the region, above 0 outside (µm)."""
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        d = self.distance(x, y, exact)
        if self.cells_in is None or exact:
            ins = inside(self.polys, x, y)
        else:                                  # away from the outline a point lies on the side of its cell's centre
            idx, ok = self.grid.index(x, y)
            ins = self.cells_in[idx]
            check = ~ok | (d <= self.near)
            ins[check] = inside(self.polys, x[check], y[check])
        return np.where(ins, -np.maximum(d, 1e-9), d)

    def within(self, x, y, r):
        """True for the points at most r µm from the outline."""
        x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
        if self.tree is None or len(x) * len(self.a) <= BRUTE:
            return self._brute(x, y) <= r if len(x) else np.zeros(0, dtype=bool)
        hit = np.isfinite(self.tree.query(np.column_stack([x, y]), distance_upper_bound=r + SAMPLE_UM)[0])
        out = np.zeros(len(x), dtype=bool)
        out[hit] = self._searched(x[hit], y[hit]) <= r
        return out


def outline_distance(polys, x, y, exact=None):
    """Distance in µm of each point to the nearest point of the region's outline (outer rings and holes), 0 or
    more (Outline.distance, without a grid)."""
    return Outline(polys).distance(x, y, exact)


def signed_distance(polys, x, y, exact=None):
    """The distance to the outline with a sign: below 0 inside the region, above 0 outside (µm)."""
    return Outline(polys).signed(x, y, exact)


def parts_overlap(polys):
    """True when two polygons of a MultiPolygon overlap (a point of one's outline lies inside another): their
    union's outline is then not the outline of the parts, so the distances would be wrong."""
    if len(polys) < 2:
        return False
    for k, rings in enumerate(polys):
        others = [p for j, p in enumerate(polys) if j != k]
        pts = []
        for r in rings:
            p, q = r[:-1], r[1:]
            n = np.clip(np.ceil(np.hypot(*(q - p).T) / 1.0).astype(int), 1, 1000)   # about every µm
            e = np.repeat(np.arange(len(p)), n)
            f = (np.arange(int(n.sum())) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)
            pts.append(p[e] + f[:, None] * (q - p)[e])
        pts = np.vstack(pts)
        hit = inside(others, pts[:, 0], pts[:, 1])
        if hit.any() and (Outline(others).distance(pts[hit, 0], pts[hit, 1]) > 1e-6).any():
            return True
    return False


# ---------------------------------------------------------------- the grid of one region

@dataclass
class Grid:
    """Square cells of `cell` µm over box (x0, y0, x1, y1): nx by ny cells; cell (i, j) spans x0 + i * cell and
    y0 + j * cell. Flat index = j * nx + i."""
    x0: float
    y0: float
    cell: float
    nx: int
    ny: int

    @property
    def box(self):
        return self.x0, self.y0, self.x0 + self.nx * self.cell, self.y0 + self.ny * self.cell

    def centres(self):
        gx = self.x0 + (np.arange(self.nx) + 0.5) * self.cell
        gy = self.y0 + (np.arange(self.ny) + 0.5) * self.cell
        X, Y = np.meshgrid(gx, gy)
        return X.ravel(), Y.ravel()

    def index(self, x, y):
        """(flat cell index, in the box) of points."""
        i = np.floor((np.asarray(x, dtype=float) - self.x0) / self.cell).astype(np.int64)
        j = np.floor((np.asarray(y, dtype=float) - self.y0) / self.cell).astype(np.int64)
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
        return np.where(ok, j * self.nx + i, 0), ok


def make_grid(polys, pad, cell, max_cells=MAX_CELLS):
    """The grid over the region's bounds widened by `pad` µm. A grid of more than max_cells cells gets larger
    cells. Returns (Grid, the cell size used)."""
    x0, y0, x1, y1 = bounds_of(polys)
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    while ((x1 - x0) / cell) * ((y1 - y0) / cell) > max_cells:
        cell *= 2
    nx, ny = int(np.ceil((x1 - x0) / cell)), int(np.ceil((y1 - y0) / cell))
    return Grid(x0, y0, cell, nx, ny), cell


def tissue_cells(all_counts, grid, tissue_cell):
    """True for the grid cells that lie in a square of about tissue_cell µm holding a molecule of any gene.
    all_counts: the molecules of every gene per grid cell (flat). tissue_cell 0: every cell is tissue."""
    if not tissue_cell:
        return np.ones(grid.nx * grid.ny, dtype=bool)
    f = max(1, int(round(tissue_cell / grid.cell)))
    a = all_counts.reshape(grid.ny, grid.nx)
    ny, nx = -(-grid.ny // f), -(-grid.nx // f)
    pad = np.zeros((ny * f, nx * f))
    pad[:grid.ny, :grid.nx] = a
    coarse = pad.reshape(ny, f, nx, f).sum(axis=(1, 3)) > 0
    return np.repeat(np.repeat(coarse, f, axis=0), f, axis=1)[:grid.ny, :grid.nx].ravel()


def masked_cells(grid, masks, margin=0.0):
    """True for the grid cells whose centre lies inside one of the regions `masks` (a list of polygon lists), or
    within `margin` µm of one."""
    out = np.zeros(grid.nx * grid.ny, dtype=bool)
    gx0, gy0, gx1, gy1 = grid.box
    X = Y = None
    for polys in masks:
        x0, y0, x1, y1 = bounds_of(polys)
        if x1 + margin < gx0 or x0 - margin > gx1 or y1 + margin < gy0 or y0 - margin > gy1:
            continue
        out |= grid_inside(polys, grid).ravel()
        if margin > 0:
            if X is None:
                X, Y = grid.centres()
            near = np.flatnonzero(~out & (X >= x0 - margin) & (X <= x1 + margin) & (Y >= y0 - margin)
                                  & (Y <= y1 + margin))
            out[near[Outline(polys).within(X[near], Y[near], margin)]] = True
    return out


# ---------------------------------------------------------------- bands and summary

def band_edges(band, max_distance, inside_distance=None):
    """The edges of the distance bands: from -inside_distance to max_distance in steps of `band`, 0 an edge.
    max_distance must be a whole number of bands (the bands, the background and the words then end at the same
    place)."""
    if band <= 0 or max_distance < band:
        raise BoundarySpreadError("--band must be above 0 and --max-distance at least one band.")
    n_out = int(round(max_distance / band))
    if abs(n_out * band - max_distance) > 1e-6 * max(1.0, max_distance):
        lo, hi = int(max_distance // band) * band, (int(max_distance // band) + 1) * band
        raise BoundarySpreadError(f"--max-distance ({max_distance:g} µm) must be a whole number of bands of "
                                  f"{band:g} µm (--band): give {lo:g} or {hi:g}.")
    n_in = int(round((inside_distance if inside_distance is not None else max_distance) / band))
    return np.arange(-max(n_in, 1), n_out + 1) * float(band)


def band_label(a, b):
    return f"{a:g} to {b:g}"


def band_sums(d, w, edges):
    """Sum of w per band of d (d below edges[0] or at or above edges[-1] is in no band)."""
    k = np.searchsorted(edges, d, side="right") - 1
    ok = (k >= 0) & (k < len(edges) - 1)
    return np.bincount(k[ok], weights=np.asarray(w, dtype=float)[ok], minlength=len(edges) - 1)


def falling(values, weights):
    """The closest curve to `values` that never rises (weighted least squares, pooling neighbours that rise)."""
    v, w, n = [], [], []
    for val, wt in zip(values, weights):
        v.append(float(val))
        w.append(float(wt))
        n.append(1)
        while len(v) > 1 and v[-2] < v[-1]:
            tot = w[-2] + w[-1]
            v[-2] = (v[-2] * w[-2] + v[-1] * w[-1]) / tot if tot > 0 else (v[-2] + v[-1]) / 2
            w[-2], n[-2] = tot, n[-2] + n[-1]
            v.pop()
            w.pop()
            n.pop()
    return np.repeat(v, n)


def crossing(x, fit, level):
    """Where a never-rising curve (x increasing) falls through `level`: between the last x at or above the level
    and the next one, by a straight line. NaN when the curve starts below the level or never falls below it."""
    above = np.flatnonzero(fit >= level)
    if not len(above) or above[-1] == len(fit) - 1:
        return float("nan")
    i = above[-1]
    return float(x[i] + (fit[i] - level) / (fit[i] - fit[i + 1]) * (x[i + 1] - x[i]))


@dataclass
class Areas:
    """The areas of one region: per band (µm2), inside, the core, near, outside up to the background, the
    background, the core's depth limit (a distance below 0) and the area of the first band outside."""
    edges: object
    band: object
    inside: float
    core: float
    core_limit: float
    near: float
    outside: float
    background: float
    fine_edges: object = None
    fine_band: object = None


def fine_edges(edges, step):
    """Narrow bands of about `step` µm from -edges[-1] (as deep inside as the bands go outside, whatever
    --inside-distance is) to edges[-1], each band of `edges` cut into equal parts: the places where the density
    passes a level are read from these, so that they depend neither on --band nor on --inside-distance."""
    band = float(edges[1] - edges[0])
    k = max(1, int(round(band / step)))
    n = int(round(2 * edges[-1] / band))
    return np.linspace(-edges[-1], edges[-1], n * k + 1)


def region_areas(cell_d, cell_area, edges, near, background_from, fine=None):
    """Areas from the signed distances of the grid cells that count. fine: the edges of the narrow bands."""
    ins = cell_d[cell_d < 0]
    if not len(ins):
        raise BoundarySpreadError("No part of the region lies in tissue that counts, so there is nothing to "
                                  "measure.")
    core_limit = float(np.median(ins))
    top = edges[-1]
    return Areas(edges, band_sums(cell_d, np.full(len(cell_d), cell_area), edges), len(ins) * cell_area,
                 float((ins <= core_limit).sum()) * cell_area, core_limit,
                 float(((cell_d >= 0) & (cell_d < near)).sum()) * cell_area,
                 float(((cell_d >= 0) & (cell_d < background_from)).sum()) * cell_area,
                 float(((cell_d >= background_from) & (cell_d < top)).sum()) * cell_area,
                 fine, None if fine is None else band_sums(cell_d, np.full(len(cell_d), cell_area), fine))


def _levels(fine_counts, fa, fmid, core, bg):
    """{d90_um, d50_um, d10_um, edge_width_um} from the counts of the narrow bands (areas fa, middles fmid) and
    the densities of the core and of the background."""
    out = {f"d{int(v * 100)}_um": float("nan") for v in LEVELS}
    out["edge_width_um"] = float("nan")
    use = fa > 0
    if core - bg > 0 and use.sum() >= 3:
        fit = falling((fine_counts[use] / fa[use] * PER - bg) / (core - bg), fa[use])
        for level in LEVELS:
            out[f"d{int(level * 100)}_um"] = crossing(fmid[use], fit, level)
        out["edge_width_um"] = out["d10_um"] - out["d90_um"]
    return out


def profile(d, w, areas, near, background_from, draws=DRAWS, seed=0):
    """(band rows, summary) of one gene: d the signed distances of its molecules that count, w their counts.
    step_z: the core density above the background, in standard errors of counting (Poisson) noise. The numbers
    of a step (near_ratio, the share outside, the strip width, the 90/50/10 % places, the edge width) are given
    only when step_z is at least STEP_Z: a gene spread evenly gets none, whatever the noise does.
    edge_width_se and outside_share_se: the spread of the two numbers over `draws` repeats in which every count
    is drawn again as a Poisson count (how much they would move by counting noise alone)."""
    d, w = np.asarray(d, dtype=float), np.asarray(w, dtype=float)
    e, A = areas.edges, areas
    top = e[-1]

    def dens(count, area):
        return count / area * PER if area > 0 else float("nan")
    c_in = float(w[d < 0].sum())
    c_core = float(w[d <= A.core_limit].sum())
    c_near = float(w[(d >= 0) & (d < near)].sum())
    c_out = float(w[(d >= 0) & (d < background_from)].sum())
    c_bg = float(w[(d >= background_from) & (d < top)].sum())
    inside_d, core, near_d, bg = dens(c_in, A.inside), dens(c_core, A.core), dens(c_near, A.near), \
        dens(c_bg, A.background)
    counts = band_sums(d, w, e)
    with np.errstate(divide="ignore", invalid="ignore"):
        density = np.where(A.band > 0, counts / A.band * PER, np.nan)
    step = core - bg                                    # the level of the core above the background
    se = PER * np.sqrt(c_core / A.core ** 2 + c_bg / A.background ** 2) if A.core > 0 and A.background > 0 \
        else float("nan")
    z = float("nan") if not np.isfinite(step) else step / se if se > 0 else (float("inf") if step > 0 else 0.0)
    ok = bool(np.isfinite(step) and step > 0 and z >= STEP_Z)
    rel = density / core if core and core > 0 else np.full(len(density), np.nan)
    exc = (density - bg) / step if ok else np.full(len(density), np.nan)
    mid = (e[:-1] + e[1:]) / 2
    rows = [{"band": band_label(e[i], e[i + 1]), "d_start": e[i], "d_end": e[i + 1], "d_mid": mid[i],
             "area_um2": A.band[i], "count": counts[i], "density": density[i], "relative": rel[i],
             "relative_excess": exc[i]} for i in range(len(mid))]
    s = {"region_area_um2": A.inside, "inside_count": c_in, "inside_density": inside_d, "core_density": core,
         "near_density": near_d, "background_density": bg,
         "contrast": core / bg if bg and bg > 0 else float("nan"), "step_z": z, "outside_count": c_out,
         "outside_share_raw": c_out / (c_in + c_out) if c_in + c_out > 0 else float("nan")}
    nan = float("nan")
    s.update(near_ratio=nan, outside_share=nan, outside_share_se=nan, outside_width_um=nan, d90_um=nan,
             d50_um=nan, d10_um=nan, edge_width_um=nan, edge_width_se=nan)

    def share(ci, co, cb):
        b = cb / A.background if A.background > 0 else 0.0
        xi, xo = ci - b * A.inside, co - b * A.outside
        return min(max(xo / (xi + xo), 0.0), 1.0) if xi + xo > 0 else nan
    if ok:
        x_out = c_out - bg / PER * A.outside
        s["near_ratio"] = (near_d - bg) / step
        s["outside_share"] = share(c_in, c_out, c_bg)
        first = int(np.searchsorted(e, 0.0))            # the first band outside
        if A.band[first] > 0:
            s["outside_width_um"] = x_out / (step / PER) / (A.band[first] / (e[first + 1] - e[first]))
        fe, fa = (e, A.band) if A.fine_edges is None else (A.fine_edges, A.fine_band)
        fmid, fc = (fe[:-1] + fe[1:]) / 2, band_sums(d, w, fe)
        s.update(_levels(fc, fa, fmid, core, bg))
        if draws:
            rng = np.random.default_rng(seed)
            widths, shares = [], []
            for _ in range(draws):
                ci, co, cb, cc = (rng.poisson(v) for v in (c_in, c_out, c_bg, c_core))
                shares.append(share(ci, co, cb))
                widths.append(_levels(rng.poisson(fc).astype(float), fa, fmid, dens(cc, A.core),
                                      dens(cb, A.background))["edge_width_um"])
            for name, vals in (("edge_width_se", widths), ("outside_share_se", shares)):
                vals = np.asarray(vals, dtype=float)
                if np.isfinite(vals).sum() >= 0.9 * draws:
                    s[name] = float(np.nanstd(vals))
    return rows, s


def cell_random(idx, seed, k):
    """A number in [0, 1) per grid cell index, the same for a cell whatever else is measured (splitmix64 of the
    index, the seed and k)."""
    z = np.asarray(idx).astype(np.uint64) * np.uint64(4) + np.uint64((seed % (1 << 30)) * 2 + k) * np.uint64(1 << 40)
    with np.errstate(over="ignore"):
        z = z + np.uint64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def lattice_step(x):
    """The step in µm when the coordinates sit on a regular lattice of 0.4 µm or more (a platform of squares or
    bins), else None."""
    u = np.unique(np.round(np.asarray(x, dtype=float), 2))
    if len(x) < 200 or len(u) < 10 or len(u) > 0.5 * len(x):
        return None
    step = float(np.median(np.diff(u)))
    return step if step >= 0.4 else None


def measure_region(polys, grid, all_counts, mol, genes, edges, near, background_from, tissue_cell=0.0, masks=(),
                   mask_margin=0.0, pixel=0.0, seed=0):
    """The band rows and summaries of one region.

    polys: the region (polygons_of). grid: its Grid. all_counts: molecules of every gene per grid cell (flat).
    mol: {gene: (x, y, count)} arrays of the genes' molecules in the grid's box. genes: [(gene, role)] in the
    order of the tables; the gene ALL is every molecule, and the gene POOLED (after the markers) is the marker
    genes of the list counted as one. masks: regions (polygon lists) left out. pixel: side of the platform's
    squares in µm (0: molecules have their own places); each molecule is moved at random inside its square, the
    same way for a given seed. The area of the grid cells, and the molecules of every gene (the line ALL), are
    placed at one random point of each cell. Returns (band rows, summary rows, Areas, the cells that count (flat
    mask), the cells' distances)."""
    outline = Outline(polys, grid)
    valid = tissue_cells(all_counts, grid, tissue_cell)
    if masks:
        valid &= ~masked_cells(grid, masks, mask_margin)
    # each cell is measured at one random point inside it (the same points for a given seed): a band's area is
    # then right on average whatever the band width and the cell size, with no rows of cells falling into one
    # band and not the next
    X, Y = grid.centres()
    cell_d = np.full(len(X), np.nan)
    pick = np.flatnonzero(valid)
    cell_d[pick] = outline.signed(X[pick] + (cell_random(pick, seed, 0) - 0.5) * grid.cell,
                                  Y[pick] + (cell_random(pick, seed, 1) - 0.5) * grid.cell)
    del X, Y
    fine = fine_edges(edges, max(FINE_UM, grid.cell, pixel or 0.0))
    areas = region_areas(cell_d[valid], grid.cell ** 2, edges, near, background_from, fine)
    import zlib
    bands, summary, kept = [], [], {}
    none = (np.zeros(0), np.zeros(0))
    for gene, role in genes:
        if gene == ALL:
            d, w = cell_d[valid], all_counts[valid]
            keep = w > 0
            d, w = d[keep], w[keep]
        elif gene == POOLED:
            parts = [kept[g] for g, r in genes if r == "marker" and g in kept] or [none]
            d, w = np.concatenate([p_[0] for p_ in parts]), np.concatenate([p_[1] for p_ in parts])
        else:
            x, y, w = mol.get(gene, (np.zeros(0), np.zeros(0), np.zeros(0)))
            if pixel:                                   # the same places for a gene whatever else is measured
                rng = np.random.default_rng([seed, zlib.crc32(gene.encode())])
                x = x + rng.uniform(-pixel / 2, pixel / 2, len(x))
                y = y + rng.uniform(-pixel / 2, pixel / 2, len(y))
            idx, ok = grid.index(x, y)
            ok &= valid[idx]
            x, y, w = x[ok], y[ok], w[ok]
            d = outline.signed(x, y)
            kept[gene] = (d, w)
        rows, s = profile(d, w, areas, near, background_from, seed=seed)
        rows = [r for r in rows if r["area_um2"] > 0]          # no row for a band the region does not reach
        for r in rows:
            r.update(gene=gene, role=role)
        s.update(gene=gene, role=role)
        bands += rows
        summary.append(s)
    return bands, summary, areas, valid, cell_d


# ---------------------------------------------------------------- reading the molecules

def merge_boxes(boxes):
    """Boxes that overlap become one: [(box, [indices of the boxes in it])]."""
    groups = [[list(b), [i]] for i, b in enumerate(boxes)]
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                a, b = groups[i][0], groups[j][0]
                if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                    groups[i] = [[min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])],
                                 groups[i][1] + groups[j][1]]
                    del groups[j]
                    changed = True
                    break
            if changed:
                break
    return [(tuple(g[0]), g[1]) for g in groups]


def read_table(path, grids, wanted, chunk_rows=CHUNK_ROWS):
    """One pass over a molecule table (the form punkst export-pmtiles writes). grids: {key: Grid}; wanted: gene
    names in lower case. Returns ({key: molecules of every gene per grid cell}, {key: {gene as the Dataset spells
    it: (x, y, count)}}, the number of rows read)."""
    from cartoagent_lite.region_counts import header
    from cartoagent_lite.tables import read_header
    hdr = read_header(path)
    norm = header(hdr)
    for c in ("x", "y", "gene"):
        if c not in norm:
            raise BoundarySpreadError(f"The molecule table {path} has no column {c}.")
    use = [h for h, c in zip(hdr, norm) if c in ("x", "y", "gene", "count")]
    dtype = {h: ("category" if c == "gene" else "float64") for h, c in zip(hdr, norm) if h in use}
    counts = {k: np.zeros(g.nx * g.ny) for k, g in grids.items()}
    parts = {k: {} for k in grids}
    n = 0
    reader = pd.read_csv(path, sep="\t", skiprows=1, header=None, names=hdr, usecols=use, dtype=dtype,
                         chunksize=chunk_rows, na_values=["NA", "nan", ""])
    for chunk in reader:
        chunk = chunk.rename(columns=dict(zip(hdr, norm)))
        n += len(chunk)
        x, y = chunk["x"].to_numpy(), chunk["y"].to_numpy()
        w = chunk["count"].fillna(1).to_numpy(dtype=float) if "count" in chunk else np.ones(len(chunk))
        cats = [str(c) for c in chunk["gene"].cat.categories]
        codes = chunk["gene"].cat.codes.to_numpy()
        hit = [i for i, c in enumerate(cats) if c.lower() in wanted]
        is_wanted = np.isin(codes, hit)
        for k, g in grids.items():
            idx, ok = g.index(x, y)
            counts[k] += np.bincount(idx[ok], weights=w[ok], minlength=g.nx * g.ny)
            sel = ok & is_wanted
            for c in hit:
                m = sel & (codes == c)
                if m.any():
                    parts[k].setdefault(cats[c], []).append((x[m], y[m], w[m]))
    mol = {k: {gname: tuple(np.concatenate([p[i] for p in ps]) for i in range(3)) for gname, ps in d.items()}
           for k, d in parts.items()}
    return counts, mol, n


def fetch_box(binary, src, catalog_id, work, box, say=print, log=None):
    """The molecule table of a box of the Dataset in the working folder (regions.molecules_prefix), read with
    punkst, or with Python when binary is None; a table an earlier run left there is used again. Returns its
    path."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import regions as R
    exp = R.molecules_prefix(work, catalog_id, box)
    done = Path(f"{exp}.done")
    if Path(f"{exp}.tsv").exists() and done.exists():
        say(f"molecules: {exp}.tsv (read earlier)")
    else:
        how = "punkst" if binary else "Python"
        say(f"reading the molecules of the box {', '.join(f'{v:g}' for v in box)} µm with {how} from {src}")
        sys.stdout.flush()
        done.unlink(missing_ok=True)
        M.export(binary, src, exp, box=box, log=log)
        done.write_text("complete\n")
    return f"{exp}.tsv"


# ---------------------------------------------------------------- figures and captions

def _plt(font_size=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from cartoagent_lite import figstyle as fs
    fs.style(font_size or fs.FONT_SIZE)
    return plt, fs


VALUES = {"relative": ("relative", "density (1 = the core of the region)"),
          "excess": ("relative_excess", "density above background (1 = the core of the region)"),
          "density": ("density", f"molecules per {PER:g} µm²")}


def lines_drawn(lines, limit=MAX_LINES):
    """(the lines a figure draws, the labels of those it leaves out): at most `limit` lines of the role marker, in
    order; the lines of the markers together, of the control genes and of all molecules are always drawn."""
    out, left, n = [], [], 0
    for line in lines:
        if line[2] == "marker":
            if n >= limit:
                left.append(line[0])
                continue
            n += 1
        out.append(line)
    return out, left


def draw_lines(lines, prefix, value="relative", font_size=None, dpi=300, formats=("png",), small=SMALL_BAND):
    """The plain figure: the density against the distance from the outline, one line per entry of `lines`
    [(label, band rows as a DataFrame, role)], at most MAX_LINES marker lines (lines_drawn says which are left
    out; the caller says so). A dashed vertical line marks the outline. A band that holds less than the share
    `small` of the area inside is not drawn (a few cells deep inside a region give a wild value). The y axis
    follows the marker lines; a control line may leave the top. No title, no caption text. Returns the paths."""
    plt, fs = _plt(font_size)
    col, ylabel = VALUES[value]
    fig, ax = plt.subplots(figsize=fs.mm(95, 62))
    n, top, low = 0, 0.0, 0.0
    for label, d, role in lines_drawn(lines)[0]:
        d = d[d["area_um2"] >= small * d.loc[d["d_end"] <= 0, "area_um2"].sum()].sort_values("d_mid")
        if role in ("marker", "pooled") and len(d) and np.isfinite(d[col]).any():
            top, low = max(top, float(np.nanmax(d[col]))), min(low, float(np.nanmin(d[col])))
        if role == "marker":
            ax.plot(d["d_mid"], d[col], color=COLORS[n % len(COLORS)], marker="o", ms=1.8, lw=0.9, label=label)
            n += 1
        elif role == "pooled":
            ax.plot(d["d_mid"], d[col], color="black", lw=1.3, label=label)
        else:
            ax.plot(d["d_mid"], d[col], color="#555555" if role == "control" else "#999999", lw=0.8,
                    ls="--" if role == "control" else ":", label=label)
    ax.axvline(0, color="#333333", lw=0.5, ls=(0, (4, 3)))
    ax.set_xlabel("distance from the region's outline (µm; below 0 = inside)")
    ax.set_ylabel(ylabel)
    if top > 0:
        ax.set_ylim(low * 1.1, top * 1.1 if value == "density" else min(max(top * 1.1, 1.3), 2.5))
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.tight_layout()
    return fs.save_figure(fig, prefix, dpi=dpi, formats=formats)


def draw_map(polys, grid, valid, cell_d, max_distance, background_from, masks, prefix, font_size=None, dpi=200):
    """The check picture of one region: tissue that counts (light grey), the region (orange), the area between 0
    and background_from (pale orange), the background ring (pale blue), the outlines of the region (black) and of
    the masked regions (red). y grows downwards, as CartoScope shows the tissue."""
    plt, fs = _plt(font_size)
    img = np.ones((grid.ny, grid.nx, 3))
    d = cell_d.reshape(grid.ny, grid.nx)
    v = valid.reshape(grid.ny, grid.nx)
    img[v] = (0.88, 0.88, 0.88)
    img[v & (d >= background_from) & (d < max_distance)] = (0.75, 0.85, 0.95)
    img[v & (d >= 0) & (d < background_from)] = (1.0, 0.88, 0.7)
    img[v & (d < 0)] = (0.95, 0.6, 0.2)
    x0, y0, x1, y1 = grid.box
    w, h = 110.0, 110.0 * (y1 - y0) / (x1 - x0)
    if h > MAP_MAX_MM:                                 # a long, upright region: a narrower picture, same scale
        w, h = max(30.0, w * MAP_MAX_MM / h), MAP_MAX_MM
    fig, ax = plt.subplots(figsize=fs.mm(w, max(30.0, h)))
    ax.imshow(img, extent=(x0, x1, y1, y0), origin="upper", interpolation="nearest")
    for rings in polys:
        for r in rings:
            ax.plot(r[:, 0], r[:, 1], color="black", lw=0.5)
    for m in masks:
        for rings in m:
            for r in rings:
                ax.plot(r[:, 0], r[:, 1], color="#c00000", lw=0.5)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    fig.tight_layout()
    return fs.save_figure(fig, prefix, dpi=dpi, formats=("png",))


def _num(v, spec="{:.3g}"):
    if v is None or not np.isfinite(v):
        return "not measurable"
    text = spec.format(v)
    return text[1:] if text.startswith("-") and float(text) == 0 else text


def summary_words(s):
    """One sentence on one gene of one region, from its summary row."""
    if not np.isfinite(s["edge_width_um"]) and not np.isfinite(s["outside_share"]):
        head = (f"{s['gene']}: core {_num(s['core_density'])} and background {_num(s['background_density'])} "
                f"molecules per {PER:g} µm²")
        z = s.get("step_z", float("nan"))
        if not np.isfinite(s["background_density"]):
            return head + " (no tissue that counts in the background ring, so no step can be measured)"
        if np.isfinite(z) and z <= -STEP_Z:
            return head + " (lower inside the region than far outside: no step down at this outline)"
        if np.isfinite(z) and z >= STEP_Z:
            return head + " (a step down, but too few molecules to place it)"
        return head + (" (no clear step down at this outline: the core is not above the background by more "
                       "than counting noise)")
    return (f"{s['gene']}: core {_num(s['core_density'])} and background {_num(s['background_density'])} "
            f"molecules per {PER:g} µm²; {_num(s['outside_share'] * 100, '{:.0f}')} % of its molecules above "
            f"background lie outside; edge width {_num(s['edge_width_um'], '{:.1f}')} µm"
            + (f" (± {s['edge_width_se']:.1f})" if np.isfinite(s.get("edge_width_se", float("nan"))) else "")
            + f", half level at {_num(s['d50_um'], '{:.1f}')} µm")


def tissue_steps(summ):
    """Sentences on the lines that should be flat across the outline and are not: all molecules, control genes."""
    out = []
    for s in summ:
        if s["role"] not in ("all", "control"):
            continue
        name = "All molecules together" if s["role"] == "all" else f"The control gene {s['gene']}"
        z = s.get("step_z", float("nan"))
        if np.isfinite(s["edge_width_um"]):
            out.append(f"{name} also step{'s' if s['role'] == 'control' else ''} down at this outline (core "
                       f"{_num(s['contrast'], '{:.2g}')} times the background, edge width "
                       f"{_num(s['edge_width_um'], '{:.1f}')} µm): the tissue itself changes there, so part of a "
                       "marker's step at this outline is not spread")
        elif np.isfinite(z) and z <= -STEP_Z:
            out.append(f"{name} {'is' if s['role'] == 'control' else 'are'} lower inside the region than far "
                       f"outside ({_num(s['contrast'], '{:.2g}')} times the background): not flat across the "
                       "outline, so the tissue itself changes there")
    return out


def region_caption(region, summ, value, opts, dataset, n_masks, left_out=()):
    v = {"relative": "the density divided by the density in the core of the region",
         "excess": "the density above background, divided by that of the core",
         "density": f"molecules per {PER:g} µm²"}[value]
    lines = [f"**Density of marker genes by the distance from the outline of {region}.** x: the distance of a "
             f"molecule to the nearest point of the region's outline, in bands of {opts['band']:g} µm; below 0 is "
             f"inside the region. y: {v}. The area of each band is the true area of that band around the whole "
             "region, counted on a grid of "
             f"{opts['cell']:g} µm cells in tissue only (each cell at one random point inside it)"
             + (f"; no edge narrower than about {opts['cell']:g} µm can be measured" if opts["cell"] > FINE_UM
                else "") + ". The core is the half of the region's area that lies "
             f"deepest; the background is {opts['background_from']:g} to {opts['max_distance']:g} µm outside. "
             "Solid lines: marker genes (black: the marker genes together, when asked for); dashed: control "
             "genes; dotted: all molecules. The dashed vertical line "
             "is the outline. The y axis follows the marker genes, so a control line can leave the top. Bands "
             "that hold less than 3 % of the region's area are in the table and not drawn."]
    if n_masks:
        lines.append(f"{n_masks} other region(s) were left out of the area and of the counts"
                     + (f", widened by {opts['mask_margin']:g} µm." if opts["mask_margin"] else "."))
    if opts["pixel"]:
        lines.append(f"The platform reports squares of {opts['pixel']:g} µm: each molecule was placed at random "
                     "inside its square, and no spread below that size can be measured.")
    if left_out:
        lines.append(f"Not drawn (at most {MAX_LINES} marker lines in one figure; they are in the tables): "
                     f"{', '.join(map(str, left_out))}.")
    lines.append(" ".join(summary_words(s) + "." for s in summ))
    steps = tissue_steps(summ)
    if steps:
        lines.append(". ".join(steps) + ".")
    lines.append("The numbers describe; none is a test. Part of the spread can be real (mRNA in cell processes, "
                 "an outline drawn a little off).")
    lines.append(f"Dataset: {dataset}.")
    return "\n\n".join(lines) + "\n"


def map_caption(region, areas, opts, dataset, n_masks):
    return (f"**The area measured for {region}.** Orange: the region ({areas.inside:,.0f} µm² in tissue). Pale "
            f"orange: 0 to {opts['background_from']:g} µm outside. Pale blue: the background, "
            f"{opts['background_from']:g} to {opts['max_distance']:g} µm outside. Grey: tissue beyond that. White: "
            f"no tissue (no molecule of any gene within a square of {opts['tissue_cell']:g} µm)"
            + (f", or one of the {n_masks} masked region(s) (red outlines)" if n_masks else "")
            + f". Black: the region's outline. y grows downwards, as CartoScope shows the tissue.\n\nDataset: "
              f"{dataset}.\n")


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        prog="boundary_spread.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="How far the molecules of a marker gene spread beyond the outline of the region they belong "
                    "to, measured over the whole region; and the same for several Datasets in one figure.")
    sub = p.add_subparsers(dest="command", required=True)
    m = sub.add_parser("measure", formatter_class=argparse.RawDescriptionHelpFormatter,
                       help="measure one Dataset: tables and one figure per region",
                       description="Per region and gene: the density of the gene's molecules by the distance from "
                                   "the region's outline, and a few numbers that sum it up.")
    m.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the full address of its Catalog, s3://<bucket>/<path>/catalog.yaml")
    m.add_argument("--catalog-dir", default=None, metavar="DIR", help=argparse.SUPPRESS)
    m.add_argument("--rois", required=True, action="append", metavar="FILE",
                   help="a GeoJSON file of regions in the Dataset's µm (a CartoScope ROI file, a Feature or a "
                        "FeatureCollection; holes and several parts are read). Repeat for more files")
    m.add_argument("--regions", default=None, metavar="NAME,NAME",
                   help="measure only these regions of the files (default: every region)")
    m.add_argument("--genes", default="", metavar="G,G", help="marker genes measured in every region")
    m.add_argument("--region-genes", action="append", default=[], metavar="NAME=G,G",
                   help="marker genes of one region; repeat per region")
    m.add_argument("--pool", action="store_true",
                   help="add one line for the marker genes of a region counted together (more molecules, so "
                        "steadier numbers on a platform that detects few)")
    m.add_argument("--control-genes", default="", metavar="G,G",
                   help="genes that do not belong to the regions; their line should be flat across the outline")
    m.add_argument("--mask-others", action="store_true",
                   help="leave the other regions of the ROI files out of the area and of the counts")
    m.add_argument("--mask", action="append", default=[], metavar="FILE",
                   help="a GeoJSON file of regions to leave out (neighbours that also express the gene); repeat")
    m.add_argument("--mask-margin", type=float, default=DEFAULTS["mask_margin_um"], metavar="UM",
                   help="widen every masked region by this many µm (default 0)")
    m.add_argument("--band", type=float, default=DEFAULTS["band_um"], metavar="UM",
                   help="width of a distance band in µm (default 5)")
    m.add_argument("--max-distance", type=float, default=DEFAULTS["max_distance_um"], metavar="UM",
                   help="how far outside the outline to measure, in µm: a whole number of bands (default 100)")
    m.add_argument("--inside-distance", type=float, default=None, metavar="UM",
                   help="how deep inside the bands of the table and the figure go (default: --max-distance). The "
                        "summary does not change with it: the densities inside and in the core use the whole region, "
                        "and the 90/50/10 %% places are read from --max-distance inside to --max-distance outside")
    m.add_argument("--background-from", type=float, default=None, metavar="UM",
                   help="the background is the density from this distance to --max-distance (default: 60 %% of "
                        "--max-distance)")
    m.add_argument("--near", type=float, default=DEFAULTS["near_um"], metavar="UM",
                   help="the strip just outside the outline whose density is reported (default 10)")
    m.add_argument("--pixel", type=float, default=0.0, metavar="UM",
                   help="the side of the platform's squares or bins in µm (2 for Visium HD); each molecule is "
                        "placed at random inside its square. Default 0: molecules have their own places")
    m.add_argument("--cell", type=float, default=DEFAULTS["cell_um"], metavar="UM",
                   help="the grid on which the areas are counted, in µm: at most half of --band (default 1; a "
                        "region larger than about 4 mm across gets 2 µm cells by itself, with a note)")
    m.add_argument("--tissue-cell", type=float, default=DEFAULTS["tissue_cell_um"], metavar="UM",
                   help="a square of this size without any molecule is not tissue and has no area (default 20; "
                        "0: everything is tissue)")
    m.add_argument("--value", choices=list(VALUES), default="relative",
                   help="y of the figure: relative (density / core density, default), excess (background taken "
                        "off first) or density (molecules per 100 µm2)")
    m.add_argument("--seed", type=int, default=0, help="the seed of the random places of --pixel (default 0)")
    m.add_argument("--no-plot", action="store_true", help="write the tables only")
    m.add_argument("--pdf", action="store_true", help="also write each profile figure as a PDF")
    m.add_argument("--font-size", type=float, default=None)
    m.add_argument("--dpi", type=int, default=300)
    m.add_argument("--name", default=None,
                   help="first part of the file names (default: the name of the numbered step, else spread)")
    m.add_argument("--out-dir", default="results/spread", metavar="DIR")
    m.add_argument("--work", default="work", metavar="DIR", help="working folder (punkst, the molecules read)")
    m.add_argument("--punkst", default=None, metavar="PATH", help="the punkst program (default: found or "
                                                                  "downloaded)")
    c = sub.add_parser("compare", formatter_class=argparse.RawDescriptionHelpFormatter,
                       help="several Datasets in one figure, from their band tables",
                       description="One figure per gene and region with one line per Dataset, and the summaries "
                                   "side by side. Regions and genes are matched by name, without regard to case.")
    c.add_argument("--table", action="append", required=True, metavar="LABEL=FILE",
                   help="the band table of one run of `measure` (<name>.bands.tsv) with the label of its "
                        "line, such as the platform; repeat per Dataset. The summary table beside it is read too")
    c.add_argument("--genes", default=None, metavar="G,G", help="the genes to draw (default: every marker gene)")
    c.add_argument("--regions", default=None, metavar="NAME,NAME", help="the regions to draw (default: every one)")
    c.add_argument("--value", choices=list(VALUES), default="relative",
                   help="y of the figure: relative (default), excess or density, as in `measure`")
    c.add_argument("--pdf", action="store_true", help="also write each figure as a PDF")
    c.add_argument("--font-size", type=float, default=None)
    c.add_argument("--dpi", type=int, default=300)
    c.add_argument("--name", default=None,
                   help="first part of the file names (default: the name of the numbered step, else platforms)")
    c.add_argument("--out-dir", default="results/spread", metavar="DIR")
    return p


def _list(text):
    return [s.strip() for s in str(text or "").split(",") if s.strip()]


def _safe(s):
    import re
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s)).strip("_") or "region"


def _read_regions(files):
    """[(title, polygons)] of ROI files, titles made unique."""
    from cartoagent_lite import region_counts as rc
    out, seen = [], {}
    for f in files:
        for title, feat in rc.read_roi_features(f):
            title = str(title or Path(f).stem)
            seen[title] = seen.get(title, 0) + 1
            if seen[title] > 1:
                title = f"{title} ({seen[title]})"
            try:
                out.append((title, polygons_of(feat["geometry"])))
            except BoundarySpreadError as e:
                raise BoundarySpreadError(f"Region '{title}' of {f}: {e}") from None
    return out


def file_tags(names):
    """The part of the file names that stands for each of `names`, in order: letters, digits, '.', '_' and '-'
    only, and never the same for two entries, whatever the case (a second one gets _2, a third _3)."""
    out, used = [], set()
    for n in names:
        base = _safe(n)
        tag, k = base, 1
        while tag.lower() in used:
            k += 1
            tag = f"{base}_{k}"
        used.add(tag.lower())
        out.append(tag)
    return out


def _pick(names, wanted, what):
    """The names (as written in the data) of the wanted ones, matched without regard to case."""
    low = {n.lower(): n for n in names}
    miss = [w for w in wanted if w.lower() not in low]
    if miss:
        raise BoundarySpreadError(f"No {what} named {miss[0]}; there are: {', '.join(map(str, names))}.")
    return [low[w.lower()] for w in wanted]


def _name(args, default):
    """--name, else, with --step, the name of the numbered folder (such as 03-xenium: two steps never write files
    of one name, even with the same step name), else the default."""
    if args.name:
        return args.name
    if getattr(args, "session_step", None) is not None:
        return _safe(Path(str(args.out_dir)).name)
    return default


def _run_measure(args):
    args.name = _name(args, "spread")
    from cartoagent_lite import composition as C
    from cartoagent_lite import molecules as M
    from cartoagent_lite import regions as R
    from cartoagent_lite.tables import write_tsv
    bg_from = args.background_from if args.background_from is not None else 0.6 * args.max_distance
    if not args.band <= bg_from < args.max_distance:
        raise BoundarySpreadError("--background-from must be at least one band and below --max-distance.")
    if args.pixel < 0 or args.cell <= 0 or args.tissue_cell < 0 or args.mask_margin < 0 or args.near <= 0:
        raise BoundarySpreadError("--pixel, --tissue-cell and --mask-margin must be 0 or more; --cell and --near "
                                  "above 0.")
    if args.pixel and args.band < args.pixel:
        raise BoundarySpreadError(f"--band ({args.band:g} µm) is narrower than the platform's squares "
                                  f"({args.pixel:g} µm); give a band at least that wide.")
    if args.cell > args.band / 2:
        raise BoundarySpreadError(f"--cell ({args.cell:g} µm) must be at most half of --band ({args.band:g} µm), "
                                  "or the areas of the bands cannot be counted.")
    edges = band_edges(args.band, args.max_distance, args.inside_distance)
    regions = _read_regions(args.rois)
    names = [n for n, _ in regions]
    chosen = _pick(names, _list(args.regions), "region") if args.regions else names
    per_region = {}
    for spec in args.region_genes:
        name, _, gl = spec.partition("=")
        if not _list(gl):
            raise BoundarySpreadError(f"--region-genes takes NAME=G,G, got '{spec}'.")
        per_region.setdefault(_pick(names, [name.strip()], "region")[0], []).extend(_list(gl))
    common, controls = _list(args.genes), _list(args.control_genes)
    if not common and not per_region:
        raise BoundarySpreadError("Give the marker genes with --genes or --region-genes.")
    extra_masks = [polys for _, polys in _read_regions(args.mask)] if args.mask else []
    by_name = dict(regions)
    for name in chosen:
        if parts_overlap(by_name[name]):
            raise BoundarySpreadError(f"The parts of region '{name}' overlap, so its outline is not the outline "
                                      "of its parts; merge them into one outline, or draw them apart.")
    catalog, dataset = C._open(args.dataset, args.catalog_dir)
    src = R.molecules_source(catalog)
    binary = M.reader(args.work, args.punkst)
    pad = args.max_distance + args.cell
    grids, notes = {}, []
    for name in chosen:
        grids[name], cell = make_grid(by_name[name], pad, args.cell, MAX_CELLS)
        if cell > args.band / 2:
            raise BoundarySpreadError(f"Region '{name}' is so large that its areas would be counted on cells of "
                                      f"{cell:g} µm, more than half of --band ({args.band:g} µm); give --band "
                                      f"{2 * cell:g} or more, or a smaller region.")
        if cell != args.cell:
            notes.append(f"{name}: the region is large, so the areas are counted on cells of {cell:g} µm (no edge "
                         f"narrower than about {cell:g} µm can be measured)")
    wanted = {g.lower() for g in common + controls + [g for gl in per_region.values() for g in gl]}
    log = Path(args.work) / "boundary_spread" / str(catalog.address.catalog_id) / f"{args.name}.read.log"
    counts, mol, n_rows = {}, {}, 0
    for box, members in merge_boxes([grids[n].box for n in chosen]):
        path = fetch_box(binary, src, catalog.address.catalog_id, args.work, tuple(round(v, 2) for v in box),
                         log=log)
        sub = {chosen[i]: grids[chosen[i]] for i in members}
        c_, m_, n_ = read_table(path, sub, wanted)
        counts.update(c_)
        mol.update(m_)
        n_rows += n_
    print(f"{n_rows:,} molecules read", flush=True)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / args.name
    opts = {"band": args.band, "max_distance": args.max_distance, "background_from": bg_from, "cell": args.cell,
            "tissue_cell": args.tissue_cell, "mask_margin": args.mask_margin, "pixel": args.pixel}
    bands, summary, paths, figures, measured = [], [], [], [], []
    formats = ("png", "pdf") if args.pdf else ("png",)
    tags = dict(zip(chosen, file_tags(chosen)))
    for name in chosen:
        have = {g.lower(): g for g in mol[name]}
        genes, lacking = [], []
        for g, role in [(g, "marker") for g in dict.fromkeys(common + per_region.get(name, []))] + \
                       [(g, "control") for g in dict.fromkeys(controls)]:
            if g.lower() in have:
                genes.append((have[g.lower()], role))
            else:
                lacking.append(g)
        if lacking:
            notes.append(f"{name}: no molecule of {', '.join(lacking)} near the region (not on the panel, or "
                         "spelled another way)")
        if args.pool and sum(r == "marker" for _, r in genes) > 1:
            genes.insert(sum(r == "marker" for _, r in genes), (POOLED, "pooled"))
        genes.append((ALL, "all"))
        masks = list(extra_masks) + ([by_name[n] for n in names if n != name] if args.mask_others else [])
        grid = grids[name]
        try:
            rows, summ, areas, valid, cell_d = measure_region(
                by_name[name], grid, counts[name], mol[name], genes, edges, args.near, bg_from, args.tissue_cell,
                masks, args.mask_margin, args.pixel, args.seed)
        except BoundarySpreadError as e:               # one region off the tissue: the others are still measured
            notes.append(f"{name}: not measured. {e}")
            print(f"{name}: not measured. {e}", flush=True)
            continue
        measured.append(name)
        if not args.pixel:
            xs = [mol[name][g][0] for g, r in genes if r == "marker"]
            step = lattice_step(np.concatenate(xs)) if xs else None
            if step:
                notes.append(f"{name}: the molecules sit on a lattice of about {step:g} µm; give that as --pixel")
        for r in rows:
            r.update(region=name)
        for s in summ:
            s.update(region=name, band_um=args.band, pixel_um=args.pixel)
        bands += rows
        summary += summ
        print(f"{name} ({areas.inside:,.0f} µm² in tissue; core = deeper than {-areas.core_limit:.1f} µm):")
        for s in summ:
            print("  " + summary_words(s))
        for words in tissue_steps(summ):
            notes.append(f"{name}: {words}")
        if not args.no_plot:
            tag = f"{stem}.{tags[name]}"
            t = pd.DataFrame(rows)
            lines = [(g, t[t["gene"] == g], role) for g, role in genes]
            left = lines_drawn(lines)[1]
            if left:
                notes.append(f"{name}: the figure draws {MAX_LINES} marker lines and leaves out "
                             f"{', '.join(left)} (they are in the tables)")
            paths += draw_lines(lines, tag, args.value, args.font_size, args.dpi, formats)
            cap = Path(f"{tag}.caption.md")
            cap.write_text(region_caption(name, summ, args.value, dict(opts, cell=grid.cell), dataset, len(masks),
                                          left), encoding="utf-8")
            paths += [str(cap)] + draw_map(by_name[name], grid, valid, cell_d, args.max_distance, bg_from, masks,
                                           f"{tag}.map", args.font_size)
            mcap = Path(f"{tag}.map.caption.md")
            mcap.write_text(map_caption(name, areas, opts, dataset, len(masks)), encoding="utf-8")
            paths.append(str(mcap))
            figures.append(name)
    if not measured:
        for n in notes:
            print(f"note: {n}", file=sys.stderr)
        raise BoundarySpreadError("No region could be measured (see the notes above): "
                                  + "; ".join(n for n in notes if "not measured" in n))
    bt = pd.DataFrame(bands)[BAND_COLS]
    stt = pd.DataFrame(summary)[SUMMARY_COLS]
    paths = [str(write_tsv(bt, f"{stem}.bands.tsv")),
             str(write_tsv(stt, f"{stem}.summary.tsv"))] + paths
    for n in notes:
        print(f"note: {n}", file=sys.stderr)
    lines = [f"dataset: {dataset}", f"molecule file: {src}",
             "molecules read with: " + (str(binary) if binary else "Python (no punkst could run)"),
             "region files: " + ", ".join(args.rois), "regions measured: " + ", ".join(measured)
             + ("; not measured: " + ", ".join(n for n in chosen if n not in measured)
                if len(measured) < len(chosen) else ""),
             "marker genes: " + (", ".join(common) or "none for every region")
             + "".join(f"; {r}: {', '.join(gl)}" for r, gl in per_region.items()),
             "marker genes counted together (--pool): " + ("yes" if args.pool else "no"),
             "control genes: " + (", ".join(controls) or "none"),
             "masked: " + ("; ".join((["the other regions of the files"] if args.mask_others else []) + args.mask)
                           or "nothing") + f", widened by {args.mask_margin:g} µm (--mask-margin)",
             f"bands: {args.band:g} µm (--band), from {edges[0]:g} to {edges[-1]:g} µm (--inside-distance, "
             "--max-distance)",
             f"background: {bg_from:g} to {args.max_distance:g} µm outside (--background-from)",
             f"near: 0 to {args.near:g} µm outside (--near)",
             "core: the half of a region's area that lies deepest",
             f"area grid: {args.cell:g} µm cells (--cell), each measured at one random point inside it; tissue: "
             f"a square of {args.tissue_cell:g} µm with a molecule of any gene (--tissue-cell)",
             f"pixel: {args.pixel:g} µm (--pixel; 0 = molecules have their own places), seed {args.seed}",
             f"densities: molecules per {PER:g} µm2", f"figure value: {args.value}",
             "figures: " + (", ".join(f"{n} ({args.name}.{tags[n]}.png)" for n in figures) or "none"),
             "notes: " + ("; ".join(notes) or "none"), "",
             "relative = density / core density. relative_excess = (density - background) / (core - background). "
             "outside_share = molecules above background from 0 to the background distance, as a share of those "
             "and the molecules above background inside. step_z = (core - background) / its standard error "
             f"from counting noise; the numbers of a step (near_ratio to edge_width_se) are left empty unless "
             f"step_z is at least {STEP_Z:g}. outside_width_um = those outside molecules, divided by "
             "the core level above background and by the length of the outline (the area of the first band "
             "outside / the band width). d90, d50, d10 = where relative_excess, made to fall steadily outward, "
             "passes 0.9, 0.5 and 0.1, read from narrow bands of about 1 µm (at least the grid cell and the "
             "pixel) from --max-distance inside to --max-distance outside, so they depend neither on --band nor "
             "on --inside-distance; edge_width_um = d10 - d90. edge_width_se and "
             "outside_share_se: how much the two numbers move when every count is drawn again as a Poisson "
             "count, 200 times (counting noise only, not the outline). The line of all molecules places the "
             "molecules of a grid cell at the cell's random point, not each at its own place. Distances are exact "
             f"within {NEAR_UM:g} µm of the outline; farther out they can be up to about two grid cells too far "
             "near curved or sharp parts of the outline, nearly always less than half a cell (the same for the "
             "areas and the molecules). The numbers "
             "describe; none is a test."]
    st = Path(f"{stem}.settings.txt")
    st.write_text("\n".join(lines) + "\n", encoding="utf-8")
    paths.append(str(st))
    for p_ in paths:
        print(p_)
    return 0


def compare_tables(tables):
    """One band table and one summary table from several runs: tables = [(label, band table path)]. Adds the
    column `dataset` (the label). The summary beside a band table (<..>.summary.tsv) is read when it is there."""
    bands, summ = [], []
    for label, path in tables:
        p = Path(path)
        if not p.is_file():
            raise BoundarySpreadError(f"The band table {path} is not there.")
        b = pd.read_csv(p, sep="\t", dtype=NAME_DTYPES)
        miss = [c for c in BAND_COLS if c not in b.columns]
        if miss:
            raise BoundarySpreadError(f"{path} is not a band table of this script: it has no column {miss[0]}.")
        b.insert(0, "dataset", label)
        bands.append(b)
        sp = Path(str(p).replace(".bands.tsv", ".summary.tsv"))
        if sp != p and sp.is_file():
            s = pd.read_csv(sp, sep="\t", dtype=NAME_DTYPES)
            miss = [c for c in COMPARE_SUMMARY_COLS if c not in s.columns]
            if miss:
                raise BoundarySpreadError(f"{sp} is not a summary table of this script: it has no column "
                                          f"{miss[0]}.")
            s.insert(0, "dataset", label)
            summ.append(s)
    return pd.concat(bands, ignore_index=True), (pd.concat(summ, ignore_index=True) if summ else pd.DataFrame())


def _run_compare(args):
    from cartoagent_lite.tables import write_tsv
    args.name = _name(args, "platforms")
    tables = []
    for spec in args.table:
        label, sep, path = spec.partition("=")
        if not sep or not label.strip() or not path.strip():
            raise BoundarySpreadError(f"--table takes LABEL=FILE, got '{spec}'.")
        tables.append((label.strip(), path.strip()))
    labels = [t[0] for t in tables]
    if len(set(labels)) != len(labels):
        raise BoundarySpreadError("Two tables have the same label; give each Dataset its own.")
    bands, summ = compare_tables(tables)
    bands["_r"], bands["_g"] = bands["region"].str.lower(), bands["gene"].str.lower()
    regions = [r.lower() for r in _list(args.regions)] or list(dict.fromkeys(bands["_r"]))
    genes = [g.lower() for g in _list(args.genes)] or list(dict.fromkeys(bands.loc[bands["role"] == "marker", "_g"]))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / args.name
    formats = ("png", "pdf") if args.pdf else ("png",)
    paths, kept, drawn, notes = [], [], 0, []
    pairs = []
    for r in regions:
        for g in genes:
            sel = bands[(bands["_r"] == r) & (bands["_g"] == g)]
            if len(sel):
                pairs.append((r, g, sel, f"{_safe(sel['region'].iloc[0])}.{_safe(sel['gene'].iloc[0])}"))
    for (r, g, sel, _), tag in zip(pairs, file_tags([p_[3] for p_ in pairs])):   # never two of one name
        lines = [(lab, sel[sel["dataset"] == lab], "marker") for lab in labels
                 if (sel["dataset"] == lab).any()]
        kept.append(sel)
        rname, gname = sel["region"].iloc[0], sel["gene"].iloc[0]
        tag = f"{stem}.{tag}"
        paths += draw_lines(lines, tag, args.value, args.font_size, args.dpi, formats)
        left = lines_drawn(lines)[1]
        if left:
            notes.append(f"{rname}, {gname}: the figure draws {MAX_LINES} Datasets and leaves out "
                         f"{', '.join(left)} (they are in the tables)")
        lacking = [lab for lab in labels if lab not in [x[0] for x in lines]]
        words = []
        if len(summ):
            ss = summ[(summ["region"].str.lower() == r) & (summ["gene"].str.lower() == g)]
            words = [_compare_words(row) for _, row in ss.iterrows()]
        cap = (f"**{gname} by the distance from the outline of {rname}, one line per Dataset.** x: the "
               "distance of a molecule to the nearest point of the region's outline; below 0 is inside. y: "
               + {"relative": "the density divided by the density in the core of the region, per Dataset",
                  "excess": "the density above background, divided by that of the core, per Dataset",
                  "density": f"molecules per {PER:g} µm²"}[args.value]
               + ". The dashed vertical line is the outline. Bands that hold less than 3 % of a region's area "
                 "are in the table and not drawn. Each Dataset has its own section and its own "
                 "outline of the region, so differences mix the platform, the sample and how the outline "
                 "was drawn.\n\n" + " ".join(words)
               + (f"\n\nNo line for {', '.join(lacking)}: the gene or the region is not in that table."
                  if lacking else "")
               + (f"\n\nNot drawn (at most {MAX_LINES} lines in one figure; they are in the tables): "
                  f"{', '.join(left)}." if left else "")
               + "\n\nTables: " + "; ".join(f"{a} = {b}" for a, b in tables) + ".\n")
        Path(f"{tag}.caption.md").write_text(cap, encoding="utf-8")
        paths.append(f"{tag}.caption.md")
        drawn += 1
    if not drawn:
        raise BoundarySpreadError("No table holds the genes and regions asked for.")
    allb = pd.concat(kept, ignore_index=True).drop(columns=["_r", "_g"])
    paths.insert(0, str(write_tsv(allb, f"{stem}.bands.tsv")))
    if len(summ):
        keep = summ[summ["region"].str.lower().isin(regions) & summ["gene"].str.lower().isin(genes)]
        paths.insert(1, str(write_tsv(keep, f"{stem}.summary.tsv")))
        show = keep[["dataset"] + [c for c in COMPARE_SUMMARY_COLS if c != "role"]]
        print(show.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    for n in notes:
        print(f"note: {n}", file=sys.stderr)
    for p_ in paths:
        print(p_)
    return 0


def _compare_words(row):
    """One sentence on one Dataset in the caption of compare."""
    head = f"{row['dataset']}: "
    if not np.isfinite(row["edge_width_um"]) and not np.isfinite(row["outside_share"]):
        return (head + f"no step to measure (core {_num(row['core_density'])} and background "
                f"{_num(row['background_density'])} molecules per {PER:g} µm²).")
    return (head + f"edge width {_num(row['edge_width_um'], '{:.1f}')} µm"
            + (f" (± {row['edge_width_se']:.1f})" if np.isfinite(row.get("edge_width_se", np.nan)) else "")
            + f", {_num(row['outside_share'] * 100, '{:.0f}')} % of the molecules above background outside, "
              f"core {_num(row['core_density'])} molecules per {PER:g} µm².")


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: boundary_spread.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    args = _parser().parse_args(argv)
    if args.command == "compare":
        try:
            return _run_compare(args)
        except BoundarySpreadError as e:
            sys.stdout.flush()
            print(f"error: {e}", file=sys.stderr)
            return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import composition as C
    from cartoagent_lite import dotplot as dp
    try:
        return _run_measure(args)
    except cartostore.StoreError as e:
        msg = str(e)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (BoundarySpreadError, C.CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, TilesError: one sentence each
        if type(e).__name__ not in ("PunkstError", "MoleculesError", "RegionsError", "TilesError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, {"measure": "How far marker genes spread beyond their region",
                                    "compare": "The spread of marker genes in several Datasets",
                                    None: "The spread of marker genes beyond their region"}))
