# Provenance: moved 2026-11-29 from cartoagent/molecules.py (read_table -> read_export, label_shares, _export_sum,
#   export_label_shares, check_export_labels) and cartoagent/summaries.py (the hard-count part of pseudobulk and
#   slots -> counts) (cartoagent, Apache-2.0) at c6a0d46de81908530b2244cc23dc1ce94d5c6cb2.
#   label_column and region_tables are new (no cache, no Dataset object). See PROVENANCE.tsv.
"""region_counts — the molecules inside ROIs, read with punkst from a deployed Dataset, counted by gene and label.

`region_tables` gives one gene-by-label table (gene, 0 .. n-1) per region, each molecule counted once for its top
label; a gene whose molecules in the region carry no label stays as a row of zeros. The sums come from one `punkst
tiles2rois` call for all regions (cartoagent_lite.roi_sums; punkst v0.1.6 or newer), which downloads no molecule
table and decides which molecules are inside. Without punkst the molecules are read with Python by the same rule.
With a punkst v0.1.5 it writes one GeoJSON file per region, runs `punkst export-pmtiles` for it and counts the
table (`counts`). Either way it checks that the model's label column came back filled (`check_export_labels`: the
same check, stop and option on every route).

`checked_sums` is the one helper of the scripts that sum per region (composition.py, marker_shares.py,
roi_annotate.py, conditional.py): roi_sums.sums and the label check. `route_text` gives the words of the one line
each script prints to say how the molecules were counted. Needs numpy and pandas.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from cartoagent_lite.regions import RegionsError, _quiet
from cartoagent_lite.tables import read_header, read_tsv

RENAME = {"X": "x", "Y": "y", "feature": "gene", "Feature": "gene",   # tool header -> table column
          "ct": "count"}                                              # the count as punkst names it in its tiles
GENES_ALL_WARN = 0.95       # labelled share below this: a note
GENES_ALL_FAIL = 0.50       # labelled share below this: a stop (unless allowed)
LABEL_MIN_UNLABELLED = 10   # an export with fewer unlabelled molecules than this is never flagged
PUNKST_DROP = ("a punkst older than v0.1.5 writes a label column empty for whole tiles; update punkst to v0.1.5 or "
               "newer")


def header(names):
    """The column names of a molecule table as the scripts use them (RENAME); `ct` keeps its name in a table that
    also has `count`, so that no name is given twice."""
    names = list(names)
    return [c if c == "ct" and "count" in names else RENAME.get(c, c) for c in names]


def read_export(path, columns=None):
    """Read a molecule table (punkst's, or one kept from pmpoint) by header name, normalizing X/Y/feature/Feature -> x/y/gene
    and ct -> count (the count of a Dataset whose tiles punkst wrote). columns: normalized
    names to keep (missing ones raise RegionsError). Label columns (*_K1..K3) are int16 with -1 where empty."""
    hdr = read_header(path)
    norm = header(hdr)
    no_cell = columns is not None and "cell_id" in columns and "cell_id" not in norm
    if no_cell:
        columns = [c for c in columns if c != "cell_id"]
    if columns is not None:
        missing = [c for c in columns if c not in norm]
        if missing:
            raise RegionsError(f"{path}: missing columns {missing}; has {norm}")
    dtype = {}
    for raw, c in zip(hdr, norm):
        if columns is not None and c not in columns:
            continue
        if c in ("x", "y"):
            dtype[raw] = "float64"
        elif c in ("gene", "cell_id"):
            dtype[raw] = "category"
        elif c == "count":
            dtype[raw] = "int32"
        elif c.endswith(("_K1", "_K2", "_K3")) or c in ("K1", "K2", "K3"):
            # empty for unlabelled molecules AND for every molecule of a tile punkst dropped the column of
            dtype[raw] = "float32"
        elif c.endswith(("_P1", "_P2", "_P3")) or c in ("P1", "P2", "P3"):
            dtype[raw] = "float32"
    use = None if columns is None else [h for h, c in zip(hdr, norm) if c in columns]
    # low_memory=True: chunked parsing (a whole-Sample export is large); dtypes are explicit so chunking is safe
    df = read_tsv(path, usecols=use, dtype=dtype, low_memory=True)
    df = df.rename(columns=dict(zip(hdr, norm)))
    for c in df.columns:
        if c.endswith(("_K1", "_K2", "_K3")) or c in ("K1", "K2", "K3"):
            df[c] = df[c].fillna(-1).astype("int16")
    if no_cell:
        df["cell_id"] = pd.Categorical.from_codes(np.full(len(df), -1, dtype=np.int8), ["UNASSIGNED"])
    return df


def label_column(catalog, model):
    """The column of the model's top label in a genes_all export: `<decode id>_K1` (the Catalog entry's
    decode_id, else the model id)."""
    entry = catalog.factor(model) if hasattr(catalog, "factor") else catalog
    return f"{entry.get('decode_id') or entry.get('id') or model}_K1"


def counts(table, label_col, n_labels=None, note=_quiet):
    """Genes by labels of a molecule table (columns gene, count, label_col): each molecule counted once, for its
    top label (molecules with no label, -1, count nowhere). Every gene of the table is a row (a gene with no
    labelled molecule is a row of zeros); genes sorted; columns gene, '0' .. 'n-1' (floats). n = n_labels, widened
    to the largest label seen (with a note)."""
    if label_col not in table.columns:
        raise RegionsError(f"the molecule table has no column {label_col}")
    k = table[label_col].to_numpy().astype(np.int64)
    kmax = int(k.max()) if len(k) else -1
    n = int(n_labels or 0)
    if kmax >= n:
        if n_labels:
            note("%s: label %d >= n_labels %d; widening", label_col, kmax, n)
        n = kmax + 1
    cnt = table["count"].to_numpy(dtype=float) if "count" in table.columns else np.ones(len(table))
    genes = table["gene"].astype(str).to_numpy()
    uniq, gi = np.unique(genes, return_inverse=True)
    mat = np.zeros(len(uniq) * n)
    w = np.where(k >= 0, cnt, 0.0)
    k = np.where(w > 0, k, -1)
    ok = k >= 0
    mat += np.bincount(gi[ok] * n + k[ok], weights=w[ok], minlength=len(uniq) * n)
    t = pd.DataFrame(mat.reshape(len(uniq), n), columns=[str(c) for c in range(n)])
    t.insert(0, "gene", uniq)
    return t


def label_shares(df, decode_ids, prefix=""):
    """{decode id: (labelled molecules, molecules)} of a table read with read_export (molecules = sum of `count`;
    labelled: K1 >= 0, i.e. non-empty). Columns are `<prefix><decode id>_K1`."""
    cnt = df["count"].to_numpy(dtype=float) if "count" in df.columns else np.ones(len(df))
    tot = float(cnt.sum())
    return {i: (float(cnt[df[f"{prefix}{i}_K1"].to_numpy() >= 0].sum()), tot)
            for i in decode_ids if f"{prefix}{i}_K1" in df.columns}


def export_sum(prefix, decode_ids=None):
    """(molecule count, {decode id: labelled count}) of one export file <prefix>.tsv, for every decode column or
    only `decode_ids`. A 0-byte export (nothing in the region) is (0, {})."""
    path = f"{prefix}.tsv"
    if Path(path).stat().st_size == 0:
        return 0.0, {}
    raw = read_header(path)
    hdr = header(raw)
    dec = [h[:-3] for h in hdr if h.endswith("_K1") and (decode_ids is None or h[:-3] in set(decode_ids))]
    cols = ["count"] + [f"{d}_K1" for d in dec]
    df = read_tsv(path, usecols=[r for r, h in zip(raw, hdr) if h in cols], dtype="float64")
    df = df.rename(columns=dict(zip(raw, hdr)))
    cnt = df["count"].to_numpy()
    return float(cnt.sum()), {d: float(cnt[df[f"{d}_K1"].to_numpy() >= 0].sum()) for d in dec}


def export_label_shares(prefix, decode_ids, side=True):
    """label_shares of an export file (<prefix>.tsv), kept next to it in <prefix>.labels.json (side=True) and read
    once per file version."""
    path, sidef = Path(f"{prefix}.tsv"), Path(f"{prefix}.labels.json")
    st = path.stat()
    stamp = [st.st_size, st.st_mtime_ns]
    try:
        cached = json.loads(sidef.read_text()) if side and sidef.exists() else {}
    except (OSError, ValueError):
        cached = {}
    have = cached.get("shares", {}) if cached.get("stamp") == stamp else {}
    need = [i for i in decode_ids if i not in have]
    if need:
        tot, lab = export_sum(prefix, need)
        have.update({i: [lab[i], tot] for i in lab})
        if side:
            sidef.write_text(json.dumps({"stamp": stamp, "shares": have}) + "\n")
    return {i: tuple(have[i]) for i in decode_ids if i in have}


def label_check(shares):
    """({decode id: labelled share or None}, {id: share below GENES_ALL_WARN}, {id: share below GENES_ALL_FAIL}) of
    label shares ({decode id: (labelled, molecules)}). Raw PMTiles tiles are labelled on about 99.9% of their
    molecules, so a low share means that the punkst that read them is older than v0.1.5. An export with fewer than
    LABEL_MIN_UNLABELLED unlabelled molecules is never flagged."""
    out, low = {}, {}
    for i, (lab, tot) in shares.items():
        out[i] = round(lab / tot, 6) if tot > 0 else None
        if tot > 0 and tot - lab >= LABEL_MIN_UNLABELLED and out[i] < GENES_ALL_WARN:
            low[i] = out[i]
    return out, low, {i: f for i, f in low.items() if f < GENES_ALL_FAIL}


def _where(source):
    """'region NAME' as it is; a file by its name."""
    s = str(source)
    return s if s.startswith("region ") else Path(s).name


def check_export_labels(shares, source, allow=False, note=_quiet, option=None):
    """Act on the label shares of the molecules read for one region (or one export file): below GENES_ALL_FAIL a
    stop (RegionsError) unless allow, below GENES_ALL_WARN a note (with allow, the note says the run went on).
    The same check, stop and note on every route: the molecule table and the sums of `punkst tiles2rois` (or of
    the Python reader) give the same shares. source: 'region NAME' or the file read. option: the script's option
    that sets allow (named in the stop). Returns {decode id: labelled share}."""
    out, low, bad = label_check(shares)
    if not low:
        return out
    lst = ", ".join(f"{i} {f:.1%}" for i, f in low.items())
    if bad and not allow:
        raise RegionsError(f"Most molecules read from {_where(source)} have no label of the model (labelled: "
                           f"{lst}). Either a punkst older than v0.1.5 read them (it writes a label column empty "
                           "for whole tiles; update punkst to v0.1.5 or newer), or the model gave no label to most "
                           "molecules there" + (f"; {option} goes on anyway (say so in the report)" if option else "")
                           + ".")
    note("only %s of the molecules in %s carry a label (expected about 99.9%%; %s)%s", lst, source, PUNKST_DROP,
         f"; going on because of {option or 'the option given'}" if bad else "")
    return out


def sums_label_shares(sums, region, decodes):
    """{decode id: (labelled molecules, molecules)} of one region of a roi_sums.Sums, for decodes {model: decode
    id}: the shares label_shares gives for the molecule table of the region."""
    f = sums.factors[sums.factors["roi"] == region]
    out = {}
    for m, d in decodes.items():
        g = f[f["model"] == m]
        if len(g):
            tot, un = float(g["total_count"].iloc[0]), float(g["unassigned_count"].iloc[0])
            out[d] = (tot - un, tot)
    return out


def sums_label_counts(sums, models):
    """{region: {model: (labelled molecules, molecules)}} of a roi_sums.Sums: what the label check sees."""
    return {r: sums_label_shares(sums, r, {m: m for m in models}) for r in sums.regions}


def sums_labelled(sums, models):
    """{region: {model: labelled share or None}} of a roi_sums.Sums (the share of the region's molecules that carry
    a label of the model; None for a region without molecules)."""
    out = {}
    for r, sh in sums_label_counts(sums, models).items():
        out[r] = {m: (round(sh[m][0] / sh[m][1], 6) if m in sh and sh[m][1] > 0 else None) for m in models}
    return out


def partial_lines(label_counts, option="--allow-partial-labels"):
    """Lines for a settings file: the regions and models that the label check would have stopped on and that the
    run kept because of `option`. label_counts: {region: {model: (labelled molecules, molecules)}}; the rule is
    label_check's (fewer than half labelled, and at least LABEL_MIN_UNLABELLED molecules without a label), so a
    small region the check never flags gets no line."""
    out = []
    for r, d in label_counts.items():
        shares, _low, bad = label_check({m: tuple(v) for m, v in d.items() if v is not None})
        out += [f"labels: only {shares[m]:.1%} of the molecules of region {r} carry a label of {m}; the run went on "
                f"because of {option}" for m in bad]
    return out


# ---------------------------------------------------------------- how the molecules inside regions are counted

TABLE_RULE = ("inside a region: corners and molecules on a 0.1 µm grid, the outline included, the outer outline "
              "only (the molecules inside a hole are counted too)")


def route_text(how, reason=None, inside=None):
    """The words for the route a script counted the molecules inside regions by (printed as one line and kept in
    its settings file). how: 'tiles2rois' (one punkst tiles2rois call, punkst v0.1.6 or newer), 'python' (no
    punkst: the molecules read with Python and summed by the same inside rule), 'molecules' (the molecule table of
    each region, read with punkst export-pmtiles) or 'python-table' (the same table read with Python). reason: why
    this route, added at the end. inside: the inside rule, when the script decides it itself."""
    from cartoagent_lite import roi_sums as rs
    text = {"tiles2rois": "one punkst tiles2rois call (punkst v0.1.6 or newer); " + (inside or rs.INSIDE_RULE),
            "python": "molecules read with Python (no punkst could run), summed by the rule of punkst tiles2rois; "
                      + (inside or rs.INSIDE_RULE),
            "molecules": "the molecule table, read with punkst export-pmtiles (" + (inside or TABLE_RULE)
                         + ")",
            "python-table": "the molecule table, read with Python (" + (inside or TABLE_RULE) + ")"
            }[how]
    return text + (f"; {reason}" if reason else "")


def checked_sums(binary, src, plan, decodes, n_factors, prefix, pool_id=None, genes=None, check=True, allow=False,
                 option=None, note=_quiet, log=None, say=None, threads=4, work=None, fields=None):
    """roi_sums.sums of a region plan ([(region name, [(title, feature)])]) over the molecule file `src` for the
    models `decodes` {model name: decode id} with `n_factors` {model name: factors}, then the label check of every
    region (check_export_labels: the check, stop and option of the molecule table's route). The one helper of the
    scripts that sum per region: region_sums (a Catalog), roi_annotate.py and conditional.py (the registry).
    check=False: no label check. genes: sum only these genes (the label check then sees only their molecules; a
    script that checks labels sums every gene). work: the working folder, where a weighted ROI cache saved by
    cache_roi.py for the same molecule file, outlines and models is read in place of `src` (roi_sums.sums; the
    label check is the same). fields: {feature_field, count_field} of the molecule file where the Catalog names
    them. RegionsError for a stop of the sums (a punkst v0.1.5: ask
    roi_sums.route first) and for a failed read of the Python reader (no punkst)."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import roi_sums as rs
    Path(prefix).parent.mkdir(parents=True, exist_ok=True)
    try:
        s = rs.sums(binary, src, plan, dict(decodes), dict(n_factors), prefix, pool_id=pool_id, genes=genes,
                    log=log, say=say, threads=threads, work=work, fields=fields)
    except (rs.SumsError, M.MoleculesError) as e:
        raise RegionsError(str(e)) from None
    if check and decodes:
        for region in s.regions:
            check_export_labels(sums_label_shares(s, region, decodes), f"region {region}", allow=allow, note=note,
                                option=option)
    return s


# ---------------------------------------------------------------- regions

def read_roi_features(path):
    """[(title, feature dict)] of an ROI file (a CartoScope ROI file, a list of them, a Feature, a FeatureCollection
    or a bare geometry), through bookmark_file's reader (titles as CartoScope reads them)."""
    from cartoagent_lite import bookmark_file as bf
    p = Path(path)
    if not p.is_file():
        raise RegionsError(f"ROI file {path} was not found.")
    rois = bf.read_rois([{"file": str(p.resolve())}], p.resolve().parent)
    return [(r.title, {"type": "Feature", "properties": {"title": r.title, "name": r.title, "color": r.color},
                       "geometry": {"type": "MultiPolygon", "coordinates": r.coordinates}}) for r in rois]


def _safe(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s)) or "roi"


