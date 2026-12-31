#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (per-region sums in one punkst call). Transform: author.
#   Offline: made-up punkst v0.1.6 output files (tests/fixtures/punkst016), a stand-in for punkst
#   (tests/regions_toy.py) and toy PMTiles (tests/pmtiles_toy.py).
"""cartoagent_lite.roi_sums and the scripts that sum per region: punkst's files are read into the sums; the same
sums come from a molecule table; without punkst the Python reader keeps the molecules `punkst tiles2rois` keeps (a
0.01 µm grid, the outline included, holes left out); the three routes (punkst v0.1.6, punkst v0.1.5, no punkst)
are chosen from what the program found says about itself; composition.py and region_counts.region_tables give the
numbers of punkst's tables.

Run: python3 tests/test_roi_sums.py   (needs numpy, pandas and matplotlib)
"""

import contextlib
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

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import regions_toy as toy  # noqa: E402
import test_molecules as tm  # noqa: E402
from cartoagent_lite import composition as C  # noqa: E402
from cartoagent_lite import pmtiles_read as T  # noqa: E402
from cartoagent_lite import punkst_run as pr  # noqa: E402
from cartoagent_lite import region_counts as rc  # noqa: E402
from cartoagent_lite import roi_sums as rs  # noqa: E402

TMP = tempfile.mkdtemp(prefix="roi-sums-test-")
FIX = os.path.join(TESTS_DIR, "fixtures", "punkst016")
HOLE = {"type": "Polygon", "coordinates": [
    [[230.0, 150.0], [330.0, 150.0], [330.0, 250.0], [230.0, 250.0], [230.0, 150.0]],
    [[260.0, 180.0], [300.0, 180.0], [300.0, 220.0], [260.0, 220.0], [260.0, 180.0]]]}
SQUARE = {"type": "Polygon", "coordinates": [[[60.0, 60.0], [160.0, 60.0], [160.0, 160.0], [60.0, 160.0],
                                              [60.0, 60.0]]]}


def check_arguments():
    a = pr.tiles2rois_args("https://x/genes_all.pmtiles", "r.geojson", "out", ["a-pixel", "b"], [48, 24],
                           pool_id="pooled", features="g.txt", threads=4)
    assert a[:7] == ["tiles2rois", "--pmtiles", "https://x/genes_all.pmtiles", "--geojson", "r.geojson",
                     "--geojson-id-prop", "title"]
    at = a.index("--pmtiles-factor-prefix")
    assert a[at:at + 7] == ["--pmtiles-factor-prefix", "a-pixel", "b", "--K", 48, 24, "--roi-top-rank"]
    assert a[a.index("--roi-max-rank") + 1] == 3 and a[a.index("--roi-pool-id") + 1] == "pooled"
    assert a[a.index("--min-count") + 1] == 0 and a[-2:] == ["--out", "out"]
    plain = pr.tiles2rois_args("u", "r", "o")
    assert "--pmtiles-factor-prefix" not in plain and "--roi-top-rank" not in plain
    try:
        pr.tiles2rois_args("u", "r", "o", ["a"], [])
    except ValueError:
        pass
    else:
        raise AssertionError("one number of factors per model")
    d = pr.prob_dot_paired_args("u", "a-pixel", "b-pixel", 24, 48, "o", roi_file="r.geojson")
    assert d[:3] == ["tile-op", "--prob-dot", "--prob-dot-paired"] and d[d.index("--K") + 1:d.index("--K") + 3] == [24, 48]
    assert d[d.index("--geojson") + 1] == "r.geojson"
    c = pr.cooccurrence_args("u", "o", [5, 10], 500, roi_file="r", window_origin=(100, 200))
    assert c[c.index("--radii") + 1:c.index("--radii") + 3] == [5.0, 10.0]
    assert c[c.index("--window-origin") + 1:c.index("--window-origin") + 3] == [100.0, 200.0]
    assert "--weight-by-count" in c and c[c.index("--window-size") + 1] == 500.0


