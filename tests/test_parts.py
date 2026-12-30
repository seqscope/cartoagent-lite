#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-30 (chosen molecules, parts of a region, tables of several Samples).
#   Transform: author. Offline: made-up molecule tables and stand-ins for punkst (tests/regions_toy.py,
#   tests/punkst_sums_toy.py).
"""The steps on a molecule table that composition, crosstab and cartoagent's pseudobulk share (cartoagent_lite.molecules:
masks, parts, holes, several regions as one), the composition tables of several Samples and the relative shares (cartoagent_lite.composition:
stack, pool_samples, share_names, label_lists, add_relative), a crosstab read as a composition
(cartoagent_lite.crosstab.as_composition), and the options --mask, --mask-not, --by, --pool, --exclude-labels and
--within of the two scripts.

Run: python3 tests/test_parts.py   (needs numpy, pandas and matplotlib)
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import punkst_sums_toy as t2r  # noqa: E402
import regions_toy as toy  # noqa: E402
import test_crosstab as tc  # noqa: E402
from cartoagent_lite import composition as C, crosstab as X, molecules as M  # noqa: E402

TMP = tc.TMP


def stops(words, error, fn, *a, **k):
    try:
        fn(*a, **k)
    except error as e:
        assert words in str(e), f"{words!r} not in {e}"
        assert "\n" not in str(e)
    else:
        raise AssertionError(f"no stop: {words}")


def table(roi="r1"):
    return pd.DataFrame({"x": np.arange(6.0), "y": 0.0, "gene": list("AABBCA"), "count": 1, "roi": roi,
                         "d": [-1, 0, 1.9, 2, 5, np.nan], "cell_id": ["c1", "c1", "c2", "UNASSIGNED", None, "c2"],
                         "m_K1": [0, 0, 1, 1, 2, -1], "m_P1": [1.0] * 5 + [0.0]})


# ---------------------------------------------------------------- masks

def check_parse():
    assert M.parse_masks(["a-cell:2,3"], ["b:1"]) == [("a-cell", {2, 3}, True), ("b", {1}, False)]
    stops("--mask needs LAYER:K,K with integer K, got 'x'", M.MoleculesError, M.parse_masks, ["x"])
    stops("--mask-not needs LAYER:K,K with integer K, got 'm:a'", M.MoleculesError, M.parse_masks, [], ["m:a"])
    assert M.parse_by(None) == (None, []) and M.parse_by("in_cell") == ("in_cell", [])
    assert M.parse_by("d:0,2.5") == ("d", [0.0, 2.5])
    for bad in ("d:", "d:2,0", "d:0,x", "d:1,1"):
        stops("cut points are increasing numbers", M.MoleculesError, M.parse_by, bad)
    assert M.cut_names([0, 2.5, 1000000]) == ["<0", "0..2.5", "2.5..1000000", ">=1000000"]


def check_restrict():
    t = table()
    t["count"] = [1, 2, 1, 1, 1, 3]
    t.attrs["route"] = "x"
    keep, steps = M.restrict(t, M.parse_masks(["m:0,2"]))
    drop, steps2 = M.restrict(t, M.parse_masks([], ["m:0,2"]))
    assert steps == {"read": 9.0, "mask m:0,2": 4.0} and steps2 == {"read": 9.0, "mask-not m:0,2": 5.0}
    assert sorted(keep["x"].tolist() + drop["x"].tolist()) == t["x"].tolist(), "the two parts are the table"
    assert -1 in set(drop["m_K1"]) and -1 not in set(keep["m_K1"]), "no label: passes --mask-not, fails --mask"
    assert keep.attrs == drop.attrs == {"route": "x"}
    both, steps3 = M.restrict(t, M.parse_masks(["m:0,1"], ["m:1"]))
    assert set(both["m_K1"]) == {0} and list(steps3.values()) == [9.0, 5.0, 3.0]
    stops("no columns for layer 'z'", M.MoleculesError, M.restrict, t, [("z", {1}, True)])


# ---------------------------------------------------------------- parts

def check_split():
    t = table()
    t.attrs["layers"] = ["m"]
    out, parts, empty = M.split(t, "d", [0, 2])
    assert out.groupby("roi", sort=False, observed=True)["count"].sum().to_dict() == \
        {"r1 d<0": 1, "r1 d 0..2": 2, "r1 d>=2": 2, "r1 d=NA": 1}, "a value at a cut goes to the upper part"
    assert list(parts) == list(dict.fromkeys(out["roi"])) and list(parts.values())[1] == ("r1", "d", "0..2")
    assert empty == [] and out.attrs == {"layers": ["m"]} and len(out) == len(t)
    two = pd.concat([table("b").iloc[:2], table("a")], ignore_index=True)
    out, parts, empty = M.split(two, "d", [0, 2])
    assert [v[0] for v in parts.values()] == ["b"] * 2 + ["a"] * 4 and empty == ["b d>=2"]
    assert out[out["roi"] == "a d 0..2"]["x"].tolist() == [1.0, 2.0], "the rows of a part keep their order"
    # without cut points: one part per value, numbers in the order of numbers, NA last; as a category too
    t["n"] = [10, 9, 9, 100, None, 10]
    for col in (t["n"], t["n"].astype("category"), pd.Series(["10", "9", "9", "100", "NA", "10"])):
        out, parts, _ = M.split(t.assign(n=col), "n")
        assert [v[2] for v in parts.values()] == ["9", "10", "100", "NA"], parts
    out, parts, _ = M.split(t, "in_cell")
    assert out["roi"].value_counts(sort=False).to_dict() == {"r1 in_cell=yes": 4, "r1 in_cell=no": 2}
    out, parts, empty = M.split(t, "gene", order=["C", "A", "Z", "B"])
    assert [v[2] for v in parts.values()] == ["C", "A", "B"] and empty == ["r1 gene=Z"]
    stops("carry no cell ids", M.MoleculesError, M.split, t.assign(cell_id=None), "in_cell")
    stops("no such column", M.MoleculesError, M.split, t, "zz")
    stops("the column holds no numbers", M.MoleculesError, M.split, t.assign(w=list("abcdef")), "w", [0])
    many = pd.DataFrame({"count": 1, "roi": "r", "v": np.arange(60) / 7})
    stops("--by v has 60 different values: give cut points, e.g. --by v:0,5", M.MoleculesError, M.split, many, "v")
    got = M.merge_parts([{"r d>=2": ("r", "d", ">=2")}, {"r d=NA": ("r", "d", "NA"), "r d<0": ("r", "d", "<0")}], [0, 2])
    assert [v[2] for v in got.values()] == ["<0", ">=2", "NA"]
    res = M.add_parts(pd.DataFrame({"roi": ["r d<0"], "v": [1]}), got)
    assert list(res.columns) == ["roi", "v", "region", "by", "part"] and res["part"].tolist() == ["<0"]
    assert list(M.add_parts(pd.DataFrame({"roi": ["r"]}), {}).columns) == ["roi"]


def check_holes():
    outer = np.array([[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]], float)
    hole = np.array([[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]], float)
    x, y = [5, 4, 1, 20], [5, 5, 1, 20]
    assert M.outside_holes(x, y, [[outer, hole]]).tolist() == [False, True, True, True]
    cover = np.array([[3, 3], [7, 3], [7, 7], [3, 7], [3, 3]], float)
    assert M.outside_holes(x, y, [[outer, hole], [cover]]).all(), "another part of the region covers the hole"
    assert M.outside_holes(x, y, [[outer]]).all()


# ---------------------------------------------------------------- several regions as one

def check_pool_regions():
    # x = 1 lies in three regions, x = 2 in two, and two molecules of region a have one position and gene
    t = pd.DataFrame([(1, "A", 2, "a"), (3, "B", 1, "a"), (3, "B", 5, "a"), (2, "A", 1, "b"), (1, "A", 2, "b"),
                      (1, "A", 2, "c"), (2, "A", 1, "c"), (2, "B", 1, "c")], columns=["x", "gene", "count", "roi"])
    t["y"] = 0.0
    t.attrs["layers"] = ["m"]
    once, dropped, shared = M.pool_regions(t, "P")
    assert dropped == 3 and shared == 3, "molecules (count), each named once however many regions hold it"
    assert once["count"].sum() == 10 and set(once["roi"]) == {"P"} and once.attrs == {"layers": ["m"]}
    each, dropped, again = M.pool_regions(t, "P", per_region=True)
    assert dropped == 0 and again == shared and each["count"].sum() == t["count"].sum() and len(each) == len(t)
    alone = t.iloc[:4]
    a, b = M.pool_regions(alone, "P"), M.pool_regions(alone, "P", per_region=True)
    pd.testing.assert_frame_equal(a[0], b[0])
    assert a[1:] == b[1:] == (0, 0.0) and a[0]["x"].tolist() == alone["x"].tolist(), "no overlap: the rows as they are"
    assert M.pool_regions(t[t.roi == "a"], "P")[1:] == (0, 0.0)

    def box(x0, x1):
        return [[x0, 0], [x1, 0], [x1, 10], [x0, 10], [x0, 0]]
    regions = [[[box(0, 6), box(2, 5)]], [[box(4, 9)]], [[box(20, 30)], [box(5.5, 7)]]]
    assert M.in_several([1, 3, 4.5, 5.2, 5.8, 8, 25], [5] * 7, regions).tolist() == [False, False, False, True, True, False,
                                                                                    False], "a hole is outside"
    assert M.overlap_text("--pool", 1, False) == (
        "--pool: 1 molecule lies in more than one region; such a molecule is counted once (--count-overlaps counts it once "
        "in every region that holds it)")
    assert M.overlap_text("--pool-samples", "an area of 9 µm²", True) == (
        "--pool-samples: an area of 9 µm² lies in more than one region; a molecule there is counted once in every region "
        "that holds it (--count-overlaps)")


def check_add_regions():
    """The sums of punkst per region added up are the sums of the regions' molecules put together."""
    from cartoagent_lite import roi_sums as RS
    t1, t2 = molecules(60, 3, 5), molecules(40, 3, 6)
    none = t2.assign(m_K1=-1, m_K2=-1, m_P1=0.0, m_P2=0.0)
    lays = [C.Layer("m", 3), C.Layer("s", 2)]
    got = C.add_regions(RS.from_table({"a": t1, "b": t2, "c": none, "d": t1.iloc[:0]}, {"m": "m", "s": "s"}), "P")
    ref = RS.from_table({"P": pd.concat([t1, t2, none], ignore_index=True)}, {"m": "m", "s": "s"})
    for hard in (False, True):
        a, b = (C.composition_from_sums(s, lays, hard=hard) for s in (got, ref))
        pd.testing.assert_frame_equal(a, b, rtol=1e-12)
        assert a.attrs == b.attrs, "genes and labelled shares too"
        one, two = (s.gene_table("P", "m", "hard_count" if hard else "soft_mass", 3) for s in (got, ref))
        pd.testing.assert_frame_equal(one, two, rtol=1e-12)


