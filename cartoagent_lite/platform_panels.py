# Provenance: adapted 2026-12-02 from an earlier private project, scripts/gene_panels.py (render_tiles, assemble, the
#   expansion rule) and scripts/gene_locate.py (catalog, plot) of the cross-platform gene benchmark (2026-10-05).
#   Transform: adapt: no browser (every panel is drawn from the gene tiles), the field is a centre with an
#   optional turn and flip in place of three landmarks, molecules are read with punkst or lite's Python reader,
#   the discs are composited with one convolution per gene, the caption is a file beside the figure, the spec is
#   YAML. See PROVENANCE.tsv.
"""platform_panels — the same structure in every platform at one magnification, with the same few genes.

    python3 cartoagent_lite/platform_panels.py genes --datasets <address> <address> ... --genes G1,G2,G3
    python3 cartoagent_lite/platform_panels.py overview --dataset <address> --genes G1,G2 [--box X0,Y0,X1,Y1]
    python3 cartoagent_lite/platform_panels.py draw --spec results/cross-platform/panels.yaml

genes     which candidate genes each Dataset has and how many molecules (gene_table.tsv). It also starts
          SELECTION.md (the Datasets, for the reasons of the choice) and panels.yaml (the spec `draw` reads), when
          they are not there yet.
overview  a working picture of a few genes over a whole Sample (a thinned zoom level) or over a box (every
          molecule), with axes in the Dataset's µm, to find the field that holds the structure.
draw      one panel per Dataset: the same field size in tissue µm, the same dot size per gene and a scale bar on
          every panel; the panels in <out-dir>/out/, the grid as figure.png and figure_preview.png (2000 px
          wide), coverage.tsv (which panel lacks which gene, which relies on an added marker), figure.caption.md
          and settings.json.

The spec (panels.yaml):

    structure: glomeruli of the kidney cortex
    field_um: [1500, 1000]        # width and height of every panel, in tissue µm
    um_per_px: 0.5                # default 0.5
    scalebar_um: 200              # default: a round length of at most a quarter of the width
    columns: 2                    # default 2
    genes:                        # at most 5; the first is drawn on top
      - gene: <GENE>
        color: "#ff00ff"          # default: magenta, yellow, cyan, white, orange, in this order
        radius_um: 4              # default 3; one value for every panel
        opacity: 0.9              # default 0.85
        role: main                # main, context, or added (a marker added for a panel that lacks the main one)
        marks: <the structure it marks>
        reference: <where that is known from>
    panels:
      - label: <technology, as the panel is titled>
        dataset: s3://<bucket>/<path>/catalog.yaml
        center: [<x>, <y>]        # the field's centre, in the Dataset's own µm (as `overview` and maps.py show them)
        rotate: 0                 # degrees the picture is turned, counter-clockwise as seen (default 0)
        flip: false               # mirrored left to right after the turn (default false)
        expansion: 3              # only to overrule data/expansion.tsv (expansion assays)

An expansion assay's coordinates are tissue µm times its factor (data/expansion.tsv): its panel covers factor x the
field in its own coordinates, which is the same tissue area, at the same pixels, and the scale bar is in tissue µm.
Needs numpy, pandas, matplotlib and Pillow; punkst reads the molecules, or Python where no punkst can run.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script invocation: put the cartoagent-lite folder on sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = Path(__file__).resolve().parent.parent
EXPANSION_TABLE = ROOT / "data" / "expansion.tsv"
MAX_GENES = 5                    # every colour must be told apart at a glance
COLOURS = ("#ff00ff", "#ffff00", "#00ffff", "#ffffff", "#ff8c00")     # magenta, yellow, cyan, white, orange
ROLES = ("main", "context", "added")
DEFAULTS = {"um_per_px": 0.5, "radius_um": 3.0, "opacity": 0.85, "columns": 2}
PREVIEW_WIDTH = 2000
MAX_PANEL_PIXELS = 40_000_000
OVERVIEW_LEVELS_UP = 4           # a whole Sample is read this many zoom levels above the deepest one
GENE_TABLE = ("dataset", "platform", "organism", "disease", "n_genes", "n_molecules", "gene", "on_panel",
              "name_in_dataset", "molecules", "rank")
COVERAGE = ("panel", "dataset", "gene", "role", "on_panel", "name_in_dataset", "molecules_in_dataset",
            "molecules_in_field", "relies_on")


class PanelsError(ValueError):
    """Something the user can fix; str(e) is one plain sentence."""


# ---------------------------------------------------------------- small helpers

def safe_name(s):
    out = "".join(c if c.isalnum() or c in "-." else "_" for c in str(s))
    return "_".join(p for p in out.split("_") if p).lower() or "x"


def match_genes(genes, available):
    """{asked gene: the Dataset's spelling or None}: the exact name first, then without regard to case (some
    panels write mouse genes in capitals)."""
    avail = [str(g) for g in available]
    exact, lower = set(avail), {}
    for g in avail:
        lower.setdefault(g.lower(), g)
    return {g: g if g in exact else lower.get(g.lower()) for g in genes}


def expansion_table(path=None):
    """{('platform' | 'dataset', key in lower case): (factor, source)} of data/expansion.tsv."""
    out = {}
    p = Path(path or EXPANSION_TABLE)
    if not p.is_file():
        return out
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        cells = line.split("\t")
        if n == 0 or len(cells) < 3 or not line.strip() or line.startswith("#"):
            continue
        try:
            out[(cells[0].strip(), cells[1].strip().lower())] = (float(cells[2]), cells[3] if len(cells) > 3 else "")
        except ValueError:
            raise PanelsError(f"Line {n + 1} of {p} has a factor that is not a number.") from None
    return out


def expansion_factor(dataset_id, platform=None, given=None, table=None):
    """(factor, where it came from): the value given, else the table by Dataset id, then by platform, else 1."""
    if given is not None:
        try:
            e = float(given)
        except (TypeError, ValueError):
            e = 0
        if not e > 0:
            raise PanelsError(f"The expansion factor must be a number above 0, got {given}.")
        return e, "given in the spec"
    table = expansion_table() if table is None else table
    for kind, key in (("dataset", dataset_id), ("platform", platform)):
        hit = table.get((kind, str(key or "").lower()))
        if hit:
            return hit[0], f"data/expansion.tsv, {kind} {key}"
    return 1.0, ""


# ---------------------------------------------------------------- Datasets

def open_dataset(ref, fetcher=None):
    """The Catalog of a Dataset given by address (or by a CartoStore id, which is looked up and printed)."""
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    address = cartostore.resolve_for_script(ref)
    return bf.load_catalog(address, fetcher, sample_of_multi=True)


def index_row(catalog, index=None):
    """The row of the CartoStore index for a Catalog, or {} when the index does not list it or cannot be read."""
    from cartoagent_lite import cartostore
    try:
        hit = (index or cartostore.load_index()).lookup_uri(catalog.address.uri)
    except cartostore.StoreError:
        return {}
    return hit[1] if hit and hit[0] == "dataset" else {}


def dataset_counts(catalog):
    """{gene: molecules} of the Dataset's published gene count table."""
    from cartoagent_lite import datasets as D
    try:
        return D.gene_counts(catalog.address, catalog.data, catalog.fetcher)
    except D.DatasetsError as e:
        raise PanelsError(str(e)) from None


