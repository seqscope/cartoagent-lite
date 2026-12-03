#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02. Transform: author. The measurement is punkst's
#   (`punkst tile-op --shell-surface`); this file runs it on a deployed Dataset, turns its pixel units into µm and
#   draws plain figures. See PROVENANCE.tsv.
"""shell_surface — which factors lie near which, and at what distance (punkst's shell and surface profiles).

    python3 cartoagent_lite/shell_surface.py --dataset ADDRESS --model MODEL [--focal K,K] [--pair A,B ..]
        [--radii 10,20,50] [--max-distance 100] [--pixel 5] [--box xmin,ymin,xmax,ymax | --roi FILE]
        [--out-dir DIR] [--work DIR]

Everything is measured by `punkst tile-op --shell-surface`, read from the Dataset's molecule file over https (the
whole Sample, or the molecules inside a box or an ROI file). Nothing is counted a second time in Python.

What punkst does: it lays the molecules on a raster of `--pixel` µm pixels; each pixel takes its most probable
factor, so the factors do not overlap. A pixel with no molecule has no factor.
  Shell: for a focal factor, the outline of each of its patches (connected pixels) is found; the shell of radius r
    is every pixel within r of an outline. Per other factor: how many of its pixels lie in the shell (`n_within`)
    and how many it has in all (`n_other_total`).
  Surface: for a pair of factors, each outline pixel of the first looks for the nearest outline pixel of the
    second; the histogram counts the outline pixels by that distance, up to `--max-distance`. A to B and B to A
    are two histograms.
punkst measures in pixels. This script takes radii and the longest distance in µm, turns them into whole pixels
(`to_pixels`; a value that is not a multiple of the pixel is rounded, and the µm value really used is written) and
writes µm in every table.

Tables (in --out-dir; <name> is --name, default the model):
  <name>.shell.tsv    focal focal_name other other_name radius_um radius_px n_within n_other_total
                      share_in_shell (of the shell's pixels that have a factor) share_overall (the other factor's
                      share of all pixels with a factor other than the focal one) enrichment (their ratio)
                      fraction_of_other (n_within / n_other_total)
  <name>.surface.tsv  from from_name to to_name distance_um distance_px count share (of the outline pixels counted
                      for this pair and direction) cumulative
Figures (plain, no caption text inside; a caption file beside each): per --focal factor <name>.shell.F<k>.png,
.pdf (bars: the share of each other factor in the shell, one bar per radius, a tick at its overall share); per
--pair <name>.surface.<a>_<b>.png, .pdf (the two histograms). <name>.shell_surface.settings.txt holds every value
used. punkst's own files stay in --work. The numbers describe; none is a test. Exit 0 done; 2 wrong usage or a stop
(one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas", "matplotlib")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

SUBCOMMAND = "tile-op"
NEEDED_OPTIONS = ("--shell-surface", "--pmtiles", "--pmtiles-roi", "--raster-pixel-res")
DEFAULT_PIXEL = 5.0             # µm: the raster pixel (a choice, not a tuned value; 2 µm leaves most pixels empty)
DEFAULT_RADII = (10.0, 20.0, 50.0)
DEFAULT_MAX_DISTANCE = 100.0
DEFAULT_MIN_PATCH = 1           # punkst's own default: every patch counts
DEFAULT_TOP = 12
NO_FACTOR = "(no molecule)"
SHELL_COLS = ["focal", "focal_name", "other", "other_name", "radius_um", "radius_px", "n_within", "n_other_total",
              "share_in_shell", "share_overall", "enrichment", "fraction_of_other"]
SURFACE_COLS = ["from", "from_name", "to", "to_name", "distance_um", "distance_px", "count", "share", "cumulative"]
PAIR_COLORS = ["#1f77b4", "#d95f02"]


class ShellSurfaceError(ValueError):
    """An input or option is unusable; str(e) is one sentence."""


def to_pixels(values_um, pixel_um, what="--radii"):
    """Whole pixels of lengths in µm (rounded, at least 1, each once, increasing). Returns ([pixels], [notes]): a
    note says when a value was rounded or two values fell on one pixel count."""
    if not pixel_um > 0:
        raise ShellSurfaceError("--pixel must be above 0.")
    out, notes = [], []
    for v in values_um:
        if not v > 0:
            raise ShellSurfaceError(f"{what} takes lengths above 0 in µm.")
        px = max(1, int(round(float(v) / pixel_um)))
        if abs(px * pixel_um - v) > 1e-9:
            notes.append(f"{v:g} µm is not a whole number of {pixel_um:g} µm pixels: {px * pixel_um:g} µm is used")
        if px in out:
            notes.append(f"{v:g} µm falls on the same {px} pixels as another value and is given once")
        else:
            out.append(px)
    return sorted(out), notes


def _name(k, n_factors, names):
    k = int(k)
    return NO_FACTOR if k >= n_factors or k < 0 else str(names.get(k, k))


def _read(path, cols):
    try:
        t = pd.read_csv(path, sep="\t")
    except (OSError, ValueError) as e:
        raise ShellSurfaceError(f"punkst's table {path} could not be read ({e}).") from None
    t.columns = [str(c).lstrip("#") for c in t.columns]
    if list(t.columns[:len(cols)]) != list(cols):
        raise ShellSurfaceError(f"punkst's table {path} has the columns {', '.join(t.columns)}, not "
                                f"{', '.join(cols)}; this punkst writes another form than this script reads.")
    return t


def read_shell(path, n_factors, names, pixel_um):
    """punkst's <prefix>.shell.tsv (#K_focal K2 r n_within n_K2_total) as the tidy table SHELL_COLS. A label of
    n_factors or more is a pixel with no molecule: it keeps its counts and gets no share. share_in_shell is taken
    over the other factors (the focal factor and empty pixels left out), share_overall the same over all pixels."""
    t = _read(path, ["K_focal", "K2", "r", "n_within", "n_K2_total"])
    t = t.rename(columns={"K_focal": "focal", "K2": "other", "r": "radius_px", "n_K2_total": "n_other_total"})
    for c in ("focal", "other", "radius_px", "n_within", "n_other_total"):
        t[c] = t[c].astype(np.int64)
    real = (t["other"] < n_factors).to_numpy()
    key = [t["focal"], t["radius_px"]]
    in_shell = t["n_within"].where(real, 0).groupby(key).transform("sum").to_numpy(float)
    overall = t["n_other_total"].where(real, 0).groupby(key).transform("sum").to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(real & (in_shell > 0), t["n_within"] / in_shell, np.nan)
        b = np.where(real & (overall > 0), t["n_other_total"] / overall, np.nan)
        t["share_in_shell"], t["share_overall"] = a, b
        t["enrichment"] = np.where(b > 0, a / b, np.nan)
        t["fraction_of_other"] = np.where(t["n_other_total"] > 0, t["n_within"] / t["n_other_total"], np.nan)
    t["radius_um"] = t["radius_px"] * float(pixel_um)
    t["focal_name"] = [_name(k, n_factors, names) for k in t["focal"]]
    t["other_name"] = [_name(k, n_factors, names) for k in t["other"]]
    return t.sort_values(["focal", "radius_px", "other"], kind="mergesort").reset_index(drop=True)[SHELL_COLS]


def read_surface(path, n_factors, names, pixel_um):
    """punkst's <prefix>.surface.tsv (#from_K1 to_K2 d count) as the tidy table SURFACE_COLS: per pair and
    direction, the outline pixels of `from` by the distance to the nearest outline pixel of `to`, with their share
    of the pixels counted for that pair and the running sum of the shares."""
    t = _read(path, ["from_K1", "to_K2", "d", "count"])
    t = t.rename(columns={"from_K1": "from", "to_K2": "to", "d": "distance_px"})
    for c in ("from", "to", "distance_px", "count"):
        t[c] = t[c].astype(np.int64)
    t = t.sort_values(["from", "to", "distance_px"], kind="mergesort").reset_index(drop=True)
    g = t.groupby(["from", "to"], sort=False)["count"]
    total = g.transform("sum").to_numpy(float)
    t["share"] = np.where(total > 0, t["count"] / np.maximum(total, 1), np.nan)
    t["cumulative"] = np.where(total > 0, g.cumsum() / np.maximum(total, 1), np.nan)
    t["distance_um"] = t["distance_px"] * float(pixel_um)
    t["from_name"] = [_name(k, n_factors, names) for k in t["from"]]
    t["to_name"] = [_name(k, n_factors, names) for k in t["to"]]
    return t[SURFACE_COLS]


def shell_rows(shell, focal, top=DEFAULT_TOP):
    """(the rows of one focal factor that have a factor, the `top` other factors by their share in the widest
    shell)."""
    d = shell[(shell["focal"] == int(focal)) & (shell["other_name"] != NO_FACTOR)]
    if d.empty:
        return d, []
    widest = d[d["radius_px"] == d["radius_px"].max()]
    order = widest.sort_values(["share_in_shell", "other"], ascending=[False, True], kind="mergesort")
    return d, [int(k) for k in order["other"].head(int(top))]


def pair_rows(surface, a, b):
    """The two histograms of a pair: (a to b, b to a)."""
    ab = surface[(surface["from"] == int(a)) & (surface["to"] == int(b))]
    ba = surface[(surface["from"] == int(b)) & (surface["to"] == int(a))]
    return ab, ba


def median_distance(rows):
    """The distance (µm) by which half of the counted outline pixels have found the other factor; NaN when none."""
    if rows.empty or not np.isfinite(rows["cumulative"]).any():
        return float("nan")
    hit = rows[rows["cumulative"] >= 0.5]
    return float(hit["distance_um"].iloc[0]) if len(hit) else float("nan")


def _label(k, name, mode="K:name"):
    from cartoagent_lite import figstyle as fs
    return fs.label_text(int(k), None if str(name) == str(k) else str(name), mode)


def draw_shell(shell, focal, prefix, top=DEFAULT_TOP, label_mode="K:name", font_size=None, dpi=300,
               formats=("png", "pdf")):
    """The plain figure of one focal factor: horizontal bars, one group per other factor (the `top` largest in the
    widest shell), one bar per radius = that factor's share of the shell; a black tick marks its share of all
    pixels. No title and no caption text. Returns (paths, info)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    from cartoagent_lite import figstyle as fs
    font_size = font_size or fs.FONT_SIZE
    fs.style(font_size)
    d, others = shell_rows(shell, focal, top)
    if not others:
        raise ShellSurfaceError(f"punkst reports no pixel near factor {focal}: it has no patch in the area read.")
    radii = sorted(d["radius_px"].unique())
    um = {r: float(d.loc[d["radius_px"] == r, "radius_um"].iloc[0]) for r in radii}
    colors = [plt.get_cmap("Blues")(0.35 + 0.6 * i / max(len(radii) - 1, 1)) for i in range(len(radii))]
    n = len(others)
    h = 0.8 / len(radii)
    fig, ax = plt.subplots(figsize=fs.mm(85, 12 + 5.2 * n))
    for j, r in enumerate(radii):
        sub = d[d["radius_px"] == r].set_index("other")
        v = [float(sub["share_in_shell"].get(k, np.nan)) for k in others]
        ax.barh(np.arange(n) - 0.4 + (j + 0.5) * h, v, height=h * 0.92, color=colors[j], linewidth=0)
    base = d.drop_duplicates("other").set_index("other")
    for i, k in enumerate(others):
        ax.plot([float(base["share_overall"].get(k, np.nan))] * 2, [i - 0.45, i + 0.45], color="black", lw=0.9)
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels([_label(k, base["other_name"].get(k, k), label_mode) for k in others])
    ax.invert_yaxis()
    ax.set_xlabel("share of the pixels in the shell")
    ax.set_xlim(left=0)
    ax.legend(handles=[Patch(color=colors[j], label=f"within {um[r]:g} µm") for j, r in enumerate(radii)]
              + [Line2D([0], [0], color="black", lw=0.9, label="share of all pixels")],
              loc="lower left", bbox_to_anchor=(1.02, 0))
    paths = fs.save_figure(fig, prefix, dpi=dpi, formats=formats)
    return paths, {"focal": int(focal), "focal_name": str(d["focal_name"].iloc[0]), "others": others,
                   "radii_um": [um[r] for r in radii], "n_shown": n,
                   "n_others": int(d["other"].nunique())}