# ---------------------------------------------------------------- the tables of several Samples

def molecules(n, k, seed, roi="all"):
    rng = np.random.default_rng(seed)
    k1 = rng.integers(-1, k, n)
    p1 = np.where(k1 >= 0, rng.uniform(0.5, 1, n), 0.0)
    return pd.DataFrame({"gene": rng.choice(list("ab"), n), "count": rng.integers(1, 4, n), "roi": roi, "m_K1": k1,
                         "m_P1": p1, "m_K2": np.where(k1 >= 0, (k1 + 1) % k, -1), "m_P2": np.where(k1 >= 0, 1 - p1, 0),
                         "m_K3": -1, "m_P3": 0.0, "s_K1": rng.integers(0, 2, n), "s_P1": 1.0})


def check_stack_and_pool():
    t1, t2 = molecules(50, 2, 1), molecules(70, 3, 2)
    l1 = [C.Layer("m", 2, {0: "zero"}, {0: "#ff0000"}), C.Layer("s", 2)]
    l2 = [C.Layer("m", 3, {1: "one", 2: "two"}, {2: "#0000ff"}), C.Layer("s", 2)]
    a = C.composition(t1, l1, identity={"sample": "A", "dataset": "d"})
    b = C.composition(t2, l2, identity={"sample": "B", "dataset": "d"})
    s = C.stack([a, b], shared=["m"])
    row = s[(s["sample"] == "A") & (s.layer == "m") & (s.K == 2)]
    assert len(row) == 1 and row["mass"].iloc[0] == 0 and row["fraction"].iloc[0] == 0
    assert row["n_molecules"].iloc[0] == 0 and row["total_count"].iloc[0] == a["total_count"].iloc[0]
    assert row["name"].iloc[0] == "two" and row["color"].iloc[0] == "#0000ff"
    assert s[(s.layer == "m") & (s.K == 0)]["name"].tolist() == ["zero", "zero"], "one name for one label"
    assert list(s.columns) == list(a.columns) and len(s) == 2 * (3 + 2)
    plain = C.stack([a, b])
    assert plain.equals(pd.concat([a, b], ignore_index=True)), "not shared: the tables as they are"
    pooled = C.pool_samples([a, b], "both", shared=["m", "s"])
    ref = C.composition(pd.concat([t1, t2], ignore_index=True),
                        [C.Layer("m", 3, {0: "zero", 1: "one", 2: "two"}, {0: "#ff0000", 2: "#0000ff"}), l2[1]],
                        identity={"sample": "both", "dataset": "d"})
    pd.testing.assert_frame_equal(pooled, ref, check_dtype=False, rtol=1e-12)
    missing = b.assign(n_molecules=pd.array([pd.NA] * len(b), dtype="Int64"))
    assert C.pool_samples([a, missing], "x", shared=["m"])["n_molecules"].isna().sum() >= 3
    one = C.pool_samples([a, b.assign(roi="p2"), a.assign(roi="p2")], "x", ["m"], rois=["p2", "all"])
    assert list(dict.fromkeys(one["roi"])) == ["p2", "all"], "the order of the regions given"