def gene_rows(catalog, genes, row=None):
    """One dict of GENE_TABLE per asked gene, for one Dataset."""
    counts = dataset_counts(catalog)
    ranked = sorted(counts, key=lambda g: (-(counts[g] or 0), g))
    rank = {g: i + 1 for i, g in enumerate(ranked)}
    found = match_genes(genes, counts)
    row = row or {}
    N = row.get("N") if isinstance(row.get("N"), dict) else {}
    base = {"dataset": catalog.address.catalog_id, "platform": str(row.get("platform") or ""),
            "organism": str(row.get("organism") or ""), "disease": str(row.get("disease") or "").strip(),
            "n_genes": len(counts), "n_molecules": int(sum(c or 0 for c in counts.values()) or N.get("n_count") or 0)}
    out = []
    for g in genes:
        name = found[g]
        out.append(dict(base, gene=g, on_panel="yes" if name else "no", name_in_dataset=name or "",
                        molecules=int(counts[name] or 0) if name else 0, rank=rank[name] if name else ""))
    return out


def tile_source(catalog, file):
    """The link punkst or the Python reader opens for one gene tile file of a Catalog."""
    return catalog.link(file)


def read_points(catalog, names, box, work, binary, zoom=None, say=print):
    """{gene: (x, y, count) arrays} of the genes `names` (the Dataset's spellings) inside box = (xmin, ymin, xmax,
    ymax) in the Dataset's µm (None: the whole Sample), from the gene tile files that hold them. Each file is
    read once per box and zoom and kept in <work>/platform-panels/<dataset>/."""
    import numpy as np
    import pandas as pd
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import molecules as M
    from cartoagent_lite import pmtiles_read
    from cartoagent_lite import punkst_run as pr
    files = {}
    for g in names:
        try:
            _, f = catalog.gene_bin(g)
        except bf.BookmarkFileError as e:
            raise PanelsError(str(e)) from None
        files.setdefault(f, []).append(g)
    out = {g: (np.zeros(0), np.zeros(0), np.zeros(0)) for g in names}
    folder = Path(work) / "platform-panels" / catalog.address.catalog_id
    for f, gs in files.items():
        tag = "all" if box is None else "box_" + "_".join(f"{v:.1f}" for v in box)
        prefix = folder / f"{Path(f).stem}.{tag}.z{'max' if zoom is None else int(zoom)}"
        if not (Path(f"{prefix}.tsv").exists() and Path(f"{prefix}.done").exists()):
            say(f"reading {catalog.address.catalog_id} {Path(f).name}"
                + (" (whole Sample)" if box is None else f", box {', '.join(f'{v:g}' for v in box)}"))
            sys.stdout.flush()
            Path(f"{prefix}.done").unlink(missing_ok=True)
            try:
                M.export(binary, tile_source(catalog, f), prefix, box=box, zoom=zoom)
            except (pr.PunkstError, pmtiles_read.TilesError) as e:
                raise PanelsError(str(e)) from None
            Path(f"{prefix}.done").write_text("complete\n")
        df = pd.read_csv(f"{prefix}.tsv", sep="\t", dtype=str, keep_default_na=False)
        df.columns = [c.lstrip("#") for c in df.columns]
        if not {"x", "y", "gene"} <= set(df.columns):
            raise PanelsError(f"{Path(f).name} of {catalog.address.catalog_id} has no x, y and gene columns.")
        x, y = df["x"].to_numpy(float), df["y"].to_numpy(float)
        c = pd.to_numeric(df["count"], errors="coerce").fillna(1).to_numpy(float) if "count" in df else np.ones(len(x))
        gene = df["gene"].to_numpy(str)
        for g in gs:
            m = gene == g
            if box is not None:
                m &= (x >= box[0]) & (x <= box[2]) & (y >= box[1]) & (y <= box[3])
            out[g] = (x[m], y[m], c[m])
    return out


