#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-10-06 with cartoagent_lite/tissue_domains.py (tissue-domains port plan item 10). OFFLINE:
#   synthetic slide, mocked residue fits, no punkst. SKIPS (exit 0) when numpy/scipy/pandas are absent.
"""cartoagent_lite.tissue_domains end to end on a synthetic slide written as a punkst prep: a hexagon lattice of 6 x 6 blocks (18 x 18
hexagons at 18 um), 24 tissues (12 covering two blocks, 12 alone), two thin strips of their own programs (2 hexagons wide) inside two
blocks, three K = 24 seed fits (2 % label noise each), a K = 26 program fit and its model.

  - one section: the full run, the dry-run warnings, the kit, the home check's defaults and the fine units
  - two offset copies of the section 600 um apart (the copy carries a per-gene batch effect; its labels and program posteriors are
    the original's): two sections everywhere; the kit's nearest neighbour within each section (Amendment 23 item 6) gives the
    one-section class count, so each tissue is one class and one peel bed across both sections (the slide-wide rule cut between
    the copies: one bed per section); the same coarse domains and fine units in both, up to ids; the section id of every row
    agrees across sections.npz, the coarse rows, the fine units, the fragment assignments and the home check's census; the
    record draw and both draws reproduce
  - Amendment 23 item 1 on by default (spec_min 1)
  - resume: a second run skips every stage; a changed config marks its stage and every later one stale and refuses
  - --draw: the draws run separately and the draw of record waits for both; --only refuses without its upstream stage
  - NO-CLEAN-CUT (the same rows read as a 12 um lattice: no block reaches the floor): the kit stage completes, the run stops
    before the peel
  - config errors (unknown / missing keys, two seeds, a non-boolean switch, an unknown noise list) and dry-run errors
  - keys: every setting stales the stage that reads it and the stages after; seed models are not inputs; a moved slide keeps
    its keys (relative paths), a fit replaced in place (another size) does not; draws report their own status; an unfinished
    draw directory from another config refuses; an existing kit (config `kit`) replays the same peel; a declared lattice the
    hex rows do not have stops before the kit; an existing kit without `nn_sections` on a two-section slide draws a warning
    (dry-run and kit stage)
  - Amendment 23 switches: dry-run names the run they give (no a23 block = neither run the amendment defines: warned; both
    deciding switches off = the Amendment 22 identity run: warned; both on = the frozen A23 run)
  - floor descent: the 12 um kit descends to rung 1 and stops before the peel without descended_kit_proceed;
    a kit built under the other floor rule refuses (single-floor NO-CLEAN-CUT under descent, a descended kit under the single
    floor, an existing `kit` too); with descended_kit_proceed the peel takes the kit's integer floor (9 um, rung 2)

Run: python3 tests/test_tissue_domains.py
"""
import contextlib
import gzip
import io
import json
import os
import shutil
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

try:
    import numpy as np
    import pandas as pd
    import scipy  # noqa: F401
except ImportError:
    print("SKIP test_tissue_domains: numpy/scipy/pandas not available in this interpreter")
    sys.exit(0)

from cartoagent_lite import tissue_domains as TD  # noqa: E402

NB, BS, K, KF, PITCH = 6, 18, 24, 26, 18.0
FT, FS = 60, 16                          # tissue genes, strip genes
F = FT + FS
OFF = NB * BS * PITCH + 600.0            # the copy's x offset (raw units = um): 600 um of glass
QUIET = contextlib.redirect_stdout