def _region_file(features, path):
    """A FeatureCollection of the features (exterior rings only, nudged so punkst accepts them) at path."""
    from cartoagent_lite import regions as R
    feats = []
    for title, f in features:
        rings = R.tool_rings(f["geometry"], title)
        feats.append({"type": "Feature", "properties": {"title": title},
                      "geometry": {"type": "MultiPolygon", "coordinates": R._coords(rings)}})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps({"type": "FeatureCollection", "features": feats}) + "\n")
    return str(path)


def plan_regions(roi_files, pool=True):
    """[(region name, [(title, feature)])]: pooled, one region with every ROI of every file; else one region per
    ROI. Two ROIs with one title are refused (each region is named by its title)."""
    feats = []
    for f in roi_files:
        feats += read_roi_features(f)
    titles = [t for t, _ in feats]
    dup = sorted({t for t in titles if titles.count(t) > 1})
    if dup:
        raise RegionsError(f"Two ROIs are titled {dup[0]} in the ROI files given; give each region its own title.")
    if not feats:
        raise RegionsError("The ROI files given hold no ROI.")
    if pool:
        return [("pooled", feats)]
    return [(t, [(t, f)]) for t, f in feats]


def _n_factors(catalog, model):
    """The number of factors of a model, as punkst needs it: the Catalog entry's n_factors, else the number in the
    model id, else the length of the model's colour table (composition.layer_of)."""
    from cartoagent_lite import datasets as D
    n = catalog.factor(model).get("n_factors")
    if not (isinstance(n, int) and not isinstance(n, bool) and n > 0):
        n = D.k_from_id(str(model))
    if not n:
        from cartoagent_lite import composition as C
        n = C.layer_of(catalog, model).n_labels
    if not n:
        raise RegionsError(f"The Catalog does not say how many factors model {model} has, so its sums per region "
                           "cannot be read.")
    return int(n)