def check_relative():
    t = pd.DataFrame({"roi": "r", "layer": ["m"] * 4 + ["s"], "K": [0, 1, 2, 3, 0], "name": list("abcde"),
                      "mass": [5.0, 3.0, 1.0, 1.0, 4.0], "fraction": [0.5, 0.3, 0.1, 0.1, 1.0]})
    spec = C.parse_relative(["m:0,3"], [])
    out = C.add_relative(t, spec)
    assert np.allclose(out["fraction_rel"].iloc[1:3], [0.75, 0.25]) and out["fraction_rel"].isna().sum() == 3
    assert out["fraction_rel_of"].tolist() == ["labelled mass without labels 0, 3"] * 4 + [""]
    assert out["fraction"].equals(t["fraction"]), "the share of all labelled mass stays"
    inn = C.add_relative(t, C.parse_relative([], ["m:1,2"]))
    assert np.allclose(inn["fraction_rel"].iloc[1:3], [0.75, 0.25]) and "mass of labels 1, 2" in inn["fraction_rel_of"][0]
    assert C.add_relative(t, {}) is t
    # label groups stay or go whole
    g = t.iloc[:2].assign(mass=[8.0, 2.0])                  # group 0 = labels 0, 1; group 1 = labels 2, 3
    gm = {"m": {0: 0, 1: 0, 2: 1, 3: 1}}
    assert C.add_relative(g, C.parse_relative(["m:0,1"]), gm)["fraction_rel"].tolist()[1] == 1.0
    stops("stays or goes whole", C.CompositionError, C.add_relative, g, C.parse_relative(["m:0"]), gm)
    stops("9 is not a label of m (0..3)", C.CompositionError, C.add_relative, t, C.parse_relative(["m:9"]))
    stops("no label is left", C.CompositionError, C.add_relative, t, C.parse_relative(["m:0,1,2,3"]))
    stops("zz is not one of the layers", C.CompositionError, C.add_relative, t, C.parse_relative(["zz:0"]))
    stops("name the layer m twice", C.CompositionError, C.parse_relative, ["m:0"], ["m:1"])


