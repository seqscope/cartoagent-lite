#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-03 (marker_shares.py, roi_annotate.py and conditional.py on the
#   per-region sums of punkst v0.1.6; one label check on every route). Transform: author. Offline: the toy Dataset
#   and stand-ins of tests/regions_toy.py and tests/test_roi_annotate.py, and the punkst v0.1.6 stand-in of
#   tests/punkst_sums_toy.py, which computes tiles2rois from the same molecules.
"""The route of one `punkst tiles2rois` call against the route of the molecule table, on the same molecules:
marker_shares.py, composition.py, roi_annotate.py and conditional.py give the same numbers either way (a molecule
on an outline may differ; roi_annotate.py counts a molecule inside two ROIs in both on the new route). Each script
prints one line that names its route. --allow-partial-labels: the same check, the same stop and the option honoured
on every route.

Run: python3 tests/test_sums_routes.py   (needs numpy, pandas and matplotlib)
"""

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import punkst_sums_toy as t2r  # noqa: E402
import regions_toy as toy  # noqa: E402
import test_roi_annotate as tra  # noqa: E402
from cartoagent_lite import composition as C  # noqa: E402
from cartoagent_lite import conditional as cond  # noqa: E402
from cartoagent_lite import marker_shares as MS  # noqa: E402
from cartoagent_lite import punkst_run as pr  # noqa: E402
from cartoagent_lite import region_counts as rc  # noqa: E402
from cartoagent_lite import regions as R  # noqa: E402
from cartoagent_lite import roi_annotate as ra  # noqa: E402
from cartoagent_lite import roi_sums as rs  # noqa: E402

TMP = tempfile.mkdtemp(prefix="sums-routes-test-")
SQUARE = [[60.0, 60.0], [160.0, 60.0], [160.0, 160.0], [60.0, 160.0], [60.0, 60.0]]
RING = {"type": "Polygon", "coordinates": [
    [[230.0, 150.0], [330.0, 150.0], [330.0, 250.0], [230.0, 250.0], [230.0, 150.0]]]}
BLANK = (0.0, 0.0, 100.0, 100.0)     # the molecules of this box lose their labels (partial_molecules)


def run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def punksts(name):
    """(the v0.1.5 stand-in, the v0.1.6 stand-in over it) in a folder of their own."""
    old = toy.stand_in(_dir(name, "p15"))
    return old, t2r.stand_in(_dir(name, "p16"), old)


def _dir(*parts):
    path = os.path.join(TMP, *parts)
    os.makedirs(path, exist_ok=True)
    return path


def rois_file(path, items):
    with open(path, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"title": t}, "geometry": g} for t, g in items]}, fh)
    return path


def base_argv(roi, punkst, name, extra=()):
    return ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--models", "toyR", "--rois", roi, "--punkst", punkst,
            "--out-dir", _dir(name, "out"), "--work", _dir(name, "work"), "--no-plot", *extra]


def partial_molecules(path):
    """The toy molecules with the labels of every molecule in BLANK taken away."""
    rows = toy.molecules()
    x0, y0, x1, y1 = BLANK
    with open(path, "w") as fh:
        fh.write("\t".join(toy.HEADER) + "\n")
        for r in rows:
            if x0 <= float(r[0]) <= x1 and y0 <= float(r[1]) <= y1:
                r = r[:5] + [""] * 6
            fh.write("\t".join(r) + "\n")
    return path


# ---------------------------------------------------------------- marker_shares.py and composition.py

