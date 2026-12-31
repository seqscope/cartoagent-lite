#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-30 (edge_profile.py). Transform: author. Offline: made-up arrays,
#   the toy Dataset and the stand-in for punkst of tests/regions_toy.py.
"""cartoagent_lite.edge_profile: the distance, the structures, the sums, the interval, the lines and the script.

  - boundary_spread.grid_inside gives what the sweep over the whole grid gave (rings, discs, random triangles, polygons
    partly or wholly outside the grid)
  - signed_field: a disc against the formula, a half plane exactly, a hole is outside, the rim of the tissue no edge
  - polygon_distance: tiles give what one tile gives; farther points are infinite; the areas add up
  - label_mask: finds the structures, drops a small piece, fills a small hole, keeps a large one
  - the structures as outlines: written and read back they give the same distances, also at the rim of the tissue, at a gap
    in it and at the border of the region; which outlines a Sample and a region use
  - no ratio with less than one transcript of the label in a zone
  - edge_tables: shares and ratios with a known answer, relative = absolute - kept group, amounts per mm2, ends of the
    bins, a label without mass, the floor, hexagons weighted by their transcripts, cells
  - the interval: the seed, the point value inside, one square gives none
  - what the user types: every stop
  - panel_lines: gaps, the median, line names; the script on a toy Dataset

Run: python3 tests/test_edge_profile.py   (needs numpy, pandas, matplotlib and scipy; prints SKIP without them)
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import warnings

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)
os.environ["CARTOAGENT_LITE_INDEX"] = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")

if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib", "scipy")):
    print("SKIP tests/test_edge_profile.py (numpy, pandas, matplotlib or scipy not importable)")
    sys.exit(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import regions_toy as toy  # noqa: E402
from cartoagent_lite import boundary_spread as BS  # noqa: E402
from cartoagent_lite import composition as C  # noqa: E402
from cartoagent_lite import edge_profile as EP  # noqa: E402

TMP = tempfile.mkdtemp(prefix="edge-profile-test-")
INF = float("inf")


def ring(cx, cy, r, n=400):
    t = np.linspace(0, 2 * np.pi, n + 1)
    a = np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])
    a[-1] = a[0]
    return a


def raises(words, fn, *a, **k):
    try:
        fn(*a, **k)
    except EP.EdgeProfileError as e:
        assert words in str(e), str(e)
        return
    raise AssertionError(f"no stop: {words}")


def _whole_grid(polys, grid):
    """grid_inside as it was before it swept only the window of each polygon."""
    out = np.zeros((grid.ny, grid.nx), dtype=bool)
    c = grid.cell
    for rings in polys:
        toggle = np.zeros((grid.ny, grid.nx + 1), dtype=np.uint8)
        for r in rings:
            p, q = r[:-1], r[1:]
            ylo, yhi = np.minimum(p[:, 1], q[:, 1]), np.maximum(p[:, 1], q[:, 1])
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
            i = np.clip(np.ceil((xc - grid.x0) / c - 0.5), 0, grid.nx).astype(np.int64)
            np.add.at(toggle, (j, i), 1)
        out |= np.bitwise_xor.accumulate(toggle[:, :grid.nx] & 1, axis=1).astype(bool)
    return out


def check_grid_inside():
    g = BS.Grid(-60.0, -60.0, 1.0, 130, 120)
    rng = np.random.default_rng(1)
    tri = []
    for _ in range(300):
        a = rng.uniform(-90, 90, 2) + rng.uniform(-25, 25, (3, 2))
        tri.append([np.vstack([a, a[:1]])])
    cases = {"ring": [[ring(0, 0, 40), ring(0, 0, 20)]], "discs": [[ring(-20, 0, 15)], [ring(25, 5, 18)]],
             "triangles": tri, "partly outside": [[ring(60, 55, 30), ring(60, 55, 10)], [ring(-70, 0, 30)]],
             "outside": [[ring(500, 0, 20)], [ring(-500, 0, 20)], [ring(0, 900, 5)]]}
    for name, polys in cases.items():
        assert np.array_equal(BS.grid_inside(polys, g), _whole_grid(polys, g)), name


def check_signed_field():
    g = BS.Grid(-100.0, -100.0, 1.0, 200, 200)
    X, Y = (v.reshape(200, 200) for v in g.centres())
    true = np.hypot(X, Y) - 40
    d = EP.signed_field(BS.grid_inside([[ring(0, 0, 40)]], g), None, 1.0)
    assert np.abs(d - true).max() <= 1.0, np.abs(d - true).max()
    away = np.abs(true) > 1
    assert (np.sign(d[away]) == np.sign(true[away])).all()
    half = EP.signed_field(X < 0, None, 1.0)
    assert np.abs(half - X).max() < 1e-9, "a straight edge on the line between two centres is exact"
    hole = EP.signed_field(BS.grid_inside([[ring(0, 0, 60), ring(0, 0, 30)]], g), None, 1.0)
    assert hole[100, 100] > 25 and hole[100, 145] < 0, "a hole counts as outside"
    assert EP.signed_field(np.zeros((5, 5), bool), None, 1.0) is None
    # the structure fills the tissue up to its rim at x = 50: only the edge at x = 0 counts
    support = X < 50
    d = EP.signed_field((X >= 0) & support, support, 1.0)
    assert np.abs(d[support] - (-X[support])).max() < 1e-9, "the rim of the tissue is not an edge"
    assert (d[~support] < 0).all(), "beside the tissue: the side of the nearest square on it"
    assert EP.signed_field(support, support, 1.0) is None, "tissue that is all structure has no edge"


def check_polygon_distance():
    rng = np.random.default_rng(2)
    polys = [[ring(*rng.uniform(0, 300, 2), r, 40)] for r in rng.uniform(4, 15, 40)]
    x, y = rng.uniform(-50, 400, 6000), rng.uniform(-50, 350, 6000)
    cell, reach = 0.5, 12.0
    breaks = EP.breaks_of([-3, 0, 5, 12])
    region = [[ring(150, 150, 120)]]
    A1, A2 = EP.AreaCount(breaks, cell), EP.AreaCount(breaks, cell)
    box = BS.bounds_of(region)
    one = EP.polygon_distance(polys, x, y, cell, reach, 100000, area=A1, region=region, box=box)
    small = EP.polygon_distance(polys, x, y, cell, reach, 64, area=A2, region=region, box=box)
    near = np.isfinite(one)
    assert near.sum() > 1000 and np.array_equal(near, np.isfinite(small))
    assert np.allclose(one[near], small[near]) and np.array_equal(one[~near], small[~near])
    true = BS.signed_distance([[r] for p in polys for r in p], x, y, exact=True)
    ins = BS.inside(polys, x, y)
    lone = near & (np.abs(true) > 1)
    assert (np.sign(small[lone]) == np.where(ins[lone], -1, 1)).all()
    assert np.abs(np.abs(small[near & ~ins]) - np.abs(true[near & ~ins])).max() <= 2 * cell
    assert np.allclose(A1.n, A2.n) and np.isclose(A1.between(-INF, INF), np.pi * 120 ** 2 / 1e6, rtol=1e-3)
    assert np.isclose(A1.between(-INF, 0) + A1.between(0, 12) + A1.between(12, INF), A1.between(-INF, INF))
    assert len(EP.polygon_distance(polys, [], [], cell, reach)) == 0
    n, close = EP.outlines_in(polys + [[ring(150, 150, 400)]], region, box, 5.0)
    assert n >= 1 and close >= n, "an outline that holds the whole region meets it"
    assert EP.outlines_in([[ring(900, 900, 10)]], region, box, 5.0) == (0, 0)


def check_label_mask():
    cell = 2.0
    Y, X = np.mgrid[0:200, 0:200] * cell
    all_ = np.full((200, 200), 4.0)
    sig = np.zeros((200, 200))
    for cx, cy, r in ((100, 100, 40), (290, 290, 50), (300, 80, 6)):
        sig[np.hypot(X - cx, Y - cy) <= r] = 4.0
    sig[np.hypot(X - 100, Y - 100) <= 5] = 0.0             # a small hole
    sig[np.hypot(X - 290, Y - 290) <= 22] = 0.0            # a large hole
    ins, support = EP.label_mask(all_, sig, cell, 2.0, 0.5, 0.2, 300.0)
    assert ins[50, 50] and ins[145, 130] and not ins[40, 150], "the small piece is dropped"
    assert not ins[145, 145], "the large hole stays"
    assert support[100, 100]
    from scipy import ndimage as ndi
    assert ndi.label(ins)[1] == 2
    assert not EP.label_mask(all_ / 100, sig / 100, cell, 2.0, 0.5, 0.2, 300.0)[1].any(), "too thin to be tissue"


def _pieces(n=160000, seed=5):
    """Units on round tissue (radius 280 around 300, 300) with a gap along x + y = 500; the signal: a disc with a hole,
    a second piece, a third one that reaches the rim of the tissue, and one that ends at the gap."""
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(0, 600, (2, n))
    ok = (np.hypot(x - 300, y - 300) < 280) & (np.abs(x + y - 500) > 25)
    x, y = x[ok], y[ok]
    r = np.hypot(x - 380, y - 300)
    sig = ((r < 90) & (r > 35)) | (np.hypot(x - 250, y - 480) < 45) | (np.hypot(x - 560, y - 380) < 60) \
        | ((x + y < 500) & (np.hypot(x - 230, y - 230) < 70))
    return x, y, sig.astype(float)


def check_structure_file():
    """The structures of labels, written as outlines and read back, give the same distances: at a hole, between two
    pieces, at the rim of the tissue, at a gap in it, and at the border of a region that cuts a structure."""
    x, y, sig = _pieces()
    rule = {"sigma_um": 6.0, "min_fraction": 0.5, "min_density": 0.15, "min_area_um2": 800.0}
    st = EP.Structure(x=x, y=y, all_w=np.ones(len(x)), sig_w=sig, rule=rule)
    cell, reach = 3.0, 60.0
    breaks = EP.breaks_of([-60, 0, 60])
    regions = {"left": [[ring(250, 300, 170)]], "right": BS.polygons_of({"type": "Polygon", "coordinates": [
        [[380, 100], [600, 100], [600, 500], [380, 500], [380, 100]]]})}
    first, items = {}, []
    for name, shape in regions.items():
        sel = BS.inside(shape, x, y)
        pts = [(x[sel], y[sel])]
        first[name] = shape, pts, EP.measure(st, shape, BS.bounds_of(shape), pts, cell, reach, breaks, name=name)
        items.append({**first[name][2].outline, "sample": "s1", "region": name, "catalog": "cat-1"})
    # one Sample more in the file, with a structure all over the place
    items.append({"polys": [[ring(300, 300, 200)]], "tissue": [[ring(300, 300, 290)]], "sample": "s2",
                  "region": "left", "catalog": "cat-2"})
    path = EP.write_structures(os.path.join(TMP, "t.edge.structure.geojson"), items, cell)
    doc = json.load(open(path))
    assert [f["properties"]["title"] for f in doc["features"]] == ["structure of s1/left", "structure of s1/right",
                                                                  "structure of s2/left"]
    assert {f["geometry"]["type"] for f in doc["features"]} == {"MultiPolygon"}
    left = doc["features"][0]
    assert any(len(p) > 1 for p in left["geometry"]["coordinates"]) and len(left["geometry"]["coordinates"]) >= 2
    read = EP.read_outlines(path)

    def again(items, name, sample="s1", cell=cell):
        shape, pts, f = first[name]
        got, said = EP.outlines_for(items, [sample], name)
        return f, EP.measure(got, shape, BS.bounds_of(shape), pts, cell, reach, breaks, 64, name=name), said
    for name in regions:
        for sample in ("s1", "cat-1"):
            f, g, said = again(read, name, sample)
            a, b = f.d[0], g.d[0]
            near = np.abs(a) <= reach
            assert said is None and near.sum() > 5000 and (a < 0).any() and (a > 0).any()
            assert np.abs(a - b)[near].max() < 1e-6, (name, np.abs(a - b)[near].max())
            assert np.isinf(b[~near]).all() and (np.sign(a) == np.sign(b)).all()
            assert np.array_equal(f.on[0], g.on[0]) and np.allclose(f.area.n, g.area.n)
            assert f.info["structures"] == g.info["structures"]
        # half the squares: the outline runs between the squares, not in steps
        f, g, _ = again(read, name, cell=cell / 2)
        e = np.abs(np.clip(g.d[0], -reach, reach) - np.clip(f.d[0], -reach, reach))
        assert e.max() <= 2 * cell and np.mean(e <= cell) > 0.99, (e.max(), np.mean(e <= cell))
    # a whole Sample, whose tissue ends where the grid ends
    box = (x.min(), y.min(), x.max(), y.max())
    f = EP.measure(st, None, box, [(x, y)], cell, reach, breaks)
    whole = EP.write_structures(os.path.join(TMP, "all.edge.structure.geojson"),
                                [{**f.outline, "sample": "s1", "region": "all"}], cell)
    g = EP.measure(EP.outlines_for(EP.read_outlines(whole), ["s1"], "all")[0], None, box, [(x, y)], cell, reach, breaks)
    near = np.abs(f.d[0]) <= reach
    assert np.abs(f.d[0] - g.d[0])[near].max() < 1e-6 and np.allclose(f.area.n, g.area.n)
    # another program kept only the titles: still the right region, and a note that the rim is now an edge
    for f in doc["features"]:
        f["properties"] = {"title": f["properties"]["title"], "id": "7"}
    bare = os.path.join(TMP, "bare.geojson")
    with open(bare, "w") as fh:
        json.dump(doc, fh)
    lost = EP.read_outlines(bare)
    got, said = EP.outlines_for(lost, ["s1"], "right")
    assert len(got.polys) == len(items[1]["polys"]) and got.tissue is None and "lost the tissue" in said
    # an outline drawn by hand is added to those of the region; another region gets those of the Sample, with a note
    drawn = EP.Outlines([[ring(100, 300, 10)]])
    got, said = EP.outlines_for(read + [drawn], ["s1"], "left")
    assert len(got.polys) == len(items[0]["polys"]) + 1 and said is None
    got, said = EP.outlines_for(read, ["s1"], "new")
    assert len(got.polys) == len(items[0]["polys"]) + len(items[1]["polys"]) and "made for other regions" in said
    raises("belong to other Samples (s1, s2)", EP.outlines_for, read, ["s3"], "left")
    # outlines that name nothing are used everywhere, also with the Catalog id of a Dataset under another id
    plain = [EP.outlines_of("n1", {"catalogId": "x"}, [[ring(0, 0, 5)]]), EP.outlines_of("n2", None, [[ring(9, 9, 5)]])]
    assert len(EP.outlines_for(plain, ["s1"], "left")[0].polys) == 2
    assert len(EP.outlines_for(plain + [EP.outlines_of("n3", {"catalogId": "s1"}, [[ring(0, 0, 5)]])], ["s1"],
                               "left")[0].polys) == 2, "the Catalog id tells the Sample"


def check_plain_titles():
    """Only 'structure of SAMPLE/REGION' names a file of the script; a hand-made title that begins like it is plain."""
    poly = [[ring(0, 0, 5)]]
    for title in ("structure of the airway", "structure of interest", "Structure of airway", "airway"):
        o = EP.outlines_of(title, None, poly)
        assert not o.own and o.sample is None and o.region is None, title
        assert EP.outlines_for([o], ["s1"], "R1")[1] is None
    o = EP.outlines_of("structure of s1/R1", None, poly)
    assert o.own and (o.sample, o.region) == ("s1", "R1")


def check_trace():
    """Every centre stays on its side, squares that touch at a corner are apart, straight lines have two corners."""
    rng = np.random.default_rng(0)
    from scipy import ndimage as ndi
    for m in (rng.random((40, 55)) < 0.5, ndi.gaussian_filter(rng.random((80, 60)), 3) > 0.5, np.ones((3, 4), bool)):
        polys = EP.trace(m, 7.5, -30.0, 2.5)
        assert np.array_equal(BS.grid_inside(polys, BS.Grid(7.5, -30.0, 2.5, m.shape[1], m.shape[0])), m)
        assert len(polys) == ndi.label(m)[1]
        assert all(np.array_equal(r[0], r[-1]) and len(r) >= 4 for p in polys for r in p)
    full = EP.trace(np.ones((30, 40), bool), 0.0, 0.0, 1.0)
    assert len(full) == 1 and len(full[0][0]) - 1 == 8 and BS.bounds_of(full) == (0, 0, 40, 30), "corners are cut"
    assert EP.trace(np.zeros((4, 4), bool), 0, 0, 1.0) == []


def _known(n=60000, seed=3, noise=0.0):
    """Label 0 has probability 0.6 inside (d < 0) and 0.2 outside; labels 1 and 2 share the rest 1 : 3 (noise: these
    vary from molecule to molecule)."""
    rng = np.random.default_rng(seed)
    x, y = rng.uniform(-100, 100, n), rng.uniform(0, 400, n)
    p0 = np.where(x < 0, 0.6, 0.2) + rng.uniform(-noise, noise, n)
    q = 0.25 + rng.uniform(-noise, noise, n)
    df = pd.DataFrame({"x": x, "y": y, "gene": "A", "count": 1, "m_K1": 0, "m_P1": p0, "m_K2": 1,
                       "m_P2": (1 - p0) * q, "m_K3": 2, "m_P3": (1 - p0) * (1 - q)})
    return EP.points_from_molecules(df, ["m"]), x


LAY = C.Layer("m", 4, {0: "in", 1: "a", 2: "b"}, {0: "#ff0000", 1: "#00aa00", 2: "#0000ff"})


def _row(t, **k):
    for c, v in k.items():
        t = t[t[c] == v]
    assert len(t) == 1, (k, len(t))
    return t.iloc[0]


def check_tables():
    pts, d = _known()
    edges = EP.parse_bins("-100:100:20")
    zones = EP.parse_zones("in=-100:0,out=0:100")
    pairs = EP.parse_compare(["in/out"], zones)
    rel = {"m": EP.Relative("exclude", [0])}
    area = EP.AreaCount(EP.breaks_of(edges, zones), 1.0)
    area.add(np.tile(np.arange(-99.5, 100), 400))
    ident = {"sample": "s", "dataset": "d", "region": "R"}
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        t = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, rel, area, identity=ident)
    b = t["bins"]
    assert list(b.columns) == EP.table_columns("bins", rel) and len(b) == 10 * 4
    assert np.allclose(b[(b.K == 0) & (b.s_mid < 0)].fraction, 0.6) and np.allclose(b[(b.K == 0) & (b.s_mid > 0)].fraction, 0.2)
    assert np.allclose(b.groupby("bin").fraction.sum(), 1) and (b.share_of == "labelled transcripts").all()
    # relative: label 0 left out; the others are then flat, and label 0 keeps its absolute values
    assert b[b.K == 0].fraction_rel.isna().all() and (b[b.K == 0].kept == 0).all()
    assert np.allclose(b[b.K == 1].fraction_rel, 0.25) and np.allclose(b[b.K == 2].fraction_rel, 0.75)
    assert set(b.share_of_rel) == {"transcripts without label 0"}
    assert np.allclose(b[b.K < 3].groupby("K").of_label.sum(), 1) and b[b.K == 3].of_label.isna().all()
    # the amounts per mm2: 60,000 molecules on 200 x 400 µm
    assert np.allclose(b.area_mm2, 20 * 400 / 1e6)
    dens = b.groupby("bin").per_mm2.sum()
    assert np.allclose(dens, 60000 / 0.08, rtol=0.05), dens
    c = t["compare"]
    r0, r1, r2, r3 = (_row(c, K=k) for k in range(4))
    assert abs(r0.log2_ratio - np.log2(3)) < 1e-9 and np.isnan(r0.log2_ratio_rel)
    assert abs(r1.log2_ratio_rel) < 1e-9 and r1.log2_ratio < -0.9
    for r in (r1, r2):                                       # relative = absolute - the kept group as a whole
        assert abs(r.log2_ratio_rel - (r.log2_ratio - r.log2_ratio_kept)) < 1e-12
    assert abs(r1.log2_ratio_kept - np.log2(0.4 / 0.8)) < 1e-9
    assert np.isnan(r3.log2_ratio) and r3.note == "no transcripts in in", "a label without mass"
    lab = t["labels"]
    assert _row(lab, K=0).inside > 0.7 and np.isnan(_row(lab, K=3).d_q50) and _row(lab, K=3).mass == 0
    assert -60 < _row(lab, K=0).d_q50 < 0 and _row(lab, K=0).fraction_rel != _row(lab, K=0).fraction_rel
    z = _row(t["zones"], zone="in", K=0)
    assert np.isclose(z.fraction, 0.6) and np.isclose(z.area_mm2, 0.04) and np.isclose(z.per_mm2, z.mass / 0.04)
    # within: the same labels chosen the other way round give the same relative values
    w = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, {"m": EP.Relative("within", [1, 2, 3])}, area,
                       identity=ident)
    assert np.allclose(w["compare"].log2_ratio_rel, c.log2_ratio_rel, equal_nan=True)
    assert set(w["bins"].share_of_rel) == {"transcripts of labels 1, 2, 3"}
    # without a relative share the tables have no such columns, and the absolute values are the same
    p = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, None, area, identity=ident)
    assert list(p["bins"].columns) == EP.EDGE_COLS and list(p["compare"].columns) == EP.COMPARE_COLS
    assert np.allclose(p["compare"].log2_ratio, c.log2_ratio, equal_nan=True)
    # the floor empties both ratios
    f = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, rel, area, min_count=10000, identity=ident)["compare"]
    r = _row(f, K=1)
    assert np.isnan(r.log2_ratio) and np.isnan(r.log2_ratio_rel) and r.note == "fewer than 10000 transcripts"
    assert np.isfinite(_row(f, K=0).log2_ratio)
    # the units off the counted area are left out of the amount per mm2, not of the shares
    on = np.asarray(pts.y) < 200
    half = EP.AreaCount(EP.breaks_of(edges, zones), 1.0)
    half.add(np.tile(np.arange(-99.5, 100), 200))
    h = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, None, half, on, identity=ident)["bins"]
    assert np.allclose(h.fraction, b.fraction, equal_nan=True)
    assert np.allclose(h.groupby("bin").per_mm2.sum(), 60000 / 0.08, rtol=0.05)


def check_least_mass():
    """A ratio needs one transcript (cell) of the label in both zones; the others are empty and counted."""
    lay = C.Layer("m", 5)
    d = np.r_[np.full(100, -1.0), np.full(100, 1.0)]
    P = np.zeros((200, 5))
    P[:, 0], P[:, 1] = 0.6, 0.2                     # 60 and 20 on each side
    P[0, 2], P[100:, 2] = 1.0, 0.1                  # exactly one inside, ten outside
    P[0, 3], P[100:, 3] = 0.9, 0.05                 # less than one inside, five outside
    pts = EP.Points(d, d, np.ones(200), {"m": EP.Weights([(np.full(200, k), P[:, k]) for k in range(5)])},
                    {"m": np.zeros(200, int)})
    zones = EP.parse_zones("in=-5:0,out=0:5")
    rel = {"m": EP.Relative("exclude", [0])}

    def table(units="molecules", **kw):
        return EP.edge_tables(pts, d, [lay], EP.parse_bins("-5,0,5"), zones, [("in", "out"), ("out", "in")], rel,
                              units=units, **kw)["compare"]
    c = table()
    t = c[c.zone_a == "in"].set_index("K")
    assert t.loc[[0, 1, 2], "log2_ratio"].notna().all() and t.loc[[3, 4], "log2_ratio"].isna().all()
    assert t.loc[[1, 2], "log2_ratio_rel"].notna().all() and t.loc[[0, 3, 4], "log2_ratio_rel"].isna().all()
    assert t.note.tolist() == ["", "", "", "less than one transcript in in", "no transcripts in in"]
    assert c[(c.zone_a == "out") & (c.K == 3)].note.iloc[0] == "less than one transcript in in", "the zone that is short"
    assert np.allclose((t.log2_ratio - t.log2_ratio_kept - t.log2_ratio_rel).dropna(), 0) \
        and (t.log2_ratio - t.log2_ratio_kept - t.log2_ratio_rel).notna().sum() == 2
    assert (t.mass_b.to_numpy() > 0).tolist() == [True] * 4 + [False], "the masses stay in the table"
    assert table("cells").note.iloc[3] == "less than one cell in in"
    ident = {"region": "R", "sample": "s"}
    lines = EP.ratio_lines(table().assign(**ident))
    assert sum("no ratio for 2 of 5 labels (less than one transcript in at least one of" in s for s in lines) == 2
    assert not any("3:" in s.split(": ", 1)[1] for s in lines if "log2" in s)


def check_ends():
    """A is in, B is not; an infinite distance belongs to an open bin or to none."""
    d = np.array([-INF, -5.0, 0.0, 9.999, 10.0, INF, 4.0])
    K = np.zeros(7, int)
    lay = C.Layer("c", 1)
    pts = EP.points_from_cells(np.arange(7.0), np.zeros(7), K, "c")
    t = EP.edge_tables(pts, d, [lay], EP.parse_bins("-5,0,10"), units="cells")
    assert t["bins"].bin_count.tolist() == [1, 3] and t["n_used"] == 4
    t = EP.edge_tables(pts, d, [lay], EP.parse_bins("-inf,0,10,inf"), EP.parse_zones("far=10:inf,mid=0:10"),
                       units="cells")
    assert t["bins"].bin_count.tolist() == [2, 3, 2] and t["bins"].s_mid.tolist() == [0, 5, 10]
    assert t["zones"].bin_count.tolist() == [2, 3] and set(t["bins"].share_of) == {"cells"}
    q = t["labels"].iloc[0]
    assert q.d_q10 == -INF and q.d_q90 == INF and q.d_q50 == 4.0
    none = EP.points_from_cells([1.0, 2.0], [0.0, 0.0], [-1, 0], "c")
    b = EP.edge_tables(none, np.array([1.0, 1.0]), [lay], EP.parse_bins("0,10"), units="cells")["bins"].iloc[0]
    assert b.bin_count == 2 and b.mass == 1 and b.coverage == 0.5, "a cell without a cluster is counted, not labelled"


def check_hexagons():
    """A hexagon adds its transcripts x the probability of every label: two hexagons with 90 and 10 transcripts."""
    P = np.array([[0.5, 0.5, 0.0], [0.0, 0.25, 0.75]], np.float32)
    lay = C.Layer("h", 3)
    e = EP.parse_bins("0,10")
    pts = EP.points_from_hexagons([0.0, 1.0], [0.0, 0.0], P, [90, 10], "h")
    b = EP.edge_tables(pts, np.array([1.0, 2.0]), [lay], e, units="hexagons")["bins"]
    assert np.allclose(b.mass, [45, 47.5, 7.5]) and np.allclose(b.fraction, [0.45, 0.475, 0.075])
    assert (b.bin_count == 100).all() and (b.bin_molecules == 2).all() and b.n_molecules.tolist() == [1, 0, 1]
    hard = EP.points_from_hexagons([0.0, 1.0], [0.0, 0.0], P, [90, 10], "h", hard=True)
    b = EP.edge_tables(hard, np.array([1.0, 2.0]), [lay], e, units="hexagons")["bins"]
    assert b.mass.tolist() == [90, 0, 10]
    raises("no transcript count", EP.points_from_hexagons, [0.0, 1.0], [0.0, 0.0], P, [90, np.nan], "h")
    # the matrix and the slots of the same weights give the same tables, also the quantiles
    rng = np.random.default_rng(0)
    P = rng.dirichlet(np.ones(3), 500)
    n, d = rng.integers(1, 50, 500), rng.uniform(-20, 20, 500)
    m = EP.points_from_hexagons(d, d, P, n, "h")
    s = EP.Points(m.x, m.y, m.count, {"h": EP.Weights([(np.full(500, k), P[:, k] * n) for k in range(3)])}, m.top)
    a, b = (EP.edge_tables(q, d, [lay], EP.parse_bins("-20:20:5"), units="hexagons") for q in (m, s))
    for k in ("bins", "labels"):
        pd.testing.assert_frame_equal(a[k], b[k])


def check_blocks():
    pts, d = _known(8000, noise=0.15)
    edges, zones = EP.parse_bins("-100:100:50"), EP.parse_zones("in=-100:0,out=0:100")
    pairs = [("in", "out")]
    rel = {"m": EP.Relative("exclude", [0])}
    kw = {"blocks_um": 50, "draws": 300, "seed": [7, 0]}
    a, b = (EP.edge_tables(pts, d, [LAY], edges, zones, pairs, rel, **kw)["compare"] for _ in range(2))
    pd.testing.assert_frame_equal(a, b)
    r = _row(a, K=1)
    assert r.lo <= r.log2_ratio <= r.hi and r.lo < r.hi and r.n_blocks == 32
    assert np.isfinite(r.lo_rel) and r.lo_rel <= r.log2_ratio_rel + 1e-9 and np.isnan(_row(a, K=0).lo_rel)
    # a label that sits in one square inside: many draws miss it, so its ratio stays and has no interval
    x = np.r_[pts.x, np.full(5, -90.0)]
    lone = EP.Points(x, np.r_[pts.y, np.full(5, 10.0)], np.ones(len(x)), {"m": EP.Weights(
        [(np.r_[k, np.full(5, 3 if i == 0 else -1)], np.r_[w, np.ones(5)]) for i, (k, w) in
         enumerate(pts.weights["m"].slots)] + [(np.where(x > 50, 3, -1), np.full(len(x), 0.1))])},
        {"m": np.r_[pts.top["m"], np.full(5, 3)]})
    c = EP.edge_tables(lone, x, [LAY], edges, zones, pairs, **kw)["compare"]
    r = _row(c, K=3)
    assert np.isfinite(r.log2_ratio) and np.isnan(r.lo) and np.isnan(r.hi) and r.note.startswith("no interval: less than one")
    assert np.isfinite(_row(c, K=0).lo) and _row(c, K=0).note == ""
    said = []
    one = EP.edge_tables(pts, d, [LAY], edges, zones, pairs, blocks_um=10000, draws=50,
                         note=lambda f, *v: said.append(f % v))["compare"]
    assert one.n_blocks.iloc[0] in (1, 2)
    alone = EP.Points(pts.x + 500, pts.y, pts.count, pts.weights, pts.top)
    one = EP.edge_tables(alone, d, [LAY], edges, zones, pairs, blocks_um=10000, draws=50,
                         note=lambda f, *v: said.append(f % v))["compare"]
    assert one.lo.isna().all() and one.log2_ratio.notna().any() and any("no interval" in s for s in said)


def check_typed():
    assert EP.parse_bins("-3:16:1").tolist() == list(range(-3, 17))
    assert np.allclose(EP.parse_bins("-0.5:1:0.25"), np.arange(-0.5, 1.01, 0.25))
    assert EP.parse_bins("-inf,-50,0,50,inf").tolist() == [-INF, -50, 0, 50, INF]
    for bad in ("3:1:1", "0:10:3", "0:10", "0:inf:1", "5", "1,1", "3,2", "a,b", "-inf,inf", "nan,1"):
        raises("--bins needs LO:HI:STEP", EP.parse_bins, bad)
    z = EP.parse_zones("in=-3:0, rim=1:4,far=4:inf")
    assert z == [("in", -3.0, 0.0), ("rim", 1.0, 4.0), ("far", 4.0, INF)] and EP.parse_zones(None) == []
    for bad in ("in", "in=1", "in=4:1", "a/b=1:2", "in=1:2,in=3:4", "=1:2", "x=1:2:3"):
        raises("--zones needs NAME=A:B", EP.parse_zones, bad)
    raises("zone far (4 to inf) reaches beyond --bins (-3 to 16)", EP.check_zones, z, EP.parse_bins("-3:16:1"))
    assert EP.parse_compare(["in/rim", "in/rim"], z) == [("in", "rim")]
    raises("no zone no (there are: in, rim, far)", EP.parse_compare, ["in/no"], z)
    raises("two zone names", EP.parse_compare, ["in"], z)
    raises("must differ", EP.parse_compare, ["in/in"], z)
    rel = EP.parse_relative(["structure", "b:2"], ["c:1,3"], ["a", "b", "c"], ("a", [4]))
    assert {k: (v.mode, v.ks) for k, v in rel.items()} == {"a": ("exclude", [4]), "b": ("exclude", [2]),
                                                           "c": ("within", [1, 3])}
    raises("needs --structure-labels", EP.parse_relative, ["structure"], [], ["a"])
    raises("is not a profiled layer", EP.parse_relative, ["structure"], [], ["a"], ("z", [1]))
    raises("one list per layer; a has two", EP.parse_relative, ["a:1"], ["a:2"], ["a"])
    raises("--within needs LAYER:K,K", EP.parse_relative, [], ["a"], ["a"])
    raises("outside 0..3", EP.check_relative, "a", EP.Relative("exclude", [7]), 4)
    raises("no label of a is left", EP.check_relative, "a", EP.Relative("exclude", [0, 1, 2, 3]), 4)
    raises("only one label of a is left", EP.check_relative, "a", EP.Relative("within", [2]), 4)
    assert EP.share_text("molecules", EP.Relative("exclude", [4, 21])) == "transcripts without labels 4, 21"
    assert EP.share_text("cells", EP.Relative("within", list(range(20)))) == "cells of 20 labels"
    assert EP.grid_step(EP.parse_bins("-3:16:1"), z) == 0.25 and EP.grid_step(EP.parse_bins("-inf,0,inf")) == 5.0
    assert EP.grid_step(EP.parse_bins("-inf,0,inf"), outlines=[[ring(0, 0, 4)]]) < 0.4
    assert EP.grid_step(EP.parse_bins("-3:16:1"), z, outlines=[[ring(0, 0, 50)]]) == 0.125, "an eighth for outlines"
    assert EP.used_words(5, 9, 20, "molecules", []) == "5 of 20 molecules within the bins"
    assert EP.used_words(5, 9, 20, "molecules", [("a", {1})]) == "5 of 9 molecules that pass --mask within the bins (20 read)"
    s = EP._parser().parse_args(["--dataset", "D", "--models", "m", "--structure-file", "f", "--box", "0,0,1,1",
                                 "--bins", "-3:16:1"])
    assert s.bins == "-3:16:1", "a value that starts with a minus sign"


def _lines_toy():
    rows = []
    for region, y, n in (("A", 0.1, 500), ("B", 0.3, 500), ("C", 0.2, 500)):
        for b, (lo, hi) in enumerate(((-INF, -10), (-10, 0), (0, 10), (10, 20))):
            for k in (0, 1):
                rows.append({"layer": "m", "bin": b, "s_start": lo, "s_mid": -10 if lo == -INF else (lo + hi) / 2,
                             "s_end": hi, "K": k, "name": f"n{k}", "color": "#ff0000", "mass": 10.0 * (k + 1),
                             "fraction": y if k == 0 else 1 - y, "bin_count": 5 if region == "B" and b == 3 else n,
                             "sample": "s", "dataset": "d", "region": region, "units": "molecules", "of_label": 0.1})
    return pd.DataFrame(rows)


def check_lines():
    t = _lines_toy()
    df, names = EP.edge_lines([(t[t.region != "C"], "one.tsv"), (t[t.region == "C"], "two.tsv")])
    assert names == ["A", "B", "C"] and EP.is_edge_table(t)
    panels, info = EP.panel_lines(df, "fraction", 100, {"*": [0]}, median=True)
    assert len(panels) == 1 and info["open_bins"] == 1 and info["blank"] == {"A": 0, "B": 1, "C": 0}
    x, m = panels[0]["median"]
    assert x.tolist() == [-5, 5, 15] and np.allclose(m[:2], 0.2) and np.isnan(m[2]), "one line lacks units there"
    b = dict((ln, y) for ln, _, y in panels[0]["series"])["B"]
    assert np.isnan(b[2]) and np.allclose(b[:2], 0.3)
    out = EP.lines_table(panels)
    assert set(out.line) == {"A", "B", "C", "median"} and list(out.columns) == ["layer", "K", "name", "line", "s_mid", "value"]
    assert [p["K"] for p in EP.panel_lines(df, "fraction", 100, top=1)[0]] == [1], "the heaviest label"
    faint = df.assign(log2_vs_all=-1.0)
    at = (faint["line"] == "A") & (faint["K"] == 0) & (faint["bin"] == 2)
    faint.loc[at, ["mass", "log2_vs_all"]] = [1e-38, -125.0]
    y = {ln: v for ln, _, v in EP.panel_lines(faint, "log2_vs_all", 100, {"*": [0]})[0][0]["series"]}
    assert np.isnan(y["A"][1]) and y["A"][0] == -1 and y["C"][1] == -1, "less than one transcript: a gap, not -125"
    raises("both hold region A", EP.edge_lines, [(t, "one.tsv"), (t, "two.tsv")])
    assert EP.line_names([("d", "s1", "all"), ("d", "s2", "all")])[("d", "s2", "all")] == "s2"
    assert EP.line_names([("d", "s1", "a"), ("d", "s1", "b"), ("d", "s2", "a")])[("d", "s2", "a")] == "s2/a"
    assert EP.median_words(t) == "median of 3 regions (1 Sample)"
    two = pd.concat([t.assign(sample=s, region="all") for s in ("s1", "s2")])
    assert EP.median_words(two) == "median of 2 Samples"


def check_words():
    info = {"structure": "the outlines of x", "units": "molecules", "hard": False, "relative": {"m": "transcripts "
            "without label 4"}, "structure_labels": ("m", [4]), "own": False, "rule": None, "grid_um": 0.25,
            "on_tissue": False, "whole_box": False, "blocks_um": None, "regions": [("s", "a"), ("s", "b")]}
    n = EP.notes_text(info)
    for words in ("below 0 inside", "Relative shares of m are shares of the transcripts without label 4",
                  "with or without tissue", "No interval or test was computed", "Regions of one section are not "
                  "independent"):
        assert words in n, words
    n = EP.notes_text(dict(info, own=True, blocks_um=500, draws=2000, regions=[("s", "a")], units="cells", rule={
        "sigma_um": 30, "min_fraction": 0.4, "min_density": 0.0008, "min_area_um2": 5000}, on_tissue=True))
    for words in ("shares of cells", "by construction", "--exclude-labels structure", "(2000 draws, middle 95 %). It "
                  "describes this section only", "at least 0.0008 per µm²", "grid squares of the region on tissue"):
        assert words in n, words
    assert "independent" not in n
    assert EP.wrap_title("4:B cell", 30, 6.5) == ["4:B cell"]
    assert EP.wrap_title("39:SkeletalMuscleECCouplingProgram", 30, 6.5) == ["39:SkeletalMuscle", "ECCouplingProgram"]
    assert EP.wrap_title("7:CD163+ macrophages near vessels", 22, 6.5)[0] == "7:CD163+"
    assert "".join(EP.wrap_title("Abcdefghijklmnopqrstuvwxyzabcdefgh", 20, 6.5)) == "Abcdefghijklmnopqrstuvwxyzabcdefgh"
    many = EP.wrap_title("one two three four five six seven eight nine ten eleven", 15, 6.5)
    assert len(many) == 3 and many[-1].endswith("…")


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = EP.main(argv)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def stops(argv, words):
    code, _, err = run(argv)
    lines = [ln for ln in err.splitlines() if ln.startswith("error: ")]
    assert code == 2 and len(lines) == 1 and words in lines[0], (code, err)


def _box_file(name, boxes):
    path = os.path.join(TMP, name)
    feats = [{"type": "Feature", "properties": {"title": t}, "geometry": {"type": "Polygon", "coordinates": [
        [[a, b], [c, b], [c, d], [a, d], [a, b]]]}} for t, (a, b, c, d) in boxes]
    with open(path, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh)
    return path


def check_script():
    punkst = toy.stand_in(TMP)
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    out_dir, work = os.path.join(TMP, "results"), os.path.join(TMP, "work")
    common = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--models", "toyR", "--work", work, "--punkst", punkst,
              "--out-dir", out_dir]
    disc = os.path.join(TMP, "disc.geojson")
    with open(disc, "w") as fh:
        json.dump({"type": "Feature", "properties": {"title": "disc"}, "geometry": {
            "type": "Polygon", "coordinates": [ring(110, 110, 40, 60).tolist()]}}, fh)
    rois = _box_file("two.geojson", [("left", (40, 40, 110, 180)), ("right", (110, 40, 180, 180))])
    zones = ["--bins", "-40:60:10", "--zones", "in=-40:0,out=10:60", "--compare", "in/out"]
    code, out, err = run(common + ["--structure-file", disc, "--rois", rois, "--median", "--exclude-labels", "toyR:1",
                                   "--blocks", "20", "--draws", "100"] + zones)
    assert code == 0, err
    want = ["tsv", "labels.tsv", "zones.tsv", "compare.tsv", "regions.tsv", "map.left.png", "map.right.png", "png",
            "pdf", "lines.tsv", "caption.md", "settings.txt"]
    assert sorted(os.listdir(out_dir)) == sorted(f"labels.edge.{e}" for e in want), os.listdir(out_dir)
    c = pd.read_csv(os.path.join(out_dir, "labels.edge.compare.tsv"), sep="\t")
    r = c[(c.K == 1) & (c.region == "left")].iloc[0]
    assert r.log2_ratio > 1 and np.isnan(r.log2_ratio_rel) and r.lo < r.log2_ratio < r.hi, "the patch of label 1"
    o = c[(c.K == 0) & (c.region == "left")].iloc[0]
    assert o.log2_ratio < 0 and abs(o.log2_ratio_rel - o.log2_ratio + o.log2_ratio_kept) < 1e-4
    g = pd.read_csv(os.path.join(out_dir, "labels.edge.regions.tsv"), sep="\t")
    assert g.structures.tolist() == [1, 1] and np.allclose(g.region_mm2, 70 * 140 / 1e6, rtol=0.02)
    assert np.allclose(g.structure_mm2, np.pi * 1600 / 2 / 1e6, rtol=0.03)
    cap = open(os.path.join(out_dir, "labels.edge.caption.md")).read()
    assert "median of 2 regions (1 Sample)" in cap and "not independent" in cap and "draft names" in cap
    pdf = open(os.path.join(out_dir, "labels.edge.pdf"), "rb").read()
    assert b"independent" not in pdf and b"draws" not in pdf, "no caption text inside the figure"
    assert "look at the map first" in out and "in/out, log2 of the share of labelled transcripts" in out
    # a structure made by the label itself: the note, the grown read, the shares of the signal inside
    rule = ["--structure-sigma", "5", "--structure-min-fraction", "0.5", "--tissue-min-density", "0.02",
            "--structure-min-area", "300"]
    code, out, err = run(common + ["--structure-labels", "toyR:1", "--box", "40,40,180,180", "--name", "own", "--no-plot"]
                         + rule + zones)
    assert code == 0 and "by construction" in err, err
    g = pd.read_csv(os.path.join(out_dir, "own.edge.regions.tsv"), sep="\t").iloc[0]
    assert g.structures == 1 and g.signal_inside > 0.6 and g.other_inside < g.signal_inside
    # the patch has radius 40 and is six times as dense as what lies around it, so the smoothed edge lies a little out
    assert 40 < np.sqrt(g.structure_mm2 * 1e6 / np.pi) < 46 and g.units_used <= g.units_read
    # its structure file, given back for the same region, gives the same tables; with a mask the counts are told apart
    edge_file = os.path.join(out_dir, "own.edge.structure.geojson")
    assert "--structure-file (and --grid 2.5" in out and os.path.exists(edge_file)
    for name, more in (("back", []), ("masked", ["--mask", "toyR:1"])):
        code, out, err = run(common + ["--structure-file", edge_file, "--box", "40,40,180,180", "--name", name, "--no-plot",
                                       "--grid", "2.5"] + zones + more)
        assert code == 0 and "note: region" not in err, err
    a, b, m = (pd.read_csv(os.path.join(out_dir, f"{n}.edge.zones.tsv"), sep="\t") for n in ("own", "back", "masked"))
    pd.testing.assert_frame_equal(a, b)
    r = pd.read_csv(os.path.join(out_dir, "masked.edge.regions.tsv"), sep="\t").iloc[0]
    assert r.units_used <= r.units_kept < r.units_read == g.units_read and g.units_kept == g.units_read
    assert f"{r.units_used:,} of {r.units_kept:,} molecules that pass --mask within the bins ({r.units_read:,} read)" in out
    assert not os.path.exists(os.path.join(out_dir, "back.edge.structure.geojson")), "outlines given are not written"
    # a region with a hole
    holed = os.path.join(TMP, "holed.geojson")
    with open(holed, "w") as fh:
        json.dump({"type": "Feature", "properties": {"title": "H"}, "geometry": {"type": "Polygon", "coordinates": [
            [[40, 40], [180, 40], [180, 180], [40, 180], [40, 40]], ring(110, 110, 20, 40).tolist()]}}, fh)
    code, out, err = run(common + ["--structure-file", disc, "--rois", holed, "--name", "holed", "--no-plot"] + zones)
    assert code == 0 and "the molecules inside a hole of the region are left out (" in out, err
    assert "inside a hole of a region are left out (H: " in open(os.path.join(out_dir, "holed.edge.settings.txt")).read()
    code, out, err = run(common + ["--structure-genes", "G3a", "--box", "230,140,350,260", "--name", "gene", "--no-plot",
                                   "--exclude-labels", "toyR:3"] + rule + zones)
    assert code == 0, err
    # stops
    f = ["--structure-file", disc, "--rois", rois]
    stops(common + f + ["--bins", "5:1:1"], "--bins needs")
    stops(common + f + ["--bins", "0,10", "--structure-sigma", "3"], "--structure-sigma belongs to")
    stops(common + f + ["--bins", "0,10", "--draws", "3"], "belong to --blocks")
    stops(common + f + ["--bins", "0,10", "--value", "log2-rel"], "needs --exclude-labels or --within")
    stops(common + f + ["--bins", "0,10", "--exclude-labels", "toyR:99"], "outside 0..")
    stops(common + ["--structure-labels", "toyR:1", "--box", "0,0,9,9", "--bins", "0,10"], "there is no default")
    far = _box_file("far.geojson", [("far", (900, 900, 950, 950))])
    stops(common + ["--structure-file", far, "--box", "40,40,180,180", "--bins", "0,10"], "no outline of the structure "
                                                                                          "file")
    stops(common + ["--structure-labels", "toyR:2", "--box", "40,40,180,180", "--bins", "0,10"] + rule, "no edge found")


def main():
    checks = (check_grid_inside, check_signed_field, check_polygon_distance, check_label_mask, check_trace,
              check_plain_titles, check_structure_file, check_tables, check_least_mass, check_ends, check_hexagons,
              check_blocks, check_typed, check_lines, check_words, check_script)
    try:
        for fn in checks:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_edge_profile.py ({len(checks)} checks)")


if __name__ == "__main__":
    main()
