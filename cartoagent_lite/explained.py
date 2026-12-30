#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-30. The observed change and the prediction from label shares with
#   one gene profile per label follow the author's own Runbook script zone_explained.py; the profiles taken from the
#   other Samples follow the author's conditional.py. Transform: adapt (one method for regions and for groups of
#   Samples, a fraction without centring, the random labels in closed form and the split by label are new). See
#   PROVENANCE.tsv.
"""explained — how much of the change of a gene between two groups the label composition explains.

    python3 cartoagent_lite/explained.py --layer 'cell types=pb/{sample}.cells.{region}.pseudobulk.tsv' \
        --layer 'programs=pb/{sample}.programs.{region}.pseudobulk.tsv' --samples S1,S2,S3 \
        --contrast edge,core --min-molecules 10 [--out-dir DIR]
    python3 cartoagent_lite/explained.py --layer 'programs=pb/{sample}.programs.pseudobulk.tsv' \
        --sample-sheet SHEET.tsv --group-by condition --contrast control,disease --min-molecules 10 [--out-dir DIR]

A gene can differ between two groups because its labels (cell types, programs) take other shares of the tissue, or
because the same labels express it more or less. This tells the two apart: it predicts each gene from the label shares
alone, with one fixed gene profile per label, and gives the log2 change that is left.

The tables are gene x label counts (`cartoagent pseudobulk`, hard or weighted by the posteriors). The path of a layer
holds {region} when the two groups are regions, and {sample} for the Samples. Without {region} the groups are groups
of Samples, from a Sample sheet. There is one method for both. Tables that are already summed over Samples count as
one Sample.

The method. Each table u has Y_u(g) molecules of gene g, T_u molecules in all, and the share w_u(k) of label k.
G genes, e = --pseudocount.
    observed share   f_u(g) = (Y_u(g) + e) / (T_u + e G)
    label profile    phi_u(g|k) = (P_u(g,k) + e) / (sum_g P_u(g,k) + e G)
    predicted share  p_u(g) = sum_k w_u(k) phi_u(g|k)
    log2fc           = mean over the tables of B of log2 f_u - mean over the tables of A of log2 f_u
    log2fc_predicted = the same with p_u
    log2fc_left      = log2fc - log2fc_predicted
P_u is the sum of the tables of all OTHER Samples in the two groups of the contrast (all tables of one Sample are left
out together). With one Sample, or with --profiles own, P is the sum of all tables of these two groups. Tables of a
third group or region, read for a further --contrast, are never in P: a further --contrast does not change the
profiles, or any number, of another. A label with no molecule in P takes the overall gene shares of P. G counts the
genes with a molecule in the tables of the contrast.

A gene is compared when each group holds at least --min-molecules of its molecules. The tables are written with six
digits, so a sum of weighted counts can miss a whole number by up to 5 parts in a million; such a gene still counts.

The measure, for one gene and over genes (n_g = molecules of g in both groups):
    explained(g) = 1 - log2fc_left^2 / log2fc^2
    explained    = 1 - sum_g n_g log2fc_left^2 / sum_g n_g log2fc^2
It is squared, like R2: when half of a log2 change is left it reads 75 %. So read the log2 change left first. Over
genes, log2fc_rms and log2fc_left_rms are the root mean squares weighted by n_g, so the same relation holds. Below 0
means that the labels predict the other direction, or more than twice the change.

What to know when reading it:
- When amounts and rates change together, the change left is too small. The profile of a label is one mix of both
  groups, so a label that grows and also expresses the gene more hands a part of its rate change to the composition.
- Groups of Samples: a Sample is never in its own profiles, so its prediction leans to the other group. When rates do
  differ, the change left is a little too large, and more so with few Samples per group (two against two: 1.3 for a
  true change of 1).
- Profiles from the same tables (one Sample, or --profiles own): each table helps to predict itself, and more labels
  fit better by themselves. explained_random says how well labels of the same sizes with random genes do. It is
  the value of the expected table n(g) m(k) / M of each table, without the noise of a random draw.
- Molecules without a label are left out on both sides, unless the tables have a column `unlabelled` (or -1) or
  --totals is given; then they are one more label.

Output, in --out-dir:
    NAME.explained.tsv          one row per layer and contrast (sample = all) and, for regions in several Samples, one
                                per Sample
    NAME.explained.summary.tsv  (regions in several Samples) mean and sd over the Samples
    NAME.explained.genes.tsv    one row per gene, those with the largest part of the change left first (left_share)
    NAME.explained.samples.tsv  (--genes) one row per gene and table: observed and predicted
    NAME.explained.labels.tsv   (--genes) one row per gene and label: which labels carry the predicted change. The
                                contributions, in molecules per 10,000, add up to the change of the predicted share;
                                `part` is a label's part of that sum (linear, not log2)
    NAME.explained.settings.txt every value used

The numbers describe; no test is made. Exit 0 done; 2 wrong usage or a stop (one sentence on stderr after `error: `).
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import NamedTuple

if __package__ in (None, ""):         # run as a script: make `cartoagent_lite` importable
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PACKAGES = ("numpy", "pandas")
_MISSING = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
if not _MISSING:
    import numpy as np
    import pandas as pd

UNLABELLED = "unlabelled"
ALL = "all"                    # the row of all Samples together
OWN, OTHERS = "own", "others"  # where the label profiles come from
PSEUDO = 0.1                   # --pseudocount: a technical value, so that no share is 0
ROUNDING = 5e-6                # the largest relative error of a number, or of a sum, written with six digits
PER = 10000.0                  # rates and shares of single genes are given per 10,000 molecules
SHOWN = 5                      # genes printed per layer and contrast; the tables hold all

ROW_COLS = ["layer", "contrast", "group_a", "group_b", "sample", "profiles", "tables_a", "tables_b", "labels", "genes",
            "molecules", "log2fc_left_rms", "log2fc_rms", "explained", "explained_random"]
SUMMARY_COLS = ["layer", "contrast", "profiles", "samples", "log2fc_left_rms_mean", "log2fc_left_rms_sd",
                "log2fc_rms_mean", "log2fc_rms_sd", "explained_mean", "explained_sd", "explained_random_mean"]
GENE_COLS = ["layer", "contrast", "gene", "log2fc_left", "log2fc", "log2fc_predicted", "explained", "molecules_a",
             "molecules_b", "molecules", "left_share", "unlabelled_share"]
SAMPLE_COLS = ["layer", "contrast", "gene", "sample", "group", "molecules", "table_molecules", "share_per10k",
               "predicted_per10k", "log2_left"]
LABEL_COLS = ["layer", "contrast", "gene", "K", "share_a", "share_b", "rate_per10k", "contribution_per10k", "part"]


class ExplainedError(ValueError):
    """A stop with one sentence for the user."""


class Unit(NamedTuple):
    """One gene x label table: its Sample ('all' when there is one Sample without a name) and its group (a region or a
    group of Samples)."""
    sample: str
    group: str


class Tables(NamedTuple):
    """The tables of one layer on the same genes and labels. counts: {Unit: genes x labels array}."""
    genes: list
    labels: list
    counts: dict


class Result(NamedTuple):
    """What a run gives: tables (DataFrames; summary, samples and labels may be None) and what to say about them."""
    rows: object
    summary: object
    genes: object
    samples: object
    labels: object
    info: dict


def _note(fmt, *args):
    sys.stdout.flush()
    print("note: " + (fmt % args if args else fmt), file=sys.stderr, flush=True)


def _quiet(fmt, *args):
    return None


# ================================================================ what the user gave

def csv(text):
    return [x.strip() for x in str(text).split(",") if x.strip()] if text else []


def contrast_name(a, b):
    return f"{a}_vs_{b}"


def parse_layers(texts):
    """[(name, path with {region} and / or {sample})] of the --layer values."""
    out = []
    for text in texts or []:
        name, sep, pattern = str(text).partition("=")
        name, pattern = name.strip(), pattern.strip()
        if not sep or not name or not pattern:
            raise ExplainedError(f"--layer takes NAME=TABLES, for example 'programs=pb/{{sample}}.tsv'; got '{text}'.")
        if name in [n for n, _ in out]:
            raise ExplainedError(f"--layer names '{name}' twice.")
        out.append((name, pattern))
    if not out:
        raise ExplainedError("Give at least one --layer NAME=TABLES.")
    return out


def parse_contrasts(texts):
    """[(A, B)] of the --contrast values."""
    out = []
    for text in texts or []:
        parts = [x.strip() for x in str(text).split(",")]
        if len(parts) != 2 or not all(parts) or parts[0] == parts[1]:
            raise ExplainedError(f"--contrast takes two different names, A,B; got '{text}'.")
        if tuple(parts) in out:
            raise ExplainedError(f"--contrast names {text} twice.")
        out.append(tuple(parts))
    if not out:
        raise ExplainedError("Give at least one --contrast A,B.")
    return out


def gene_list(text):
    """The genes of 'A,B' or of '@FILE' (one per line; the first word counts), each once."""
    if not text:
        return []
    text = str(text).strip()
    if text.startswith("@"):
        p = Path(text[1:]).expanduser()
        if not p.is_file():
            raise ExplainedError(f"The gene list {p} was not found.")
        genes = [line.split()[0] for line in p.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.startswith("#")]
    else:
        genes = csv(text)
    return list(dict.fromkeys(genes))


def fill(pattern, unit):
    """The path of one table (plain replacement: other braces in a path stay)."""
    return pattern.replace("{sample}", unit.sample).replace("{region}", unit.group)


def compares_regions(layers):
    """True when the groups are regions ({region} in the paths), False when they are groups of Samples. Stops when the
    layers disagree or a path holds neither."""
    regions = any("{region}" in p for _, p in layers)
    for name, p in layers:
        if regions and "{region}" not in p:
            raise ExplainedError(f"--layer {name}: the path needs {{region}}, as in the other layers.")
        if not regions and "{sample}" not in p:
            raise ExplainedError(f"--layer {name}: the path needs {{region}} (to compare regions) or {{sample}} (to "
                                 "compare groups of Samples).")
    return regions


def region_units(layers, contrasts, samples=None):
    """The tables to read when the groups are regions: every region of the contrasts, in every Sample named."""
    samples = list(samples or [])
    if len(set(samples)) != len(samples):
        twice = next(s for s in samples if samples.count(s) > 1)
        raise ExplainedError(f"--samples names {twice} twice.")
    if ALL in samples:
        raise ExplainedError(f"--samples: '{ALL}' is kept for all Samples together.")
    for name, p in layers:
        if "{sample}" in p and not samples:
            raise ExplainedError(f"--layer {name}: the path has {{sample}}; name the Samples with --samples.")
        if samples and "{sample}" not in p:
            raise ExplainedError(f"--samples is given, but the path of layer {name} has no {{sample}}.")
    regions = list(dict.fromkeys(r for c in contrasts for r in c))
    return [Unit(s, r) for s in (samples or [ALL]) for r in regions]


def group_units(contrasts, groups, field="the Sample sheet", profiles=OTHERS):
    """The tables to read when the groups are groups of Samples. groups: {Sample: group}."""
    have = list(dict.fromkeys(groups.values()))
    for g in dict.fromkeys(g for c in contrasts for g in c):
        if g not in have:
            raise ExplainedError(f"--contrast names {g}, which is not a value of {field}; its values are "
                                 f"{', '.join(have) or 'none'}.")
        n = sum(v == g for v in groups.values())
        if n < 2 and profiles != OWN:
            raise ExplainedError(f"Group {g} has 1 Sample; each group needs at least two, because the label profiles "
                                 "come from the other Samples (or take them from all Samples: --profiles own).")
    used = {g for c in contrasts for g in c}
    return [Unit(s, g) for s, g in groups.items() if g in used]


def sheet_groups(path, field):
    """{Sample: value of the column `field`} of a Sample sheet file; Samples without a value are left out."""
    from cartoagent_lite.samples import read_sheet
    from cartoagent_lite.tables import read_tsv
    p = Path(path).expanduser()
    names = []
    if p.is_file():                   # read_sheet says what is wrong with a missing or malformed file
        df = read_tsv(p, dtype=str, keep_default_na=False, na_values=[])
        if "sample" in df.columns:
            names = list(dict.fromkeys(str(s).strip() for s in df["sample"]))
    sheet = read_sheet(p, [{"key": s, "id": s} for s in names])
    fields = sorted({f for v in sheet.values() for f in v} - {"basis"})
    if field not in fields:
        raise ExplainedError(f"The Sample sheet has no column {field}; its columns are {', '.join(fields) or 'none'}.")
    return {s: v[field] for s, v in sheet.items() if field in v}


def table_files(layers, units):
    """{layer: {Unit: path}}; stops when a table is missing."""
    out = {}
    for name, pattern in layers:
        files = {u: str(Path(fill(pattern, u)).expanduser()) for u in units}
        gone = [p for p in files.values() if not Path(p).is_file()]
        if gone:
            raise ExplainedError(f"{len(gone)} of {len(files)} tables of layer {name} are missing; the first: "
                                 f"{gone[0]}.")
        out[name] = files
    return out


# ================================================================ reading

def read_tables(files):
    """The Tables of {Unit: path}: all on the union of genes and labels, 0 where a table lacks one. Labels are whole
    numbers in order, then `unlabelled` (also spelled -1)."""
    from cartoagent_lite.dotplot import read_pseudobulk
    frames = {}
    for u, path in files.items():
        df = read_pseudobulk(path)
        names = []
        for c in df.columns:
            if c == -1 or str(c).strip().lower() == UNLABELLED:
                names.append(UNLABELLED)
            elif isinstance(c, int) and c >= 0:
                names.append(c)
            else:
                raise ExplainedError(f"{path}: column '{c}' is not a label number; expected gene, 0, 1, ... (and "
                                     f"{UNLABELLED}).")
        df.columns = names
        v = df.to_numpy(float)
        if not np.isfinite(v).all() or (v < 0).any():
            raise ExplainedError(f"{path} holds a count below 0 or not a number.")
        if df.columns.duplicated().any():
            raise ExplainedError(f"{path} has a label column twice.")
        frames[u] = df
    genes = sorted({g for df in frames.values() for g in df.index})
    labels = {c for df in frames.values() for c in df.columns}
    order = sorted(k for k in labels if k != UNLABELLED) + ([UNLABELLED] if UNLABELLED in labels else [])
    return Tables(genes, order, {u: df.reindex(index=genes, columns=order, fill_value=0.0).to_numpy(float)
                                 for u, df in frames.items()})


def read_totals(path, samples):
    """genes x Samples: every molecule of each gene, from a table with columns sample, gene, count (`cartoagent genes
    count`). A gene without a row in one of the Samples is NaN there."""
    from cartoagent_lite.tables import read_tsv
    p = Path(path).expanduser()
    if not p.is_file():
        raise ExplainedError(f"The totals table {p} was not found.")
    df = read_tsv(p, dtype={"sample": str, "gene": str})
    lacks = [c for c in ("sample", "gene", "count") if c not in df.columns]
    if lacks:
        raise ExplainedError(f"The totals table {p} has no column {lacks[0]}; it needs sample, gene and count.")
    df = df[df["sample"].isin(list(samples)) & df["gene"].notna()].copy()
    df["count"] = pd.to_numeric(df["count"], errors="coerce")
    df = df[df["count"].notna()]
    twice = df[df.duplicated(["sample", "gene"])]
    if len(twice):
        r = twice.iloc[0]
        raise ExplainedError(f"The totals table gives gene {r['gene']} of Sample {r['sample']} twice.")
    v = df["count"].to_numpy(float)
    if not np.isfinite(v).all() or (v < 0).any():
        raise ExplainedError(f"{p} holds a count below 0 or not a number.")
    return df.pivot(index="gene", columns="sample", values="count").reindex(columns=list(samples))


def add_unlabelled(tables, totals, layer=""):
    """The Tables with one more label, `unlabelled`: the molecules of each gene (totals, genes x Samples) that are in
    no label. For tables of whole Samples only."""
    if UNLABELLED in tables.labels:
        raise ExplainedError(f"The tables of layer {layer} already have an {UNLABELLED} column; leave out --totals.")
    genes = sorted(set(tables.genes) | set(totals.index))
    at = {g: i for i, g in enumerate(genes)}
    rows = [at[g] for g in tables.genes]
    counts = {}
    for u, C in tables.counts.items():
        tot = totals[u.sample].reindex(genes)
        if tot.isna().any():
            raise ExplainedError(f"The totals table has no row for gene {tot.index[tot.isna()][0]} in Sample "
                                 f"{u.sample}; it must hold every gene of the panel.")
        tot = tot.to_numpy(float)
        full = np.zeros((len(genes), len(tables.labels)))
        full[rows] = C
        lab = full.sum(1)
        over = lab > tot * (1 + 1e-5) + 0.5           # totals are written with six digits
        if over.any():
            i = int(np.argmax(over))
            raise ExplainedError(f"Sample {u.sample}, gene {genes[i]}: more labelled molecules ({lab[i]:g}) than "
                                 f"molecules ({tot[i]:g}); the two tables do not count the same molecules.")
        counts[u] = np.column_stack([full, np.maximum(tot - lab, 0.0)])
    return Tables(genes, list(tables.labels) + [UNLABELLED], counts)


# ================================================================ the method

def random_counts(C):
    """The table expected when every label keeps its number of molecules and their genes are random:
    n(g) m(k) / M."""
    return np.outer(C.sum(1), C.sum(0)) / C.sum()


def label_profiles(P, pseudo):
    """(genes x labels shares of each gene within each label, which labels have no molecule in P). A label without a
    molecule takes the overall gene shares."""
    size = P.sum(0)
    G = P.shape[0]
    phi = (P + pseudo) / (size + pseudo * G)
    absent = size <= 0
    if absent.any():
        phi[:, absent] = ((P.sum(1) + pseudo) / (P.sum() + pseudo * G))[:, None]
    return phi, absent


def measure(change, left, n):
    """{log2fc_left_rms, log2fc_rms, explained} over genes with weights n; empty (NaN) when there is no gene, and
    explained also when nothing changes."""
    tot = float(np.sum(n))
    if not len(n) or tot <= 0:
        return dict(log2fc_left_rms=np.nan, log2fc_rms=np.nan, explained=np.nan)
    sl, sc = float(np.sum(n * left ** 2)), float(np.sum(n * change ** 2))
    return dict(log2fc_left_rms=np.sqrt(sl / tot), log2fc_rms=np.sqrt(sc / tot),
                explained=1 - sl / sc if sc / tot > 1e-18 else np.nan)


def gene_explained(change, left):
    """1 - left^2 / change^2 per gene; empty where the gene does not change."""
    change, left = np.asarray(change, float), np.asarray(left, float)
    ok = np.abs(change) >= 1e-9
    return np.where(ok, 1 - (left / np.where(ok, change, 1.0)) ** 2, np.nan)


def explain(tables, a, b, min_molecules, pseudo=PSEUDO, profiles=OTHERS, paired=False, genes=(), layer="",
            note=_quiet):
    """One layer and one contrast A, B -> (rows, genes, samples or None, labels or None, info).

    tables: Tables; its Units of group a or b are used. paired: the groups are regions, so each Sample is also
    compared on its own. genes: names to write per table and per label. The formulas are in the text of this file."""
    units = [u for u in tables.counts if u.group in (a, b)]
    for u in units:
        if not tables.counts[u].sum() > 0:
            where = f"Sample {u.sample}" if not paired else (
                f"Region {u.group}" + (f" of Sample {u.sample}" if u.sample != ALL else ""))
            raise ExplainedError(f"{where} holds no molecule of layer {layer}.")
    keep = np.sum([tables.counts[u].sum(1) for u in units], axis=0) > 0
    names = [g for g, k in zip(tables.genes, keep) if k]
    C = {u: tables.counts[u][keep] for u in units}
    G = len(names)
    samples = list(dict.fromkeys(u.sample for u in units))
    source = OWN if profiles == OWN or len(samples) < 2 else OTHERS

    Y = {u: C[u].sum(1) for u in units}
    T = {u: float(Y[u].sum()) for u in units}
    w = {u: C[u].sum(0) / T[u] for u in units}
    share = {u: (Y[u] + pseudo) / (T[u] + pseudo * G) for u in units}

    # the predicted share of every table, from the labels and from random labels of the same sizes
    def summed(of, some):
        out = np.zeros((G, len(tables.labels)))
        for u in some:
            out += of(C[u])
        return out

    phi, pred, pred_random = {}, {}, {}
    n_absent, absent_mass, n_small, small_mass = 0, 0.0, 0, 0.0
    for s in ([None] if source == OWN else samples):
        some = units if s is None else [u for u in units if u.sample != s]
        P = summed(lambda x: x, some)
        ph, absent = label_profiles(P, pseudo)
        ph_random, _ = label_profiles(summed(random_counts, some), pseudo)
        small = ~absent & (P.sum(0) < pseudo * G)     # the pseudocount outweighs the molecules of these labels
        for u in units if s is None else [u for u in units if u.sample == s]:
            phi[u], pred[u], pred_random[u] = ph, ph @ w[u], ph_random @ w[u]
            n_absent += int((absent & (w[u] > 0)).sum())
            absent_mass += float(w[u][absent].sum() * T[u])
            n_small += int((small & (w[u] > 0)).sum())
            small_mass += float(w[u][small].sum() * T[u])

    def mean_log2(of, some):
        return np.mean([np.log2(of[u]) for u in some], axis=0)

    def compare(ua, ub):
        """(molecules in A, in B, which genes are used, change, predicted, predicted by random labels)."""
        na, nb = np.sum([Y[u] for u in ua], axis=0), np.sum([Y[u] for u in ub], axis=0)
        # a gene with exactly N molecules must not hang on the rounding of the tables (1e-9: of the sums here)
        least = min_molecules * (1 - ROUNDING) - 1e-9
        use = (na >= least) & (nb >= least)
        return (na, nb, use) + tuple(mean_log2(of, ub) - mean_log2(of, ua) for of in (share, pred, pred_random))

    def row(sample, ua, ub, got):
        na, nb, use, change, predicted, by_random = got
        n = (na + nb)[use]
        m = measure(change[use], (change - predicted)[use], n)
        used = np.sum([w[u] for u in ua + ub], axis=0) > 0
        return {"contrast": contrast_name(a, b), "group_a": a, "group_b": b, "sample": sample, "profiles": source,
                "tables_a": len(ua), "tables_b": len(ub),
                "labels": int(sum(x for x, k in zip(used, tables.labels) if k != UNLABELLED)),
                "genes": int(use.sum()), "molecules": float(n.sum()), **m,
                "explained_random": measure(change[use], (change - by_random)[use], n)["explained"]}

    ua, ub = [u for u in units if u.group == a], [u for u in units if u.group == b]
    whole = compare(ua, ub)
    na, nb, use, change, predicted, _ = whole
    if not use.any():
        raise ExplainedError(f"No gene has {min_molecules:g} molecules in both {a} and {b} (layer {layer}); give a "
                             "smaller --min-molecules.")
    rows = [row(ALL, ua, ub, whole)]
    if paired and len(samples) > 1:
        for s in samples:
            pa, pb = [u for u in ua if u.sample == s], [u for u in ub if u.sample == s]
            r = row(s, pa, pb, compare(pa, pb))
            if not r["genes"]:
                note("layer %s, %s: no gene of Sample %s has %g molecules in both; its row is empty", layer,
                     contrast_name(a, b), s, min_molecules)
            rows.append(r)

    left = change - predicted
    n = na + nb
    lost = np.where(use, n * left ** 2, 0.0)
    total_lost = lost.sum()
    has_unlab = UNLABELLED in tables.labels
    unlab = np.sum([C[u][:, -1] for u in units], axis=0) / n if has_unlab else np.full(G, np.nan)
    gt = pd.DataFrame({"contrast": contrast_name(a, b), "gene": names, "log2fc_left": left, "log2fc": change,
                       "log2fc_predicted": predicted, "explained": gene_explained(change, left), "molecules_a": na,
                       "molecules_b": nb, "molecules": n,
                       "left_share": lost / total_lost if total_lost > 0 else 0.0, "unlabelled_share": unlab})[use]
    gt = gt.sort_values(["left_share", "gene"], ascending=[False, True], kind="mergesort").reset_index(drop=True)

    st = lt = None
    if genes:
        at = {g: i for i, g in enumerate(names)}
        asked = [g for g in genes if g in at]
        few = [g for g in asked if not use[at[g]]]
        if few:
            note("layer %s, %s: below --min-molecules, so not in the genes table: %s", layer, contrast_name(a, b),
                 ", ".join(few))
        idx = [at[g] for g in asked]
        st = _sample_rows(a, b, asked, idx, ua + ub, Y, T, share, pred)
        lt = _label_rows(a, b, asked, idx, tables.labels, ua, ub, C, w, phi, pseudo)
    mass = sum(T.values())
    info = {"contrast": contrast_name(a, b), "profiles": source, "samples": samples if samples != [ALL] else [],
            "genes_with_molecules": G, "molecules": mass,
            "unlabelled_share": float(sum(C[u][:, -1].sum() for u in units) / mass) if has_unlab else None,
            "labels_without_profile": {"n": n_absent, "share_of_molecules": absent_mass / mass},
            "labels_below_pseudocount": {"n": n_small, "share_of_molecules": small_mass / mass}}
    return pd.DataFrame(rows), gt, st, lt, info


def _sample_rows(a, b, asked, idx, units, Y, T, share, pred):
    out = []
    for g, i in zip(asked, idx):
        for u in units:
            out.append({"contrast": contrast_name(a, b), "gene": g, "sample": u.sample, "group": u.group,
                        "molecules": Y[u][i], "table_molecules": T[u], "share_per10k": PER * share[u][i],
                        "predicted_per10k": PER * pred[u][i], "log2_left": np.log2(share[u][i] / pred[u][i])})
    return pd.DataFrame(out)


def _label_rows(a, b, asked, idx, labels, ua, ub, C, w, phi, pseudo):
    """The predicted change of each asked gene, split over the labels:
    contribution(g, k) = mean over B of w_u(k) (phi_u(g|k) - r(g)) - mean over A of the same, r(g) the gene's share in
    all these tables. Each table's w add up to 1, so r cancels in the sum over labels, which is the change of the mean
    predicted share. A label counts only when its amount differs and its rate is not the gene's usual one."""
    pooled = np.sum([C[u] for u in ua + ub], axis=0)
    usual = ((pooled.sum(1) + pseudo) / (pooled.sum() + pseudo * len(pooled)))[idx]
    rate = label_profiles(pooled, pseudo)[0][idx]

    def part_of(units):
        return np.mean([w[u] * (phi[u][idx] - usual[:, None]) for u in units], axis=0)

    contribution = PER * (part_of(ub) - part_of(ua))
    share_a, share_b = np.mean([w[u] for u in ua], axis=0), np.mean([w[u] for u in ub], axis=0)
    out = []
    for i, g in enumerate(asked):
        c = contribution[i]
        total = c.sum()
        for j in np.argsort(-np.abs(c), kind="mergesort"):
            if c[j] == 0:
                continue
            out.append({"contrast": contrast_name(a, b), "gene": g, "K": labels[j], "share_a": share_a[j],
                        "share_b": share_b[j], "rate_per10k": PER * rate[i, j], "contribution_per10k": c[j],
                        "part": c[j] / total if abs(total) >= 1e-12 else np.nan})
    return pd.DataFrame(out)


