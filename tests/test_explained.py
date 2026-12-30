#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-30. Transform: author. Offline: small made-up tables whose answers
#   follow from the formulas in the text of cartoagent_lite/explained.py.
"""cartoagent_lite.explained: the change of a gene that the label composition explains, for regions and for groups of
Samples, checked against plain loops and against designs with a known answer.

Run: python3 tests/test_explained.py   (needs numpy and pandas)
"""

import math
import os
import subprocess
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cartoagent_lite import explained as E  # noqa: E402
from cartoagent_lite.dotplot import DotplotError  # noqa: E402

U = E.Unit
TINY = 1e-9


def stops(fn, *a, **k):
    try:
        fn(*a, **k)
    except (ValueError, DotplotError) as e:
        return str(e)
    raise AssertionError(f"{fn.__name__} did not stop")


def tables(counts, labels=None):
    """Tables of {Unit: genes x labels}; genes g0, g1, ..."""
    first = next(iter(counts.values()))
    return E.Tables([f"g{i}" for i in range(len(first))], list(labels or range(np.shape(first)[1])),
                    {u: np.asarray(c, float) for u, c in counts.items()})


def from_rates(shares, rates, total=1e6):
    """A table whose labels take `shares` of `total` molecules and spend them on the genes by `rates` (columns add up
    to 1)."""
    return np.asarray(rates, float) * (np.asarray(shares, float) * total)


def some_rates(rng, G=30, K=3):
    r = rng.gamma(0.7, 1.0, (G, K)) + 1e-4
    return r / r.sum(0)


def by_gene(gt):
    return gt.set_index("gene")


def check_only_composition():
    """The same gene profiles everywhere, other label shares: nothing is left, in both designs."""
    phi = some_rates(np.random.default_rng(1))
    A, B = from_rates([0.6, 0.3, 0.1], phi), from_rates([0.1, 0.4, 0.5], phi)
    r, g, _, _, i = E.explain(tables({U("all", "A"): A, U("all", "B"): B}), "A", "B", 0, pseudo=TINY, paired=True)
    assert i["profiles"] == "own" and len(r) == 1, "one Sample: its own tables, one row"
    assert np.abs(g["log2fc_left"]).max() < 1e-9 and np.abs(g["log2fc"]).max() > 1
    assert abs(r["explained"][0] - 1) < 1e-12
    several = {U(f"s{j}", z): from_rates(w, phi, 1e6 * (j + 1)) for j in range(3)
               for z, w in (("A", [0.6, 0.3 - 0.1 * j, 0.1 + 0.1 * j]), ("B", [0.1, 0.4, 0.5]))}
    for paired in (True, False):
        r, g, _, _, i = E.explain(tables(several), "A", "B", 0, pseudo=TINY, paired=paired)
        assert i["profiles"] == "others" and len(r) == (4 if paired else 1)
        assert np.abs(g["log2fc_left"]).max() < 1e-9 and np.allclose(r["explained"], 1)


