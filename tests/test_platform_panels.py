#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline: toy
#   Catalogs and toy gene tiles written here (tests/pmtiles_toy.py), read with lite's Python reader; no punkst.
"""platform_panels: gene names matched without regard to case; the expansion table; the spec and its stops (more
than five genes, one colour twice, no centre); the field in the Dataset's coordinates, the turn and the flip; one
dot drawn at the right place, size and colour, the first gene on top, a count drawn as that many dots; an
expansion assay's panel showing the same tissue area; and the three commands on two toy Datasets: the gene table
with the started selection file and spec, the overview, and the panels, the grid figure with its 2000 px preview,
the coverage table, the caption file and the settings file.

Run: python3 tests/test_platform_panels.py   (needs numpy, pandas, matplotlib and Pillow)
"""

import contextlib
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import types

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)
sys.path.insert(0, TESTS_DIR)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import pmtiles_toy as ptoy  # noqa: E402
from cartoagent_lite import bookmark_file as bf  # noqa: E402
from cartoagent_lite import platform_panels as P  # noqa: E402
from cartoagent_lite import pmtiles_read as T  # noqa: E402

TMP = tempfile.mkdtemp(prefix="cartoagent_lite_panels_test_")
Z = 18
X0 = 2 ** (Z - 1)          # the tile east of x = 0
Y0 = 2 ** (Z - 1) - 1      # and north of y = 0: its south-west corner is the origin


def raises(fn):
    try:
        fn()
    except P.PanelsError as e:
        assert "\n" not in str(e) and str(e).endswith("."), str(e)
        return str(e)
    raise AssertionError("no PanelsError")


# ---------------------------------------------------------------- two toy Datasets