# ---------------------------------------------------------------- the spec

def load_spec(path):
    """The spec with every default filled in; PanelsError names what is wrong in one sentence."""
    from cartoagent_lite import miniyaml
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8")) if p.suffix == ".json" else miniyaml.loads_file(str(p))
    except OSError:
        raise PanelsError(f"The spec {path} was not found.") from None
    except (ValueError, miniyaml.YamlError) as e:
        raise PanelsError(f"The spec {path} is not read: {e}.") from None
    return normalize_spec(raw)


def _pair(v, what):
    try:
        a, b = (float(x) for x in v)
    except (TypeError, ValueError):
        raise PanelsError(f"{what} must be two numbers, such as [1500, 1000].") from None
    return [a, b]


def normalize_spec(raw):
    if not isinstance(raw, dict):
        raise PanelsError("The spec holds no settings (it must be a list of 'key: value').")
    known = {"tissue", "structure", "field_um", "um_per_px", "scalebar_um", "columns", "genes", "panels"}
    extra = sorted(set(raw) - known)
    if extra:
        raise PanelsError(f"The spec has a key this script does not know ({extra[0]}); the keys are "
                          f"{', '.join(sorted(known))}.")
    S = {"tissue": str(raw.get("tissue") or ""), "structure": str(raw.get("structure") or "")}
    S["field_um"] = _pair(raw.get("field_um"), "field_um (the width and height of every panel in tissue µm)")
    if min(S["field_um"]) <= 0:
        raise PanelsError("field_um must be above 0.")
    S["um_per_px"] = float(raw.get("um_per_px") or DEFAULTS["um_per_px"])
    S["columns"] = max(1, int(raw.get("columns") or DEFAULTS["columns"]))
    if S["um_per_px"] <= 0:
        raise PanelsError("um_per_px must be above 0.")
    w, h = (int(round(v / S["um_per_px"])) for v in S["field_um"])
    if w * h > MAX_PANEL_PIXELS or min(w, h) < 16:
        raise PanelsError(f"A panel would be {w} x {h} pixels; change field_um or um_per_px.")
    bar = raw.get("scalebar_um")
    S["scalebar_um"] = float(bar) if bar else nice_length(S["field_um"][0] * 0.25)
    genes = raw.get("genes") or []
    if not isinstance(genes, list) or not genes:
        raise PanelsError("The spec lists no genes.")
    if len(genes) > MAX_GENES:
        raise PanelsError(f"The spec lists {len(genes)} genes; a figure shows at most {MAX_GENES}, so that every "
                          "colour can be told apart: drop the weakest context gene or make two figures.")
    S["genes"] = []
    for i, g in enumerate(genes):
        g = {"gene": g} if isinstance(g, str) else dict(g or {})
        if not g.get("gene"):
            raise PanelsError(f"Gene {i + 1} of the spec has no name (gene: ...).")
        role = str(g.get("role") or "main")
        if role not in ROLES:
            raise PanelsError(f"The role of {g['gene']} must be one of {', '.join(ROLES)}, not {role}.")
        entry = {"gene": str(g["gene"]), "color": str(g.get("color") or COLOURS[i]).lower(),
                 "radius_um": float(g.get("radius_um") or DEFAULTS["radius_um"]),
                 "opacity": float(g["opacity"] if g.get("opacity") is not None else DEFAULTS["opacity"]),
                 "role": role, "marks": str(g.get("marks") or ""), "reference": str(g.get("reference") or "")}
        if not (len(entry["color"]) == 7 and entry["color"][0] == "#"):
            raise PanelsError(f"The colour of {entry['gene']} must be written as #rrggbb, not {entry['color']}.")
        if not 0 < entry["opacity"] <= 1 or entry["radius_um"] <= 0:
            raise PanelsError(f"{entry['gene']}: opacity must be above 0 and at most 1, radius_um above 0.")
        S["genes"].append(entry)
    names = [g["gene"].lower() for g in S["genes"]]
    cols = [g["color"] for g in S["genes"]]
    if len(set(names)) < len(names) or len(set(cols)) < len(cols):
        raise PanelsError("Each gene of the spec must be listed once and have a colour of its own.")
    panels = raw.get("panels") or []
    if not isinstance(panels, list) or not panels:
        raise PanelsError("The spec lists no panels.")
    S["panels"] = []
    for i, pn in enumerate(panels):
        pn = dict(pn or {})
        if not pn.get("dataset") or not pn.get("label"):
            raise PanelsError(f"Panel {i + 1} of the spec needs a label and a dataset.")
        if pn.get("center") is None:
            raise PanelsError(f"Panel '{pn['label']}' has no center: give the field's centre in the Dataset's µm.")
        S["panels"].append({"label": str(pn["label"]), "dataset": str(pn["dataset"]),
                            "center": _pair(pn["center"], f"The center of panel '{pn['label']}'"),
                            "rotate": float(pn.get("rotate") or 0), "flip": bool(pn.get("flip")),
                            "expansion": pn.get("expansion"), "relies_on": str(pn.get("relies_on") or ""),
                            "tag": safe_name(pn.get("tag") or pn["label"])})
    tags = [p["tag"] for p in S["panels"]]
    if len(set(tags)) < len(tags):
        raise PanelsError("Two panels of the spec have the same label; give each its own.")
    return S


def nice_length(span):
    """A round length (1, 2 or 5 times a power of ten) of at most `span`."""
    p = 10 ** math.floor(math.log10(span))
    return float(next(m * p for m in (5, 2, 1) if m * p <= span))