def check_by_hand():
    """Two Samples, two regions, 4 genes, 2 labels, with the default pseudocount: every number by plain loops."""
    raw = {("s1", "A"): [[50, 2], [30, 11], [0, 40], [20, 7]], ("s1", "B"): [[20, 9], [12, 60], [3, 90], [25, 1]],
           ("s2", "A"): [[33, 0], [41, 20], [2, 15], [9, 9]], ("s2", "B"): [[14, 5], [22, 33], [1, 70], [31, 12]]}
    e, G = E.PSEUDO, 4
    log2f, log2p = {}, {}
    for (s, z), C in raw.items():
        T = sum(map(sum, C))
        P = [[sum(raw[t][g][k] for t in raw if t[0] != s) for k in range(2)] for g in range(G)]
        for g in range(G):
            log2f[s, z, g] = math.log2((sum(C[g]) + e) / (T + e * G))
            p = 0.0
            for k in range(2):
                w = sum(C[h][k] for h in range(G)) / T
                p += w * (P[g][k] + e) / (sum(P[h][k] for h in range(G)) + e * G)
            log2p[s, z, g] = math.log2(p)
    change = [np.mean([log2f[s, "B", g] - log2f[s, "A", g] for s in ("s1", "s2")]) for g in range(G)]
    predicted = [np.mean([log2p[s, "B", g] - log2p[s, "A", g] for s in ("s1", "s2")]) for g in range(G)]
    n = [sum(sum(C[g]) for C in raw.values()) for g in range(G)]
    left = [c - p for c, p in zip(change, predicted)]
    want = 1 - sum(m * x * x for m, x in zip(n, left)) / sum(m * x * x for m, x in zip(n, change))
    t = tables({U(*u): c for u, c in raw.items()})
    r, g, st, lt, _ = E.explain(t, "A", "B", 1, paired=True, genes=["g2", "g0"])
    g = by_gene(g).loc[[f"g{i}" for i in range(G)]]
    assert np.allclose(g["log2fc"], change) and np.allclose(g["log2fc_predicted"], predicted)
    assert np.allclose(g["log2fc_left"], left) and np.allclose(g["molecules"], n)
    assert np.allclose(g["explained"], [1 - (x / c) ** 2 for x, c in zip(left, change)])
    assert abs(r["explained"][0] - want) < 1e-12
    assert abs(r["explained"][0] - (1 - (r["log2fc_left_rms"][0] / r["log2fc_rms"][0]) ** 2)) < 1e-12
    # one Sample on its own: only its two tables, the profiles still those of the other Sample
    one = r.set_index("sample").loc["s2"]
    lf = [log2f["s2", "B", i] - log2f["s2", "A", i] for i in range(G)]
    lp = [log2p["s2", "B", i] - log2p["s2", "A", i] for i in range(G)]
    n2 = [sum(raw["s2", "A"][i]) + sum(raw["s2", "B"][i]) for i in range(G)]
    assert abs(one["explained"] - (1 - sum(m * (a - b) ** 2 for m, a, b in zip(n2, lf, lp))
                                   / sum(m * a * a for m, a in zip(n2, lf)))) < 1e-12
    assert one["molecules"] == sum(n2) and one["tables_a"] == 1 and r["tables_a"][0] == 2
    # the table of each Sample gives the change back; contributions add up to the change of the mean predicted share
    for gene, i in (("g2", 2), ("g0", 0)):
        d = st[st["gene"] == gene].set_index(["sample", "group"])
        assert len(d) == 4 and np.isclose(np.log2(d.loc[("s1", "B"), "share_per10k"] / 1e4), log2f["s1", "B", i])
        m = d.groupby("group")["log2_left"].mean()
        assert np.isclose(m["B"] - m["A"], left[i])
        mean = d.groupby("group")["predicted_per10k"].mean()
        lab = lt[lt["gene"] == gene]
        assert np.isclose(lab["contribution_per10k"].sum(), mean["B"] - mean["A"]) and np.isclose(lab["part"].sum(), 1)
        assert lab["contribution_per10k"].abs().is_monotonic_decreasing
    # over the Samples
    summ = E.summarize(r.assign(layer="L"))
    v = r["explained"].to_numpy()[1:]
    assert summ["samples"][0] == 2 and np.isclose(summ["explained_mean"][0], v.mean())
    assert np.isclose(summ["explained_sd"][0], v.std(ddof=1))