def draw_surface(surface, a, b, prefix, label_mode="K:name", font_size=None, dpi=300, formats=("png", "pdf")):
    """The plain figure of one pair: the two histograms as step lines (x: distance in µm; y: share of the counted
    outline pixels). No title and no caption text. Returns (paths, info)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from cartoagent_lite import figstyle as fs
    font_size = font_size or fs.FONT_SIZE
    fs.style(font_size)
    ab, ba = pair_rows(surface, a, b)
    if ab.empty and ba.empty:
        raise ShellSurfaceError(f"punkst reports no outline pixels of factors {a} and {b} within the longest "
                                "distance; give a larger --max-distance or check that both factors are in the area.")
    fig, ax = plt.subplots(figsize=fs.mm(85, 55))
    info = {"a": int(a), "b": int(b)}
    for rows, col, key in ((ab, PAIR_COLORS[0], "a_to_b"), (ba, PAIR_COLORS[1], "b_to_a")):
        if rows.empty:
            continue
        r0 = rows.iloc[0]
        ax.step(rows["distance_um"], rows["share"], where="mid", color=col,
                label=f"from {_label(r0['from'], r0['from_name'], label_mode)} to "
                      f"{_label(r0['to'], r0['to_name'], label_mode)}")
        info[key] = {"outline_pixels": int(rows["count"].sum()), "median_um": median_distance(rows),
                     "touching_share": float(rows.loc[rows["distance_px"] == 0, "share"].sum())}
    ax.set_xlabel("distance to the nearest outline of the other factor (µm)")
    ax.set_ylabel("share of outline pixels")
    ax.set_ylim(bottom=0)
    ax.set_xlim(left=0)
    ax.legend(loc="upper right")
    return fs.save_figure(fig, prefix, dpi=dpi, formats=formats), info


def shell_caption(info, model, pixel_um, area, dataset, draft):
    return (f"**What lies around factor {info['focal']} ({info['focal_name']}) of {model}.** Each group of bars is "
            f"one other factor; a bar is that factor's share of the pixels that lie within "
            f"{', '.join(f'{r:g}' for r in info['radii_um'])} µm of an outline of a patch of factor "
            f"{info['focal']} (pixels of the focal factor and pixels with no molecule left out). The black tick is "
            f"the factor's share of all such pixels in {area}: a bar beyond the tick means more of that factor "
            f"near factor {info['focal']} than elsewhere. The {info['n_shown']} largest of {info['n_others']} "
            f"factors in the widest shell are shown. Measured by punkst (tile-op --shell-surface) on a raster of "
            f"{pixel_um:g} µm pixels, each pixel with its most probable factor. The shares describe; there is no "
            f"test. {draft} Dataset: {dataset}.\n")


def surface_caption(info, model, pixel_um, max_um, area, dataset, draft):
    parts = []
    for key, x, y in (("a_to_b", "a", "b"), ("b_to_a", "b", "a")):
        if key in info:
            v = info[key]
            med = f"half within {v['median_um']:g} µm" if np.isfinite(v["median_um"]) else "no median"
            parts.append(f"from {info[x]} to {info[y]}: {v['outline_pixels']:,} outline pixels, "
                         f"{v['touching_share']:.0%} at distance 0, {med}")
    return (f"**How far apart factors {info['a']} and {info['b']} of {model} lie.** Each outline pixel of one "
            f"factor is counted by the distance to the nearest outline pixel of the other, in steps of {pixel_um:g} "
            f"µm up to {max_um:g} µm; the lines are the two directions ({'; '.join(parts)}). Outline pixels with no "
            f"outline of the other factor within {max_um:g} µm are not in the histogram, so the shares are of the "
            f"pixels counted. Measured by punkst (tile-op --shell-surface) in {area} on a raster of {pixel_um:g} µm "
            f"pixels, each pixel with its most probable factor. A description, not a test. {draft} Dataset: "
            f"{dataset}.\n")


def box_roi(box, path):
    """Write a box (xmin, ymin, xmax, ymax in µm) as a GeoJSON polygon file for punkst; returns the path."""
    x0, y0, x1, y1 = [float(v) for v in box]
    doc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"name": "box"}, "geometry": {
        "type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}}]}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(doc) + "\n", encoding="utf-8")
    return str(path)


def run_punkst(binary, source, out_prefix, radii_px, dmax_px, pixel_um, roi_file=None, min_patch=DEFAULT_MIN_PATCH,
               threads=1, log=None):
    """Run `punkst tile-op --shell-surface` and return (shell file, surface file, the arguments)."""
    from cartoagent_lite import punkst_run as pr
    Path(out_prefix).parent.mkdir(parents=True, exist_ok=True)
    args = pr.shell_surface_args(source, out_prefix, radii_px, dmax_px, pixel_um, roi_file=roi_file,
                                 min_patch=min_patch, threads=threads)
    pr.run(binary, args, log=log)
    return f"{out_prefix}.shell.tsv", f"{out_prefix}.surface.tsv", args


# ---------------------------------------------------------------- the script

def _parser():
    p = argparse.ArgumentParser(
        prog="shell_surface.py",
        description="Which factors lie near which, and at what distance, measured by punkst (tile-op "
                    "--shell-surface) on a deployed Dataset: for a focal factor, the share of every other factor "
                    "within given radii of its patches; for a pair, the histogram of the distance between their "
                    "outlines. Lengths are given in µm. Writes tidy tables, plain figures with caption files and a "
                    "settings file.")
    p.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml (s3://bucket/path/catalog.yaml) or a "
                        "CartoStore id")
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's small files from a local copy")
    p.add_argument("--model", required=True, metavar="MODEL", help="a factor model of the Dataset")
    p.add_argument("--focal", metavar="K,K", help="focal factors: a shell figure for each (the table holds every "
                                                  "factor either way)")
    p.add_argument("--pair", action="append", default=[], metavar="A,B",
                   help="two factors: the figure of the distance between their outlines (repeatable)")
    p.add_argument("--radii", default=",".join(f"{v:g}" for v in DEFAULT_RADII), metavar="UM,UM",
                   help="the shell radii in µm (default " + ",".join(f"{v:g}" for v in DEFAULT_RADII) + ")")
    p.add_argument("--max-distance", type=float, default=DEFAULT_MAX_DISTANCE, metavar="UM",
                   help=f"the longest distance of the surface histogram, µm (default {DEFAULT_MAX_DISTANCE:g})")
    p.add_argument("--pixel", type=float, default=DEFAULT_PIXEL, metavar="UM",
                   help=f"the raster pixel punkst measures on, µm (default {DEFAULT_PIXEL:g}); radii and distances "
                        "are rounded to whole pixels")
    p.add_argument("--min-patch", type=int, default=DEFAULT_MIN_PATCH, metavar="PIXELS",
                   help=f"the smallest patch of a factor, in pixels, whose outline counts (default "
                        f"{DEFAULT_MIN_PATCH}: every patch, punkst's default)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--box", metavar="xmin,ymin,xmax,ymax", help="only the molecules in this box (µm)")
    g.add_argument("--roi", metavar="FILE", help="only the molecules inside the ROIs of this GeoJSON file")
    p.add_argument("--top", type=int, default=DEFAULT_TOP, help=f"other factors drawn per focal factor (default "
                                                               f"{DEFAULT_TOP}); the table holds all")
    p.add_argument("--label-mode", choices=("K", "name", "K:name"), default="K:name")
    p.add_argument("--no-plot", action="store_true", help="no figure")
    p.add_argument("--font-size", type=float, default=6.5, help="font size in pt (default 6.5)")
    p.add_argument("--dpi", type=int, default=300, help="PNG resolution (default 300)")
    p.add_argument("--threads", type=int, default=4, help="threads punkst uses (default 4)")
    p.add_argument("--out-dir", default="results/shell_surface", metavar="DIR",
                   help="the results folder (default results/shell_surface)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--name", help="first part of the file names (default: the model)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")
    return p


def _ints(spec, what, n=None):
    try:
        v = list(dict.fromkeys(int(x) for x in str(spec or "").split(",") if x.strip()))
    except ValueError:
        raise ShellSurfaceError(f"{what} takes whole numbers separated by commas, for example 3,7.") from None
    if n is not None and len(v) != n:
        raise ShellSurfaceError(f"{what} takes {n} different factors, for example 3,7.")
    return v


def _floats(spec, what):
    try:
        v = [float(x) for x in str(spec or "").split(",") if x.strip()]
    except ValueError:
        v = []
    if not v:
        raise ShellSurfaceError(f"{what} takes lengths in µm separated by commas, for example 10,20,50.")
    return v


def _run(args):
    from cartoagent_lite import composition as C
    from cartoagent_lite import punkst_run as pr
    from cartoagent_lite import regions as R
    from cartoagent_lite.tables import write_tsv
    focal = _ints(args.focal, "--focal")
    pairs = [tuple(_ints(s, "--pair", 2)) for s in args.pair]
    radii_px, notes = to_pixels(_floats(args.radii, "--radii"), args.pixel)
    dmax_px, n2 = to_pixels([args.max_distance], args.pixel, "--max-distance")
    notes += n2
    if args.top < 1 or args.min_patch < 1 or args.threads < 1:
        raise ShellSurfaceError("--top, --min-patch and --threads must be 1 or more.")
    box = C.parse_box(args.box)[1] if args.box else None
    if args.roi and not Path(args.roi).is_file():
        raise ShellSurfaceError(f"The ROI file {args.roi} is not there.")
    catalog, dataset = C._open(args.dataset, args.catalog_dir)
    layer = C.layer_of(catalog, args.model)
    K, names = layer.n_labels, {int(k): str(v) for k, v in (layer.names or {}).items()}
    decode = C.decode_id(catalog, args.model)
    bad = [k for k in focal + [k for pr_ in pairs for k in pr_] if not 0 <= k < K]
    if bad:
        raise ShellSurfaceError(f"Factor {bad[0]} is outside 0 to {K - 1} of {args.model}.")
    binary = pr.require(pr.ensure(args.work, args.punkst), [SUBCOMMAND])
    lacking = [o for o in NEEDED_OPTIONS if o not in pr.options(binary, SUBCOMMAND)]
    if lacking:
        raise ShellSurfaceError(f"The punkst at {binary} is too old: its tile-op has no {lacking[0]}. Set "
                                f"{pr.ENV} to a newer one.")
    src = R.molecules_source(catalog)
    stem_name = args.name or C._safe(args.model)
    wdir = Path(args.work) / "shell_surface" / str(catalog.address.catalog_id)
    roi_file, area = None, "the whole Sample"
    if box:
        roi_file = box_roi(box, wdir / f"{stem_name}.box.geojson")
        area = "the box " + ",".join(f"{v:g}" for v in box) + " µm"
    elif args.roi:
        roi_file, area = args.roi, f"the ROIs of {Path(args.roi).name}"
    for n in notes:
        print(f"note: {n}", file=sys.stderr)
    print(f"punkst measures shells and outline distances of {args.model} in {area} from {src}", flush=True)
    source = ["--pmtiles", src, "--pmtiles-factor-prefix", decode, "--K", K]
    shell_f, surf_f, pargs = run_punkst(binary, source, wdir / stem_name, radii_px, dmax_px[0], args.pixel,
                                        roi_file=roi_file, min_patch=args.min_patch, threads=args.threads,
                                        log=wdir / f"{stem_name}.punkst.log")
    shell = read_shell(shell_f, K, names, args.pixel)
    surface = read_surface(surf_f, K, names, args.pixel)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / stem_name
    paths = [str(write_tsv(shell, f"{stem}.shell.tsv")), str(write_tsv(surface, f"{stem}.surface.tsv"))]
    alias_ai = R.names_colours(catalog, args.model)[1] == "alias_ai"
    draft = ("Factor names come from the Dataset's alias_ai table: written by an AI, not reviewed (draft names)."
             if alias_ai else "Factor names are drafts until approved.")
    shown = []
    for k in focal:
        d, others = shell_rows(shell, k, args.top)
        if not others:
            print(f"note: factor {k} has no patch in the area read; no shell figure", file=sys.stderr)
            continue
        widest = d[d["radius_px"] == d["radius_px"].max()].set_index("other")
        print(f"{args.model} {k} {names.get(k, k)}, within {widest['radius_um'].iloc[0]:g} µm: "
              + ", ".join(f"{o} {names.get(o, o)} {widest.at[o, 'share_in_shell']:.0%} "
                          f"(x{widest.at[o, 'enrichment']:.1f})" for o in others[:5]))
        if not args.no_plot:
            figs, info = draw_shell(shell, k, f"{stem}.shell.F{k}", args.top, args.label_mode, args.font_size,
                                    args.dpi)
            cap = Path(f"{stem}.shell.F{k}.caption.md")
            cap.write_text(shell_caption(info, args.model, args.pixel, area, dataset, draft), encoding="utf-8")
            paths += figs + [str(cap)]
            shown.append(f"shell figure of factor {k}: the {info['n_shown']} largest other factors")
    for a, b in pairs:
        ab, ba = pair_rows(surface, a, b)
        if ab.empty and ba.empty:
            print(f"note: no outline of factors {a} and {b} within {dmax_px[0] * args.pixel:g} µm of each other; "
                  "no figure", file=sys.stderr)
            continue
        print(f"{args.model} {a} and {b}: half of the counted outline pixels within {median_distance(ab):g} µm "
              f"({a} to {b}) and {median_distance(ba):g} µm ({b} to {a})")
        if not args.no_plot:
            figs, info = draw_surface(surface, a, b, f"{stem}.surface.{a}_{b}", args.label_mode, args.font_size,
                                      args.dpi)
            cap = Path(f"{stem}.surface.{a}_{b}.caption.md")
            cap.write_text(surface_caption(info, args.model, args.pixel, dmax_px[0] * args.pixel, area, dataset,
                                           draft), encoding="utf-8")
            paths += figs + [str(cap)]
            shown.append(f"surface figure of factors {a} and {b}")
    n_empty = int(shell.loc[shell["other_name"] == NO_FACTOR, "n_other_total"].max()) if \
        (shell["other_name"] == NO_FACTOR).any() else 0
    n_real = int(shell[shell["other_name"] != NO_FACTOR].drop_duplicates("other")["n_other_total"].sum()) if \
        len(shell) else 0
    lines = [f"dataset: {dataset}", f"model: {args.model} ({K} factors; label columns {decode})",
             f"molecule file: {src}", f"area: {area}" + (f" ({roi_file})" if roi_file else ""),
             f"pixel: {args.pixel:g} µm (--pixel); each pixel takes its most probable factor",
             "radii: " + ", ".join(f"{r * args.pixel:g} µm = {r} pixels" for r in radii_px) + " (--radii)",
             f"longest distance: {dmax_px[0] * args.pixel:g} µm = {dmax_px[0]} pixels (--max-distance)",
             f"smallest patch: {args.min_patch} pixels (--min-patch)",
             f"pixels: about {n_real:,} with a factor, {n_empty:,} with no molecule (left out of every share)",
             "focal factors drawn: " + (",".join(map(str, focal)) or "none"),
             "pairs drawn: " + ("; ".join(f"{a},{b}" for a, b in pairs) or "none"),
             "figures: " + ("; ".join(shown) or "none"),
             f"punkst: {binary}", "command: punkst " + " ".join(str(a) for a in pargs),
             "notes: " + ("; ".join(notes) or "none"), "",
             "Measured by punkst; this script only converts pixels to µm and adds shares. share_in_shell and "
             "share_overall leave out the focal factor and pixels with no molecule. The surface histogram holds "
             "only outline pixels that found the other factor within the longest distance. The numbers describe; "
             "none is a test."]
    st = Path(f"{stem}.shell_surface.settings.txt")
    st.write_text("\n".join(lines) + "\n", encoding="utf-8")
    paths.append(str(st))
    for p_ in paths:
        print(p_)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: shell_surface.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import composition as C
    from cartoagent_lite import dotplot as dp
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except cartostore.StoreError as e:
        msg = str(e)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (ShellSurfaceError, C.CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # PunkstError, RegionsError, TilesError: one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Which factors lie near which"))
