#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-03 (boundary_spread.py). Transform: author. Offline: made-up
#   regions and molecules with a known spread, and the toy Catalog with a stand-in for punkst
#   (tests/regions_toy.py).
"""cartoagent_lite.boundary_spread: the signed distance to an outline with a hole and with several parts, the
true areas of the distance bands, a known spread around a ring-shaped and a two-part region that must come back,
masks, a platform of squares, the script on a toy Dataset, numbered steps, and several runs in one figure.

Run: python3 tests/test_boundary_spread.py   (needs numpy, scipy, pandas and matplotlib)
"""

import contextlib
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)
os.environ["CARTOAGENT_LITE_INDEX"] = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import regions_toy as toy  # noqa: E402
from cartoagent_lite import boundary_spread as BS  # noqa: E402

TMP = tempfile.mkdtemp(prefix="boundary-spread-test-")
SCRIPT = os.path.join(REPO_ROOT, "cartoagent_lite", "boundary_spread.py")
R_OUT, R_HOLE, CX, CY = 150.0, 50.0, 300.0, 300.0          # the ring: centre, outer radius, radius of the hole
DISCS = ((200.0, 250.0, 60.0), (480.0, 250.0, 60.0))       # the two-part region: cx, cy, r
FIELD = (0.0, 0.0, 700.0, 600.0)


def circle(cx, cy, r, n=720):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    pts = np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])
    return np.vstack([pts, pts[:1]]).tolist()


RING = {"type": "Polygon", "coordinates": [circle(CX, CY, R_OUT), circle(CX, CY, R_HOLE)]}
TWO = {"type": "MultiPolygon", "coordinates": [[circle(*d)] for d in DISCS]}


def ring_distance(x, y):
    """The signed distance to the ring's outline, from its formula."""
    rho = np.hypot(x - CX, y - CY)
    return np.where(rho >= R_OUT, rho - R_OUT, np.where(rho <= R_HOLE, R_HOLE - rho,
                                                       -np.minimum(R_OUT - rho, rho - R_HOLE)))


def two_distance(x, y):
    d = [np.hypot(x - cx, y - cy) - r for cx, cy, r in DISCS]
    return np.minimum(*d)


def raises(fn, words):
    try:
        fn()
    except BS.BoundarySpreadError as e:
        assert words in str(e), str(e)
        return
    raise AssertionError(f"no stop with '{words}'")


def check_distance():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(FIELD[0], FIELD[2], 4000), rng.uniform(FIELD[1], FIELD[3], 4000)
    for geom, formula in ((RING, ring_distance), (TWO, two_distance)):
        polys = BS.polygons_of(geom)
        want = formula(x, y)
        exact = BS.signed_distance(polys, x, y, exact=True)
        assert np.abs(exact - want).max() < 0.01, np.abs(exact - want).max()   # a 720-corner circle is not a circle
        old = BS.BRUTE
        BS.BRUTE = 1                                   # the search through points placed along the outline
        try:
            fast = BS.signed_distance(polys, x, y)
        finally:
            BS.BRUTE = old
        assert np.abs(fast - exact).max() < 1e-6, np.abs(fast - exact).max()
    polys = BS.polygons_of(RING)
    assert BS.inside(polys, [CX + 100], [CY])[0] and not BS.inside(polys, [CX], [CY])[0]      # the hole is outside
    assert BS.signed_distance(polys, [CX], [CY])[0] > 49.9 and BS.signed_distance(polys, [CX + 100], [CY])[0] < -49.9
    raises(lambda: BS.polygons_of({"type": "LineString", "coordinates": [[0, 0], [1, 1]]}), "Polygon")
    raises(lambda: BS.polygons_of({"type": "Polygon", "coordinates": [[[0, 0], [1, 1]]]}), "fewer than three")
    # corners all in one place: a sentence, not a ZeroDivisionError
    raises(lambda: BS.polygons_of({"type": "Polygon", "coordinates": [[[1, 2], [1, 2], [1, 2], [1, 2]]]}),
           "all in one place")


def check_grid_distance():
    """With a grid, far points take the distance transform: exact within NEAR_UM of the outline, at most about a
    cell off farther out; the sweep of grid_inside agrees with the inside test."""
    rng = np.random.default_rng(2)
    for geom, formula in ((RING, ring_distance), (TWO, two_distance)):
        polys = BS.polygons_of(geom)
        grid, _ = BS.make_grid(polys, 101.0, 1.0)
        X, Y = grid.centres()
        assert (BS.grid_inside(polys, grid).ravel() == BS.inside(polys, X, Y)).mean() > 0.9999
        x = rng.uniform(grid.box[0], grid.box[2], 200000)
        y = rng.uniform(grid.box[1], grid.box[3], 200000)
        got, want = BS.Outline(polys, grid).signed(x, y), formula(x, y)
        near = np.abs(want) <= BS.NEAR_UM - 1
        assert np.abs(got - want)[near].max() < 0.01, np.abs(got - want)[near].max()
        assert np.abs(got - want).max() < 2.0 and np.quantile(np.abs(got - want), 0.999) < 0.5
        assert (np.sign(got) == np.sign(want))[np.abs(want) > 0.01].all()   # a 720-corner circle: not a circle
    # parts that overlap are found (their union's outline is not theirs); parts that touch or lie apart are not
    a = [[100, 100], [300, 100], [300, 300], [100, 300], [100, 100]]

    def two(b):
        return BS.polygons_of({"type": "MultiPolygon", "coordinates": [[a], [b]]})
    assert BS.parts_overlap(two([[250, 150], [450, 150], [450, 350], [250, 350], [250, 150]]))
    assert BS.parts_overlap(BS.polygons_of({"type": "MultiPolygon", "coordinates": [
        [[[0, 40], [100, 40], [100, 60], [0, 60], [0, 40]]], [[[40, 0], [60, 0], [60, 100], [40, 100], [40, 0]]]]}))
    assert not BS.parts_overlap(two([[300, 100], [500, 100], [500, 300], [300, 300], [300, 100]]))
    assert not BS.parts_overlap(two([[600, 100], [700, 100], [700, 300], [600, 300], [600, 100]]))
    assert not BS.parts_overlap(BS.polygons_of(TWO)) and not BS.parts_overlap(BS.polygons_of(RING))