def summarize(rows):
    """Mean and sd (n - 1) over the Samples, per layer and contrast; None when no Sample has a row of its own. A Sample
    without a value is not counted (`samples`)."""
    single = rows[rows["sample"] != ALL]
    if not len(single):
        return None
    out = []
    for (layer, contrast), d in single.groupby(["layer", "contrast"], sort=False):
        d = d[d["explained"].notna()]
        r = {"layer": layer, "contrast": contrast,
             "profiles": single.loc[single["layer"] == layer, "profiles"].iloc[0], "samples": len(d)}
        for c in ("log2fc_left_rms", "log2fc_rms", "explained"):
            r[f"{c}_mean"], r[f"{c}_sd"] = d[c].mean(), d[c].std(ddof=1)
        r["explained_random_mean"] = d["explained_random"].mean()
        out.append(r)
    return pd.DataFrame(out)[SUMMARY_COLS]


def check_values(min_molecules, pseudo):
    if min_molecules is None:
        raise ExplainedError("Give --min-molecules N: a gene is compared when each of the two groups holds at least N "
                             "of its molecules. It has no default, because it decides which genes the number is about.")
    if not (np.isfinite(min_molecules) and min_molecules >= 0):
        raise ExplainedError("--min-molecules must be 0 or more.")
    if not (np.isfinite(pseudo) and pseudo > 0):
        raise ExplainedError("--pseudocount must be above 0.")