def check_marker_shares_routes():
    """The same shares from the molecule table (punkst v0.1.5) and from one tiles2rois call (v0.1.6): hard and soft,
    per region and per gene. The new route reads no molecule table and says so in one line."""
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    old, new = punksts("ms")
    log = os.path.join(TMP, "ms", "punkst.log")
    os.environ["FAKE_PUNKST_LOG"] = log
    roi = rois_file(os.path.join(TMP, "ms", "rois.geojson"),
                    [("patch", {"type": "Polygon", "coordinates": [SQUARE]}), ("ring", RING)])
    sets = ["--gene-set", "T=G1a,G1b", "--gene-set", "B=G0a", "--gene-set", "X=G3a,NOPE",
            "--box", "control=200,20,300,120"]
    for extra in ([], ["--soft"], ["--per", "gene"], ["--soft", "--per", "gene"]):
        tabs, lines = {}, {}
        for tag, punkst in (("old", old), ("new", new)):
            if os.path.exists(log):
                os.remove(log)
            pr._OPTIONS.clear()
            name = f"ms-{tag}-{'-'.join(extra) or 'hard'}"
            code, out, err = run(MS.main, base_argv(roi, punkst, name, sets + extra + ["--name", "t"]))
            assert code == 0, err
            lines[tag] = [ln for ln in out.splitlines() if ln.startswith("sums per region: ")]
            calls = open(log).read()
            if tag == "new":
                assert calls.count("tiles2rois ") == 1 and "export-pmtiles" not in calls, calls
                # every gene is summed, so that the label check sees all the molecules of a region
                assert "--feature-dict" not in calls, calls
                assert "punkst found is v0.1.5" not in err, err
            else:
                assert "tiles2rois" not in calls and "export-pmtiles" in calls, calls
                assert err.count("punkst found is v0.1.5") == 1, err
            tabs[tag] = pd.read_csv(os.path.join(TMP, name, "out", "t.marker-shares.tsv"), sep="\t",
                                    keep_default_na=False)
            st = open(os.path.join(TMP, name, "out", "t.marker-shares.settings.txt")).read()
            assert lines[tag][0][len("sums per region: "):] in st
        assert len(lines["new"]) == 1 and lines["new"][0].startswith("sums per region: one punkst tiles2rois call")
        assert len(lines["old"]) == 1 and "punkst export-pmtiles" in lines["old"][0] \
            and "v0.1.5" in lines["old"][0], lines
        a, b = tabs["old"], tabs["new"]
        per = MS.per_column(a)
        assert list(a.columns) == list(b.columns) and len(a) == len(b), (len(a), len(b))
        key = ["set", "layer", per, "K"]
        a, b = a.set_index(key).sort_index(), b.set_index(key).sort_index()
        assert a.index.equals(b.index), "the same rows on both routes"
        for c in ("mass", "total_mass", "labeled_mass", "n_molecules"):
            d = np.abs(a[c].astype(float) - b[c].astype(float))
            assert d.max() <= 2.0, (extra, c, d.max())    # a molecule on an outline may differ
        fa = pd.to_numeric(a["fraction"], errors="coerce").fillna(0.0)
        fb = pd.to_numeric(b["fraction"], errors="coerce").fillna(0.0)
        assert np.abs(fa - fb).max() < 0.01, (extra, np.abs(fa - fb).max())
        assert (a["matching"].astype(str) == b["matching"].astype(str)).all()
        big = a[a["total_mass"].astype(float) > 500]
        assert len(big), "the regions hold many molecules of the sets"
    for k in ("FAKE_PUNKST_SOURCE", "FAKE_PUNKST_LOG"):
        os.environ.pop(k, None)


def check_composition_routes():
    """composition.py: the same table from both routes, and its route line."""
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "molecules.tsv"))
    old, new = punksts("cp")
    roi = rois_file(os.path.join(TMP, "cp", "rois.geojson"), [("patch", {"type": "Polygon", "coordinates": [SQUARE]})])
    got = {}
    for tag, punkst in (("old", old), ("new", new)):
        pr._OPTIONS.clear()
        code, out, err = run(C.main, base_argv(roi, punkst, f"cp-{tag}", ["--name", "t"]))
        assert code == 0, err
        line = [ln for ln in out.splitlines() if ln.startswith("sums per region: ")]
        assert len(line) == 1 and (("tiles2rois" in line[0]) == (tag == "new")), line
        got[tag] = pd.read_csv(os.path.join(TMP, f"cp-{tag}", "out", "t.composition.tsv"), sep="\t")
    a, b = (got[t].set_index(["roi", "layer", "K"]).sort_index() for t in ("old", "new"))
    assert a.index.equals(b.index)
    assert np.abs(a["mass"] - b["mass"]).max() <= 2.0 and np.abs(a["fraction"] - b["fraction"]).max() < 0.005
    assert (a["total_count"] - b["total_count"]).abs().max() <= 2.0 and a["total_count"].iloc[0] > 2000
    os.environ.pop("FAKE_PUNKST_SOURCE", None)