def check_speed():
    """A compact region of 2 mm and a round one of 3 mm took minutes with the earlier search (points deep inside
    are almost equally far from many outline points); now seconds."""
    rng = np.random.default_rng(1)
    for geom in ({"type": "Polygon", "coordinates": [[[1000, 1000], [3000, 1000], [3000, 3000], [1000, 3000],
                                                       [1000, 1000]]]},
                 {"type": "Polygon", "coordinates": [circle(1700, 1700, 1500, n=4000)]}):
        polys = BS.polygons_of(geom)
        t0 = time.time()
        grid, _ = BS.make_grid(polys, 101.0, 1.0)
        x0, y0, x1, y1 = grid.box
        x, y = rng.uniform(x0, x1, 300000), rng.uniform(y0, y1, 300000)
        idx, ok = grid.index(x, y)
        counts = np.bincount(idx[ok], minlength=grid.nx * grid.ny).astype(float)
        BS.measure_region(polys, grid, counts, {"Mk": (x, y, np.ones(len(x)))}, [("Mk", "marker"), (BS.ALL, "all")],
                          BS.band_edges(5.0, 100.0), 10.0, 60.0)
        took = time.time() - t0
        assert took < 90, took                         # about 1 and 10 s on a laptop; minutes before


def check_coarse_grid():
    """Cells of 2 or 4 µm (a large region, or --cell): each cell is measured at one random point, so the band
    areas stay right, the density inside stays flat, and a sharp step stays about one cell wide."""
    sq = [[1000.3, 1000.7], [1600.3, 1000.7], [1600.3, 1600.7], [1000.3, 1600.7], [1000.3, 1000.7]]
    polys = BS.polygons_of({"type": "Polygon", "coordinates": [sq]})
    rng = np.random.default_rng(1)
    x, y = rng.uniform(1000.3, 1600.3, 400000), rng.uniform(1000.7, 1600.7, 400000)
    for cell, band in ((2.0, 5.0), (4.0, 10.0)):
        grid, _ = BS.make_grid(polys, 100 + cell, cell)
        idx, ok = grid.index(x, y)
        counts = np.bincount(idx[ok], minlength=grid.nx * grid.ny).astype(float)
        rows, summ, *_ = BS.measure_region(polys, grid, counts, {"Mk": (x, y, np.ones(len(x)))}, [("Mk", "marker")],
                                           BS.band_edges(band, 100.0), 10.0, 60.0)
        assert len(rows) == len(BS.band_edges(band, 100.0)) - 1             # no band goes missing
        for r in rows:
            a, b = r["d_start"], r["d_end"]
            if -30 <= a < 30:
                true = ((600 + 2 * b) ** 2 - (600 + 2 * a) ** 2 if b <= 0
                        else 4 * 600 * (b - a) + math.pi * (b * b - a * a))
                assert abs(r["area_um2"] / true - 1) < 0.03, (cell, r["band"], r["area_um2"] / true)
                if b <= 0:
                    assert abs(r["density"] / (400000 / 360000 * 100) - 1) < 0.05, (cell, r["band"], r["density"])
        assert 0 < summ[0]["edge_width_um"] <= 1.2 * cell, (cell, summ[0]["edge_width_um"])
    # --max-distance must be a whole number of bands: the bands, the background and the words end at one place
    raises(lambda: BS.band_edges(40.0, 100.0), "whole number of bands")
    assert BS.band_edges(4.0, 60.0)[-1] == 60


