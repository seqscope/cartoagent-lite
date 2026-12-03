# Provenance: authored for cartoagent-lite 2026-12-03 (the per-region sums of punkst v0.1.6 in tests). Transform:
#   author. Offline.
"""Shared by the route tests (not a test itself): a stand-in for punkst v0.1.6 whose `tiles2rois` computes the
sums from the molecules themselves, so that a test can compare the route of one tiles2rois call with the route of
the molecule table on the same molecules, with no punkst and no network.

`stand_in(folder, base)` writes the stand-in. `tiles2rois --help` lists `--roi-top-rank` (punkst_run.has_v016);
every other call goes to `base`, another stand-in (tests/regions_toy.py's, or a test's own), so that
`export-pmtiles` and the version checks answer as before. A `tiles2rois` run writes the files punkst v0.1.6 writes
(<out>.tsv, .json, .factor_counts.tsv, .gene_factor_counts.tsv; cartoagent_lite.roi_sums.read reads them) for the
regions of --geojson (named by the property --geojson-id-prop), the models of --pmtiles-factor-prefix, the union
with --roi-pool-id and the genes of --feature-dict. The molecules come from the table FAKE_PUNKST_SOURCE when that
is set (the layout of punkst's molecule table), else from the --pmtiles file read with Python; which are inside a
region is decided by pmtiles_read.inside_rois (punkst tiles2rois' rule: a 0.01 µm grid, the outline included,
holes left out) and the sums by roi_sums.from_table (punkst's definitions). Each run is added to FAKE_PUNKST_LOG
when that is set."""

import os
import stat
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)

STAND_IN = r'''#!{python}
"""A stand-in for punkst v0.1.6: tiles2rois computed from the molecules; everything else goes to {base!r}."""
import json, os, sys
args = sys.argv[1:]
if args[:1] != ["tiles2rois"]:
    os.execv({base!r}, [{base!r}] + args)
if "--help" in args:
    print("  --roi-top-rank : x\n  --roi-max-rank : x\n  --roi-pool-id : x\n  --feature-dict : x\n  --pmtiles-zoom : x")
    sys.exit(0)
sys.path.insert(0, {repo!r})
import numpy as np
from cartoagent_lite import molecules as M
from cartoagent_lite import pmtiles_read as T
from cartoagent_lite import region_counts as rc
from cartoagent_lite import roi_sums as rs
log = os.environ.get("FAKE_PUNKST_LOG")
if log:
    with open(log, "a") as fh:
        fh.write(" ".join(args) + "\n")


def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default


def opts(name):
    if name not in args:
        return []
    out = []
    for a in args[args.index(name) + 1:]:
        if a.startswith("--"):
            break
        out.append(a)
    return out


out = opt("--out")
idp = opt("--geojson-id-prop", "title")
doc = json.load(open(opt("--geojson")))
prefixes = opts("--pmtiles-factor-prefix")
pool = opt("--roi-pool-id")
keep = set(open(opt("--feature-dict")).read().split()) if opt("--feature-dict") else None
regions = []
for f in doc["features"]:
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    regions.append((str(f["properties"][idp]), polys, [[np.array(r, dtype=float) for r in p] for p in polys]))
src = os.environ.get("FAKE_PUNKST_SOURCE")
if src:
    every = rc.read_export(src)
else:
    whole = out + ".fake-molecules"
    allp = {"type": "Feature", "properties": {},
            "geometry": {"type": "MultiPolygon", "coordinates": [p for _, polys, _ in regions for p in polys]}}
    with open(whole + ".geojson", "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [allp]}, fh)
    M.export(None, opt("--pmtiles"), whole, roi_file=whole + ".geojson", rule="rois")
    every = rc.read_export(whole + ".tsv") if os.path.getsize(whole + ".tsv") else None
if every is not None and keep is not None:
    every = every[every["gene"].astype(str).isin(keep)]
x = every["x"].to_numpy() if every is not None else np.zeros(0)
y = every["y"].to_numpy() if every is not None else np.zeros(0)
tables = {}
if pool:
    mask = np.zeros(len(x), dtype=bool)
    for _, _, polys in regions:
        mask |= T.inside_rois(x, y, polys)
    tables[pool] = every[mask] if every is not None else None
else:
    for name, _, polys in regions:
        tables[name] = every[T.inside_rois(x, y, polys)] if every is not None else None
import pandas as pd
cols = ["gene", "count"]
for name in tables:
    if tables[name] is None:
        tables[name] = pd.DataFrame({c: [] for c in cols + [f"{p}_K1" for p in prefixes]})
s = rs.from_table(tables, {p: p for p in prefixes})
names = sorted({g for d in s.genes.values() for g in d})
idx = {g: i for i, g in enumerate(names)}
with open(out + ".json", "w") as fh:
    json.dump({"dictionary": idx, "n_features": len(names), "n_rois": len(tables)}, fh)
with open(out + ".tsv", "w") as fh:
    for name in tables:
        d = {g: c for g, c in s.genes.get(name, {}).items() if c > 0}
        toks = [f"{idx[g]} {int(round(c))}" for g, c in sorted(d.items(), key=lambda kv: idx[kv[0]])]
        fh.write("\t".join([name, "0.0000", "0.0000", str(len(d)), str(int(round(sum(d.values()))))] + toks) + "\n")
fac = s.factors.copy()
fac["factor_id"] = [("." if k < 0 else str(int(k))) for k in fac["K"]]
fac.rename(columns={"roi": "roi_id"})[["roi_id", "model", "factor_id", "hard_count", "soft_mass", "total_count",
                                       "unassigned_count", "p1_mass"]].to_csv(out + ".factor_counts.tsv", sep="\t",
                                                                              index=False)
gf = s.gene_factors.copy()
gf["factor_id"] = gf["K"].astype(int).astype(str)
gf.rename(columns={"roi": "roi_id"})[["roi_id", "model", "factor_id", "gene", "hard_count", "soft_mass",
                                      "p1_mass"]].to_csv(out + ".gene_factor_counts.tsv", sep="\t", index=False)
'''


def stand_in(folder, base):
    """Write the stand-in for punkst v0.1.6 into folder (its own file name `punkst`, so give a folder of its own)
    and return its path; `base` is the stand-in every call other than tiles2rois goes to."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "punkst")
    with open(path, "w") as fh:
        fh.write(STAND_IN.replace("{python}", sys.executable).replace("{repo!r}", repr(REPO_ROOT))
                 .replace("{base!r}", repr(os.path.abspath(base))))
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path