def _plain(msg):
    """The stop without its numbers (the shares may differ by a molecule on an outline)."""
    return re.sub(r"\d+(\.\d+)?%", "N%", msg)


def check_partial_labels():
    """--allow-partial-labels: without it the same stop on every route (the molecule table of punkst v0.1.5, one
    tiles2rois call, and the Python route of the sums); with it the run goes on with a note and a line in the
    settings file."""
    os.environ["FAKE_PUNKST_SOURCE"] = partial_molecules(os.path.join(TMP, "partial.tsv"))
    old, new = punksts("pl")
    roi = rois_file(os.path.join(TMP, "pl", "rois.geojson"),
                    [("blank", {"type": "Polygon", "coordinates": [[[10.0, 10.0], [90.0, 10.0], [90.0, 90.0],
                                                                     [10.0, 90.0], [10.0, 10.0]]]}),
                     ("patch", {"type": "Polygon", "coordinates": [SQUARE]})])
    for script, more, stem in ((C, [], "t.composition"), (MS, ["--gene-set", "B=G0a,G0b,G1a"], "t.marker-shares")):
        stops = {}
        for tag, punkst in (("old", old), ("new", new)):
            pr._OPTIONS.clear()
            name = f"pl-{script.__name__.rsplit('.', 1)[1]}-{tag}"
            code, out, err = run(script.main, base_argv(roi, punkst, name, more + ["--name", "t"]))
            assert code == 2 and err.count("error: ") == 1, (tag, err)
            stops[tag] = err.strip().splitlines()[-1]
            assert err.count("\n") == (2 if tag == "old" else 1), err    # v0.1.5: one note says so first
            assert stops[tag].startswith("error: Most molecules read from region blank have no label of the model "
                                         "(labelled: toyR-pixel "), stops[tag]
            assert "--allow-partial-labels goes on anyway" in stops[tag], stops[tag]
            code, out, err = run(script.main, base_argv(roi, punkst, name, more + ["--name", "t",
                                                                                    "--allow-partial-labels"]))
            assert code == 0, (tag, err)
            assert "going on because of --allow-partial-labels" in err and "region blank" in err, err
            st = open(os.path.join(TMP, name, "out", f"{stem}.settings.txt")).read()
            assert re.search(r"labels: only \d+\.\d% of the molecules of region blank carry a label of toyR; the run "
                             r"went on because of --allow-partial-labels", st), st
            assert "region patch carry" not in st
        assert _plain(stops["old"]) == _plain(stops["new"]), stops
    os.environ.pop("FAKE_PUNKST_SOURCE", None)
    # the Python route of the sums (no punkst): the same check on the same shares
    df = rc.read_export(os.path.join(TMP, "partial.tsv"))
    inside = (df["x"] > 10) & (df["x"] < 90) & (df["y"] > 10) & (df["y"] < 90)
    sums = rs.from_table({"blank": df[inside.to_numpy()]}, {"toyR-pixel": "toyR"})
    saved = rs.sums
    try:
        rs.sums = lambda *a, **k: sums
        try:
            rc.checked_sums(None, "u", [], {"toyR": "toyR-pixel"}, {"toyR": 4}, os.path.join(TMP, "py", "x"),
                            option="--allow-partial-labels")
        except R.RegionsError as e:
            assert _plain("error: " + str(e)) == _plain(stops["old"]), (str(e), stops["old"])
        else:
            raise AssertionError("the Python route must stop the same way")
        notes = []
        rc.checked_sums(None, "u", [], {"toyR": "toyR-pixel"}, {"toyR": 4}, os.path.join(TMP, "py", "x"),
                        allow=True, option="--allow-partial-labels", note=lambda f, *a: notes.append(f % a))
        assert len(notes) == 1 and "going on because of --allow-partial-labels" in notes[0], notes
    finally:
        rs.sums = saved
    assert rc.sums_labelled(sums, ["toyR"])["blank"]["toyR"] < 0.5
    lab, tot = rc.sums_label_counts(sums, ["toyR"])["blank"]["toyR"]
    assert tot > 100 and lab / tot < 0.5, (lab, tot)
    # the settings line follows the rule of the check: a region with fewer than 10 molecules without a label
    # is never flagged, so it gets no line either
    assert rc.partial_lines({"blank": {"toyR": (20.0, 100.0)}, "ok": {"toyR": (99.0, 100.0)},
                             "tiny": {"toyR": (0.0, 5.0)}, "none": {}}) == [
        "labels: only 20.0% of the molecules of region blank carry a label of toyR; the run went on because of "
        "--allow-partial-labels"]