def check_no_step():
    """A gene spread evenly gets no numbers of a step, whatever counting noise does to its core and background;
    a gene lower inside is called that; a line of all molecules that steps is said."""
    sq = {"type": "Polygon", "coordinates": [[[200, 200], [400, 200], [400, 400], [200, 400], [200, 200]]]}
    for seed in range(6):
        rng = np.random.default_rng(seed)
        x, y = rng.uniform(0, 700, 30000), rng.uniform(0, 600, 30000)
        _, summ, _ = measure(sq, x, y, band=5.0, top=60.0, bg_from=36.0)
        s = summ["Mk"]
        assert abs(s["step_z"]) < BS.STEP_Z and not np.isfinite(s["edge_width_um"]), (seed, s["step_z"])
        assert not np.isfinite(s["outside_share"]) and "no clear step" in BS.summary_words(s)
    rng = np.random.default_rng(7)
    x, y = rng.uniform(0, 700, 60000), rng.uniform(0, 600, 60000)
    keep = ~((x > 200) & (x < 400) & (y > 200) & (y < 400)) | (rng.random(len(x)) < 0.1)
    _, summ, _ = measure(sq, x[keep], y[keep], band=5.0, top=60.0, bg_from=36.0)
    assert summ["Mk"]["step_z"] <= -BS.STEP_Z and "lower inside the region" in BS.summary_words(summ["Mk"])
    assert "no tissue that counts in the background" in BS.summary_words(dict(summ["Mk"], background_density=np.nan))
    words = BS.tissue_steps([dict(summ[BS.ALL], role="all"), dict(summ["Mk"], role="control")])
    assert len(words) == 2 and all("lower inside the region" in w for w in words), words
    x, y, _ = spread_molecules(RING, 4.0)
    _, summ, _ = measure(RING, x, y)
    assert "also step down" in BS.tissue_steps([summ[BS.ALL]])[0]          # here all molecules are the marker's


def check_inside_distance():
    """--inside-distance limits the bands of the table, not the summary."""
    x, y, _ = spread_molecules(RING, 6.0)
    full = measure(RING, x, y, band=5.0)[1]["Mk"]
    for depth in (10.0, 15.0, 30.0):
        bands, summ, _ = measure(RING, x, y, band=5.0, inside=depth)
        s = summ["Mk"]
        assert bands["d_start"].min() == -depth
        for k in ("d90_um", "d50_um", "d10_um", "edge_width_um", "edge_width_se", "outside_share", "core_density"):
            assert s[k] == full[k], (depth, k, s[k], full[k])


def check_figures():
    """At most MAX_LINES marker lines, the others said; the check map of a long thin region stays small; file
    names never the same for two regions."""
    t = pd.DataFrame({"d_mid": [-2.5, 2.5], "d_end": [0.0, 5.0], "area_um2": [100.0, 100.0],
                      "relative": [1.0, 0.1]})
    lines = [(f"G{i}", t, "marker") for i in range(12)] + [(BS.POOLED, t, "pooled"), ("Ctl", t, "control"),
                                                          (BS.ALL, t, "all")]
    drawn, left = BS.lines_drawn(lines)
    assert left == ["G10", "G11"] and [x[0] for x in drawn][-3:] == [BS.POOLED, "Ctl", BS.ALL] and len(drawn) == 13
    opts = {"band": 5, "background_from": 60, "max_distance": 100, "cell": 1, "mask_margin": 0, "pixel": 0}
    s = {"gene": "G0", "role": "marker", "core_density": 1.0, "background_density": 0.1, "outside_share": 0.1,
         "edge_width_um": 3.0, "edge_width_se": 0.5, "d50_um": 0.0, "step_z": 20.0, "contrast": 10.0}
    cap = BS.region_caption("r", [s], "relative", opts, "s3://x/catalog.yaml", 0, left)
    assert "Not drawn (at most 10 marker lines" in cap and "G10, G11" in cap
    polys = BS.polygons_of({"type": "Polygon", "coordinates": [[[0, 0], [50, 0], [50, 15000], [0, 15000], [0, 0]]]})
    grid, _ = BS.make_grid(polys, 101.0, 4.0)
    valid = np.ones(grid.nx * grid.ny, dtype=bool)
    X, Y = grid.centres()
    cell_d = BS.signed_distance(polys, X, Y)
    path = BS.draw_map(polys, grid, valid, cell_d, 100.0, 60.0, [], os.path.join(TMP, "tall.map"))[0]
    with open(path, "rb") as fh:
        w, h = struct.unpack(">II", fh.read(24)[16:24])
    assert h <= BS.MAP_MAX_MM / 25.4 * 200 + 5 and w < h, (w, h)
    assert BS.file_tags(["CA 1/pyr", "CA 3 é", "CA 1/pyr (2)", "CA_1_pyr", "ca_1_pyr", "ü"]) == [
        "CA_1_pyr", "CA_3", "CA_1_pyr_2", "CA_1_pyr_3", "ca_1_pyr_4", "region"]