def run(files, contrasts, min_molecules, pseudo=PSEUDO, profiles=OTHERS, regions=False, totals=None, genes=(),
        note=_note):
    """Every layer and contrast -> Result. files: table_files(); regions: compares_regions(); totals: the path of a
    totals table or None."""
    check_values(min_molecules, pseudo)
    if totals and regions:
        raise ExplainedError("--totals counts whole Samples, so it cannot be used with {region}; give the tables an "
                             f"{UNLABELLED} column instead.")
    parts = {k: [] for k in ("rows", "genes", "samples", "labels")}
    info, tot, known = [], None, set()
    loaded = {}
    for layer, paths in files.items():
        t = read_tables(paths)
        if totals:
            if tot is None:
                tot = read_totals(totals, list(dict.fromkeys(u.sample for u in paths)))
            t = add_unlabelled(t, tot, layer)
        loaded[layer] = t
        known |= set(t.genes)
    unknown = [g for g in genes if g not in known]
    if unknown:
        raise ExplainedError(f"--genes: {', '.join(unknown)} is in no table." if len(unknown) == 1 else
                             f"--genes: {', '.join(unknown)} are in no table.")
    for layer, t in loaded.items():
        for a, b in contrasts:
            r, g, s, lab, i = explain(t, a, b, min_molecules, pseudo, profiles, regions, genes, layer, note)
            info.append({"layer": layer, "unlabelled": ("one more label (from --totals)" if totals else
                                                        "one more label (a column of the tables)"
                                                        if UNLABELLED in t.labels else "left out on both sides"), **i})
            for k, d in (("rows", r), ("genes", g), ("samples", s), ("labels", lab)):
                if d is not None:
                    parts[k].append(d.assign(layer=layer))

    def joined(k, cols):
        some = [d for d in parts[k] if len(d)]
        return pd.concat(some, ignore_index=True)[cols] if some else pd.DataFrame(columns=cols)

    rows = joined("rows", ROW_COLS)
    return Result(rows, summarize(rows), joined("genes", GENE_COLS), joined("samples", SAMPLE_COLS) if genes else None,
                  joined("labels", LABEL_COLS) if genes else None, {"regions": regions, "runs": info})