# ---------------------------------------------------------------- one panel

def field_box(center, field_um, expansion=1.0, rotate=0.0, margin_um=0.0):
    """(xmin, ymin, xmax, ymax) in the Dataset's µm that holds the field: field_um x the expansion factor around
    the centre, the bounding box of the turned field, plus a margin (tissue µm) for the dots at the edge."""
    w, h = (v * expansion for v in field_um)
    t = math.radians(rotate)
    hw = 0.5 * (abs(w * math.cos(t)) + abs(h * math.sin(t))) + margin_um * expansion
    hh = 0.5 * (abs(w * math.sin(t)) + abs(h * math.cos(t))) + margin_um * expansion
    return (center[0] - hw, center[1] - hh, center[0] + hw, center[1] + hh)


def to_pixels(x, y, center, size, um_per_px, expansion=1.0, rotate=0.0, flip=False):
    """Pixel positions (column, row; row 0 at the top) of points in the Dataset's µm. Unturned, x grows to the
    right and y downwards, as maps.py draws a box. `rotate` turns the picture counter-clockwise as seen; `flip`
    mirrors it left to right after the turn."""
    import numpy as np
    dx = (np.asarray(x, float) - center[0]) / expansion
    dy = (np.asarray(y, float) - center[1]) / expansion
    t = math.radians(rotate)
    sx = dx * math.cos(t) + dy * math.sin(t)
    sy = -dx * math.sin(t) + dy * math.cos(t)
    if flip:
        sx = -sx
    return size[0] / 2 + sx / um_per_px, size[1] / 2 + sy / um_per_px


def disc(radius_px):
    """The weights of one dot: 1 inside the radius, falling to 0 over one pixel at its edge."""
    import numpy as np
    k = int(math.ceil(radius_px + 0.5))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return np.clip(radius_px + 0.5 - np.hypot(yy, xx), 0.0, 1.0)


def coverage(counts, radius_px, opacity):
    """How much of each pixel the dots of one gene cover (0..1), for a grid of molecule counts per pixel: a dot
    of opacity a covers a x its weight, and dots on top of each other multiply what shows through,
    1 - prod(1 - a w) = 1 - exp(sum(count x log(1 - a w))). The sum is one convolution of the grid."""
    import numpy as np
    kern = np.log(np.maximum(1e-6, 1.0 - opacity * disc(radius_px)))
    k = kern.shape[0] // 2
    H, W = counts.shape
    shape = (H + 2 * k, W + 2 * k)
    f = np.fft.rfft2(counts, shape) * np.fft.rfft2(kern, shape)
    lt = np.fft.irfft2(f, shape)[k:k + H, k:k + W]
    return 1.0 - np.exp(np.minimum(lt, 0.0))