def _without_labels(path, strip):
    """The toy molecules with the labels taken away where strip(row) is true."""
    with open(path, "w") as fh:
        fh.write("\t".join(toy.HEADER) + "\n")
        for r in toy.molecules():
            r = list(r)
            if strip(r):
                r = r[:5] + [""] * 6
            fh.write("\t".join(r) + "\n")
    return path


def check_marker_shares_label_check():
    """marker_shares.py checks the labels of all the molecules of a region on every route, not only those of the
    marker genes: the same data stops on both punkst versions or on neither."""
    roi = rois_file(os.path.join(_dir("lc"), "rois.geojson"), [("patch", {"type": "Polygon", "coordinates": [SQUARE]})])
    for case, strip, want in (("marker", lambda r: r[2] == "G0a", 0), ("others", lambda r: r[2] != "G0a", 2)):
        os.environ["FAKE_PUNKST_SOURCE"] = _without_labels(os.path.join(TMP, f"lc-{case}.tsv"), strip)
        old, new = punksts(f"lc-{case}")
        for tag, punkst in (("old", old), ("new", new)):
            pr._OPTIONS.clear()
            code, out, err = run(MS.main, base_argv(roi, punkst, f"lc-{case}-{tag}",
                                                    ["--name", "t", "--gene-set", "B=G0a"]))
            assert code == want, (case, tag, code, err)
            if want:
                assert "error: Most molecules read from region patch have no label" in err, err
            else:
                assert "carry a label" in err and "error" not in err, err   # about 89% labelled: a note only
    os.environ.pop("FAKE_PUNKST_SOURCE", None)


def check_small_region_settings():
    """A region of a few molecules, none labelled: the check never flags it, so with --allow-partial-labels the
    settings file does not say that the run went on because of the option (both routes)."""
    rows = toy.molecules()
    xy = np.array([(float(r[0]), float(r[1])) for r in rows])
    box = None
    for x0 in range(60, 200, 3):
        for y0 in range(60, 200, 3):
            n = int(((xy[:, 0] > x0 + 0.5) & (xy[:, 0] < x0 + 5.5) & (xy[:, 1] > y0 + 0.5)
                     & (xy[:, 1] < y0 + 5.5)).sum())
            if 3 <= n <= 8:
                box = (x0, y0, x0 + 6.0, y0 + 6.0)
                break
        if box:
            break
    assert box, "a box of a few molecules"
    x0, y0, x1, y1 = box
    os.environ["FAKE_PUNKST_SOURCE"] = _without_labels(
        os.path.join(TMP, "small.tsv"), lambda r: x0 <= float(r[0]) <= x1 and y0 <= float(r[1]) <= y1)
    old, new = punksts("sm")
    roi = rois_file(os.path.join(TMP, "sm", "rois.geojson"),
                    [("tiny one", {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1],
                                                                        [x0, y0]]]}),
                     ("patch", {"type": "Polygon", "coordinates": [SQUARE]})])
    for tag, punkst in (("old", old), ("new", new)):
        for extra in ([], ["--allow-partial-labels"]):
            pr._OPTIONS.clear()
            name = f"sm-{tag}-{len(extra)}"
            code, out, err = run(C.main, base_argv(roi, punkst, name, ["--name", "t"] + extra))
            assert code == 0 and "carry a label" not in err, (tag, extra, err)
            st = open(os.path.join(TMP, name, "out", "t.composition.settings.txt")).read()
            assert "labels: " not in st, st
            assert re.search(r"region tiny one: .*labelled share toyR 0\.0000", st), st
    os.environ.pop("FAKE_PUNKST_SOURCE", None)


