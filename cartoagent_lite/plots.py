#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-15 (starter plots in the one figure style, for figures no
#   lite script makes; the label repel routine is new, after the idea of ggrepel). Transform: author.
"""plots — starter plots in the one figure style (figstyle), for a figure that no lite script makes.

    python3 cartoagent_lite/plots.py <kind> TABLE [options] [--out-dir DIR] [--step NAME --title TEXT]

TABLE is a tab-separated (or, for a .csv name, comma-separated) table with a header line; columns are named by
their header. Each kind is also one Python call that takes plain arrays and returns a matplotlib Figure:

    from cartoagent_lite import plots, figstyle
    fig = plots.bars(["A", "B"], [1.2, 3.4], low=[1.0, 2.9], high=[1.5, 3.8], ylabel="Share of molecules (%)")
    figstyle.save_figure(fig, "results/05-shares/shares")

Kinds (the table columns each needs):

bars     a bar per label, with an interval when --low and --high (or --spread, half its width) are given: --label
         --value [--low --high] [--group] (bars of the groups side by side, one colour each). Long labels make
         the bars horizontal.
lines    profiles: --x --y [--group] [--low --high | --spread] (a band). A line per group, named at its right end
         when the names fit, else in a legend. --x may hold texts, which stand side by side.
forest   estimates with intervals, a row each, and a reference line: --label --estimate --low --high [--ref 0]
         [--group] [--log-x]. A row without an interval shows its estimate alone, and the caption counts them.
heatmap  a matrix of colours: from a long table (--row --col --value) or a wide one (--row and the number columns,
         or --columns A,B,..). Sequential colours, or diverging around --center; --cmap for another colour map.
         --annotate writes the values.
volcano  effect against -log10 p: --effect --p [--label] [--p-max 0.05] [--min-effect 0] [--top 10]. Points
         that pass both are coloured by side; the strongest are named, labels kept apart from each other and
         from the points. With --group each class of points has a colour instead.
box      one box per group with its points: --value --group [--order].
violin   one violin per group with its median: --value --group [--order].
ridge    one density per group, stacked: --value --group [--order] [--median] [--bandwidth] [--weight] (a table
         that is a histogram: a row per bin).
upset    how members are shared between sets: a 0/1 column per set (--sets A,B,..; default every column but
         --member), or a long table (--member --set). Bars of the shared counts, the dot matrix, set sizes.
scatter  points, with text labels that avoid each other and the points: --x --y [--label] [--group] [--size]
         [--max-labels 30 | --genes A,B] [--diagonal] [--log-x] [--log-y].
points   a row per label with a dot at each value (a replicate: a region, a Sample) and a bar at their median,
         sorted by it: --label --value [--show-n] [--vline 0].

A Sankey diagram is drawn by sankey.py from a crosstab table, not here.

Which rows, in which order, on which axes: --where COL=V,V draws only the rows whose column holds one of the values
(repeatable: all must hold); --sort down | up orders the labels by their median; --xlim LO HI and --ylim LO HI set the
ends of an axis (the caption says how many points lie outside).

Options of every kind: --x-label, --y-label (the words of the page, never column codes; without them the column
name is used), --plot-title (none by default: the title is the claim, or nothing), --colors "name=#hex,..."
(colours by meaning), --order A,B,.. (the order of labels or groups), --font-size (8 pt, for reading on the
page; 6-7 for a paper), --width-mm, --height-mm (a size for the kind by default), --dpi (300), --name (first
part of the file names: the table's name), --out-dir (results/plots).

Results in --out-dir: <name>.<kind>.png, <name>.<kind>.pdf and <name>.<kind>.caption.md, a first caption to
rewrite in the words of the page. No caption text is drawn in the figure.
Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).

Colours: CATEGORICAL is the one set for groups (Okabe-Ito and Tol colours: colour-blind safe, each with a contrast
of at least 3 to the white plate the page puts every figure on, in its light and dark theme); UP / DOWN for a side (red: higher, blue:
lower, the ends of figstyle's diverging map); NEUTRAL for what is not called; BASE for a plot of one colour.
Matrices use figstyle.DIV_CMAP (diverging) and SEQ_CMAP (sequential).
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import logging
import math
import sys
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "matplotlib")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np

    from cartoagent_lite import figstyle as fs

log = logging.getLogger("cartoagent")

# ---------------------------------------------------------------- colours and sizes, defined once

# Okabe-Ito (orange and sky blue darkened so that each has a contrast of at least 3 to white) and two of Tol's
CATEGORICAL = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#C17D00", "#3A9AD9", "#882255", "#332288")
UP = "#B2182B"          # higher / positive side (the red end of figstyle.DIV_CMAP)
DOWN = "#2166AC"        # lower / negative side (the blue end)
NEUTRAL = "#BDBDBD"     # not called, background points
BASE = "#3F6E9A"        # the colour of a plot with one colour
OTHER = "#A6A6A6"       # 'other', 'rest' (figstyle.OTHER_COLOR)
SEQ_CMAP = "Blues"      # sequential matrices; diverging ones use figstyle.DIV_CMAP
FONT_SIZE = 8.0         # for reading on the page; a paper takes 6-7 pt and a size in mm
WIDTH_MM = 120.0
KINDS = ("bars", "lines", "forest", "heatmap", "volcano", "box", "violin", "ridge", "upset", "scatter",
         "points")
# the option whose column --order names the values of
ORDER_COLUMN = {"bars": "label", "forest": "label", "points": "label", "heatmap": "row", "upset": "set_col",
                "lines": "group", "volcano": "group", "scatter": "group", "box": "group", "violin": "group",
                "ridge": "group"}
OTHER_NAMES = ("other", "others", "rest", "other labels", "all other")


class PlotsError(Exception):
    """A stop of the script, one sentence."""


def colors_for(names, given=None):
    """{name: colour} for group names in order: `given` ({name: colour}) first, 'other'/'rest' grey, the rest
    from CATEGORICAL in turn (after eight the set starts again)."""
    given = dict(given or {})
    out, i = {}, 0
    for n in names:
        if n in out:
            continue
        if n in given:
            out[n] = given[n]
        elif str(n).strip().lower() in OTHER_NAMES:
            out[n] = OTHER
        else:
            out[n] = CATEGORICAL[i % len(CATEGORICAL)]
            i += 1
    return out


# ---------------------------------------------------------------- shared helpers

def _plt():
    import matplotlib
    if matplotlib.get_backend().lower() not in ("agg", "pdf", "svg", "cairo") and "inline" not in \
            matplotlib.get_backend().lower():
        try:
            matplotlib.use("Agg")
        except Exception:  # noqa: BLE001 - a backend already in use stays
            pass
    import matplotlib.pyplot as plt
    return plt


def _figure(width_mm, height_mm, font_size, layout="constrained"):
    fs.style(font_size)
    plt = _plt()
    return plt.figure(figsize=fs.mm(width_mm, height_mm), layout=layout)


def _given(text, default):
    """The label an option gave, or the default when the option was not used; an empty text means no label."""
    return default if text is None else text


def _finish(ax, xlabel=None, ylabel=None, title=None):
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:                    # above everything, a legend above the axes included
        ax.figure.suptitle(title, x=0.01, ha="left", fontweight="bold")


def _arr(v):
    return np.asarray(v, dtype=float)


def _groups_in_order(groups, order=None):
    seen = []
    for g in groups:
        if g not in seen:
            seen.append(g)
    if order:
        missing = [o for o in order if o not in seen]
        if missing:
            raise PlotsError(f"--order names {missing[0]!r}, which is not in the table ({', '.join(map(str, seen[:8]))}"
                             f"{', ...' if len(seen) > 8 else ''}).")
        return list(order) + [g for g in seen if g not in order]
    return seen


def _median(values, weight=None):
    """(number of finite values, their median); with weights, the smallest value at which the summed weight
    reaches half. (0, nan) without a value."""
    v = _arr(values)
    if weight is None:
        v = v[np.isfinite(v)]
        return (len(v), float(np.median(v))) if len(v) else (0, float("nan"))
    w = _arr(weight)
    ok = np.isfinite(v) & np.isfinite(w) & (w > 0)
    if not ok.any():
        return 0, float("nan")
    o = np.argsort(v[ok], kind="mergesort")
    v, cum = v[ok][o], np.cumsum(w[ok][o])
    return len(v), float(v[np.searchsorted(cum, cum[-1] / 2 * (1 - 1e-12))])


def medians(values, label, weight=None):
    """{label: (number of values, median)} of the finite values of each label, in table order; a label without a
    value is left out."""
    v, lab = _arr(values), np.array([str(s) for s in label], dtype=object)
    w = None if weight is None else _arr(weight)
    out = {}
    for nm in _groups_in_order(lab.tolist()):
        m = lab == nm
        n, med = _median(v[m], None if w is None else w[m])
        if n:
            out[nm] = (n, med)
    return out


def label_order(labels, values, order=None, sort=None, weight=None):
    """The distinct labels in drawing order: `order` first and the rest as in the table; or by the median of
    their values, `sort` 'down' (largest first) or 'up', ties in table order and labels without a value last;
    else as in the table."""
    labels = [str(s) for s in labels]
    if sort in (None, "none"):
        return _groups_in_order(labels, order)
    if order:
        raise PlotsError("Give --order or --sort, not both.")
    med = medians(values, labels, weight)
    seen = _groups_in_order(labels)
    sign = -1 if sort == "down" else 1
    return sorted((s for s in seen if s in med), key=lambda s: sign * med[s][1]) + [s for s in seen if s not in med]


def _ncol(names, cap, width_mm, exact):
    """Columns of a legend above the axes: `cap`; for a figure saved at its own size (exact) as many as fit."""
    if not exact:
        return cap
    w = max((len(str(s)) for s in names), default=1) * _rc("legend.fontsize") * 0.19 + 5      # mm of one entry
    return min(cap, max(1, int((width_mm - 12) // w)))


def _ref_lines(ax, vline=(), hline=()):
    for v in vline or ():
        ax.axvline(v, color=fs.MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
    for v in hline or ():
        ax.axhline(v, color=fs.MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)


def _within(v, lim):
    """Which values lie between the ends of an axis (all, when the ends are not set)."""
    v = _arr(v)
    return np.ones(len(v), dtype=bool) if lim is None else (v >= min(lim)) & (v <= max(lim))


def _outside_text(n, noun="point"):
    """The caption sentence for what --xlim / --ylim leave out ('' for none)."""
    if not n:
        return ""
    return f" {n} {noun}s lie outside the axes and are not drawn." if n > 1 else \
        f" 1 {noun} lies outside the axes and is not drawn."


def _freeze(fig):
    """Lay the figure out once and keep it so (labels placed in pixels stay where they were put)."""
    fs.renderer(fig)
    try:
        fig.set_layout_engine("none")
    except Exception:  # noqa: BLE001 - older matplotlib
        pass


def _spread_1d(ys, gap, lo, hi):
    """Positions near ys (sorted order kept) at least `gap` apart, inside [lo, hi] when they fit."""
    ys = np.asarray(ys, dtype=float)
    order = np.argsort(ys)
    p = ys[order].copy()
    for _ in range(200):
        moved = False
        for i in range(1, len(p)):
            d = p[i] - p[i - 1]
            if d < gap:
                s = (gap - d) / 2
                p[i - 1] -= s
                p[i] += s
                moved = True
        if len(p):
            if p[0] < lo:
                p += lo - p[0]
            if p[-1] > hi and (p[-1] - p[0]) <= hi - lo:
                p -= p[-1] - hi
        if not moved:
            break
    out = np.empty_like(p)
    out[order] = p
    return out


# ---------------------------------------------------------------- label repel (ggrepel-like, numpy only)

def repel_labels(ax, x, y, texts, points=None, point_size=9.0, fontsize=None, color=None, pad_pt=1.5,
                 rings=14, leader=True, anchor_size=None):
    """Place text labels near the data points (x, y) so that they overlap neither each other nor any point.

    points: (px, py) of every point drawn (default: the labelled ones); point_size: their scatter `s` (points^2),
    one number, or one per point with anchor_size: those of the labelled points.
    The figure is laid out once and kept so. Labels are placed one at a time, in the order given (give the most
    important first): each takes the nearest free place on rings around its point (right, left, above, below
    and between, then further out), inside the axes, clear of the points and of the labels placed before it.
    A label with no free place takes the place where it covers least. A label away from its point gets a thin
    leader line. Returns the Text objects."""
    fig = ax.figure
    texts = [str(t) for t in texts]
    if not texts:
        return []
    _freeze(fig)
    ax.set_autoscale_on(False)
    r = fig.canvas.get_renderer()
    dpi = fig.dpi
    tr = ax.transData
    anchors = tr.transform(np.c_[_arr(x), _arr(y)])
    pts = anchors.copy() if points is None else tr.transform(np.c_[_arr(points[0]), _arr(points[1])])
    drawn = np.isfinite(pts).all(axis=1)
    pts = pts[drawn]
    # radius in pixels of every point drawn, and of the labelled ones
    rads = np.broadcast_to(np.sqrt(_arr(point_size)) / 2 * dpi / 72 + 0.5, drawn.shape)[drawn]
    own = np.broadcast_to(np.sqrt(_arr(point_size if anchor_size is None else anchor_size)) / 2 * dpi / 72 + 0.5,
                          (len(texts),))
    pad = pad_pt * dpi / 72
    kw = {"fontsize": fontsize} if fontsize else {}
    objs = [ax.text(0, 0, t, ha="center", va="center", color=color or fs.INK, zorder=5, **kw) for t in texts]
    wh = np.array([[o.get_window_extent(r).width, o.get_window_extent(r).height] for o in objs])
    hw, hh = wh[:, 0] / 2 + pad, wh[:, 1] / 2 + pad
    box = ax.get_window_extent(r)
    # directions: right, left, up, down, then the diagonals and between (unit vectors on an ellipse)
    angles = [0, 180, 90, 270, 45, 135, 315, 225, 22.5, 157.5, 337.5, 202.5, 67.5, 112.5, 292.5, 247.5]
    dirs = np.array([[math.cos(math.radians(a)), math.sin(math.radians(a))] for a in angles])
    placed = np.zeros((0, 4))                       # x0, y0, x1, y1 of the labels placed
    lead = np.zeros((0, 2))                         # points along the leaders of the labels placed
    TT = np.linspace(0.15, 0.85, 8)
    pos = np.zeros((len(texts), 2))
    step = float(np.median(wh[:, 1])) * 0.9
    for i in range(len(texts)):
        best, best_cost = None, None
        rad = float(own[i])
        for ring in range(rings):
            # centres: the box just touches the point on ring 0, then `step` further per ring
            cx = anchors[i, 0] + dirs[:, 0] * (hw[i] + rad + ring * step)
            cy = anchors[i, 1] + dirs[:, 1] * (hh[i] + rad + ring * step)
            free = False
            for c in range(len(dirs)):
                X, Y = cx[c], cy[c]
                if X - hw[i] < box.x0 or X + hw[i] > box.x1 or Y - hh[i] < box.y0 or Y + hh[i] > box.y1:
                    continue
                n_pts = int(((np.abs(pts[:, 0] - X) < hw[i] + rads) & (np.abs(pts[:, 1] - Y) < hh[i] + rads)).sum())
                n_lab = int(((placed[:, 0] < X + hw[i]) & (placed[:, 2] > X - hw[i]) & (placed[:, 1] < Y + hh[i])
                             & (placed[:, 3] > Y - hh[i])).sum()) if len(placed) else 0
                # a leader that would cross a label, or a label over a leader drawn before, costs too
                seg = anchors[i] + (np.array([X, Y]) - anchors[i]) * TT[:, None]
                n_x = 0
                if len(placed) and ring:
                    n_x = int(((seg[:, None, 0] > placed[None, :, 0]) & (seg[:, None, 0] < placed[None, :, 2])
                               & (seg[:, None, 1] > placed[None, :, 1]) & (seg[:, None, 1] < placed[None, :, 3])
                               ).any(axis=0).sum())
                if len(lead):
                    n_x += int(((np.abs(lead[:, 0] - X) < hw[i]) & (np.abs(lead[:, 1] - Y) < hh[i])).any())
                cost = n_lab * 1000 + n_pts * 10 + n_x * 30 + ring
                if best_cost is None or cost < best_cost:
                    best, best_cost = (X, Y), cost
                if n_pts == 0 and n_lab == 0 and n_x == 0:
                    free = True
                    break
            if free:
                break                                   # the nearest free place
        if best is None:                                # nowhere inside the axes: on the point, kept inside
            best = (float(np.clip(anchors[i, 0], box.x0 + hw[i], box.x1 - hw[i])),
                    float(np.clip(anchors[i, 1], box.y0 + hh[i], box.y1 - hh[i])))
        pos[i] = best
        if math.hypot(best[0] - anchors[i, 0], best[1] - anchors[i, 1]) > max(hw[i], hh[i]) + rad + step * 0.5:
            lead = np.vstack([lead, anchors[i] + (np.array(best) - anchors[i]) * TT[:, None]])
        placed = np.vstack([placed, [best[0] - hw[i], best[1] - hh[i], best[0] + hw[i], best[1] + hh[i]]])
    inv = tr.inverted()
    for i, o in enumerate(objs):
        o.set_position(inv.transform(pos[i]))
        rad = float(own[i])
        if leader:
            gx = max(abs(pos[i, 0] - anchors[i, 0]) - hw[i], 0)
            gy = max(abs(pos[i, 1] - anchors[i, 1]) - hh[i], 0)
            if math.hypot(gx, gy) > rad + pad:
                ex = np.clip(anchors[i, 0], pos[i, 0] - hw[i] + pad, pos[i, 0] + hw[i] - pad)
                ey = np.clip(anchors[i, 1], pos[i, 1] - hh[i] + pad, pos[i, 1] + hh[i] - pad)
                v = np.array([ex, ey]) - anchors[i]
                start = anchors[i] + v / (np.hypot(*v) or 1) * rad      # from the point's edge
                a, b = inv.transform(start), inv.transform([ex, ey])
                ax.plot([a[0], b[0]], [a[1], b[1]], color=fs.MUTED, lw=0.4, zorder=4)
    return objs


def overlaps(objs, renderer=None, points=None, ax=None, point_size=None):
    """How many pairs of the Text objects overlap, and (with points, ax and point_size) how many labels cover a
    point. For checks."""
    if not objs:
        return 0, 0
    fig = objs[0].figure
    rnd = renderer or fig.canvas.get_renderer()
    bb = [o.get_window_extent(rnd) for o in objs]
    pairs = sum(1 for i in range(len(bb)) for j in range(i + 1, len(bb)) if bb[i].overlaps(bb[j]))
    covered = 0
    if points is not None and ax is not None:
        rad = math.sqrt(point_size or 9.0) / 2 * fig.dpi / 72
        P = ax.transData.transform(np.c_[_arr(points[0]), _arr(points[1])])
        for b in bb:
            if (((P[:, 0] > b.x0 - rad) & (P[:, 0] < b.x1 + rad) & (P[:, 1] > b.y0 - rad)
                 & (P[:, 1] < b.y1 + rad)).any()):
                covered += 1
    return pairs, covered


# ---------------------------------------------------------------- the kinds

def bars(labels, values, low=None, high=None, group=None, order=None, colors=None, horizontal=None,
         xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE, width_mm=None, height_mm=None,
         label_colors=None, exact=False):
    """A bar per label (value), with an interval from low to high when given. group: a group per bar; the bars of
    one label are then side by side, one colour per group, with a legend above. horizontal None: horizontal when
    the labels are long or many. Axis labels: xlabel names the labels' axis, ylabel the values' axis.
    label_colors: {label: colour} of the bars when there is no group. exact: the figure is saved at its own size,
    so the legend takes only as many columns as fit."""
    labels = [str(v) for v in labels]
    v = _arr(values)
    lo = None if low is None else _arr(low)
    hi = None if high is None else _arr(high)
    groups = [str(g) for g in group] if group is not None else None
    cats = _groups_in_order(labels, order)
    gnames = _groups_in_order(groups) if groups else [None]
    if horizontal is None:
        horizontal = max(len(c) for c in cats) > 10 or len(cats) * len(gnames) > 14
    n = len(cats)
    if width_mm is None:
        width_mm = WIDTH_MM if horizontal else min(WIDTH_MM * 1.4, max(70.0, 12.0 * n * len(gnames) ** 0.6 + 30))
    if height_mm is None:
        height_mm = max(45.0, 6.0 * n * len(gnames) ** 0.6 + 22) if horizontal else 75.0
    fig = _figure(width_mm, height_mm, font_size)
    ax = fig.add_subplot()
    cmap = colors_for(gnames, colors) if groups else {}
    k = len(gnames)
    if groups and len(set(labels)) == len(labels):
        k = 1                                # each label has one bar: the group only sets its colour
    bw = 0.8 / k
    for gi, g in enumerate(gnames):
        sel = [i for i in range(len(labels)) if groups is None or groups[i] == g]
        pos = np.array([cats.index(labels[i]) for i in sel], dtype=float) + ((gi - (k - 1) / 2) * bw if k > 1 else 0.0)
        val = v[sel]
        col = cmap.get(g, (colors or {}).get("bars", BASE)) if groups else (colors or {}).get("bars", BASE)
        edge = {}
        if label_colors and not groups:
            col = [label_colors.get(labels[i], col) for i in sel]
            edge = {"edgecolor": [fs.swatch_edge(c) for c in col], "linewidth": 0.3}
        err = None
        if lo is not None and hi is not None:
            err = np.vstack([np.clip(val - lo[sel], 0, None), np.clip(hi[sel] - val, 0, None)])
        ekw = dict(ecolor=fs.INK, elinewidth=0.6, capsize=1.6, capthick=0.6)
        if horizontal:
            ax.barh(pos, val, height=bw * (0.92 if k > 1 else 0.7), color=col, xerr=err, error_kw=ekw, label=g, zorder=2,
                    **edge)
        else:
            ax.bar(pos, val, width=bw * (0.92 if k > 1 else 0.7), color=col, yerr=err, error_kw=ekw, label=g, zorder=2,
                   **edge)
    if horizontal:
        ax.set_yticks(range(n), cats)
        ax.set_ylim(n - 0.5, -0.5)
        ax.axvline(0, color=fs.INK, lw=0.5)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        _finish(ax, ylabel, xlabel, title)   # values run along x
    else:
        rot = 0 if max(len(c) for c in cats) * n < 60 else 45
        ax.set_xticks(range(n), cats, rotation=rot, ha="right" if rot else "center",
                      rotation_mode="anchor" if rot else "default")
        ax.set_xlim(-0.6, n - 0.4)
        ax.axhline(0, color=fs.INK, lw=0.5)
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="x", length=0)
        _finish(ax, xlabel, ylabel, title)
    if groups:
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=_ncol(gnames, min(len(gnames), 4), width_mm, exact),
                  frameon=False)
    return fig


def _positions(x):
    """(positions, names) of the x values of lines: numbers as they are (names None); texts at 0, 1, 2, .. in the
    order they come, an empty one nowhere."""
    try:
        return _arr(x), None
    except (TypeError, ValueError):
        pass
    x = ["" if v is None else str(v) for v in x]
    names = _groups_in_order([v for v in x if v.strip()])
    at = {nm: float(i) for i, nm in enumerate(names)}
    return np.array([at.get(v, float("nan")) for v in x]), names


def _faint(color):
    """True for a colour too light for text on white (a contrast below 2)."""
    from matplotlib.colors import to_rgb
    r, g, b = (u / 12.92 if u <= 0.03928 else ((u + 0.055) / 1.055) ** 2.4 for u in to_rgb(color))
    return 1.05 / (0.2126 * r + 0.7152 * g + 0.0722 * b + 0.05) < 2.0


def lines(x, y, group=None, low=None, high=None, order=None, colors=None, xlabel=None, ylabel=None, title=None,
          markers=None, font_size=FONT_SIZE, width_mm=None, height_mm=None, xlim=None, ylim=None, readable=False,
          exact=False):
    """A line per group through (x, y), in the order of x; a band from low to high when given. With up to eight
    groups each line is named at its right end (names spread so that they do not touch), else a legend.
    markers: True draws a dot on every point (default: when a line has 12 points or fewer). x may hold texts: they
    stand side by side in the order they come. readable: a name whose colour is too light to read is written in
    ink. exact: as for bars."""
    x, xnames = _positions(x)
    y = _arr(y)
    lo = None if low is None else _arr(low)
    hi = None if high is None else _arr(high)
    groups = [str(g) for g in group] if group is not None else [""] * len(x)
    gnames = _groups_in_order(groups, order)
    cmap = colors_for(gnames, colors) if group is not None else {"": (colors or {}).get("line", BASE)}
    direct = group is not None and len(gnames) <= 8
    fig = _figure(width_mm or WIDTH_MM, height_mm or 75.0, font_size)
    ax = fig.add_subplot()
    ends = []
    for g in gnames:
        m = np.array([gg == g for gg in groups])
        o = np.argsort(x[m], kind="mergesort")
        xs, ys = x[m][o], y[m][o]
        c = cmap[g]
        if lo is not None and hi is not None:
            ax.fill_between(xs, lo[m][o], hi[m][o], color=c, alpha=0.18, lw=0, zorder=1)
        mk = markers if markers is not None else len(xs) <= 12
        ax.plot(xs, ys, color=c, lw=1.2, marker="o" if mk else None, ms=2.5, label=g or None, zorder=3)
        ok = np.isfinite(ys) & _within(xs, xlim) if xlim is not None else np.isfinite(ys)
        if ok.any():
            ends.append((g, xs[ok][-1], ys[ok][-1], c))
    _finish(ax, xlabel, ylabel, title)
    ax.margins(x=0.02)
    if xnames is not None:
        # upright when every name fits its place, else turned
        room = (width_mm or WIDTH_MM) * 0.7 / max(len(xnames), 1)
        rot = 0 if max((len(s) for s in xnames), default=0) * font_size * 0.19 < room else 45
        ax.set_xticks(range(len(xnames)), xnames, rotation=rot, ha="right" if rot else "center",
                      rotation_mode="anchor" if rot else "default")
        ax.margins(x=0.06)
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    if direct and ends:
        _freeze(fig)
        r = fig.canvas.get_renderer()
        # room for the names on the right: shrink the axes by the longest name
        probe = ax.text(0, 0, max(gnames, key=len), fontsize=_rc("legend.fontsize"))
        wpx = probe.get_window_extent(r).width
        hpx = probe.get_window_extent(r).height
        probe.remove()
        bb = ax.get_position()
        W = fig.get_size_inches()[0] * fig.dpi
        ax.set_position([bb.x0, bb.y0, max(bb.width - (wpx + 8) / W, bb.width * 0.5), bb.height])
        tr = ax.transData
        py = np.array([tr.transform((e[1], e[2]))[1] for e in ends])
        box = ax.get_window_extent(r)
        sp = _spread_1d(py, hpx * 1.15, box.y0 + hpx / 2, box.y1 - hpx / 2)
        inv = ax.transAxes.inverted()
        for (g, xe, ye, c), yy in zip(ends, sp):
            ax.annotate(g, xy=(1.0, inv.transform((0, yy))[1]), xycoords="axes fraction", xytext=(4, 0),
                        textcoords="offset points", va="center", ha="left",
                        color=fs.INK if readable and _faint(c) else c,
                        fontsize=_rc("legend.fontsize"), annotation_clip=False)
    elif group is not None:
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0),
                  ncol=_ncol(gnames, min(len(gnames), 4), width_mm or WIDTH_MM, exact), frameon=False)
    return fig


def _rc(key):
    import matplotlib
    return matplotlib.rcParams[key]


def forest(labels, estimate, low, high, ref=0.0, group=None, colors=None, log_x=False, xlabel=None, title=None,
           values_text=True, font_size=FONT_SIZE, width_mm=None, height_mm=None, label_colors=None, xlim=None,
           exact=False):
    """A row per label, top to bottom in the given order: the estimate as a dot, the interval as a line, and a
    dashed reference line at `ref` (None: none). values_text writes 'estimate (low to high)' at the right. A row whose
    low or high is missing (NaN) gets the dot and the estimate only; a row without an estimate gets no text.
    label_colors: {label: colour} of the dots when there is no group; the intervals are then ink. exact: as for
    bars."""
    labels = [str(v) for v in labels]
    e, lo, hi = _arr(estimate), _arr(low), _arr(high)
    none = np.isnan(lo) | np.isnan(hi)
    lo, hi = np.where(none, np.nan, lo), np.where(none, np.nan, hi)
    n = len(labels)
    groups = [str(g) for g in group] if group is not None else None
    cmap = colors_for(_groups_in_order(groups), colors) if groups else {}
    fig = _figure(width_mm or WIDTH_MM, height_mm or max(35.0, 5.2 * n + 18), font_size)
    ax = fig.add_subplot()
    yy = np.arange(n)
    if ref is not None:
        ax.axvline(ref, color=fs.MUTED, lw=0.6, ls=(0, (3, 2)), zorder=1)
    for i in range(n):
        c = cmap[groups[i]] if groups else (colors or {}).get("points", BASE)
        if label_colors and not groups:
            ax.plot([lo[i], hi[i]], [yy[i], yy[i]], color=fs.INK, lw=0.75, solid_capstyle="butt", zorder=2)
            ax.plot([e[i]], [yy[i]], "o", mfc=label_colors.get(labels[i], c), mec=fs.INK, mew=0.3, ms=3.6, zorder=3)
            continue
        ax.plot([lo[i], hi[i]], [yy[i], yy[i]], color=c, lw=1.0, solid_capstyle="butt", zorder=2)
        ax.plot([e[i]], [yy[i]], "o", color=c, ms=3.6, zorder=3,
                label=groups[i] if groups and groups[i] not in groups[:i] else None)
    ax.set_yticks(yy, labels)
    ax.set_ylim(n - 0.5, -0.5)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if log_x:
        ax.set_xscale("log")
    if xlim is not None:
        ax.set_xlim(*xlim)
    if values_text:
        top = float(np.nanmax(np.abs(np.r_[e, lo, hi]))) if np.isfinite(np.r_[e, lo, hi]).any() else 1.0
        dec = 0 if top >= 100 else 1 if top >= 10 else 2
        for i in range(n):
            if np.isnan(e[i]):
                continue
            text = f"{e[i]:.{dec}f}" + ("" if none[i] else f" ({lo[i]:.{dec}f} to {hi[i]:.{dec}f})")
            ax.annotate(text, xy=(1.0, yy[i]),
                        xycoords=("axes fraction", "data"), xytext=(6, 0), textcoords="offset points",
                        va="center", ha="left", color=fs.MUTED, fontsize=_rc("legend.fontsize"),
                        annotation_clip=False)
    _finish(ax, xlabel, None, title)
    if groups:
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0),
                  ncol=_ncol(cmap, min(len(cmap), 4), width_mm or WIDTH_MM, exact), frameon=False)
    return fig


def heatmap(matrix, row_labels, col_labels, center=None, vmin=None, vmax=None, cmap_name=None, annotate=False,
            fmt="{:.2g}", value_label=None, xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE,
            width_mm=None, height_mm=None, label_colors=None):
    """A matrix of coloured cells (rows top to bottom). center: a value at which a diverging map (figstyle's
    DIV_CMAP) is white, symmetric around it; else a sequential map (SEQ_CMAP) from the smallest to the largest
    value. NaN cells are light grey. annotate writes each value in its cell (fmt). value_label names the colour
    bar. label_colors: {row label: colour} of a square chip beside each row name."""
    import matplotlib
    if cmap_name is not None and cmap_name not in matplotlib.colormaps:
        raise PlotsError(f"--cmap: matplotlib has no colour map {cmap_name!r}.")
    M = np.asarray(matrix, dtype=float)
    nr, nc = M.shape
    fin = M[np.isfinite(M)]
    if center is not None:
        span = vmax if vmax is not None else (float(np.max(np.abs(fin - center))) if fin.size else 1.0) or 1.0
        lo_, hi_ = center - span, center + span
        cm = fs.cmap(cmap_name or fs.DIV_CMAP)
    else:
        lo_ = vmin if vmin is not None else (min(0.0, float(fin.min())) if fin.size else 0.0)   # shares from 0
        hi_ = vmax if vmax is not None else (float(fin.max()) if fin.size else 1.0)
        cm = fs.cmap(cmap_name or SEQ_CMAP)
    cell = 6.0 if not annotate else 8.0
    longest_r = max((len(str(s)) for s in row_labels), default=1)
    longest_c = max((len(str(s)) for s in col_labels), default=1)
    rot = 0 if longest_c * nc * 1.9 < nc * cell and longest_c <= 3 else 45
    w = width_mm or min(180.0, max(60.0, nc * cell + longest_r * 1.6 + 26))
    h = height_mm or min(220.0, max(40.0, nr * cell + (longest_c * 1.3 if rot else 6) + 14))
    fig = _figure(w, h, font_size)
    ax = fig.add_subplot()
    im = ax.imshow(np.ma.masked_invalid(M), cmap=cm, vmin=lo_, vmax=hi_, aspect="auto", interpolation="none")
    ax.set_xticks(range(nc), [str(s) for s in col_labels], rotation=rot, ha="right" if rot else "center",
                  rotation_mode="anchor" if rot else "default")
    ax.set_yticks(range(nr), [str(s) for s in row_labels])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    if label_colors:
        from matplotlib.lines import Line2D
        from matplotlib.transforms import ScaledTranslation
        chip = 0.75 * font_size
        at = ax.get_yaxis_transform() + ScaledTranslation(-(chip / 2 + 1.5) / 72, 0, fig.dpi_scale_trans)
        for i, s in enumerate(row_labels):
            if str(s) in label_colors:
                c = label_colors[str(s)]
                ax.add_artist(Line2D([0], [i], ls="", marker="s", ms=chip, mfc=c, mec=fs.swatch_edge(c), mew=0.3,
                                     transform=at, clip_on=False))
        ax.tick_params(axis="y", pad=_rc("ytick.major.pad") + chip + 2)
    if annotate:
        for i in range(nr):
            for j in range(nc):
                if np.isfinite(M[i, j]):
                    f = (M[i, j] - lo_) / ((hi_ - lo_) or 1)
                    dark = f > 0.65 if center is None else abs(f - 0.5) > 0.32
                    ax.text(j, i, fmt.format(M[i, j]), ha="center", va="center",
                            fontsize=_rc("legend.fontsize"), color="white" if dark else fs.INK)
    cb = fig.colorbar(im, ax=ax, shrink=min(1.0, max(0.3, 40.0 / max(h, 1))), aspect=12, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=2)
    if value_label:
        cb.set_label(value_label)
    _finish(ax, xlabel, ylabel, title)
    return fig


def volcano(effect, p, labels=None, p_max=0.05, min_effect=0.0, top=10, genes=(), p_is_log=False,
            up_label="higher", down_label="lower", xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE,
            width_mm=None, height_mm=None, group=None, group_order=None, colors=None, vline=(), hline=(), xlim=None,
            ylim=None, exact=False):
    """effect (x) against -log10 p (y), a point per row. A point is called when p <= p_max and |effect| >=
    min_effect: red (UP) on the positive side, blue (DOWN) on the negative; the rest grey. The `top` called points
    of each side with the smallest p are named, and every label in `genes`; labels avoid each other and the points.
    p_is_log: p is already -log10 p. p of 0 is drawn at the top as a triangle. Legend above with the counts.

    group: a class per point ('' for none) that sets its colour in place of p_max and min_effect, which are then
    not used; the points without a class are grey and lie below, the first class of group_order lies on top, and
    `top` picks among the points with a class. vline, hline: dashed lines at values of the axes. ylim: points above
    its upper end are drawn there as triangles. exact: as for bars."""
    x = _arr(effect)
    pv = _arr(p)
    yl = pv if p_is_log else -np.log10(np.clip(pv, 1e-300, None))
    if group is None:
        called = ((10 ** -yl) <= p_max) & (np.abs(x) >= min_effect) & np.isfinite(x) & np.isfinite(yl)
    else:
        cls = ["" if str(g).strip().lower() in NA else str(g) for g in group]
        names = _groups_in_order([c for c in cls if c], group_order)
        cmap = colors_for(names, colors)
        called = np.array([bool(c) for c in cls], dtype=bool) & np.isfinite(x) & np.isfinite(yl)
    fin = yl[np.isfinite(yl)]
    ytop = float(np.percentile(fin, 99.5)) * 1.1 if fin.size else 1.0
    ytop = max(ytop, float(fin.max()) if fin.size and fin.max() < ytop * 1.6 else ytop, 1.0)
    if ylim is not None:
        ytop = float(max(ylim))
    capped = yl > ytop
    yd = np.where(capped, ytop, yl)
    fig = _figure(width_mm or 100.0, height_mm or 80.0, font_size)
    ax = fig.add_subplot()
    if group is None:
        col = np.where(~called, NEUTRAL, np.where(x > 0, UP, DOWN))
        order = np.argsort(called, kind="mergesort")
    else:
        col = np.array([cmap.get(c, NEUTRAL) for c in cls], dtype=object)
        rank = {"": len(names), **{nm: i for i, nm in enumerate(names)}}
        order = np.argsort([-rank[c] for c in cls], kind="mergesort")
    s_ns, s_c = 5.0, 9.0
    inside = _within(x, xlim) & (True if ylim is None else yd >= min(ylim))
    for mk, pick in (("o", ~capped[order]), ("^", capped[order])):
        o = order[pick]
        if mk == "^" and ylim is not None:           # at the end of the axis: drawn whole
            o = o[inside[o]]
        ax.scatter(x[o], yd[o], s=np.where(called[o], s_c, s_ns), c=col[o], marker=mk, linewidths=0,
                   rasterized=len(o) > 3000, zorder=2, clip_on=not (mk == "^" and ylim is not None))
    ax.axvline(0, color=fs.MUTED, lw=0.4, ls=(0, (2, 2)), zorder=0)
    if p_max and group is None:
        ax.axhline(-math.log10(p_max), color=fs.MUTED, lw=0.4, ls=(0, (2, 2)), zorder=0)
    _ref_lines(ax, vline, hline)
    xm = float(np.nanmax(np.abs(x))) if np.isfinite(x).any() else 1.0
    ax.set_xlim(*(xlim if xlim is not None else (-xm * 1.12, xm * 1.12)))
    ax.set_ylim(*(ylim if ylim is not None else (0, ytop * 1.06)))
    _finish(ax, xlabel, ylabel, title)
    from matplotlib.lines import Line2D
    if group is None:
        n_up, n_down = int((called & (x > 0)).sum()), int((called & (x < 0)).sum())
        key = [(f"{up_label} ({n_up})", UP), (f"{down_label} ({n_down})", DOWN), ("not called", NEUTRAL)]
        ncol = 3
    else:
        n_of = {nm: int((called & np.array([c == nm for c in cls])).sum()) for nm in names}
        key = [(f"{nm} ({n_of[nm]})", cmap[nm]) for nm in names]
        none = int((~called & np.isfinite(x) & np.isfinite(yl)).sum())
        key += [(f"no class ({none})", NEUTRAL)] if none else []
        ncol = min(len(key), 4)
    hs = [Line2D([], [], marker="o", ls="", ms=3, color=c, label=t) for t, c in key]
    ax.legend(handles=hs, loc="lower left", bbox_to_anchor=(0, 1.0),
              ncol=_ncol([t for t, _ in key], ncol, width_mm or 100.0, exact), frameon=False)
    if labels is not None:
        labels = np.asarray([str(v) for v in labels])
        pick = set()
        named = np.array([bool(t) and t.lower() not in ("nan", "none") for t in labels]) & inside
        for side in (x > 0, x < 0):
            idx = np.flatnonzero(called & side & named)
            pick.update(idx[np.argsort(-yl[idx], kind="mergesort")][:top].tolist())
        want = set(map(str, genes))
        pick.update(i for i in range(len(labels)) if labels[i] in want and inside[i])
        pick = sorted(pick, key=lambda i: (-yl[i], i))          # the strongest are placed first
        if pick:
            near = np.isfinite(x) & np.isfinite(yd)
            repel_labels(ax, x[pick], yd[pick], labels[pick], points=(x[near], yd[near]), point_size=s_c,
                         fontsize=_rc("legend.fontsize"))
    return fig


def _by_group(values, group, order):
    v = _arr(values)
    g = [str(s) for s in group]
    names = _groups_in_order(g, order)
    data = [v[np.array([gg == n for gg in g])] for n in names]
    data = [d[np.isfinite(d)] for d in data]
    return names, data


def _jitter(n, width, seed=0):
    rng = np.random.default_rng(seed)
    return (rng.random(n) - 0.5) * width


def box(values, group, order=None, colors=None, points=None, xlabel=None, ylabel=None, title=None,
        font_size=FONT_SIZE, width_mm=None, height_mm=None, ylim=None):
    """A box per group (median, quartiles, whiskers to 1.5 times the quartile range) with the points over it
    (points None: when no group has more than 300). One colour unless `colors` names groups."""
    names, data = _by_group(values, group, order)
    n = len(names)
    fig = _figure(width_mm or min(WIDTH_MM * 1.4, max(55.0, 14.0 * n + 25)), height_mm or 70.0, font_size)
    ax = fig.add_subplot()
    show = points if points is not None else max((len(d) for d in data), default=0) <= 300
    cols = [(colors or {}).get(nm, BASE) for nm in names]
    bp = ax.boxplot(data, positions=range(n), widths=0.55, showfliers=not show, patch_artist=True,
                    medianprops=dict(color=fs.INK, lw=1.0), whiskerprops=dict(color=fs.INK, lw=0.6),
                    capprops=dict(color=fs.INK, lw=0.6), flierprops=dict(marker="o", ms=1.5, mec="none",
                                                                       mfc=fs.MUTED))
    for patch, c in zip(bp["boxes"], cols):
        patch.set_facecolor(c)
        patch.set_alpha(0.35)
        patch.set_edgecolor(fs.INK)
        patch.set_linewidth(0.6)
    if show:
        for i, (d, c) in enumerate(zip(data, cols)):
            ax.scatter(i + _jitter(len(d), 0.32, seed=i), d, s=5, color=c, linewidths=0, alpha=0.85, zorder=3)
    _cat_axis(ax, names)
    if ylim is not None:
        ax.set_ylim(*ylim)
    _finish(ax, xlabel, ylabel, title)
    return fig


def _cat_axis(ax, names):
    n = len(names)
    rot = 0 if max((len(s) for s in names), default=0) * n < 60 else 45
    ax.set_xticks(range(n), names, rotation=rot, ha="right" if rot else "center",
                  rotation_mode="anchor" if rot else "default")
    ax.set_xlim(-0.6, n - 0.4)
    ax.tick_params(axis="x", length=0)


def _kde(d, grid):
    d = d[np.isfinite(d)]
    if len(d) < 2 or np.std(d) == 0:
        return np.zeros_like(grid)
    bw = 1.06 * min(np.std(d, ddof=1), (np.percentile(d, 75) - np.percentile(d, 25)) / 1.34 or np.inf) \
        * len(d) ** (-1 / 5)
    bw = bw if np.isfinite(bw) and bw > 0 else np.std(d) * len(d) ** (-1 / 5)
    if len(d) > 4000:          # a fixed sample keeps it fast; the shape does not change
        d = np.sort(d)[np.linspace(0, len(d) - 1, 4000).astype(int)]
    z = (grid[:, None] - d[None, :]) / bw
    return np.exp(-0.5 * z * z).sum(axis=1) / (len(d) * bw * math.sqrt(2 * math.pi))


def violin(values, group, order=None, colors=None, xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE,
           width_mm=None, height_mm=None, ylim=None):
    """A violin per group (the density of its values, cut at the smallest and largest value), with the median
    as a white dot and the quartiles as a thick line."""
    names, data = _by_group(values, group, order)
    n = len(names)
    fig = _figure(width_mm or min(WIDTH_MM * 1.4, max(55.0, 14.0 * n + 25)), height_mm or 70.0, font_size)
    ax = fig.add_subplot()
    for i, d in enumerate(data):
        if len(d) == 0:
            continue
        c = (colors or {}).get(names[i], BASE)
        grid = np.linspace(d.min(), d.max(), 200) if d.max() > d.min() else np.array([d.min(), d.min()])
        k = _kde(d, grid)
        k = k / k.max() * 0.4 if k.max() > 0 else k
        ax.fill_betweenx(grid, i - k, i + k, color=c, alpha=0.55, lw=0.6, edgecolor=c)
        q1, med, q3 = np.percentile(d, [25, 50, 75])
        ax.plot([i, i], [q1, q3], color=fs.INK, lw=2.2, solid_capstyle="butt", zorder=3)
        ax.plot([i], [med], "o", ms=3, mfc="white", mec=fs.INK, mew=0.6, zorder=4)
    _cat_axis(ax, names)
    if ylim is not None:
        ax.set_ylim(*ylim)
    _finish(ax, xlabel, ylabel, title)
    return fig


def density(values, grid, bandwidth, weight=None):
    """The density of the values on `grid`, each value a Gaussian of width `bandwidth` that counts `weight`
    (default 1): sum_i w_i phi((x - x_i) / h) / (h sum_i w_i)."""
    d, grid = _arr(values), _arr(grid)
    w = np.ones(len(d)) if weight is None else _arr(weight)
    ok = np.isfinite(d) & np.isfinite(w) & (w > 0)
    d, w = d[ok], w[ok]
    out = np.zeros(len(grid))
    if not len(d):
        return out
    for i in range(0, len(d), 4096):
        z = (grid[:, None] - d[None, i:i + 4096]) / bandwidth
        out += np.exp(-0.5 * z * z) @ w[i:i + 4096]
    return out / (bandwidth * w.sum() * math.sqrt(2 * math.pi))


def ridge(values, group, order=None, colors=None, overlap=0.5, xlabel=None, title=None, font_size=FONT_SIZE,
          width_mm=None, height_mm=None, weight=None, bandwidth=None, median=False, xlim=None):
    """A density per group, stacked from top to bottom in the given order, each named at its left; overlap is
    how far one ridge may reach into the one above (0-1). bandwidth: the width of the smoothing in the units of
    the values (default: a rule from their spread). weight: how much each value counts, for a table that is a
    histogram (a row per bin); needs a bandwidth. median: a bar at each median, its value at the right."""
    if bandwidth is not None and not bandwidth > 0:
        raise PlotsError("--bandwidth must be above 0.")
    if weight is not None:
        if bandwidth is None:
            raise PlotsError("--weight needs --bandwidth (the smoothing, in the units of the values).")
        w = _arr(weight)
        if (w[np.isfinite(w)] < 0).any():
            raise PlotsError("The column of --weight holds a value below 0.")
    names, data = _by_group(values, group, order)
    n = len(names)
    fig = _figure(width_mm or WIDTH_MM, height_mm or max(40.0, 9.0 * n + 18), font_size)
    ax = fig.add_subplot()
    alld = np.concatenate([d for d in data if len(d)]) if any(len(d) for d in data) else np.array([0.0, 1.0])
    lo_, hi_ = float(alld.min()), float(alld.max())
    pad = (hi_ - lo_) * 0.12 or 1.0
    if bandwidth is not None:
        pad = 3 * bandwidth
    grid = np.linspace(lo_ - pad, hi_ + pad, 300) if xlim is None else np.linspace(min(xlim), max(xlim), 300)
    if bandwidth is None:
        ks = [_kde(d, grid) for d in data]
    else:
        v, g = _arr(values), np.array([str(s) for s in group], dtype=object)
        ks = [density(v[g == nm], grid, bandwidth, None if weight is None else w[g == nm]) for nm in names]
    meds = medians(values, group, weight) if median else {}
    top = max((abs(m) for _, m in meds.values()), default=1.0)
    dec = 0 if top >= 100 else 1 if top >= 10 else 2
    for i, (nm, k) in enumerate(zip(names, ks)):
        base = (n - 1 - i)
        h = k / (k.max() or 1.0) * (1 + overlap)          # each ridge to its own height
        c = (colors or {}).get(nm, BASE)
        ax.fill_between(grid, base, base + h, color=c, alpha=0.5, lw=0, zorder=2 * i + 1)
        ax.plot(grid, base + h, color=c, lw=0.8, zorder=2 * i + 2)
        ax.axhline(base, color=fs.MUTED, lw=0.3, zorder=0)
        if nm in meds:
            m = meds[nm][1]
            ax.plot([m, m], [base, base + float(np.interp(m, grid, h))], color=fs.INK, lw=1.0, solid_capstyle="butt",
                    zorder=2 * i + 2)
            ax.annotate(f"{m:.{dec}f}".replace("-", "\u2212"), xy=(1.0, base + 0.15), xycoords=("axes fraction", "data"),
                        xytext=(4, 0), textcoords="offset points", va="center", ha="left",
                        fontsize=_rc("legend.fontsize"), annotation_clip=False)
    ax.set_yticks(np.arange(n)[::-1] + 0.15, names)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.05, n + overlap)
    ax.set_xlim(grid[0], grid[-1])
    _finish(ax, xlabel, None, title)
    return fig


def upset(sets, order=None, max_bars=20, min_size=1, xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE,
          width_mm=None, height_mm=None):
    """How members are shared between sets. sets: {set name: members}. Each bar is the number of members in
    exactly the sets marked with dots below it (largest first, at most max_bars, each of at least min_size);
    the bars at the left are the sizes of the sets. ylabel names the bars' axis (default 'Members')."""
    names = _groups_in_order(list(sets), order)
    members = {}
    for i, nm in enumerate(names):
        for m in sets[nm]:
            members.setdefault(m, set()).add(i)
    combos = {}
    for m, s in members.items():
        key = tuple(sorted(s))
        combos[key] = combos.get(key, 0) + 1
    items = sorted(((k, v) for k, v in combos.items() if v >= min_size), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))
    items = items[:max_bars]
    nb, ns = len(items), len(names)
    longest = max((len(str(s)) for s in names), default=4)
    fig = _figure(width_mm or min(180.0, max(80.0, 6.0 * nb + longest * 1.6 + 40)),
                  height_mm or max(55.0, 4.6 * ns + 45), font_size)
    gs = fig.add_gridspec(2, 2, width_ratios=[0.8, max(2.0, nb / 3.5)], height_ratios=[1.6, max(0.5, ns * 0.22)],
                          wspace=0.02, hspace=0.02)
    axb = fig.add_subplot(gs[0, 1])
    axm = fig.add_subplot(gs[1, 1], sharex=axb)
    axs = fig.add_subplot(gs[1, 0], sharey=axm)
    xs = np.arange(nb)
    vals = [v for _, v in items]
    axb.bar(xs, vals, width=0.6, color=fs.INK, zorder=2)
    for xi, v in zip(xs, vals):
        axb.annotate(f"{v}", (xi, v), xytext=(0, 1.5), textcoords="offset points", ha="center", va="bottom",
                     fontsize=_rc("legend.fontsize"))
    axb.set_ylabel(ylabel or "Members")
    axb.tick_params(axis="x", bottom=False, labelbottom=False)
    axb.spines["bottom"].set_visible(False)
    axb.set_ylim(0, max(vals or [1]) * 1.15)
    for j in range(ns):
        if j % 2 == 0:
            axm.axhspan(j - 0.5, j + 0.5, color="#f3f3f3", zorder=0, lw=0)
    for xi, (k, _) in zip(xs, items):
        axm.scatter([xi] * ns, range(ns), s=18, color="#d9d9d9", zorder=1, linewidths=0)
        on = list(k)
        axm.scatter([xi] * len(on), on, s=18, color=fs.INK, zorder=3, linewidths=0)
        if len(on) > 1:
            axm.plot([xi, xi], [min(on), max(on)], color=fs.INK, lw=1.0, zorder=2)
    axm.set_ylim(ns - 0.5, -0.5)
    axm.set_xlim(-0.6, nb - 0.4)
    axm.tick_params(axis="both", length=0, labelleft=False, labelbottom=False)
    for s in axm.spines.values():
        s.set_visible(False)
    sizes = [len(set(sets[nm])) for nm in names]
    axs.barh(range(ns), sizes, height=0.55, color=BASE)
    axs.invert_xaxis()
    axs.yaxis.tick_right()
    axs.set_yticks(range(ns), [str(s) for s in names])
    axs.tick_params(axis="y", length=0, pad=4)
    axs.spines["left"].set_visible(False)
    axs.spines["right"].set_visible(False)
    axs.set_xlabel(xlabel or "Set size")
    axs.set_ylim(ns - 0.5, -0.5)
    fig.add_subplot(gs[0, 0]).set_axis_off()
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontweight="bold")
    # the set names sit between the size bars and the matrix: give them room
    fig.get_layout_engine().set(w_pad=0.02)
    axs.yaxis.set_tick_params(labelright=True, labelleft=False)
    return fig


