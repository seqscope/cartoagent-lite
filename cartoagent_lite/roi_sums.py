# Provenance: authored for cartoagent-lite 2026-12-02 (per-region sums in one punkst call). Transform: author.
#   See PROVENANCE.tsv.
"""roi_sums — the molecules inside regions, summed by gene and by factor in one punkst call.

`punkst tiles2rois` (punkst v0.1.6) reads a Dataset's molecule file over https, only the tiles the regions need,
and writes the sums itself: no molecule table is downloaded to Python. One call serves every region of an ROI file
and several pixel models at once. `sums` runs it and returns a `Sums`:

- `genes`: per region the count of each gene ({region: {gene: count}});
- `factors`: one row per region, model and factor: roi, model, K, hard_count (molecules whose most probable factor
  is K), soft_mass (count x probability over a molecule's three most probable factors), p1_mass (count x the top
  probability, for the molecules whose most probable factor is K), total_count (all molecules of the region) and
  unassigned_count (molecules without a label of the model);
- `gene_factors`: the same three sums per region, model, factor and gene.

Which molecules are inside a region is punkst's decision, and it is the reference: the corners of a region and the
molecules are placed on a 0.01 µm grid, a molecule on the outline is inside, a molecule in a hole is outside, and a
molecule inside two regions counts in both (with `pool`, once in their union).

Three routes, chosen by `route`:
- `tiles2rois`: a punkst v0.1.6 or newer was found;
- `python`: no punkst can run on this machine. The molecules are read with Python (cartoagent_lite.pmtiles_read,
  rule "rois": the same inside rule) and summed here, so the sums are the same molecules;
- `molecules`: the punkst found is v0.1.5. The caller reads the molecule table with `punkst export-pmtiles` as
  before and says so in one line; a few molecules on a region's outline can then differ.

What tiles2rois cannot give stays on the molecule table: two layers on the same molecules (crosstab), the cluster
of a molecule's cell, label groups, and anything that needs positions. Needs numpy and pandas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from cartoagent_lite import punkst_run as pr

FACTOR_COLS = ["roi", "model", "K", "hard_count", "soft_mass", "p1_mass", "total_count", "unassigned_count"]
GENE_FACTOR_COLS = ["roi", "model", "K", "gene", "hard_count", "soft_mass", "p1_mass"]
ROUTES = ("tiles2rois", "python", "molecules")
OLD_PUNKST_LINE = ("The punkst found is v0.1.5, which cannot sum per region in one call: the molecules are read "
                   "first (slower), and a few molecules on a region's outline can be counted differently; punkst "
                   "v0.1.6 or newer removes both.")
INSIDE_RULE = ("inside a region as punkst tiles2rois decides it: corners and molecules on a 0.01 µm grid, the "
               "outline included, holes left out")


class SumsError(ValueError):
    """A stop of the region sums; str(e) is the sentence."""


@dataclass
class Sums:
    """The sums of `sums` (module doc). regions: the region names in the order asked for; route: how they were
    made; files: punkst's files, or the molecule tables read with Python."""
    regions: list
    genes: dict
    factors: pd.DataFrame
    gene_factors: pd.DataFrame
    route: str = "tiles2rois"
    files: dict = field(default_factory=dict)

    def total(self, region):
        return float(sum(self.genes.get(region, {}).values()))

    def gene_table(self, region, model, value="hard_count", n_labels=None):
        """Genes by labels of one region and model: gene, '0' .. 'n-1' (floats), the genes that have a molecule in
        the region, sorted (a gene with no labelled molecule is a row of zeros). value: hard_count, soft_mass or
        p1_mass. n = n_labels, widened to the largest label seen."""
        g = self.gene_factors
        g = g[(g["roi"] == region) & (g["model"] == model) & (g["K"] >= 0)]
        genes = sorted(k for k, v in self.genes.get(region, {}).items() if v > 0)
        n = max(int(n_labels or 0), int(g["K"].max()) + 1 if len(g) else 0)
        mat = np.zeros((len(genes), n))
        at = {name: i for i, name in enumerate(genes)}
        gi = g["gene"].map(at)
        ok = gi.notna().to_numpy()
        np.add.at(mat, (gi[ok].to_numpy(dtype=int), g["K"].to_numpy(dtype=int)[ok]), g[value].to_numpy(float)[ok])
        t = pd.DataFrame(mat, columns=[str(c) for c in range(n)])
        t.insert(0, "gene", genes)
        return t


def route(binary):
    """'tiles2rois' (a punkst v0.1.6 or newer), 'python' (binary None: no punkst can run) or 'molecules' (a
    punkst v0.1.5: the caller reads the molecule table as before)."""
    if not binary:
        return "python"
    return "tiles2rois" if pr.has_v016(binary, "tiles2rois") else "molecules"


# ---------------------------------------------------------------- the region file

def _closed(ring):
    r = [[float(p[0]), float(p[1])] for p in ring]
    if r and r[0] != r[-1]:
        r.append(list(r[0]))
    return r