def check_read():
    s = rs.read(os.path.join(FIX, "t2r"), {"toyR-pixel": "toyR"})
    assert s.regions == ["patch", "left", "empty"] and s.route == "tiles2rois"
    assert s.genes["patch"] == {"GA": 10.0, "GB": 5.0, "GC": 2.0} and s.total("patch") == 17 and s.total("empty") == 0
    f = s.factors[s.factors.roi == "patch"].set_index("K")
    assert set(f.index) == {1, 2, 3, -1} and (f["model"] == "toyR").all()       # '.' is K = -1
    assert f.loc[1, "hard_count"] == 9 and f.loc[3, "soft_mass"] == 6.2 and f.loc[-1, "hard_count"] == 2
    assert (f["total_count"] == 17).all() and (f["unassigned_count"] == 2).all()
    t = s.gene_table("patch", "toyR", "hard_count", 4)
    assert list(t.columns) == ["gene", "0", "1", "2", "3"] and list(t["gene"]) == ["GA", "GB", "GC"]
    m = t.set_index("gene")
    assert list(m.loc["GA"]) == [0, 7, 0, 3] and list(m.loc["GB"]) == [0, 2, 0, 3]
    assert list(m.loc["GC"]) == [0, 0, 0, 0], "a gene with no labelled molecule is a row of zeros"
    soft = s.gene_table("patch", "toyR", "soft_mass").set_index("gene")
    assert np.isclose(soft.loc["GA", "2"], 0.3) and soft.shape[1] == 4
    assert list(s.gene_table("left", "toyR", n_labels=4)["gene"]) == ["GA"], "only the genes of the region"
    # the composition of punkst's sums
    lay = C.Layer("toyR", 4, {1: "one"}, {1: "#ff0000"})
    comp = C.composition_from_sums(s, [lay])
    assert list(dict.fromkeys(comp["roi"])) == ["patch", "left"] and comp.attrs["empty"] == ["empty"]
    p = comp[comp.roi == "patch"].set_index("K")
    assert len(p) == 4 and np.isclose(p["mass"].sum(), 15.0) and np.isclose(p.loc[1, "fraction"], 8.5 / 15)
    assert list(p["n_molecules"]) == [0, 9, 0, 6] and np.isclose(p["coverage"].iloc[0], 15 / 17)
    assert p.loc[1, "name"] == "one" and p.loc[0, "name"] == "0" and (p["total_count"] == 17).all()
    hard = C.composition_from_sums(s, [lay], hard=True)
    assert np.isclose(hard[hard.roi == "patch"]["mass"].sum(), 15.0)
    assert np.isclose(hard[(hard.roi == "patch") & (hard.K == 1)]["fraction"].iloc[0], 9 / 15)
    assert comp.attrs["n_genes"] == {"patch": 3, "left": 1}
    assert np.isclose(comp.attrs["labelled"]["patch"]["toyR"], 15 / 17, atol=1e-6)
    try:
        rs.read(os.path.join(TMP, "nothing"))
    except rs.SumsError as e:
        assert "could not be read" in str(e)
    else:
        raise AssertionError("missing files must stop")


def check_from_table():
    df = pd.DataFrame({"gene": ["GA", "GA", "GB", "GB"], "count": [1, 2, 1, 1],
                       "m_K1": [0, 1, 1, -1], "m_P1": [0.6, 0.9, 1.0, 0.0],
                       "m_K2": [1, 0, -1, -1], "m_P2": [0.4, 0.1, 0.0, 0.0],
                       "m_K3": [-1, -1, -1, -1], "m_P3": [0.0, 0.0, 0.0, 0.0]})
    s = rs.from_table({"r": df}, {"m": "model"})
    f = s.factors.set_index("K")
    assert s.genes["r"] == {"GA": 3.0, "GB": 2.0} and (f["total_count"] == 5).all()
    assert f.loc[0, "hard_count"] == 1 and f.loc[1, "hard_count"] == 3 and f.loc[-1, "hard_count"] == 1
    assert np.isclose(f.loc[0, "soft_mass"], 0.6 + 0.2) and np.isclose(f.loc[1, "soft_mass"], 0.4 + 1.8 + 1.0)
    assert np.isclose(f.loc[1, "p1_mass"], 1.8 + 1.0) and (f["unassigned_count"] == 1).all()
    g = s.gene_table("r", "model", "soft_mass").set_index("gene")
    assert np.isclose(g.loc["GA", "0"], 0.8) and np.isclose(g.loc["GB", "1"], 1.0)


