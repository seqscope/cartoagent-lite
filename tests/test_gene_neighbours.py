#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (gene neighbours within a radius). Transform: author.
#   Offline: made-up `punkst cooccurrence --radii` output files (tests/fixtures/punkst016) and a stand-in for punkst
#   (tests/regions_toy.py).
"""cartoagent_lite.gene_neighbours: punkst's pair and marginal tables are read and summed over the windows; the
rings up to a radius are added up; a molecule is not its own neighbour; expected = the pairs from the focal gene
to any molecule x the partner's share of the region; the thresholds only mark rows; the script writes the table,
one figure per focal gene with a caption file, and a settings file, and stops with one sentence.

Run: python3 tests/test_gene_neighbours.py   (needs numpy, pandas and matplotlib)
"""

import contextlib
import io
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
from cartoagent_lite import gene_neighbours as G  # noqa: E402
from cartoagent_lite import punkst_run as pr  # noqa: E402

TMP = tempfile.mkdtemp(prefix="gene-neighbours-test-")
FIX = os.path.join(TESTS_DIR, "fixtures", "punkst016")


def check_read():
    mol, rec = G.read_marginals(os.path.join(FIX, "co.window_marginals.tsv"))
    assert mol == {"GA": 10.0, "GB": 6.0, "GC": 10.0} and rec == mol, "summed over the two windows"
    pairs = G.read_pairs(os.path.join(FIX, "co.window_pairs.tsv"), ["GA"])
    assert set(pairs["focal"]) == {"GA"} and list(pairs.columns) == ["focal", "partner", "radius_um", "count"]
    at = pairs.set_index(["partner", "radius_um"])["count"]
    assert at[("GA", 5.0)] == 16 and at[("GB", 5.0)] == 7 and at[("GB", 10.0)] == 4 and at[("GC", 10.0)] == 2
    small = G.read_pairs(os.path.join(FIX, "co.window_pairs.tsv"), ["GA", "GB"], chunk=3)
    assert small[small.focal == "GA"].set_index(["partner", "radius_um"])["count"].to_dict() == at.to_dict()
    assert len(G.read_pairs(os.path.join(FIX, "co.window_pairs.tsv"), ["NOPE"])) == 0
    try:
        G.read_marginals(os.path.join(TMP, "nothing.tsv"))
    except G.NeighboursError as e:
        assert "could not be read" in str(e)
    else:
        raise AssertionError("a missing table must stop")


def check_numbers():
    mol, _ = G.read_marginals(os.path.join(FIX, "co.window_marginals.tsv"))
    pairs = G.read_pairs(os.path.join(FIX, "co.window_pairs.tsv"), ["GA"])
    t = G.neighbours(pairs, mol, ["GA", "NOPE"], [5.0, 10.0], min_pairs=5, min_molecules=8)
    assert list(t.columns) == G.TABLE_COLS and set(t["focal"]) == {"GA"} and len(t) == 3 * 2
    r5 = t[t.radius_um == 5].set_index("partner")
    # within 5 µm: 16 GA-GA pairs of which 10 are a molecule with itself, 7 GA-GB pairs, no GA-GC pair
    assert r5.loc["GA", "observed"] == 6 and r5.loc["GB", "observed"] == 7 and r5.loc["GC", "observed"] == 0
    around = 6 + 7
    assert (r5["focal_pairs"] == around).all() and (r5["region_molecules"] == 26).all()
    assert np.isclose(r5.loc["GB", "expected"], around * 6 / 25) and np.isclose(r5.loc["GA", "expected"], around * 9 / 25)
    assert np.isclose(r5.loc["GB", "fold"], 7 / (around * 6 / 25))
    assert np.isclose(r5["expected"].sum(), around), "the expected pairs add up to the pairs around the focal gene"
    assert np.isclose(r5.loc["GB", "per_focal_molecule"], 0.7) and r5.loc["GB", "focal_molecules"] == 10
    assert r5.loc["GC", "fold"] == 0 and np.isnan(r5.loc["GC", "log2_fold"])
    # within 10 µm the rings add up
    r10 = t[t.radius_um == 10].set_index("partner")
    assert r10.loc["GB", "observed"] == 11 and r10.loc["GC", "observed"] == 2 and r10.loc["GA", "observed"] == 6
    # the thresholds mark rows; the table keeps all of them
    assert list(r5["ranked"].reindex(["GA", "GB", "GC"])) == [True, False, False], "GB has 6 molecules, GC no pair"
    assert list(G.top_rows(t, "GA", 5.0)["partner"]) == ["GA"]
    loose = G.neighbours(pairs, mol, ["GA"], [10.0], min_pairs=1, min_molecules=1)
    assert list(G.top_rows(loose, "GA", 10.0, top=2)["partner"]) == ["GB", "GA"], "highest fold first"
    assert (t["note"] == "").all() and not G.too_few(t, "GA")
    # a focal gene below --min-molecules (GB: 6 molecules) is not ranked: one row that says so
    pairs2 = G.read_pairs(os.path.join(FIX, "co.window_pairs.tsv"), ["GA", "GB"])
    two = G.neighbours(pairs2, mol, ["GA", "GB"], [5.0, 10.0], min_pairs=1, min_molecules=8)
    gb = two[two.focal == "GB"]
    assert len(gb) == 1 and gb["note"].iloc[0] == G.TOO_FEW and not gb["ranked"].iloc[0] and G.too_few(two, "GB")
    assert gb["partner"].iloc[0] == "" and gb["focal_molecules"].iloc[0] == 6 and np.isnan(gb["fold"].iloc[0])
    assert len(G.top_rows(two, "GB", 5.0)) == 0 and len(two[two.focal == "GA"]) == 3 * 2


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = G.main(argv)
    return code, out.getvalue(), err.getvalue()


