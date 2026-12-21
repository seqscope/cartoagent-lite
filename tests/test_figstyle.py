#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-11-28 (the figure style moved from cartoagent). Transform: author.
"""cartoagent_lite.figstyle and cartoagent_lite.tables: label text, gene lists in names, dot sizes, the style and a
plain save; the page (light or dark: which colours are swapped while a figure is saved, and that the figure is
restored); the TSV reader strips a leading '#' and the writer writes 6 significant digits.

Run: python3 tests/test_figstyle.py   (needs numpy, pandas and matplotlib; prints SKIP without them)
"""

import importlib.util
import os
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS_DIR))

if any(importlib.util.find_spec(p) is None for p in ("numpy", "pandas", "matplotlib")):
    print("SKIP tests/test_figstyle.py (numpy, pandas or matplotlib not importable)")
    sys.exit(0)

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cartoagent_lite import figstyle as F  # noqa: E402
from cartoagent_lite import tables  # noqa: E402


def check_label_text():
    assert F.label_text(3, "T cell") == "3:T cell" and F.label_text(3, "3") == "3"
    assert F.label_text(3.0, "T", mode="name") == "T" and F.label_text(3, None, mode="K") == "3"
    assert F.label_text(10, "Macrophage", "members:name", members=[10, 37]) == "10, 37 Macrophage"
    assert F.label_text(10, "Macrophage", "name (members)", members="10,37") == "Macrophage (10, 37)"
    assert F.label_text(13, "B cell", "members:name") == "13 B cell"
    assert F.label_text(2, "All other", "members:name", members=[]) == "All other"
    assert F.label_text(1, "T", "members:name", members=[1, 2, 3, 4, 5], max_members=2) == "1, 2, +3 T"
    assert F.label_text(1, "T", "name (members)", members=[1, 2, 3], max_members=0) == "T (+3)"
    assert F.label_text(4, "Podocyte (NPHS1, NPHS2, PODXL)", "K:name", name_genes=2) == "4:Podocyte (NPHS1, NPHS2)"
    assert F.label_text(3, "x (A1, B2)", "K:name") == "3:x (A1, B2)"
    for mode in ("K", "name", "K:name"):
        assert F.label_text(5, "5", mode) == "5", mode
    assert set(F.MEMBER_MODES) <= set(F.LABEL_MODES)


def check_members_and_genes():
    assert F.members_text([10, 37.0, "x"]) == "10, 37, x"
    assert F.members_text("1,2,3", max_members=1) == "1, +2"
    assert F.members_text(None) == ""
    assert F.shorten_genes("Tumour (P2) epithelium (EPCAM, KRT20, CDX2)", 1) == "Tumour (P2) epithelium (EPCAM)"
    assert F.shorten_genes("Mixed (early, late, mid)", 1) == "Mixed (early, late, mid)"
    assert F.shorten_genes("A (CD3E, CD4; FOXP3, IL2RA)", 1) == "A (CD3E; FOXP3)"
    assert F.shorten_genes("A (CD3E, CD4)", None) == "A (CD3E, CD4)"


def check_dot_area():
    f = np.array([0.0, 0.25, 1.0])
    assert np.allclose(F.dot_area_fraction(f, "sqrt"), [0.0, 0.5, 1.0])
    assert np.allclose(F.dot_area_fraction(f, "linear"), f)
    lg = F.dot_area_fraction(f, "log1p", s0=0.01)
    assert lg[0] == 0 and abs(lg[2] - 1) < 1e-12 and 0.5 < lg[1] < 1
    for bad in (lambda: F.dot_area_fraction(f, "cube"), lambda: F.dot_area_fraction(f, "log1p", s0=0)):
        try:
            bad()
            raise AssertionError("accepted")
        except ValueError:
            pass
    assert abs(F.mm(25.4) - 1.0) < 1e-12 and np.allclose(F.mm(25.4, 50.8), (1.0, 2.0))