# ================================================================ writing and saying

def write_tables(result, prefix):
    """Write the tables beside `prefix`; the paths written."""
    from cartoagent_lite.tables import write_tsv
    out = [str(write_tsv(result.rows, f"{prefix}.explained.tsv"))]
    for name in ("summary", "genes", "samples", "labels"):
        d = getattr(result, name)
        if d is not None:
            out.append(str(write_tsv(d, f"{prefix}.explained.{name}.tsv")))
    return out


def _pct(x):
    """'86.1 %' for the printed lines; the tables hold the value itself, also below 0."""
    if x is None or not np.isfinite(x):
        return "empty"
    return "below 0" if x < 0 else f"{100 * x:.1f} %"


def lines(result, genes=()):
    """What to print: per layer and contrast the log2 change left, then the measure, then genes (those asked for, else
    the ones with the largest part of the change left)."""
    out = []
    res = result
    for i in res.info["runs"]:
        def here(d):
            return d[(d["layer"] == i["layer"]) & (d["contrast"] == i["contrast"])]
        d = here(res.rows)
        r = d[d["sample"] == ALL].iloc[0]
        head = f"{i['layer']}  {i['contrast']}  {r['genes']} genes"
        if not res.info["regions"]:
            head += f"  {r['group_a']} n={r['tables_a']}, {r['group_b']} n={r['tables_b']} Samples"
        out.append(head)
        text = (f"  log2 change left {r['log2fc_left_rms']:.2f} of {r['log2fc_rms']:.2f}  "
                f"explained {_pct(r['explained'])}")
        if r["profiles"] == OWN:
            text += f"  (random labels of the same sizes: {_pct(r['explained_random'])})"
        out.append(text)
        if res.summary is not None:
            s = here(res.summary).iloc[0]
            if s["samples"] > 1:
                out.append(f"  single Samples (mean +- sd of {s['samples']}): left {s['log2fc_left_rms_mean']:.2f} +- "
                           f"{s['log2fc_left_rms_sd']:.2f}, explained {100 * s['explained_mean']:.1f} +- "
                           f"{100 * s['explained_sd']:.1f} %")
        if i["unlabelled_share"] is not None:
            out.append(f"  molecules without a label: {100 * i['unlabelled_share']:.1f} %, one more label")
        g = here(res.genes)
        g = g[g["gene"].isin(list(genes))] if genes else g.head(SHOWN)
        out += [f"    {x['gene']}  left {x['log2fc_left']:+.2f} of {x['log2fc']:+.2f}  (explained "
                f"{_pct(x['explained'])})" for x in g.to_dict("records")]
    return out


