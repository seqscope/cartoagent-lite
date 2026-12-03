#!/usr/bin/env python3
"""A region with a hole on the routes that read the molecule table.

The molecule table is cut by the outer outline of a region only, so it also counts the molecules inside a hole,
with any punkst. composition.py and marker_shares.py read it for a `-cell` layer or --groups: one warning line then
names the region with a hole, also with punkst v0.1.6 (before 2026-12-03 only a punkst v0.1.5 gave the warning).
The Python reader of two pixel models (composition.molecule_table, rule "rois", the route of crosstab.py without
punkst) leaves the hole out; a region whose hole was added since an earlier read in the same --work folder is read
again (before 2026-12-03 the earlier table was reused and the hole counted).

Offline: the toy Dataset of the crosstab tests (made-up molecules and cells) and stand-ins for punkst v0.1.5 and
v0.1.6 (tests/regions_toy.py, tests/punkst_sums_toy.py), and the toy archive of tests/test_molecules.py."""

import contextlib
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd  # noqa: E402

import test_crosstab as tc  # noqa: E402
import punkst_sums_toy as t2r  # noqa: E402
import regions_toy as toy  # noqa: E402
import test_molecules as tm  # noqa: E402
from cartoagent_lite import composition as C, marker_shares as MS, punkst_run as pr  # noqa: E402
from cartoagent_lite import regions as R  # noqa: E402

TMP = tc.TMP
OUTER = [[10, 60], [160, 60], [160, 160], [10, 160], [10, 60]]
HOLE = [[60, 90], [110, 90], [110, 130], [60, 130], [60, 90]]


def run(mod, argv):
    pr._OPTIONS.clear()
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = mod.main(argv)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


def region_file(path, rings):
    with open(path, "w") as fh:
        json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"title": "ring"},
                   "geometry": {"type": "Polygon", "coordinates": rings}}]}, fh)
    return path


def check_cell_layer_names_the_hole():
    folder, mol, ctab = tc.toy_dataset()
    os.environ["FAKE_PUNKST_SOURCE"], os.environ["FAKE_PUNKST_CELLS"] = mol, ctab
    os.makedirs(os.path.join(TMP, "p15"))
    old = toy.stand_in(os.path.join(TMP, "p15"))
    new = t2r.stand_in(os.path.join(TMP, "p16"), old)
    holed = region_file(os.path.join(TMP, "holed.geojson"), [OUTER, HOLE])
    plain = region_file(os.path.join(TMP, "plain.geojson"), [OUTER])
    for i, (mod, extra) in enumerate(((C, []), (MS, ["--gene-set", "all=" + ",".join(sorted(set(pd.read_csv(mol, sep="\t")["gene"])))]))):
        for j, (rois, punkst) in enumerate(((holed, new), (holed, old), (plain, new))):
            argv = ["--dataset", tc.ADDR, "--catalog-dir", folder, "--models", "toyR,toyC-cell", "--rois", rois,
                    "--out-dir", os.path.join(TMP, f"o{i}{j}"), "--work", os.path.join(TMP, f"w{i}{j}"),
                    "--punkst", punkst, "--no-plot"] + extra
            code, out, err = run(mod, argv)
            assert code == 0, err
            warn = [ln for ln in err.splitlines() if "has a hole" in ln]
            if rois == plain:
                assert not warn, err
                continue
            assert len(warn) == 1 and "Region ring has a hole" in warn[0], (mod.__name__, punkst, err)
            assert "counts the molecules inside the hole" in warn[0] and "v0.1.5" not in warn[0], warn
            assert "v0.1.5" not in err, "the table is read for the -cell layer, not because of punkst v0.1.5"


def check_python_read_follows_the_hole():
    path, _kept = tm.toy_archive(os.path.join(TMP, "data"))
    R.molecules_source = lambda catalog: path
    catalog, _ = C._open(toy.ADDR, toy.TOY)
    outer = [[230.0, 150.0], [330.0, 150.0], [330.0, 250.0], [230.0, 250.0], [230.0, 150.0]]
    hole = [[260.0, 180.0], [300.0, 180.0], [300.0, 220.0], [260.0, 220.0], [260.0, 180.0]]

    def reg(rings):
        return [("ring", [("ring", {"type": "Feature", "properties": {"title": "ring"},
                                    "geometry": {"type": "Polygon", "coordinates": rings}})])]
    n = {}
    for tag, rings, work in (("plain", [outer], "A"), ("holed", [outer, hole], "A"), ("fresh", [outer, hole], "B"),
                             ("again", [outer, hole], "A"), ("plain again", [outer], "A")):
        said = []
        t = C.molecule_table(None, catalog, ["toyR"], reg(rings), os.path.join(TMP, "mt" + work), rule="rois",
                             say=said.append)
        n[tag] = (len(t), "(read earlier)" in said[-1])
    assert n["holed"][0] < n["plain"][0] and not n["holed"][1], ("a hole added: read again", n)
    assert n["holed"][0] == n["fresh"][0], n
    assert n["again"] == (n["holed"][0], True), ("the same outline and hole: the earlier table", n)
    assert n["plain again"] == (n["plain"][0], False), ("the hole removed: read again", n)


CHECKS = [check_cell_layer_names_the_hole, check_python_read_follows_the_hole]


def main():
    import shutil
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_table_holes.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
