#!/usr/bin/env python3
# Provenance: window_bins, box_sum and pick_windows are moved 2026-12-02 from cartoagent cartoagent/roi.py
#   (MIT) at 4659b1c (its `roi detect --shape window`, which adapted an earlier private project, scripts/ms_hex_pick.py).
#   Transform: adapt (errors are SampleViewsError); cartoagent takes box_sum and pick_windows from here through
#   cartoagent/lite.py. The window of one Sample (best_window), the grid of Samples, the whole-section overview,
#   the captions, the settings files and the script are new and draw with overlay.py. See PROVENANCE.tsv.
"""sample_views — one program across the Samples of a Multi-sample dataset, and a whole section at a glance.

    python3 cartoagent_lite/sample_views.py windows --dataset MULTI --model MODEL (--factors K,K | --genes G,G)
        [--samples KEY,KEY] [--size UM] [--boxes TABLE] [--layer LAYER ..] [--out-dir DIR] [--work DIR]
    python3 cartoagent_lite/sample_views.py overview --dataset ADDRESS [--sample KEY] (--model MODEL | --layer LAYER ..)
        [--box NAME=xmin,ymin,xmax,ymax ..] [--boxes TABLE] [--out-dir DIR] [--work DIR]

windows: in each Sample, the window of --size µm where the program is strongest is found on the hexagon file of
the model (no punkst): a grid of --step µm is laid over the Sample, every window gets the mean, over its hexagons,
of the summed probability of the program's factors, windows with fewer hexagons than --min-tissue times the fullest
window are left out, and the best one is taken (best_window). A program given as genes is first turned into the
factors that carry those genes in the model's published table (regions.pick_factors). --boxes gives the windows
instead (a table with sample xmin ymin xmax ymax). Each window is then drawn with overlay.py's layers at ONE scale,
and the pictures are put in one grid with the Sample name above each, one scale bar and one legend.
  <name>.windows.tsv          sample xmin ymin xmax ymax cx cy score sample_mean hexagons source
  <name>.windows.png          the grid (no caption text in it), <name>.windows.caption.md beside it
  <name>.windows.panels/      one picture per Sample
  <name>.windows.settings.txt every value used
overview: the whole section of one Sample at a coarse scale: the ready-made factor picture of a model (read with
pmtiles_read.image through overlay.py; hexagons when the Catalog has no such picture), or the layers given (an
image such as dapi, hexagons:MODEL ...). Boxes are drawn on it as locators, with their names.
  <name>.overview.png, <name>.overview.caption.md, <name>.overview.settings.txt

The pictures have y running down (row 0 = the smallest y), as every map of these scripts; CartoScope shows y up.
A window is where the program is strongest, so it shows the most of it, not a typical field: say so. Factor names
are drafts. Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import sys
from pathlib import Path
from types import SimpleNamespace

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas", "matplotlib", "PIL")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

DEFAULT_SIZE = 500.0        # µm: side of the window
DEFAULT_STEP = 25.0         # µm: the grid the windows slide on
DEFAULT_MIN_TISSUE = 0.8    # a window needs this share of the fullest window's hexagons (cartoagent's value)
DEFAULT_NCOL = 3
OVERVIEW_SIDE = 1600        # pixels of the longer side of an overview
WINDOW_COLS = ["sample", "xmin", "ymin", "xmax", "ymax", "cx", "cy", "score", "sample_mean", "hexagons", "source"]
BOX_COLOR = "#ffff00"


class SampleViewsError(ValueError):
    """An input or option is unusable; str(e) is one sentence."""


# ---------------------------------------------------------------- the window of one Sample

def window_bins(size, step):
    """(columns, rows) of grid cells a W x H µm window spans: rounded up, so the scored window holds the field."""
    w, h = size
    if not (w > 0 and h > 0 and step > 0):
        raise SampleViewsError(f"The window size and the step must be above 0, got size {w:g},{h:g} step {step:g}.")
    return max(1, int(math.ceil(w / step - 1e-9))), max(1, int(math.ceil(h / step - 1e-9)))


def box_sum(a, wb, hb):
    """Sum of `a` (rows = y) over every hb x wb window: element (j, i) = window with first row j, first col i."""
    s = np.pad(a, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return s[hb:, wb:] - s[:-hb, wb:] - s[hb:, :-wb] + s[:-hb, :-wb]


def pick_windows(score, tissue, valid, wb, hb, top, min_tissue, tiebreak=None):
    """Greedy non-overlapping picks: the best window whose tissue is >= min_tissue x the fullest window's, then
    the best one not overlapping any pick, and so on, up to `top`. Equal scores go to the window with the larger
    `tiebreak` (default: tissue), not to the first in the grid (the section's edge). Returns [(j, i, score)] and
    the gate mask."""
    ok = valid & (tissue >= min_tissue * tissue.max()) & np.isfinite(score)
    s = np.where(ok, score, -np.inf)
    tb = tissue if tiebreak is None else tiebreak
    picks = []
    for _ in range(int(top)):
        if not np.isfinite(s).any():
            break
        best = s.max()
        tie = s >= best - 1e-9 * max(1.0, abs(best))
        j, i = np.unravel_index(int(np.argmax(np.where(tie, tb, -np.inf))), s.shape)
        picks.append((int(j), int(i), float(s[j, i])))
        s[max(0, j - hb + 1):j + hb, max(0, i - wb + 1):i + wb] = -np.inf   # every window overlapping this one
    return picks, ok


def best_window(x, y, v, size, step=DEFAULT_STEP, min_tissue=DEFAULT_MIN_TISSUE):
    """The window of size (W, H) µm with the largest mean of `v` over its hexagons (x, y: their centres).

    A grid of `step` µm starts at a multiple of `step` below the smallest x and y; a window is a block of whole
    grid cells; windows with fewer hexagons than min_tissue x the fullest window's are left out. Returns a dict:
    xmin ymin xmax ymax cx cy (the W x H box centred on the block), score, sample_mean (the mean of v over all
    hexagons), hexagons (in the block)."""
    from cartoagent_lite import regions as R
    x, y, v = np.asarray(x, float), np.asarray(y, float), np.asarray(v, float)
    if not len(x):
        raise SampleViewsError("The hexagon file holds no hexagon, so no window can be found.")
    wb, hb = window_bins(size, step)
    x0, y0 = math.floor(x.min() / step) * step, math.floor(y.min() / step) * step
    grid = R.Grid((x0, y0, float(x.max()), float(y.max())), step)
    if wb > grid.nx or hb > grid.ny:
        raise SampleViewsError(f"The window ({size[0]:g} x {size[1]:g} µm) is larger than the Sample "
                               f"({grid.nx * step:g} x {grid.ny * step:g} µm); give a smaller --size.")
    n = box_sum(grid.accumulate(x, y), wb, hb)
    a = box_sum(grid.accumulate(x, y, v), wb, hb)
    score = a / np.maximum(n, 1)
    picks, _ = pick_windows(score, n, n > 0, wb, hb, 1, min_tissue)
    if not picks:
        raise SampleViewsError("No window holds enough hexagons; give a lower --min-tissue.")
    j, i, s = picks[0]
    cx, cy = grid.x0 + (i + wb / 2) * step, grid.y0 + (j + hb / 2) * step
    w, h = size
    return {"xmin": cx - w / 2, "ymin": cy - h / 2, "xmax": cx + w / 2, "ymax": cy + h / 2, "cx": cx, "cy": cy,
            "score": float(s), "sample_mean": float(v.mean()), "hexagons": int(round(float(n[j, i])))}


def program_values(hexes, factors):
    """The summed probability of `factors` per hexagon of a pmtiles_read.hexagons result."""
    cols = {int(f): i for i, f in enumerate(hexes["factors"])}
    miss = [k for k in factors if int(k) not in cols]
    if miss:
        raise SampleViewsError(f"Factor {miss[0]} is not in the hexagon file (its factors are 0 to "
                               f"{len(cols) - 1}).")
    return hexes["P"][:, [cols[int(k)] for k in factors]].astype(float).sum(axis=1)


def hexagon_source(catalog, model, catalog_dir=None):
    """The hexagon file of a model: a local copy when --catalog-dir has it, else its link."""
    from cartoagent_lite import datasets as D
    entry = catalog.factor(model)
    _key, value = D.hexagon_file(entry)
    if value is None:
        raise SampleViewsError(D.hexagon_stop(entry, model) or f"The Catalog lists no hexagon file for {model}.")
    local = Path(catalog_dir) / str(value) if catalog_dir else None
    return str(local) if local is not None and local.exists() else catalog.link(value)


def sample_dir(multi, key, catalog_dir):
    """Where a Sample's files are in a local copy of a Multi-sample dataset's folder (None without a copy): the
    Sample's folder below it, as the multi-catalog.yaml places it."""
    if not catalog_dir:
        return None
    from cartoagent_lite import bookmark_file as bf
    s = next(x for x in multi.samples if x["key"] == key)
    base = multi.address.https_folder.rstrip("/") + "/"
    own = bf.parse_address(s["address"]).https_folder.rstrip("/") + "/"
    return str(Path(catalog_dir) / own[len(base):]) if own.startswith(base) else None


def read_boxes(path, samples=None):
    """{sample: (xmin, ymin, xmax, ymax)} of a table with the columns sample xmin ymin xmax ymax (tab-separated;
    the windows table of an earlier run is one). With `samples`, a Sample without a row is a stop."""
    try:
        t = pd.read_csv(path, sep="\t", dtype={"sample": str})
    except (OSError, ValueError) as e:
        raise SampleViewsError(f"The table of boxes {path} could not be read ({e}).") from None
    need = ["sample", "xmin", "ymin", "xmax", "ymax"]
    if any(c not in t.columns for c in need):
        raise SampleViewsError(f"The table of boxes {path} needs the columns {', '.join(need)}.")
    out = {}
    for r in t.to_dict("records"):
        b = tuple(float(r[c]) for c in need[1:])
        if not (b[0] < b[2] and b[1] < b[3]):
            raise SampleViewsError(f"The box of {r['sample']} in {path} needs xmin < xmax and ymin < ymax.")
        out[str(r["sample"])] = b
    miss = [s for s in samples or [] if s not in out]
    if miss:
        raise SampleViewsError(f"The table of boxes {path} has no row for the Sample {miss[0]}.")
    return out


# ---------------------------------------------------------------- pictures

def grid_image(panels, titles, ncol=DEFAULT_NCOL, gap=None):
    """One picture of equally sized panels (uint8 (H, W, 3) arrays) in rows of `ncol`, the title above each, on
    white. Returns a PIL image."""
    from PIL import Image, ImageDraw

    from cartoagent_lite import maps as M
    if not panels:
        raise SampleViewsError("There is no panel to put in the grid.")
    H, W = panels[0].shape[:2]
    if any(p.shape[:2] != (H, W) for p in panels):
        raise SampleViewsError("The panels of a grid must have one size; give boxes of one width and height.")
    ncol = max(1, min(int(ncol), len(panels)))
    nrow = -(-len(panels) // ncol)
    fs = max(14, round(W / 26))
    font, _ = M._font(fs)
    head = round(fs * 1.7)
    gap = round(fs * 0.6) if gap is None else gap
    im = Image.new("RGB", (ncol * W + (ncol - 1) * gap, nrow * (H + head) + (nrow - 1) * gap), "white")
    d = ImageDraw.Draw(im)
    for k, (p, t) in enumerate(zip(panels, titles)):
        r, c = divmod(k, ncol)
        x, y = c * (W + gap), r * (H + head + gap)
        text = str(t)
        while len(text) > 3 and d.textbbox((0, 0), text, font=font)[2] > W:
            text = text[:-2].rstrip() + "…" if not text.endswith("…") else text[:-3].rstrip() + "…"
        d.text((x, y + round(fs * 0.2)), text, fill="black", font=font)
        im.paste(Image.fromarray(np.asarray(p, np.uint8)), (x, y + head))
    return im


def add_bar(rgb, scale, um, light=False):
    """A scale bar of `um` µm with its length written above it, on a backing box at the bottom right of a picture
    of `scale` µm per pixel. Returns a new uint8 array."""
    from PIL import Image, ImageDraw

    from cartoagent_lite import maps as M
    a = np.asarray(rgb, np.uint8).astype(np.float32)
    H, W = a.shape[:2]
    L = max(2, int(round(um / scale)))
    fs = max(11, round(min(H, W) / 22))
    font, micro = M._font(fs)
    text = f"{um:g} {'µm' if micro else 'um'}"
    m = max(4, round(min(H, W) * 0.03))
    tw = ImageDraw.Draw(Image.new("RGB", (4, 4))).textbbox((0, 0), text, font=font)[2]
    bw, bh = max(L, tw) + 2 * m, round(fs * 1.35) + max(3, fs // 4) + 2 * m
    x0, y0 = max(0, W - m - bw), max(0, H - m - bh)
    a[y0:y0 + bh, x0:x0 + bw] = a[y0:y0 + bh, x0:x0 + bw] * 0.3 + (255.0 if light else 0.0) * 0.7
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    ink = "black" if light else "white"
    d.text((x0 + (bw - tw) / 2, y0 + m * 0.6), text, fill=ink, font=font)
    yb = y0 + bh - m - max(3, fs // 4)
    d.rectangle([x0 + (bw - L) / 2, yb, x0 + (bw - L) / 2 + L - 1, yb + max(3, fs // 4) - 1], fill=ink)
    return np.asarray(im)


def add_boxes(rgb, frame, boxes, color=BOX_COLOR, width=None):
    """Draw named boxes ([(name, (xmin, ymin, xmax, ymax))], µm) on a picture of `frame` (row 0 = ymin): the
    outline and the name beside it. Returns a new uint8 array."""
    from PIL import Image, ImageDraw

    from cartoagent_lite import maps as M
    im = Image.fromarray(np.asarray(rgb, np.uint8))
    d = ImageDraw.Draw(im)
    width = width or max(2, round(max(im.size) / 500))
    fs = max(12, round(max(im.size) / 55))
    font, _ = M._font(fs)
    for name, b in boxes:
        (x0, x1), (y0, y1) = frame.to_px([b[0], b[2]], [b[1], b[3]])
        d.rectangle([float(x0), float(y0), float(x1), float(y1)], outline=color, width=width)
        tx = float(x1) + width + 2 if float(x1) + fs * 0.6 * len(str(name)) < im.width else float(x0)
        ty = float(y0) if tx > float(x0) else max(0.0, float(y0) - fs * 1.2)
        d.text((tx, ty), str(name), fill=color, font=font, stroke_width=2, stroke_fill="black")
    return np.asarray(im)


def _unique_legend(rows):
    seen, out = set(), []
    for r in rows:
        key = (r["layer"], r["mark"], r["key"], r["name"], r["color"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def _say(msg):
    print(msg, flush=True)


def _layers(args, model, factors):
    from cartoagent_lite import overlay as O
    texts = args.layer or [f"factors:{model},only=" + "+".join(str(k) for k in factors)]
    return [O.parse_layer(t) for t in texts], texts


# ---------------------------------------------------------------- windows

def _run_windows(args):
    from PIL import Image

    from cartoagent_lite import maps as M
    from cartoagent_lite import overlay as O
    from cartoagent_lite import pmtiles_read as T
    from cartoagent_lite import regions as R
    from cartoagent_lite import samples as SM
    from cartoagent_lite.tables import write_tsv
    try:
        size = [float(v) for v in str(args.size).split(",")]
    except ValueError:
        size = []
    if len(size) == 1:
        size = size * 2
    if len(size) != 2 or min(size) <= 0 or args.step <= 0 or not 0 <= args.min_tissue <= 1 or args.ncol < 1:
        raise SampleViewsError("--size takes one or two lengths in µm above 0, --step is above 0, --min-tissue "
                               "lies between 0 and 1 and --ncol is 1 or more.")
    multi = SM.open_multi(args.dataset, args.catalog_dir, say=_say)
    keys = [k.strip() for k in str(args.samples or "").split(",") if k.strip()] or multi.keys
    bad = [k for k in keys if k not in multi.keys]
    if bad:
        raise SampleViewsError(f"{bad[0]} is not a Sample of {multi.id}; its Samples are {', '.join(multi.keys)}.")
    first = multi.catalog(keys[0])
    K = R.names_colours(first, args.model)[2]
    n_fac = (max(K) + 1) if K else None
    picked_from = None
    if args.genes:
        genes = list(dict.fromkeys(g.strip() for g in args.genes.split(",") if g.strip()))
        factors, tab = R.pick_factors(R._model_matrix(first, args.model), genes, note=M._note)
        picked_from = (genes, tab[tab["picked"]])
        print(f"genes {', '.join(genes)}: the factors that carry them in {args.model} are "
              + ", ".join(str(k) for k in factors))
    else:
        factors = R.parse_factors(args.factors, n_fac)
    if not factors:
        raise SampleViewsError("Give the program: --factors K,K or --genes G,G.")
    given = read_boxes(args.boxes, keys) if args.boxes else None
    specs, layer_texts = _layers(args, args.model, factors)
    rows = []
    for key in keys:
        cat = multi.catalog(key)
        if given:
            b = given[key]
            w = {"xmin": b[0], "ymin": b[1], "xmax": b[2], "ymax": b[3], "cx": (b[0] + b[2]) / 2,
                 "cy": (b[1] + b[3]) / 2, "score": float("nan"), "sample_mean": float("nan"), "hexagons": 0,
                 "source": "given"}
        else:
            src = hexagon_source(cat, args.model, sample_dir(multi, key, args.catalog_dir))
            _say(f"{key}: reading the hexagons of {args.model}")
            h = T.hexagons(T.open_archive(src))
            w = best_window(h["x"], h["y"], program_values(h, factors), size, args.step, args.min_tissue)
            w["source"] = "picked"
            print(f"{key}: window x {w['xmin']:g}..{w['xmax']:g}, y {w['ymin']:g}..{w['ymax']:g} µm; mean "
                  f"probability {w['score']:.3f} in the window, {w['sample_mean']:.3f} in the Sample")
        rows.append({"sample": key, **w})
    table = pd.DataFrame(rows, columns=WINDOW_COLS)
    spans = {(round(r["xmax"] - r["xmin"], 6), round(r["ymax"] - r["ymin"], 6)) for r in rows}
    if len(spans) != 1:
        raise SampleViewsError("The boxes given have different sizes; a grid at one scale needs boxes of one "
                               "width and height.")
    span = max(next(iter(spans)))
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / args.name
    paths = [str(write_tsv(table, f"{stem}.windows.tsv"))]
    sources = {key: O.Source(multi.catalog(key), args.work, args.punkst, sample_dir(multi, key, args.catalog_dir),
                             say=_say) for key in keys}
    finest = 0.25
    if all(s["kind"] == "factors" for s in specs):       # factors alone need no finer grid than punkst draws
        finest = max(src.density_scale() for src in sources.values())
    scale = args.scale or O.choose_scale(span, finest)
    panel_dir = Path(f"{stem}.windows.panels")
    panel_dir.mkdir(parents=True, exist_ok=True)
    panels, legend, notes, words, canvas = [], [], [], None, "black"
    for r in rows:
        key = r["sample"]
        frame = M.Frame(r["xmin"], r["ymin"], r["xmax"], r["ymax"], scale)
        _say(f"{key}: drawing {frame.width} x {frame.height} px at {scale:g} µm per pixel")
        res = O.draw(sources[key], frame, specs, auto=args.auto == "on")
        panels.append(res["rgb"])
        legend += res["legend"]
        notes += res["notes"]
        words, canvas = res["words"], res["canvas"]
        p = panel_dir / f"{M.safe_name(key)}.png"
        Image.fromarray(res["rgb"]).save(p)
        paths.append(str(p))
    grid_png = Path(f"{stem}.windows.grid.png")
    bar = None if args.no_scalebar else (args.scalebar or M.nice_scalebar(
        SimpleNamespace(width=panels[0].shape[1], scale=scale), share=0.4))
    if bar:                                   # one bar, on the last panel; every panel has the same scale
        panels[-1] = add_bar(panels[-1], scale, bar, light=canvas == "white")
    grid_image(panels, [r["sample"] for r in rows], args.ncol).save(grid_png)
    fig = O.figure(grid_png, SimpleNamespace(scale=scale), _unique_legend(legend), f"{stem}.windows.png", canvas,
                   None)
    grid_png.unlink()
    names, nkey, _ = R.names_colours(first, args.model)
    prog = ", ".join(f"{k} ({names.get(k, k)})" for k in factors)
    draft = ("Factor names come from the Dataset's alias_ai table: written by an AI, not reviewed (draft names)."
             if nkey == "alias_ai" else "Factor names are drafts until approved.")
    how = ("The windows were given." if given else
           f"In each Sample the window is where the mean probability of the program over the window's hexagons is "
           f"largest (windows on a {args.step:g} µm grid; a window needs {args.min_tissue:g} of the hexagons of "
           f"the fullest window). It shows where the program is strongest, not a typical field.")
    cap = Path(f"{stem}.windows.caption.md")
    cap.write_text(
        f"**{'Factor' if len(factors) == 1 else 'Factors'} {prog} of {args.model} in {len(rows)} Samples of "
        f"{multi.id}.** One panel per Sample, each "
        f"{next(iter(spans))[0]:g} x {next(iter(spans))[1]:g} µm at {scale:g} µm per pixel, all at one scale"
        + (f"; the scale bar on the last panel is {bar:g} µm and holds for every panel" if bar else "")
        + f". {how} Layers, bottom to top: "
        + "; ".join(words or []) + ". y runs down the pictures; CartoScope shows y up. " + draft
        + (" To keep in mind: " + " ".join(dict.fromkeys(notes)) if notes else "") + "\n", encoding="utf-8")
    lines = [f"dataset: {multi.address.uri}", f"model: {args.model}", f"program: factors {prog}"]
    if picked_from:
        lines.append(f"program given as genes: {', '.join(picked_from[0])}; factors taken from the model table: "
                     + ", ".join(f"{int(r.K)} (share {r.share:.2f}; {r.votes})" for r in picked_from[1].itertuples()))
    lines += [f"samples: {', '.join(keys)}",
              f"window: {size[0]:g} x {size[1]:g} µm (--size)" if not given else f"windows: given in {args.boxes}",
              f"step: {args.step:g} µm (--step); least hexagons: {args.min_tissue:g} of the fullest window "
              "(--min-tissue)" if not given else "step and least hexagons: not used",
              f"scale: {scale:g} µm per pixel (" + ("--scale" if args.scale else "chosen for the window size") + ")",
              "layers: " + " | ".join(layer_texts) + f" (--layer; auto {args.auto})",
              f"scale bar: {bar:g} µm" if bar else "scale bar: none", f"columns: {args.ncol} (--ncol)",
              "notes: " + ("; ".join(dict.fromkeys(notes)) or "none"), "",
              "A window is the place where the program is strongest in its Sample: the grid compares the Samples "
              "at their strongest, not on average. For the shares of a program per Sample use samples.py."]
    st = Path(f"{stem}.windows.settings.txt")
    st.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for p_ in [fig, str(cap), str(st)] + paths:
        print(p_)
    return 0


# ---------------------------------------------------------------- overview

def _open_one(args):
    """(Catalog, words for the Dataset, the local folder of its files or None) of one Sample: of a Dataset with one
    Sample, or the Sample --sample of a Multi-sample dataset."""
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import samples as SM
    if args.sample:
        multi = SM.open_multi(args.dataset, args.catalog_dir, say=_say)
        return (multi.catalog(args.sample), f"{multi.address.uri}, Sample {args.sample}",
                sample_dir(multi, args.sample, args.catalog_dir))
    ref = args.dataset if args.catalog_dir else cartostore.resolve_for_script(args.dataset)
    addr = bf.parse_address(ref)
    fetch = bf.folder_fetcher(args.catalog_dir, addr.https_folder) if args.catalog_dir else bf.http_fetcher()
    catalog = bf.load_catalog(addr, fetch, sample_of_multi=True)     # also a Sample of a Multi-sample dataset
    return catalog, addr.uri, args.catalog_dir


def _run_overview(args):
    from PIL import Image

    from cartoagent_lite import composition as C
    from cartoagent_lite import maps as M
    from cartoagent_lite import overlay as O
    from cartoagent_lite import regions as R
    if not args.model and not args.layer:
        raise SampleViewsError("Give what to show: --model MODEL (its factor picture) or --layer LAYER.")
    catalog, dataset, local = _open_one(args)
    bounds = R.catalog_bounds(catalog)
    if bounds is None:
        raise SampleViewsError("The size of the Sample could not be read from its Catalog, so the whole section "
                               "cannot be framed.")
    if args.layer:
        texts = list(args.layer)
    else:
        entry = catalog.factor(args.model)
        ready = (entry.get("pmtiles") or {}).get("raster") if isinstance(entry.get("pmtiles"), dict) else None
        texts = [f"factors:{args.model},source=ready" if ready else f"hexagons:{args.model}"]
    specs = [O.parse_layer(t) for t in texts]
    for s in specs:
        if s["kind"] in ("factors", "genes") and s["set"].get("source") != "ready":
            raise SampleViewsError("A whole section is not drawn from the molecules here; give factors:MODEL,"
                                   "source=ready, hexagons:MODEL or an image name.")
    span = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
    scale = args.scale or O.choose_scale(span, 0.25, args.max_side)
    frame = M.make_frame(bounds, scale, whole=True)
    if frame.width * frame.height > M.MAX_PIXELS:
        raise SampleViewsError(f"The picture would be {frame.width} x {frame.height} px; give a coarser --scale.")
    boxes = [C.parse_box(b) for b in args.box or []]
    if args.boxes:
        key = args.sample or catalog.address.catalog_id
        got = read_boxes(args.boxes)
        if key in got:
            boxes.append(("window", got[key]))
        else:
            raise SampleViewsError(f"The table of boxes {args.boxes} has no row for the Sample {key}.")
    _say(f"whole section: x {frame.xmin:g}..{frame.xmax:g}, y {frame.ymin:g}..{frame.ymax:g} µm, {frame.width} x "
         f"{frame.height} px at {scale:g} µm per pixel")
    src = O.Source(catalog, args.work, args.punkst, local, say=_say)
    res = O.draw(src, frame, specs, auto=args.auto == "on")
    rgb = add_boxes(res["rgb"], frame, boxes) if boxes else res["rgb"]
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = out / args.name
    plain = Path(f"{stem}.overview.plain.png")
    Image.fromarray(rgb).save(plain)
    bar = None if args.no_scalebar else (args.scalebar or M.nice_scalebar(frame))
    fig = O.figure(plain, frame, res["legend"], f"{stem}.overview.png", res["canvas"], bar)
    plain.unlink()
    cap = Path(f"{stem}.overview.caption.md")
    cap.write_text(
        f"**The whole section of {catalog.address.catalog_id}.** Layers, bottom to top: " + "; ".join(res["words"])
        + f". x {frame.xmin:g} to {frame.xmax:g} µm, y {frame.ymin:g} to {frame.ymax:g} µm at {scale:g} µm per "
        f"pixel" + (f"; the scale bar is {bar:g} µm" if bar else "") + "."
        + (" Boxes: " + "; ".join(f"{n} (x {b[0]:g}..{b[2]:g}, y {b[1]:g}..{b[3]:g} µm)" for n, b in boxes) + "."
           if boxes else "")
        + " y runs down the picture; CartoScope shows y up. At this scale one pixel covers many cells: the picture "
          "shows where things lie, not fine structure. Factor names are drafts."
        + (" To keep in mind: " + " ".join(res["notes"]) if res["notes"] else "") + "\n", encoding="utf-8")
    st = Path(f"{stem}.overview.settings.txt")
    st.write_text("\n".join([
        f"dataset: {dataset}", f"sample: {catalog.address.catalog_id}",
        "layers: " + " | ".join(texts) + f" (auto {args.auto})",
        f"frame: x {frame.xmin:g}..{frame.xmax:g}, y {frame.ymin:g}..{frame.ymax:g} µm; {frame.width} x "
        f"{frame.height} px",
        f"scale: {scale:g} µm per pixel (" + ("--scale" if args.scale else f"the longer side at most "
                                              f"{args.max_side} px, --max-side") + ")",
        "boxes: " + ("; ".join(f"{n}={','.join(f'{v:g}' for v in b)}" for n, b in boxes) or "none"),
        f"scale bar: {bar:g} µm" if bar else "scale bar: none",
        "notes: " + ("; ".join(res["notes"]) or "none")]) + "\n", encoding="utf-8")
    for p_ in (fig, str(cap), str(st)):
        print(p_)
    return 0


# ---------------------------------------------------------------- the script

def _common(p):
    p.add_argument("--catalog-dir", metavar="DIR", help="read the Dataset's files from a local copy of its folder")
    p.add_argument("--layer", action="append", metavar="LAYER",
                   help="a layer as overlay.py takes it, bottom first, once per layer: an image name (dapi, hne), "
                        "factors:MODEL, hexagons:MODEL, genes:A+B, cells, with settings after commas")
    p.add_argument("--auto", choices=("on", "off"), default="on",
                   help="on (default): opacities and colours that were not given are chosen, as overlay.py does")
    p.add_argument("--scale", type=float, default=None, metavar="UM_PER_PX", help="µm per pixel (default: chosen "
                                                                                  "for the size of the picture)")
    p.add_argument("--scalebar", type=float, default=None, metavar="UM", help="length of the scale bar, µm "
                                                                              "(default: a round length)")
    p.add_argument("--no-scalebar", action="store_true", help="no scale bar")
    p.add_argument("--out-dir", default="results/views", metavar="DIR", help="the results folder (default "
                                                                             "results/views)")
    p.add_argument("--work", default="work", metavar="DIR", help="the working folder (default work)")
    p.add_argument("--punkst", metavar="PATH", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier "
                                                    "download, PATH, else the release build is downloaded)")


def _parser():
    p = argparse.ArgumentParser(
        prog="sample_views.py",
        description="Views across Samples: `windows` draws, for every Sample of a Multi-sample dataset, the window "
                    "where a program is strongest, all at one scale in one grid; `overview` draws the whole "
                    "section of one Sample at a coarse scale, with boxes as locators.")
    sub = p.add_subparsers(dest="command", required=True)
    w = sub.add_parser("windows", help="one program in every Sample, one window each, in one grid",
                       description="For each Sample of a Multi-sample dataset: find the window where the program "
                                   "is strongest (from the model's hexagon file), draw it, and put the pictures in "
                                   "one grid at one scale with the Sample names, one scale bar and one legend.")
    w.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Multi-sample dataset: the address of its multi-catalog.yaml or a CartoStore id")
    w.add_argument("--model", required=True, metavar="MODEL", help="a factor model fitted on all Samples")
    g = w.add_mutually_exclusive_group(required=True)
    g.add_argument("--factors", metavar="K,K", help="the program: factors of --model")
    g.add_argument("--genes", metavar="G,G", help="the program as genes: the factors that carry them are taken "
                                                  "from the model's published table")
    w.add_argument("--samples", metavar="KEY,KEY", help="the Samples to show, in this order (default: all)")
    w.add_argument("--size", default=f"{DEFAULT_SIZE:g}", metavar="UM[,UM]",
                   help=f"side of the window in µm, or width,height (default {DEFAULT_SIZE:g})")
    w.add_argument("--step", type=float, default=DEFAULT_STEP, metavar="UM",
                   help=f"the grid the windows slide on, µm (default {DEFAULT_STEP:g})")
    w.add_argument("--min-tissue", type=float, default=DEFAULT_MIN_TISSUE, metavar="F",
                   help=f"a window needs this share of the hexagons of the fullest window (default "
                        f"{DEFAULT_MIN_TISSUE:g}), so a window is not picked at the edge of the tissue")
    w.add_argument("--boxes", metavar="TABLE", help="the windows, given: a tab-separated table with sample xmin "
                                                    "ymin xmax ymax (µm), all of one size")
    w.add_argument("--ncol", type=int, default=DEFAULT_NCOL, help=f"panels per row (default {DEFAULT_NCOL})")
    w.add_argument("--name", default="program", help="first part of the file names (default program)")
    _common(w)
    o = sub.add_parser("overview", help="the whole section of one Sample at a coarse scale",
                       description="The whole section of one Sample: the ready-made factor picture of a model (or "
                                   "its hexagons), or the layers given, with boxes drawn on it as locators. No "
                                   "molecule is read.")
    o.add_argument("--dataset", required=True, metavar="ADDRESS",
                   help="the Dataset: the address of its catalog.yaml or a CartoStore id; with --sample, a "
                        "Multi-sample dataset")
    o.add_argument("--sample", metavar="KEY", help="the Sample of a Multi-sample dataset")
    o.add_argument("--model", metavar="MODEL", help="show the factor picture of this model")
    o.add_argument("--box", action="append", metavar="NAME=xmin,ymin,xmax,ymax",
                   help="a box to draw on the section, with its name (repeatable; µm)")
    o.add_argument("--boxes", metavar="TABLE", help="a table with sample xmin ymin xmax ymax: the row of this "
                                                    "Sample is drawn (the windows table of `windows`)")
    o.add_argument("--max-side", type=int, default=OVERVIEW_SIDE, metavar="PX",
                   help=f"the longer side of the picture in pixels when --scale is not given (default "
                        f"{OVERVIEW_SIDE})")
    o.add_argument("--name", default="section", help="first part of the file names (default section)")
    _common(o)
    return p


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: sample_views.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join('pillow' if m == 'PIL' else m for m in _MISSING)}", file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import composition as C
    from cartoagent_lite import dotplot as dp
    args = _parser().parse_args(argv)
    try:
        return _run_windows(args) if args.command == "windows" else _run_overview(args)
    except cartostore.StoreError as e:
        msg = str(e)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give --sample KEY with the address of the multi-catalog.yaml."
    except (SampleViewsError, C.CompositionError, dp.DotplotError, bf.BookmarkFileError) as e:
        msg = str(e)
    except (ValueError, RuntimeError) as e:      # one sentence each
        if type(e).__name__ not in ("PunkstError", "RegionsError", "TilesError", "OverlayError", "MapsError",
                                    "SamplesError", "DatasetsError"):
            raise
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(
        main, {"windows": "One program in every Sample", "overview": "A whole section", None: "Views across Samples"}))