def notes(result):
    """The sentences that belong beside the numbers of this run."""
    runs = result.info["runs"]
    out = ["explained is squared: when half of a log2 change is left it reads 75 %, so read the log2 change left "
           "first. When amounts and rates change together, the change left is too small. No test is made."]
    if any(i["profiles"] == OWN for i in runs):
        out.append("the label profiles come from the tables of the two groups compared, the same tables they explain: "
                   "read explained beside the value of random labels. A further --contrast does not change them.")
    else:
        out.append("the label profiles for a Sample come from the tables of the other Samples in the two groups "
                   "compared. A further --contrast does not change them.")
        if not result.info["regions"]:
            out.append("a Sample is never in its own label profiles: with few Samples per group the change left is a "
                       "little too large.")
    if any(i["unlabelled"].startswith("left out") for i in runs):
        out.append("molecules without a label are not in the tables, so they are left out on both sides.")
    return out


def add_options(p, min_molecules_note="No default: it decides which genes the number is about"):
    """The options that this script and `cartoagent explained` share (all but where the output goes)."""
    p.add_argument("--layer", action="append", required=True, metavar="NAME=TABLES",
                   help="a layer and its gene x label count tables (cartoagent pseudobulk): one path with {region} "
                        "when the groups are regions, and {sample} for the Samples, filled in for each table. NAME "
                        "is the layer's name in the output. Repeatable")
    p.add_argument("--contrast", action="append", required=True, metavar="A,B",
                   help="two regions, or two groups of Samples; log2 changes above 0 mean higher in B. Repeatable")
    p.add_argument("--samples", metavar="S,S",
                   help="with {region}: the Samples, as named in {sample}. Each is also compared on its own, and the "
                        "label profiles come from the other Samples")
    p.add_argument("--sample-sheet", metavar="TSV",
                   help="without {region}: the Sample sheet that gives the groups: columns sample, one per field, "
                        "basis. sample is the text that fills {sample}")
    p.add_argument("--group-by", metavar="FIELD", help="the field of the Sample sheet that gives the groups")
    p.add_argument("--min-molecules", type=float, default=None, metavar="N",
                   help="a gene is compared when each of the two groups holds at least N of its molecules; a Sample on "
                        f"its own: when its two regions do. {min_molecules_note}")
    p.add_argument("--profiles", choices=(OTHERS, OWN), default=OTHERS,
                   help="where the gene profile of a label comes from: the tables of all other Samples in the two "
                        "groups of the contrast (others), or all tables of these two groups (own, for comparison). "
                        "With one Sample it is always own. A further --contrast does not change the profiles of "
                        "another [others]")
    p.add_argument("--totals", metavar="TABLE",
                   help="without {region}: every molecule per Sample and gene, labelled or not: columns sample, gene, "
                        "count (cartoagent genes count, for all genes of the panel). The molecules without a label "
                        "then count as one more label, in the observed and in the predicted share")
    p.add_argument("--genes", metavar="G,G|@FILE",
                   help="also write, for these genes, one row per table and one row per label (which labels carry the "
                        "predicted change)")
    p.add_argument("--pseudocount", type=float, default=PSEUDO, metavar="X",
                   help="count added to every gene of every table and label, so that no share is 0 [0.1, technical]. "
                        "It adds X times the number of genes to each label: with a large panel and small labels use a "
                        "smaller value")
    return p