def check_band_areas():
    edges = BS.band_edges(5.0, 40.0)
    assert edges[0] == -40 and edges[-1] == 40 and 0.0 in edges and len(edges) == 17
    for geom, area in ((RING, lambda a, b: math.pi * ((R_OUT + b) ** 2 - (R_OUT + a) ** 2)
                        + math.pi * ((R_HOLE - a) ** 2 - (R_HOLE - b) ** 2)),
                       (TWO, lambda a, b: sum(math.pi * ((r + b) ** 2 - (r + a) ** 2) for _, _, r in DISCS))):
        polys = BS.polygons_of(geom)
        grid, cell = BS.make_grid(polys, 41.0, 1.0)
        X, Y = grid.centres()
        d = BS.signed_distance(polys, X, Y)
        A = BS.region_areas(d, cell ** 2, edges, 10.0, 25.0)
        for i in range(len(edges) - 1):
            a, b = edges[i], edges[i + 1]
            if geom is TWO and a < -60:
                continue
            want = area(a, b)
            # 1 µm cells: a thin band of a small disc holds few cells
            assert abs(A.band[i] - want) / want < (0.01 if want > 5000 else 0.03), (a, b, A.band[i], want)
        inside = math.pi * (R_OUT ** 2 - R_HOLE ** 2) if geom is RING else sum(math.pi * r * r for _, _, r in DISCS)
        assert abs(A.inside - inside) / inside < 0.005 and abs(A.core - inside / 2) / inside < 0.01
        assert abs(A.near - area(0, 10)) / area(0, 10) < 0.01 and abs(A.outside - area(0, 25)) / area(0, 25) < 0.01
        assert abs(A.background - area(25, 40)) / area(25, 40) < 0.01
    big, cell = BS.make_grid(BS.polygons_of(RING), 41.0, 1.0, max_cells=50_000)       # a large region: larger cells
    assert cell == 2.0 and big.nx * big.ny <= 50_000
    assert [m for _, m in BS.merge_boxes([(0, 0, 10, 10), (50, 50, 60, 60), (5, 5, 20, 20)])] == [[0, 2], [1]]
    raises(lambda: BS.band_edges(0, 10), "--band must be above 0")


def spread_molecules(geom, sigma, n=60000, n_bg=40000, seed=3):
    """Molecules of a marker gene: n placed evenly in the region and moved by a normal step of `sigma` µm in x and
    in y; n_bg placed evenly over the field (the background). Returns (x, y, is background)."""
    rng = np.random.default_rng(seed)
    polys = BS.polygons_of(geom)
    x0, y0, x1, y1 = BS.bounds_of(polys)
    xs, ys = np.zeros(0), np.zeros(0)
    while len(xs) < n:
        x, y = rng.uniform(x0, x1, 4 * n), rng.uniform(y0, y1, 4 * n)
        k = BS.inside(polys, x, y)
        xs, ys = np.concatenate([xs, x[k]]), np.concatenate([ys, y[k]])
    xs, ys = xs[:n] + rng.normal(0, sigma, n), ys[:n] + rng.normal(0, sigma, n)
    bx, by = rng.uniform(FIELD[0], FIELD[2], n_bg), rng.uniform(FIELD[1], FIELD[3], n_bg)
    return np.concatenate([xs, bx]), np.concatenate([ys, by]), np.arange(n + n_bg) >= n


def measure(geom, x, y, pixel=0.0, masks=(), band=4.0, top=100.0, bg_from=60.0, inside=None):
    polys = BS.polygons_of(geom)
    grid, _ = BS.make_grid(polys, top + 1, 1.0)
    idx, ok = grid.index(x, y)
    counts = np.bincount(idx[ok], minlength=grid.nx * grid.ny).astype(float)
    mol = {"Mk": (x[ok], y[ok], np.ones(int(ok.sum())))}
    edges = BS.band_edges(band, top, inside)
    genes = [("Mk", "marker"), (BS.ALL, "all")]
    bands, summ, areas, valid, cell_d = BS.measure_region(polys, grid, counts, mol, genes, edges, 10.0, bg_from,
                                                          0.0, masks, 0.0, pixel)
    return pd.DataFrame(bands), {s["gene"]: s for s in summ}, areas


def check_known_spread():
    """A step blurred by a normal step of sigma falls from 90 % to 10 % over 2.563 sigma, passes half at the
    outline, and leaves sigma / sqrt(2 pi) of full-density width outside."""
    widths = {}
    for geom in (RING, TWO):
        for sigma in (4.0, 8.0):
            x, y, is_bg = spread_molecules(geom, sigma)
            bands, summ, areas = measure(geom, x, y)
            s = summ["Mk"]
            assert abs(s["edge_width_um"] - 2.563 * sigma) < 0.15 * 2.563 * sigma, (sigma, s["edge_width_um"])
            assert abs(s["d50_um"]) < 1.5, s["d50_um"]
            assert abs(s["outside_width_um"] - sigma / math.sqrt(2 * math.pi)) < 0.5, s["outside_width_um"]
            d = BS.signed_distance(BS.polygons_of(geom), x[~is_bg], y[~is_bg])           # where the marker's own went
            truth = ((d >= 0) & (d < 60)).sum() / (d < 60).sum()
            assert abs(s["outside_share"] - truth) < 0.02, (s["outside_share"], truth)
            assert s["outside_share_raw"] > s["outside_share"]             # the background counts there
            bg = 40000 / (700 * 600) * BS.PER
            assert abs(s["background_density"] - bg) / bg < 0.1
            assert abs(s["near_ratio"] - 0.5 * 0.4) < 0.25 and s["contrast"] > 5
            widths[(id(geom), sigma)] = s["edge_width_um"]
            a = summ[BS.ALL]                                # all molecules = the same molecules here
            assert abs(a["core_density"] - s["core_density"]) / s["core_density"] < 0.02
    assert widths[(id(RING), 8.0)] > 1.6 * widths[(id(RING), 4.0)]
    # the standard errors from counting noise: small with many molecules, larger with few
    x, y, _ = spread_molecules(RING, 8.0)
    many = measure(RING, x, y)[1]["Mk"]
    x, y, _ = spread_molecules(RING, 8.0, n=1500, n_bg=1000)
    few = measure(RING, x, y)[1]["Mk"]
    assert 0 < many["edge_width_se"] < 1.5 < few["edge_width_se"], (many["edge_width_se"], few["edge_width_se"])
    assert 0 < many["outside_share_se"] < few["outside_share_se"] < 0.1
    assert abs(few["edge_width_um"] - 2.563 * 8) < 4 * few["edge_width_se"]
    assert "(± " in BS.summary_words(many)
    # a gene spread evenly: no step, so the numbers of a step are not given
    rng = np.random.default_rng(5)
    x, y = rng.uniform(0, 700, 50000), rng.uniform(0, 600, 50000)
    bands, summ, _ = measure(RING, x, y)
    flat = bands[(bands.gene == "Mk") & (bands.d_mid.abs() < 40)]
    assert (flat["relative"] - 1).abs().max() < 0.25 and abs(summ["Mk"]["contrast"] - 1) < 0.1
    assert np.allclose(BS.falling([3, 1, 2, 0], [1, 1, 1, 1]), [3, 1.5, 1.5, 0])
    assert BS.crossing(np.array([0.0, 10.0]), np.array([1.0, 0.0]), 0.5) == 5.0
    assert math.isnan(BS.crossing(np.array([0.0, 10.0]), np.array([0.4, 0.0]), 0.5))