def check_inside_rule():
    """punkst tiles2rois' rule on single points: the outline counts, a hole does not, the outline of a hole does,
    and a point outside the box of the corners is out even when the 0.01 µm grid would move it onto the edge."""
    path = os.path.join(TMP, "hole.geojson")
    with open(path, "w") as fh:
        json.dump({"type": "Feature", "properties": {}, "geometry": HOLE}, fh)
    polys = T.load_roi_polygons(path)
    assert len(polys) == 1 and len(polys[0]) == 2
    pts = {"inside": (240.0, 160.0, True), "in the hole": (280.0, 200.0, False), "on the outline": (230.0, 200.0, True),
           "a corner": (330.0, 250.0, True), "on the hole's outline": (260.0, 200.0, True),
           "outside": (229.9, 200.0, False), "just outside the box": (229.996, 200.0, False),
           "just inside": (230.004, 200.0, True), "just inside the hole": (260.02, 200.0, False),
           "on the hole's outline after the grid": (260.004, 200.0, True)}
    x = np.array([v[0] for v in pts.values()])
    y = np.array([v[1] for v in pts.values()])
    got = T.inside_rois(x, y, polys)
    for (name, (_x, _y, want)), g in zip(pts.items(), got):
        assert bool(g) == want, name
    # a slanted edge: a point within 0.005 µm of it lands on it and counts
    tri = [[np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 0.0]])]]
    assert list(T.inside_rois(np.array([5.0, 5.0, 5.0]), np.array([5.0, 5.004, 5.02]), tri)) == [True, True, False]
    # two polygons: their union
    two = polys + [[np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0], [0.0, 0.0]])]]
    assert list(T.inside_rois(np.array([5.0, 280.0, 240.0]), np.array([5.0, 200.0, 160.0]), two)) == [True, False, True]


def check_python_read_follows_the_hole():
    """The Python reader of two pixel models (composition.molecule_table, rule "rois", the route of crosstab.py
    without punkst) leaves a hole out; a region whose hole was added since an earlier read in the same --work folder
    is read again, and one whose outline and hole did not change is not. (Until 2026-12-30 in
    tests/test_table_holes.py.)"""
    from cartoagent_lite import regions as R
    path, _kept = tm.toy_archive(os.path.join(TMP, "holes-data"))
    saved, R.molecules_source = R.molecules_source, lambda catalog: path
    try:
        catalog, _ = C._open(toy.ADDR, toy.TOY)
        outer = [[230.0, 150.0], [330.0, 150.0], [330.0, 250.0], [230.0, 250.0], [230.0, 150.0]]
        hole = [[260.0, 180.0], [300.0, 180.0], [300.0, 220.0], [260.0, 220.0], [260.0, 180.0]]

        def reg(rings):
            return [("ring", [("ring", {"type": "Feature", "properties": {"title": "ring"},
                                        "geometry": {"type": "Polygon", "coordinates": rings}})])]
        n = {}
        for tag, rings, work in (("plain", [outer], "A"), ("holed", [outer, hole], "A"), ("fresh", [outer, hole], "B"),
                                 ("again", [outer, hole], "A"), ("plain again", [outer], "A")):
            said = []
            t = C.molecule_table(None, catalog, ["toyR"], reg(rings), os.path.join(TMP, "mt" + work), rule="rois",
                                 say=said.append)
            n[tag] = (len(t), "(read earlier)" in said[-1])
    finally:
        R.molecules_source = saved
    assert n["holed"][0] < n["plain"][0] and not n["holed"][1], ("a hole added: read again", n)
    assert n["holed"][0] == n["fresh"][0], n
    assert n["again"] == (n["holed"][0], True), ("the same outline and hole: the earlier table", n)
    assert n["plain again"] == (n["plain"][0], False), ("the hole removed: read again", n)


