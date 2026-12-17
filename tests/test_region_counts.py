#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-11-29 (regions in lite). Transform: author. Offline: a small export
#   fixture and a stand-in for punkst (tests/regions_toy.py).
"""cartoagent_lite.region_counts: reading a punkst export, the gene-by-label counts (each molecule once for its top
label; a gene with no labelled molecule is a row of zeros), the label check that stops on an empty label column,
and the pooled table equal to the sum of the per-region tables when the regions do not overlap.

Run: python3 tests/test_region_counts.py   (needs numpy, pandas and matplotlib)
"""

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
from cartoagent_lite import bookmark_file as bf  # noqa: E402
from cartoagent_lite import region_counts as rc  # noqa: E402
from cartoagent_lite import regions as R  # noqa: E402

TMP = tempfile.mkdtemp(prefix="region-counts-test-")
SMALL = os.path.join(TESTS_DIR, "fixtures", "regions", "export_small.tsv")
COL = "toyR-pixel_K1"


def check_read_export():
    df = rc.read_export(SMALL, ["x", "y", "gene", "count", COL, "toyR-pixel_P1"])
    assert list(df.columns) == ["x", "y", "gene", "count", COL, "toyR-pixel_P1"]
    assert df[COL].dtype == np.int16 and list(df[COL]) == [0, 0, 1, 1, 2, -1, -1, -1, 2]
    assert df["count"].dtype == np.int32 and df["x"].dtype == np.float64
    try:
        rc.read_export(SMALL, ["x", "nope"])
    except R.RegionsError as e:
        assert "missing columns ['nope']" in str(e)
    else:
        raise AssertionError("a missing column must stop")


def check_counts():
    df = rc.read_export(SMALL, ["gene", "count", COL])
    t = rc.counts(df, COL, 4)
    assert list(t.columns) == ["gene", "0", "1", "2", "3"]
    assert list(t["gene"]) == ["GA", "GB", "GC", "GD"]
    m = t.set_index("gene")
    assert list(m.loc["GA"]) == [3.0, 1.0, 0.0, 0.0]        # counts, not rows: GA has count 1 + 2 on label 0
    assert list(m.loc["GB"]) == [0.0, 1.0, 3.0, 0.0]        # the unlabelled GB molecule counts nowhere
    assert list(m.loc["GC"]) == [0.0, 0.0, 0.0, 0.0]        # only unlabelled molecules: a row of zeros
    assert list(m.loc["GD"]) == [0.0, 0.0, 1.0, 0.0]
    notes = []
    t2 = rc.counts(df, COL, 2, note=lambda f, *a: notes.append(f % a))
    assert list(t2.columns) == ["gene", "0", "1", "2"] and "widening" in notes[0]
    assert rc.label_column({"id": "toyR", "decode_id": "toyR-pixel"}, "toyR") == COL
    assert rc.label_column({"id": "m"}, "m") == "m_K1"


def check_label_check():
    df = rc.read_export(SMALL, ["gene", "count", COL])
    shares = rc.label_shares(df, ["toyR-pixel"])
    assert shares == {"toyR-pixel": (9.0, 13.0)}, shares
    out, low, bad = rc.label_check(shares)
    assert low == {} and out["toyR-pixel"] == round(9 / 13, 6), "fewer than 10 unlabelled: never flagged"
    big = {"m": (40.0, 100.0)}
    try:
        rc.check_export_labels(big, "work/x/genes_all.tsv")
    except R.RegionsError as e:
        assert "Most molecules read from genes_all.tsv have no label of the model (labelled: m 40.0%)" in str(e)
    else:
        raise AssertionError("an empty label column must stop")
    # one stop for every route: a region by its name, the option named when the script has one
    try:
        rc.check_export_labels(big, "region a/b", option="--allow-partial-labels")
    except R.RegionsError as e:
        assert str(e).startswith("Most molecules read from region a/b have no label of the model (labelled: m 40.0%)")
        assert "Either a punkst older than v0.1.5" in str(e) and str(e).endswith(
            "; --allow-partial-labels goes on anyway (say so in the report).")
    else:
        raise AssertionError("an empty label column must stop")
    notes = []
    assert rc.check_export_labels(big, "x.tsv", allow=True, note=lambda f, *a: notes.append(f % a)) == {"m": 0.4}
    assert "going on because of the option given" in notes[0], notes
    rc.check_export_labels({"m": (900.0, 1000.0)}, "x.tsv", note=lambda f, *a: notes.append(f % a))
    assert len(notes) == 2 and "90.0%" in notes[1]
    # the side-file route reads the same shares
    prefix = os.path.join(TMP, "small")
    shutil.copy(SMALL, prefix + ".tsv")
    assert rc.export_label_shares(prefix, ["toyR-pixel"]) == {"toyR-pixel": (9.0, 13.0)}
    assert os.path.isfile(prefix + ".labels.json")
    assert rc.export_label_shares(prefix, ["toyR-pixel"]) == {"toyR-pixel": (9.0, 13.0)}