def _nice_below(v):
    """The largest 1, 2 or 5 times a power of ten that is not above v (above 0)."""
    e = 10.0 ** math.floor(math.log10(v) + 1e-12)
    return max((m * e for m in (1, 2, 5) if m * e <= v * (1 + 1e-9)), default=e)


def dot_areas(size, scale="linear", largest=60.0, name="size"):
    """(area of every dot in square points, [(text, area)] of a key) for the values `size`: the area grows with the
    value (linear) or with -log10 of it (log10p, for p-values) up to `largest`; 1.5 for 0 and for no value."""
    v = _arr(size)
    fin = v[np.isfinite(v)]
    if scale == "log10p":
        if (fin <= 0).any() or (fin > 1).any():
            raise PlotsError(f"Column {name!r} (--size) must hold p-values above 0 and at most 1.")
    elif (fin < 0).any():
        raise PlotsError(f"Column {name!r} (--size) holds a value below 0.")
    if not largest > 1.5:
        raise PlotsError("--size-max must be above 1.5 square points, the smallest dot.")

    def z(u):
        return -np.log10(u) + 0.0 if scale == "log10p" else np.asarray(u, dtype=float)
    top = float(z(fin).max()) if len(fin) else 0.0

    def area(u):
        return 1.5 + (largest - 1.5) * z(u) / (top or 1.0)
    s = np.full(len(v), 1.5)
    s[np.isfinite(v)] = area(fin)
    if not top:
        return s, []
    if scale == "log10p":
        e = int(math.floor(top + 1e-9))
        exps = sorted({max(1, round(e * i / 4)) for i in (1, 2, 3, 4)}) if e > 4 else list(range(1, e + 1))
        key = [(10.0 ** -i, f"{10.0 ** -i:g}" if i < 4 else f"10$^{{\\mathregular{{\u2212{i}}}}}$") for i in exps]
        key = key or [(float(fin.min()), f"{fin.min():.2g}")]
    else:
        vals = sorted({_nice_below(top * f) for f in (1.0, 0.3, 0.1)}, reverse=True)
        key = [(u, f"{u:,.0f}" if u >= 1 else f"{u:g}") for u in vals]
    return s, [(t, float(area(u))) for u, t in key]