def _hole_count(kept):
    def box(m, b):
        return b[0] < m[0] < b[2] and b[1] < m[1] < b[3]
    return [m for m in kept if box(m, (230, 150, 330, 250)) and not box(m, (260, 180, 300, 220))]


def check_python_route():
    """Without punkst the sums are read with Python by the same rule: a region with a hole, two regions that
    overlap (a molecule counts in both), and their union (each molecule once)."""
    path, kept = tm.toy_archive(os.path.join(TMP, "data"))
    shifted = {"type": "Polygon", "coordinates": [[[100.0, 100.0], [200.0, 100.0], [200.0, 200.0], [100.0, 200.0],
                                                   [100.0, 100.0]]]}
    regions = [("ring", [("ring", {"geometry": HOLE})]), ("square", [("square", {"geometry": SQUARE})]),
               ("shifted", [("shifted", {"geometry": shifted})])]
    assert rs.route(None) == "python"
    said = []
    s = rs.sums(None, path, regions, {"toyR": toy.DECODE}, {"toyR": 4}, os.path.join(TMP, "py", "sums"),
                say=said.append)
    assert s.route == "python" and s.regions == ["ring", "square", "shifted"] and len(said) == 3
    want = {"ring": _hole_count(kept),
            "square": [m for m in kept if 60 < m[0] < 160 and 60 < m[1] < 160],
            "shifted": [m for m in kept if 100 < m[0] < 200 and 100 < m[1] < 200]}
    assert len(want["ring"]) > 100 and len(want["square"]) > 300
    for name, mols in want.items():
        got = s.total(name)
        assert abs(got - len(mols)) <= 2, (name, got, len(mols))     # a molecule within 0.05 µm of an edge may differ
        f = s.factors[(s.factors.roi == name) & (s.factors.K >= 0)].set_index("K")["hard_count"]
        for k in range(4):
            assert abs(float(f.get(k, 0.0)) - sum(1 for m in mols if m[3] == k)) <= 2, (name, k)
    both = [m for m in kept if 100 < m[0] < 160 and 100 < m[1] < 160]
    assert len(both) > 50
    pooled = rs.sums(None, path, regions[1:], {"toyR": toy.DECODE}, {"toyR": 4}, os.path.join(TMP, "py", "pool"),
                     pool_id="pooled")
    assert pooled.regions == ["pooled"]
    union = len(want["square"]) + len(want["shifted"]) - len(both)
    assert abs(pooled.total("pooled") - union) <= 3, (pooled.total("pooled"), union)
    assert s.total("square") + s.total("shifted") > pooled.total("pooled") + 50, "a molecule in two regions: twice"
    # the gene filter
    one = rs.sums(None, path, regions[1:2], {"toyR": toy.DECODE}, {"toyR": 4}, os.path.join(TMP, "py", "gene"),
                  genes=[want["square"][0][2]])
    assert list(one.genes["square"]) == [want["square"][0][2]]