def check_masks_and_squares():
    x, y, _ = spread_molecules(RING, 6.0)
    _, base, areas0 = measure(RING, x, y)
    # a neighbour 15 to 50 µm from the ring that holds the same gene
    rng = np.random.default_rng(9)
    nb = {"type": "Polygon", "coordinates": [[[465, 200], [500, 200], [500, 400], [465, 400], [465, 200]]]}
    nx_, ny_ = rng.uniform(465, 500, 30000), rng.uniform(200, 400, 30000)
    x2, y2 = np.concatenate([x, nx_]), np.concatenate([y, ny_])
    _, raised, _ = measure(RING, x2, y2)
    assert raised["Mk"]["outside_share"] > base["Mk"]["outside_share"] + 0.05
    _, masked, areas1 = measure(RING, x2, y2, masks=[BS.polygons_of(nb)])
    assert abs(masked["Mk"]["outside_share"] - base["Mk"]["outside_share"]) < 0.02
    assert areas1.outside < areas0.outside and areas1.inside == areas0.inside
    grid, _ = BS.make_grid(BS.polygons_of(RING), 101, 1.0)
    m0 = BS.masked_cells(grid, [BS.polygons_of(nb)]).sum()
    m5 = BS.masked_cells(grid, [BS.polygons_of(nb)], 5.0).sum()
    box_in_grid = 35 * 200
    assert abs(m0 - box_in_grid) / box_in_grid < 0.02 and m5 > m0
    # tissue: squares without any molecule have no area
    counts = np.zeros(grid.nx * grid.ny)
    X, Y = grid.centres()
    counts[(X < CX) & (np.arange(len(X)) % 7 == 0)] = 1
    t = BS.tissue_cells(counts, grid, 20.0)
    assert 0.45 < t.mean() < 0.56 and BS.tissue_cells(counts, grid, 0).all()
    # a platform of 2 µm squares: every molecule at the centre of its square
    xs, ys = np.floor(x / 2) * 2 + 1, np.floor(y / 2) * 2 + 1
    assert BS.lattice_step(xs) == 2.0 and BS.lattice_step(x) is None
    _, sq, _ = measure(RING, xs, ys, pixel=2.0)
    assert abs(sq["Mk"]["edge_width_um"] - base["Mk"]["edge_width_um"]) < 0.2 * base["Mk"]["edge_width_um"]
    assert abs(sq["Mk"]["outside_share"] - base["Mk"]["outside_share"]) < 0.02


def write_table(path, sigma, seed):
    """A molecule table as punkst writes it: the marker MkA around the ring, MkB around the two discs, the control
    Ctl spread evenly."""
    rng = np.random.default_rng(seed)
    rows = []
    for gene, geom in (("MkA", RING), ("MkB", TWO)):
        x, y, _ = spread_molecules(geom, sigma, n=20000, n_bg=6000, seed=seed)
        rows += [(a, b, gene) for a, b in zip(x, y)]
    rows += [(a, b, "Ctl") for a, b in zip(rng.uniform(0, 700, 20000), rng.uniform(0, 600, 20000))]
    with open(path, "w") as fh:
        fh.write("#x\ty\tgene\tcount\n")
        for a, b, g in rows:
            if FIELD[0] <= a <= FIELD[2] and FIELD[1] <= b <= FIELD[3]:
                fh.write(f"{a:.2f}\t{b:.2f}\t{g}\t1\n")
    return path