def scatter(x, y, labels=None, group=None, order=None, colors=None, max_labels=30, label_which=None,
            diagonal=False, log_x=False, log_y=False, point_size=12.0, xlabel=None, ylabel=None, title=None,
            font_size=FONT_SIZE, width_mm=None, height_mm=None, label_colors=None, size=None, size_scale="linear",
            size_max=60.0, size_label=None, size_name="size", vline=(), hline=(), xlim=None, ylim=None, genes=None,
            exact=False):
    """Points (x, y), coloured by group when given (legend above). labels: a text per point ('' or None: no
    label); label_which: the indices to name (default: the first max_labels with a text). Labels avoid each other
    and the points (repel_labels). diagonal draws the line y = x.

    label_colors: {label: colour} of the points when there is no group. size: a value per point that sets its
    area (dot_areas: size_scale, size_max; size_name names the column in an error), with a key at the right headed
    size_label; large dots lie below small ones. genes: name only the points with these labels, all of them.
    vline, hline: dashed lines at values of the axes. exact: as for bars."""
    from matplotlib.colors import to_rgba_array
    x, y = _arr(x), _arr(y)
    fig = _figure(width_mm or 100.0, height_mm or 85.0, font_size)
    ax = fig.add_subplot()
    texts = None if labels is None else \
        ["" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v) for v in labels]
    areas, key = (None, []) if size is None else dot_areas(size, size_scale, size_max, size_name)

    def dots(m, color, **kw):
        if areas is None:
            ax.scatter(x[m], y[m], s=point_size, color=color, linewidths=0, zorder=2, **kw)
            return
        o = np.flatnonzero(m)
        by = np.argsort(-areas[o], kind="mergesort")
        edge = to_rgba_array(color)
        edge = edge[by] if len(edge) == len(o) else np.repeat(edge[:1], len(o), axis=0)
        face = edge.copy()
        face[:, 3] = 0.5
        ax.scatter(x[o[by]], y[o[by]], s=areas[o[by]], facecolors=face, edgecolors=edge, linewidths=0.35, zorder=2)

    legend = None
    if group is not None:
        from matplotlib.lines import Line2D
        g = [str(s) for s in group]
        names = _groups_in_order(g, order)
        cmap = colors_for(names, colors)
        for nm in names:
            dots(np.array([gg == nm for gg in g]), cmap[nm], label=nm)
        hs = {} if areas is None else {"handles": [Line2D([], [], ls="", marker="o", ms=3.5, color=cmap[nm], label=nm)
                                                   for nm in names]}
        legend = ax.legend(**hs, loc="lower left", bbox_to_anchor=(0, 1.0),
                           ncol=_ncol(names, min(len(names), 4), width_mm or 100.0, exact), frameon=False)
    else:
        one = (colors or {}).get("points", BASE)
        dots(np.ones(len(x), dtype=bool), [label_colors.get(t, one) for t in texts]
             if label_colors and texts is not None else one)
    if key:
        hs = fs.size_handles([a for _, a in key], lambda a: a, face=(0.4, 0.4, 0.4, 0.5), edge=fs.MUTED, lw=0.35)
        for h, (t, _) in zip(hs, key):
            h.set_label(t)
        ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(1.02, 1.0), title=size_label, alignment="left",
                  frameon=False, labelspacing=0.5)
        if legend is not None:
            ax.add_artist(legend)
    if log_x:
        ax.set_xscale("log")
    if log_y:
        ax.set_yscale("log")
    ok = np.isfinite(x) & np.isfinite(y)
    if diagonal and ok.any():
        ends = [x[ok].min(), y[ok].min(), x[ok].max(), y[ok].max(), *(xlim or ()), *(ylim or ())]
        lo_, hi_ = min(ends), max(ends)
        ax.plot([lo_, hi_], [lo_, hi_], color=fs.MUTED, lw=0.5, ls=(0, (3, 2)), zorder=1)
    _ref_lines(ax, vline, hline)
    # room for labels at the edges
    ax.margins(0.08)
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    _finish(ax, xlabel, ylabel, title)
    if texts is not None:
        inside = ok & _within(x, xlim) & _within(y, ylim)
        if genes is not None:
            want = set(map(str, genes))
            idx = [i for i in range(len(texts)) if texts[i] in want and inside[i]]
        else:
            idx = list(label_which) if label_which is not None else \
                [i for i in range(len(texts)) if texts[i] and inside[i]]
            idx = idx[:max_labels]
        if idx:
            repel_labels(ax, x[idx], y[idx], [texts[i] for i in idx], points=(x[ok], y[ok]),
                         point_size=point_size if areas is None else areas[ok],
                         anchor_size=None if areas is None else areas[idx], fontsize=_rc("legend.fontsize"))
    return fig


