#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-15 (the starter plots of plots.py). Transform: author.
"""cartoagent_lite.plots: every kind draws from a small made-up table, the files are written, the labels of a
scatter and a volcano overlap neither each other nor the points, and the script works end to end (with --step,
into a results log).

Run: python3 tests/test_plots.py   (needs numpy and matplotlib; prints SKIP without them)
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, ROOT)

if any(importlib.util.find_spec(p) is None for p in ("numpy", "matplotlib")):
    print("SKIP tests/test_plots.py (numpy or matplotlib not importable)")
    sys.exit(0)

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import numpy as np  # noqa: E402

from cartoagent_lite import figstyle as fs  # noqa: E402
from cartoagent_lite import plots as P  # noqa: E402

SCRIPT = os.path.join(ROOT, "cartoagent_lite", "plots.py")


def _write(path, header, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\t".join(header) + "\n")
        for r in rows:
            f.write("\t".join(str(v) for v in r) + "\n")


def _tables(d):
    """Small made-up tables, one per kind (name -> path)."""
    rng = np.random.default_rng(0)
    t = {}
    t["bars"] = os.path.join(d, "shares.tsv")
    _write(t["bars"], ["cell_type", "pct", "lo", "hi", "condition"],
           [(c, 5 + i, 4 + i, 6.5 + i, g) for i, (c, g) in enumerate(
               [("Podocyte", "control"), ("Podocyte", "disease"), ("T cell", "control"), ("T cell", "disease")])])
    t["lines"] = os.path.join(d, "profile.tsv")
    _write(t["lines"], ["dist_um", "share", "lo", "hi", "program"],
           [(x, round(10 * np.exp(-x / s), 3), round(9 * np.exp(-x / s), 3), round(11 * np.exp(-x / s), 3), nm)
            for s, nm in ((40, "Microglia"), (90, "Astrocyte")) for x in range(0, 201, 20)])
    t["forest"] = os.path.join(d, "donors.csv")
    with open(t["forest"], "w", encoding="utf-8") as f:
        f.write("donor,log2fc,low,high\n" + "".join(f"Donor {i},{v:.2f},{v - 0.4:.2f},{v + 0.4:.2f}\n"
                                                   for i, v in enumerate(rng.normal(0.3, 0.5, 5), 1)))
    t["heatmap"] = os.path.join(d, "enrich.tsv")
    _write(t["heatmap"], ["#program", "Region A", "Region B", "Region C"],
           [(f"Program {i}", *np.round(rng.normal(0, 1, 3), 3)) for i in range(5)])
    t["volcano"] = os.path.join(d, "de.tsv")
    eff = rng.normal(0, 1, 400)
    pv = 10 ** -(np.abs(eff) * rng.uniform(0, 5, 400))
    _write(t["volcano"], ["gene", "beta", "p"], [(f"G{i}", f"{e:.4f}", f"{p:.4g}") for i, (e, p) in
                                                 enumerate(zip(eff, pv))])
    t["box"] = os.path.join(d, "per_section.tsv")
    _write(t["box"], ["donor", "share"], [(f"Donor {i % 3 + 1}", f"{v:.3f}") for i, v in
                                          enumerate(rng.normal(2, 1, 60))])
    t["upset"] = os.path.join(d, "panels.tsv")
    _write(t["upset"], ["member", "Xenium", "CosMx", "MERSCOPE"],
           [(f"G{i}", int(i % 2 == 0), int(i % 3 == 0), int(i % 5 == 0)) for i in range(60)])
    t["scatter"] = os.path.join(d, "folds.tsv")
    x = rng.normal(0, 1, 120)
    _write(t["scatter"], ["gene", "fold_a", "fold_b", "tissue"],
           [(f"Gene{i}" if i < 20 else "NA", f"{a:.3f}", f"{a * 0.8 + rng.normal(0, 0.4):.3f}",
             "kidney" if i % 2 else "lung") for i, a in enumerate(x)])
    return t


def check_colors():
    c = P.colors_for(["a", "b", "other", "a", "c"], {"c": "#000000"})
    assert c == {"a": P.CATEGORICAL[0], "b": P.CATEGORICAL[1], "other": P.OTHER, "c": "#000000"}
    assert len(set(P.CATEGORICAL)) == len(P.CATEGORICAL) == 8
    def lum(u):
        return u / 12.92 if u <= 0.03928 else ((u + 0.055) / 1.055) ** 2.4
    for col in P.CATEGORICAL + (P.UP, P.DOWN, P.BASE):     # readable on the white plate: contrast 3 or more
        r, g, b = (lum(u) for u in matplotlib.colors.to_rgb(col))
        assert 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05) >= 3.0, col


def check_each_kind_draws():
    """Every kind from arrays: a Figure, saved as PNG and PDF; the axis words are the ones passed."""
    rng = np.random.default_rng(3)
    d = tempfile.mkdtemp()
    try:
        v = rng.normal(0, 1, 60)
        g = [f"Group {i % 3}" for i in range(60)]
        figs = {
            "bars": P.bars(["A", "B", "C"], [1, 2, 3], [0.5, 1.5, 2.5], [1.5, 2.5, 3.5], ylabel="Share (%)",
                           xlabel="Region"),
            "lines": P.lines(np.tile(np.arange(10), 2), rng.random(20), ["x"] * 10 + ["y"] * 10,
                             xlabel="Distance (µm)", ylabel="Share"),
            "forest": P.forest(["a", "b"], [0.2, -0.1], [0.0, -0.4], [0.4, 0.2], xlabel="log2 fold change"),
            "heatmap": P.heatmap(rng.normal(0, 1, (3, 4)), list("abc"), list("wxyz"), center=0, annotate=True),
            "volcano": P.volcano(v, 10 ** -np.abs(v * 3), [f"g{i}" for i in range(60)], xlabel="log2 fold"),
            "box": P.box(v, g, ylabel="Value"),
            "violin": P.violin(v, g, ylabel="Value"),
            "ridge": P.ridge(v, g, xlabel="Value"),
            "upset": P.upset({"A": {1, 2, 3}, "B": {2, 3, 4}, "C": {3, 5}}),
            "scatter": P.scatter(v, v + rng.normal(0, 0.3, 60), [f"p{i}" for i in range(60)], max_labels=12,
                                 xlabel="First", ylabel="Second"),
        }
        assert set(figs) == set(P.KINDS)
        words = {"bars": ("Share (%)", "Region"), "scatter": ("First", "Second"), "lines": ("Distance (µm)", "Share")}
        for k, fig in figs.items():
            ax = fig.axes[0]
            if k in words:
                got = {ax.get_xlabel(), ax.get_ylabel()}
                assert set(words[k]) <= got, (k, got)
            assert not fig.get_suptitle() and all(not a.get_title() for a in fig.axes), k   # no title unless given
            paths = fs.save_figure(fig, os.path.join(d, k))
            assert all(os.path.getsize(p) > 1000 for p in paths), k
        fig = P.bars(["A"], [1], title="A is high")
        assert fig.get_suptitle() == "A is high"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check_labels_do_not_overlap():
    """Scatter and volcano: no two label boxes overlap, and no label covers a point."""
    rng = np.random.default_rng(7)
    x = rng.normal(0, 1, 200)
    y = x * 0.7 + rng.normal(0, 0.5, 200)
    labels = [f"Gene{i}" if i < 25 else "" for i in range(200)]
    fig = P.scatter(x, y, labels, point_size=12)
    ax = fig.axes[0]
    r = fs.renderer(fig)
    texts = list(ax.texts)
    assert len(texts) == 25
    pairs, covered = P.overlaps(texts, r, points=(x, y), ax=ax, point_size=12)
    assert pairs == 0, f"{pairs} pairs of labels overlap"
    assert covered == 0, f"{covered} labels cover a point"
    box = ax.get_window_extent(r)
    for t in texts:                                                   # inside the axes: nothing cut off
        b = t.get_window_extent(r)
        assert b.x0 >= box.x0 - 1 and b.x1 <= box.x1 + 1 and b.y0 >= box.y0 - 1 and b.y1 <= box.y1 + 1
    import matplotlib.pyplot as plt
    plt.close(fig)
    e = rng.normal(0, 1, 800)
    p = 10 ** -(np.abs(e) * rng.uniform(0, 6, 800))
    fig = P.volcano(e, p, [f"G{i}" for i in range(800)], top=12)
    ax = fig.axes[0]
    r = fs.renderer(fig)
    texts = list(ax.texts)
    assert len(texts) == 24
    assert P.overlaps(texts, r)[0] == 0
    plt.close(fig)


def check_script_end_to_end():
    """Each kind through the script, with --step: PNG, PDF and caption file in a numbered folder, a log line."""
    d = tempfile.mkdtemp()
    try:
        t = _tables(d)
        res = os.path.join(d, "results")
        calls = {
            "bars": ["--label", "cell_type", "--value", "pct", "--low", "lo", "--high", "hi", "--group", "condition",
                     "--y-label", "Share of molecules (%)"],
            "lines": ["--x", "dist_um", "--y", "share", "--low", "lo", "--high", "hi", "--group", "program",
                      "--x-label", "Distance from the plaque (µm)"],
            "forest": ["--label", "donor", "--estimate", "log2fc", "--low", "low", "--high", "high"],
            "heatmap": ["--row", "program", "--center", "0", "--annotate", "--value-label", "log2 enrichment"],
            "volcano": ["--effect", "beta", "--p", "p", "--label", "gene", "--p-max", "0.01"],
            "box": ["--value", "share", "--group", "donor", "--order", "Donor 3,Donor 1"],
            "violin": ["--value", "share", "--group", "donor"],
            "ridge": ["--value", "share", "--group", "donor"],
            "upset": ["--sets", "Xenium,CosMx,MERSCOPE", "--y-label", "Genes"],
            "scatter": ["--x", "fold_a", "--y", "fold_b", "--label", "gene", "--group", "tissue", "--diagonal",
                        "--plot-title", "The two folds agree"],
        }
        table_of = {"violin": "box", "ridge": "box"}
        for k, opts in calls.items():
            cmd = [sys.executable, SCRIPT, k, t[table_of.get(k, k)], *opts, "--out-dir", res, "--step", k,
                   "--title", f"A {k} plot", "--font-size", "8", "--width-mm", "110"]
            pr = subprocess.run(cmd, capture_output=True, text=True, cwd=d)
            assert pr.returncode == 0, (k, pr.stderr)
            printed = [ln for ln in pr.stdout.splitlines() if ln.strip()]
            for end in (".png", ".pdf", ".caption.md"):
                assert any(ln.endswith(f".{k}{end}") and os.path.isfile(ln) for ln in printed), (k, end, printed)
            cap = open([ln for ln in printed if ln.endswith(".caption.md")][0], encoding="utf-8").read()
            assert "<!--" in cap and "From the table" in cap, cap
        folders = sorted(n for n in os.listdir(res) if n[:2].isdigit())
        assert folders[0] == "01-bars" and len(folders) == len(calls), folders
        with open(os.path.join(res, "results.log.jsonl"), encoding="utf-8") as f:
            log = [json.loads(ln) for ln in f if ln.strip()]
        assert [e["title"] for e in log][:2] == ["A bars plot", "A lines plot"]
        # a missing column: one sentence, exit 2
        pr = subprocess.run([sys.executable, SCRIPT, "bars", t["bars"], "--label", "nope", "--value", "pct",
                             "--out-dir", os.path.join(d, "x")], capture_output=True, text=True)
        assert pr.returncode == 2 and pr.stderr.startswith("error: ") and "cell_type" in pr.stderr, pr.stderr
        pr = subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True)
        assert pr.returncode == 0 and "sankey.py" in pr.stdout
    finally:
        shutil.rmtree(d, ignore_errors=True)


def check_bars_one_per_label_and_no_label():
    """A group column with one bar per label only colours the bars (each bar sits on its tick), and an empty
    label given on the command line leaves the axis without one."""
    import matplotlib.pyplot as plt
    fig = P.bars(["a", "b", "c", "d"], [1, 2, 3, 4], group=["x", "x", "y", "y"], horizontal=False)
    ax = fig.axes[0]
    centres = sorted(round(r.get_x() + r.get_width() / 2, 6) for r in ax.patches if r.get_height() > 0)
    assert centres == [0, 1, 2, 3], centres
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["x", "y"]
    plt.close(fig)
    fig = P.bars(["a", "a", "b", "b"], [1, 2, 3, 4], group=["x", "y", "x", "y"], horizontal=False)
    centres = sorted(round(r.get_x() + r.get_width() / 2, 6) for r in fig.axes[0].patches if r.get_height() > 0)
    assert centres == [-0.2, 0.2, 0.8, 1.2], centres      # two bars per label stay side by side
    plt.close(fig)
    assert P._given("", "column name") == "" and P._given(None, "column name") == "column name"


CHECKS = [check_colors, check_each_kind_draws, check_labels_do_not_overlap, check_script_end_to_end,
          check_bars_one_per_label_and_no_label]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_plots.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
