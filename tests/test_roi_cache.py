#!/usr/bin/env python3
# Provenance: the check of the cache's files is Yichen Si's (pull request 1, 2026-12), rewritten 2026-12-16 as a
#   standalone script; the other checks were written for the merge. Offline: a toy Dataset
#   (tests/regions_toy.py), stand-ins for punkst (tests/punkst_sums_toy.py and one written here).
"""The weighted ROI cache: cartoagent_lite.roi_cache, cache_roi.py and the scripts that read a cache.

- The area a cache holds is the box around every outline, 1 µm wider; the same outlines give the same key in every
  form of an ROI file.
- A cache is given back only whole (both files), for the same key, and while the molecule file is unchanged; a
  failed export leaves the earlier cache in place.
- The sums per region (roi_sums.sums) pass punkst the cache (--in-bin, --in-index, --factor-model) when the working
  folder holds a valid one, and the molecule file (--pmtiles, --pmtiles-factor-prefix) when not; the field names a
  Catalog gives go to the molecule file.
- cache_roi.py saves a cache, composition.py reads it and writes the same table as without, and says so.
- The region test (region_de.run_test) reads a cache of both sides.

Run: python3 tests/test_roi_cache.py   (needs numpy, pandas and matplotlib)
"""

import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)

import pandas as pd  # noqa: E402

import punkst_sums_toy as t2r  # noqa: E402
import regions_toy as toy  # noqa: E402
from cartoagent_lite import cache_roi  # noqa: E402
from cartoagent_lite import composition as C  # noqa: E402
from cartoagent_lite import punkst_run as pr  # noqa: E402
from cartoagent_lite import region_counts as rc  # noqa: E402
from cartoagent_lite import region_de as rde  # noqa: E402
from cartoagent_lite import roi_cache  # noqa: E402
from cartoagent_lite import roi_sums as rs  # noqa: E402

TMP = tempfile.mkdtemp(prefix="roi-cache-test-")
SQUARE = {"type": "Polygon", "coordinates": [[[60.0, 60.0], [160.0, 60.0], [160.0, 160.0], [60.0, 160.0],
                                              [60.0, 60.0]]]}
HOLE = {"type": "Polygon", "coordinates": [
    [[230.0, 150.0], [330.0, 150.0], [330.0, 250.0], [230.0, 250.0], [230.0, 150.0]],
    [[260.0, 180.0], [300.0, 180.0], [300.0, 220.0], [260.0, 220.0], [260.0, 180.0]]]}

# A punkst that can save and read a cache. `export-pmtiles --binary` writes the two files; the .bin file holds, as
# JSON, the molecule file and the boxes it was asked for. `tiles2rois --in-bin` checks that every corner of the
# regions lies inside those boxes and then answers as the stand-in for punkst v0.1.6 does for the molecule file
# (tests/punkst_sums_toy.py), so the sums of a cache are those of the same molecules. Every call that is not a
# --help is added to ROI_CACHE_TEST_LOG, one JSON list per line.
STAND_IN = r'''#!{python}
import json, os, sys
args = sys.argv[1:]
base = {base!r}
if "--help" in args:
    if args[0] == "tiles2rois":
        print("\n".join("  %s : x" % o for o in ("--roi-top-rank", "--roi-max-rank", "--roi-pool-id",
              "--feature-dict", "--pmtiles", "--pmtiles-factor-prefix", "--K", "--in-bin", "--in-index",
              "--factor-model")))
        sys.exit(0)
    if args[0] == "export-pmtiles":
        print("\n".join("  %s : x" % o for o in ("--binary", "--K", "--pmtiles-factor-prefix",
              "--extract-region-geojson", "--zoom")))
        sys.exit(0)
    if args[0] == "conditional-de-region-pixel":
        print("\n".join("  %s : x" % o for o in ("--anno", "--binary", "--factor-model", "--pmtiles")))
        sys.exit(0)
    os.execv(base, [base] + args)
log = os.environ.get("ROI_CACHE_TEST_LOG")
if log and not any(a.endswith("punkst-label-probe.pmtiles") for a in args):
    with open(log, "a") as fh:
        fh.write(json.dumps(args) + "\n")


def opt(name):
    return args[args.index(name) + 1]


def rings(path):
    out = []
    for f in json.load(open(path))["features"]:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            out += poly
    return out


if args[0] == "export-pmtiles" and "--binary" in args:
    if os.environ.get("ROI_CACHE_TEST_FAIL"):
        sys.exit(0)                    # a punkst that ends without writing the cache
    boxes = [[min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r)]
             for r in rings(opt("--extract-region-geojson"))]
    with open(opt("--out") + ".bin", "w") as fh:
        json.dump({"source": opt("--in"), "boxes": boxes}, fh)
    open(opt("--out") + ".index", "w").write("index\n")
    sys.exit(0)
if args[0] == "tiles2rois" and "--in-bin" in args:
    held = json.load(open(opt("--in-bin")))
    assert os.path.isfile(opt("--in-index"))
    for r in rings(opt("--geojson")):
        for x, y in r:
            assert any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in held["boxes"]), "a corner outside the cache"
    at = args.index("--in-bin")
    args[at:at + 4] = ["--pmtiles", held["source"]]
    args = ["--pmtiles-factor-prefix" if a == "--factor-model" else a for a in args]
os.execv(base, [base] + args)
'''