def check_python_read_failure():
    """No punkst and a Python read that fails (a network timeout): one sentence and exit 2, no traceback, on the
    sums route and on the route of the molecule table."""
    from cartoagent_lite import molecules as M
    roi = rois_file(os.path.join(_dir("pf"), "rois.geojson"), [("patch", {"type": "Polygon", "coordinates": [SQUARE]})])
    saved = M.reader, M.export

    def fail(*a, **k):
        raise M.MoleculesError("https://example-bucket.s3.amazonaws.com/x/genes_all.pmtiles could not be read "
                               "([Errno 60] Operation timed out).")
    try:
        M.reader, M.export = (lambda *a, **k: None), fail
        for script, more in ((C, []), (MS, ["--gene-set", "B=G0a"])):
            code, out, err = run(script.main, base_argv(roi, "unused", f"pf-{script.__name__[-6:]}",
                                                        more + ["--name", "t"]))
            assert code == 2 and "Traceback" not in err, err
            assert err.strip().splitlines()[-1].startswith("error: ") and "Operation timed out" in err, err
            assert "sums per region: molecules read with Python" in out, out
        for script in (C, MS):          # the route of the molecule table raises the same error from M.export
            saved_run = script._run
            script._run = fail
            try:
                code, out, err = run(script.main, base_argv(roi, "unused", "pf-table", ["--gene-set", "B=G0a"]
                                                            if script is MS else []))
            finally:
                script._run = saved_run
            assert code == 2 and err.startswith("error: ") and "Operation timed out" in err, err
    finally:
        M.reader, M.export = saved


# ---------------------------------------------------------------- roi_annotate.py and conditional.py

def _registry(folder):
    path = os.path.join(folder, "catalogs.json")
    with open(path, "w") as fh:
        json.dump({"toy": {"catalog_id": "toy", "http_base": tra.write_archive(os.path.join(folder, "data"), False),
                           "zoom": tra.Z, "decode_ids": {"demo": {"decode_id": tra.DECODE, "n_factors": 8}}}}, fh)
    return path


def _annotate(argv):
    err, saved = io.StringIO(), sys.argv
    sys.argv = ["roi_annotate.py"] + argv
    try:
        with contextlib.redirect_stderr(err):
            ra.main()
    finally:
        sys.argv = saved
    return err.getvalue()