def molecule_fields(catalog, models):
    """{feature_field, count_field} of the molecule file as the Catalog entries of `models` name them
    (pmtiles_feature_field, pmtiles_count_field), or None when none does: punkst then finds the usual names
    itself. RegionsError when two models name different fields, since they are read from one molecule file."""
    from cartoagent_lite import roi_cache
    found = [roi_cache.catalog_fields(catalog.factor(m)) for m in models]
    if any(f != found[0] for f in found[1:]):
        raise RegionsError("The Catalog names different fields of the molecule file for the models "
                           f"{', '.join(str(m) for m in models)}, so they cannot be summed in one call.")
    return found[0] if found and any(found[0].values()) else None


def region_sums(binary, catalog, models, plan, work, pool_id=None, genes=None, note=_quiet, log=None, say=None,
                tag="sums", n_factors=None, allow=False, option=None):
    """The roi_sums.Sums of a region plan ([(region name, [(title, feature)])]) over the Catalog's genes_all.pmtiles
    for the pixel models `models` (may be empty: gene counts only): one `punkst tiles2rois` call (binary: a punkst
    v0.1.6 or newer), or the same sums from molecules read with Python (binary None), into
    <work>/regions/<catalog id>/. pool_id: one region of that name for the union. n_factors: {model: number of
    factors} where the caller knows it (default: the Catalog's). The label check (checked_sums) stops when most
    molecules of a region carry no label of a model, unless allow (the script's `option`). When `work` holds a
    weighted ROI cache for the same regions and models (saved by cache_roi.py), punkst reads it in place of the
    molecule file; roi_sums.cache_text(sums) then says so. RegionsError when binary is a punkst v0.1.5
    (roi_sums.route says which)."""
    from cartoagent_lite import regions as R
    src = R.molecules_source(catalog)
    decodes = {str(m): label_column(catalog.factor(m), m)[:-3] for m in models}
    ks = {str(m): int((n_factors or {}).get(str(m)) or _n_factors(catalog, m)) for m in models}
    base = Path(work) / "regions" / _safe(catalog.address.catalog_id)
    return checked_sums(binary, src, plan, decodes, ks, base / tag, pool_id=pool_id, genes=genes, allow=allow,
                        option=option, note=note, log=log, say=say, work=work,
                        fields=molecule_fields(catalog, models))