def render(points, genes, center, size, um_per_px, expansion=1.0, rotate=0.0, flip=False):
    """(RGB array of `size` (W, H), {gene: molecules inside the field}). points: {gene: (x, y, count)}; genes:
    the spec's gene entries that this Dataset has, each with `name` (the Dataset's spelling); the first is drawn
    on top. Black background."""
    import numpy as np
    W, H = size
    img = np.zeros((H, W, 3), dtype=np.float64)
    drawn = {}
    for g in reversed(genes):
        x, y, c = points.get(g["name"], (np.zeros(0),) * 3)
        px, py = to_pixels(x, y, center, size, um_per_px, expansion, rotate, flip)
        col, row = np.floor(px).astype(int), np.floor(py).astype(int)
        inside = (col >= 0) & (col < W) & (row >= 0) & (row < H)
        drawn[g["gene"]] = int(round(float(c[inside].sum())))
        r_px = g["radius_um"] / um_per_px
        k = int(math.ceil(r_px + 0.5))
        near = (col >= -k) & (col < W + k) & (row >= -k) & (row < H + k)
        grid = np.zeros((H + 2 * k, W + 2 * k), dtype=np.float64)
        np.add.at(grid, (row[near] + k, col[near] + k), c[near])
        cov = coverage(grid, r_px, g["opacity"])[k:k + H, k:k + W]
        rgb = np.array([int(g["color"][i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float64)
        img = img * (1.0 - cov[..., None]) + rgb * cov[..., None]
    return np.clip(np.rint(img), 0, 255).astype(np.uint8), drawn


class _Scale:
    """What maps.add_scalebar needs of a frame: the Dataset's units per pixel."""

    def __init__(self, scale):
        self.scale = scale


# ---------------------------------------------------------------- the figure

def assemble(spec, panels, out_png):
    """The grid: a line of text above each panel (its label; the genes it lacks, in grey), the panels with their
    scale bars, one legend row below. panels: [{"png", "label", "missing": [...], "note": str}]. No title and no
    caption are drawn. Returns (figure path, preview path)."""
    from PIL import Image, ImageDraw
    from cartoagent_lite import maps as M
    ims = [Image.open(p["png"]).convert("RGB") for p in panels]
    W, H = ims[0].size
    cols = min(spec["columns"], len(ims))
    rows = (len(ims) + cols - 1) // cols
    gap = max(6, W // 60)
    f_lab, _ = M._font(max(12, W // 36))
    f_note, _ = M._font(max(10, W // 48))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    def height(font):
        b = probe.textbbox((0, 0), "Ag", font=font)
        return int((b[3] - b[1]) * 1.45)

    hl, hn = height(f_lab), height(f_note)
    band = hl + (hn if any(p.get("note") for p in panels) else 0) + gap // 2
    FW = cols * W + (cols - 1) * gap
    legend = [(g["gene"], g["color"]) for g in spec["genes"]]
    sw = int(hl * 0.7)
    leg_h = hl + gap
    FH = rows * (band + H) + (rows - 1) * gap + gap + leg_h
    fig = Image.new("RGB", (FW, FH), "white")
    d = ImageDraw.Draw(fig)
    for k, (p, im) in enumerate(zip(panels, ims)):
        x, y = (k % cols) * (W + gap), (k // cols) * (band + H + gap)
        d.text((x, y), p["label"], fill="black", font=f_lab)
        if p.get("note"):
            d.text((x, y + hl), p["note"], fill="#666666", font=f_note)
        fig.paste(im, (x, y + band))
    x, y = 0, FH - leg_h
    for name, colour in legend:
        d.rectangle([x, y + (hl - sw) // 2, x + sw, y + (hl - sw) // 2 + sw], fill=colour, outline="black")
        d.text((x + sw + sw // 2, y), name, fill="black", font=f_lab)
        x += sw + sw // 2 + int(d.textlength(name, font=f_lab)) + 2 * sw
    Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    fig.save(out_png)
    preview = str(Path(out_png).with_name(Path(out_png).stem + "_preview.png"))
    pv = fig
    if fig.width > PREVIEW_WIDTH:
        pv = fig.resize((PREVIEW_WIDTH, round(fig.height * PREVIEW_WIDTH / fig.width)), Image.LANCZOS)
    pv.save(preview)
    return str(out_png), preview


def relies_on(panel, spec, present):
    """The added marker a panel relies on (step 3b): the one the spec names for it, else, when the panel has
    none of the main genes, the first added gene it has; '' otherwise."""
    if panel.get("relies_on"):
        return panel["relies_on"]
    mains = [g["gene"] for g in spec["genes"] if g["role"] == "main"]
    if mains and not any(present.get(g) for g in mains):
        return next((g["gene"] for g in spec["genes"] if g["role"] == "added" and present.get(g["gene"])), "")
    return ""


def caption_text(spec, done):
    """The caption, as Markdown. done: one dict per panel (label, dataset, address, expansion, missing, relies_on,
    drawn)."""
    w, h = spec["field_um"]
    L = ["# Caption", "",
         f"**{spec['structure'] or 'The same structure'}"
         f"{' (' + spec['tissue'] + ')' if spec['tissue'] else ''} in {len(done)} Datasets, one per technology.** "
         f"Every panel shows a field of {w:g} x {h:g} µm of tissue at {spec['um_per_px']:g} µm per pixel; the scale "
         f"bar is {spec['scalebar_um']:g} µm. Each dot is one molecule (on a platform that reports counts per "
         "spot, one spot with its count). A gene has the same colour, dot radius and opacity in every panel, so a "
         "panel with more molecules looks denser: that difference in depth is part of the comparison.", "", "Genes:"]
    for g in spec["genes"]:
        L.append(f"- **{g['gene']}** ({g['color']}, radius {g['radius_um']:g} µm, opacity {g['opacity']:g}; "
                 f"{g['role']})" + (f": {g['marks']}" if g["marks"] else "")
                 + (f" [{g['reference']}]" if g["reference"] else ""))
    L += ["", "Panels:"]
    for p in done:
        bits = [f"`{p['address']}`", f"centre {p['center'][0]:g}, {p['center'][1]:g} µm"]
        if p["rotate"] or p["flip"]:
            bits.append(f"turned {p['rotate']:g}°" + (", mirrored" if p["flip"] else ""))
        if p["expansion"] != 1:
            bits.append(f"expansion-corrected ({p['expansion']:g}x): the field is {w * p['expansion']:g} x "
                        f"{h * p['expansion']:g} in the Dataset's own coordinates")
        if p["missing"]:
            bits.append(f"not on its panel: {', '.join(p['missing'])}")
        if p["relies_on"]:
            bits.append(f"shows the structure through the added marker {p['relies_on']}")
        bits.append("molecules in the field: " + ", ".join(f"{g} {n}" for g, n in p["drawn"].items()))
        L.append(f"- **{p['label']}**: " + "; ".join(bits) + ".")
    L += ["", "Drawn from the Datasets' gene tiles (every molecule of the field), with no browser. The fields "
          "were chosen by eye to hold the same structure; they are not registered to each other.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- the three commands

def _reader(args):
    from cartoagent_lite import molecules as M
    return M.reader(args.work, args.punkst)


def run_draw(args, opener=open_dataset, binary=None):
    import numpy as np  # noqa: F401
    from PIL import Image
    from cartoagent_lite import maps as M
    spec = load_spec(args.spec)
    out_dir = Path(args.out_dir or Path(args.spec).resolve().parent)
    (out_dir / "out").mkdir(parents=True, exist_ok=True)
    only = {safe_name(t) for t in (args.only or []) if t.strip()}
    unknown = only - {p["tag"] for p in spec["panels"]}
    if unknown:
        raise PanelsError(f"--only names a panel the spec does not have ({sorted(unknown)[0]}); the panels are "
                          f"{', '.join(p['tag'] for p in spec['panels'])}.")
    if binary is None:
        binary = _reader(args)
    size = tuple(int(round(v / spec["um_per_px"])) for v in spec["field_um"])
    margin = max(g["radius_um"] for g in spec["genes"]) + spec["um_per_px"]
    done, cov_rows, figure_panels = [], [], []
    for pn in spec["panels"]:
        png = out_dir / "out" / f"{pn['tag']}.png"
        side = out_dir / "out" / f"{pn['tag']}.json"
        if only and pn["tag"] not in only and png.exists() and side.exists():
            info = json.loads(side.read_text())
        else:
            catalog = opener(pn["dataset"])
            row = index_row(catalog) if opener is open_dataset else {}
            counts = dataset_counts(catalog)
            found = match_genes([g["gene"] for g in spec["genes"]], counts)
            e, e_src = expansion_factor(catalog.address.catalog_id, row.get("platform"), pn["expansion"])
            have = [dict(g, name=found[g["gene"]]) for g in spec["genes"] if found[g["gene"]]]
            box = field_box(pn["center"], spec["field_um"], e, pn["rotate"], margin)
            pts = read_points(catalog, [g["name"] for g in have], box, args.work, binary) if have else {}
            img, drawn = render(pts, have, pn["center"], size, spec["um_per_px"], e, pn["rotate"], pn["flip"])
            Image.fromarray(img).save(png)
            M.add_scalebar(png, _Scale(spec["um_per_px"] * e), spec["scalebar_um"], expansion=e)
            present = {g: bool(n) for g, n in found.items()}
            info = {"label": pn["label"], "tag": pn["tag"], "dataset": catalog.address.catalog_id,
                    "address": catalog.address.address, "platform": str(row.get("platform") or ""),
                    "center": pn["center"], "rotate": pn["rotate"], "flip": pn["flip"], "expansion": e,
                    "expansion_source": e_src, "box_read": [round(v, 2) for v in box], "size_px": list(size),
                    "names": found, "molecules_in_dataset": {g: int(counts[n] or 0) if n else 0
                                                             for g, n in found.items()},
                    "missing": [g for g, n in found.items() if not n], "drawn": drawn,
                    "relies_on": relies_on(pn, spec, present), "png": str(png)}
            side.write_text(json.dumps(info, indent=1))
            print(f"panel {pn['tag']}: " + ", ".join(f"{g} {n}" for g, n in drawn.items())
                  + (f"; not on the panel: {', '.join(info['missing'])}" if info["missing"] else ""))
        done.append(info)
        note = []
        if info["missing"]:
            note.append("no " + ", ".join(info["missing"]) + " on this panel")
        figure_panels.append({"png": info["png"], "label": info["label"], "note": "; ".join(note)})
        for g in spec["genes"]:
            name = info["names"].get(g["gene"])
            cov_rows.append({"panel": info["label"], "dataset": info["dataset"], "gene": g["gene"], "role": g["role"],
                             "on_panel": "yes" if name else "no", "name_in_dataset": name or "",
                             "molecules_in_dataset": info["molecules_in_dataset"].get(g["gene"], 0),
                             "molecules_in_field": info["drawn"].get(g["gene"], 0),
                             "relies_on": "yes" if info["relies_on"] == g["gene"] else ""})
    fig, preview = assemble(spec, figure_panels, out_dir / "figure.png")
    _tsv(out_dir / "coverage.tsv", COVERAGE, cov_rows)
    (out_dir / "figure.caption.md").write_text(caption_text(spec, done), encoding="utf-8")
    settings = {"made_by": "cartoagent-lite platform_panels.py draw", "date": datetime.date.today().isoformat(),
                "spec": str(args.spec), "reader": "punkst" if binary else "Python", "max_genes": MAX_GENES,
                "defaults": DEFAULTS, "settings": spec, "panels": done}
    (out_dir / "settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
    for f in (fig, preview, out_dir / "coverage.tsv", out_dir / "figure.caption.md", out_dir / "settings.json"):
        print(f)
    return 0


def _tsv(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r[c]) for c in cols) + "\n")


def selection_text(tissue, rows_by_dataset, genes, table):
    L = [f"# Selection: {tissue or '<tissue>'}, the same structure in every platform", "",
         f"Started by platform_panels.py on {datetime.date.today().isoformat()}. The script wrote the tables; the "
         "choices and their reasons are for you to write. Lines in angle brackets are to be filled in.", "",
         "## Datasets considered", "",
         "| Dataset | Platform | Organism | Disease | Genes | Molecules | Expansion | Address |",
         "|---|---|---|---|---|---|---|---|"]
    for cat, row, e in rows_by_dataset:
        first = next(r for r in table if r["dataset"] == cat.address.catalog_id)
        L.append(f"| {first['dataset']} | {first['platform'] or '?'} | {first['organism'] or '?'} | "
                 f"{first['disease'] or '?'} | {first['n_genes']} | {first['n_molecules']} | {e:g} | "
                 f"`{cat.address.address}` |")
    L += ["", "## One Dataset per technology, and why", "",
          "| Technology | Dataset chosen | Others not used | Reason |", "|---|---|---|---|",
          "| <technology> | <dataset> | <datasets> | <same region, structure whole, normal sample ...> |", "",
          "## The structure", "", "<which structure, how large it is, and the reference it is known from>", "",
          "## Genes", "", "| Gene | Marks | Role (main, context, added) | Reference | Why it was chosen |",
          "|---|---|---|---|---|"]
    L += [f"| {g} | <structure> | <role> | <reference> | <reason> |" for g in genes]
    L += ["", "Molecules of each candidate gene per Dataset: `gene_table.tsv`. A gene that is not on a panel has "
          "no molecules there.", "", "## Fields", "",
          "| Panel | Centre (µm) | Turn, flip | What the field holds |", "|---|---|---|---|",
          "| <label> | <x, y> | <0, no> | <the structure, whole> |", "",
          "## Checks", "", "- <each section is the tissue its label says: top genes, overview>",
          "- <panels that lack a gene, and the added marker each relies on>", ""]
    return "\n".join(L)


def spec_text(tissue, rows_by_dataset, genes):
    from cartoagent_lite import miniyaml
    L = ["# Spec of platform_panels.py draw. Fill in the lines marked TODO, then run draw.",
         f"tissue: {miniyaml.dump(tissue or 'TODO').strip()}", "structure: TODO",
         "field_um: [1500, 1000]     # TODO: the largest instance of the structure fits whole",
         f"um_per_px: {DEFAULTS['um_per_px']:g}", f"columns: {DEFAULTS['columns']}", "genes:"]
    for g, c in zip(genes[:MAX_GENES], COLOURS):
        L += [f"  - gene: {g}", f"    color: \"{c}\"", f"    radius_um: {DEFAULTS['radius_um']:g}",
              f"    opacity: {DEFAULTS['opacity']:g}", "    role: main", "    marks: TODO", "    reference: TODO"]
    L.append("panels:")
    for cat, row, e in rows_by_dataset:
        L += [f"  - label: {miniyaml.dump(str(row.get('platform') or cat.address.catalog_id)).strip()}",
              f"    dataset: {cat.address.address}",
              "    center: [0, 0]          # TODO: the field's centre in this Dataset's µm (see overview)",
              "    rotate: 0", "    flip: false"]
        if e != 1:
            L.append(f"    expansion: {e:g}")
    return "\n".join(L) + "\n"


def run_genes(args, opener=open_dataset):
    genes = list(dict.fromkeys(g.strip() for g in args.genes.split(",") if g.strip()))
    if not genes:
        raise PanelsError("Give the candidate genes with --genes G1,G2.")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    table, per = [], []
    for ref in args.datasets:
        cat = opener(ref)
        row = index_row(cat) if opener is open_dataset else {}
        e, _ = expansion_factor(cat.address.catalog_id, row.get("platform"))
        table += gene_rows(cat, genes, row)
        per.append((cat, row, e))
    _tsv(out_dir / "gene_table.tsv", GENE_TABLE, table)
    width = max(len(r["dataset"]) for r in table)
    print(f"{'dataset':<{width}}  " + "  ".join(f"{g:>10}" for g in genes))
    for cat, _, _ in per:
        mine = {r["gene"]: r for r in table if r["dataset"] == cat.address.catalog_id}
        print(f"{cat.address.catalog_id:<{width}}  " + "  ".join(
            f"{(str(mine[g]['molecules']) if mine[g]['on_panel'] == 'yes' else 'not on it'):>10}" for g in genes))
    everywhere = [g for g in genes if all(r["on_panel"] == "yes" for r in table if r["gene"] == g)]
    print("on every panel: " + (", ".join(everywhere) or "none of the genes asked"))
    print(out_dir / "gene_table.tsv")
    for name, text in (("SELECTION.md", selection_text(args.tissue, per, genes, table)),
                       ("panels.yaml", spec_text(args.tissue, per, genes))):
        p = out_dir / name
        if p.exists():
            print(f"{p} is there already and was left as it is")
        else:
            p.write_text(text, encoding="utf-8")
            print(f"{p} (started; to be completed)")
    return 0


def run_overview(args, opener=open_dataset, binary=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from cartoagent_lite import pmtiles_read
    genes = list(dict.fromkeys(g.strip() for g in args.genes.split(",") if g.strip()))
    if not genes or len(genes) > MAX_GENES:
        raise PanelsError(f"Give 1 to {MAX_GENES} genes with --genes G1,G2.")
    cat = opener(args.dataset)
    found = match_genes(genes, dataset_counts(cat))
    have = [g for g in genes if found[g]]
    if not have:
        raise PanelsError(f"None of the genes {', '.join(genes)} is on the panel of this Dataset.")
    box = None
    if args.box:
        try:
            box = tuple(float(v) for v in args.box.replace(",", " ").split())
            assert len(box) == 4 and box[0] < box[2] and box[1] < box[3]
        except (ValueError, AssertionError):
            raise PanelsError("--box must be XMIN,YMIN,XMAX,YMAX in the Dataset's µm, with min < max.") from None
    zoom = args.zoom
    if zoom is None and box is None:
        try:
            arc = pmtiles_read.open_archive(tile_source(cat, cat.gene_bin(found[have[0]])[1]))
        except pmtiles_read.TilesError as e:
            raise PanelsError(str(e)) from None
        zoom = max(arc.min_zoom, arc.max_zoom - OVERVIEW_LEVELS_UP)
    if binary is None:
        binary = _reader(args)
    pts = read_points(cat, [found[g] for g in have], box, args.work, binary, zoom=zoom)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or f"{cat.address.catalog_id}.overview"
    xs = [pts[found[g]][0] for g in have]
    ys = [pts[found[g]][1] for g in have]
    if not sum(len(x) for x in xs):
        raise PanelsError("No molecule of these genes was read; give a box inside the tissue.")
    if box is None:
        import numpy as np
        ax_, ay_ = np.concatenate(xs), np.concatenate(ys)
        ext = (ax_.min(), ay_.min(), ax_.max(), ay_.max())
    else:
        ext = box
    if ext[2] - ext[0] < 1 or ext[3] - ext[1] < 1:        # a handful of molecules on one line
        ext = (ext[0] - 1, ext[1] - 1, ext[2] + 1, ext[3] + 1)
    w, h = ext[2] - ext[0], ext[3] - ext[1]
    side = 10.0
    fw, fh = (side, max(2.5, side * h / w)) if w >= h else (max(2.5, side * w / h), side)
    fig, ax = plt.subplots(figsize=(fw + 1.2, fh + 0.8), dpi=200)
    ax.set_facecolor("black")
    dot = args.dot if args.dot else max(0.05, min(4.0, 2.0e5 / max(1, sum(len(x) for x in xs))))
    for g, c, x, y in reversed(list(zip(have, COLOURS, xs, ys))):
        ax.scatter(x, y, s=dot, c=c, linewidths=0, label=f"{g} ({len(x)})", rasterized=True)
    ax.set_xlim(ext[0], ext[2])
    ax.set_ylim(ext[3], ext[1])            # y grows downwards, as maps.py draws a box
    ax.set_aspect("equal")
    ax.grid(color="#666666", linewidth=0.3)
    ax.tick_params(labelsize=6)
    ax.set_xlabel("x (µm, the Dataset's coordinates)", fontsize=7)
    ax.set_ylabel("y (µm)", fontsize=7)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=6, markerscale=max(1.0, (12 / dot) ** 0.5),
              frameon=True, facecolor="#444444", labelcolor="white")
    png = out_dir / f"{safe_name(name)}.png"
    fig.savefig(png, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    missing = [g for g in genes if not found[g]]
    what = "every molecule of the box" if zoom is None else \
        f"zoom level {zoom}, a thinned copy: for finding the field only, never for counts"
    (out_dir / f"{safe_name(name)}.md").write_text(
        f"Working picture of {cat.address.address}: {', '.join(have)} ({what}). Axes in the Dataset's µm, y "
        "downwards." + (f" Not on the panel: {', '.join(missing)}." if missing else "") + "\n", encoding="utf-8")
    print(f"{png}  ({what})" + (f"; not on the panel: {', '.join(missing)}" if missing else ""))
    return 0


def _parser():
    p = argparse.ArgumentParser(description="The same structure in every platform at one magnification, with the "
                                            "same few genes: a gene table, working overviews and the panel figure.")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(s, out):
        s.add_argument("--out-dir", default=out, help=f"where the results are written (default: {out})")
        s.add_argument("--work", default="work", help="working folder: punkst and the molecules read are kept "
                       "there (default: work)")
        s.add_argument("--punkst", help="the punkst program (default: $CARTOAGENT_PUNKST, an earlier download, "
                       "PATH, else a download; where none can run the molecules are read with Python)")

    g = sub.add_parser("genes", help="which candidate genes each Dataset has, and how many molecules")
    g.add_argument("--datasets", nargs="+", required=True, metavar="ADDRESS",
                   help="the Datasets, each by the s3:// address of its catalog.yaml")
    g.add_argument("--genes", required=True, help="candidate genes, comma-separated")
    g.add_argument("--tissue", default="", help="the tissue, for the first lines of SELECTION.md and panels.yaml")
    common(g, "results/cross-platform")
    o = sub.add_parser("overview", help="a working picture of a few genes, to find the field")
    o.add_argument("--dataset", required=True, metavar="ADDRESS")
    o.add_argument("--genes", required=True, help=f"1 to {MAX_GENES} genes, comma-separated")
    o.add_argument("--box", help="XMIN,YMIN,XMAX,YMAX in the Dataset's µm: every molecule of the box "
                   "(default: the whole Sample, thinned)")
    o.add_argument("--zoom", type=int, help=f"the tile zoom level to read (default: the deepest for a box; "
                   f"{OVERVIEW_LEVELS_UP} levels above it for a whole Sample)")
    o.add_argument("--dot", type=float, help="dot size in points² (default: from the number of molecules)")
    o.add_argument("--name", help="file name of the picture (default: <dataset id>.overview)")
    common(o, "results/cross-platform/overview")
    d = sub.add_parser("draw", help="the panels, the grid figure, the coverage table and the caption")
    d.add_argument("--spec", required=True, help="panels.yaml (see --help of this script for its keys)")
    d.add_argument("--only", action="append", metavar="LABEL", help="draw again only the panel with this label "
                   "(give the option once per panel); the others are kept")
    d.add_argument("--out-dir", help="where the results are written (default: the folder of the spec)")
    d.add_argument("--work", default="work", help="working folder (default: work)")
    d.add_argument("--punkst", help="the punkst program (as for the other commands)")
    return p


def main(argv=None):
    """The script: exit 0 done, 2 a stop (one sentence on stderr after 'error: ')."""
    args = _parser().parse_args(argv)
    try:
        import numpy  # noqa: F401
        import pandas  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        print(f"error: This script needs numpy, pandas, matplotlib and Pillow ({e}); install them with pip.",
              file=sys.stderr)
        return 2
    from cartoagent_lite import bookmark_file as bf
    from cartoagent_lite import cartostore
    from cartoagent_lite import dotplot as dp
    from cartoagent_lite import maps as M
    from cartoagent_lite import punkst_run as pr
    try:
        return {"genes": run_genes, "overview": run_overview, "draw": run_draw}[args.cmd](args)
    except bf.FetchError as e:
        msg = dp._fetch_sentence(e)
    except bf.SeveralSamples:
        msg = "This Catalog holds several Samples; give the address of one Sample's catalog.yaml."
    except (PanelsError, cartostore.StoreError, bf.BookmarkFileError, pr.PunkstError, M.MapsError) as e:
        msg = str(e)
    sys.stdout.flush()
    print(f"error: {msg}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(
        main, {"genes": "Candidate genes in each Dataset", "overview": "Working picture of a few genes",
               "draw": "The same structure in every platform", None: "Cross-platform panels"}))