def check_roi_annotate_and_conditional_routes():
    """roi_annotate.py and conditional.py: the counts of the molecule table and of one tiles2rois call are the same
    for ROIs that do not overlap; conditional.py counts each ROI on its own on both routes, so it agrees for ROIs
    that overlap too, where roi_annotate.py's table route gives a molecule to the first ROI only. Each run says its
    route in one line; --transcript-cache keeps the table route."""
    folder = _dir("ra")
    catalogs = _registry(folder)
    old = tra.fake_punkst(os.path.join(folder, "p15"), tra.punkst_rows(), os.path.join(folder, "p15.args"))
    new = t2r.stand_in(os.path.join(folder, "p16"), old)
    log = os.path.join(folder, "p16.log")
    os.environ["FAKE_PUNKST_LOG"] = log
    # ROI A holds five molecules, C (far away) one; B overlaps A
    ring_c = [[50, 30], [60, 30], [60, 40], [50, 40], [50, 30]]
    xy = [tra.xy(u, v) for u, v, *_ in tra.MOLECULES]
    ring_c = [[xy[5][0] - 1, xy[5][1] - 1], [xy[5][0] + 1, xy[5][1] - 1], [xy[5][0] + 1, xy[5][1] + 1],
              [xy[5][0] - 1, xy[5][1] + 1], [xy[5][0] - 1, xy[5][1] - 1]]
    apart = rois_file(os.path.join(folder, "apart.geojson"), [("A", {"type": "Polygon", "coordinates": [tra.ROI_A]}),
                                                               ("C", {"type": "Polygon", "coordinates": [ring_c]})])
    overlap = tra.write_rois(os.path.join(folder, "overlap.geojson"))
    common = ["--dataset", "toy", "--factor-model", "demo", "--catalogs", catalogs, "--alias-dir",
              os.path.join(folder, "aliases"), "--margin", "2"]
    outs = {}
    for tag, punkst in (("old", old), ("new", new)):
        for which, roi in (("apart", apart), ("overlap", overlap)):
            pr._OPTIONS.clear()
            if os.path.exists(log):
                os.remove(log)
            out = os.path.join(folder, f"{tag}-{which}.tsv")
            err = _annotate(common + ["--roi-geojson", roi, "--output", out, "--punkst", punkst,
                                      "--work", os.path.join(folder, "work-" + tag)])
            line = [ln for ln in err.splitlines() if ln.startswith("Counting: ")]
            assert len(line) == 1, err
            if tag == "new":
                assert line[0].startswith("Counting: one punkst tiles2rois call") and "counts in both" in line[0]
                assert open(log).read().count("tiles2rois ") == 1
            else:
                assert "punkst export-pmtiles" in line[0] and "first ROI" in line[0] and "v0.1.5" in line[0], line
            outs[tag, which] = [r.split("\t") for r in open(out).read().splitlines()]
            cout = os.path.join(folder, f"{tag}-{which}.cond.tsv")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                cond.main(common[:6] + ["--roi-geojson", roi, "--output", cout, "--punkst", punkst, "--work",
                                        os.path.join(folder, "work-" + tag), "--min-count", "0"])
            line = [ln for ln in err.getvalue().splitlines() if ln.startswith("Counting: ")]
            assert len(line) == 1 and (("tiles2rois" in line[0]) == (tag == "new")), err.getvalue()
            outs[tag, which, "cond"] = open(cout).read().splitlines()
    assert outs["old", "apart"] == outs["new", "apart"], (outs["old", "apart"], outs["new", "apart"])
    assert outs["old", "apart"][1][:6] == ["A", "5", "4", "3", "3", "75.0"] and outs["old", "apart"][2][:4] == \
        ["C", "1", "1", "3"], outs["old", "apart"]
    for which in ("apart", "overlap"):
        a, b = outs["old", which, "cond"], outs["new", which, "cond"]
        assert [r.split("\t")[:4] for r in a] == [r.split("\t")[:4] for r in b], (a, b)
        assert np.allclose([float(r.split("\t")[4]) for r in a[1:]], [float(r.split("\t")[4]) for r in b[1:]],
                           atol=1e-4)
    # overlapping ROIs: the table route gives Col2a1 and Runx2 to A only, one tiles2rois call to both
    assert outs["old", "overlap"][2][:2] == ["B", "0"] and outs["new", "overlap"][2][:2] == ["B", "2"]
    assert outs["old", "overlap"][1] == outs["new", "overlap"][1]
    # --transcript-cache keeps the molecule table, even with punkst v0.1.6
    pr._OPTIONS.clear()
    os.remove(log)
    err = _annotate(common + ["--roi-geojson", apart, "--output", os.path.join(folder, "cache.tsv"), "--punkst", new,
                              "--work", os.path.join(folder, "work-new"), "--transcript-cache",
                              os.path.join(folder, "cache.tsv.gz")])
    line = [ln for ln in err.splitlines() if ln.startswith("Counting: ")]
    assert len(line) == 1 and "--transcript-cache" in line[0] and "export-pmtiles" in line[0], err
    assert not os.path.exists(log), "no tiles2rois call"
    assert open(os.path.join(folder, "cache.tsv")).read().splitlines() == ["\t".join(r) for r in outs["old", "apart"]]
    # the route is chosen from what the program says about itself
    pr._OPTIONS.clear()
    fms = [{"model_id": "demo", "decode_id": tra.DECODE}]
    cfg = json.load(open(catalogs))["toy"]
    assert ra.pick_route(cfg, fms, zoom=tra.Z, punkst=new, say=lambda m: None)[0] == "tiles2rois"
    how, _b, why = ra.pick_route(cfg, fms, zoom=tra.Z, punkst=old, say=lambda m: None)
    assert how == "table" and "v0.1.5" in why
    how, _b, why = ra.pick_route({**cfg, "decode_ids": {"demo": {"decode_id": tra.DECODE}}}, fms, zoom=tra.Z,
                                 punkst=new, say=lambda m: None)
    assert how == "table" and "number of factors of demo" in why
    assert ra.n_factors_of({"decode_ids": {}}, "t18-f48") == 48 and ra.n_factors_of({}, "x") is None
    os.environ.pop("FAKE_PUNKST_LOG", None)