def stand_in(name):
    """The punkst of these tests, in a folder of its own under TMP."""
    old = toy.stand_in(_dir(name, "p15"))
    new = t2r.stand_in(_dir(name, "p16"), old)
    path = os.path.join(_dir(name, "cache"), "punkst")
    with open(path, "w") as fh:
        fh.write(STAND_IN.replace("{python}", sys.executable).replace("{base!r}", repr(os.path.abspath(new))))
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _dir(*parts):
    path = os.path.join(TMP, *parts)
    os.makedirs(path, exist_ok=True)
    return path


def calls(log, sub):
    """The logged calls of one punkst sub-command, in order."""
    if not os.path.isfile(log):
        return []
    return [a for a in (json.loads(ln) for ln in open(log)) if a[0] == sub]


def run(main, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def rois_file(path, items):
    with open(path, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"title": t}, "geometry": g} for t, g in items]}, fh)
    return path


# ---------------------------------------------------------------- the area and the key

def check_boxes():
    assert roi_cache.boxes(HOLE) == [[229.0, 149.0, 331.0, 251.0]], "the outer outline, 1 µm wider; no hole"
    both = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": g}
                                                      for g in (HOLE, SQUARE, SQUARE)]}
    assert roi_cache.boxes(both) == [[59.0, 59.0, 161.0, 161.0], [229.0, 149.0, 331.0, 251.0]], "sorted, each once"
    assert roi_cache.boxes(SQUARE, pad=0) == [[60.0, 60.0, 160.0, 160.0]]
    try:
        roi_cache.boxes({"type": "FeatureCollection", "features": []})
    except ValueError:
        pass
    else:
        raise AssertionError("a file without an outline must stop")
    path = roi_cache.box_file(roi_cache.boxes(both), os.path.join(TMP, "area.geojson"))
    doc = json.load(open(path))
    assert [f["geometry"]["type"] for f in doc["features"]] == ["Polygon", "Polygon"]
    assert doc["features"][0]["geometry"]["coordinates"] == [[[59.0, 59.0], [161.0, 59.0], [161.0, 161.0],
                                                              [59.0, 161.0], [59.0, 59.0]]]
    assert roi_cache.pmtiles_fields({}) == [] and roi_cache.pmtiles_fields({"count_field": "ct"}) == [
        "--pmtiles-count-field", "ct"]
    assert roi_cache.catalog_fields({"pmtiles_feature_field": "symbol"}) == {"feature_field": "symbol",
                                                                             "count_field": None}