def points(values, label, order=None, sort="down", colors=None, show_n=False, vline=(), xlim=None, point_size=10.0,
           xlabel=None, ylabel=None, title=None, font_size=FONT_SIZE, width_mm=None, height_mm=None):
    """A row per label with a dot at each of its values (a replicate: a region, a Sample) and a short bar at their
    median. The rows are sorted by the median ('down': largest first, 'up', or 'none': as in the table) unless
    `order` names them. colors: {label: colour}, 'points' for every other label. show_n writes the number of values
    behind each name. A label without a value is not drawn."""
    v, lab = _arr(values), np.array([str(s) for s in label], dtype=object)
    med = medians(v, lab)
    names = [nm for nm in label_order(lab, v, order, None if order else sort) if nm in med]
    if not names:
        raise PlotsError("No label has a value to draw.")
    n, colors = len(names), colors or {}
    fig = _figure(width_mm or WIDTH_MM, height_mm or max(35.0, 4.6 * n + 16), font_size)
    ax = fig.add_subplot()
    for i, nm in enumerate(names):
        ax.axhline(i, color="#eeeeee", lw=0.4, zorder=0)
        d = v[lab == nm]
        d = d[np.isfinite(d)]
        ax.scatter(d, np.full(len(d), i), s=point_size, color=colors.get(nm, colors.get("points", BASE)),
                   edgecolors=fs.INK, linewidths=0.3, alpha=0.9, zorder=3)
        ax.plot([med[nm][1]] * 2, [i - 0.36, i + 0.36], color=fs.INK, lw=1.4, solid_capstyle="butt", zorder=4)
    _ref_lines(ax, vline)
    ax.set_yticks(range(n), [f"{nm} ({med[nm][0]})" if show_n else nm for nm in names])
    ax.set_ylim(n - 0.5, -0.5)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if xlim is not None:
        ax.set_xlim(*xlim)
    _finish(ax, xlabel, ylabel, title)
    return fig