def _conditional(argv):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        cond.main(argv)
    return err.getvalue()


def _stand_ins(folder):
    old = tra.fake_punkst(os.path.join(folder, "p15"), tra.punkst_rows(), os.path.join(folder, "p15.args"))
    return old, t2r.stand_in(os.path.join(folder, "p16"), old)


def check_conditional_one_title():
    """Two overlapping ROIs with one title: conditional.py adds both up under the title on both routes (a molecule
    inside both counts twice), as its molecule table always did; roi_annotate.py counts their union on both."""
    folder = _dir("dup")
    catalogs = _registry(folder)
    old, new = _stand_ins(folder)
    dup = rois_file(os.path.join(folder, "dup.geojson"), [("d", {"type": "Polygon", "coordinates": [tra.ROI_A]}),
                                                           ("d", {"type": "Polygon", "coordinates": [tra.ROI_B]})])
    got = {}
    for tag, punkst in (("old", old), ("new", new)):
        pr._OPTIONS.clear()
        out = os.path.join(folder, f"{tag}.cond.tsv")
        err = _conditional(["--dataset", "toy", "--factor-model", "demo", "--catalogs", catalogs, "--roi-geojson",
                            dup, "--output", out, "--punkst", punkst, "--work", os.path.join(folder, "w-" + tag),
                            "--margin", "2"])
        assert [ln for ln in err.splitlines() if ln.startswith("Counting: ")], err
        rows = [r.split("\t") for r in open(out).read().splitlines()[1:]]
        got[tag] = sorted((r[0], r[1], r[2], int(r[3])) for r in rows)
        # A: Gapdh 2, Actb 1 (factor 3), Col2a1 1 (factor 7); B: Col2a1 1 again; Runx2 has no label
        assert sum(r[3] for r in got[tag]) == 5, (tag, got[tag])
        assert ("d", "7", "Col2a1", 2) in got[tag], (tag, got[tag])
        aout = os.path.join(folder, f"{tag}.annot.tsv")
        _annotate(["--dataset", "toy", "--factor-model", "demo", "--catalogs", catalogs, "--alias-dir",
                   os.path.join(folder, "aliases"), "--margin", "2", "--roi-geojson", dup, "--output", aout,
                   "--punkst", punkst, "--work", os.path.join(folder, "w-" + tag)])
        got[tag, "annot"] = open(aout).read().splitlines()[1].split("\t")[:2]
    assert got["old"] == got["new"], got
    assert got["old", "annot"] == got["new", "annot"] == ["d", "5"], got


SLOW = """#!/bin/sh
case "$*" in tiles2rois*--help*) ;; tiles2rois*) sleep 2;; esac
exec "{new}" "$@"
"""