def check_cache_files():
    """Yichen Si's check: a cache is served only whole, for the same key and the same molecule file."""
    tmp = Path(_dir("files"))
    root = tmp / "cache"
    archive = tmp / "points.pmtiles"
    archive.write_bytes(b"test archive")
    geo = tmp / "roi.json"
    geometry = {"type": "Polygon", "coordinates": [[[0, 0], [4, 0], [4, 5], [0, 0]]]}
    feature = {"type": "Feature", "properties": {"title": "analysis A"}, "geometry": geometry}
    geo.write_text(json.dumps(feature))
    models = [("x", 2), ("y", 3)]
    binary = tmp / "punkst"
    shutil.copyfile(sys.executable, binary)
    spec = roi_cache.request(archive, geo, models, binary, count_field="ct")
    assert spec["boxes"] == [[-1.0, -1.0, 5.0, 6.0]]
    seen = []

    def publish(args):
        seen.append(args)
        assert args[:2] == ["export-pmtiles", "--binary"] and args[args.index("--in") + 1] == str(archive.resolve())
        prefix = args[args.index("--out") + 1]
        area = json.load(open(args[args.index("--extract-region-geojson") + 1]))
        assert roi_cache.boxes(area, pad=0) == spec["boxes"], "punkst is given the boxes, not the outline"
        at = args.index("--pmtiles-factor-prefix")
        assert args[at:at + 6] == ["--pmtiles-factor-prefix", "x", "y", "--K", 2, 3]
        assert args[-2:] == ["--pmtiles-count-field", "ct"]
        for suffix in (".bin", ".index"):
            prefix.with_suffix(suffix).write_bytes(b"data")

    prefix, hit = roi_cache.create(root, spec, publish)
    assert not hit
    assert roi_cache.create(root, spec, publish) == (prefix, True)
    assert len(seen) == 1
    # the same outline under another title, and in the other forms of an ROI file: the same key
    feature["properties"]["title"] = "analysis B"
    geo.write_text(json.dumps(feature))
    assert roi_cache.request(archive, geo, models, binary, count_field="ct") == spec
    wrapped = {"title": "CartoScope ROI", "geometry": {
        "type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": [geometry["coordinates"]]}}}
    geo.write_text(json.dumps(wrapped))
    assert roi_cache.request(archive, geo, models, binary, count_field="ct") == spec
    geo.write_text(json.dumps({"type": "Polygon", "coordinates": [[[0, 0], [4.5, 0], [4, 5], [0, 0]]]}))
    assert roi_cache.request(archive, geo, models, binary, count_field="ct")["geometry"] != spec["geometry"]
    for change in ({"zoom": 17}, {"build": "other"}, {"count_field": "count"},
                   {"models": list(reversed(spec["models"]))}, {"geometry": "other"}, {"schema": 1}):
        assert roi_cache.lookup(root, {**spec, **change}) is None

    # an export that writes nothing is a stop, and the earlier cache stays
    try:
        roi_cache.create(root, spec, lambda args: None, refresh=True)
    except roi_cache.RoiCacheError as e:
        assert "both files" in str(e)
    else:
        raise AssertionError("an export without files must stop")
    assert roi_cache.lookup(root, spec) == prefix
    new, hit = roi_cache.create(root, spec, publish, refresh=True)
    assert new != prefix and not hit
    assert prefix.with_suffix(".bin").is_file(), "a run that still reads the earlier cache keeps its files"
    assert roi_cache.lookup(root, spec) == new
    new.with_suffix(".index").unlink()
    assert roi_cache.lookup(root, spec) is None, "one file of the two is no cache"
    new.with_suffix(".index").write_bytes(b"data")
    archive.write_bytes(b"updated test archive")
    assert roi_cache.lookup(root, spec) is None, "the molecule file changed"

    # a remote molecule file whose HEAD request gets a broken answer has no readable version: no cache is used
    import http.client

    def broken(url, timeout=8):
        raise http.client.BadStatusLine("no status line")
    real_head, roi_cache._head = roi_cache._head, broken
    try:
        assert roi_cache.source_version("https://example.org/genes_all.pmtiles") is None
        assert roi_cache.lookup(root, {**spec, "source": "s3://example-bucket/genes_all.pmtiles"}) is None
    finally:
        roi_cache._head = real_head


# ---------------------------------------------------------------- the sums per region

