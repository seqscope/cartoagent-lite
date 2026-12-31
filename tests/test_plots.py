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

import inprocess  # noqa: E402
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
            "points": P.points(v, g, xlabel="Value"),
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
            "points": ["--value", "share", "--label", "donor", "--show-n", "--vline", "2", "--where",
                       "donor=Donor 1,Donor 3"],
        }
        table_of = {"violin": "box", "ridge": "box", "points": "box"}
        for k, opts in calls.items():
            argv = [k, t[table_of.get(k, k)], *opts, "--out-dir", res, "--step", k, "--title", f"A {k} plot",
                    "--font-size", "8", "--width-mm", "110"]
            if k == "bars":                     # once as a script; the other kinds in this process (tests/inprocess.py)
                pr = subprocess.run([sys.executable, SCRIPT, *argv], capture_output=True, text=True, cwd=d)
            else:
                pr = inprocess.run("plots", argv, cwd=d)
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
        pr = inprocess.run("plots", ["bars", t["bars"], "--label", "nope", "--value", "pct",
                                     "--out-dir", os.path.join(d, "x")])
        assert pr.returncode == 2 and pr.stderr.startswith("error: ") and "cell_type" in pr.stderr, pr.stderr
        pr = inprocess.run("plots", ["--help"])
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


def _error(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except P.PlotsError as e:
        return str(e)
    raise AssertionError("no PlotsError")


def _draw(kind, table, *opts, **more):
    """(figure, caption) of the script's options for a table {column: [text]}."""
    args = P._parser().parse_args([kind, "x.tsv", *opts])
    for k, v in more.items():
        setattr(args, k, v)
    data = {c: [str(v) for v in vals] for c, vals in table.items()}
    return P.draw_table(args, list(data), P.where_rows(list(data), data, args.where))


def check_points():
    """The rows, their order by the median, the counts, and the labels without a value."""
    import matplotlib.pyplot as plt
    t = {"lab": ["a", "a", "b", "c", "b", "a"], "v": [1, 9, 4, "", 6, 2]}
    fig, cap = _draw("points", t, "--label", "lab", "--value", "v", "--show-n")
    ax = fig.axes[0]
    assert [x.get_text() for x in ax.get_yticklabels()] == ["b (2)", "a (3)"]
    assert ax.get_ylim() == (1.5, -0.5)                                  # the first row on top
    dots = [sorted(c.get_offsets()[:, 0].tolist()) for c in ax.collections]
    assert dots == [[4, 6], [1, 2, 9]]
    bars = [ln.get_xdata()[0] for ln in ax.lines if len(ln.get_xdata()) == 2 and ln.get_linewidth() == 1.4]
    assert bars == [5, 2]                                                # an even count: the mean of the middle two
    assert "No value, not drawn: c." in cap and "largest first" in cap, cap
    fig, cap = _draw("points", t, "--label", "lab", "--value", "v", "--sort", "up", "--xlim", "0", "5")
    assert [x.get_text() for x in fig.axes[0].get_yticklabels()] == ["a", "b"]
    assert "2 points lie outside the axes and are not drawn." in cap, cap
    fig, _ = _draw("points", t, "--label", "lab", "--value", "v", "--order", "a")
    assert [x.get_text() for x in fig.axes[0].get_yticklabels()] == ["a", "b"]
    assert P.medians([1, 9, 4, float("nan"), 6, 2], t["lab"]) == {"a": (3, 2.0), "b": (2, 5.0)}
    assert "not both" in _error(_draw, "points", t, "--label", "lab", "--value", "v", "--sort", "up", "--order", "a")
    assert _error(P.points, [float("nan")], ["a"]) == "No label has a value to draw."
    plt.close("all")


def check_where_and_comma_names():
    """--where by text and by number, its errors, and values that hold commas."""
    head = ["K", "name", "v"]
    pod = "Podocyte (NPHS1, NPHS2)"
    data = {"K": ["39", "39.0", "4", "7"], "name": [pod, "T cell", "B cell", pod], "v": ["1", "2", "3", "4"]}
    assert P.where_rows(head, data, ["K=39"])["v"] == ["1", "2"]
    assert P.where_rows(head, data, ["K=39,4", "name=B cell"])["v"] == ["3"]
    assert P.where_rows(head, data, [f"name={pod}"])["v"] == ["1", "4"]
    assert P.where_rows(head, data, [f"name=B cell,{pod}"])["v"] == ["1", "3", "4"]
    assert P.where_rows(head, data, None) is data
    assert _error(P.where_rows, head, data, ["K"]) == "--where takes COL=VALUE, not 'K'."
    assert "no column 'x' (--where)" in _error(P.where_rows, head, data, ["x=1"])
    assert _error(P.where_rows, head, data, ["K=9"]) == "--where K=9 leaves no rows; column 'K' holds 39, 39.0, 4, 7."
    assert P.split_list(f"a, {pod},b", [pod]) == ["a", pod, "b"]
    assert P.split_list("a,b") == ["a", "b"]
    assert P.color_pairs(f"a=#111111,{pod}=red") == {"a": "#111111", pod: "red"}
    assert "not 'b'" in _error(P.color_pairs, "a=red,b")
    fig, _ = _draw("bars", data, "--label", "name", "--value", "v", "--order", f"{pod},T cell")
    assert [x.get_text() for x in fig.axes[0].get_yticklabels()][:2] == [pod, "T cell"]


def check_volcano_classes():
    """With classes the colours and the legend are theirs, and no line is drawn at p_max."""
    from matplotlib.colors import to_hex
    t = {"e": [1, 2, -1, -2, 0.5, 3], "p": [1e-3, 1e-5, 1e-2, 1e-8, 0.5, 0.2], "g": list("abcdef"),
         "cls": ["x", "x", "y", "x", "", "y"]}
    fig, cap = _draw("volcano", t, "--effect", "e", "--p", "p", "--label", "g", "--group", "cls", "--top", "1",
                     "--colors", "y=#00ff00", "--order", "y,x")
    ax = fig.axes[0]
    assert [x.get_text() for x in ax.get_legend().get_texts()] == ["y (2)", "x (3)", "no class (1)"]
    assert len([ln for ln in ax.lines if len(set(ln.get_ydata())) == 1 and len(ln.get_xdata()) == 2
                and ln.get_xdata()[0] == 0]) == 0                        # no horizontal line
    col = {}
    for c in ax.collections:
        for (x, _), f in zip(c.get_offsets(), c.get_facecolors()):
            col[float(x)] = to_hex(f)
    assert col[-1.0] == col[3.0] == "#00ff00" and col[0.5] == P.NEUTRAL.lower() and len(set(col.values())) == 3, col
    assert sorted(x.get_text() for x in ax.texts) == ["b", "d"] and "coloured by cls" in cap
    fig, cap = _draw("volcano", t, "--effect", "e", "--p", "p", "--group", "cls", "--ylim", "0", "4", "--xlim", "-2.5",
                     "2.5", "--hline", "2")
    assert "2 points beyond the upper end of the y axis are drawn there as triangles." in cap, cap
    assert "Dashed lines at y = 2." in cap and "1 point lies outside the axes and is not drawn." in cap, cap
    assert fig.axes[0].get_ylim() == (0, 4)
    assert "Say what is coloured" in _error(_draw, "volcano", t, "--effect", "e", "--p", "p", p_max=None)


def check_scatter_sizes():
    """Dot areas, their key, --genes, and the errors of a column that cannot be a size."""
    s, key = P.dot_areas([0, 50, 100, float("nan")], largest=60)
    assert s.tolist() == [1.5, 30.75, 60, 1.5]
    assert [t for t, _ in key] == ["100", "20", "10"] and key[0][1] == 60
    s, key = P.dot_areas([0.01, 0.0001, 1], "log10p", 60)
    assert np.allclose(s, [30.75, 60, 1.5]) and len(key) == 4
    assert len(P.dot_areas([1e-12, 0.5], "log10p", 60)[1]) == 4          # at most four, down to the smallest p
    assert "holds a value below 0" in _error(P.dot_areas, [-1, 2])
    assert "p-values above 0" in _error(P.dot_areas, [0, 0.1], "log10p")
    t = {"x": [1, 2, 3, 4], "y": [1, 3, 2, 5], "n": [5, 100, 20, 50], "g": list("abcd"), "cls": ["u", "v", "u", "v"]}
    fig, cap = _draw("scatter", t, "--x", "x", "--y", "y", "--size", "n", "--label", "g", "--genes", "b,d", "--group",
                     "cls", "--diagonal", "--xlim", "0", "6", "--ylim", "0", "6")
    ax = fig.axes[0]
    assert sorted(x.get_text() for x in ax.texts) == ["b", "d"] and "grows with n" in cap
    assert [c.get_sizes().tolist() for c in ax.collections] == [
        sorted(c.get_sizes().tolist(), reverse=True) for c in ax.collections]               # large dots below
    diagonal = [ln for ln in ax.lines if ln.get_linewidth() == 0.5][0]
    assert list(diagonal.get_xdata()) == [0, 6]
    legends = [a for a in ax.get_children() if type(a).__name__ == "Legend"]
    assert len(legends) == 2 and {x.get_text() for x in legends[0].get_texts() + legends[1].get_texts()} >= {"u", "v",
                                                                                                             "100"}
    # labels keep clear of dots of different sizes
    rng = np.random.default_rng(5)
    x, y = rng.normal(0, 1, 80), rng.normal(0, 1, 80)
    fig = P.scatter(x, y, [f"g{i}" if i < 12 else "" for i in range(80)], size=rng.uniform(1, 100, 80))
    ax = fig.axes[0]
    assert P.overlaps(list(ax.texts), fs.renderer(fig))[0] == 0


def check_ridge_weights():
    """A histogram with weights is the same curve as its values written out; the weighted median."""
    grid = np.linspace(-3, 5, 200)
    a = P.density([0, 1, 2], grid, 0.7, [1, 2, 1])
    b = P.density([0, 1, 1, 2], grid, 0.7)
    assert np.abs(a - b).max() < 1e-9
    assert abs(b.sum() * (grid[1] - grid[0]) - 1) < 1e-2
    assert P.medians([0, 1, 2], ["a"] * 3, [1, 2, 1]) == {"a": (3, 1.0)}
    t = {"v": [0, 1, 2, 5, 6], "n": [1, 2, 1, 1, 3], "g": ["a", "a", "a", "b", "b"]}
    fig, cap = _draw("ridge", t, "--value", "v", "--group", "g", "--weight", "n", "--bandwidth", "0.5", "--median",
                     "--sort", "down")
    ax = fig.axes[0]
    assert [x.get_text() for x in ax.get_yticklabels()] == ["b", "a"]
    assert [x.get_text() for x in ax.texts] == ["6.00", "1.00"] and "counts n times" in cap, cap
    assert "--weight needs --bandwidth" in _error(_draw, "ridge", t, "--value", "v", "--group", "g", "--weight", "n")


def check_lines_texts_and_spread():
    """A text column on x stands in table order; --spread is the same band as --low and --high."""
    t = {"x": ["far", "near", "in", "far", "near", "in"], "y": [1, 2, 3, 3, 2, 1], "sd": [0.5] * 6,
         "lo": [0.5, 1.5, 2.5, 2.5, 1.5, 0.5], "hi": [1.5, 2.5, 3.5, 3.5, 2.5, 1.5], "g": ["a"] * 3 + ["b"] * 3}
    base = ["--x", "x", "--y", "y", "--group", "g"]
    one, cap = _draw("lines", t, *base, "--spread", "sd")
    two, _ = _draw("lines", t, *base, "--low", "lo", "--high", "hi")
    ax = one.axes[0]
    assert [x.get_text() for x in ax.get_xticklabels()] == ["far", "near", "in"]
    assert ax.lines[0].get_xdata().tolist() == [0, 1, 2] and ax.lines[0].get_ydata().tolist() == [1, 2, 3]
    for a, b in zip(ax.collections, two.axes[0].collections):
        assert np.array_equal(a.get_paths()[0].vertices, b.get_paths()[0].vertices)
    assert "the bands reach sd either way" in cap
    assert "not both" in _error(_draw, "lines", t, *base, "--spread", "sd", "--low", "lo", "--high", "hi")


def check_label_colors_and_sort():
    """Colours of single labels, the order by value, and a heatmap's colour map."""
    from matplotlib.colors import to_hex
    t = {"k": ["a", "b", "c"], "v": [1, 3, 2], "lo": [0, 2, 1], "hi": [2, 4, 3]}
    fig, _ = _draw("bars", t, "--label", "k", "--value", "v", "--sort", "down", "--vertical",
                   label_colors={"b": "#ff0000"})
    ax = fig.axes[0]
    assert [x.get_text() for x in ax.get_xticklabels()] == ["b", "c", "a"]
    assert {round(r.get_x() + r.get_width() / 2): to_hex(r.get_facecolor()) for r in ax.patches} == {
        0: "#ff0000", 1: P.BASE.lower(), 2: P.BASE.lower()}
    fig, cap = _draw("forest", t, "--label", "k", "--estimate", "v", "--low", "lo", "--high", "hi", "--order", "c")
    assert [x.get_text() for x in fig.axes[0].get_yticklabels()] == ["c", "a", "b"]
    fig, _ = _draw("heatmap", t, "--row", "k", "--cmap", "Greys", label_colors={"a": "#00ff00"})
    assert fig.axes[0].images[0].get_cmap().name == "Greys"
    assert [to_hex(ln.get_markerfacecolor()) for ln in fig.axes[0].lines] == ["#00ff00"]
    assert _error(_draw, "heatmap", t, "--row", "k", "--cmap", "nope") == "--cmap: matplotlib has no colour map 'nope'."


def check_forest_without_intervals():
    """A row whose low or high is missing shows its estimate alone; the caption counts such rows; a table without any
    interval is drawn with a warning. An infinite end is an end."""
    import logging
    opts = ["--label", "k", "--estimate", "v", "--low", "lo", "--high", "hi"]
    said = []

    class Keep(logging.Handler):
        def emit(self, record):
            said.append(record.getMessage())
    keep = Keep()
    P.log.addHandler(keep)
    try:
        t = {"k": list("abcde"), "v": [1, 3, 2, "", -1], "lo": [0, "", 1, "", "-inf"], "hi": [2, 4, "nan", "", 0]}
        fig, cap = _draw("forest", t, *opts)
        ax = fig.axes[0]
        assert [x.get_text() for x in ax.texts] == ["1 (0 to 2)", "3", "2", "-1 (-inf to 0)"]
        ends = [ln.get_xdata() for ln in ax.lines if len(ln.get_xdata()) == 2 and ln.get_linestyle() == "-"]
        assert [bool(np.isnan(x).any()) for x in ends] == [False, True, True, True, False]     # a half interval: no line
        assert "with their intervals (lo to hi)" in cap and "2 rows have no interval." in cap, cap
        assert cap.endswith("1 row has no estimate.") and not said, (cap, said)
        # the caption of a table with every interval is as it was
        full = {"k": ["a", "b"], "v": [1, 2], "lo": [0, 1], "hi": [2, 3]}
        assert _draw("forest", full, *opts)[1] == \
            "Estimates of v (dots) with their intervals (lo to hi), one row per k; the dashed line is 0."
        assert not said
        fig, cap = _draw("forest", {**full, "lo": ["", ""], "hi": ["", ""]}, *opts, "--sort", "down")
        assert [x.get_text() for x in fig.axes[0].texts] == ["2.00", "1.00"]
        assert cap == ("Estimates of v (dots), one row per k; the dashed line is 0. Sorted by the estimate, largest "
                       "first. No row has an interval."), cap
        assert said == ["no row has both 'lo' and 'hi': the estimates are drawn without intervals"], said
    finally:
        P.log.removeHandler(keep)
    import matplotlib.pyplot as plt
    plt.close("all")


CHECKS = [check_forest_without_intervals, check_colors, check_each_kind_draws, check_labels_do_not_overlap, check_script_end_to_end,
          check_bars_one_per_label_and_no_label, check_points, check_where_and_comma_names, check_volcano_classes,
          check_scatter_sizes, check_ridge_weights, check_lines_texts_and_spread, check_label_colors_and_sort]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_plots.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