def toy_dataset(name, genes, points, upper=False):
    """A Catalog whose files are served from memory, and one gene tile file on disk. genes: {gene: count};
    points: [(x µm, y µm, gene, count)] inside the first tile."""
    ox, oy, size = T.tile_origin(Z, X0, Y0)
    step = size / 4096
    feats = [{"type": 1, "close": False, "rings": [[(round((x - ox) / step), round((oy - y) / step))]],
              "attrs": {"gene": g, "count": c}} for x, y, g, c in points]
    path = os.path.join(TMP, f"{name}.genes_bin1.pmtiles")
    ptoy.write_archive(path, {(Z, X0, Y0): ptoy.vector_tile([{"name": "mol", "features": feats}]),
                              (Z - 1, X0 // 2, Y0 // 2): ptoy.vector_tile([{"name": "mol", "features": feats[:2]}])},
                       metadata={"vector_layers": [{"id": "mol", "fields": {"gene": "String", "count": "Number"}}]})
    addr = bf.parse_address(f"s3://toy-bucket/data/{name}/catalog.yaml")
    data = {"assets": {"sge": {"counts": "genes_bin_counts.json", "bins": ["genes_bin1.pmtiles"]}}}
    table = json.dumps([{"gene": g, "count": c, "bin": 1} for g, c in genes.items()]).encode()

    def fetch(url, start=None, length=None):
        assert url.endswith("/genes_bin_counts.json"), url
        return table

    cat = bf.Catalog(addr, data, "0" * 64, fetch)
    cat.local = path
    return cat


def datasets():
    # A: a 'glomerulus' of Nphs2 around (60, 60), Umod along a line; B writes its genes in capitals, lacks NPHS2
    # and has the added marker PTGDS on the same place
    a = [(60 + dx, 60 + dy, "Nphs2", 1) for dx in (-6, 0, 6) for dy in (-6, 0, 6)]
    a += [(20 + 5 * i, 100, "Umod", 2) for i in range(10)] + [(60, 60, "Ptgds", 1)]
    b = [(60 + dx, 60 + dy, "PTGDS", 1) for dx in (-6, 0, 6) for dy in (-6, 0, 6)]
    b += [(20 + 5 * i, 100, "UMOD", 1) for i in range(10)]
    A = toy_dataset("toy-a", {"Nphs2": 900, "Umod": 2000, "Ptgds": 40, "Actb": 5000}, a)
    B = toy_dataset("toy-b", {"PTGDS": 700, "UMOD": 300}, b)
    return {A.address.address: A, B.address.address: B}


SPEC = """tissue: toy kidney
structure: a toy glomerulus
field_um: [100, 80]
um_per_px: 0.5
scalebar_um: 20
genes:
  - gene: Nphs2
    color: "#ff00ff"
    radius_um: 2
    opacity: 1
    marks: the glomerulus
    reference: a textbook
  - gene: Ptgds
    color: "#ffffff"
    radius_um: 2
    opacity: 1
    role: added
  - gene: Umod
    color: "#ffff00"
    radius_um: 1.5
    role: context
panels:
  - label: Platform A (whole transcriptome)
    dataset: s3://toy-bucket/data/toy-a/catalog.yaml
    center: [60, 70]
  - label: Platform B, targeted
    dataset: s3://toy-bucket/data/toy-b/catalog.yaml
    center: [60, 70]
"""


# ---------------------------------------------------------------- the checks

def check_names_and_expansion():
    assert P.match_genes(["Nphs2", "NPHS2", "Dcx"], ["NPHS2", "Umod"]) == {"Nphs2": "NPHS2", "NPHS2": "NPHS2",
                                                                           "Dcx": None}
    assert P.match_genes(["Abc"], ["ABC", "Abc"]) == {"Abc": "Abc"}, "the exact spelling comes first"
    table = P.expansion_table()
    assert table[("platform", "seq-scope-x")][0] == 3.0, "the shipped table lists the 3x expansion assay"
    assert P.expansion_factor("any", "Seq-Scope-X") == (3.0, "data/expansion.tsv, platform Seq-Scope-X")
    assert P.expansion_factor("any", "Xenium-V1") == (1.0, "")
    assert P.expansion_factor("any", "Seq-Scope-X", given=2.5) == (2.5, "given in the spec")
    assert P.expansion_factor("d1", "p", table={("dataset", "d1"): (4.0, "")})[0] == 4.0
    assert "above 0" in raises(lambda: P.expansion_factor("any", None, given=0))
    assert P.safe_name("Visium HD (probe, FFPE), human") == "visium_hd_probe_ffpe_human"
    with open(P.EXPANSION_TABLE, encoding="utf-8") as fh:
        assert fh.readline().rstrip("\n").split("\t") == ["kind", "key", "factor", "source"]


def check_spec():
    from cartoagent_lite import miniyaml
    raw = miniyaml.load(SPEC)
    S = P.normalize_spec(raw)
    assert [g["gene"] for g in S["genes"]] == ["Nphs2", "Ptgds", "Umod"]
    assert [g["role"] for g in S["genes"]] == ["main", "added", "context"]
    assert S["genes"][2]["opacity"] == P.DEFAULTS["opacity"] and S["columns"] == 2 and S["um_per_px"] == 0.5
    assert [p["tag"] for p in S["panels"]] == ["platform_a_whole_transcriptome", "platform_b_targeted"]
    assert S["panels"][0]["rotate"] == 0 and S["panels"][0]["flip"] is False
    # defaults: colours in order, a round scale bar of at most a quarter of the width
    S2 = P.normalize_spec({"field_um": [1500, 1000], "genes": ["A", "B", "C", "D", "E"],
                           "panels": [{"label": "x", "dataset": "s3://b/k/catalog.yaml", "center": [1, 2]}]})
    assert [g["color"] for g in S2["genes"]] == list(P.COLOURS) and S2["scalebar_um"] == 200.0
    assert P.nice_length(387.5) == 200.0 and P.nice_length(60) == 50.0
    # the stops
    six = dict(raw, genes=["A", "B", "C", "D", "E", "F"])
    assert "at most 5" in raises(lambda: P.normalize_spec(six))
    twice = dict(raw, genes=[{"gene": "A", "color": "#ff00ff"}, {"gene": "B", "color": "#FF00FF"}])
    assert "colour of its own" in raises(lambda: P.normalize_spec(twice))
    no_centre = dict(raw, panels=[{"label": "x", "dataset": "s3://b/k/catalog.yaml"}])
    assert "has no center" in raises(lambda: P.normalize_spec(no_centre))
    assert "does not know (zoom)" in raises(lambda: P.normalize_spec(dict(raw, zoom=18)))
    assert "role of A" in raises(lambda: P.normalize_spec(dict(raw, genes=[{"gene": "A", "role": "star"}])))
    assert "field_um" in raises(lambda: P.normalize_spec(dict(raw, field_um=None)))
    assert "pixels" in raises(lambda: P.normalize_spec(dict(raw, field_um=[90000, 90000])))


def check_geometry():
    assert P.field_box((100, 50), (40, 20)) == (80, 40, 120, 60)
    assert P.field_box((100, 50), (40, 20), expansion=3) == (40, 20, 160, 80)
    b = P.field_box((0, 0), (40, 20), rotate=90, margin_um=1)
    assert np.allclose(b, (-11, -21, 11, 21)), b
    size = (80, 40)
    px = lambda x, y, **k: tuple(float(v[0]) for v in P.to_pixels([x], [y], (100, 50), size, 0.5, **k))  # noqa: E731
    assert px(100, 50) == (40.0, 20.0) and px(110, 50) == (60.0, 20.0)
    assert px(100, 55) == (40.0, 30.0), "y grows downwards, as maps.py draws a box"
    assert np.allclose(px(110, 50, rotate=90), (40, 0)), "a turn of 90 degrees takes the right side to the top"
    assert np.allclose(px(110, 50, flip=True), (20, 20))
    assert np.allclose(px(130, 50, expansion=3), (60, 20)), "3 µm of an expansion assay are 1 µm of tissue"


def check_render():
    g = {"gene": "A", "name": "A", "color": "#ff00ff", "radius_um": 2.0, "opacity": 1.0}
    one = {"A": (np.array([50.25]), np.array([40.25]), np.array([1.0]))}
    img, drawn = P.render(one, [g], (50, 40), (200, 160), 0.5)
    assert img.shape == (160, 200, 3) and drawn == {"A": 1}
    assert tuple(img[80, 100]) == (255, 0, 255) and tuple(img[80, 103]) == (255, 0, 255)
    assert tuple(img[80, 106]) == (0, 0, 0) and tuple(img[10, 10]) == (0, 0, 0), "a dot of 2 µm is 4 pixels wide"
    lit = (img.sum(axis=2) > 0).sum()
    assert 40 <= lit <= 75, lit                            # about pi x 4.5 squared pixels
    # half opacity; two molecules in one place cover more; a count of 2 is two molecules
    half = dict(g, opacity=0.5)
    v1 = P.render(one, [half], (50, 40), (200, 160), 0.5)[0][80, 100, 0]
    two = {"A": (np.array([50.25, 50.25]), np.array([40.25, 40.25]), np.array([1.0, 1.0]))}
    v2 = P.render(two, [half], (50, 40), (200, 160), 0.5)[0][80, 100, 0]
    cnt = {"A": (np.array([50.25]), np.array([40.25]), np.array([2.0]))}
    img3, drawn3 = P.render(cnt, [half], (50, 40), (200, 160), 0.5)
    # a half-covered pixel is 127 or 128 by the rounding of the machine; allow one grey level
    v3 = img3[80, 100, 0]
    assert abs(int(v1) - 128) <= 1 and abs(int(v2) - 191) <= 1 and abs(int(v3) - 191) <= 1, (v1, v2, v3)
    assert drawn3 == {"A": 2}, drawn3
    # the first gene of the list is on top
    b = {"gene": "B", "name": "B", "color": "#00ffff", "radius_um": 2.0, "opacity": 1.0}
    both = dict(one, B=one["A"])
    assert tuple(P.render(both, [g, b], (50, 40), (200, 160), 0.5)[0][80, 100]) == (255, 0, 255)
    assert tuple(P.render(both, [b, g], (50, 40), (200, 160), 0.5)[0][80, 100]) == (0, 255, 255)
    # a molecule outside the field is not counted, and a dot at the edge is drawn in part
    edge = {"A": (np.array([-0.5]), np.array([40.25]), np.array([1.0]))}
    img4, drawn4 = P.render(edge, [g], (50, 40), (200, 160), 0.5)
    assert drawn4 == {"A": 0} and img4[80, 0, 0] > 0
    # an expansion assay: the same tissue place gives the same picture
    far = {"A": (np.array([3 * 50.25]), np.array([3 * 40.25]), np.array([1.0]))}
    img5, _ = P.render(far, [g], (150, 120), (200, 160), 0.5, expansion=3.0)
    assert np.array_equal(img5, img)
    # a gene the Dataset has but with no molecule in the field
    img6, drawn6 = P.render({}, [g], (50, 40), (200, 160), 0.5)
    assert drawn6 == {"A": 0} and not img6.any()


def args(**kw):
    base = {"work": os.path.join(TMP, "work"), "punkst": None, "out_dir": None, "only": None}
    return types.SimpleNamespace(**dict(base, **kw))


def check_commands():
    cats = datasets()
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    out = os.path.join(TMP, "run")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_genes(args(datasets=list(cats), genes="Nphs2,Ptgds,Umod,Dcx", tissue="toy kidney",
                                out_dir=out), opener=opener) == 0
    said = buf.getvalue()
    assert "on every panel: Ptgds, Umod" in said and "not on it" in said, said
    with open(os.path.join(out, "gene_table.tsv")) as fh:
        table = list(csv.DictReader(fh, delimiter="\t"))
    assert list(table[0]) == list(P.GENE_TABLE) and len(table) == 8
    got = {(r["dataset"], r["gene"]): r for r in table}
    assert got[("toy-a", "Nphs2")]["molecules"] == "900" and got[("toy-a", "Nphs2")]["rank"] == "3"
    b = got[("toy-b", "Ptgds")]
    assert (b["on_panel"], b["name_in_dataset"], b["molecules"], b["rank"]) == ("yes", "PTGDS", "700", "1"), b
    assert got[("toy-b", "Nphs2")]["on_panel"] == "no" and got[("toy-b", "Nphs2")]["molecules"] == "0"
    assert got[("toy-a", "Dcx")]["n_genes"] == "4" and got[("toy-a", "Dcx")]["n_molecules"] == "7940"
    with open(os.path.join(out, "SELECTION.md")) as fh:
        sel = fh.read()
    assert "`s3://toy-bucket/data/toy-a/catalog.yaml`" in sel and "## One Dataset per technology, and why" in sel
    started = P.load_spec(os.path.join(out, "panels.yaml"))            # the started spec is a spec already
    assert [g["gene"] for g in started["genes"]] == ["Nphs2", "Ptgds", "Umod", "Dcx"]
    assert [p["dataset"] for p in started["panels"]] == list(cats)
    with open(os.path.join(out, "SELECTION.md"), "w") as fh:
        fh.write("mine\n")
    with contextlib.redirect_stdout(buf):
        P.run_genes(args(datasets=list(cats), genes="Umod", tissue="", out_dir=out), opener=opener)
    with open(os.path.join(out, "SELECTION.md")) as fh:
        assert fh.read() == "mine\n", "a selection file that is there is never written over"

    # the overview: a box at full detail, and the whole Sample from a thinned level
    over = os.path.join(out, "overview")
    with contextlib.redirect_stdout(buf):
        assert P.run_overview(args(dataset="s3://toy-bucket/data/toy-a/catalog.yaml", genes="NPHS2,Umod,Dcx",
                                   box="0,0,120,120", zoom=None, dot=None, name="a-crop", out_dir=over),
                              opener=opener, binary=False) == 0
        assert P.run_overview(args(dataset="s3://toy-bucket/data/toy-a/catalog.yaml", genes="Nphs2", box=None,
                                   zoom=None, dot=None, name=None, out_dir=over), opener=opener, binary=False) == 0
    assert "zoom level 17, a thinned copy" in buf.getvalue() and "not on the panel: Dcx" in buf.getvalue()
    assert Image.open(os.path.join(over, "a-crop.png")).size[0] > 500
    assert os.path.isfile(os.path.join(over, "toy-a.overview.png")) and os.path.isfile(os.path.join(over, "a-crop.md"))
    assert "None of the genes" in raises(lambda: P.run_overview(
        args(dataset="s3://toy-bucket/data/toy-b/catalog.yaml", genes="Dcx", box=None, zoom=None, dot=None,
             name=None, out_dir=over), opener=opener, binary=False))

    # the figure
    spec = os.path.join(out, "panels.yaml")
    with open(spec, "w") as fh:
        fh.write(SPEC)
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args(spec=spec), opener=opener, binary=False) == 0
    names = sorted(os.listdir(os.path.join(out, "out")))
    assert names == ["platform_a_whole_transcriptome.json", "platform_a_whole_transcriptome.png",
                     "platform_b_targeted.json", "platform_b_targeted.png"], names
    pa = np.asarray(Image.open(os.path.join(out, "out", names[1])).convert("RGB"))
    pb = np.asarray(Image.open(os.path.join(out, "out", names[3])).convert("RGB"))
    assert pa.shape == pb.shape == (160, 200, 3), "one field size and one scale for every panel"
    # the glomerulus sits at the same pixels in both: magenta in A (Nphs2 on top of Ptgds), white in B
    assert tuple(pa[60, 100]) == (255, 0, 255) and tuple(pb[60, 100]) == (255, 255, 255)
    assert tuple(pa[140, 40]) != (0, 0, 0) and pa[140, 40, 2] < 80, "Umod is yellow, 30 µm below the centre"
    # the scale bar: 20 µm are 40 pixels, white, at the bottom right of both panels
    for im in (pa, pb):
        white = np.all(im[150:160, 100:] == 255, axis=2)
        assert white.sum(axis=1).max() == 40, white.sum(axis=1).max()
    with open(os.path.join(out, "coverage.tsv")) as fh:
        cov = {(r["panel"], r["gene"]): r for r in csv.DictReader(fh, delimiter="\t")}
    assert len(cov) == 6 and list(next(iter(cov.values()))) == list(P.COVERAGE)
    a_n, b_n = cov[("Platform A (whole transcriptome)", "Nphs2")], cov[("Platform B, targeted", "Nphs2")]
    assert (a_n["on_panel"], a_n["molecules_in_field"], a_n["molecules_in_dataset"]) == ("yes", "9", "900"), a_n
    assert (b_n["on_panel"], b_n["molecules_in_field"]) == ("no", "0")
    b_p = cov[("Platform B, targeted", "Ptgds")]
    assert (b_p["name_in_dataset"], b_p["molecules_in_field"], b_p["relies_on"], b_p["role"]) == \
        ("PTGDS", "9", "yes", "added"), b_p
    assert cov[("Platform A (whole transcriptome)", "Ptgds")]["relies_on"] == ""
    assert cov[("Platform A (whole transcriptome)", "Umod")]["molecules_in_field"] == "20", "a count of 2 is two"
    with open(os.path.join(out, "figure.caption.md")) as fh:
        cap = fh.read()
    for words in ("100 x 80 µm", "scale bar is 20 µm", "**Nphs2** (#ff00ff, radius 2 µm, opacity 1; main): the "
                  "glomerulus [a textbook]", "not on its panel: Nphs2", "through the added marker Ptgds",
                  "`s3://toy-bucket/data/toy-b/catalog.yaml`"):
        assert words in cap, words
    with open(os.path.join(out, "settings.json")) as fh:
        st = json.load(fh)
    assert st["reader"] == "Python" and st["settings"]["scalebar_um"] == 20 and st["max_genes"] == 5
    assert st["panels"][1]["missing"] == ["Nphs2"] and st["panels"][1]["expansion"] == 1.0
    fig = Image.open(os.path.join(out, "figure.png"))
    assert fig.size[0] == 2 * 200 + 6 and fig.size[1] > 160, fig.size
    assert Image.open(os.path.join(out, "figure_preview.png")).size == fig.size, "a small figure is not enlarged"
    # the legend row names every gene: three swatches in the genes' colours below the panels
    strip = np.asarray(fig.convert("RGB"))[-20:]
    for colour in ((255, 0, 255), (255, 255, 0)):
        assert np.all(strip == colour, axis=2).any(), f"no legend swatch in {colour}"
    # --only draws one panel again and keeps the other; an unknown label is a stop
    before = os.path.getmtime(os.path.join(out, "out", names[1]))
    with contextlib.redirect_stdout(buf):
        P.run_draw(args(spec=spec, only=["Platform B, targeted"]), opener=opener, binary=False)
    assert os.path.getmtime(os.path.join(out, "out", names[1])) == before
    assert "does not have (nope)" in raises(lambda: P.run_draw(args(spec=spec, only=["nope"]), opener=opener,
                                                                binary=False))
    # a wide figure gets a preview of 2000 pixels
    big = P.normalize_spec(dict(json.loads(json.dumps(st["settings"])), columns=2))
    wide = os.path.join(TMP, "wide.png")
    Image.new("RGB", (1500, 300), "black").save(wide)
    f, pv = P.assemble(big, [{"png": wide, "label": "one", "note": ""}, {"png": wide, "label": "two",
                                                                         "note": "no X on this panel"}],
                       os.path.join(TMP, "wide", "figure.png"))
    assert Image.open(f).size[0] == 3025 and Image.open(pv).size[0] == P.PREVIEW_WIDTH
    assert os.path.basename(pv) == "figure_preview.png"


def check_script_stops():
    """The command line: one sentence for a spec that is not there; the help of each command."""
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = P.main(["draw", "--spec", os.path.join(TMP, "none.yaml"), "--work", os.path.join(TMP, "w")])
    assert code == 2 and err.getvalue().startswith("error: The spec") and err.getvalue().count("\n") == 1
    for sub in ("genes", "overview", "draw"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                P.main([sub, "--help"])
            except SystemExit as e:
                assert e.code == 0
        assert "--work" in out.getvalue() and "--out-dir" in out.getvalue()


CHECKS = [check_names_and_expansion, check_spec, check_geometry, check_render, check_commands, check_script_stops]


def main():
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_platform_panels.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