def check_script():
    punkst = toy.stand_in(TMP)
    log = os.path.join(TMP, "punkst.log")
    out_dir, work = os.path.join(TMP, "results"), os.path.join(TMP, "work")
    base = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--punkst", punkst, "--out-dir", out_dir, "--work", work]
    try:
        # a punkst v0.1.5 stops with one sentence
        pr._OPTIONS.clear()
        pr._REQUIRED.clear()
        os.environ["FAKE_PUNKST_LACKS"] = ""
        code, out, err = run(base + ["--genes", "GA", "--box", "0,0,400,300"])
        assert code == 2 and err.startswith("error: ") and err.count("\n") == 1, err
        os.environ["FAKE_PUNKST_V016"] = FIX
        os.environ["FAKE_PUNKST_LOG"] = log
        pr._OPTIONS.clear()
        pr._REQUIRED.clear()
        code, out, err = run(base + ["--genes", "GA,GB,NOPE", "--box", "100,50,700,300", "--radii", "5", "10",
                                     "--min-pairs", "1", "--min-molecules", "1", "--top", "2"])
        assert code == 0, err
        assert "the region holds no molecule of NOPE" in err and "2 windows" in err
        call = open(log).read().splitlines()[-1]
        assert call.startswith("cooccurrence ") and "--radii 5.0 10.0" in call and "--window-size 500.0" in call
        assert "--window-origin 100.0 50.0" in call, "the grid starts at the lower left corner of the region's box"
        assert "--geojson" in call and "--weight-by-count" in call
        names = sorted(os.listdir(out_dir))
        assert names == ["region.GA.gene_neighbours.caption.md", "region.GA.gene_neighbours.pdf",
                         "region.GA.gene_neighbours.png", "region.GB.gene_neighbours.caption.md",
                         "region.GB.gene_neighbours.pdf", "region.GB.gene_neighbours.png",
                         "region.gene_neighbours.settings.txt", "region.gene_neighbours.tsv"], names
        t = pd.read_csv(os.path.join(out_dir, "region.gene_neighbours.tsv"), sep="\t")
        assert set(t["focal"]) == {"GA", "GB"} and len(t) == 2 * 3 * 2
        assert t[(t.focal == "GA") & (t.partner == "GB") & (t.radius_um == 10)]["observed"].iloc[0] == 11
        cap = open(os.path.join(out_dir, "region.GA.gene_neighbours.caption.md")).read()
        for words in ("26 molecules, 10 of GA", "never paired with itself", "No test", "window edge", "punkst"):
            assert words in cap, words
        st = open(os.path.join(out_dir, "region.gene_neighbours.settings.txt")).read()
        for words in ("radii: 5, 10 µm", "window: 500 µm", "--min-pairs", "--min-molecules", "self pairs",
                      "expected = ", "command: punkst cooccurrence", "0.01 µm grid"):
            assert words in st, words
        assert "GA: 10 molecules of 26" in out
        # a focal gene with fewer molecules than --min-molecules: one line, one row, no figure
        out2 = os.path.join(TMP, "results2")
        code, out, err = run(base[:-4] + ["--out-dir", out2, "--work", work, "--genes", "GA,GB", "--box",
                                          "100,50,700,300", "--radii", "5", "10", "--min-pairs", "1",
                                          "--min-molecules", "8"])
        assert code == 0, err
        line = [x for x in err.splitlines() if "GB has only" in x]
        assert len(line) == 1 and "6 molecules" in line[0] and "not ranked or drawn" in line[0], err
        assert "GB:" not in out and "GA: 10 molecules of 26" in out
        assert not [n for n in os.listdir(out2) if n.startswith("region.GB.")], os.listdir(out2)
        assert "region.GA.gene_neighbours.png" in os.listdir(out2)
        t2 = pd.read_csv(os.path.join(out2, "region.gene_neighbours.tsv"), sep="\t", keep_default_na=False)
        gb = t2[t2.focal == "GB"]
        assert len(gb) == 1 and gb["note"].iloc[0] == "too few molecules" and gb["ranked"].iloc[0] in (False, "False")
        assert "GB (6 molecules; too few molecules, not ranked or drawn)" in open(
            os.path.join(out2, "region.gene_neighbours.settings.txt")).read()
        # stops: one sentence each
        for bad, words in ((["--genes", "GA"], "Give the region once"),
                           (["--genes", "GA", "--box", "0,0,10,10", "--radii", "10", "5"], "increasing"),
                           (["--genes", "GA", "--box", "0,0,10,10", "--window-size", "50"], "at least 5 times"),
                           (["--genes", "NOPE", "--box", "0,0,10,10"], "no molecule of NOPE"),
                           (["--genes", "A,B,C,D,E,F,G", "--box", "0,0,10,10"], "one to 6")):
            code, out, err = run(base + bad)
            assert code == 2 and err.startswith("error: ") and words in err and err.count("\n") == 1, (bad, err)
    finally:
        for k in ("FAKE_PUNKST_V016", "FAKE_PUNKST_LOG", "FAKE_PUNKST_LACKS"):
            os.environ.pop(k, None)
        pr._OPTIONS.clear()
        pr._REQUIRED.clear()


def main():
    checks = [check_read, check_numbers, check_script]
    try:
        for check in checks:
            check()
            print(f"  ok: {check.__name__[6:]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_gene_neighbours.py ({len(checks)} checks)")


if __name__ == "__main__":
    main()