def check_style_and_save():
    fam = F.style(7)
    assert fam in F.FONTS
    rc = matplotlib.rcParams
    assert rc["figure.dpi"] == 300 and rc["savefig.dpi"] == 300 and rc["font.size"] == 7 and rc["pdf.fonttype"] == 42
    assert F._STYLED[0] == 7
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=F.mm(40, 30))
    ax = fig.add_axes([0.1, 0.1, 0.8, 0.8])
    sc, to_s, vmax = F.dot_matrix(ax, [[1.0, -2.0], [np.nan, 0.5]], [[1.0, 0.5], [0.2, 0.0]], vmax=3, cell_mm=3.0)
    assert len(sc.get_offsets()) == 3 and vmax == 3
    assert abs(float(to_s(1.0)) - (3.0 * 0.95 / 25.4 * 72) ** 2) < 1e-9
    hs = F.size_handles([0.1, 1.0], lambda v: float(to_s(v)))
    assert len(hs) == 2 and hs[1].get_markersize() > hs[0].get_markersize()
    d = tempfile.mkdtemp()
    try:
        paths = F.save_figure(fig, os.path.join(d, "sub", "fig"))
        assert [os.path.basename(p) for p in paths] == ["fig.png", "fig.pdf"]
        with open(paths[0], "rb") as f:
            assert f.read(8) == b"\x89PNG\r\n\x1a\n"
        with open(paths[1], "rb") as f:
            pdf = f.read()
        assert pdf[:5] == b"%PDF-" and b"cartoagent-lite" in pdf
        assert not plt.fignum_exists(fig.number)
        p = os.path.join(d, "t.tsv")
        with open(p, "w") as f:
            f.write("#gene\tx\nA\t1.5\nB\tNA\n")
        t = tables.read_tsv(p)
        assert list(t.columns) == ["gene", "x"] and t.x.isna().iloc[1]
        tables.write_tsv(pd.DataFrame({"v": [1 / 3]}), os.path.join(d, "o", "w.tsv"))
        with open(os.path.join(d, "o", "w.tsv")) as f:
            assert f.read() == "v\n0.333333\n"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert F.MISSING_HEX == "#808080"


def _rgb(c):
    return tuple(round(float(v), 3) for v in matplotlib.colors.to_rgba(c)[:3])