def check_half_a_change_reads_75():
    """Half of a log2 change left is 75 % explained (a squared measure): one label carries the gene; its share and its
    rate both double, many Samples per group."""
    counts = {}
    for j in range(40):
        for z, share, rate in (("A", 0.1, 0.02), ("B", 0.2, 0.04)):
            counts[U(f"{z}{j}", z)] = from_rates([share, 1 - share], [[rate, 0.0], [1 - rate, 1.0]])
    r, g, _, _, _ = E.explain(tables(counts), "A", "B", 0, pseudo=1e-6)
    x = by_gene(g).loc["g0"]
    assert abs(x["log2fc"] - 2) < 1e-6 and abs(x["log2fc_left"] - 1) < 0.05, x
    assert abs(x["explained"] - 0.75) < 0.03
    assert E.gene_explained([2.0, 1.0, 1.0, 0.0], [1.0, 1.0, 1.5, 0.0])[:3].tolist() == [0.75, 0.0, -1.25]
    assert np.isnan(E.gene_explained([0.0], [0.0])[0]), "a gene that does not change has no value"
    assert [E._pct(v) for v in (0.7512, -3.0, float("nan"))] == ["75.1 %", "below 0", "empty"]


def check_amounts_and_rates_change_together():
    """The known weakness: every label doubles its rate, a change of 1 that no composition explains, but the profile of
    a label is a mix of both groups, so the change left is 0.79."""
    per = 1e-4
    rate_a, rate_b = np.array([4.0, 1.0]) * per, np.array([8.0, 2.0]) * per
    A = from_rates([0.1, 0.9], [rate_a, 1 - rate_a], 1e9)
    B = from_rates([0.5, 0.5], [rate_b, 1 - rate_b], 1e9)
    _, g, st, lt, _ = E.explain(tables({U("all", "A"): A, U("all", "B"): B}), "A", "B", 0, pseudo=1e-6, genes=["g0"])
    d = st.set_index("group")
    assert np.allclose(d["share_per10k"], [1.3, 5.0]) and np.allclose(d["predicted_per10k"], [1.955, 4.345], atol=1e-3)
    assert np.allclose(lt.set_index("K")["rate_per10k"].loc[[0, 1]], [7.333, 1.357], atol=1e-3)
    x = by_gene(g).loc["g0"]
    assert abs(x["log2fc"] - math.log2(5 / 1.3)) < 1e-4 and abs(x["log2fc_left"] - 0.791) < 1e-3, x
    assert abs(x["explained"] - 0.834) < 1e-3


def check_only_rates():
    """The same composition everywhere, one gene doubled in B. Regions: the Sample is left out of both of its tables,
    so exactly the change is left. Groups of Samples: a prediction leans to the other group, so more is left, and the
    more so the fewer Samples there are."""
    phi = np.array([[0.02, 0.05], [0.48, 0.15], [0.5, 0.8]])
    more = phi.copy()
    more[0] *= 2
    more[1] -= phi[0]
    w = [0.3, 0.7]
    paired = tables({U(f"s{j}", z): from_rates(w, p) for j in range(3) for z, p in (("A", phi), ("B", more))})
    r, g, _, _, _ = E.explain(paired, "A", "B", 0, pseudo=TINY, paired=True)
    g = by_gene(g)
    assert np.allclose(g["log2fc_left"], g["log2fc"], atol=1e-9) and abs(g.loc["g0", "log2fc"] - 1) < 1e-9
    assert np.allclose(g["explained"][:2], 0, atol=1e-8) and np.allclose(r["explained"], 0, atol=1e-8)
    left = {}
    for n in (2, 20):
        t = tables({U(f"{z}{j}", z): from_rates(w, p) for j in range(n) for z, p in (("A", phi), ("B", more))})
        left[n] = by_gene(E.explain(t, "A", "B", 0, pseudo=TINY)[1]).loc["g0", "log2fc_left"]
    assert abs(left[2] - (1 + math.log2(5 / 4))) < 1e-6 and 1 < left[20] < 1.04, left