def box_roi(path, title, x0, y0, x1, y1):
    ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
    R.write_roi(path, [np.array(ring, float)], title, catalog_id="toy-regions")
    return path


def check_pooled_equals_sum():
    mol = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    punkst = toy.stand_in(TMP)
    os.environ["FAKE_PUNKST_SOURCE"] = mol
    cat = bf.load_catalog(toy.ADDR, bf.folder_fetcher(toy.TOY, bf.parse_address(toy.ADDR).https_folder))
    a = box_roi(os.path.join(TMP, "a.geojson"), "A", 60, 60, 160, 160)
    b = box_roi(os.path.join(TMP, "b.geojson"), "B", 250, 160, 330, 240)
    work = os.path.join(TMP, "work")
    pooled, plan, exp = rc.region_tables(punkst, cat, "toyR", [a, b], work, pool=True, n_labels=4)
    each, plan2, exp2 = rc.region_tables(punkst, cat, "toyR", [a, b], work, pool=False, n_labels=4)
    assert list(pooled) == ["pooled"] and list(each) == ["A", "B"] and [len(f) for _, f in plan] == [2]
    p = pooled["pooled"].set_index("gene")
    s = each["A"].set_index("gene").add(each["B"].set_index("gene"), fill_value=0.0)
    assert p.shape == s.reindex(p.index).shape and np.allclose(p.to_numpy(), s.reindex(p.index).to_numpy())
    assert p["1"].sum() > 1000 and each["B"].set_index("gene")["3"].sum() > 500
    # the region file punkst read is one FeatureCollection of both boxes
    doc = json.load(open(os.path.join(work, "regions", "toy-regions", "pooled.geojson")))
    assert [f["properties"]["title"] for f in doc["features"]] == ["A", "B"]
    # one collection file with both ROIs gives the same pooled table
    coll = os.path.join(TMP, "ab.rois.geojson")
    R.write_roi_collection(coll, [R.Roi("A", R.rings_of(json.load(open(a))["geometry"]["geometry"])),
                                  R.Roi("B", R.rings_of(json.load(open(b))["geometry"]["geometry"]))])
    again, _, _ = rc.region_tables(punkst, cat, "toyR", [coll], os.path.join(TMP, "work2"), n_labels=4)
    assert again["pooled"].equals(pooled["pooled"])
    # two ROIs with one title are refused
    try:
        rc.plan_regions([a, a])
    except R.RegionsError as e:
        assert "Two ROIs are titled A" in str(e)
    else:
        raise AssertionError("a repeated title must stop")


def check_holes_and_count_alias():
    """The two region files of a region with a hole, and a molecule table whose count column is `ct`.

    The file for the molecule table (punkst export-pmtiles) holds the outer outline only: punkst v0.1.6 counts
    the molecules inside a hole there whether the hole is written or not, and stops on a ring it finds invalid,
    which is why the rings of that file are also nudged. The file for the sums (punkst tiles2rois) keeps the hole,
    and punkst leaves its molecules out."""
    from cartoagent_lite import roi_sums as rs
    outer = [[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]]
    hole = [[1, 1], [1, 2], [2, 2], [2, 1], [1, 1]]
    geometry = {"type": "Polygon", "coordinates": [outer, hole]}
    feature = {"type": "Feature", "properties": {"title": "donut"}, "geometry": geometry}
    source = os.path.join(TMP, "donut.geojson")
    with open(source, "w") as stream:
        json.dump(feature, stream)
    feats = rc.read_roi_features(source)
    with open(rc._region_file(feats, os.path.join(TMP, "punkst-donut.geojson"))) as stream:
        saved = json.load(stream)["features"][0]["geometry"]
    assert saved["coordinates"] == [[outer]]
    with open(rs.region_file(feats, os.path.join(TMP, "sums-donut.geojson"))) as stream:
        saved = json.load(stream)["features"][0]["geometry"]
    assert saved["coordinates"] == [[outer, hole]]

    table = os.path.join(TMP, "ct.tsv")
    with open(table, "w") as stream:
        stream.write("#x\ty\tgene\tct\tm_K1\n0\t0\tA\t5\t0\n")
    data = rc.read_export(table, ["gene", "count", "m_K1"])
    assert rc.counts(data, "m_K1")["0"].tolist() == [5.0]


CHECKS = [check_read_export, check_counts, check_label_check, check_pooled_equals_sum, check_holes_and_count_alias]


def main():
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_region_counts.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