def check_two_runs_at_once():
    """Two roi_annotate.py runs at once with other ROI files and one --work: each sums its own ROIs (punkst's files
    go into a folder of the run's own, removed afterwards). punkst is slowed down so that both runs write their
    files before either is read."""
    import subprocess
    folder = _dir("par")
    catalogs = _registry(folder)
    _old, new = _stand_ins(folder)
    slow = os.path.join(folder, "slow", "punkst")
    os.makedirs(os.path.dirname(slow))
    with open(slow, "w") as fh:
        fh.write(SLOW.format(new=new))
    os.chmod(slow, 0o755)
    xy5 = tra.xy(*tra.MOLECULES[5][:2])
    ring_c = [[xy5[0] - 1, xy5[1] - 1], [xy5[0] + 1, xy5[1] - 1], [xy5[0] + 1, xy5[1] + 1], [xy5[0] - 1, xy5[1] + 1],
              [xy5[0] - 1, xy5[1] - 1]]
    files = {"a": rois_file(os.path.join(folder, "a.geojson"), [("A", {"type": "Polygon", "coordinates": [tra.ROI_A]})]),
             "c": rois_file(os.path.join(folder, "c.geojson"), [("C", {"type": "Polygon", "coordinates": [ring_c]})])}
    env = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_PUNKST")}
    work = os.path.join(folder, "work")
    procs = {k: subprocess.Popen(
        [sys.executable, os.path.join(REPO_ROOT, "cartoagent_lite", "roi_annotate.py"), "--dataset", "toy",
         "--factor-model", "demo", "--catalogs", catalogs, "--alias-dir", os.path.join(folder, "aliases"),
         "--roi-geojson", f, "--output", os.path.join(folder, f"{k}.tsv"), "--punkst", slow, "--work", work],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env) for k, f in files.items()}
    for k, pr_ in procs.items():
        _out, err = pr_.communicate(timeout=120)
        assert pr_.returncode == 0, (k, err)
        assert "Counting: one punkst tiles2rois call" in err, err
    a = open(os.path.join(folder, "a.tsv")).read().splitlines()[1].split("\t")
    c = open(os.path.join(folder, "c.tsv")).read().splitlines()[1].split("\t")
    assert a[:2] == ["A", "5"] and c[:2] == ["C", "1"], (a, c)
    left = [n for n in os.listdir(os.path.join(work, "regions", "toy")) if n.startswith("roi-annotate")]
    assert left == [], left


def check_registry_hint():
    """A registry whose n_factors is too small, or whose decode_id is not in the file, on the tiles2rois route: the
    stop says what to correct in the registry, not what to set for a proxy."""
    folder = _dir("hint")
    fake = os.path.join(folder, "punkst")
    for said, words in (("PMTiles factor ID 10 exceeds --K 10", "n_factors of the model is smaller"),
                        ("Unknown PMTiles factor prefix 'nope-f48'", "decode_id of the model is not a layer")):
        with open(fake, "w") as fh:
            fh.write("#!/bin/sh\ncase \"$*\" in *--help*) echo \"--roi-top-rank --roi-max-rank\"; exit 0;; esac\n"
                     f"echo \"Error in tiles2rois: {said}\" >&2\nexit 1\n")
        os.chmod(fake, 0o755)
        pr._OPTIONS.clear()
        cfg = {"catalog_id": "toy", "http_base": "https://example-bucket.s3.amazonaws.com/x", "zoom": tra.Z,
               "decode_ids": {"demo": {"decode_id": tra.DECODE, "n_factors": 10}}}
        rois = [{"title": "A", "coords": [tuple(p) for p in tra.ROI_A]}]
        try:
            ra.roi_sums(fake, cfg, rois, [{"model_id": "demo", "decode_id": tra.DECODE}], work=folder,
                        say=lambda m: None)
        except ra.ExportError as e:
            msg = str(e)
        else:
            raise AssertionError("a stop")
        assert said in msg and words in msg and "In the registry (--catalogs)" in msg, msg
        assert "proxy" not in msg and "SSL_CERT_FILE" not in msg, msg
        assert not [n for n in os.listdir(os.path.join(folder, "regions", "toy"))], "the run's folder is removed"


CHECKS = [check_marker_shares_routes, check_composition_routes, check_partial_labels, check_marker_shares_label_check,
          check_small_region_settings, check_python_read_failure, check_roi_annotate_and_conditional_routes,
          check_conditional_one_title, check_two_runs_at_once, check_registry_hint]


def main():
    saved = {k: os.environ.pop(k, None) for k in (pr.ENV, pr.OLD_ENV, "FAKE_PUNKST_V016")}
    try:
        for check in CHECKS:
            check()
            print(f"  ok: {check.__name__[len('check_'):]}")
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
        pr._OPTIONS.clear()
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_sums_routes.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