def section_design(rng):
    """One section: per row (ii, jj, x, y, block, tissue, seed label, program, strip mask); tissue profiles, strip profiles, jitter."""
    n = NB * BS
    ii, jj = (a.ravel() for a in np.meshgrid(np.arange(n), np.arange(n)))
    x = (ii + 0.5 * (jj % 2)) * PITCH
    y = jj * 15.588
    blk = (jj // BS) * NB + ii // BS
    lab = (blk % K).astype(np.int16)                            # neighbouring blocks never share a label
    tis = rng.permutation(np.r_[np.repeat(np.arange(12), 2), np.arange(12, 24)])[blk]
    base = np.ones((24, F))
    for t in range(24):
        base[t, rng.choice(FT, 8, replace=False)] += 6.0
    strip_p = np.ones((2, F))
    for s in range(2):
        strip_p[s, FT + 8 * s: FT + 8 * (s + 1)] += 6.0
    base /= base.sum(1, keepdims=True); strip_p /= strip_p.sum(1, keepdims=True)
    jit = np.exp(rng.normal(0, 0.12, (NB * NB, F)))
    strip = np.full(len(x), -1)
    for s, b in enumerate((7, 26)):                             # a 14-hexagon x 2-row strip inside blocks 7 and 26
        bj, bi = divmod(b, NB)
        strip[(jj >= bj * BS + 8) & (jj < bj * BS + 10) & (ii >= bi * BS + 2) & (ii < bi * BS + 16)] = s
    return dict(ii=ii, jj=jj, x=x, y=y, blk=blk, lab=lab, tis=tis, base=base, strip_p=strip_p, jit=jit, strip=strip)


def lam_of(S):
    lam = S["base"][S["tis"]] * S["jit"][S["blk"]] * 50
    st = S["strip"] >= 0
    lam[st] = 0.4 * lam[st] + 0.6 * S["strip_p"][S["strip"][st]] * 50
    return lam


def family_block(S):
    """A block of a two-block tissue whose other block is >= 2 blocks away (separate coarse domains of one bed), no strip."""
    for t in range(12):
        b = sorted(set(S["blk"][S["tis"] == t].tolist()))
        (r0, c0), (r1, c1) = divmod(b[0], NB), divmod(b[1], NB)
        if max(abs(r0 - r1), abs(c0 - c1)) >= 2 and not {7, 26} & set(b):
            return b[0]
    raise AssertionError("no two-block tissue with separate blocks")


def write_slide(d, copies, seed=11, family=False):
    """Write the punkst prep + fits for `copies` offset copies into d; return the config dict and the per-row copy index.
    family: program 25 at 0.25 over one block of a two-block tissue (a coarse family: its domain reaches the C1 floor, the bed
    averaged over both blocks does not)."""
    rng = np.random.default_rng(seed)
    S = section_design(rng)
    n1 = len(S["x"])
    lam1 = lam_of(S)
    lams = [lam1]
    if copies == 2:
        lams.append(lam1 * np.exp(rng.normal(0, 0.35, F)))      # per-gene batch effect on the copy
    cnt = np.concatenate([rng.poisson(l) for l in lams])
    cp = np.repeat(np.arange(copies), n1)
    x = np.concatenate([S["x"] + c * OFF for c in range(copies)])
    y = np.tile(S["y"], copies)
    keys = [f"{i:08x}" for i in range(len(x))]
    os.makedirs(d, exist_ok=True)
    with open(f"{d}/hex.txt", "w") as fh:
        for i in range(len(x)):
            nz = np.flatnonzero(cnt[i])
            fh.write(f"{keys[i]}\t{x[i]:.4f}\t{y[i]:.4f}\t{len(nz)}\t{cnt[i].sum()}\t" + "\t".join(f"{g} {cnt[i, g]}" for g in nz) + "\n")
    json.dump(dict(n_units=len(x), n_features=F, dictionary={f"g{g}": g for g in range(F)}), open(f"{d}/hex.json", "w"))
    with open(f"{d}/features.tsv", "w") as fh:
        fh.write("#feature\tcount\n" + "".join(f"g{g}\t{cnt[:, g].sum()}\n" for g in range(F)))
    lab = np.tile(S["lab"], copies)
    seeds = []
    for s in (1, 2, 3):
        flip = rng.random(n1) < 0.02
        noise = rng.integers(0, K, n1)
        ls = np.tile(np.where(flip, noise, S["lab"]), copies)
        p = f"{d}/k24_s{s}.results.tsv"
        with open(p, "w") as fh:
            fh.write("#random_key\tx\ty\t" + "\t".join(map(str, range(K))) + "\n")
            for i in range(len(x)):
                q = np.full(K, 0.01); q[ls[i]] = 0.77
                fh.write(f"{keys[i]}\t{x[i]:.4f}\t{y[i]:.4f}\t" + "\t".join(f"{v:.3f}" for v in q) + "\n")
        seeds.append(p)
    tis, strip = np.tile(S["tis"], copies), np.tile(S["strip"], copies)
    P = np.full((len(x), KF), 0.25 / (KF - 1))
    P[np.arange(len(x)), tis] = 0.75
    st = strip >= 0
    P[st] = 0.1 / (KF - 2); P[st, tis[st]] = 0.3; P[np.flatnonzero(st), 24 + strip[st]] = 0.6
    if family:
        fb = np.tile(S["blk"] == family_block(S), copies)
        P[fb, tis[fb]] = 0.5; P[fb, 25] = 0.25
    with open(f"{d}/fine.results.tsv", "w") as fh:
        fh.write("#random_key\tx\ty\t" + "\t".join(map(str, range(KF))) + "\n")
        for i in range(len(x)):
            fh.write(f"{keys[i]}\t{x[i]:.4f}\t{y[i]:.4f}\t" + "\t".join(f"{v:.5f}" for v in P[i]) + "\n")
    mass = ((P / P.sum(1, keepdims=True)) * cnt.sum(1)[:, None]).sum(0)
    B = np.vstack([S["base"], S["strip_p"]]).T * mass[None, :]    # genes x programs; column mass = theta x molecules (rho check)
    with open(f"{d}/fine.model.tsv", "w") as fh:
        fh.write("Feature\t" + "\t".join(map(str, range(KF))) + "\n")
        for g in range(F):
            fh.write(f"g{g}\t" + "\t".join(f"{v:.4f}" for v in B[g]) + "\n")
    kidx = {k: i for i, k in enumerate(keys)}

    def fit(hexr, metar, feat, k, sd, prefix):                  # mocked residue fit: the block label of every row
        rows = [l.split("\t", 3) for l in open(hexr)]
        os.makedirs(os.path.dirname(prefix), exist_ok=True)
        with open(f"{prefix}.results.tsv", "w") as fh:
            fh.write("#random_key\tx\ty\t" + "\t".join(map(str, range(k))) + "\n")
            for r in rows:
                q = np.full(k, 0.01); q[lab[kidx[r[0]]] % k] = 0.77
                fh.write(f"{r[0]}\t{r[1]}\t{r[2]}\t" + "\t".join(f"{v:.3f}" for v in q) + "\n")
        return f"{prefix}.results.tsv"

    cfg = dict(name="syn", out=f"{d}/out", hex="hex.txt", meta="hex.json", features="features.tsv",
               seeds=[{"results": os.path.basename(p)} for p in seeds],
               fine={"results": "fine.results.tsv", "model": "fine.model.tsv"}, lattice_um=PITCH, units_per_um=1.0,
               sections="auto", thin={"n_null": 2, "seed": 0}, punkst="/nonexistent/punkst",
               profile="pup_xenium5k")      # the assertions below were written for the pup defaults: that profile, named
    return cfg, cp, fit, x, y


def write_cfg(d, cfg, name="config.json"):
    p = os.path.join(d, name)
    json.dump(cfg, open(p, "w"), indent=1)
    return p


def run(cfg_path, fit, **kw):
    with QUIET(io.StringIO()):
        return TD.run(TD.load_config(cfg_path), fit=fit, log=lambda m: None, **kw)


def same_partition(a, b):
    """a and b label the same rows the same way up to a renaming (-1 = no label, kept as is)."""
    if not np.array_equal(a < 0, b < 0):
        return False
    pairs = set(zip(a[a >= 0].tolist(), b[b >= 0].tolist()))
    return len(pairs) == len({p[0] for p in pairs}) == len({p[1] for p in pairs})


def test_one_section(tmp):
    d = f"{tmp}/one"
    cfg, _, fit, _, _ = write_slide(d, 1)
    pa = write_cfg(d, dict(cfg, out="out_auto"), "auto.json")
    with QUIET(io.StringIO()):
        errs, warns, _ = TD.dry_run(pa, log=lambda m: None)
    assert not errs, errs
    assert any("punkst" in w for w in warns), warns
    # no a23 block: the defaults (item 1 on, item 2 off) are neither run Amendment 23 defines, and dry-run says so
    assert any("neither the Amendment 22 identity run" in w and "specific=True, enrichment_remainder=False" in w
               for w in warns), warns
    run(pa, fit)
    kit = TD.read_marker(f"{d}/out_auto/kit")["info"]
    assert kit["cut"] is not None and kit["n_domains"] == NB * NB and kit["n_sections"] == 1, kit
    st = json.load(open(f"{d}/out_auto/home/STATUS.json"))
    assert st["specific"] is True and st["spec_min"] == 1, "Amendment 23 item 1 is on by default in the orchestrator"
    assert st["a24_exact"] is True and st["exact_alpha"] == 1e-6, "Amendment 24a is on by default with item 1"
    thin = dict(json.load(open(f"{d}/out_auto/thin/summary.json")), kit_classes=sum(1 for _ in open(f"{d}/out_auto/kit/classes.tsv")) - 1)
    assert thin["n_sections"] == 1 and thin["admitted"] >= 2, thin
    units = [l.split("\t") for l in open(f"{d}/out_auto/thin/thin_units.tsv")][1:]
    assert {"24", "25"} <= {u[1] for u in units}, "both strips are fine units"
    return thin


def test_two_sections(tmp, one_kit_classes):
    d = f"{tmp}/two"
    cfg, cp, fit, x, y = write_slide(d, 2)
    p = write_cfg(d, cfg)
    with QUIET(io.StringIO()):
        errs, _, _ = TD.dry_run(p, log=lambda m: None)
    assert not errs, errs
    run(p, fit)
    out = f"{d}/out"
    n1 = int((cp == 0).sum())
    ncl = sum(1 for _ in open(f"{out}/kit/classes.tsv")) - 1
    assert ncl == one_kit_classes, (ncl, one_kit_classes)          # the one-section class count: classes span both sections
    # sections: the two copies
    z = np.load(f"{out}/sections/sections.npz")
    sec = z["section"]
    assert np.array_equal(sec, cp), "sections auto: one section per copy"
    km = TD.read_marker(f"{out}/kit")["info"]
    assert km["cut"] is not None and km["n_sections"] == 2, km   # nearest neighbour within each section (Amendment 23 item 6)
    assert "nn_sections\t2" in open(f"{out}/kit/kit_report.txt").read()
    # an existing kit without nn_sections (Amendment 22's slide-wide rule) on this two-section slide: dry-run and the kit
    # stage warn; the kit built here (nn_sections 2) does not draw the warning
    shutil.copytree(f"{out}/kit", f"{d}/kit_a22")
    with open(f"{d}/kit_a22/kit_report.txt", "w") as fh:
        fh.write("".join(l for l in open(f"{out}/kit/kit_report.txt") if not l.startswith("nn_sections")))
    np.savetxt(f"{d}/sec_ids.txt", np.load(f"{out}/sections/sections.npz")["section"], fmt="%d")
    for kdir, ids, want in (("kit_a22", "sec_ids.txt", "the slide holds 2 sections"),
                            ("kit_a22", "auto", "if the slide holds several sections"), ("out/kit", "sec_ids.txt", None)):
        pk = write_cfg(d, dict(cfg, out="out_k22", kit=kdir, sections=ids), "kit22.json")
        with QUIET(io.StringIO()):
            errs_k, warns_k, _ = TD.dry_run(pk, log=lambda m: None)
        hit = [w for w in warns_k if "nn_sections" in w]
        assert not errs_k and (bool(hit) and want in hit[0] if want else not hit), (kdir, ids, errs_k, warns_k)
    msgs = []
    with QUIET(io.StringIO()):
        TD.run(TD.load_config(write_cfg(d, dict(cfg, out="out_k22", kit="kit_a22"), "kit22.json")), fit=fit,
               log=msgs.append, until="kit")
    assert any(m.startswith("WARNING kit: the slide holds 2 sections") for m in msgs), msgs
    for p_ in ("out_k22", "kit_a22", "sec_ids.txt", "kit22.json"):
        (shutil.rmtree if os.path.isdir(f"{d}/{p_}") else os.remove)(f"{d}/{p_}")
    # peel: both draws, the record draw, the same beds per section
    pm = TD.read_marker(f"{out}/peel")["info"]
    assert pm["record_draw"] == "draw1", pm                                   # identical draws (mocked fits): ties go to draw 1
    rows = {n: np.load(f"{out}/peel/draw{n}/peel_syn_rows.npz") for n in (1, 2)}
    assert np.array_equal(rows[1]["bed"], rows[2]["bed"]), "mocked fits: both draws give the same beds"
    bed, intis = rows[1]["bed"].astype(int), rows[1]["intissue"]
    assert np.array_equal(intis[:n1], intis[n1:]), "the per-section in-tissue cut keeps the same rows in both copies"
    assert same_partition(bed[:n1], bed[n1:]), "the same peel beds in both sections"
    assert np.array_equal(bed[:n1], bed[n1:]), "one tissue, one bed across sections (classes slide-wide, NN within sections)"
    # coarse: section ids on the fine rows agree with the hex rows; the same coarse domains per section
    cz = np.load(f"{out}/coarse/coarse_inputs.npz")
    cxy, csec, cdom = cz["xy"], cz["sec"], cz["coarse_dom"]
    assert np.array_equal(csec, (cxy[:, 0] >= OFF - 300).astype(int)), "coarse rows: section ids by position"
    a, b = csec == 0, csec == 1
    assert np.allclose(cxy[b] - [OFF, 0], cxy[a]), "fine rows in copy order"
    assert same_partition(cdom[a], cdom[b]), "the same coarse domains in both sections"
    # thin: two sections; the same fine units per section; unit and fragment rows carry their position's section
    summ = json.load(open(f"{out}/thin/summary.json"))
    assert summ["n_sections"] == 2, summ["n_sections"]
    units = {l.split("\t")[0]: l.split("\t")[1] for l in open(f"{out}/thin/thin_units.tsv").readlines()[1:]}
    asg = [l.rstrip("\n").split("\t") for l in gzip.open(f"{out}/thin/thin_assignments.tsv.gz", "rt").readlines()[1:]]
    per = {0: set(), 1: set()}
    by_unit = {}
    for xs, ys, u in asg:
        xv = float(xs); s = int(xv >= OFF - 300)
        by_unit.setdefault(u, set()).add(s)
        per[s].add((units[u], round(xv - s * OFF, 2), ys))
    assert all(len(v) == 1 for v in by_unit.values()), "a fine unit lies in one section"
    assert per[0] and per[0] == per[1], "the same fine units (program, hexagons) in both sections"
    assert {"24", "25"} <= {p_ for p_, _, _ in per[0]}, "both strips are fine units in each section"
    for l in gzip.open(f"{out}/thin/fragment_assignments.tsv.gz", "rt").readlines()[1:]:
        xs, _, _, s = l.rstrip("\n").split("\t")
        assert int(s) == int(float(xs) >= OFF - 300), "fragment rows carry their position's section"
    # home: the census used the same section ids, two sections
    cz_ = np.load(f"{out}/home/census/census.npz")
    assert cz_["n_rows"].tolist() == np.bincount(sec).tolist(), "home check: the census used the slide's section ids"
    st = json.load(open(f"{out}/home/STATUS.json"))
    assert st["n_sections"] == 2 and "home_kept" in st, st
    hv = open(f"{out}/home/home_verdicts.tsv").read().splitlines()
    assert hv[0].split("\t")[:3] == ["ds", "factor", "bed"] and len(hv) > 1, hv[:2]
    assert {"T24", "T25"} <= {r.split("\t")[2] for r in hv[1:]}, "each strip's own pair is in the home table"
    assert os.path.exists(f"{out}/home/region_composition.tsv") and os.path.exists(f"{out}/home/large_domains.tsv.gz")
    assert "large" in st["home_kept"], st
    from cartoagent_lite import td_figures
    figs = td_figures.run(TD.load_config(p), log=lambda *_: None)          # report only: draws from the finished outputs
    assert figs and all(os.path.getsize(f) > 0 for f in figs) and figs[0].endswith("figures/overview.png"), figs
    assert "background_flagged" in st and os.path.exists(f"{out}/home/background_flags.tsv"), st
    pl = pd.read_csv(f"{out}/home/fragment_pools_labelled.tsv", sep="\t")   # report only: kind / borderline / background per pool
    assert len(pl) == len(pd.read_csv(f"{out}/thin/fragment_pools.tsv", sep="\t")) and set(pl.kind) <= {"structure_fragments", "dispersed"}, pl
    # resume: everything skips; a changed config refuses
    msgs = []
    with QUIET(io.StringIO()):
        TD.run(TD.load_config(p), fit=fit, log=msgs.append)
    assert sum("skipped" in m for m in msgs) == len(TD.STAGES), msgs
    assert set(TD.status(TD.load_config(p)).values()) == {"done"}, TD.status(TD.load_config(p))
    p2 = write_cfg(d, dict(cfg, thin={"n_null": 3, "seed": 0}), "changed.json")
    st2 = TD.status(TD.load_config(p2))
    assert st2["thin"] == "stale" and st2["home"] == "stale" and st2["coarse"] == "done", st2
    # every switch / setting marks the stage that reads it stale (and only the stages after it)
    first_stale = {("a23", "molecules_report"): "coarse", ("a23", "enrichment_remainder"): "thin", ("a23", "specific"): "home",
                   ("a24", "exact"): "home",
                   ("home", "chunk"): "home", ("home", "rho_check"): "home", ("sections_gap_um", None): "sections",
                   ("sections_min_mm2", None): "sections", ("k", None): "kit", ("floor_area_um2", None): "peel"}
    for (k, sub), stage in first_stale.items():
        val = {"chunk": 1000, "rho_check": False, "specific": False, "exact": False}.get(sub, True) if sub else {"k": 23, "floor_area_um2": 5e4}.get(k, 50.0)
        c2 = dict(cfg, **{k: {sub: val}}) if sub else dict(cfg, **{k: val})
        st_ = TD.status(TD.load_config(write_cfg(d, c2, "toggle.json")))
        i = TD.STAGES.index(stage)
        before = [s_ for s_ in TD.STAGES[:i] if not (s_ == "sections" and stage == "kit")]
        assert st_[stage] == "stale" and all(st_[s_] == "done" for s_ in before), (k, sub, st_)
        assert all(st_[s_] == "stale" for s_ in TD.STAGES[i:] if TD.UPSTREAM[s_] or s_ == stage), (k, sub, st_)
    # Amendment 24a folds into the home key only while it acts: with item 1 off, a24.exact true or false is one key (a home
    # stage built before Amendment 24 keeps its key under 24a off)
    k_off = [TD.stage_key(TD.load_config(write_cfg(d, dict(cfg, a23={"specific": False}, **({"a24": {"exact": e}} if e is not None else {})),
                                                   "a24.json")), "home") for e in (None, True, False)]
    assert len(set(k_off)) == 1, k_off
    # seed models are read by no stage; a fit replaced in place (another size) is a change; a slide restored elsewhere is not
    c3 = dict(cfg, seeds=[{"results": s_["results"], "model": "nosuch.model.tsv"} for s_ in cfg["seeds"]])
    assert set(TD.status(TD.load_config(write_cfg(d, c3, "models.json"))).values()) == {"done"}
    d2 = f"{tmp}/two_moved"
    shutil.copytree(d, d2)
    assert set(TD.status(TD.load_config(f"{d2}/config.json")).values()) == {"done"}, "relative paths: the moved slide keeps its keys"
    with open(f"{d2}/fine.results.tsv", "a") as fh:
        fh.write("")
    open(f"{d2}/fine.model.tsv", "a").write("\n")
    st_m = TD.status(TD.load_config(f"{d2}/config.json"))
    assert st_m["peel"] == "done" and st_m["coarse"] == "stale" and st_m["home"] == "stale", st_m
    shutil.rmtree(d2)
    try:
        run(p2, fit)
        raise RuntimeError("a stage built from another config must refuse")
    except SystemExit as e:
        assert "different config" in str(e), e
    return summ


def test_draws_and_config(tmp):
    d = f"{tmp}/draws"
    cfg, _, fit, _, _ = write_slide(d, 1, seed=5)
    p = write_cfg(d, cfg)
    c = TD.load_config(p)
    run(p, fit, until="peel", draw=2)
    assert TD.read_marker(f"{c['out']}/peel/draw2") is not None and TD.read_marker(f"{c['out']}/peel") is None, \
        "one draw done: no draw of record yet"
    try:
        run(p, fit, only="coarse")
        raise RuntimeError("--only coarse without the peel stage must refuse")
    except SystemExit as e:
        assert "has not run" in str(e), e
    st_d = TD.status(c)
    assert st_d["peel.draw2"] == "done" and st_d["peel.draw1"] == "pending" and st_d["peel"] == "pending", st_d
    # an unfinished draw directory left by another config is refused, not resumed (its residue fits would be reused)
    os.makedirs(f"{c['out']}/peel/draw1/r1", exist_ok=True)
    json.dump({"key": "0000000000000000"}, open(f"{c['out']}/peel/draw1/.BUILDING.json", "w"))
    try:
        run(p, fit, until="peel", draw=1)
        raise RuntimeError("an unfinished build from another config must refuse")
    except SystemExit as e:
        assert "UNFINISHED" in str(e), e
    shutil.rmtree(f"{c['out']}/peel/draw1")
    run(p, fit, until="peel", draw=1)
    assert TD.read_marker(f"{c['out']}/peel")["info"]["record_draw"] == "draw1", "both draws done -> the draw of record"
    assert not os.path.exists(f"{c['out']}/peel/draw1/.BUILDING.json"), "a finished build drops its .BUILDING.json"
    # an existing kit, used as is: the same peel draw as the kit built from the seeds
    pk = write_cfg(d, dict(cfg, out="out_kit", kit="out/kit"), "kit.json")
    with QUIET(io.StringIO()):
        errs_k, warns_k, _ = TD.dry_run(pk, log=lambda m: None)
    assert not errs_k and any("used as is" in w for w in warns_k), (errs_k, warns_k)
    run(pk, fit, until="peel", draw=1)
    assert TD.read_marker(f"{d}/out_kit/kit")["info"]["source"].endswith("/out/kit")
    assert open(f"{d}/out_kit/kit/seeds.tsv").read() == open(f"{d}/out/kit/seeds.tsv").read(), "a copied kit keeps its seed record"
    ck = TD.load_config(pk); k0 = TD.stage_key(ck, "kit")          # an edited seed record stales the copied kit (Codex, 2b450c0)
    with open(f"{d}/out/kit/seeds.tsv", "a") as fh:
        fh.write("other\t/x\t1\t0\n")
    assert TD.stage_key(TD.load_config(pk), "kit") != k0, "seeds.tsv must be part of an existing kit's stage key"
    za, zb = np.load(f"{c['out']}/peel/draw1/peel_syn_rows.npz"), np.load(f"{d}/out_kit/peel/draw1/peel_syn_rows.npz")
    assert all(np.array_equal(za[k], zb[k]) for k in za.files), "the copied kit gives the same peel"
    # a declared lattice the hex rows do not have (a Stereo-seq slide without units_per_um): refused before the kit
    p9 = write_cfg(d, dict(cfg, out="out9", lattice_um=9.0), "l9.json")
    with QUIET(io.StringIO()):
        errs9, _, _ = TD.dry_run(p9, log=lambda m: None)
    assert any("measured pitch" in e for e in errs9), errs9
    for kw in (dict(only="sections"), dict(until="kit")):
        try:
            run(p9, fit, **kw)
            raise RuntimeError("a wrong lattice must stop")
        except SystemExit as e:
            assert "measured pitch" in str(e), e
    try:                                         # the kit reads the sections stage's ids (Amendment 23 item 6): it needs that stage
        run(p9, fit, only="kit")
        raise RuntimeError("--only kit without the sections stage must refuse")
    except SystemExit as e:
        assert "'sections' has not run" in str(e), e
    # NO-CLEAN-CUT: the same rows read as a 12 um lattice (floor 450 > every 324-hexagon block) under the single floor
    # (floor_descent false) -> the kit completes, the peel stops
    p12 = write_cfg(d, dict(cfg, out="out12", lattice_um=12.0, units_per_um=1.5, floor_descent=False), "l12.json")
    try:
        run(p12, fit)
        raise RuntimeError("a NO-CLEAN-CUT kit must stop the pipeline before the peel")
    except SystemExit as e:
        assert "NO-CLEAN-CUT" in str(e), e
    st12 = TD.status(TD.load_config(p12))
    assert st12["kit"] == "done" and st12["peel"] == "pending" and TD.read_marker(f"{d}/out12/kit")["info"]["cut"] is None, st12
    assert "floor_rung" not in open(f"{d}/out12/kit/kit_report.txt").read()
    # floor descent is in no stage key: the same kit stage under floor_descent true is refused (a single-floor NO-CLEAN-CUT
    # kit, PR #36's outcome on a slide of small pieces), in run and in dry-run, with the keys unchanged
    p12d = write_cfg(d, dict(cfg, out="out12", lattice_um=12.0, units_per_um=1.5), "l12d.json")
    assert TD.stage_key(TD.load_config(p12d), "kit") == TD.stage_key(TD.load_config(p12), "kit")
    try:
        run(p12d, fit)
        raise RuntimeError("a single-floor NO-CLEAN-CUT kit must be refused under floor descent")
    except SystemExit as e:
        assert "single-floor rule" in str(e) and "move" in str(e), e
    with QUIET(io.StringIO()):
        _, w12, _ = TD.dry_run(p12d, log=lambda m: None)
    assert any("single-floor rule" in w and "run refuses" in w for w in w12), w12
    pkk = write_cfg(d, dict(cfg, out="out12k", lattice_um=12.0, units_per_um=1.5, kit="out12/kit"), "l12k.json")
    try:                                          # the same rule on an existing kit given as `kit`
        run(pkk, fit, until="kit")
        raise RuntimeError("an existing single-floor NO-CLEAN-CUT kit must be refused under floor descent")
    except SystemExit as e:
        assert "single-floor rule" in str(e) and "rebuild that kit" in str(e), e
    # floor descent on (the default): the 12 um kit steps down to 225 hexagons (rung 1), cuts, and stops before the peel
    # until descended_kit_proceed; the same kit under floor_descent false is refused
    p12e = write_cfg(d, dict(cfg, out="out12e", lattice_um=12.0, units_per_um=1.5), "l12e.json")
    try:
        run(p12e, fit)
        raise RuntimeError("a descended kit must stop before the peel without descended_kit_proceed")
    except SystemExit as e:
        assert "descended to rung 1 (225 hexagons)" in str(e) and "class_sections.tsv" in str(e), e
    ki = TD.read_marker(f"{d}/out12e/kit")["info"]
    assert ki["floor_rung"] == 1 and ki["floor"] == 225 and ki["cut"] is not None, ki
    assert os.path.exists(f"{d}/out12e/kit/class_sections.tsv") and os.path.exists(f"{d}/out12e/kit/class_seed_ari.tsv")
    st12e = TD.status(TD.load_config(p12e))
    assert st12e["kit"] == "done" and st12e["peel.draw1"] == "pending", st12e
    p12f = write_cfg(d, dict(cfg, out="out12e", lattice_um=12.0, units_per_um=1.5, floor_descent=False), "l12f.json")
    try:
        run(p12f, fit)
        raise RuntimeError("a descended kit must be refused under the single floor")
    except SystemExit as e:
        assert "built under floor descent (floor_rung 1)" in str(e), e
    # descended_kit_proceed: the peel runs at the KIT's integer floor (9 um at 2 units/um: 800 / 400 / 200 hexagons, the
    # 324-hexagon blocks first reach rung 2); a second rounding of the area could differ by one (12 um rung 2 sits on 112.5)
    from cartoagent_lite import kit as K_, peel as P_
    assert K_.area_floor(12.0, K_.kit_params("pup_xenium5k")["area_floor_um2"] / 4, profile="pup_xenium5k") == 113
    p9d = write_cfg(d, dict(cfg, out="out9d", lattice_um=9.0, units_per_um=2.0, descended_kit_proceed=True), "l9d.json")
    p9n = write_cfg(d, dict(cfg, out="out9d", lattice_um=9.0, units_per_um=2.0, descended_kit_proceed=False), "l9n.json")
    with QUIET(io.StringIO()):
        _, w9, _ = TD.dry_run(p9d, log=lambda m: None)
    assert any("without a ruling" in w for w in w9), w9
    seen, orig_run = [], P_.run
    def spy(*a, **kw):
        seen.append(kw.get("floor_hex"))
        return orig_run(*a, **kw)
    P_.run = spy
    try:
        run(p9d, fit, until="peel", draw=1)
    finally:
        P_.run = orig_run
    try:                                          # a cached draw must not carry the peel past descended_kit_proceed false
        run(p9n, fit, until="peel", draw=1)
        raise RuntimeError("a cached descended peel draw was reused without descended_kit_proceed")
    except SystemExit as e:
        assert "descended to rung" in str(e), e
    k9 = TD.read_marker(f"{d}/out9d/kit")["info"]
    assert k9["floor_rung"] == 2 and k9["floor"] == 200 and seen == [200], (k9, seen)
    rounds = open(f"{d}/out9d/peel/draw1/peel_syn_rounds.tsv").read()
    assert TD.read_marker(f"{d}/out9d/peel/draw1") is not None and rounds, "the peel ran on the descended kit"
    # config validation and dry-run errors
    for bad, msg in ((dict(cfg, bogus=1), "unknown keys"), (dict(cfg, floor_descent="yes"), "floor_descent is true / false"),
                     (dict(cfg, descended_kit_proceed=1), "descended_kit_proceed is true / false"), ({k: v for k, v in cfg.items() if k != "fine"}, "missing required"),
                     (dict(cfg, seeds=cfg["seeds"][:2]), "three"), (dict(cfg, a23={"specific": "yes"}), "true / false"),
                     (dict(cfg, a24={"exact": 1}), "a24: switches are true / false"), (dict(cfg, a24={"rare": True}), "a24: unknown"),
                     (dict(cfg, noise={"knownnoise": "x.tsv"}), "noise: unknown")):
        try:
            TD.load_config(write_cfg(d, bad, "bad.json"))
            raise RuntimeError(f"config must be refused: {msg}")
        except ValueError as e:
            assert msg in str(e), (msg, e)
    open(f"{d}/noise.tsv", "w").write("fac\n1\n")
    with QUIET(io.StringIO()):
        errs, _, _ = TD.dry_run(write_cfg(d, dict(cfg, seeds=[{"results": "fine.results.tsv"}] * 3, noise={"known_noise": "noise.tsv"},
                                                     sections="nosuch.txt"), "bad.json"), log=lambda m: None)
    assert any("not a K = 24" in e for e in errs) and any("noise.known_noise" in e for e in errs) \
        and any("sections: missing" in e for e in errs), errs
    lines = open(f"{d}/fine.results.tsv").read().split("\n", 1)          # program ids that are not 0..K-1
    open(f"{d}/fine_ids.results.tsv", "w").write("#random_key\tx\ty\t" + "\t".join(str(i + 1) for i in range(KF)) + "\n" + lines[1])
    with QUIET(io.StringIO()):
        errs, _, _ = TD.dry_run(write_cfg(d, dict(cfg, fine={"results": "fine_ids.results.tsv", "model": "fine.model.tsv"}), "bad.json"),
                                log=lambda m: None)
    assert any("0..K-1" in e for e in errs), errs
    with QUIET(io.StringIO()):
        rc = TD.main(["dry-run", "--config", p])
    assert rc == 0
    with QUIET(io.StringIO()):                    # the single floor is a deliberate, warned choice
        _, wf, _ = TD.dry_run(write_cfg(d, dict(cfg, floor_descent=False), "nofd.json"), log=lambda m: None)
    assert any("frozen single-floor rule (PR #36 behaviour)" in w for w in wf), wf
    notes = []
    with QUIET(io.StringIO()):
        TD.dry_run(p, log=notes.append)
    assert any(n.startswith("kit floor: rung 0 = 200 hexagons") and "smallest section (11664 hexagons)" in n
               and "descends to AREA_FLOOR/2, /4 (100, 50 hexagons)" in n for n in notes), notes


# PR #36 (9948d8b) STAGE_KEYS and stage_key document, frozen here: the floor-descent keys must not move a single stage key
def test_presence_rule_key(tmp):
    """presence_rule: absent == "3x" (the pre-v1 record, the orchestrator default) on every stage key; "v1" changes the home key
    only (its outputs change: kept = program supported); any other value refuses."""
    d = f"{tmp}/one"
    raw = json.load(open(f"{d}/auto.json"))
    c0 = TD.load_config(f"{d}/auto.json")
    c3 = TD.load_config(write_cfg(d, dict(raw, presence_rule="3x"), "pr3.json"))
    cv = TD.load_config(write_cfg(d, dict(raw, presence_rule="v1"), "prv1.json"))
    from cartoagent_lite import profiles
    assert c0["presence_rule"] == "3x" == profiles.load("pup_xenium5k").get("tissue_domains", "presence_rule") \
        and cv["presence_rule"] == "v1"
    for s in TD.STAGES:
        same = TD.stage_key(c0, s) == TD.stage_key(c3, s)
        assert same, s
        assert (TD.stage_key(c0, s) == TD.stage_key(cv, s)) == (s != "home"), s
    try:
        TD.load_config(dict(raw, presence_rule="relcap"))
        raise AssertionError("an unknown presence_rule was accepted")
    except ValueError as e:
        assert "presence_rule" in str(e), e


def test_td_figures_units():
    """Fix round 2 item 4: td_figures.run_files has no 1.0 units default: None = the profile's thin_tier.units_per_um
    (MOSTA 2.0), neither refuses (ProfileRequired) before any file is read."""
    from cartoagent_lite import profiles
    from cartoagent_lite import td_figures as F
    try:
        F.run_files("no_rows.npz", "no_beds.tsv", "no_home", "no_out", "x", 18.0)
    except profiles.ProfileRequired as e:
        assert "thin_tier.units_per_um" in str(e), e
    else:
        raise AssertionError("run_files with no units and no profile must refuse")

    class Stop(Exception):
        pass
    seen, keep = {}, (F.load, F.names, F.hex_raster)
    z = np.zeros(3)
    F.load = lambda *a: dict(x=z, y=z, region=z, large=z, small=z, tissue=z, rescued=z)
    F.names = lambda *a: {}

    def raster(x, y, arrs, pitch, upu, orient):
        seen.update(pitch=pitch, upu=upu)
        raise Stop
    F.hex_raster = raster
    tmp = tempfile.mkdtemp()
    try:
        F.run_files("r", "b", "h", tmp, "x", 18.0, profile="mosta_stereoseq")
    except Stop:
        pass
    finally:
        F.load, F.names, F.hex_raster = keep
        shutil.rmtree(tmp)
    assert seen == dict(pitch=36.0, upu=2.0), seen


def main():
    test_td_figures_units()
    tmp = tempfile.mkdtemp()
    try:
        s1 = test_one_section(tmp)
        s2 = test_two_sections(tmp, s1["kit_classes"])
        test_presence_rule_key(tmp)
        test_draws_and_config(tmp)
    finally:
        shutil.rmtree(tmp)
    print(f"PASS test_tissue_domains: one section ({s1['admitted']} fine units); two offset copies -> two sections with the "
          f"same peel beds, coarse domains and fine units ({s2['admitted']} = 2 x {s2['admitted'] // 2}) and consistent section "
          f"ids through census; resume skips, a changed config refuses, every setting stales its stage; relative keys survive "
          f"a move; draws run apart and an unfinished foreign draw refuses; an existing kit replays; a wrong lattice stops; "
          f"NO-CLEAN-CUT stops before the peel; floor descent: a descended kit stops before the peel unless "
          f"descended_kit_proceed (then the peel takes the kit's floor), a kit built under the other floor rule refuses; "
          f"config and dry-run errors")


if __name__ == "__main__":
    main()
