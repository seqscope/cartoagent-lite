#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (distance_profile.py). Transform: author. Offline: made-up
#   grids and molecules, and the toy Catalog with a stand-in for punkst (tests/regions_toy.py). scipy is used only
#   as the reference the numpy image steps and the trend test are compared with.
"""cartoagent_lite.distance_profile: the numpy image steps against scipy.ndimage, the trend test against a scipy
version of it, structures and distance fields, bins, the band profile, the moved-structure null, structures from
polygons, the figures, and the script on a toy Dataset.

Run: python3 tests/test_distance_profile.py   (needs numpy, pandas, matplotlib and, as the reference, scipy;
prints SKIP without them)
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)
os.environ["CARTOAGENT_LITE_INDEX"] = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")

if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib", "scipy")):
    print("SKIP tests/test_distance_profile.py (numpy, pandas, matplotlib or scipy not importable)")
    sys.exit(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import regions_toy as toy  # noqa: E402
from cartoagent_lite import distance_profile as DP  # noqa: E402
from cartoagent_lite import stat_tests as ST  # noqa: E402

TMP = tempfile.mkdtemp(prefix="distance-profile-test-")


def check_no_scipy_in_the_module():
    for name in ("distance_profile.py", "stat_tests.py", "shell_surface.py", "sample_views.py"):
        text = open(os.path.join(REPO_ROOT, "cartoagent_lite", name), encoding="utf-8").read()
        assert "import scipy" not in text and "from scipy" not in text, f"{name} must not need scipy"


def check_image_steps():
    """Every numpy image step gives what scipy.ndimage gives with its defaults."""
    from scipy import ndimage
    O = DP.ImageOps
    rng = np.random.default_rng(1)
    for shape, p in (((40, 57), 0.5), ((61, 33), 0.62), ((30, 30), 0.05), ((90, 120), 0.58), ((5, 80), 0.4),
                     ((1, 9), 0.5), ((7, 1), 0.5)):
        m = rng.random(shape) < p
        a = rng.poisson(2, shape).astype(float)
        for s in (0.7, 1.6, 4.0, 30.0):
            assert np.allclose(O.gaussian(a, s), ndimage.gaussian_filter(a, s), rtol=1e-12, atol=1e-12), (shape, s)
        assert (O.closing(m) == ndimage.binary_closing(m, iterations=1)).all(), shape
        for it in (1, 2):
            assert (O.opening(m, it) == ndimage.binary_opening(m, iterations=it)).all(), shape
        assert (O.fill_holes(m) == ndimage.binary_fill_holes(m)).all(), shape
        l1, n1 = O.label(m)
        l2, n2 = ndimage.label(m)
        assert n1 == n2 and (l1 == l2).all(), (shape, n1, n2)
        if m.any():
            d2 = ndimage.distance_transform_edt(~m)
            assert np.allclose(O.distance(m), d2), shape
            i, j = O.nearest_index(m)
            ii, jj = np.indices(shape)
            assert m[i, j].all() and np.allclose(np.hypot(ii - i, jj - j), d2), "the index is of a nearest cell"
    none = np.zeros((6, 7), bool)
    assert O.distance(none) is None and O.label(none)[1] == 0 and not O.fill_holes(none).any()
    ring = np.zeros((9, 9), bool)
    ring[2:7, 2:7] = True
    ring[4, 4] = False
    assert O.fill_holes(ring)[4, 4] and O.label(ring)[1] == 1


def scipy_trend(X, t, x, min_count=20):
    """The trend test as cartoagent had it, with scipy: the reference."""
    from scipy import sparse
    from scipy.special import log_ndtr, ndtr
    X = sparse.csr_matrix(np.asarray(X, float)).tocsc()
    T = np.asarray(X.sum(0)).ravel()
    tt = float(t.sum())
    rate = T / tt
    xt = x * t
    sx, sxx = float(xt.sum()), float((x * xt).sum())
    U = np.asarray(X.T @ x).ravel() - rate * sx
    V = rate * sxx - rate * sx ** 2 / tt
    s2 = np.asarray(X.multiply(X).tocsc().T @ (1.0 / np.maximum(t, 1e-9))).ravel()
    phi = np.maximum((s2 / np.maximum(rate, 1e-300) - T) / max(X.shape[0] - 1, 1), 1.0)
    beta = np.where(V > 0, U / np.maximum(V, 1e-300), 0.0)
    se = np.sqrt(phi / np.maximum(V, 1e-300))
    z = np.where(T >= min_count, beta / se, np.nan)
    p = np.where(np.isnan(z), np.nan, np.minimum(1.0, 2.0 * ndtr(-np.abs(z))))
    with np.errstate(invalid="ignore"):
        lp = np.where(np.isnan(z), np.nan, np.maximum(-(np.log(2.0) + log_ndtr(-np.abs(z))) / np.log(10.0), 0.0))
    return {"beta": beta, "se": se, "z": z, "p": p, "log10p": lp, "phi": phi, "total": T}


def check_trend_test():
    from scipy import sparse
    from scipy.special import log_ndtr, ndtr
    # the normal tail on a grid of z, far into the tail
    z = np.concatenate([np.linspace(-60, 60, 2401), [np.nan, 0.0, 1e-9, 37.5, 38.5, 200.0]])
    ok = ~np.isnan(z)
    ref = np.minimum(1.0, 2.0 * ndtr(-np.abs(z[ok])))
    assert np.allclose(ST.normal_p(z)[ok], ref, rtol=1e-9, atol=1e-300) and np.isnan(ST.normal_p(z)[~ok]).all()
    ref = np.maximum(-(np.log(2.0) + log_ndtr(-np.abs(z[ok]))) / np.log(10.0), 0.0)
    assert np.allclose(ST.normal_log10p(z)[ok], ref, rtol=1e-12, atol=1e-12)
    assert np.isfinite(ST.normal_log10p([200.0])[0]) and ST.normal_p([200.0])[0] == 0.0
    # the test on a grid of inputs: sizes, slopes, exposures, sparse and dense
    rng = np.random.default_rng(3)
    for n, g, slope, spread in ((60, 3, 0.0, 1.0), (400, 12, 0.3, 3.0), (2500, 5, -0.8, 1.0), (300, 4, 2.5, 8.0)):
        x = rng.uniform(0, 4, n)
        t = rng.integers(20, 200, n).astype(float)
        base = rng.uniform(0.002, 0.2, g)
        mu = t[:, None] * base[None, :] * np.exp(slope * (x[:, None] - 2) * rng.uniform(0, 1, g)[None, :])
        X = rng.poisson(mu * rng.gamma(spread, 1 / spread, mu.shape)).astype(float)
        X[:, 0] = 0
        X[:3, 0] = 1                                   # a gene below the count floor: z is NaN
        ref = scipy_trend(X, t, x)
        for form in (X, sparse.csr_matrix(X), sparse.csc_matrix(X)):
            got = ST.poisson_trend_score(form, t, x)
            for k in ref:
                assert np.allclose(got[k], ref[k], rtol=1e-9, atol=1e-12, equal_nan=True), (n, k)
        assert np.isnan(ref["z"][0]) and np.isnan(ST.poisson_trend_score(X, t, x)["p"][0])
        one = ST.poisson_trend_score(X[:, 1], t, x)
        assert np.isclose(one["z"][0], ref["z"][1], equal_nan=True), "a 1-D count vector is one gene"
        plain = ST.poisson_trend_score(X, t, x, quasi_poisson_scale=False)
        assert (plain["phi"] == 1).all()
    try:
        ST.poisson_trend_score(np.ones((3, 2)), np.ones(4), np.ones(3))
        raise AssertionError("lengths")
    except ValueError as e:
        assert "3 units, 4 exposures" in str(e)
    nz = np.array([[0.5, -3.0], [2.5, 1.0], [-1.0, 0.2]])
    assert np.allclose(ST.empirical_p(nz, [2.0, np.nan]), [0.5, np.nan], equal_nan=True)


def tissue(seed=5, slope=-0.5):
    """Molecules of a 600 x 500 µm tissue: four round structures of gene S, and around them host molecules of
    genes A (falls away from the structures when slope < 0), B (flat) and C (rare)."""
    rng = np.random.default_rng(seed)
    centres = [(150, 130), (430, 150), (300, 330), (480, 400)]
    xs, ys, gs = [], [], []
    for cx, cy in centres:
        m = 1200
        t, d = rng.uniform(0, 2 * np.pi, m), 22 * np.sqrt(rng.uniform(0, 1, m))
        xs.append(cx + d * np.cos(t))
        ys.append(cy + d * np.sin(t))
        gs.append(np.full(m, "S"))
    n = 90000
    x, y = rng.uniform(0, 600, n), rng.uniform(0, 500, n)
    d = np.min([np.hypot(x - cx, y - cy) for cx, cy in centres], axis=0) - 22
    keep = d > 0
    x, y, d = x[keep], y[keep], d[keep]
    pa = 0.3 * np.exp(slope * np.log2((d + 20) / 20) * 0.5)
    u = rng.uniform(0, 1, len(x))
    g = np.where(u < pa, "A", np.where(u < pa + 0.01, "C", "B"))
    xs.append(x)
    ys.append(y)
    gs.append(g)
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(gs), centres


def build(x, y, gene, report=("A", "B", "C"), bin_um=20.0, given=None):
    cnt = np.ones(len(x))
    frame = DP.Frame.around(x, y)
    sig = gene == "S"
    D = DP.DEFAULTS
    fields = DP.structure_fields(frame, frame.hist(x, y, cnt), frame.hist(x[sig], y[sig], cnt[sig]),
                                 D["structure_sigma_um"], D["structure_min_fraction"], D["structure_min_density"],
                                 D["structure_min_area_um2"], D["structure_min_count"],
                                 signal_parts={"S": frame.hist(x[sig], y[sig])}, given_mask=given)
    code = np.full(len(gene), len(report), np.int64)
    for i, g in enumerate(report):
        code[gene == g] = i
    units = DP.make_units("bins", x, y, code, cnt, fields, len(report) + 1, host=gene != "S", bin_um=bin_um)
    return frame, fields, units


def check_fields_units_profile():
    from scipy import ndimage
    x, y, gene, centres = tissue()
    frame, fields, units = build(x, y, gene)
    st = fields.structures
    assert fields.qc["n_structures"] == 4 and len(st) == 4 and fields.qc["signal_in_structures"] > 0.9
    for cx, cy in centres:
        near = np.hypot(st["x_um"] - cx, st["y_um"] - cy).min()
        assert near < 6, (cx, cy, near)
    assert ((st["diameter_um"] > 35) & (st["diameter_um"] < 65)).all(), st["diameter_um"].tolist()
    assert fields.qc["S_in_structures"] == fields.qc["signal_in_structures"]
    # the distance field: what scipy gives for the same mask, in µm; the nearest structure's id
    mask = fields.structure_lab > 0
    assert np.allclose(fields.d_structure, ndimage.distance_transform_edt(~mask) * frame.grid)
    assert np.allclose(fields.d_edge, ndimage.distance_transform_edt(fields.tissue) * frame.grid)
    d = fields.distances(np.array([150.0, 152.0]), np.array([130.0, 230.0]))
    assert d["d_structure"][0] == 0 and 60 < d["d_structure"][1] < 90 and d["near_id"][0] == d["near_id"][1] > 0
    assert (fields.d_small == DP.FAR).all() or fields.qc["n_small_components"] > 0
    # the same fields when scipy's image steps are handed in (what cartoagent does)

    class Scipy:
        gaussian = staticmethod(lambda a, s: ndimage.gaussian_filter(a, s))
        closing = staticmethod(lambda m: ndimage.binary_closing(m, iterations=1))
        opening = staticmethod(lambda m, iterations=1: ndimage.binary_opening(m, iterations=iterations))
        fill_holes = staticmethod(ndimage.binary_fill_holes)
        label = staticmethod(ndimage.label)
        distance = staticmethod(lambda t: ndimage.distance_transform_edt(~t) if t.any() else None)

        @staticmethod
        def nearest_index(t):
            idx = ndimage.distance_transform_edt(~t, return_distances=False, return_indices=True)
            return idx[0], idx[1]
    cnt = np.ones(len(x))
    sig = gene == "S"
    D = DP.DEFAULTS
    ref = DP.structure_fields(frame, frame.hist(x, y, cnt), frame.hist(x[sig], y[sig], cnt[sig]),
                              D["structure_sigma_um"], D["structure_min_fraction"], D["structure_min_density"],
                              D["structure_min_area_um2"], D["structure_min_count"], ops=Scipy)
    assert (ref.structure_lab == fields.structure_lab).all() and (ref.tissue == fields.tissue).all()
    assert np.allclose(ref.d_structure, fields.d_structure) and np.allclose(ref.d_edge, fields.d_edge)
    assert ref.structures[["x_um", "y_um", "area_um2"]].equals(fields.structures[["x_um", "y_um", "area_um2"]])
    # bins: counts of the host molecules; a bin that touches a structure is not kept
    T = units.table
    assert units.X.shape == (len(T), 4) and np.allclose(units.t, units.X.sum(axis=1))
    assert np.isclose(units.t.sum(), (gene != "S").sum()) and np.allclose(T["n_host"], units.t)
    keep = DP.keep_units(units, 30)
    assert 400 < keep.sum() < len(T) and not fields.in_structure(T["x"][keep], T["y"][keep]).any()
    assert (T["d_structure"][keep] > 0).all()
    assert DP.keep_units(units, 1e9).sum() == 0 and DP.keep_units(units, 30, 0.5).sum() == keep.sum()
    mixed = DP.Units(T.assign(host_frac=np.where(np.arange(len(T)) % 2 == 0, 0.5, 1.0)), units.X, units.t, units.F,
                     units.strata, units.kind)
    assert 0 < DP.keep_units(mixed, 30, 0.75).sum() < keep.sum(), "a host share floor drops mixed bins"
    Uk = DP.subset_units(units, keep)
    Uk.X = Uk.X[:, :3]
    edges = DP.parse_bands("0,20,40,80,160")
    assert DP.band_labels(edges) == ["0-20", "20-40", "40-80", "80-160", ">160"]
    assert DP.band_index([0, 19.9, 20, 500], edges).tolist() == [0, 0, 1, 4]
    bands = DP.band_profile(Uk.X, Uk.t, Uk.table["d_structure"].to_numpy(), ["A", "B", "C"], edges)
    assert list(bands.columns) == DP.BAND_COLS
    a = bands[bands.gene == "A"].sort_values("d_start")
    assert a["per10k"].iloc[0] > a["per10k"].iloc[-1] * 1.15, "gene A falls away from the structures"
    assert np.isclose(bands.groupby("gene")["count"].sum()["A"], Uk.X[:, 0].sum())
    assert np.isclose(a["units"].sum(), keep.sum()) and np.allclose(a["per_unit"], a["count"] / a["units"])
    one = a.iloc[0]
    assert np.isclose(one["per10k"], one["count"] / one["exposure"] * 1e4)
    # the trend and the moved-structure null
    S = DP.trend_table(Uk, ["A", "B", "C"], fields, null_n=12, seed=1)
    r = S.set_index("gene")
    assert r.loc["A", "frac_beta"] < 0 and r.loc["A", "frac_z"] < -5 and abs(r.loc["B", "dens_z"]) < 6
    assert r.loc["A", "n_perm"] == 12 and r.loc["A", "frac_p_perm"] <= 2 / 13 and r.loc["A", "n_units"] == keep.sum()
    assert {"frac_null_sd", "dens_null_sd", "dens_p_perm"} <= set(S.columns)
    again = DP.trend_table(Uk, ["A", "B", "C"], fields, null_n=12, seed=1)
    assert again.equals(S), "the null is the same for the same seed"
    assert "n_perm" not in DP.trend_table(Uk, ["A", "B", "C"]).columns
    words = DP.trend_words(S)
    assert words[0].startswith("A: lower farther away") and "moved structures" in words[0]
    masks = list(DP.shuffled_masks(mask, fields.tissue > 0, 3, seed=2))
    assert len(masks) == 3 and all(m.sum() == mask.sum() and m.shape == mask.shape for m in masks)
    # a flat gene shows no trend
    x2, y2, g2, _ = tissue(seed=9, slope=0.0)
    _, f2, u2 = build(x2, y2, g2)
    U2 = DP.subset_units(u2, DP.keep_units(u2, 30))
    U2.X = U2.X[:, :3]
    assert abs(DP.trend_table(U2, ["A", "B", "C"]).set_index("gene").loc["A", "frac_z"]) < 4
    # structures given as polygons: the same four pieces, no threshold
    rings = [np.array([[cx + 22 * np.cos(a_), cy + 22 * np.sin(a_)] for a_ in np.linspace(0, 2 * np.pi, 40)])
             for cx, cy in centres]
    given = DP.polygon_mask(frame, rings)
    _, f3, _ = build(x, y, gene, given=given)
    assert f3.qc["n_structures"] == 4 and f3.qc["n_small_components"] == 0
    assert abs(f3.structures["diameter_um"].mean() - 44) < 4
    # figures
    units.table["keep"] = keep
    p = DP.draw_map(fields, units.table, os.path.join(TMP, "t.map"))
    figs, drawn = DP.draw_bands(bands, os.path.join(TMP, "t"), ["A", "B", "C"])
    assert os.path.getsize(p) > 1000 and all(os.path.getsize(f) > 1000 for f in figs) and drawn == ["A", "B", "C"]
    cap = DP.profile_caption(drawn, "structures marked by S", "molecules", "the box", fields.qc, int(keep.sum()),
                             20.0, edges, S, "s3://b/c.yaml")
    assert "one observation" in cap and "moved-structure null" in cap and "A: lower farther away" in cap
    for bad in ("5,10", "0,10,10", "x"):
        try:
            DP.parse_bands(bad)
            raise AssertionError(bad)
        except DP.DistanceProfileError as e:
            assert "starting at 0" in str(e)
    try:
        DP.make_units("cells", x, y, np.zeros(len(x), int), np.ones(len(x)), fields, 1)
        raise AssertionError("cells need cell ids")
    except DP.DistanceProfileError as e:
        assert "no cell ids" in str(e)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = DP.main(argv)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def stops(argv, words):
    code, _, err = run(argv)
    lines = [ln for ln in err.splitlines() if ln.startswith("error: ")]
    assert code == 2 and len(lines) == 1 and words in lines[0], (code, err)


def check_script():
    punkst = toy.stand_in(TMP)
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    out_dir, work = os.path.join(TMP, "results"), os.path.join(TMP, "work")
    common = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--work", work, "--punkst", punkst, "--out-dir",
              out_dir, "--box", "0,0,400,300", "--genes", "G0a,G0b,NOPE"]
    # the patch of label 1 (gene G1a) is the structure; the host is label 0
    code, out, err = run(common + ["--structure-genes", "G1a", "--model", "toyR", "--host-factors", "0", "--null",
                                   "5", "--bands", "0,40,80,160"])
    assert code == 0, err
    assert "1 structures in the box 0,0,400,300 µm" in out and "no molecule of NOPE" in err
    stem = os.path.join(out_dir, "distance.distance")
    bands = pd.read_csv(f"{stem}.bands.tsv", sep="\t")
    assert list(bands.columns) == DP.BAND_COLS and set(bands["gene"]) == {"G0a", "G0b"}
    assert set(bands["band"]) <= {"0-40", "40-80", "80-160", ">160"} and (bands["units"] > 0).all()
    stats = pd.read_csv(f"{stem}.stats.tsv", sep="\t")
    assert stats["gene"].tolist() == ["G0a", "G0b"] and {"frac_z", "dens_p", "frac_null_sd", "n_perm"} <= set(stats)
    assert (stats["dataset"] == "toy-regions").all() and (stats["n_units"] >= 50).all()
    st = pd.read_csv(f"{stem}.structures.tsv", sep="\t")
    assert len(st) == 1 and abs(st["x_um"][0] - 110) < 8 and abs(st["y_um"][0] - 110) < 8 and "count_G1a" in st
    units = pd.read_csv(f"{stem}.units.tsv", sep="\t")
    assert {"d_structure", "keep", "n_host", "host_frac"} <= set(units.columns)
    for f in (".map.png", ".map.caption.md", ".png", ".pdf", ".caption.md", ".settings.txt"):
        assert os.path.getsize(stem + f) > 0, f
    text = open(f"{stem}.settings.txt").read()
    for words in ("structure sigma: 8 µm (--structure-sigma)", "bin least host molecules: 30", "bin least host "
                  "share: 0.75", "null: 5 moved structures", "tuned on pancreas islets", "shell_surface.py",
                  "structures marked by G1a", "most probable factor 0 of toyR"):
        assert words in text, words
    assert "look at" not in open(f"{stem}.caption.md").read() and "one observation" in open(f"{stem}.caption.md").read()
    # structures from factors, and from a polygon file
    code, out, err = run(common + ["--structure-factors", "1", "--model", "toyR", "--name", "fac", "--no-plot"])
    assert code == 0 and "1 structures" in out, err
    assert not os.path.exists(os.path.join(out_dir, "fac.distance.png"))
    poly = os.path.join(TMP, "masks.geojson")
    ring = [[70, 70], [150, 70], [150, 150], [70, 150], [70, 70]]
    with open(poly, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"Factor": 1}, "geometry": {"type": "MultiPolygon",
                                                                          "coordinates": [[ring]]}},
            {"type": "Feature", "properties": {"Factor": 3}, "geometry": {"type": "Polygon", "coordinates": [
                [[262, 172], [318, 172], [318, 228], [262, 228], [262, 172]]]}}]}, fh)
    code, out, err = run(common + ["--structure-file", poly, "--name", "poly", "--no-plot"])
    assert code == 0 and "2 structures" in out, err
    code, out, err = run(common + ["--structure-file", poly, "--structure-file-factors", "1", "--name", "poly1",
                                   "--no-plot"])
    assert code == 0 and "1 structures" in out, err
    assert "taken as they are" in open(os.path.join(out_dir, "poly1.distance.settings.txt")).read()
    stops(common + ["--structure-file", poly, "--structure-file-factors", "2"], "holds no polygon of the factors")
    stops(common + ["--structure-factors", "1"], "need --model")
    stops(common + ["--structure-genes", "NOPE"], "None of the structure genes")
    stops(common + ["--structure-genes", "G1a", "--structure-min-area", "1e9"], "No structure passes the thresholds")
    stops(common + ["--structure-genes", "G1a", "--min-unit-count", "1e6"], "bins are kept")
    stops(common + ["--structure-genes", "G1a", "--bands", "10,20"], "starting at 0")
    stops(common + ["--structure-genes", "G1a", "--model", "toyR", "--host-factors", "9"], "outside 0 to 3")
    stops(common[:-1] + ["NOPE", "--structure-genes", "G1a"], "None of the genes NOPE")


def main():
    try:
        check_no_scipy_in_the_module()
        check_image_steps()
        check_trend_test()
        check_fields_units_profile()
        check_script()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("OK tests/test_distance_profile.py")


if __name__ == "__main__":
    main()
