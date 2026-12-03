#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (sample_views.py). Transform: author. Offline: made-up
#   hexagons, a toy Multi-sample dataset (tests/regions_toy.py) with hexagon files and a factor picture written by
#   tests/pmtiles_toy.py, and a stand-in for punkst.
"""cartoagent_lite.sample_views: the window where a program is strongest, the table of boxes, the grid picture, the
scale bar and the locator boxes, and the two commands of the script on a toy Multi-sample dataset.

Run: python3 tests/test_sample_views.py   (needs numpy, pandas, matplotlib and Pillow; prints SKIP without them)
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

if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib", "PIL")):
    print("SKIP tests/test_sample_views.py (numpy, pandas, matplotlib or Pillow not importable)")
    sys.exit(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import pmtiles_toy as tiles  # noqa: E402
import regions_toy as toy  # noqa: E402
from cartoagent_lite import maps as M  # noqa: E402
from cartoagent_lite import sample_views as SV  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sample-views-test-")
Z, TX, TY = 18, 131072, 131071       # the tile that covers x 0..152.9 µm, y 0..152.9 µm
UNIT = 152.874 / 4096                # µm per tile unit
HOT = {"c1": (2, 2), "c2": (6, 3), "d1": (3, 6)}       # the lattice cell where factor 1 is strong, per Sample


def raises(fn, words):
    try:
        fn()
    except SV.SampleViewsError as e:
        assert words in str(e), (words, str(e))
        return
    raise AssertionError(words)


def check_windows():
    assert SV.window_bins((100, 40), 25) == (4, 2) and SV.window_bins((101, 40), 25) == (5, 2)
    raises(lambda: SV.window_bins((0, 10), 5), "above 0")
    rng = np.random.default_rng(0)
    a = rng.random((7, 9))
    s = SV.box_sum(a, 3, 2)
    assert s.shape == (6, 7) and np.isclose(s[4, 5], a[4:6, 5:8].sum()) and np.isclose(s[0, 0], a[:2, :3].sum())
    # picks: the best window, then the best that does not overlap it; a tie goes to the fuller window
    score = np.zeros((5, 5))
    score[1, 1], score[1, 2], score[3, 4] = 0.9, 0.8, 0.9
    tissue = np.full((5, 5), 10.0)
    tissue[3, 4] = 12.0
    picks, ok = SV.pick_windows(score, tissue, tissue > 0, 2, 2, 3, 0.5)
    assert [(j, i) for j, i, _ in picks][:2] == [(3, 4), (1, 1)] and ok.all()
    assert (1, 2) not in [(j, i) for j, i, _ in picks], "a window overlapping a pick is not picked"
    thin = tissue.copy()
    thin[3, 4] = 2.0
    assert SV.pick_windows(score, thin, thin > 0, 2, 2, 1, 0.5)[0][0][:2] == (1, 1), "too little tissue: left out"
    # a lattice of hexagons, 10 µm apart: the program is strong around (150, 90); a lone strong hexagon far out at
    # the edge sits in windows with too few hexagons
    gx, gy = np.meshgrid(np.arange(5.0, 300, 10), np.arange(5.0, 200, 10))
    x, y = gx.ravel(), gy.ravel()
    v = 0.05 + 0.9 * np.exp(-((x - 150) ** 2 + (y - 90) ** 2) / (2 * 20 ** 2))
    x, y, v = np.append(x, 395.0), np.append(y, 5.0), np.append(v, 1.0)
    w = SV.best_window(x, y, v, (60, 60), step=10, min_tissue=0.8)
    assert abs(w["cx"] - 150) <= 10 and abs(w["cy"] - 90) <= 10 and w["hexagons"] == 36, w
    assert np.isclose(w["xmax"] - w["xmin"], 60) and w["score"] > 5 * w["sample_mean"]
    lone = SV.best_window(x, y, v, (60, 60), step=10, min_tissue=0.0)
    assert lone["cx"] > 350 and lone["hexagons"] == 1, "without the gate the lone hexagon wins"
    raises(lambda: SV.best_window(x, y, v, (900, 60), step=10), "larger than the Sample")
    raises(lambda: SV.best_window(x[:0], y[:0], v[:0], (60, 60)), "no hexagon")
    P = np.array([[0.1, 0.2, 0.7], [0.5, 0.5, 0.0]], np.float32)
    assert np.allclose(SV.program_values({"factors": ["0", "1", "2"], "P": P}, [0, 2]), [0.8, 0.5])
    raises(lambda: SV.program_values({"factors": ["0", "1", "2"], "P": P}, [5]), "Factor 5 is not in")


def check_pictures():
    t = os.path.join(TMP, "boxes.tsv")
    with open(t, "w") as fh:
        fh.write("sample\txmin\tymin\txmax\tymax\tscore\na\t0\t0\t50\t50\t0.5\nb\t10\t20\t60\t70\t0.1\n")
    assert SV.read_boxes(t, ["a", "b"]) == {"a": (0, 0, 50, 50), "b": (10, 20, 60, 70)}
    raises(lambda: SV.read_boxes(t, ["a", "z"]), "no row for the Sample z")
    with open(t, "w") as fh:
        fh.write("sample\txmin\tymin\n")
    raises(lambda: SV.read_boxes(t), "needs the columns")
    red, blue = np.zeros((40, 60, 3), np.uint8), np.zeros((40, 60, 3), np.uint8)
    red[..., 0], blue[..., 2] = 255, 255
    g = np.asarray(SV.grid_image([red, blue, red], ["one", "two", "a very long Sample name indeed"], ncol=2))
    assert g.shape[1] > 2 * 60 and g.shape[0] > 2 * 40 and tuple(g[-1, -1]) == (255, 255, 255), "white where empty"
    assert (g == (255, 0, 0)).all(axis=2).sum() == 2 * 40 * 60 and (g == (0, 0, 255)).all(axis=2).sum() == 40 * 60
    raises(lambda: SV.grid_image([red, blue[:10]], ["a", "b"]), "one size")
    big = np.zeros((300, 300, 3), np.uint8)
    bar = SV.add_bar(big, 1.0, 100)
    assert bar.shape == big.shape and (bar == 255).all(axis=2).sum(axis=1).max() >= 100, "a bar 100 pixels long"
    assert not bar[:150].any(), "the bar is at the bottom"
    frame = M.Frame(0, 0, 300, 300, 1.0)
    boxed = SV.add_boxes(big, frame, [("A", (50, 60, 150, 160))])
    yellow = (boxed == (255, 255, 0)).all(axis=2)
    assert yellow[60, 50:150].all() and yellow[60:160, 50].all() and not yellow[100, 100], "an outline, not a fill"


def toy_multi():
    """The toy Multi-sample dataset with three Samples; each has a hexagon file (a lattice of 10 x 10 squares 15 µm
    apart, factor 1 strong around another cell in each Sample) and a ready-made factor picture."""
    folder = os.path.join(TMP, "toy-multi")
    keys = toy.toy_multi(folder, samples=tuple(s for s in toy.MULTI_SAMPLES if s[0] in HOT))
    side = int(15 / UNIT)
    buf = io.BytesIO()
    ready = np.zeros((256, 256, 3), np.uint8)
    ready[:, :128], ready[:, 128:] = (255, 255, 0), (0, 128, 255)
    Image.fromarray(ready).save(buf, format="PNG")
    for k in keys:
        hi, hj = HOT[k]
        feats = []
        for i in range(10):
            for j in range(10):
                near = abs(i - hi) <= 1 and abs(j - hj) <= 1
                p1 = 0.9 if near else 0.05
                u, v = i * side, 4096 - (j + 1) * side
                feats.append({"id": 1 + i * 10 + j,
                              "attrs": {"lon": 7.5 + 15 * i, "lat": 7.5 + 15 * j, "topK": 1 if near else 0,
                                        "topP": max(p1, 1 - p1), "0": 1 - p1, "1": p1},
                              "rings": [[(u, v), (u + side, v), (u + side, v + side), (u, v + side)]]})
        sub = os.path.join(folder, f"toy-multi-{k}")
        tiles.write_archive(os.path.join(sub, "toyR.pmtiles"),
                            {(Z, TX, TY): tiles.vector_tile([{"name": "hex", "features": feats}])},
                            metadata={"vector_layers": [{"id": "hex", "fields": {
                                f: "Number" for f in ("lon", "lat", "topK", "topP", "0", "1")}}]})
        tiles.write_archive(os.path.join(sub, "toyR-pixel-raster.pmtiles"), {(Z, TX, TY): buf.getvalue()},
                            tile_type=2, metadata={})
        with open(os.path.join(sub, "metainfo.yaml"), "a") as fh:
            fh.write("N:\n  n_genes: 7\n  n_count: 30000.0\n")
    return folder, keys


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = SV.main(argv)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def stops(argv, words):
    code, _, err = run(argv)
    lines = [ln for ln in err.splitlines() if ln.startswith("error: ")]
    assert code == 2 and len(lines) == 1 and words in lines[0], (code, err)


def check_script():
    folder, keys = toy_multi()
    punkst = toy.stand_in(TMP)
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    out_dir, work = os.path.join(TMP, "results"), os.path.join(TMP, "work")
    common = ["--dataset", toy.MULTI_ADDR, "--catalog-dir", folder, "--work", work, "--punkst", punkst, "--out-dir",
              out_dir]
    win = ["windows", *common, "--model", "toyR", "--size", "45", "--step", "15"]
    # hexagons as the layer: no punkst at all
    code, out, err = run(win + ["--factors", "1", "--layer", "hexagons:toyR,only=1", "--ncol", "2"])
    assert code == 0, err
    t = pd.read_csv(os.path.join(out_dir, "program.windows.tsv"), sep="\t")
    assert list(t.columns) == SV.WINDOW_COLS and t["sample"].tolist() == keys and (t["source"] == "picked").all()
    for r in t.itertuples():
        hi, hj = HOT[r.sample]
        assert (r.cx, r.cy) == (7.5 + 15 * hi, 7.5 + 15 * hj), (r.sample, r.cx, r.cy)
        assert r.hexagons == 9 and np.isclose(r.score, 0.9) and r.score > 5 * r.sample_mean
        assert np.isclose(r.xmax - r.xmin, 45) and np.isclose(r.ymax - r.ymin, 45)
    fig = Image.open(os.path.join(out_dir, "program.windows.png"))
    panel = Image.open(os.path.join(out_dir, "program.windows.panels", "c1.png"))
    assert panel.size[0] == panel.size[1] and fig.size[0] > 2 * panel.size[0] and fig.size[1] > 2 * panel.size[1]
    assert sorted(os.listdir(os.path.join(out_dir, "program.windows.panels"))) == ["c1.png", "c2.png", "d1.png"]
    cap = open(os.path.join(out_dir, "program.windows.caption.md")).read()
    for words in ("in 3 Samples of toy-multi", "all at one scale", "not a typical field", "draft names",
                  "holds for every panel"):
        assert words in cap, words
    st = open(os.path.join(out_dir, "program.windows.settings.txt")).read()
    for words in ("window: 45 x 45 µm (--size)", "step: 15 µm (--step)", "layers: hexagons:toyR,only=1",
                  "samples: c1, c2, d1", "program: factors 1 (TCell)"):
        assert words in st, words
    # the default layer (factors drawn by punkst), the program given as genes, two Samples in another order
    code, out, err = run(win + ["--genes", "G1a", "--samples", "d1,c1", "--name", "genes", "--no-scalebar"])
    assert code == 0, err
    assert "the factors that carry them in toyR are 1" in out
    t2 = pd.read_csv(os.path.join(out_dir, "genes.windows.tsv"), sep="\t")
    assert t2["sample"].tolist() == ["d1", "c1"] and t2["cx"].tolist() == [7.5 + 15 * 3, 7.5 + 15 * 2]
    assert "program given as genes: G1a" in open(os.path.join(out_dir, "genes.windows.settings.txt")).read()
    # windows given
    code, out, err = run(win + ["--factors", "1", "--boxes", os.path.join(out_dir, "program.windows.tsv"),
                                "--layer", "hexagons:toyR", "--name", "given"])
    assert code == 0, err
    t3 = pd.read_csv(os.path.join(out_dir, "given.windows.tsv"), sep="\t")
    assert (t3["source"] == "given").all() and t3["xmin"].tolist() == t["xmin"].tolist()
    stops(win + ["--factors", "1", "--samples", "zz"], "zz is not a Sample of toy-multi")
    stops(win + ["--factors", "7"], "not labels of this model")
    stops(["windows", *common, "--model", "toyR", "--factors", "1", "--size", "0"], "--size takes")
    stops(["windows", "--dataset", "s3://example-bucket/toy-multi/toy-multi-c1/catalog.yaml", "--catalog-dir",
           os.path.join(folder, "toy-multi-c1"), "--model", "toyR", "--factors", "1"], "holds one Sample")
    # the whole section of one Sample: the ready-made factor picture, with the window as a locator
    ov = ["overview", *common, "--sample", "c2"]
    code, out, err = run(ov + ["--model", "toyR", "--boxes", os.path.join(out_dir, "program.windows.tsv"),
                               "--box", "far=300,200,380,280"])
    assert code == 0, err
    assert "whole section: x 0..400, y 0..300 µm" in out
    im = np.asarray(Image.open(os.path.join(out_dir, "section.overview.png")).convert("RGB"))
    assert (im == (255, 255, 0)).all(axis=2).sum() > 200, "the factor picture and the yellow boxes are drawn"
    cap = open(os.path.join(out_dir, "section.overview.caption.md")).read()
    assert "whole section of toy-multi-c2" in cap and "Boxes: far (x 300..380" in cap and "window (x" in cap
    st = open(os.path.join(out_dir, "section.overview.settings.txt")).read()
    assert "layers: factors:toyR,source=ready" in st and "boxes: far=300,200,380,280; window=" in st
    code, out, err = run(ov + ["--layer", "hexagons:toyR", "--name", "hex", "--scale", "1"])
    assert code == 0 and os.path.getsize(os.path.join(out_dir, "hex.overview.png")) > 1000, err
    # one Sample's own address works without --sample
    code, out, err = run(["overview", "--dataset", "s3://example-bucket/toy-multi/toy-multi-c1/catalog.yaml",
                          "--catalog-dir", os.path.join(folder, "toy-multi-c1"), "--layer", "hexagons:toyR",
                          "--work", work, "--out-dir", out_dir, "--name", "one"])
    assert code == 0, err
    stops(ov, "Give what to show")
    stops(ov + ["--layer", "factors:toyR"], "not drawn from the molecules here")
    stops(ov + ["--model", "toyR", "--boxes", os.path.join(TMP, "boxes.tsv")], "needs the columns")


def main():
    try:
        check_windows()
        check_pictures()
        check_script()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print("OK tests/test_sample_views.py")


if __name__ == "__main__":
    main()
