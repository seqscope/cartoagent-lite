# Provenance: authored for cartoagent-lite 2026-12-02 (a Python reader for machines on which punkst cannot run).
#   Transform: author. See PROVENANCE.tsv.
"""molecules — read the molecules of a region with punkst, or with Python when no working punkst can be had.

The scripts that only need the molecules of a small region (roi_annotate, conditional, composition, crosstab,
marker_shares, coloc, axis_profile, region_names) call two functions:

    binary = reader(work, given)             # the punkst to use, or None: read with Python
    export(binary, src, out_prefix, roi_file=... | box=...)      # writes <out_prefix>.tsv

`reader` looks for punkst as cartoagent_lite.punkst_run says (the path given, $CARTOAGENT_PUNKST, an earlier
download, PATH, a download of the release build) and checks it. It gives None, with one line that says why, when
none is found and none can be downloaded for this machine, or when the one found cannot be used (it does not run,
or it is older than the oldest release the scripts accept). A path given with --punkst that is not a program is a
stop, not a reason to read with Python. Inside cartoagent (punkst_run.ALLOW_DOWNLOAD is False) there is no Python
reading: the stop is the one cartoagent has always had.

With None, `export` writes the same table with cartoagent_lite.pmtiles_read.molecule_table: the same columns (in
another order) and the same molecules, cut by punkst's own rule for a region's outline. It is slower (about
25,000 molecules a second), so it is for regions, not for a whole Dataset. Scripts that need
punkst to draw a map or to run a test (maps, overlay, regions, region_de, sample_de, dotplot --rois) stop without
punkst, as before.

The second half holds the pure steps on a molecule table that composition, crosstab and pseudobulk share (cartoagent
imports them too):
- masks (`parse_masks`, `restrict`): keep the molecules whose top label K1 in a layer is one of the labels named
  (--mask), or leave those out (--mask-not). A molecule without a label (K1 = -1) fails --mask and passes
  --mask-not. The mask is always by top label, also when the table is then summed with probabilities;
- parts (`parse_by`, `split`): cut every region by a property of the molecule, one block of rows per region and part.
  No molecule is dropped (those without a value are the part NA), so the parts add up to the region;
- several regions as one (`pool_regions`; `in_several` for a table read by the union of the regions): a molecule in
  overlapping regions once (the default) or once per region (--count-overlaps), and how many such molecules there are;
- holes (`outside_holes`): the molecules inside a hole of a region, which a molecule table still holds because it is
  cut by the outer outline only, found by the inside rule of `punkst tiles2rois`.
Errors are MoleculesError, one sentence.
"""

from pathlib import Path

from cartoagent_lite import punkst_run as pr

SLOWER = "Reading the molecules with Python, which is slower than punkst"
PART_COLS = ("region", "by", "part")   # the columns that hold region and part apart in a table made with --by
MAX_PARTS = 50           # a column with more values than this needs cut points (a guard, not a value of the analysis)
NO_PART = "NA"           # the part of the molecules without a value; always the last
IN_CELL, GENE = "in_cell", "gene"      # --by names that are not columns read from the file
MISSING_TEXT = ("", "NA", "nan", "None", "<NA>")   # texts of a column that mean 'no value'


class MoleculesError(pr.PunkstError):
    """The Python reader could not read or write; str(e) is the sentence."""


def _print(msg):
    print(msg, flush=True)


def reader(work, given=None, subcommands=("export-pmtiles",), note=_print):
    """The punkst to read the molecules with (a path), or None when they are read with Python. One line through
    `note` says that Python is used and why. PunkstError: the path given (or a variable) is not a program; or,
    inside cartoagent, the stop that punkst is missing."""
    found = pr.find(given, work)                 # a wrong path given is a stop that names the fix
    try:
        return pr.require(found or pr.ensure(work, given, note=note), tuple(subcommands))
    except pr.PunkstError as e:
        if not pr.ALLOW_DOWNLOAD:
            raise
        note(f"{SLOWER}: {why(e)}")
        return None