def check_hole_warning():
    """With punkst v0.1.5 the molecule table also counts the molecules inside a hole: one line says that the
    v0.1.5 route is used, and one more names the regions with a hole, only when there is one."""
    regions = [("ring", [("ring", {"geometry": HOLE})]), ("left", [("left", {"geometry": SQUARE})]),
               ("multi", [("a", {"geometry": SQUARE}), ("b", {"geometry": {"type": "MultiPolygon",
                                                                       "coordinates": [HOLE["coordinates"]]}})])]
    assert rs.with_holes(regions) == ["ring", "multi"]
    assert rs.with_holes(regions[1:2]) == [] and rs.hole_line(regions[1:2]) is None
    one = rs.hole_line(regions[:2])
    assert one.startswith("Warning: Region ring has a hole") and "left" not in one and "too high" in one
    assert "v0.1.6 or newer leaves the hole out, which is correct" in one
    assert "Regions ring and multi have a hole" in rs.hole_line(regions)
    said = []
    note = lambda fmt, *a: said.append(fmt % a)  # noqa: E731
    assert rs.old_punkst_notes(regions[1:2], note) is None and said == [rs.OLD_PUNKST_LINE]
    said.clear()
    rs.old_punkst_notes(regions, note)
    assert said[0] == rs.OLD_PUNKST_LINE and len(said) == 2 and "ring and multi" in said[1]
    assert "counts the molecules inside the hole" in rs.OLD_PUNKST_LINE and "outline" not in rs.OLD_PUNKST_LINE
    assert "sum per region in one call" in rs.OLD_PUNKST_LINE, "crosstab.py and compare_models.py reword it"
    # the molecule table read for another reason (a -cell layer, --groups): no v0.1.5 line, but the hole is named
    said.clear()
    assert rs.table_notes(regions[1:2], note, old_punkst=False) is None and said == []
    warn = rs.table_notes(regions, note, old_punkst=False)
    assert said == [warn] and "Regions ring and multi have a hole" in warn and rs.TABLE_READER in warn
    assert "counts the molecules inside the hole" in warn and "v0.1.5" not in warn and rs.SUMS_FIX in warn
    said.clear()
    rs.table_notes(regions, note, old_punkst=True)
    assert said[0] == rs.OLD_PUNKST_LINE and len(said) == 2, "punkst v0.1.5: the same two lines as old_punkst_notes"