# ---------------------------------------------------------------- the table and the script

def read_table(path):
    """(columns, {column: [text]}) of a tab-separated table (comma-separated for a .csv name); a leading '#' of
    the header is dropped."""
    p = Path(path)
    if not p.is_file():
        raise PlotsError(f"There is no table {path}.")
    sep = "," if p.name.lower().endswith((".csv", ".csv.gz")) else "\t"
    opener = open
    if p.name.endswith(".gz"):
        import gzip
        opener = gzip.open
    with opener(p, "rt", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=sep))
    if not rows:
        raise PlotsError(f"The table {path} is empty.")
    head = [h.strip() for h in rows[0]]
    if head and head[0].startswith("#"):
        head[0] = head[0][1:]
    data = {h: [] for h in head}
    for r in rows[1:]:
        if not r or all(not c.strip() for c in r):
            continue
        for i, h in enumerate(head):
            data[h].append(r[i].strip() if i < len(r) else "")
    return head, data


NA = ("", "na", "nan", "none", "null", "-")


def _col(data, head, name, what):
    if name not in data:
        raise PlotsError(f"The table has no column {name!r} ({what}); its columns are {', '.join(head)}.")
    return data[name]


def _num(data, head, name, what):
    out = []
    for i, v in enumerate(_col(data, head, name, what)):
        if v.lower() in NA:
            out.append(float("nan"))
            continue
        try:
            out.append(float(v))
        except ValueError:
            raise PlotsError(f"Column {name!r} ({what}) holds {v!r} in row {i + 1}, which is not a number.") from None
    return np.array(out, dtype=float)