def region_file(features, path):
    """Write [(title, GeoJSON feature)] as a FeatureCollection for punkst tiles2rois: the title in the property
    `title`, every polygon with its holes, rings closed. SumsError for a ring of fewer than three corners."""
    feats = []
    for title, f in features:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        polys = [[_closed(r) for r in poly] for poly in polys]
        if any(len(r) < 4 for poly in polys for r in poly):
            raise SumsError(f"Region {title} has an outline of fewer than three corners.")
        feats.append({"type": "Feature", "properties": {"title": str(title)},
                      "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps({"type": "FeatureCollection", "features": feats}) + "\n", encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------- punkst's files

def read(prefix, models=None, regions=None):
    """The Sums of the files `punkst tiles2rois` wrote at <prefix>. models: {decode id: model name} to rename the
    models (default: punkst's names). regions: the region names in order (default: the order of punkst's file).
    The row of the molecules without a label (punkst's factor id '.') is K = -1 in `factors`."""
    prefix, models = str(prefix), dict(models or {})
    try:
        meta = json.loads(Path(f"{prefix}.json").read_text(encoding="utf-8"))
        names = [g for g, _ in sorted(meta["dictionary"].items(), key=lambda kv: kv[1])]
        genes, seen = {}, []
        with open(f"{prefix}.tsv", encoding="utf-8") as fh:
            for line in fh:
                p = line.rstrip("\n").split("\t")
                if len(p) < 5:
                    continue
                d = {}
                for tok in p[5:]:
                    i, c = tok.split(" ")
                    d[names[int(i)]] = float(c)
                genes[p[0]] = d
                seen.append(p[0])
    except (OSError, ValueError, KeyError, IndexError) as e:
        raise SumsError(f"punkst's region sums at {prefix} could not be read ({e}).") from None
    fac = _table(f"{prefix}.factor_counts.tsv", FACTOR_COLS, models)
    gf = _table(f"{prefix}.gene_factor_counts.tsv", GENE_FACTOR_COLS, models)
    order = [r for r in (regions or seen)]
    for r in order:
        genes.setdefault(r, {})
    return Sums(order, genes, fac, gf, "tiles2rois", {"prefix": prefix})


def _table(path, cols, models):
    if not Path(path).is_file():
        return pd.DataFrame(columns=cols)
    try:
        t = pd.read_csv(path, sep="\t", dtype={"roi_id": str, "model": str, "factor_id": str, "gene": str},
                        keep_default_na=False)
        t = t.rename(columns={"roi_id": "roi", "factor_id": "K"})
        t["K"] = np.where(t["K"] == ".", "-1", t["K"]).astype(int)
        t["model"] = t["model"].map(lambda m: models.get(m, m))
        for c in cols:
            if c not in ("roi", "model", "K", "gene"):
                t[c] = t[c].astype(float)
        return t[cols].reset_index(drop=True)
    except (OSError, ValueError, KeyError) as e:
        raise SumsError(f"punkst's table {path} could not be read ({e}).") from None


# ---------------------------------------------------------------- the same sums from a molecule table

def from_table(tables, models, max_rank=pr.ROI_MAX_RANK):
    """The Sums of molecule tables: {region: DataFrame with gene, count and per model <id>_K1 <id>_P1 ..}, for
    models {column prefix: model name}. The same definitions as punkst's (module doc)."""
    genes, fac, gf = {}, [], []
    for region, df in tables.items():
        cnt = df["count"].to_numpy(dtype=float) if len(df) else np.zeros(0)
        gname = df["gene"].astype(str).to_numpy() if len(df) else np.zeros(0, dtype=object)
        uniq, gi = np.unique(gname, return_inverse=True)
        genes[region] = dict(zip(uniq.tolist(), np.bincount(gi, weights=cnt, minlength=len(uniq)).tolist()))
        total = float(cnt.sum())
        for prefix, model in models.items():
            if not len(df):
                continue
            k1 = df[f"{prefix}_K1"].to_numpy().astype(np.int64)
            n = int(max([k1.max()] + [df[f"{prefix}_K{i}"].to_numpy().max() for i in range(2, max_rank + 1)
                                      if f"{prefix}_K{i}" in df.columns])) + 1
            n = max(n, 1)
            ok1 = k1 >= 0
            p1 = df[f"{prefix}_P1"].to_numpy(dtype=float) if f"{prefix}_P1" in df.columns else ok1.astype(float)
            size = len(uniq) * n
            hard = np.bincount(gi[ok1] * n + k1[ok1], weights=cnt[ok1], minlength=size)
            p1m = np.bincount(gi[ok1] * n + k1[ok1], weights=(cnt * p1)[ok1], minlength=size)
            soft = np.zeros(size)
            for i in range(1, max_rank + 1):
                if f"{prefix}_K{i}" not in df.columns:
                    break
                k = df[f"{prefix}_K{i}"].to_numpy().astype(np.int64)
                p = df[f"{prefix}_P{i}"].to_numpy(dtype=float) if f"{prefix}_P{i}" in df.columns else p1
                ok = (k >= 0) & (p > 0)
                soft += np.bincount(gi[ok] * n + k[ok], weights=(cnt * p)[ok], minlength=size)
            hard, p1m, soft = (a.reshape(len(uniq), n) for a in (hard, p1m, soft))
            un = float(cnt[~ok1].sum())
            keep = np.flatnonzero((hard.sum(0) > 0) | (soft.sum(0) > 0))
            fac.append(pd.DataFrame({"roi": region, "model": model, "K": keep, "hard_count": hard.sum(0)[keep],
                                     "soft_mass": soft.sum(0)[keep], "p1_mass": p1m.sum(0)[keep],
                                     "total_count": total, "unassigned_count": un}))
            fac.append(pd.DataFrame({"roi": [region], "model": [model], "K": [-1], "hard_count": [un],
                                     "soft_mass": [0.0], "p1_mass": [0.0], "total_count": [total],
                                     "unassigned_count": [un]}))
            gg, kk = np.nonzero((hard > 0) | (soft > 0))
            gf.append(pd.DataFrame({"roi": region, "model": model, "K": kk, "gene": uniq[gg],
                                    "hard_count": hard[gg, kk], "soft_mass": soft[gg, kk], "p1_mass": p1m[gg, kk]}))
    return Sums(list(tables), genes,
                pd.concat(fac, ignore_index=True)[FACTOR_COLS] if fac else pd.DataFrame(columns=FACTOR_COLS),
                pd.concat(gf, ignore_index=True)[GENE_FACTOR_COLS] if gf else pd.DataFrame(columns=GENE_FACTOR_COLS),
                "python")


# ---------------------------------------------------------------- one call for a script

def sums(binary, src, regions, decodes, n_factors, work_prefix, pool_id=None, genes=None, threads=4, log=None,
         say=None):
    """The Sums of regions [(name, [(title, feature)])] (one or more outlines each; names unique) over the molecule
    file `src` for the models `decodes` {model name: decode id} with `n_factors` {model name: number of factors}.
    pool_id: one region of that name, the union of all of them. genes: count only these genes. work_prefix: where
    punkst's files (or the Python reader's tables) are kept, <work_prefix>.rois.geojson and so on.
    binary: a punkst v0.1.6 or newer, or None to read with Python by the same inside rule. SumsError when
    `binary` is a punkst v0.1.5 (ask `route` first)."""
    how = route(binary)
    if how == "molecules":
        raise SumsError(pr.v016_sentence(binary, "tiles2rois"))
    names = [n for n, _ in regions]
    feats = []
    for name, fs in regions:
        polys = []
        for _title, f in fs:
            g = f["geometry"]
            polys += [g["coordinates"]] if g["type"] == "Polygon" else list(g["coordinates"])
        feats.append((name, {"geometry": {"type": "MultiPolygon", "coordinates": polys}}))
    geo = region_file(feats, f"{work_prefix}.rois.geojson")
    models = list(decodes)
    order = [pool_id] if pool_id else names
    if how == "tiles2rois":
        feat_file = None
        if genes:
            feat_file = f"{work_prefix}.genes.txt"
            Path(feat_file).write_text("\n".join(genes) + "\n", encoding="utf-8")
        if say:
            say(f"summing {len(names)} region(s) with punkst tiles2rois from {src}")
        for ext in (".tsv", ".json", ".factor_counts.tsv", ".gene_factor_counts.tsv"):
            Path(f"{work_prefix}{ext}").unlink(missing_ok=True)
        pr.run(binary, pr.tiles2rois_args(src, geo, work_prefix, [decodes[m] for m in models],
                                          [n_factors[m] for m in models], pool_id=pool_id, features=feat_file,
                                          threads=threads), log=log)
        return read(work_prefix, {decodes[m]: m for m in models}, order)
    from cartoagent_lite import molecules as M
    from cartoagent_lite import region_counts as rc
    from cartoagent_lite.tables import read_header
    cols = ["gene", "count"]
    tables, files = {}, {}
    parts = [(pool_id, feats)] if pool_id else [(n, [(n, f)]) for n, f in feats]
    for i, (name, fs) in enumerate(parts, 1):
        stem = f"{work_prefix}.region{i}"
        one = region_file(fs, f"{stem}.geojson")
        if say:
            say(f"reading the molecules of {name} with Python from {src}")
        M.export(None, src, stem, roi_file=one, log=log, rule="rois")
        path = f"{stem}.tsv"
        hdr = [rc.RENAME.get(h, h) for h in read_header(path)]
        want = cols + [f"{decodes[m]}_{s}{i}" for m in models for i in range(1, pr.ROI_MAX_RANK + 1) for s in "KP"]
        miss = [m for m in models if f"{decodes[m]}_K1" not in hdr]
        if miss:
            raise SumsError(f"The molecule file has no labels of {', '.join(miss)}.")
        df = rc.read_export(path, [c for c in want if c in hdr])
        if genes:
            df = df[df["gene"].astype(str).isin(set(genes))]
        tables[name] = df
        files[name] = path
    out = from_table(tables, {decodes[m]: m for m in models})
    out.regions, out.files = order, files
    return out