def why(error):
    """The reason of the one line: punkst_run's stop sentence, without its first words when it starts with them."""
    text = " ".join(str(error).split())
    start = pr._NEEDS + "; "
    if text.startswith(start):
        text = "no punkst was found, and " + text[len(start):]
    return text if text.endswith(".") else text + "."


def export(binary, src, out_prefix, roi_file=None, box=None, log=None, zoom=None, coord_digits=None,
           prob_digits=None, rule="export"):
    """Write the molecules of the point PMTiles `src` inside an ROI file (regions without holes; several are
    their union) or a box (xmin, ymin, xmax, ymax in µm) to <out_prefix>.tsv. binary: the punkst to run
    (punkst_run.export_pmtiles), or None to read with Python. rule="rois" (Python only, with roi_file; holes are
    read): the molecules `punkst tiles2rois` counts, for the scripts that sum per region (roi_sums). Returns
    str(out_prefix)."""
    if binary:
        return pr.export_pmtiles(binary, src, out_prefix, roi_file=roi_file, box=box, log=log, zoom=zoom,
                                 coord_digits=coord_digits, prob_digits=prob_digits)
    if roi_file is not None and box is not None:
        raise ValueError("export: give an ROI file or a box, not both")
    try:
        from cartoagent_lite import pmtiles_read
    except ImportError as e:
        raise MoleculesError(f"Reading the molecules with Python needs the package numpy ({e}).") from None
    Path(out_prefix).parent.mkdir(parents=True, exist_ok=True)
    try:
        res = pmtiles_read.molecule_table(src, f"{out_prefix}.tsv", roi_file=roi_file, zoom=zoom,
                                          boxes=None if box is None else [box], rule=rule)
    except pmtiles_read.TilesError as e:
        raise MoleculesError(str(e)) from None
    if log:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"# Python reader: {res['rows']} molecules of {src} from {res['tiles']} tiles at zoom "
                     f"{res['zoom']} -> {out_prefix}.tsv\n")
    return str(out_prefix)


# ---------------------------------------------------------------- masks

def parse_masks(keep=(), drop=(), names=("--mask", "--mask-not")):
    """[(layer, {K}, True)] of the `keep` texts 'LAYER:K,K', then [(layer, {K}, False)] of the `drop` texts.
    names: the two options, for the error (axis_profile.parse_masks reads the text)."""
    from cartoagent_lite import axis_profile as AP
    out = []
    for specs, flag, what in ((keep, True, names[0]), (drop, False, names[1])):
        try:
            out += [(lay, ks, flag) for lay, ks in AP.parse_masks(specs or [], what)]
        except AP.AxisProfileError as e:
            raise MoleculesError(str(e)) from None
    return out


def mask_text(layer, ks, keep):
    """'--mask LAYER:K,K' or '--mask-not LAYER:K,K', the K in order."""
    return f"{'--mask' if keep else '--mask-not'} {layer}:{','.join(str(k) for k in sorted(ks))}"


def restrict(df, masks):
    """(the rows of a molecule table that pass every mask, {step: molecules}). masks: parse_masks(...). Steps: 'read',
    then 'mask LAYER:K,K' / 'mask-not LAYER:K,K' in order; molecules = the sum of `count` after the step."""
    import numpy as np
    attrs = dict(df.attrs)
    count = df["count"].to_numpy(dtype=float)
    ok = np.ones(len(df), dtype=bool)
    steps = {"read": float(count.sum())}
    for layer, ks, keep in masks:
        if f"{layer}_K1" not in df.columns:
            raise MoleculesError(f"molecule table has no columns for layer '{layer}'")
        hit = np.isin(df[f"{layer}_K1"].to_numpy(), sorted(ks))
        ok &= hit if keep else ~hit
        steps[mask_text(layer, ks, keep).lstrip("-")] = float(count[ok].sum())
    if masks:
        df = df[ok].reset_index(drop=True)
        df.attrs = attrs
    return df, steps


# ---------------------------------------------------------------- parts of a region