def _plain(name):
    return None if name is None else str(name).replace("_", " ")


def split_list(text, known=()):
    """The items of a comma list. The values of `known` may hold commas themselves, such as the label name
    'Podocyte (NPHS1, NPHS2)': the longest run of parts that is one of them is one item."""
    known = {str(v).strip() for v in known}
    most = max((v.count(",") for v in known), default=0) + 1
    parts, out, i = str(text).split(","), [], 0
    while i < len(parts):
        for j in range(min(len(parts), i + most), i, -1):
            item = ",".join(parts[i:j]).strip()
            if j == i + 1 or item in known:
                break
        if item:
            out.append(item)
        i = j
    return out


def number_in(text):
    """The number a text holds, or None."""
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def where_rows(head, data, where):
    """The columns of `data` with only the rows that match every item of `where`: 'COL=V' or 'COL=V,V', where a
    cell matches V when the texts are the same or both are the same number (39 and 39.0)."""
    for item in where or ():
        col, eq, text = str(item).partition("=")
        col, text = col.strip(), text.strip()
        if not eq or not col:
            raise PlotsError(f"--where takes COL=VALUE, not {item!r}.")
        cells = _col(data, head, col, "--where")
        want = split_list(text, set(cells)) or [""]
        keep = np.zeros(len(cells), dtype=bool)
        for w in want:
            num = number_in(w)
            hit = np.array([c == w or (num is not None and number_in(c) == num) for c in cells], dtype=bool)
            if len(want) > 1 and not hit.any():
                log.warning("--where %s: no row has %r in column %r", item, w, col)
            keep |= hit
        if not keep.any():
            have = list(dict.fromkeys(cells))
            raise PlotsError(f"--where {item} leaves no rows; column {col!r} holds {', '.join(have[:8])}"
                             f"{', ...' if len(have) > 8 else ''}.")
        rows = np.flatnonzero(keep)
        data = {h: [v[i] for i in rows] for h, v in data.items()}
    return data


def where_text(where):
    """The caption sentence that says which rows were drawn ('' for every row)."""
    if not where:
        return ""
    return " Rows drawn: " + "; ".join(" = ".join(p.strip() for p in str(w).split("=", 1)) for w in where) + "."


def color_pairs(text):
    """{name: colour} of 'name=colour,..' (a name may hold commas), or a copy of a dict."""
    if not text:
        return None
    if isinstance(text, dict):
        return dict(text)
    out, name = {}, ""
    for part in text.split(","):
        name += part
        if "=" in part:
            k, v = name.rsplit("=", 1)
            out[k.strip()] = v.strip()
            name = ""
        else:
            name += ","
    if name:
        raise PlotsError(f"--colors takes name=colour pairs separated by commas, not {name[:-1].strip()!r}.")
    return out


def _list_opt(text, known=()):
    if not text:
        return None
    return split_list(text, known) if isinstance(text, str) else list(text)


def _spread(args, val, data, head):
    """(low, high) of --spread COL, or of --low and --high (None where not given)."""
    if not args.spread:
        return (_num(data, head, args.low, "--low") if args.low else None,
                _num(data, head, args.high, "--high") if args.high else None)
    if args.low or args.high:
        raise PlotsError("Give --spread or --low and --high, not both.")
    half = _num(data, head, args.spread, "--spread")
    return val - half, val + half


def _sorted_text(sort, by="the median"):
    return {"down": f" Sorted by {by}, largest first.", "up": f" Sorted by {by}, smallest first."}.get(sort, "")


def _rows_without(n, what):
    """The caption sentence for the rows of a forest plot that have no interval or no estimate ('' for none)."""
    return f" {n} row{'s have' if n > 1 else ' has'} no {what}." if n else ""


def _lines_text(args):
    """The caption sentence for --vline and --hline."""
    at = [f"{axis} = " + ", ".join(f"{v:g}" for v in vals) for axis, vals in
          (("x", args.vline), ("y", getattr(args, "hline", None))) if vals]
    return f" Dashed lines at {' and '.join(at)}." if at else ""


def _genes_opt(args, labels):
    """The names of --genes as a list; those that no row has are warned about."""
    want = _list_opt(args.genes, labels or ())
    miss = [g for g in want or () if g not in set(labels or ())]
    if miss:
        log.warning("--genes: %s not in column %r of the rows drawn", ", ".join(miss), args.label)
    return want