def check_left_out_of_its_own_profiles():
    """Other gene counts of a Sample, with the same label totals, leave its own prediction as it was; a label that no
    other Sample has takes the overall gene shares of the others."""
    rng = np.random.default_rng(4)
    counts = {U(f"s{j}", z): rng.integers(1, 60, (6, 3)).astype(float) for j in range(3) for z in "AB"}
    base = E.explain(tables(counts), "A", "B", 0, paired=True, genes=["g1", "g4"])[2]
    moved = dict(counts)
    for z in "AB":
        moved[U("s1", z)] = counts[U("s1", z)][::-1]
    after = E.explain(tables(moved), "A", "B", 0, paired=True, genes=["g1", "g4"])[2]
    same = base["sample"] == "s1"
    assert np.allclose(base["predicted_per10k"][same], after["predicted_per10k"][same])
    assert not np.allclose(base["predicted_per10k"][~same], after["predicted_per10k"][~same])
    own = E.explain(tables(counts), "A", "B", 0, paired=True, profiles="own")
    assert set(own[0]["profiles"]) == {"own"} and own[4]["profiles"] == "own"
    # a label of one Sample only
    lone = {u: np.column_stack([c, c[:, 0] if u.sample == "s0" else 0 * c[:, 0]]) for u, c in counts.items()}
    _, _, st, _, info = E.explain(tables(lone), "A", "B", 0, paired=True, genes=["g1"])
    assert info["labels_without_profile"]["n"] == 2
    c = lone[U("s0", "A")]
    P = sum(v for u, v in lone.items() if u.sample != "s0")
    phi = (P + 0.1) / (P.sum(0) + 0.6)
    phi[:, 3] = (P.sum(1) + 0.1) / (P.sum() + 0.6)
    got = st[(st["sample"] == "s0") & (st["group"] == "A")]["predicted_per10k"].iloc[0]
    assert np.isclose(got, 1e4 * (phi @ (c.sum(0) / c.sum()))[1])


def check_profiles_of_a_contrast(tmp):
    """The profiles of a contrast come from the tables of its own two groups, in every design: a further --contrast,
    which reads the tables of a third group, changes no number of the first."""
    rng = np.random.default_rng(12)
    raw = {U(s, z): rng.integers(1, 80, (7, 3)).astype(float) for s in ("s1", "s2", "s3") for z in "ABC"}
    files = {u: write(os.path.join(tmp, f"{u.sample}.{u.group}.tsv"), c) for u, c in raw.items()}
    first = {u: p for u, p in files.items() if u.group != "C"}
    by_sample = {U(f"{u.sample}{u.group}", u.group): p for u, p in files.items()}
    for profiles in ("own", "others"):
        for all_files, some, regions in ((files, first, True),
                                         (by_sample, {u: p for u, p in by_sample.items() if u.group != "C"}, False)):
            kw = dict(min_molecules=1, profiles=profiles, regions=regions, genes=["g1"])
            both, alone = E.run({"L": all_files}, [("A", "B"), ("B", "C")], **kw), E.run({"L": some}, [("A", "B")], **kw)
            for name in ("rows", "genes", "samples", "labels"):
                d = getattr(both, name)
                pd.testing.assert_frame_equal(d[d["contrast"] == "A_vs_B"].reset_index(drop=True), getattr(alone, name))
            assert any("the two groups compared" in x and "A further --contrast does not change them." in x
                       for x in E.notes(both))
    # by hand, --profiles own: the sum over A and B, without C
    e, G = E.PSEUDO, 7
    P = sum(c for u, c in raw.items() if u.group != "C")
    c = raw[U("s2", "B")]
    want = ((P + e) / (P.sum(0) + e * G)) @ (c.sum(0) / c.sum())
    st = E.run({"L": files}, [("B", "C"), ("A", "B")], 1, profiles="own", regions=True, genes=["g1"]).samples
    st = st[(st["contrast"] == "A_vs_B") & (st["sample"] == "s2") & (st["group"] == "B")]
    assert np.isclose(st["predicted_per10k"].iloc[0], 1e4 * want[1])