def parse_by(text):
    """'COLUMN' or 'COLUMN:CUT,CUT' -> (column, [cut points]); (None, []) for None."""
    if text is None or not str(text).strip():
        return None, []
    column, sep, rest = str(text).strip().partition(":")
    column = column.strip()
    if not column:
        raise MoleculesError(f"--by needs COLUMN or COLUMN:CUT,CUT, got '{text}'")
    if not sep:
        return column, []
    try:
        cuts = [float(c) for c in rest.split(",")]
    except ValueError:
        cuts = []
    if not cuts or any(c != c or c in (float("inf"), float("-inf")) for c in cuts) or \
            any(b <= a for a, b in zip(cuts, cuts[1:])):
        raise MoleculesError(f"--by {column}:...: cut points are increasing numbers separated by commas, got '{rest}'")
    return column, cuts


def _text(v):
    """A value as a part names it: whole numbers without decimals."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if isinstance(v, str) or f != f:
        return str(v)
    return str(int(f)) if f.is_integer() else f"{f:g}"


def cut_names(cuts):
    """The parts of cut points c1 < .. < cn: '<c1', 'c1..c2', .., '>=cn' (each holds its lower end)."""
    c = [_text(v) for v in cuts]
    return [f"<{c[0]}"] + [f"{a}..{b}" for a, b in zip(c, c[1:])] + [f">={c[-1]}"]


def part_name(column, part, cut=False):
    """A part as the `roi` of its rows names it, after the region: 'COLUMN=part', or for cut points 'COLUMN<0',
    'COLUMN 0..5' and 'COLUMN>=5'."""
    if cut and part != NO_PART:
        return f"{column} {part}" if ".." in part else f"{column}{part}"
    return f"{column}={part}"


def _number(text):
    try:
        v = float(text)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def part_order(parts, cuts=(), order=None):
    """The part names in the order they are written: cut points from low to high; else the names of `order` first,
    then the others as numbers when all of them are numbers, else as text; NA last."""
    parts = list(dict.fromkeys(parts))
    first = cut_names(cuts) if len(cuts) else [str(o) for o in (order or [])]
    lead = [p for p in first if p in parts]
    rest = [p for p in parts if p not in lead and p != NO_PART]
    numbers = [_number(p) for p in rest]
    if set(rest) <= {"yes", "no"}:
        rest = sorted(rest, reverse=True)       # in_cell: yes, then no
    else:
        rest = [p for _, p in sorted(zip(numbers, rest))] if None not in numbers else sorted(rest)
    return lead + rest + ([NO_PART] if NO_PART in parts else [])


def _values(df, column):
    """(code per row, [value text]) of a column without cut points; code -1 = no value."""
    import numpy as np
    import pandas as pd
    if column == IN_CELL:
        from cartoagent_lite import composition as C
        inside = C.in_cell(df)
        if not inside.any():
            raise MoleculesError("--by in_cell: the molecules of this Sample carry no cell ids; keep molecules of "
                                 "cell clusters with --mask CELLMODEL-cell:K,K")
        return np.where(inside, 0, 1), ["yes", "no"]
    if column not in df.columns:
        raise MoleculesError(f"--by {column}: the molecule table has no such column")
    codes, uniq = pd.factorize(df[column])
    text = [str(v) if isinstance(v, (bool, np.bool_)) else _text(v) for v in uniq]
    names = [t for t in dict.fromkeys(text) if t not in MISSING_TEXT]
    if len(names) > MAX_PARTS and column != GENE:
        cuts = "0,5" if all(_number(t) is not None for t in names) else None
        raise MoleculesError(f"--by {column} has {len(names):,} different values: "
                             + (f"give cut points, e.g. --by {column}:{cuts}" if cuts else
                                f"it can split a region into at most {MAX_PARTS} parts"))
    at = {t: i for i, t in enumerate(names)}
    lut = np.array([at.get(t, -1) for t in text] + [-1], dtype=np.int64)
    return lut[codes], names


def _cut(df, column, cuts):
    """(code per row, cut_names) of a measured column; code -1 = no value."""
    import numpy as np
    import pandas as pd
    if column in (IN_CELL, GENE):
        raise MoleculesError(f"--by {column}:...: the column holds no numbers")
    if column not in df.columns:
        raise MoleculesError(f"--by {column}: the molecule table has no such column")
    col = df[column]
    if not pd.api.types.is_numeric_dtype(col):
        codes, uniq = pd.factorize(col)
        num = pd.to_numeric(pd.Series(uniq, dtype=object), errors="coerce").to_numpy(dtype=float)
        if any(x != x and str(u) not in MISSING_TEXT for x, u in zip(num, uniq)):
            raise MoleculesError(f"--by {column}:...: the column holds no numbers")
        x = np.append(num, np.nan)[codes]
    else:
        x = col.to_numpy(dtype=float, na_value=np.nan)
    code = np.searchsorted(np.asarray(cuts, dtype=float), x, side="right")     # a value at a cut: the upper part
    return np.where(np.isnan(x), -1, code), cut_names(cuts)


def split(df, column, cuts=(), order=None):
    """(table, parts, empty): every region of a molecule table cut into parts by a property of the molecule. `roi`
    becomes '<region> <part_name>' and the rows are sorted (stable) by region in order of appearance, then part.
    parts = {roi: (region, column, part)} in that order; empty = the names of the parts asked for (cut points, or
    the values of `order`, such as the genes of --genes) that hold no molecule of a region. column: 'in_cell' (yes /
    no: the molecule has a cell id), 'gene', or a column of the table; cuts: parse_by's."""
    import numpy as np
    import pandas as pd
    attrs = dict(df.attrs)
    code, names = _cut(df, column, cuts) if len(cuts) else _values(df, column)
    seen = np.bincount(code + 1, minlength=len(names) + 1)
    have = [n for i, n in enumerate(names) if seen[i + 1]] + ([NO_PART] if seen[0] else [])
    wanted = cut_names(cuts) if len(cuts) else [str(o) for o in (order or [])]
    listed = part_order(have + wanted, cuts, order)
    rank = {n: i for i, n in enumerate(listed)}
    lut = np.array([rank.get(NO_PART, -1)] + [rank.get(n, -1) for n in names], dtype=np.int64)
    rcode, regions = pd.factorize(df["roi"])
    full = rcode.astype(np.int64) * len(listed) + lut[code + 1]
    count = np.bincount(full, minlength=len(regions) * len(listed))
    parts, empty, cats = {}, [], []
    new = np.full(len(count), -1, dtype=np.int64)
    for i in range(len(count)):
        region, part = str(regions[i // len(listed)]), listed[i % len(listed)]
        roi = f"{region} {part_name(column, part, bool(len(cuts)))}"
        if not count[i]:
            if part in wanted:
                empty.append(roi)
            continue
        new[i] = len(cats)
        cats.append(roi)
        parts[roi] = (region, column, part)
    full = new[full]
    at = np.argsort(full, kind="stable")
    out = df.iloc[at].reset_index(drop=True)
    out["roi"] = pd.Categorical.from_codes(full[at], cats)
    out.attrs = attrs
    return out, parts, empty


def merge_parts(tables, cuts=(), order=None):
    """One {roi: (region, column, part)} of the `parts` of several tables (Samples), in the order a table made from
    all of their molecules would have."""
    every = {}
    for p in tables:
        every.update(p)
    regions = list(dict.fromkeys(v[0] for v in every.values()))
    rank = {p: i for i, p in enumerate(part_order([v[2] for v in every.values()], cuts, order))}
    return dict(sorted(every.items(), key=lambda kv: (regions.index(kv[1][0]), rank[kv[1][2]])))


def add_parts(table, parts):
    """A result table with the columns region, by and part at its end, looked up by `roi`; unchanged when `parts` is
    empty."""
    if not parts:
        return table
    table = table.copy()
    for i, c in enumerate(PART_COLS):
        table[c] = [parts[str(r)][i] for r in table["roi"]]
    return table


# ---------------------------------------------------------------- several regions as one

COUNT_OVERLAPS = "--count-overlaps"
COUNT_OVERLAPS_NEEDS = "says how a molecule in several regions is counted when regions are put together"
MOLECULE_KEY = ["x", "y", "gene"]      # what tells that two rows of different regions are the same molecule


def pool_regions(df, name, per_region=False):
    """(table, rows left out, molecules in more than one region): the regions of a molecule table as one region `name`.
    A table holds a molecule once per region it lies in. By default it is kept once (the row of the first region);
    per_region: once per region, as the table has it. A row of another region is the same molecule when x, y and gene
    are equal; repeats within one region are different molecules (the n-th of them is matched to the n-th of another
    region). Molecules are the sum of `count`. Without an overlap both ways give the same rows, in the same order."""
    if df.empty or df["roi"].nunique() < 2:
        return df.assign(roi=name), 0, 0.0
    key = df[MOLECULE_KEY].copy()
    key["_n"] = key.groupby([df["roi"].astype(str)] + [key[c] for c in MOLECULE_KEY], sort=False,
                            observed=True).cumcount()
    again = key.duplicated(keep="first").to_numpy()
    shared = 0.0
    if again.any():
        shared = float(df["count"].to_numpy(dtype=float)[key.duplicated(keep=False).to_numpy() & ~again].sum())
    if per_region:
        return df.assign(roi=name), 0, shared
    out = df[~again].assign(roi=name).reset_index(drop=True)
    out.attrs.update(df.attrs)
    return out, int(again.sum()), shared


def in_several(x, y, regions):
    """Boolean array: True for a molecule that lies in more than one of the regions [[[outer ring, hole, ..], ..], ..],
    by the inside rule of `punkst tiles2rois`. Only the points in the boxes of two regions are tested."""
    import numpy as np
    from cartoagent_lite import pmtiles_read as pt
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    regions = [[[np.asarray(r, dtype=float)[:, :2] for r in poly] for poly in polys] for polys in regions]
    boxed = []
    for polys in regions:
        pts = np.concatenate([poly[0] for poly in polys])
        (x0, y0), (x1, y1) = pts.min(axis=0), pts.max(axis=0)
        boxed.append((x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
    many = np.sum(boxed, axis=0) > 1 if boxed else np.zeros(len(x), dtype=bool)
    hits = np.zeros(len(x), dtype=np.int32)
    for polys, box in zip(regions, boxed):
        at = np.flatnonzero(box & many)
        if len(at):
            hits[at] += pt.inside_rois(x[at], y[at], polys)
    return hits > 1


def overlap_text(option, what, per_region):
    """The sentence of a run that put overlapping regions together: `what` lies in more than one of them, and how it was
    counted. option: the option the user gave (--pool, --pool-samples); what: a number of molecules, or words such as
    'an area of 120 µm²'."""
    if isinstance(what, str):
        what, one = f"{what} lies", "a molecule there"
    else:
        what, one = f"{what:,.0f} {'molecule lies' if what == 1 else 'molecules lie'}", "such a molecule"
    how = (f"is counted once in every region that holds it ({COUNT_OVERLAPS})" if per_region else
           f"is counted once ({COUNT_OVERLAPS} counts it once in every region that holds it)")
    return f"{option}: {what} in more than one region; {one} {how}"


# ---------------------------------------------------------------- holes

def outside_holes(x, y, polygons):
    """Boolean array: False for a molecule that `punkst tiles2rois` leaves out because it lies in a hole of the region.
    polygons: [[outer ring, hole, ..]], rings as (n, 2) arrays. Only the points in the box of a hole are tested
    (pmtiles_read.inside_rois: a 0.01 µm grid, the outline of a hole is inside the region)."""
    import numpy as np
    from cartoagent_lite import pmtiles_read as pt
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    out = np.ones(len(x), dtype=bool)
    rings = [[np.asarray(r, dtype=float)[:, :2] for r in poly] for poly in polygons]
    near = np.zeros(len(x), dtype=bool)
    for poly in rings:
        for hole in poly[1:]:
            near |= ((x >= hole[:, 0].min()) & (x <= hole[:, 0].max()) & (y >= hole[:, 1].min())
                     & (y <= hole[:, 1].max()))
    at = np.flatnonzero(near)
    if len(at):
        inside = pt.inside_rois(x[at], y[at], rings)
        within_outer = pt.inside_rois(x[at], y[at], [poly[:1] for poly in rings])
        out[at] = inside | ~within_outer
    return out