def check_source_args():
    a = pr.tiles2rois_args("https://x/genes_all.pmtiles", "r.geojson", "out", ["a-pixel", "b"], [48, 24],
                           pool_id="pooled", features="g.txt", threads=4)
    assert rs.source_args(a) == a, "no cache and no field names: main's arguments, unchanged"
    f = rs.source_args(a, fields={"feature_field": "symbol", "count_field": None})
    assert f[1:5] == ["--pmtiles", "https://x/genes_all.pmtiles", "--pmtiles-feature-field", "symbol"]
    assert [x for x in f if x not in ("--pmtiles-feature-field", "symbol")] == a
    c = rs.source_args(a, cache="/w/molecules", fields={"feature_field": "symbol"})
    assert c[1:5] == ["--in-bin", "/w/molecules.bin", "--in-index", "/w/molecules.index"]
    assert "--pmtiles" not in c and "--pmtiles-factor-prefix" not in c and "--pmtiles-feature-field" not in c
    at = c.index("--factor-model")
    assert c[at:at + 6] == ["--factor-model", "a-pixel", "b", "--K", 48, 24]
    assert c[c.index("--roi-pool-id") + 1] == "pooled" and c[c.index("--feature-dict") + 1] == "g.txt"
    assert c[-2:] == ["--out", "out"] and len(c) == len(a) + 2


def check_sums_route():
    """roi_sums.sums and region_counts.checked_sums: the cache when the working folder holds a valid one for the
    same molecule file, outlines and models; the molecule file in every other case."""
    punkst = stand_in("sums")
    log = os.path.join(TMP, "sums", "calls.jsonl")
    os.environ["ROI_CACHE_TEST_LOG"] = log
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "sums", "molecules.tsv"))
    src = os.path.join(TMP, "sums", "genes_all.pmtiles")
    with open(src, "wb") as fh:
        fh.write(b"a molecule file")
    work = _dir("sums", "work")
    plan = [("patch", [("patch", {"geometry": HOLE})]), ("left", [("left", {"geometry": SQUARE})])]
    decodes, ks = {"toyR": toy.DECODE}, {"toyR": 4}
    pr._OPTIONS.clear()
    try:
        def last():
            return calls(log, "tiles2rois")[-1]

        # no cache was ever saved: the molecule file, with the field names when the Catalog gives them
        plain = rs.sums(punkst, src, plan, decodes, ks, os.path.join(work, "a"), work=work,
                        fields={"feature_field": None, "count_field": "ct"})
        a = last()
        assert a[1:5] == ["--pmtiles", src, "--pmtiles-count-field", "ct"] and "--in-bin" not in a
        assert a[a.index("--pmtiles-factor-prefix") + 1] == toy.DECODE
        assert "cache" not in plain.files and rs.cache_text(plain) is None
        assert plain.total("patch") > 500 and plain.total("left") > 1000

        # a cache of these outlines and this model: read in place of the molecule file
        geo = rs.region_file([f for _n, fs in plan for f in fs], os.path.join(work, "request.geojson"))
        spec = roi_cache.request(src, geo, [(toy.DECODE, 4)], punkst)
        prefix, reused = roi_cache.create(Path(work) / roi_cache.ROOT, spec, lambda cmd: pr.run(punkst, cmd))
        assert not reused and len(calls(log, "export-pmtiles")) == 1
        said = []
        cached = rc.checked_sums(punkst, src, plan, decodes, ks, os.path.join(work, "b"), work=work, say=said.append)
        b = last()
        assert b[1:5] == ["--in-bin", f"{prefix}.bin", "--in-index", f"{prefix}.index"]
        assert "--pmtiles" not in b and "--pmtiles-factor-prefix" not in b
        assert b[b.index("--factor-model") + 1] == toy.DECODE and b[b.index("--K") + 1] == "4"
        assert cached.files["cache"] == str(prefix) and "weighted ROI cache" in rs.cache_text(cached)
        assert any("weighted ROI cache" in s for s in said), said
        assert cached.genes == plain.genes
        pd.testing.assert_frame_equal(cached.factors, plain.factors)
        pd.testing.assert_frame_equal(cached.gene_factors, plain.gene_factors)
        pooled = rs.sums(punkst, src, plan, decodes, ks, os.path.join(work, "c"), pool_id="pooled", work=work)
        assert "--in-bin" in last() and pooled.regions == ["pooled"], "the union reads the same cache"

        # no working folder given, other outlines, another number of factors, no model: the molecule file
        for kw, regions, k in (({}, plan, ks), ({"work": work}, plan[:1], ks), ({"work": work}, plan, {"toyR": 5})):
            rs.sums(punkst, src, regions, decodes, k, os.path.join(work, "d"), **kw)
            assert "--pmtiles" in last() and "--in-bin" not in last(), (kw, k)
        rs.sums(punkst, src, plan, {}, {}, os.path.join(work, "e"), work=work)
        assert "--pmtiles" in last() and "--in-bin" not in last()

        # the molecule file changed since the cache was saved: the molecule file again
        with open(src, "wb") as fh:
            fh.write(b"a newer molecule file")
        rs.sums(punkst, src, plan, decodes, ks, os.path.join(work, "f"), work=work)
        assert "--pmtiles" in last() and "--in-bin" not in last()
    finally:
        for k in ("ROI_CACHE_TEST_LOG", "FAKE_PUNKST_SOURCE"):
            os.environ.pop(k, None)
        pr._OPTIONS.clear()