def check_random_labels():
    """The random labels: a table that is already n(g) m(k) / M gives the same value twice; labels that are the two
    regions explain everything, and so do random ones: this is what the value warns of."""
    rng = np.random.default_rng(9)
    A, B = (E.random_counts(rng.integers(1, 80, (12, 4)).astype(float)) for _ in range(2))
    r = E.explain(tables({U("all", "A"): A, U("all", "B"): B}), "A", "B", 0)[0]
    assert abs(r["explained"][0] - r["explained_random"][0]) < 1e-12
    n = rng.integers(5, 90, (12, 2)).astype(float)
    r = E.explain(tables({U("all", "A"): n * [1, 0], U("all", "B"): n * [0, 1]}), "A", "B", 0, pseudo=TINY)[0]
    assert abs(r["explained"][0] - 1) < 1e-9 and abs(r["explained_random"][0] - 1) < 1e-9


def check_which_genes():
    """--min-molecules counts in each group, a sum below N only by the rounding of the tables passes, the parts of the
    change left add up to 1, and genes without a molecule are not counted."""
    for total, passes in ((9.9999999999, True), (9.99999, True), (9.9999, False), (9.9, False)):
        a = np.array([[total - 3, 3], [300, 100], [80, 200]])
        got = E.explain(tables({U("all", "A"): a, U("all", "B"): a[:, ::-1] + 5}), "A", "B", 10)[1]
        assert ("g0" in set(got["gene"])) == passes and len(got) == 2 + passes, total
        # the same for the rows of single Samples
        r = E.explain(tables({U(s, z): a if z == "A" else a[:, ::-1] + 5 for s in ("s1", "s2") for z in "AB"}), "A", "B",
                      10, paired=True)[0]
        assert r["genes"].tolist() == [3, 2 + passes, 2 + passes], total
    A = np.array([[9.9999999999, 0], [9.5, 0], [300, 100], [80, 200], [0, 0]])
    B = np.array([[20, 5], [70, 9], [100, 300], [90, 90], [0, 0]])
    t = tables({U("all", "A"): A, U("all", "B"): B})
    said = []
    r, g, st, _, info = E.explain(t, "A", "B", 10, genes=["g1", "g2", "g4"],
                                  note=lambda f, *a: said.append(f % a))
    assert sorted(g["gene"]) == ["g0", "g2", "g3"] and r["genes"][0] == 3 and info["genes_with_molecules"] == 4
    assert abs(g["left_share"].sum() - 1) < 1e-12 and g["left_share"].is_monotonic_decreasing
    assert set(st["gene"]) == {"g1", "g2"} and len(said) == 1 and said[0].endswith("not in the genes table: g1")
    assert "No gene has 1000 molecules in both A and B" in stops(E.explain, t, "A", "B", 1000)
    # a Sample without such a gene: an empty row, not a stop, and it is not counted in the summary
    two = {U("s1", "A"): A, U("s1", "B"): B, U("s2", "A"): A / 40, U("s2", "B"): B / 40, U("s3", "A"): A,
           U("s3", "B"): B[:, ::-1]}
    said.clear()
    r = E.explain(tables(two), "A", "B", 20, paired=True, note=lambda f, *a: said.append(f % a))[0]
    assert np.isnan(r["explained"][2]) and "Sample s2" in said[0]
    assert E.summarize(r.assign(layer="L"))["samples"][0] == 2


def write(path, counts, labels=None, genes=None):
    labels = labels if labels is not None else range(counts.shape[1])
    df = pd.DataFrame(counts, columns=[str(k) for k in labels])
    df.insert(0, "gene", genes or [f"g{i}" for i in range(len(df))])
    df.to_csv(path, sep="\t", index=False)
    return str(path)