def draw_table(args, head, data):
    """(figure, caption sentence) for the kind of args, from a table as read_table gives it. args holds the options of
    `add_kind_args` and `add_axis_args` with font_size, width_mm, height_mm, plot_title and colors (a text or
    {name: colour}); `order` may be a list. A caller may add label_colors ({label: colour}), exact and readable (see
    the kinds), and math, a function that turns the text of an axis label into what is drawn."""
    k = args.kind
    common = dict(font_size=args.font_size, width_mm=args.width_mm, height_mm=args.height_mm, title=args.plot_title)
    colors = color_pairs(args.colors)
    known = data.get(getattr(args, ORDER_COLUMN[k], None) or "", ())
    order = _list_opt(args.order, head if k == "upset" and not known else known)
    sort = getattr(args, "sort", None)
    if order and sort not in (None, "none"):
        raise PlotsError("Give --order or --sort, not both.")
    label_colors, exact = getattr(args, "label_colors", None), getattr(args, "exact", False)
    xlim, ylim = getattr(args, "xlim", None), getattr(args, "ylim", None)
    math_ = getattr(args, "math", None) or (lambda t: t)
    xl = args.x_label
    yl = args.y_label

    def words(text, default):
        text = _given(text, default)
        return None if text is None else math_(text)

    if k == "bars":
        lab = _col(data, head, args.label, "--label")
        val = _num(data, head, args.value, "--value")
        lo, hi = _spread(args, val, data, head)
        grp = _col(data, head, args.group, "--group") if args.group else None
        hz = True if args.horizontal else (False if args.vertical else None)
        fig = bars(lab, val, lo, hi, grp, label_order(lab, val, order, sort), colors, hz,
                   xlabel=words(xl, _plain(args.label)), ylabel=words(yl, _plain(args.value)),
                   label_colors=label_colors, exact=exact, **common)
        cap = f"Bars: {(yl or _plain(args.value))} for each {(xl or _plain(args.label))}"
        cap += f", by {_plain(args.group)}" if grp else ""
        cap += f"; the lines reach {_plain(args.spread)} either way." if args.spread else \
            f"; the lines run from {_plain(args.low)} to {_plain(args.high)}." if lo is not None else "."
        cap += _sorted_text(sort, "the median" if grp else "value")
    elif k == "lines":
        val = _num(data, head, args.y, "--y")
        lo, hi = _spread(args, val, data, head)
        grp = _col(data, head, args.group, "--group") if args.group else None
        x = _col(data, head, args.x, "--x")
        if any(v.lower() not in NA and number_in(v) is None for v in x):       # texts, side by side
            x = ["" if v.lower() in NA else v for v in x]
        else:
            x = _num(data, head, args.x, "--x")
        fig = lines(x, val, grp, lo, hi, order, colors, xlabel=words(xl, _plain(args.x)),
                    ylabel=words(yl, _plain(args.y)), xlim=xlim, ylim=ylim, exact=exact,
                    readable=getattr(args, "readable", False), **common)
        cap = f"Lines: {(yl or _plain(args.y))} along {(xl or _plain(args.x))}"
        cap += f", one line per {_plain(args.group)}" if grp else ""
        cap += f"; the bands reach {_plain(args.spread)} either way." if args.spread else \
            f"; the bands run from {_plain(args.low)} to {_plain(args.high)}." if lo is not None else "."
    elif k == "forest":
        grp = _col(data, head, args.group, "--group") if args.group else None
        ref = None if args.no_ref else args.ref
        lab, est = _col(data, head, args.label, "--label"), _num(data, head, args.estimate, "--estimate")
        lo, hi = _num(data, head, args.low, "--low"), _num(data, head, args.high, "--high")
        if order or sort not in (None, "none"):
            names = label_order(lab, est, order, sort)
            by = sorted(range(len(lab)), key=lambda i: names.index(lab[i]))
            lab, est, lo, hi = [lab[i] for i in by], est[by], lo[by], hi[by]
            grp = [grp[i] for i in by] if grp else None
        fig = forest(lab, est, lo, hi, ref, grp, colors, args.log_x, xlabel=words(xl, _plain(args.estimate)),
                     label_colors=label_colors, xlim=xlim, exact=exact, **common)
        has = ~np.isnan(est)
        bare = int((has & (np.isnan(lo) | np.isnan(hi))).sum())             # rows with an estimate only
        never = 0 < bare == int(has.sum())
        if never:
            log.warning("no row has both %r and %r: the estimates are drawn without intervals", args.low, args.high)
        cap = (f"Estimates of {(xl or _plain(args.estimate))} (dots)"
               + ("" if never else f" with their intervals ({_plain(args.low)} to {_plain(args.high)})")
               + f", one row per {_plain(args.label)}"
               + (f"; the dashed line is {ref:g}." if ref is not None else "."))
        cap += _sorted_text(sort, "the estimate")
        cap += " No row has an interval." if never else _rows_without(bare, "interval")
        cap += _rows_without(int((~has).sum()), "estimate")
        cap += _outside_text(int((np.isfinite(est) & ~_within(est, xlim)).sum()), "estimate")
    elif k == "heatmap":
        rows_ = _col(data, head, args.row, "--row")
        if args.col:
            cols_ = _col(data, head, args.col, "--col")
            val = _num(data, head, args.value or "", "--value")
            rn = _groups_in_order(rows_, order)
            cn = _groups_in_order(cols_, _list_opt(args.col_order, cols_))
            M = np.full((len(rn), len(cn)), np.nan)
            for r_, c_, v in zip(rows_, cols_, val):
                M[rn.index(r_), cn.index(c_)] = v
            vname = args.value
        else:
            cn = _list_opt(args.columns, head) or [h for h in head if h != args.row and _numeric(data[h])]
            if not cn:
                raise PlotsError("The table has no number columns for the heatmap; name them with --columns.")
            rn = list(rows_)
            M = np.column_stack([_num(data, head, c, "--columns") for c in cn])
            if order:
                idx = [rn.index(o) for o in _groups_in_order(rn, order)]
                rn, M = [rn[i] for i in idx], M[idx]
            vname = args.value_label
        fig = heatmap(M, rn, cn, center=args.center, vmin=args.vmin, vmax=args.vmax, annotate=args.annotate,
                      value_label=words(args.value_label or None, _plain(vname)), xlabel=words(xl, None),
                      ylabel=words(yl, None), cmap_name=args.cmap, label_colors=label_colors, **common)
        cap = (f"Heatmap of {args.value_label or _plain(vname) or 'the values'}: one row per "
               f"{_plain(args.row)}" + (f", one column per {_plain(args.col)}" if args.col else "")
               + (f"; colours diverge around {args.center:g}." if args.center is not None else "."))
    elif k == "volcano":
        lab = [("" if v.lower() in NA else v) for v in _col(data, head, args.label, "--label")] if args.label else None
        eff, p = _num(data, head, args.effect, "--effect"), _num(data, head, args.p, "--p")
        if not args.group and args.p_max is None:
            raise PlotsError("Say what is coloured: --group COL (a class for each point) or --p-max P (points at or "
                             "below P).")
        grp = _col(data, head, args.group, "--group") if args.group else None
        fig = volcano(eff, p, lab,
                      args.p_max, args.min_effect, args.top, _genes_opt(args, lab) or (), args.p_is_log,
                      args.up_label, args.down_label, xlabel=words(xl, _plain(args.effect)),
                      ylabel=words(yl or None, _plain(args.p) if args.p_is_log else f"-log10 {_plain(args.p)}"),
                      group=grp, group_order=order, colors=colors, vline=args.vline, hline=args.hline, xlim=xlim,
                      ylim=ylim, exact=exact, **common)
        cap = (f"Volcano plot: {(xl or _plain(args.effect))} against {yl or '-log10 ' + _plain(args.p)}, one point "
               "per row; ")
        if grp:
            cap += f"coloured by {_plain(args.group)} (in brackets the number of points)."
        else:
            cap += (f"coloured where {_plain(args.p)} is at most {args.p_max:g}"
                    + (f" and the effect at least {args.min_effect:g} either way" if args.min_effect else "") + ".")
        up = p if args.p_is_log else -np.log10(np.clip(p, 1e-300, None))
        fin = np.isfinite(eff) & np.isfinite(up)
        inside = _within(eff, xlim) & (up >= (min(ylim) if ylim else -np.inf))
        above = int((fin & inside & (up > max(ylim))).sum()) if ylim else 0
        cap += "" if not above else (f" {above} points beyond the upper end of the y axis are drawn there as triangles."
                                     if above > 1 else
                                     " 1 point beyond the upper end of the y axis is drawn there as a triangle.")
        cap += _lines_text(args) + _outside_text(int((fin & ~inside).sum()))
    elif k in ("box", "violin", "ridge"):
        val = _num(data, head, args.value, "--value")
        grp = _col(data, head, args.group, "--group")
        wt = _num(data, head, args.weight, "--weight") if k == "ridge" and args.weight else None
        names = label_order(grp, val, order, sort, wt)
        if k == "ridge":
            fig = ridge(val, grp, names, colors, xlabel=words(xl, _plain(args.value)), weight=wt,
                        bandwidth=args.bandwidth, median=args.median, xlim=xlim, **common)
        else:
            fig = {"box": box, "violin": violin}[k](val, grp, names, colors, xlabel=words(xl, None),
                                                    ylabel=words(yl, _plain(args.value)), ylim=ylim, **common)
        word = {"box": "Boxes (median and quartiles, whiskers to 1.5 times the quartile range) with the points",
                "violin": "Violins (the spread of the values; white dot: median, bar: quartiles)",
                "ridge": "Densities"}[k]
        cap = f"{word} of {yl or (xl or _plain(args.value))}, one per {_plain(args.group)}."
        if k == "ridge":
            cap += f" Each row of the table counts {_plain(args.weight)} times." if args.weight else ""
            cap += f" Smoothed with a Gaussian of width {args.bandwidth:g}." if args.bandwidth else ""
            cap += " The bar and the number at the right are the median." if args.median else ""
        cap += _sorted_text(sort)
        lim = xlim if k == "ridge" else ylim
        cap += _outside_text(int((np.isfinite(val) & ~_within(val, lim)).sum()), "value" if wt is None else "row")
    elif k == "upset":
        if args.set_col:
            mem = _col(data, head, args.member, "--member")
            st = _col(data, head, args.set_col, "the column of set names")
            sets = {}
            for m, s in zip(mem, st):
                sets.setdefault(s, set()).add(m)
        else:
            names = _list_opt(args.sets, head) or [h for h in head if h != args.member]
            mem = data[args.member] if args.member in data else [str(i) for i in range(len(data[head[0]]))]
            sets = {}
            for nm in names:
                v = _num(data, head, nm, "--sets")
                sets[nm] = {m for m, f in zip(mem, v) if f and np.isfinite(f) and f != 0}
        fig = upset(sets, order, args.max_bars, xlabel=words(xl, None), ylabel=words(yl, None), **common)
        cap = ("Shared members of the sets: each bar counts the members in exactly the sets marked below it; the "
               "bars at the left are the set sizes.")
    elif k == "scatter":
        lab = [("" if v.lower() in NA else v) for v in _col(data, head, args.label, "--label")] if args.label else None
        grp = _col(data, head, args.group, "--group") if args.group else None
        x, y = _num(data, head, args.x, "--x"), _num(data, head, args.y, "--y")
        if args.genes and not lab:
            raise PlotsError("--genes names points by the column of --label: give --label too.")
        size = _num(data, head, args.size, "--size") if args.size else None
        fig = scatter(x, y, lab, grp, order, colors,
                      args.max_labels, diagonal=args.diagonal, log_x=args.log_x, log_y=args.log_y,
                      xlabel=words(xl, _plain(args.x)), ylabel=words(yl, _plain(args.y)),
                      label_colors=label_colors, size=size, size_scale=args.size_scale, size_max=args.size_max,
                      size_label=words(args.size_label, _plain(args.size)), size_name=args.size, vline=args.vline,
                      hline=args.hline, xlim=xlim, ylim=ylim, genes=_genes_opt(args, lab), exact=exact, **common)
        cap = f"{(yl or _plain(args.y))} against {(xl or _plain(args.x))}, one point per row"
        cap += f", coloured by {_plain(args.group)}" if grp else ""
        cap += "; the dashed line is y = x." if args.diagonal else "."
        if args.size:
            cap += (" The area of a point grows with " + ("-log10 of " if args.size_scale == "log10p" else "")
                    + f"{args.size_label or _plain(args.size)}.")
        fin = np.isfinite(x) & np.isfinite(y)
        cap += _lines_text(args) + _outside_text(int((fin & ~(_within(x, xlim) & _within(y, ylim))).sum()))
    elif k == "points":
        lab, val = _col(data, head, args.label, "--label"), _num(data, head, args.value, "--value")
        sort = sort or (None if order else "down")
        fig = points(val, lab, order, sort, colors, args.show_n, args.vline, xlim, args.point_size,
                     xlabel=words(xl, _plain(args.value)), ylabel=words(yl, None), **common)
        cap = (f"Points: {xl or _plain(args.value)} of each {yl or _plain(args.label)}, one dot per row of the table; "
               "the short bar is the median" + ("; in brackets the number of values." if args.show_n else "."))
        cap += _sorted_text(sort)
        med = medians(val, lab)
        none = [s for s in _groups_in_order(lab) if s not in med]
        cap += f" No value, not drawn: {', '.join(none)}." if none else ""
        cap += _lines_text(args) + _outside_text(int((np.isfinite(val) & ~_within(val, xlim)).sum()))
    else:                                                     # argparse keeps this out
        raise PlotsError(f"unknown kind {k!r}")
    return fig, cap[:1].upper() + cap[1:]


def _numeric(vals):
    seen = 0
    for v in vals:
        if v.lower() in NA:
            continue
        try:
            float(v)
            seen += 1
        except ValueError:
            return False
    return seen > 0


KIND_HELP = {"bars": "bars with intervals", "lines": "profiles, with optional bands", "forest": "a forest plot",
             "heatmap": "a matrix of colours", "volcano": "effect against -log10 p", "box": "box plots with points",
             "violin": "violin plots", "ridge": "stacked densities", "upset": "members shared between sets",
             "scatter": "points with labels that avoid each other",
             "points": "a dot per replicate and the median, a row per label"}