def check_label_lists():
    t = pd.DataFrame({"roi": "r", "layer": "m", "K": [3, 0, 1, 2], "fraction": [0.05, 0.5, 0.3, 0.15]})
    assert C.label_lists(t, 0.15).to_dict("records") == [{"name": "m", "ks": "0,1,2", "n": 3}]
    two = C.label_lists(pd.concat([t, t.assign(roi="q")]), 0.4)
    assert two["name"].tolist() == ["r m", "q m"] and two["ks"].tolist() == ["0", "0"]


def check_as_composition():
    ct = X.crosstab(tc.table(), tc.LC, tc.LM)
    comp = X.as_composition(X.add_colors(ct, tc.LC.colors, tc.LM.colors))
    assert set(C.COMPOSITION_COLS) <= set(comp.columns) and set(comp["roi"]) == {"cellA", "cellB"}
    assert np.allclose(comp.groupby("roi")["fraction"].sum(), 1) and set(comp["layer"]) == {"m"}
    assert np.isclose(comp[comp.roi == "cellA"]["total_count"].iloc[0], 3.0) and comp["n_molecules"].isna().all()
    assert comp["color"].tolist()[0] == "#ff0000"
    same = X.crosstab(tc.table(), C.Layer("c", 2, {0: "x", 1: "x"}), tc.LM, hard=True)
    comp = X.as_composition(same)
    assert set(comp["roi"]) == {"0:x", "1:x"} and comp["n_molecules"].notna().all()
    two = X.as_composition(pd.concat([ct, ct.assign(roi="r2")], ignore_index=True))
    assert set(two["roi"]) == {"r1 cellA", "r1 cellB", "r2 cellA", "r2 cellB"}
    assert np.allclose(two.groupby("roi")["fraction"].sum(), 1)