def check_unlabelled(tmp):
    """The molecules without a label are one more label: the same from --totals and from a column of the tables, also
    spelled -1."""
    rng = np.random.default_rng(2)
    files, with_col, minus, total = {}, {}, {}, []
    for j in range(4):
        u = U(f"s{j}", "AB"[j % 2])
        C, un = rng.integers(1, 90, (5, 2)).astype(float), rng.integers(0, 50, 6).astype(float)
        files[u] = write(os.path.join(tmp, f"{j}.tsv"), C)
        full = np.column_stack([np.vstack([C, [0, 0]]), un])
        with_col[u] = write(os.path.join(tmp, f"{j}.u.tsv"), full, [0, 1, "unlabelled"])
        minus[u] = write(os.path.join(tmp, f"{j}.m.tsv"), full[:, [2, 0, 1]], [-1, 0, 1])
        total += [{"sample": u.sample, "gene": f"g{i}", "count": x} for i, x in enumerate(full.sum(1))]
    tot = os.path.join(tmp, "totals.tsv")
    pd.DataFrame(total + [{"sample": "other", "gene": "g0", "count": 3}]).to_csv(tot, sep="\t", index=False)
    kw = dict(contrasts=[("A", "B")], min_molecules=1, genes=["g5", "g1"])
    a = E.run({"L": files}, totals=tot, **kw)
    for other in (with_col, minus):
        b = E.run({"L": other}, **kw)
        for name in ("rows", "genes", "samples", "labels"):
            pd.testing.assert_frame_equal(getattr(a, name), getattr(b, name))
    assert a.rows["labels"][0] == 2, "unlabelled is not counted as a label"
    assert "unlabelled" in set(a.labels["K"]) and a.genes["unlabelled_share"].between(0, 1).all()
    assert by_gene(a.genes).loc["g5", "unlabelled_share"] == 1, "a gene of the panel that no label holds"
    assert any("one more label" in x for x in E.lines(a))
    none = E.run({"L": files}, **{**kw, "genes": []})
    assert none.genes["unlabelled_share"].isna().all() and any("left out on both sides" in x for x in E.notes(none))
    # stops
    run = lambda f=files, t=tot: E.run({"L": f}, totals=t, **{**kw, "genes": []})  # noqa: E731
    assert "already have an unlabelled column; leave out --totals" in stops(run, with_col)
    d = pd.DataFrame(total)

    def changed(df):
        df.to_csv(os.path.join(tmp, "t2.tsv"), sep="\t", index=False)
        return os.path.join(tmp, "t2.tsv")
    assert "no row for gene g1 in Sample s0" in stops(run, t=changed(d[~((d["sample"] == "s0") & (d["gene"] == "g1"))]))
    assert "gives gene g0 of Sample s0 twice" in stops(run, t=changed(pd.concat([d, d.head(1)])))
    assert "more labelled molecules" in stops(run, t=changed(d.assign(count=1)))
    assert "has no column count" in stops(run, t=changed(d.drop(columns="count")))
    assert "was not found" in stops(run, t=os.path.join(tmp, "none.tsv"))
    assert "--totals counts whole Samples" in stops(E.run, {"L": files}, regions=True, totals=tot, **kw)


def check_reading(tmp):
    """Tables on other genes and labels are put on their union; what is not a count table stops."""
    a = write(os.path.join(tmp, "a.tsv"), np.array([[1.0, 2], [3, 4]]), [2, 0], ["X", "Y"])
    b = write(os.path.join(tmp, "b.tsv"), np.array([[5.0], [6]]), [10], ["Z", "X"])
    t = E.read_tables({U("a", "A"): a, U("b", "B"): b})
    assert t.genes == ["X", "Y", "Z"] and t.labels == [0, 2, 10]
    assert t.counts[U("a", "A")].tolist() == [[2, 1, 0], [4, 3, 0], [0, 0, 0]]
    assert t.counts[U("b", "B")].tolist() == [[0, 0, 6], [0, 0, 0], [0, 0, 5]]
    bad = write(os.path.join(tmp, "c.tsv"), np.array([[1.0, 2]]), [0, "total"])
    assert "column 'total' is not a label number" in stops(E.read_tables, {U("a", "A"): bad})
    bad = write(os.path.join(tmp, "d.tsv"), np.array([[1.0, -2]]))
    assert "a count below 0 or not a number" in stops(E.read_tables, {U("a", "A"): bad})
    empty = write(os.path.join(tmp, "e.tsv"), np.zeros((2, 2)), genes=["X", "Y"])
    for regions, text in ((True, "Region B of Sample b holds no molecule of layer L."),
                          (False, "Sample b holds no molecule of layer L.")):
        assert stops(E.run, {"L": {U("a", "A"): a, U("b", "B"): empty}}, [("A", "B")], 0, regions=regions) == text
    assert "--genes: Q is in no table." in stops(E.run, {"L": {U("a", "A"): a, U("b", "B"): b}}, [("A", "B")], 0,
                                                 genes=["Q", "X"])