# ---------------------------------------------------------------- the scripts

def check_scripts():
    """cache_roi.py saves a cache of a remote molecule file; composition.py reads it, gives the table it gives
    without one and says that it read a cache; the region test reads a cache of both sides."""
    punkst = stand_in("scripts")
    log = os.path.join(TMP, "scripts", "calls.jsonl")
    os.environ["ROI_CACHE_TEST_LOG"] = log
    os.environ["FAKE_PUNKST_SOURCE"] = toy.write_molecules(os.path.join(TMP, "scripts", "molecules.tsv"))
    roi = rois_file(os.path.join(TMP, "scripts", "two.geojson"), [("patch", HOLE), ("left", SQUARE)])
    work = _dir("scripts", "work")
    base = ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--models", "toyR", "--rois", roi, "--punkst", punkst,
            "--work", work]
    version = {"ETag": '"v1"', "Last-Modified": "Wed, 16 Dec 2026 00:00:00 GMT", "Content-Length": "10"}
    asked = []

    def head(url, timeout=8):       # the molecule file is remote: its version comes from a HEAD request
        asked.append(url)
        if version.get("down"):
            raise OSError("no network")
        return version

    real_head, roi_cache._head = roi_cache._head, head
    pr._OPTIONS.clear()

    def composition(name, extra=()):
        out_dir = _dir("scripts", name)
        code, out, err = run(C.main, base + ["--out-dir", out_dir, "--no-plot", "--name", "t", *extra])
        assert code == 0, err
        return (out, pd.read_csv(os.path.join(out_dir, "t.composition.tsv"), sep="\t"),
                open(os.path.join(out_dir, "t.composition.settings.txt")).read())

    try:
        out, before, st = composition("before")
        assert "--pmtiles" in calls(log, "tiles2rois")[-1] and "weighted ROI cache" not in out + st
        assert not asked, "without a saved cache no web request is made"

        code, out, err = run(cache_roi.main, base)
        assert code == 0, err
        assert out.splitlines()[-5].startswith("weighted ROI cache saved: ") and "2 box(es)" in out, out
        assert f"{toy.DECODE} (4 factors)" in out and "read again by later runs" in out
        (exp,) = calls(log, "export-pmtiles")
        assert exp[1] == "--binary" and exp[exp.index("--in") + 1].endswith("/genes_all.pmtiles")
        assert all(u.endswith("/genes_all.pmtiles") for u in asked) and asked
        code, out, err = run(cache_roi.main, base)
        assert code == 0 and "found, nothing new was saved" in out and len(calls(log, "export-pmtiles")) == 1

        out, after, st = composition("after")
        t = calls(log, "tiles2rois")[-1]
        assert "--in-bin" in t and "--pmtiles" not in t and t[t.index("--factor-model") + 1] == toy.DECODE
        assert "from the weighted ROI cache" in out
        (line,) = [ln for ln in st.splitlines() if ln.startswith("sums per region: ")]
        assert "punkst tiles2rois" in line and "read from the weighted ROI cache" in line and ".bin" in line
        pd.testing.assert_frame_equal(after, before)

        # another region, and a molecule file whose version cannot be read: the molecule file
        other = rois_file(os.path.join(TMP, "scripts", "one.geojson"), [("left", SQUARE)])
        code, out, err = run(C.main, ["--dataset", toy.ADDR, "--catalog-dir", toy.TOY, "--models", "toyR", "--rois",
                                      other, "--punkst", punkst, "--work", work, "--out-dir",
                                      _dir("scripts", "other"), "--no-plot"])
        assert code == 0 and "--pmtiles" in calls(log, "tiles2rois")[-1], err
        version["down"] = True
        out, again, st = composition("down")
        assert "--pmtiles" in calls(log, "tiles2rois")[-1] and "weighted ROI cache" not in st
        pd.testing.assert_frame_equal(again, before)
        code, out, err = run(cache_roi.main, base + ["--refresh"])
        assert code == 2 and "could not be read" in err and "nothing was saved" in err, out + err
        assert len(calls(log, "export-pmtiles")) == 1, "punkst is not run for a cache nobody could trust"
        version.pop("down")

        # the region test: a cache of both sides is read, with the model by name; without one, the molecule file
        catalog, _ = C._open(toy.ADDR, toy.TOY)
        fa, fb = ([(t, {"geometry": g})] for t, g in (("patch", HOLE), ("left", SQUARE)))
        ran = []
        real_run, pr.run = pr.run, lambda binary, args, log=None: ran.append(list(args))
        real_genes, rde.panel_genes = rde.panel_genes, lambda cat: ["GA", "GB"]   # the toy Catalog has no gene table
        try:
            for w, name in ((work, "cached"), (_dir("scripts", "empty-work"), "plain"), (None, "none")):
                got = rde.run_test(punkst, catalog, "toyR", fa, fb, "A", "B",
                                   os.path.join(_dir("scripts", "de"), name), work=w)
                a = ran[-1]
                assert a[0] == rde.SUBCOMMAND
                if name == "cached":
                    at = a.index("--anno")
                    assert a[at + 2:at + 7] == ["--binary", "--factor-model", toy.DECODE, "--K", 4], a
                    assert a[at + 1] == got["cache"] and os.path.isfile(got["cache"] + ".bin")
                    assert "--pmtiles" not in a and "weighted ROI cache" in got["source"]
                else:
                    assert a[1] == "--pmtiles" and "--anno" not in a and got["cache"] is None
                    assert got["source"].endswith("/genes_all.pmtiles")
                assert a[a.index("--region-neg") + 1] == got["regions"]["A"]
                side = json.load(open(got["regions"]["A"]))["features"][0]["geometry"]["coordinates"]
                assert len(side) == 1 and len(side[0]) == 1, "the test is given the outer outline, as before"
        finally:
            pr.run, rde.panel_genes = real_run, real_genes

        # stops: one sentence, exit 2
        code, out, err = run(cache_roi.main, base[:5] + ["toyR,toyR"] + base[6:])
        assert code == 2 and err.startswith("error: Give each model once"), err
        code, out, err = run(cache_roi.main, base[:6] + base[8:])
        assert code == 2 and "at least one region" in err, err
        os.environ["ROI_CACHE_TEST_FAIL"] = "1"
        code, out, err = run(cache_roi.main, base + ["--refresh"])
        assert code == 2 and "did not write both files" in err, err
        os.environ.pop("ROI_CACHE_TEST_FAIL")
        out, last, st = composition("last")
        assert "--in-bin" in calls(log, "tiles2rois")[-1], "a failed export leaves the earlier cache in use"
    finally:
        roi_cache._head = real_head
        for k in ("ROI_CACHE_TEST_LOG", "FAKE_PUNKST_SOURCE", "ROI_CACHE_TEST_FAIL"):
            os.environ.pop(k, None)
        pr._OPTIONS.clear()


CHECKS = [check_boxes, check_cache_files, check_source_args, check_sums_route, check_scripts]


def main():
    try:
        for check in CHECKS:
            check()
            print(f"  ok: {check.__name__[6:]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_roi_cache.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