def run(argv, **env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = BS.main(argv)
            except SystemExit as e:
                code = e.code
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return code, out.getvalue(), err.getvalue()


def stops(argv, words, **env):
    code, _, err = run(argv, **env)
    lines = [ln for ln in err.splitlines() if ln.startswith("error: ")]
    assert code == 2 and len(lines) == 1 and words in lines[0], (code, err)


def check_script():
    punkst = toy.stand_in(TMP)
    rois = os.path.join(TMP, "rois.geojson")
    with open(rois, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"title": "ring"}, "geometry": RING},
            {"type": "Feature", "properties": {"title": "discs"}, "geometry": TWO}]}, fh)
    tables = {}
    for label, sigma in (("sharp", 3.0), ("blurred", 9.0)):
        src = write_table(os.path.join(TMP, f"{label}.tsv"), sigma, seed=11)
        out_dir, work = os.path.join(TMP, label), os.path.join(TMP, f"work-{label}")
        common = ["measure", "--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--rois", rois, "--work", work,
                  "--punkst", punkst, "--out-dir", out_dir]
        plog = os.path.join(TMP, f"{label}.punkst.log")
        code, out, err = run(common + ["--region-genes", "ring=mka", "--region-genes", "discs=MkB",
                                       "--control-genes", "Ctl", "--max-distance", "60", "--band", "4"],
                             FAKE_PUNKST_SOURCE=src, FAKE_PUNKST_LOG=plog)
        assert code == 0, err
        calls = [ln.split() for ln in open(plog).read().splitlines() if ln.startswith("export-pmtiles")]
        assert len(calls) == 1 and "--xmin" in calls[0], calls            # the two regions overlap: one box is read
        assert float(calls[0][calls[0].index("--xmin") + 1]) > 50       # only the box around the regions
        s = pd.read_csv(os.path.join(out_dir, "spread.summary.tsv"), sep="\t")
        b = pd.read_csv(os.path.join(out_dir, "spread.bands.tsv"), sep="\t")
        assert list(s.columns) == BS.SUMMARY_COLS and list(b.columns) == BS.BAND_COLS
        assert set(zip(s.region, s.gene, s.role)) == {
            ("ring", "MkA", "marker"), ("ring", "Ctl", "control"), ("ring", BS.ALL, "all"),
            ("discs", "MkB", "marker"), ("discs", "Ctl", "control"), ("discs", BS.ALL, "all")}
        for region, gene in (("ring", "MkA"), ("discs", "MkB")):
            r = s[(s.region == region) & (s.gene == gene)].iloc[0]
            assert abs(r["edge_width_um"] - 2.563 * sigma) < 0.3 * 2.563 * sigma, (label, region, r["edge_width_um"])
            assert r["band_um"] == 4 and r["pixel_um"] == 0
        ctl = s[(s.region == "ring") & (s.gene == "Ctl")].iloc[0]
        assert abs(ctl["contrast"] - 1) < 0.2
        one = b[(b.region == "ring") & (b.gene == "MkA")]
        assert len(one) == 28 and one["d_start"].min() == -52 and one["d_end"].max() == 60   # the ring is 50 deep
        assert one["band"].iloc[0] == "-52 to -48" and (one["area_um2"] > 0).all()
        for f in ("spread.ring.png", "spread.ring.caption.md", "spread.ring.map.png",
                  "spread.ring.map.caption.md", "spread.discs.png", "spread.settings.txt"):
            assert os.path.getsize(os.path.join(out_dir, f)) > 0 and os.path.join(out_dir, f) in out, f
        assert not os.path.exists(os.path.join(out_dir, "spread.ring.pdf"))
        cap = open(os.path.join(out_dir, "spread.ring.caption.md")).read()
        for words in ("true area of that band around the whole region", "below 0 is inside", "none is a test",
                      f"Dataset: {toy.ADDR}", "MkA: core"):
            assert words in cap, words
        st = open(os.path.join(out_dir, "spread.settings.txt")).read()
        for words in ("bands: 4 µm (--band), from -60 to 60 µm", "background: 36 to 60 µm outside",
                      "ring: mka", "control genes: Ctl", "edge_width_um = d10 - d90"):
            assert words in st, words
        assert "ring (" in out and "edge width" in out and "molecules read" in out
        tables[label] = os.path.join(out_dir, "spread.bands.tsv")
        if label == "sharp":
            code, out2, err = run(common + ["--genes", "MkA,NotThere,Ctl", "--regions", "ring", "--mask-others",
                                            "--pool",
                                            "--no-plot", "--name", "m", "--max-distance", "60"],
                                  FAKE_PUNKST_SOURCE=src, FAKE_PUNKST_LOG=plog)
            assert code == 0 and "read earlier" not in out2, err          # another box: read again
            assert "no molecule of NotThere near the region" in err
            m = pd.read_csv(os.path.join(out_dir, "m.summary.tsv"), sep="\t")
            assert set(m.region) == {"ring"} and not os.path.exists(os.path.join(out_dir, "m.ring.png"))
            assert list(m.gene) == ["MkA", "Ctl", BS.POOLED, BS.ALL] and list(m.role)[2] == "pooled"
            assert m.inside_count[2] == m.inside_count[0] + m.inside_count[1]
            code, out3, _ = run(common + ["--genes", "MkA", "--regions", "ring", "--no-plot", "--max-distance", "60"],
                                FAKE_PUNKST_SOURCE=src)
            assert code == 0 and "read earlier" in out3                   # the same box is not read twice
            stops(common + ["--genes", "MkA", "--regions", "nowhere"], "No region named nowhere")
            stops(common, "Give the marker genes")
            stops(common + ["--genes", "MkA", "--pixel", "8"], "narrower than the platform's squares")
            stops(common + ["--genes", "MkA", "--background-from", "200"], "--background-from must be")
            stops(common + ["--region-genes", "ring"], "--region-genes takes NAME=G,G")
            stops(common + ["--genes", "MkA", "--cell", "10"], "--cell (10 µm) must be at most half of --band")
            stops(common + ["--genes", "MkA", "--band", "40"], "whole number of bands")
            # a region off the tissue is left out with a note; the others are measured
            far = os.path.join(TMP, "far.geojson")
            with open(far, "w") as fh:
                json.dump({"type": "FeatureCollection", "features": [
                    {"type": "Feature", "properties": {"title": "ring"}, "geometry": RING},
                    {"type": "Feature", "properties": {"title": "Ring"}, "geometry": TWO},
                    {"type": "Feature", "properties": {"title": "far"}, "geometry": {"type": "Polygon", "coordinates": [
                        [[5000, 5000], [5100, 5000], [5100, 5100], [5000, 5100], [5000, 5000]]]}}]}, fh)
            far_common = [a if a != rois else far for a in common]
            code, out4, err4 = run(far_common + ["--genes", "MkA", "--control-genes", "Ctl", "--name", "f",
                                                 "--max-distance", "60"], FAKE_PUNKST_SOURCE=src)
            assert code == 0 and "far: not measured. No part of the region lies in tissue" in err4, err4
            f = pd.read_csv(os.path.join(out_dir, "f.summary.tsv"), sep="\t")
            assert set(f.region) == {"ring", "Ring"}
            assert "not measured: far" in open(os.path.join(out_dir, "f.settings.txt")).read()
            # two regions whose names differ only in case get two sets of files
            assert os.path.isfile(os.path.join(out_dir, "f.ring.png")) and os.path.isfile(
                os.path.join(out_dir, "f.Ring_2.png"))
            cap = open(os.path.join(out_dir, "f.ring.caption.md")).read()
            assert "All molecules together also step down" in cap and "All molecules together" in err4
            stops(far_common + ["--genes", "MkA", "--regions", "far", "--max-distance", "60"],
                  "No region could be measured")
            # parts that overlap: a stop that names the region
            ov = os.path.join(TMP, "overlap.geojson")
            with open(ov, "w") as fh:
                json.dump({"type": "Feature", "properties": {"title": "two squares"}, "geometry": {
                    "type": "MultiPolygon", "coordinates": [
                        [[[100, 100], [300, 100], [300, 300], [100, 300], [100, 100]]],
                        [[[250, 150], [450, 150], [450, 350], [250, 350], [250, 150]]]]}}, fh)
            stops([a if a != rois else ov for a in common] + ["--genes", "MkA"],
                  "The parts of region 'two squares' overlap")
    # numbered steps and the log, as every lite script
    res = os.path.join(TMP, "results")
    r = subprocess.run([sys.executable, SCRIPT, "measure", "--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--rois",
                        rois, "--genes", "MkA", "--regions", "ring", "--work", os.path.join(TMP, "work-sharp"),
                        "--punkst", punkst, "--max-distance", "60", "--out-dir", res, "--step", "ring-mka", "--title",
                        "MkA around the ring"], capture_output=True, text=True,
                       env=dict(os.environ, FAKE_PUNKST_SOURCE=os.path.join(TMP, "sharp.tsv"),
                                PYTHONDONTWRITEBYTECODE="1"))
    assert r.returncode == 0, r.stderr
    assert os.path.isfile(os.path.join(res, "01-ring-mka", "01-ring-mka.ring.png"))  # files named after the folder
    entry = json.loads(open(os.path.join(res, "results.log.jsonl")).read().splitlines()[-1])
    assert entry["title"] == "MkA around the ring" and entry["step"] == 1
    assert {"figure", "table", "caption"} <= {f["kind"] for f in entry["files"]}
    # the same step name again, and --step with no name: never two files of one name in two folders
    for step in (["--step", "ring-mka"], ["--step"]):
        r = subprocess.run([sys.executable, SCRIPT, "measure", "--dataset", toy.ADDR, "--catalog-dir", toy.TOY,
                            "--rois", rois, "--genes", "MkA", "--regions", "ring", "--work",
                            os.path.join(TMP, "work-sharp"), "--punkst", punkst, "--max-distance", "60", "--no-plot",
                            "--out-dir", res] + step, capture_output=True, text=True,
                           env=dict(os.environ, FAKE_PUNKST_SOURCE=os.path.join(TMP, "sharp.tsv"),
                                    PYTHONDONTWRITEBYTECODE="1"))
        assert r.returncode == 0, r.stderr
    names = [f for d in sorted(os.listdir(res)) if os.path.isdir(os.path.join(res, d))
             for f in os.listdir(os.path.join(res, d))]
    assert len(names) == len(set(names)) and "02-ring-mka.bands.tsv" in names, sorted(names)
    assert "03-boundary-spread-measure.bands.tsv" in names, sorted(names)
    return tables