def check_what_the_user_gives(tmp):
    """The options: one sentence for each mistake."""
    assert E.parse_layers(["a b=x={sample}.tsv"]) == [("a b", "x={sample}.tsv")]
    assert "--layer takes NAME=TABLES" in stops(E.parse_layers, ["pb.tsv"])
    assert "names 'a' twice" in stops(E.parse_layers, ["a=1", "a=2"])
    assert E.parse_contrasts(["A,B", "B, C"]) == [("A", "B"), ("B", "C")]
    for bad in ("A", "A,A", "A,B,C", "A,"):
        assert "--contrast takes two different names" in stops(E.parse_contrasts, [bad])
    assert E.fill("{x}/{sample}.{region}", U("s", "r")) == "{x}/s.r"
    R, S = [("a", "{sample}.{region}")], [("a", "{sample}")]
    assert E.compares_regions(R) and not E.compares_regions(S)
    assert "the path needs {region}, as in the other layers" in stops(E.compares_regions, R + [("b", "{sample}")])
    assert "needs {region} (to compare regions) or {sample}" in stops(E.compares_regions, [("a", "x")])
    c = [("A", "B"), ("B", "C")]
    assert E.region_units([("a", "{region}")], c) == [U("all", "A"), U("all", "B"), U("all", "C")]
    assert len(E.region_units(R, c, ["s1", "s2"])) == 6
    assert "name the Samples with --samples" in stops(E.region_units, R, c)
    assert "has no {sample}" in stops(E.region_units, [("a", "{region}")], c, ["s1"])
    assert "names s1 twice" in stops(E.region_units, R, c, ["s1", "s1"])
    assert "'all' is kept" in stops(E.region_units, R, c, ["all"])
    groups = {"s1": "A", "s2": "A", "s3": "B", "s4": "C", "s5": "C"}
    assert E.group_units([("A", "C")], groups, "g") == [U("s1", "A"), U("s2", "A"), U("s4", "C"), U("s5", "C")]
    assert "Group B has 1 Sample; each group needs at least two" in stops(E.group_units, c, groups, "g")
    assert len(E.group_units([("A", "B")], groups, "g", "own")) == 3
    assert "names D, which is not a value of g; its values are A, B, C" in stops(E.group_units, [("A", "D")], groups,
                                                                                 "g")
    assert "Give --min-molecules N" in stops(E.check_values, None, 0.1)
    assert "--min-molecules must be 0 or more" in stops(E.check_values, -1, 0.1)
    assert "--pseudocount must be above 0" in stops(E.check_values, 1, 0)
    lst = os.path.join(tmp, "genes.txt")
    with open(lst, "w") as fh:
        fh.write("# mine\nX extra\n\nY\nX\n")
    assert E.gene_list("@" + lst) == ["X", "Y"] and E.gene_list("B, A,B") == ["B", "A"] and E.gene_list(None) == []
    assert "2 of 2 tables of layer a are missing; the first: " in stops(
        E.table_files, [("a", os.path.join(tmp, "no.{sample}.tsv"))], [U("s1", "A"), U("s2", "B")])