# ---------------------------------------------------------------- the scripts

def check_scripts():
    folder, mol, ctab = tc.toy_dataset()
    os.environ["FAKE_PUNKST_SOURCE"], os.environ["FAKE_PUNKST_CELLS"] = mol, ctab
    os.makedirs(os.path.join(TMP, "q15"))
    punkst = t2r.stand_in(os.path.join(TMP, "q16"), toy.stand_in(os.path.join(TMP, "q15")))
    ring = os.path.join(TMP, "ring.geojson")
    with open(ring, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"title": "ring"}, "geometry": {"type": "Polygon", "coordinates": [
                [[60, 60], [260, 60], [260, 160], [60, 160], [60, 60]],
                [[100, 90], [140, 90], [140, 130], [100, 130], [100, 90]]]}}]}, fh)
    res = os.path.join(TMP, "parts")
    base = ["--dataset", tc.ADDR, "--catalog-dir", folder, "--rois", ring, "--box", "low=200,20,300,120", "--out-dir",
            res, "--work", os.path.join(TMP, "parts-work"), "--punkst", punkst, "--no-plot"]

    def comp(name, *more, models="toyR"):
        code, out, err = tc.run(C.main, base + ["--models", models, "--name", name, *more])
        assert code == 0, err
        return pd.read_csv(os.path.join(res, f"{name}.composition.tsv"), sep="\t"), err, \
            open(os.path.join(res, f"{name}.composition.settings.txt")).read()

    whole, _, _ = comp("whole")
    assert list(whole.columns) == C.COMPOSITION_COLS + ["total_count", "labeled_mass"], "nothing new without an option"
    # a mask is the row of the crosstab of the two layers; the parts add up to the region, hole left out
    masked, err, said = comp("masked", "--mask", "toyC-cell:1")
    assert "has a hole" not in err and "mask toyC-cell:1: " in said and "inside the holes" in said, said
    code, out, err = tc.run(X.main, base + ["--a", "toyC-cell", "--b", "toyR", "--by", "in_cell", "--name", "x"])
    assert code == 0, err
    ct = pd.read_csv(os.path.join(res, "x.crosstab.tsv"), sep="\t")
    assert list(ct.columns)[-3:] == ["region", "by", "part"] and set(ct["part"]) == {"yes", "no"}
    code, out, err = tc.run(X.main, base + ["--a", "toyC-cell", "--b", "toyR", "--mask", "toyC-cell:1,2", "--name", "y"])
    assert code == 0, err
    row = pd.read_csv(os.path.join(res, "y.crosstab.tsv"), sep="\t").query("roi == 'ring' and K_a == 1")
    mine = masked[(masked.roi == "ring") & (masked.mass > 0)]
    assert np.allclose(mine["mass"], row["joint"], rtol=1e-4) and np.allclose(mine["fraction"], row["frac_of_a"], rtol=1e-4)
    split, _, _ = comp("split", "--by", "in_cell")
    assert list(split.columns)[-3:] == ["region", "by", "part"] and split["roi"].iloc[0] == "ring in_cell=yes"
    for roi in ("ring", "low"):
        parts = split[split.region == roi].groupby("K")["mass"].sum()
        assert np.allclose(parts, whole[whole.roi == roi]["mass"], rtol=1e-4), roi
    # pooled: a molecule in both regions counts once; one punkst call, or the table
    pooled, _, said = comp("pooled", "--pool", "both")
    assert set(pooled["roi"]) == {"both"} and "one punkst tiles2rois call" in said and "counted once" in said
    total = whole.drop_duplicates("roi")["total_count"].sum()
    assert max(whole["total_count"]) < pooled["total_count"].iloc[0] < total, "the two regions overlap"
    table_, _, said = comp("pooled2", "--pool", "both", models="toyR,toyC-cell")
    assert "the molecule table" in said
    assert np.allclose(table_[table_.layer == "toyR"]["mass"], pooled["mass"], rtol=1e-4), "both routes: the same sums"
    # --count-overlaps: the sum over the regions, on both routes; the table route says how many molecules it concerns
    twice = total - pooled["total_count"].iloc[0]
    summed = whole.groupby("K")["mass"].sum().to_numpy()
    for name, models in (("each", "toyR"), ("each2", "toyR,toyC-cell")):
        got, err, said = comp(name, "--pool", "both", "--count-overlaps", models=models)
        got = got[got.layer == "toyR"]
        assert set(got["roi"]) == {"both"} and np.allclose(got["total_count"], total), name
        assert np.allclose(got["mass"], summed, rtol=1e-4) and "in every region that holds it (--count-overlaps)" in said
        assert (f"--pool: {twice:,.0f} molecules lie in more than one region" in err) == (name == "each2"), err
        assert (f"molecules in more than one region: {twice:,.0f}" in said) == (name == "each2")
        assert "region ring: 1 outline(s)" in said and "region low: 1 outline(s)" in said
    _, err, said = comp("pooled3", "--pool", "both", "--by", "in_cell")
    assert f"--pool: {twice:,.0f} molecules lie in more than one region; such a molecule is counted once (" in err, err
    assert f"molecules in more than one region: {twice:,.0f}" in said
    apart = [a for a in base if not a.startswith("low=") and a != "--box"] + ["--box", "low=270,20,300,120"]
    code, out, err = tc.run(C.main, apart + ["--models", "toyR", "--pool", "both", "--by", "in_cell", "--name", "ap"])
    assert code == 0 and "more than one region" not in err + out, "no overlap: nothing is said"
    rel, _, said = comp("rel", "--exclude-labels", "toyR:0")
    assert np.allclose(rel["fraction"], whole["fraction"]) and rel["fraction_rel"].isna().sum() == 2
    assert np.allclose(rel.groupby("roi")["fraction_rel"].sum(), 1) and "without label 0" in said
    # the caption names the choice; the figure is drawn from the parts
    code, out, err = tc.run(C.main, [a for a in base if a != "--no-plot"] + ["--models", "toyR", "--name", "fig",
                                                                             "--by", "in_cell", "--mask", "toyR:0,1"])
    assert code == 0, err
    cap = open(os.path.join(res, "fig.composition.caption.md")).read()
    assert "Only molecules whose top label in toyR is 0 or 1." in cap and "split by in_cell" in cap
    for more, words in ((["--mask", "toyR"], "--mask needs LAYER:K,K"), (["--mask", "toyR:77"], "not a label of toyR (0..3)"),
                        (["--by", "toyR"], "that is a layer"), (["--by", "gene"], "one part per gene"),
                        (["--by", "qv"], "has no column qv; besides"), (["--by", "x:5,1"], "increasing numbers"),
                        (["--within", "toyB:1"], "toyB is not one of the --models"),
                        (["--count-overlaps"], "when regions are put together: add --pool NAME.")):
        code, out, err = tc.run(C.main, base + ["--models", "toyR", *more])
        assert code == 2 and words in err and err.strip().splitlines()[-1].startswith("error: "), (more, err)


CHECKS = [check_parse, check_restrict, check_split, check_holes, check_pool_regions, check_add_regions,
          check_stack_and_pool, check_relative,
          check_label_lists, check_as_composition, check_scripts]


def main():
    import shutil
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_parts.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
