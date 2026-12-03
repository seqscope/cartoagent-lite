#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (shell_surface.py). Transform: author. Offline: made-up
#   tables in the form punkst writes, and the toy Catalog with a stand-in for punkst (tests/regions_toy.py).
"""cartoagent_lite.shell_surface: µm to pixels, the tidy shell and surface tables, the plain figures, the argument
list of `punkst tile-op --shell-surface`, and the script on a toy Dataset.

Run: python3 tests/test_shell_surface.py   (needs numpy, pandas and matplotlib; prints SKIP without them)
"""

import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)
os.environ["CARTOAGENT_LITE_INDEX"] = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")

if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib")):
    print("SKIP tests/test_shell_surface.py (numpy, pandas or matplotlib not importable)")
    sys.exit(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import regions_toy as toy  # noqa: E402
from cartoagent_lite import punkst_run as pr  # noqa: E402
from cartoagent_lite import shell_surface as SS  # noqa: E402

TMP = tempfile.mkdtemp(prefix="shell-surface-test-")
NAMES = {0: "Tubule", 1: "TCell", 2: "Vessel"}


def raises(fn, words):
    try:
        fn()
    except SS.ShellSurfaceError as e:
        assert words in str(e), (words, str(e))
        return
    raise AssertionError(words)


def check_pixels():
    assert SS.to_pixels([10, 20, 50], 5) == ([2, 4, 10], [])
    px, notes = SS.to_pixels([12, 13, 2], 5)
    assert px == [1, 2, 3] and len(notes) == 3 and "10 µm is used" in notes[0], (px, notes)
    px, notes = SS.to_pixels([10, 11], 5)
    assert px == [2] and "given once" in notes[-1]
    raises(lambda: SS.to_pixels([0], 5), "above 0")
    raises(lambda: SS.to_pixels([5], 0), "--pixel")


def check_arguments():
    src = ["--pmtiles", "https://example-bucket.s3.amazonaws.com/x/genes_all.pmtiles", "--pmtiles-factor-prefix",
           "m-pixel", "--K", 3]
    assert pr.shell_surface_args(src, "w/out", [2, 4], 20, 5.0) == [
        "tile-op", "--shell-surface", *src, "--pmtiles-point-kind", "molecule", "--raster-pixel-res", 5.0,
        "--shell-radii", 2, 4, "--surface-dmax", 20, "--cc-min-size", 1, "--spatial-min-pix-per-tile-label", 0,
        "--threads", 1, "--out", "w/out"]
    a = pr.shell_surface_args(src, "w/out", [2], 5, 2.0, roi_file="r.geojson", min_patch=9, threads=4)
    assert a[-4:] == ["--pmtiles-roi", "r.geojson", "--out", "w/out"] and a[a.index("--cc-min-size") + 1] == 9


def write(name, text):
    p = os.path.join(TMP, name)
    with open(p, "w") as fh:
        fh.write(text)
    return p


def check_tables():
    # focal 0: factor 1 holds 30 of the 40 labelled shell pixels at r 2, and 100 of the 300 labelled pixels in all
    shell = write("a.shell.tsv", "#K_focal\tK2\tr\tn_within\tn_K2_total\n"
                  "0\t1\t2\t30\t100\n0\t2\t2\t10\t200\n0\t3\t2\t500\t9000\n"
                  "0\t1\t4\t60\t100\n0\t2\t4\t60\t200\n0\t3\t4\t900\t9000\n1\t0\t2\t0\t50\n1\t2\t2\t0\t200\n")
    t = SS.read_shell(shell, 3, NAMES, 5.0)
    assert list(t.columns) == SS.SHELL_COLS and len(t) == 8
    r = t[(t.focal == 0) & (t.radius_px == 2)].set_index("other")
    assert r.loc[1, "radius_um"] == 10 and r.loc[1, "other_name"] == "TCell" and r.loc[1, "focal_name"] == "Tubule"
    assert np.isclose(r.loc[1, "share_in_shell"], 0.75) and np.isclose(r.loc[1, "share_overall"], 1 / 3)
    assert np.isclose(r.loc[1, "enrichment"], 2.25) and np.isclose(r.loc[1, "fraction_of_other"], 0.3)
    assert r.loc[3, "other_name"] == SS.NO_FACTOR and np.isnan(r.loc[3, "share_in_shell"]), "empty pixels: no share"
    assert np.isclose(r.loc[3, "fraction_of_other"], 500 / 9000)
    wide = t[(t.focal == 0) & (t.radius_px == 4)].set_index("other")
    assert np.isclose(wide.loc[1, "share_in_shell"], 0.5) and wide.loc[1, "radius_um"] == 20
    assert t[t.focal == 1]["share_in_shell"].isna().all(), "an empty shell has no share"
    d, others = SS.shell_rows(t, 0, top=1)
    assert others == [1] and SS.NO_FACTOR not in set(d["other_name"])
    assert SS.shell_rows(t, 2)[1] == []
    surf = write("a.surface.tsv", "#from_K1\tto_K2\td\tcount\n0\t1\t1\t20\n0\t1\t0\t60\n0\t1\t3\t20\n1\t0\t0\t5\n")
    s = SS.read_surface(surf, 3, NAMES, 5.0)
    assert list(s.columns) == SS.SURFACE_COLS
    ab, ba = SS.pair_rows(s, 0, 1)
    assert ab["distance_um"].tolist() == [0, 5, 15] and np.allclose(ab["share"], [0.6, 0.2, 0.2])
    assert np.allclose(ab["cumulative"], [0.6, 0.8, 1.0]) and SS.median_distance(ab) == 0
    assert len(ba) == 1 and ba["from_name"].iloc[0] == "TCell" and np.isnan(SS.median_distance(ab.iloc[:0]))
    raises(lambda: SS.read_shell(surf, 3, NAMES, 5.0), "another form")
    # figures: plain, written beside a caption
    paths, info = SS.draw_shell(t, 0, os.path.join(TMP, "fig.shell"), top=5)
    assert all(os.path.getsize(p) > 1000 for p in paths) and info["others"] == [1, 2] and info["radii_um"] == [10, 20]
    cap = SS.shell_caption(info, "m", 5.0, "the whole Sample", "s3://b/c.yaml", "Names are drafts.")
    assert "within 10, 20 µm" in cap and "there is no test" in cap and "drafts" in cap
    paths, info = SS.draw_surface(s, 0, 1, os.path.join(TMP, "fig.surface"))
    assert all(os.path.getsize(p) > 1000 for p in paths) and info["a_to_b"]["outline_pixels"] == 100
    assert np.isclose(info["a_to_b"]["touching_share"], 0.6)
    cap = SS.surface_caption(info, "m", 5.0, 100.0, "the box", "s3://b/c.yaml", "Names are drafts.")
    assert "not in the histogram" in cap and "not a test" in cap
    raises(lambda: SS.draw_shell(t, 2, os.path.join(TMP, "none")), "no patch")
    raises(lambda: SS.draw_surface(s, 0, 2, os.path.join(TMP, "none")), "no outline pixels")


def run(argv, **env):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = SS.main(argv)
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
    log = os.path.join(TMP, "punkst.log")
    out_dir, work = os.path.join(TMP, "results"), os.path.join(TMP, "work")
    common = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--model", "toyR", "--work", work, "--punkst", punkst,
              "--out-dir", out_dir]
    code, out, err = run(common + ["--focal", "0", "--pair", "0,1", "--radii", "10,22", "--max-distance", "30",
                                   "--box", "10,10,200,200"], FAKE_PUNKST_LOG=log)
    assert code == 0, err
    line = open(log).read().splitlines()[-1].split()
    assert line[:2] == ["tile-op", "--shell-surface"] and line[line.index("--shell-radii") + 1:][:2] == ["2", "4"]
    assert line[line.index("--surface-dmax") + 1] == "6" and line[line.index("--K") + 1] == "4"
    assert line[line.index("--pmtiles-factor-prefix") + 1] == "toyR-pixel" and "--pmtiles-roi" in line
    assert "22 µm is not a whole number of 5 µm pixels: 20 µm is used" in err
    t = pd.read_csv(os.path.join(out_dir, "toyR.shell.tsv"), sep="\t")
    assert sorted(t["radius_um"].unique()) == [10, 20] and set(t["focal"]) == {0, 1, 2, 3}
    r = t[(t.focal == 0) & (t.radius_um == 10)].set_index("other")
    assert r.loc[1, "other_name"] == "TCell" and r.loc[1, "enrichment"] > 1 > r.loc[3, "enrichment"]
    s = pd.read_csv(os.path.join(out_dir, "toyR.surface.tsv"), sep="\t")
    assert s["distance_um"].max() == 30 and {"from_name", "cumulative"} <= set(s.columns)
    for f in ("toyR.shell.F0.png", "toyR.shell.F0.pdf", "toyR.shell.F0.caption.md", "toyR.surface.0_1.png",
              "toyR.surface.0_1.caption.md", "toyR.shell_surface.settings.txt"):
        assert os.path.getsize(os.path.join(out_dir, f)) > 0, f
    st = open(os.path.join(out_dir, "toyR.shell_surface.settings.txt")).read()
    for words in ("radii: 10 µm = 2 pixels, 20 µm = 4 pixels", "longest distance: 30 µm = 6 pixels",
                  "area: the box 10,10,200,200 µm", "command: punkst tile-op --shell-surface", "none is a test"):
        assert words in st, words
    assert "draft names" in open(os.path.join(out_dir, "toyR.shell.F0.caption.md")).read()
    assert "0 Tubule, within 20 µm: 1 TCell" in out
    stops(common + ["--focal", "9"], "Factor 9 is outside 0 to 3")
    stops(common + ["--pair", "1"], "--pair takes 2 different factors")
    stops(common + ["--radii", "x"], "--radii takes lengths in µm")
    stops(common + ["--roi", os.path.join(TMP, "missing.geojson")], "is not there")
    pr._OPTIONS.clear()                    # the options of a program are asked once per process
    stops(common + ["--focal", "0"], "its tile-op has no --shell-surface", FAKE_PUNKST_NO_SHELL="1")


def main():
    try:
        check_pixels()
        check_arguments()
        check_tables()
        check_script()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("OK tests/test_shell_surface.py")


if __name__ == "__main__":
    main()