def script(*argv):
    r = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "cartoagent_lite", "explained.py"), *argv],
                       capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def check_script(tmp):
    """Both designs from files, and the stops of the script."""
    rng = np.random.default_rng(3)
    for s in ("s1", "s2", "s3", "s4"):
        for tail in ("in", "out", "whole"):
            write(os.path.join(tmp, f"{s}.{tail}.tsv"), rng.integers(5, 200, (8, 3)).astype(float))
    lay = "p=" + os.path.join(tmp, "{sample}.{region}.tsv")
    out = os.path.join(tmp, "out")
    code, text, err = script("--layer", lay, "--samples", "s1,s2,s3", "--contrast", "in,out", "--min-molecules", "5",
                             "--genes", "g1", "--out-dir", out, "--name", "r")
    assert code == 0, err
    assert sorted(os.listdir(out)) == sorted(f"r.explained.{x}" for x in ("tsv", "summary.tsv", "genes.tsv",
                                                                          "samples.tsv", "labels.tsv", "settings.txt"))
    rows = pd.read_csv(os.path.join(out, "r.explained.tsv"), sep="\t")
    assert list(rows.columns) == E.ROW_COLS and rows["sample"].tolist() == ["all", "s1", "s2", "s3"]
    assert set(rows["profiles"]) == {"others"}
    for name, cols in (("summary", E.SUMMARY_COLS), ("genes", E.GENE_COLS), ("samples", E.SAMPLE_COLS),
                       ("labels", E.LABEL_COLS)):
        assert list(pd.read_csv(os.path.join(out, f"r.explained.{name}.tsv"), sep="\t").columns) == cols
    # the change left is said before the fraction; random labels only when the profiles are the tables' own
    assert text.index("log2 change left") < text.index("explained") and "random labels" not in text
    assert "single Samples (mean +- sd of 3)" in text and "it reads 75 %" in err and "No test is made" in err
    code, text, err = script("--layer", lay, "--samples", "s1,s2", "--contrast", "in,out", "--min-molecules", "5",
                             "--profiles", "own", "--out-dir", out, "--name", "own")
    assert code == 0 and "random labels of the same sizes" in text and "same tables they explain" in err, err
    settings = open(os.path.join(out, "own.explained.settings.txt"), encoding="utf-8").read()
    assert "least molecules of a gene in each group: 5" in settings and "s2.out.tsv" in settings
    # groups of Samples
    sheet = os.path.join(tmp, "sheet.tsv")
    pd.DataFrame({"sample": ["s1", "s2", "s3", "s4", "s5"], "condition": ["a", "b", "a", "b", "todo"],
                  "basis": "test"}).to_csv(sheet, sep="\t", index=False)
    whole = "p=" + os.path.join(tmp, "{sample}.whole.tsv")
    args = ["--layer", whole, "--contrast", "a,b", "--out-dir", out, "--name", "g"]
    grouped = args + ["--sample-sheet", sheet, "--group-by", "condition"]
    code, text, err = script(*grouped, "--min-molecules", "5")
    assert code == 0 and "a n=2, b n=2 Samples" in text and "a little too large" in err, err
    assert not os.path.exists(os.path.join(out, "g.explained.summary.tsv"))
    for more, want in ((grouped, "Give --min-molecules N"), (args + ["--min-molecules", "5"], "with --sample-sheet."),
                       (args + ["--min-molecules", "5", "--sample-sheet", sheet], "with --group-by."),
                       (args + ["--min-molecules", "5", "--sample-sheet", sheet, "--group-by", "sex"],
                        "has no column sex; its columns are condition"),
                       (grouped + ["--min-molecules", "5", "--samples", "s1"], "--samples goes with {region}"),
                       (["--layer", lay, "--samples", "s1,s2", "--contrast", "in,out", "--min-molecules", "5",
                         "--group-by", "condition", "--out-dir", out], "leave out the Sample sheet and --group-by")):
        code, text, err = script(*more)
        assert code == 2 and text == "" and err.startswith("error: ") and err.count("\n") == 1 and want in err, err


def main():
    checks = [v for k, v in globals().items() if k.startswith("check_")]
    for check in checks:
        if check.__code__.co_argcount:
            with tempfile.TemporaryDirectory(prefix="explained_") as tmp:
                check(tmp)
        else:
            check()
        print(f"ok  {check.__name__}")
    print(f"{len(checks)} checks passed")


if __name__ == "__main__":
    main()