def pick_units(args, layers, contrasts, dataset_groups=None):
    """(True when the groups are regions, the Units to read) from the options; dataset_groups: {Sample: group} read
    elsewhere (cartoagent's -d) instead of a Sample sheet file."""
    regions = compares_regions(layers)
    if regions:
        if args.sample_sheet or args.group_by or dataset_groups is not None:
            raise ExplainedError("The paths have {region}, so the groups are regions; leave out the Sample sheet and "
                                 "--group-by.")
        return True, region_units(layers, contrasts, csv(args.samples))
    if args.samples:
        raise ExplainedError("--samples goes with {region} in the paths; without it the Samples come from the Sample "
                             "sheet.")
    if not args.group_by:
        raise ExplainedError("The paths have no {region}, so the groups are groups of Samples: name the field of the "
                             "Sample sheet with --group-by.")
    groups = dataset_groups if dataset_groups is not None else sheet_groups(args.sample_sheet, args.group_by)
    return False, group_units(contrasts, {str(s): str(g) for s, g in groups.items()}, args.group_by, args.profiles)


# ================================================================ the script

def _settings(args, result, files):
    out = [f"layer {name}: {len(paths)} tables" for name, paths in files.items()]
    out += [f"contrast: {c}" for c in args.contrast]
    groups = "regions" if result.info["regions"] else f"column {args.group_by} of {args.sample_sheet}"
    out += [f"groups: {groups}",
            f"samples: {args.samples or 'none named'}",
            f"least molecules of a gene in each group: {args.min_molecules:g} (--min-molecules)",
            f"count added to every gene of every table and label: {args.pseudocount:g} (--pseudocount)",
            f"label profiles asked for: {args.profiles} (--profiles)", f"totals: {args.totals or 'none'}",
            f"genes written per table and label: {args.genes or 'none'}"]
    for i in result.info["runs"]:
        out.append(f"{i['layer']}, {i['contrast']}: profiles {i['profiles']}; molecules without a label "
                   f"{i['unlabelled']}; labels without a profile {i['labels_without_profile']['n']} "
                   f"({100 * i['labels_without_profile']['share_of_molecules']:.3g} % of the molecules); labels with "
                   f"fewer molecules than the pseudocount adds {i['labels_below_pseudocount']['n']} "
                   f"({100 * i['labels_below_pseudocount']['share_of_molecules']:.3g} %)")
    out += [f"note: {t}" for t in notes(result)]
    out += [f"table {name}, {u.sample}, {u.group}: {p}" for name, paths in files.items() for u, p in paths.items()]
    return "\n".join(out) + "\n"