def run(script, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = script.main(argv)
    return code, out.getvalue(), err.getvalue()


def check_routes_and_scripts():
    """The stand-in answers as punkst v0.1.5 (the molecule table, one note) or as v0.1.6 (one tiles2rois call):
    composition.py and region_tables give the numbers of punkst's tables on the v0.1.6 route."""
    mol = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    punkst = toy.stand_in(TMP)
    os.environ["FAKE_PUNKST_SOURCE"] = mol
    log = os.path.join(TMP, "punkst.log")
    os.environ["FAKE_PUNKST_LOG"] = log
    roi = os.path.join(TMP, "two.geojson")
    with open(roi, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"title": "patch"}, "geometry": HOLE},
            {"type": "Feature", "properties": {"title": "left"}, "geometry": SQUARE}]}, fh)
    base = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--models", "toyR", "--rois", roi, "--punkst", punkst]
    try:
        # v0.1.5: the molecule table, and one note that says so
        pr._OPTIONS.clear()
        assert rs.route(punkst) == "molecules"
        out15 = os.path.join(TMP, "out15")
        code, out, err = run(C, base + ["--out-dir", out15, "--work", os.path.join(TMP, "w15"), "--no-plot"])
        assert code == 0, err
        assert err.count("punkst found is v0.1.5") == 1, err
        calls = open(log).read()
        assert "export-pmtiles" in calls and "tiles2rois" not in calls
        st = open(os.path.join(out15, "toyR.composition.settings.txt")).read()
        assert "punkst export-pmtiles" in st and "0.1 µm grid" in st
        try:
            rs.sums(punkst, "u", [], {}, {}, os.path.join(TMP, "x"))
        except rs.SumsError as e:
            assert "older than v0.1.6" in str(e) and str(e).count(".") >= 1
        else:
            raise AssertionError("sums with a v0.1.5 punkst must stop")
        # v0.1.6: one tiles2rois call, punkst's numbers
        os.environ["FAKE_PUNKST_V016"] = FIX
        pr._OPTIONS.clear()
        os.remove(log)
        assert rs.route(punkst) == "tiles2rois" and pr.has_v016(punkst, "tile-op") and pr.has_v016(punkst, "cooccurrence")
        out16 = os.path.join(TMP, "out16")
        code, out, err = run(C, base + ["--out-dir", out16, "--work", os.path.join(TMP, "w16")])
        assert code == 0, err
        calls = open(log).read().splitlines()
        assert len(calls) == 1 and calls[0].startswith("tiles2rois ") and "--roi-top-rank" in calls[0], calls
        assert "--pmtiles-factor-prefix toyR-pixel --K 4" in calls[0]
        sent = json.load(open(calls[0].split("--geojson ")[1].split(" ")[0]))
        assert [f["properties"]["title"] for f in sent["features"]] == ["patch", "left"]
        assert len(sent["features"][0]["geometry"]["coordinates"][0]) == 2, "the hole goes to punkst"
        comp = pd.read_csv(os.path.join(out16, "toyR.composition.tsv"), sep="\t")
        p = comp[comp.roi == "patch"].set_index("K")
        assert np.isclose(p.loc[1, "mass"], 8.5) and np.isclose(p.loc[3, "fraction"], 6.2 / 15) and p.loc[1, "n_molecules"] == 9
        assert (p["total_count"] == 17).all() and set(comp["roi"]) == {"patch", "left"}
        summ = pd.read_csv(os.path.join(out16, "toyR.composition.summary.tsv"), sep="\t")
        assert list(summ["n_genes"]) == [3, 1] and list(summ["total_count"]) == [17, 4]
        st = open(os.path.join(out16, "toyR.composition.settings.txt")).read()
        assert "one punkst tiles2rois call" in st and "0.01 µm grid" in st and "molecule table" not in st
        assert sorted(n for n in os.listdir(out16) if n.endswith(".png")) == ["toyR.composition.png"]
        # --hard: punkst's hard counts
        code, out, err = run(C, base + ["--out-dir", out16 + "h", "--work", os.path.join(TMP, "w16"), "--hard",
                                        "--no-plot"])
        assert code == 0, err
        h = pd.read_csv(os.path.join(out16 + "h", "toyR.composition.tsv"), sep="\t")
        assert list(h[h.roi == "patch"]["mass"]) == [0, 9, 0, 6]
        # the gene-by-label counts of regions (dotplot.py --rois, region_names.py)
        catalog, _ = C._open(toy.ADDR, toy.TOY)
        tables, plan, exports = rc.region_tables(punkst, catalog, "toyR", [roi], os.path.join(TMP, "w16b"),
                                                 pool=False, n_labels=4)
        assert exports == {} and [n for n, _ in plan] == ["patch", "left"]
        assert list(tables["patch"].set_index("gene").loc["GA"]) == [0, 7, 0, 3]
        got = rc.region_gene_counts(punkst, catalog, [roi], os.path.join(TMP, "w16c"))
        assert got == {"patch": {"GA": 10.0, "GB": 5.0, "GC": 2.0}, "left": {"GA": 4.0}}
    finally:
        for k in ("FAKE_PUNKST_V016", "FAKE_PUNKST_LOG", "FAKE_PUNKST_SOURCE"):
            os.environ.pop(k, None)
        pr._OPTIONS.clear()


def main():
    checks = [check_arguments, check_read, check_from_table, check_inside_rule, check_python_read_follows_the_hole,
              check_python_route, check_hole_warning, check_routes_and_scripts]
    try:
        for check in checks:
            check()
            print(f"  ok: {check.__name__[6:]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
        shutil.rmtree(tm.TMP, ignore_errors=True)
    print(f"PASS tests/test_roi_sums.py ({len(checks)} checks)")


if __name__ == "__main__":
    main()