def check_compare(tables):
    out_dir = os.path.join(TMP, "compare")
    args = ["compare", "--table", f"Sharp platform={tables['sharp']}", "--table",
            f"Blurred platform={tables['blurred']}", "--out-dir", out_dir]
    code, out, err = run(args)
    assert code == 0, err
    for f in ("platforms.bands.tsv", "platforms.summary.tsv", "platforms.ring.MkA.png",
              "platforms.ring.MkA.caption.md", "platforms.discs.MkB.png"):
        assert os.path.getsize(os.path.join(out_dir, f)) > 0, f
    assert not os.path.exists(os.path.join(out_dir, "platforms.ring.Ctl.png"))     # markers by default
    s = pd.read_csv(os.path.join(out_dir, "platforms.summary.tsv"), sep="\t")
    w = s[(s.region == "ring") & (s.gene == "MkA")].set_index("dataset")["edge_width_um"]
    assert w["Blurred platform"] > 2 * w["Sharp platform"]
    b = pd.read_csv(os.path.join(out_dir, "platforms.bands.tsv"), sep="\t")
    assert set(b["dataset"]) == {"Sharp platform", "Blurred platform"} and set(b["gene"]) == {"MkA", "MkB"}
    cap = open(os.path.join(out_dir, "platforms.ring.MkA.caption.md")).read()
    assert "one line per Dataset" in cap and "Sharp platform: edge width" in cap and "how the outline" in cap
    code, _, err = run(args + ["--genes", "ctl", "--regions", "RING", "--value", "density", "--name", "c", "--pdf"])
    assert code == 0 and os.path.isfile(os.path.join(out_dir, "c.ring.Ctl.pdf")), err
    stops(args + ["--genes", "Nope"], "No table holds the genes and regions asked for")
    stops(["compare", "--table", "A=" + os.path.join(TMP, "none.tsv")], "is not there")
    stops(["compare", "--table", tables["sharp"]], "--table takes LABEL=FILE")
    stops(["compare", "--table", f"A={tables['sharp']}", "--table", f"A={tables['blurred']}"], "the same label")
    # more than 10 Datasets: 10 lines drawn, the rest said in the caption and on stderr
    many = sum([["--table", f"D{i}={tables['sharp']}"] for i in range(12)], [])
    code, _, err = run(["compare"] + many + ["--genes", "MkA", "--out-dir", out_dir, "--name", "many"])
    assert code == 0 and "leaves out D10, D11" in err, err
    assert "Not drawn (at most 10 lines" in open(os.path.join(out_dir, "many.ring.MkA.caption.md")).read()
    # region and gene names that are numbers stay names
    num_dir = os.path.join(TMP, "numbers")
    os.makedirs(num_dir)
    for kind in ("bands", "summary"):
        t = pd.read_csv(tables["sharp"].replace(".bands.tsv", f".{kind}.tsv"), sep="\t")
        t["region"] = t["region"].map({"ring": "1", "discs": "2"})
        t.to_csv(os.path.join(num_dir, f"n.{kind}.tsv"), sep="\t", index=False)
    code, _, err = run(["compare", "--table", f"A={os.path.join(num_dir, 'n.bands.tsv')}", "--table",
                        f"B={tables['blurred']}", "--out-dir", num_dir])
    assert code == 0 and os.path.isfile(os.path.join(num_dir, "platforms.1.MkA.png")), err
    # a summary table without the columns compare prints: a sentence before any figure
    bad = os.path.join(TMP, "bad")
    os.makedirs(bad)
    shutil.copy(tables["sharp"], os.path.join(bad, "x.bands.tsv"))
    pd.read_csv(tables["sharp"].replace(".bands.tsv", ".summary.tsv"), sep="\t").drop(
        columns=["edge_width_se", "outside_width_um"]).to_csv(os.path.join(bad, "x.summary.tsv"), sep="\t", index=False)
    stops(["compare", "--table", f"A={os.path.join(bad, 'x.bands.tsv')}", "--out-dir", bad],
          "is not a summary table of this script")
    assert not [f for f in os.listdir(bad) if f.endswith(".png")]
    r = subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "measure" in r.stdout and "compare" in r.stdout


def main():
    try:
        check_distance()
        print("  ok: distance")
        check_grid_distance()
        print("  ok: grid_distance")
        check_band_areas()
        print("  ok: band_areas")
        check_coarse_grid()
        print("  ok: coarse_grid")
        check_speed()
        print("  ok: speed")
        check_no_step()
        print("  ok: no_step")
        check_inside_distance()
        print("  ok: inside_distance")
        check_figures()
        print("  ok: figures")
        check_known_spread()
        print("  ok: known_spread")
        check_masks_and_squares()
        print("  ok: masks_and_squares")
        tables = check_script()
        print("  ok: script")
        check_compare(tables)
        print("  ok: compare")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("OK tests/test_boundary_spread.py")


if __name__ == "__main__":
    main()