def _parser():
    p = argparse.ArgumentParser(
        prog="explained.py",
        description="How much of the change of each gene between two regions, or two groups of Samples, the label "
                    "composition explains: the log2 change, the change predicted from the label shares with one gene "
                    "profile per label, and the change left. Describes; no test is made.")
    add_options(p)
    p.add_argument("--out-dir", default="results/explained", help="results folder [results/explained]")
    p.add_argument("--name", default="explained", help="first part of the result file names [explained]")
    return p


def _run(args):
    check_values(args.min_molecules, args.pseudocount)
    layers, contrasts, genes = parse_layers(args.layer), parse_contrasts(args.contrast), gene_list(args.genes)
    if not compares_regions(layers) and not args.sample_sheet:
        raise ExplainedError("The paths have no {region}, so the groups are groups of Samples: give the Sample sheet "
                             "with --sample-sheet.")
    regions, units = pick_units(args, layers, contrasts)
    files = table_files(layers, units)
    res = run(files, contrasts, args.min_molecules, args.pseudocount, args.profiles, regions, args.totals, genes)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = write_tables(res, out / args.name)
    st = out / f"{args.name}.explained.settings.txt"
    st.write_text(_settings(args, res, files), encoding="utf-8")
    for line in lines(res, genes):
        print(line)
    for text in notes(res):
        _note("%s", text)
    for p in paths + [str(st)]:
        print(p)
    return 0


def main(argv=None):
    """The script: exit 0 done, 2 wrong usage or a stop (one sentence on stderr after 'error: ')."""
    if _MISSING:
        print(f"error: explained.py needs the Python packages {', '.join(_MISSING)}; install them with "
              f"pip install {' '.join(_MISSING)}", file=sys.stderr)
        return 2
    args = _parser().parse_args(argv)
    from cartoagent_lite.dotplot import DotplotError
    from cartoagent_lite.samples import SamplesError
    try:
        return _run(args)
    except (ExplainedError, DotplotError, SamplesError) as e:
        sys.stdout.flush()
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    from cartoagent_lite import session_log  # --step, --title and the line in results.log.jsonl
    sys.exit(session_log.run(main, "Gene changes explained by label composition"))