def add_kind_args(q, kind, set_flags=("--set", "--set-col")):
    """Add the options of one kind to a parser: the columns it needs and what is drawn. set_flags: the option names of
    upset's column of set names (a program with a --set of its own gives another)."""
    k = kind
    spread = "half the width of the {} (sd, se): from the value minus this column to the value plus it; not with --low " \
             "and --high"
    if k == "bars":
        q.add_argument("--label", required=True, metavar="COL", help="the column of the bar labels")
        q.add_argument("--value", required=True, metavar="COL", help="the column of the bar heights")
        q.add_argument("--low", metavar="COL", help="the column of the interval's low end")
        q.add_argument("--high", metavar="COL", help="the column of the interval's high end")
        q.add_argument("--spread", metavar="COL", help=spread.format("interval"))
        q.add_argument("--group", metavar="COL", help="the column of groups: bars side by side, a colour each")
        h = q.add_mutually_exclusive_group()
        h.add_argument("--horizontal", action="store_true", help="horizontal bars [when the labels are long]")
        h.add_argument("--vertical", action="store_true", help="vertical bars")
    elif k == "lines":
        q.add_argument("--x", required=True, metavar="COL", help="the column of positions along the axis: numbers, or "
                       "texts, which stand side by side in the order of the table")
        q.add_argument("--y", required=True, metavar="COL", help="the column of values")
        q.add_argument("--group", metavar="COL", help="the column of groups: one line each")
        q.add_argument("--low", metavar="COL", help="the column of the band's low end")
        q.add_argument("--high", metavar="COL", help="the column of the band's high end")
        q.add_argument("--spread", metavar="COL", help=spread.format("band"))
    elif k == "forest":
        q.add_argument("--label", required=True, metavar="COL", help="the column of the row labels")
        q.add_argument("--estimate", required=True, metavar="COL", help="the column of the estimates")
        q.add_argument("--low", required=True, metavar="COL", help="the column of the intervals' low ends; a "
                       "row where it or --high is empty is drawn without an interval")
        q.add_argument("--high", required=True, metavar="COL", help="the column of the intervals' high ends")
        q.add_argument("--ref", type=float, default=0.0, help="where the dashed reference line is [0; 1 for ratios]")
        q.add_argument("--no-ref", action="store_true", help="no reference line")
        q.add_argument("--group", metavar="COL", help="the column of groups: a colour each")
        q.add_argument("--log-x", action="store_true", help="log scale (ratios)")
    elif k == "heatmap":
        q.add_argument("--row", required=True, metavar="COL", help="the column of the row labels")
        q.add_argument("--col", metavar="COL", help="long table: the column of the column labels")
        q.add_argument("--value", metavar="COL", help="long table: the column of the values")
        q.add_argument("--columns", metavar="A,B", help="wide table: the number columns to draw [all]")
        q.add_argument("--col-order", metavar="A,B", help="long table: the order of the columns")
        q.add_argument("--center", type=float, help="a diverging map, white at this value (0 for log fold)")
        q.add_argument("--vmin", type=float, help="the low end of the colours")
        q.add_argument("--vmax", type=float, help="the high end (with --center: the distance from it)")
        q.add_argument("--cmap", metavar="NAME", help="a matplotlib colour map, e.g. Greys [blues; with --center red "
                       "and blue]")
        q.add_argument("--annotate", action="store_true", help="write the values in the cells")
        q.add_argument("--value-label", metavar="TEXT", help="the words beside the colour bar")
    elif k == "volcano":
        q.add_argument("--effect", required=True, metavar="COL", help="the column of effects (log2 fold, beta)")
        q.add_argument("--p", required=True, metavar="COL", help="the column of p (or q) values")
        q.add_argument("--p-is-log", action="store_true", help="--p holds -log10 p already")
        q.add_argument("--label", metavar="COL", help="the column of names (genes)")
        q.add_argument("--group", metavar="COL", help="the column of classes: a colour each, in place of --p-max and "
                       "--min-effect; points with an empty class are grey")
        q.add_argument("--p-max", type=float, default=0.05, help="called when p is at most this [0.05]")
        q.add_argument("--min-effect", type=float, default=0.0, help="and the effect at least this either way [0]")
        q.add_argument("--top", type=int, default=10, help="names drawn per side, the smallest p first [10]")
        q.add_argument("--genes", metavar="A,B", help="names to draw as well")
        q.add_argument("--up-label", default="higher", help="the legend's word for the positive side [higher]")
        q.add_argument("--down-label", default="lower", help="the legend's word for the negative side [lower]")
    elif k in ("box", "violin", "ridge"):
        q.add_argument("--value", required=True, metavar="COL", help="the column of values")
        q.add_argument("--group", required=True, metavar="COL", help="the column of groups")
        if k == "ridge":
            q.add_argument("--weight", metavar="COL", help="each row counts this much (a histogram: a row per bin); "
                           "needs --bandwidth")
            q.add_argument("--bandwidth", type=float, metavar="V", help="the width of the smoothing, in the units of "
                           "the values [a rule from their spread]")
            q.add_argument("--median", action="store_true", help="a bar at each median, its value at the right")
    elif k == "upset":
        q.add_argument("--member", default="member", metavar="COL", help="the column of member names [member]")
        q.add_argument("--sets", metavar="A,B", help="wide table: the 0/1 columns of the sets [all others]")
        q.add_argument(*set_flags, dest="set_col", metavar="COL",
                       help="long table: the column of set names (a row per member and set)")
        q.add_argument("--max-bars", type=int, default=20, help="the largest shares drawn [20]")
    elif k == "scatter":
        q.add_argument("--x", required=True, metavar="COL", help="the column of x")
        q.add_argument("--y", required=True, metavar="COL", help="the column of y")
        q.add_argument("--label", metavar="COL", help="the column of point labels (empty: no label)")
        q.add_argument("--group", metavar="COL", help="the column of groups: a colour each")
        q.add_argument("--max-labels", type=int, default=30, help="labels drawn at most, in table order [30]")
        q.add_argument("--genes", metavar="A,B", help="name only these points (values of --label), all of them [the "
                       "first --max-labels]")
        q.add_argument("--size", metavar="COL", help="the column that sets the area of the dots")
        q.add_argument("--size-scale", choices=("linear", "log10p"), default="linear", help="linear: the area grows "
                       "with the value; log10p: with -log10 of the value (p-values) [linear]")
        q.add_argument("--size-max", type=float, default=60.0, metavar="PT2", help="area of the largest dot in square "
                       "points [60]")
        q.add_argument("--size-label", metavar="TEXT", help="the heading of the key of the sizes [the column]")
        q.add_argument("--diagonal", action="store_true", help="draw the line y = x")
        q.add_argument("--log-x", action="store_true", help="log scale on x")
        q.add_argument("--log-y", action="store_true", help="log scale on y")
    elif k == "points":
        q.add_argument("--label", required=True, metavar="COL", help="the column of the labels: a row each")
        q.add_argument("--value", required=True, metavar="COL", help="the column of the values: a dot each")
        q.add_argument("--show-n", action="store_true", help="write the number of values behind each name")
        q.add_argument("--point-size", type=float, default=10.0, metavar="PT2", help="area of a dot in square points "
                       "[10]")
    if k in ("volcano", "scatter", "points"):
        q.add_argument("--vline", type=float, action="append", metavar="X", help="a dashed vertical line at X; may be "
                       "repeated [none]")
    if k in ("volcano", "scatter"):
        q.add_argument("--hline", type=float, action="append", metavar="Y", help="a dashed horizontal line at Y, in the "
                       "units of the axis; may be repeated [none]")


def add_axis_args(g, kind):
    """Add the options of every kind for the words of the axes, the rows drawn, their order and the ends of the axes
    (those the kind can use)."""
    g.add_argument("--x-label", metavar="TEXT", help="the x axis label, in the words of the page [the column]; '' for none")
    g.add_argument("--y-label", metavar="TEXT", help="the y axis label, in the words of the page [the column]; '' for none")
    g.add_argument("--order", metavar="A,B", help="the order of labels or groups [as in the table]")
    g.add_argument("--where", action="append", metavar="COL=V[,V]", help="draw only the rows whose column COL is one of "
                   "the values; may be repeated, and then all must hold [every row]")
    if kind in ("bars", "forest", "box", "violin", "ridge", "points"):
        g.add_argument("--sort", choices=("down", "up", "none"),
                       help="the order of the labels by " + {"bars": "value", "forest": "estimate"}.get(kind, "median")
                       + ": down (largest first) or up; not with --order "
                       + ("[down]" if kind == "points" else "[as in the table]"))
    if kind in ("lines", "forest", "volcano", "ridge", "scatter", "points"):
        g.add_argument("--xlim", type=float, nargs=2, metavar=("LO", "HI"), help="the ends of the x axis [the data]")
    if kind in ("lines", "box", "violin", "volcano", "scatter"):
        g.add_argument("--ylim", type=float, nargs=2, metavar=("LO", "HI"), help="the ends of the y axis [the data]")


def _parser():
    p = argparse.ArgumentParser(
        prog="plots.py", description="Starter plots in the one figure style, from a table: PNG, PDF and a first "
        "caption file. A Sankey diagram is drawn by sankey.py.",
        epilog="Each kind: python3 cartoagent_lite/plots.py <kind> --help")
    sub = p.add_subparsers(dest="kind", required=True)
    for k in KINDS:
        q = sub.add_parser(k, help=KIND_HELP[k], description=f"plots.py {k}: {KIND_HELP[k]}. A Sankey diagram is "
                           "drawn by sankey.py from a crosstab table.")
        q.add_argument("table", metavar="TABLE", help="a tab-separated table with a header (.csv: comma-separated)")
        add_kind_args(q, k)
        g = q.add_argument_group("words, colours and size")
        add_axis_args(g, k)
        g.add_argument("--plot-title", metavar="TEXT", help="a title drawn above the plot: the claim [none]")
        g.add_argument("--colors", metavar="NAME=#HEX,..", help="colours by meaning for named groups")
        g.add_argument("--font-size", type=float, default=FONT_SIZE, help=f"points [{FONT_SIZE:g}; 6-7 for a paper]")
        g.add_argument("--width-mm", type=float, help="figure width in mm [a size for the kind]")
        g.add_argument("--height-mm", type=float, help="figure height in mm [a size for the kind]")
        g.add_argument("--dpi", type=int, default=300, help="resolution of the PNG [300]")
        g.add_argument("--name", help="first part of the file names [the table's name]")
        g.add_argument("--out-dir", default="results/plots", metavar="DIR", help="results folder [results/plots]")
    return p


def _stem(table):
    n = Path(table).name
    for end in (".gz", ".tsv", ".csv", ".txt"):
        if n.lower().endswith(end):
            n = n[: -len(end)]
    return n


def _run(args):
    head, data = read_table(args.table)
    data = where_rows(head, data, args.where)
    fig, cap = draw_table(args, head, data)
    out = Path(args.out_dir)
    prefix = out / f"{args.name or _stem(args.table)}.{args.kind}"
    paths = fs.save_figure(fig, str(prefix), dpi=args.dpi)
    capf = Path(f"{prefix}.caption.md")
    capf.write_text("<!-- A first caption made by plots.py: rewrite it in the words of the page (what to look at, "
                    "what the colours mean). -->\n" + cap + f" From the table {Path(args.table).name}."
                    f"{where_text(args.where)}\n",
                    encoding="utf-8")
    paths.append(str(capf))
    for p_ in paths:
        print(p_)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: plots.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except PlotsError as e:
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, {k: f"Plot: {k}" for k in KINDS} | {None: "Plot"}, role="result"))