def _page_figure():
    """A figure with one plot (dots, a line, a bar, a legend with a frame) and one map with pieces on it."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(3, 3), dpi=100)
    ax = fig.add_axes([0.15, 0.58, 0.7, 0.34])
    sc = ax.scatter([0, 1, 2], [0, 1, 0], c=["#ffffff", "#000000", "#e41a1c"], edgecolors="#222222")
    ax.set_title("title", color="black")
    ax.set_xlabel("x")
    grey, = ax.plot([0, 2], [0.2, 0.2], color="#555555")
    blue, = ax.plot([0, 2], [0.5, 0.5], color="#1f78b4")
    dots, = ax.plot([0, 1], [0.8, 0.8], ls="", marker="o", color="#222222", markeredgecolor="black")
    bar = ax.bar([1.5], [0.6], width=0.2, color="#a6a6a6", edgecolor="black")[0]
    on_bar = ax.text(1.5, 0.3, "b", color="white", ha="center", va="center")
    chip = Rectangle((0, 0), 1, 1, facecolor="#000000", edgecolor="#999999", label="chip")
    leg = ax.legend(handles=[chip], frameon=True, facecolor="white", edgecolor="#cccccc", loc="upper left",
                    bbox_to_anchor=(1.0, 1.0))
    note = fig.text(0.9, 0.5, "note", color="#666666", bbox=dict(facecolor="white", edgecolor="black"))
    iax = fig.add_axes([0.15, 0.08, 0.7, 0.34])
    img = np.zeros((10, 10, 3))
    img[:, :5] = 1.0
    iax.imshow(img, extent=(0, 10, 10, 0))
    iax.set_aspect("auto")
    on_map = iax.text(5, 5, "on map", color="white", ha="center", va="center")
    off, = iax.plot([8, 30, 30, 8], [8, 8, 30, 30], color="white")      # an outline, mostly off the map
    bar_on_map, = iax.plot([1, 3], [9, 9], color="black")
    in_leg = iax.legend(handles=[Rectangle((0, 0), 1, 1, facecolor="#33a02c", label="in")], loc="lower right",
                        labelcolor="black")
    beside = iax.text(1.05, 0.5, "beside", color="black", transform=iax.transAxes)
    iax.set_xlim(0, 10)
    iax.set_ylim(10, 0)
    return fig, dict(ax=ax, iax=iax, sc=sc, grey=grey, blue=blue, dots=dots, bar=bar, leg=leg, note=note, on_bar=on_bar,
                     on_map=on_map, off=off, bar_on_map=bar_on_map, in_leg=in_leg, beside=beside)


def _colours(p):
    """What the page may change, read from the figure as it is now."""
    ax, iax, leg = p["ax"], p["iax"], p["leg"]
    tick = ax.xaxis.get_major_ticks()[0]
    return {
        "title": _rgb(ax.title.get_color()), "xlabel": _rgb(ax.xaxis.label.get_color()),
        "spine": _rgb(ax.spines["left"].get_edgecolor()), "axes": _rgb(ax.patch.get_facecolor()),
        "tick": _rgb(tick.tick1line.get_markeredgecolor()), "ticklabel": _rgb(tick.label1.get_color()),
        "dot_face": np.array(p["sc"].get_facecolors()).round(3).tolist(),
        "dot_edge": np.array(p["sc"].get_edgecolors()).round(3).tolist(),
        "grey": _rgb(p["grey"].get_color()), "blue": _rgb(p["blue"].get_color()),
        "dots_face": _rgb(p["dots"].get_markerfacecolor()), "dots_edge": _rgb(p["dots"].get_markeredgecolor()),
        "bar_face": _rgb(p["bar"].get_facecolor()), "bar_edge": _rgb(p["bar"].get_edgecolor()),
        "legend_face": _rgb(leg.get_frame().get_facecolor()), "legend_edge": _rgb(leg.get_frame().get_edgecolor()),
        "legend_text": _rgb(leg.get_texts()[0].get_color()),
        "chip_face": _rgb(leg.legend_handles[0].get_facecolor()),
        "chip_edge": _rgb(leg.legend_handles[0].get_edgecolor()),
        "note": _rgb(p["note"].get_color()), "note_box": _rgb(p["note"].get_bbox_patch().get_facecolor()),
        "on_bar": _rgb(p["on_bar"].get_color()),
        "on_map": _rgb(p["on_map"].get_color()), "off": _rgb(p["off"].get_color()),
        "bar_on_map": _rgb(p["bar_on_map"].get_color()),
        "in_leg_text": _rgb(p["in_leg"].get_texts()[0].get_color()),
        "map_ticklabel": _rgb(iax.xaxis.get_major_ticks()[0].label1.get_color()),
        "map_spine": _rgb(iax.spines["left"].get_edgecolor()), "beside": _rgb(p["beside"].get_color()),
    }


def check_page():
    import io
    import matplotlib.pyplot as plt
    W, K, INK = (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), _rgb("#222222")
    assert F.page() == "light" and F.PAGES == ("light", "dark")
    assert _rgb(F.opposite("black")) == W and _rgb(F.opposite("#222222")) == _rgb("#dddddd")
    assert _rgb(F.opposite("#555555")) == _rgb("#aaaaaa") and F.opposite((0, 0, 0, 0.5))[3] == 0.5
    assert F.opposite("#e41a1c") is None and F.opposite("none") is None and F.opposite("face") is None
    try:
        F.set_page("sepia")
        raise AssertionError("accepted")
    except ValueError:
        pass
    F.style()
    fig, parts = _page_figure()
    before = _colours(parts)

    def png(bg):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=100, facecolor=bg)
        return buf.getvalue()

    # light page: white, the figure untouched, the same bytes as a plain save
    plain = png("white")
    with F.paged(fig) as bg:
        assert bg == "white" and _colours(parts) == before
        assert png(bg) == plain
    # dark page
    assert F.set_page("dark") == "light" and F.page() == "dark"
    try:
        with F.paged(fig) as bg:
            assert bg == "black"
            got = _colours(parts)
            with F.paged(fig) as again:                 # a block inside another swaps nothing back
                assert again == "black" and _colours(parts) == got
            dark = png(bg)
        assert _colours(parts) == before                # the figure is as it was
        assert png("white") == plain                    # and is drawn as it was
        swapped = dict(title=W, xlabel=_rgb("#dddddd"), spine=_rgb("#dddddd"), axes=K, tick=_rgb("#dddddd"),
                       ticklabel=_rgb("#dddddd"), grey=_rgb("#aaaaaa"), dots_edge=W, bar_edge=W, legend_face=K,
                       legend_edge=_rgb("#333333"), legend_text=_rgb("#dddddd"), chip_edge=_rgb("#666666"),
                       note=_rgb("#999999"), note_box=K, map_ticklabel=_rgb("#dddddd"), map_spine=_rgb("#dddddd"),
                       beside=W)
        for k, v in swapped.items():
            assert got[k] == v and before[k] != v, (k, before[k], got[k], v)
        kept = ["dot_face", "blue", "dots_face", "bar_face", "chip_face", "on_bar", "on_map", "off", "bar_on_map",
                "in_leg_text"]
        for k in kept:
            assert got[k] == before[k], (k, before[k], got[k])
        assert set(swapped) | set(kept) | {"dot_edge"} == set(before)
        assert got["dots_face"] == INK                  # the face followed the line colour: kept as it was
        assert [tuple(e[:3]) for e in got["dot_edge"]] == [_rgb("#dddddd")]
        # the picture: black corners, and the map the same pixels on both pages
        from matplotlib import image as mimage
        lp, dp = (mimage.imread(io.BytesIO(b), format="png")[:, :, :3] for b in (plain, dark))
        assert (lp[0, 0] == 1).all() and (dp[0, 0] == 0).all() and (dp[-1, -1] == 0).all()
        y0, y1, x0, x1 = 300 - 120, 300 - 55, 55, 190   # inside the map, clear of what is drawn on it
        assert np.array_equal(lp[y0:y1, x0:x1], dp[y0:y1, x0:x1])
        # save_figure honours the page
        d = tempfile.mkdtemp()
        try:
            path, = F.save_figure(fig, os.path.join(d, "dark"), dpi=100, formats=("png",), close=False)
            a = mimage.imread(path)[:, :, :3]
            assert (a[0, 0] == 0).all() and (a[-1, -1] == 0).all() and _colours(parts) == before
            assert F.set_page("light") == "dark"
            path, = F.save_figure(fig, os.path.join(d, "light"), dpi=100, formats=("png",), close=False)
            assert (mimage.imread(path)[0, 0, :3] == 1).all()
        finally:
            shutil.rmtree(d, ignore_errors=True)
        # a failure inside the block still gives the figure back
        F.set_page("dark")
        try:
            with F.paged(fig):
                raise RuntimeError("stop")
        except RuntimeError:
            pass
        assert _colours(parts) == before and not getattr(fig, F._PAGED, False)
    finally:
        F.set_page("light")
        plt.close(fig)


def check_page_special_cases():
    """Markers with no face, a text in a box of its own, a faint band, a table, axes laid over a map; a figure
    with no axes."""
    import matplotlib.pyplot as plt
    W, K = (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)
    F.style()
    fig = plt.figure(figsize=(3, 3), dpi=100)
    ax = fig.add_axes([0.15, 0.55, 0.7, 0.4])
    cross, = ax.plot([0, 1], [1, 1], "x", color="black")           # no face: the colour is ink
    dot, = ax.plot([0, 1], [2, 2], "o", color="black")             # a face: kept
    ax.axvspan(0.2, 0.8, color="#dddddd", alpha=0.3)               # a faint band: the page shows through
    on_band = ax.text(0.5, 1.5, "band", color="black", ha="center")
    boxed = ax.text(0.5, 2.5, "boxed", color="black", ha="center", bbox=dict(facecolor="yellow", edgecolor="black"))
    white = ax.text(0.5, 0.5, "white", color="black", ha="center", bbox=dict(facecolor="white", edgecolor="none"))
    ax.set_ylim(0, 3)
    tab = ax.table(cellText=[["a", "b"]], cellColours=[["yellow", "none"]], loc="bottom")
    hax = fig.add_axes([0.15, 0.1, 0.7, 0.3])
    hax.pcolormesh(np.arange(16).reshape(4, 4))
    over = fig.add_axes(hax.get_position(), frameon=False)         # axes laid over the map: labels beside it
    over.yaxis.tick_right()
    over.set_xticks([])
    inner = over.text(0.5, 0.5, "inner", color="white", transform=over.transAxes)
    fig.canvas.draw()

    def now():
        cells = tab.get_celld()
        return dict(cross=_rgb(cross.get_color()), dot=_rgb(dot.get_color()), on_band=_rgb(on_band.get_color()),
                    boxed=_rgb(boxed.get_color()), boxed_edge=_rgb(boxed.get_bbox_patch().get_edgecolor()),
                    white=_rgb(white.get_color()), white_box=_rgb(white.get_bbox_patch().get_facecolor()),
                    cell_a=_rgb(cells[0, 0].get_text().get_color()), cell_b=_rgb(cells[0, 1].get_text().get_color()),
                    over=_rgb(over.yaxis.get_major_ticks()[0].label2.get_color()), inner=_rgb(inner.get_color()))

    before = now()
    F.set_page("dark")
    try:
        with F.paged(fig):
            got = now()
        assert now() == before
        D = _rgb("#dddddd")
        assert got == dict(cross=W, dot=K, on_band=W, boxed=K, boxed_edge=W, white=W, white_box=K, cell_a=before["cell_a"],
                           cell_b=D, over=D, inner=W), got
        empty = plt.figure(figsize=(1, 1))                          # no axes, nothing drawn
        with F.paged(empty) as bg:
            assert bg == "black"
        plt.close(empty)
    finally:
        F.set_page("light")
        plt.close(fig)


CHECKS = [check_label_text, check_members_and_genes, check_dot_area, check_style_and_save, check_page,
          check_page_special_cases]


def main():
    for fn in CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_figstyle.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