def region_tables(binary, catalog, model, roi_files, work, pool=True, n_labels=None, note=_quiet, log=None):
    """{region name: gene-by-label table} of the molecules inside the ROIs: pooled ({'pooled': table}, the union of
    every ROI of every file, each molecule once) or one table per ROI (keys: the ROI titles). Each molecule counts
    once, for its most probable label.

    With a punkst v0.1.6 or newer the sums come from one `punkst tiles2rois` call (region_sums: no molecule table
    is downloaded); without any punkst (binary None) from molecules read with Python by the same inside rule. With
    a punkst v0.1.5 the molecules are read with `punkst export-pmtiles`, one read per region, as before (one note
    says so; the molecules inside a hole are counted too, and one more note names such regions). Files go into
    <work>/regions/<catalog id>/. The label check
    stops when the model's label column came back empty. Returns (tables, plan, exports); exports {region:
    <prefix>.tsv} names the molecule tables and is empty when none was read."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import roi_sums as rs
    entry = catalog.factor(model)
    col = label_column(entry, model)
    decode = col[:-3]
    sge_all = (catalog.assets.get("sge") or {}).get("all")
    if not sge_all:
        raise RegionsError("The Catalog names no genes_all.pmtiles (assets.sge.all), so the molecules inside the "
                           "regions cannot be read.")
    src = catalog.link(sge_all)
    base = Path(work) / "regions" / _safe(catalog.address.catalog_id)
    plan = plan_regions(roi_files, pool)
    tables, exports = {}, {}
    if rs.route(binary) != "molecules":
        each = plan_regions(roi_files, False)
        s = region_sums(binary, catalog, [model], each, work, pool_id="pooled" if pool else None, note=note,
                        log=log, tag="pooled" if pool else "each",
                        n_factors={str(model): n_labels} if n_labels else None)
        for name, _ in plan:
            if s.total(name) <= 0:
                raise RegionsError(f"There is no molecule inside region {name}.")
            tables[name] = s.gene_table(name, str(model), "hard_count", n_labels)
        return tables, plan, exports
    rs.old_punkst_notes(plan, note)
    for name, feats in plan:
        geo = _region_file(feats, base / f"{_safe(name)}.geojson")
        prefix = base / _safe(name)
        M.export(binary, src, prefix, roi_file=geo, log=log)
        path = f"{prefix}.tsv"
        if Path(path).stat().st_size == 0:
            raise RegionsError(f"There is no molecule inside region {name}.")
        df = read_export(path, ["gene", "count", col])
        check_export_labels(label_shares(df, [decode]), f"region {name}", note=note)
        tables[name] = counts(df, col, n_labels, note=note)
        exports[name] = path
    return tables, plan, exports


def region_gene_counts(binary, catalog, roi_files, work, note=_quiet, log=None):
    """{ROI title: {gene: molecules}} inside each ROI of the ROI files, whatever the label: from one `punkst
    tiles2rois` call, from Python without punkst, or (punkst v0.1.5) from one molecule read per ROI."""
    from cartoagent_lite import molecules as M
    from cartoagent_lite import regions as R
    from cartoagent_lite import roi_sums as rs
    plan = plan_regions(roi_files, False)
    if rs.route(binary) != "molecules":
        s = region_sums(binary, catalog, [], plan, work, note=note, log=log, tag="genes")
        return {name: {g: c for g, c in s.genes.get(name, {}).items() if c > 0} for name, _ in plan}
    rs.old_punkst_notes(plan, note)
    src = R.molecules_source(catalog)
    base = Path(work) / "regions" / _safe(catalog.address.catalog_id)
    out = {}
    for name, feats in plan:
        prefix = base / _safe(name)
        M.export(binary, src, prefix, roi_file=_region_file(feats, base / f"{_safe(name)}.geojson"), log=log)
        path = f"{prefix}.tsv"
        if Path(path).stat().st_size == 0:
            out[name] = {}
            continue
        t = read_export(path, ["gene", "count"])
        out[name] = t.groupby("gene")["count"].sum().to_dict()
    return out


def write_punkst_counts(table, path):
    """A `Feature 0..n-1` copy of a count table for `punkst de-chisq`."""
    t = table.rename(columns={"gene": "Feature"})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(path, sep="\t", index=False, float_format="%.6f")
    return str(path)

