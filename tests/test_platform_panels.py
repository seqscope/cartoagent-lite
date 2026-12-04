#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the cross-platform panels). Transform: author. Offline: toy
#   Catalogs and toy gene tiles written here (tests/pmtiles_toy.py), read with lite's Python reader; no punkst.
"""platform_panels: gene names matched without regard to case; the expansion table; the spec and its stops (more
than five genes, one colour twice, no centre); the field in the Dataset's coordinates, the turn and the flip; one
dot drawn at the right place, size and colour, the first gene on top, a count drawn as that many dots; an
expansion assay's panel showing the same tissue area; and the three commands on two toy Datasets: the gene table
with the started selection file and spec, the overview, and the panels, the grid figure with its 2000 px preview,
the coverage table, the caption file and the settings file. The rules of a figure that compares: a gene listed
with zero molecules or without counts is a state of its own; no shared gene, or a panel with fewer than two of the
genes, is not drawn unless overruled, and the caption then begins by saying so; the share of the field covered by
dots and by tissue, with the notes full, nearly empty and partly outside tissue; records that are squares drawn
without a mesh of dark lines; the scale bar on a dark box and no expansion note in the picture; several Datasets
on one overview sheet, the field of each panel as a box on its whole Sample, several specs in one call, and the
titles and Datasets given to the session log. The combined figure: a gene names the region it marks, the legend
reads "region: GENE" and wraps, the title and the caption are built from the regions, coverage.tsv has a region
column; draw stops unless every main and added gene is measured on every panel, there are three panels and two
regions (each number an option); the gene table by region, its advice and the spec it starts. What the check of
the combined figure found: every gene of every role on every panel, one panel per Dataset and per technology, the
started spec (TODO, centres of [0, 0]) never drawn, a field without molecules of the genes, a gene listed without
counts kept by the advice, one gene per region whatever the capitals, more genes than colours, and a legend entry
wider than the figure wrapped.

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
    assert table[("platform", "seq-scope-x")][0] == 3.0, "the settings file data/expansion.tsv lists the 3x expansion assay"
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
    assert "at most 5 (option --max-genes)" in raises(lambda: P.normalize_spec(six))
    twice = dict(raw, genes=[{"gene": "A", "color": "#ff00ff"}, {"gene": "B", "color": "#FF00FF"}])
    assert "colour of its own" in raises(lambda: P.normalize_spec(twice))
    no_centre = dict(raw, panels=[{"label": "x", "dataset": "s3://b/k/catalog.yaml"}])
    assert "has no center" in raises(lambda: P.normalize_spec(no_centre))
    assert "does not know (zoom)" in raises(lambda: P.normalize_spec(dict(raw, zoom=18)))
    assert "role of A" in raises(lambda: P.normalize_spec(dict(raw, genes=[{"gene": "A", "role": "star"}])))
    assert "field_um" in raises(lambda: P.normalize_spec(dict(raw, field_um=None)))
    assert "pixels" in raises(lambda: P.normalize_spec(dict(raw, field_um=[90000, 90000])))
    # a new spec: the labels name the organism and the disease only where these differ within the set
    from types import SimpleNamespace as NS

    def ds(name):
        return NS(address=NS(catalog_id=name, address=f"s3://b/{name}/catalog.yaml"))
    rows = [(ds("a"), {"platform": "Xenium", "organism": "Mus musculus", "disease": "normal"}, 1),
            (ds("b"), {"platform": "Visium HD", "organism": "mus  musculus", "disease": "fibrosis"}, 1),
            (ds("c"), {"platform": "", "organism": "Mus musculus", "disease": ""}, 1)]
    assert P.panel_labels(rows) == ["Xenium, normal", "Visium HD, fibrosis", "c, disease not given"]
    assert P.panel_labels(rows[:1]) == ["Xenium"]
    made = P.normalize_spec(miniyaml.load(P.spec_text("kidney", rows[:2], ["Umod"])
                                          .replace("TODO", "x").replace("[0, 0]", "[1, 2]")))
    assert [p["label"] for p in made["panels"]] == ["Xenium, normal", "Visium HD, fibrosis"]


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
    """The options of a command. The toy sets of the earlier checks have two Datasets, so these checks state
    --min-panels 2; the default of three is checked in check_combined_figure (args3)."""
    base = {"work": os.path.join(TMP, "work"), "punkst": None, "out_dir": None, "only": None, "min_panels": 2}
    return types.SimpleNamespace(**dict(base, **kw))


def args3(**kw):
    """The options with every default of the script."""
    return args(**dict({"min_panels": None}, **kw))


def three_datasets():
    """A, B and a third Dataset that has every gene: a set of three technologies."""
    cats = datasets()
    e = [(60 + dx, 60 + dy, "Ptgds", 1) for dx in (-6, 0, 6) for dy in (-6, 0, 6)]
    e += [(20 + 5 * i, 100, "Umod", 1) for i in range(10)] + [(60, 60, "Nphs2", 1)]
    E = toy_dataset("toy-e", {"Nphs2": 300, "Umod": 800, "Ptgds": 90}, e)
    cats[E.address.address] = E
    return cats


# The combined figure: two regions, one gene each, every gene measured on all three Datasets.
REGION_SPEC = """tissue: toy kidney
field_um: [100, 80]
um_per_px: 0.5
scalebar_um: 20
columns: 3
genes:
  - gene: Ptgds
    region: glomerulus
    color: "#ff00ff"
    radius_um: 2
    opacity: 1
    marks: the glomerular tuft
    reference: a textbook
  - gene: Umod
    region: thick ascending limb
    color: "#ffff00"
    radius_um: 1.5
panels:
  - label: Platform A (whole transcriptome)
    dataset: s3://toy-bucket/data/toy-a/catalog.yaml
    center: [60, 70]
  - label: Platform B, targeted
    dataset: s3://toy-bucket/data/toy-b/catalog.yaml
    center: [60, 70]
  - label: Platform E
    dataset: s3://toy-bucket/data/toy-e/catalog.yaml
    center: [60, 70]
"""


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
    assert P.GENE_TABLE[:11] == ("dataset", "platform", "organism", "disease", "n_genes", "n_molecules", "gene",
                                 "on_panel", "name_in_dataset", "molecules", "rank"), "the earlier columns stay"
    got = {(r["dataset"], r["gene"]): r for r in table}
    assert got[("toy-a", "Nphs2")]["molecules"] == "900" and got[("toy-a", "Nphs2")]["rank"] == "3"
    b = got[("toy-b", "Ptgds")]
    assert (b["on_panel"], b["name_in_dataset"], b["molecules"], b["rank"]) == ("yes", "PTGDS", "700", "1"), b
    assert got[("toy-b", "Nphs2")]["on_panel"] == "no" and got[("toy-b", "Nphs2")]["molecules"] == "0"
    assert got[("toy-a", "Dcx")]["n_genes"] == "4" and got[("toy-a", "Dcx")]["n_molecules"] == "7940"
    with open(os.path.join(out, "SELECTION.md")) as fh:
        sel = fh.read()
    assert "`s3://toy-bucket/data/toy-a/catalog.yaml`" in sel and "## One Dataset per technology, and why" in sel
    started = P.load_spec(os.path.join(out, "panels.yaml"), draft=True)    # what overview reads of it
    assert [g["gene"] for g in started["genes"]] == ["Nphs2", "Ptgds", "Umod", "Dcx"]
    assert [p["dataset"] for p in started["panels"]] == list(cats)
    # ... but draw does not draw it as it is: its centres and its TODO values are to be filled in first
    msg = raises(lambda: P.load_spec(os.path.join(out, "panels.yaml")))
    assert msg.startswith("The centre of 'toy-a', 'toy-b' is still [0, 0], the value the gene table leaves") and \
        "TODO for structure, marks of Nphs2" in msg, msg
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
    assert P.TITLES["overview"] == "Overview: toy-a (Nphs2)", P.TITLES["overview"]
    assert "None of the genes" in raises(lambda: P.run_overview(
        args(dataset="s3://toy-bucket/data/toy-b/catalog.yaml", genes="Dcx", box=None, zoom=None, dot=None,
             name=None, out_dir=over), opener=opener, binary=False))

    # the figure
    spec = os.path.join(out, "panels.yaml")
    with open(spec, "w") as fh:
        fh.write(SPEC)
    # a spec of the earlier form, whose main gene one panel lacks: not drawn by default (check_draw_rules), so
    # the files of a figure are checked here on one drawn with --draw-anyway
    assert "Nphs2 is not measured on 'Platform B, targeted' (not on the panel)." in raises(
        lambda: P.run_draw(args(spec=spec), opener=opener, binary=False))
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args(spec=spec, draw_anyway=True), opener=opener, binary=False) == 0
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
    for words in ("100 x 80 µm", "scale bar is 20 µm", "- **Nphs2** (magenta): the glomerulus",
                  "- Nphs2: #ff00ff, radius 2 µm, opacity 1; main [a textbook]", "not on its panel: Nphs2",
                  "no Nphs2 on this panel", "through the added marker Ptgds",
                  "`s3://toy-bucket/data/toy-b/catalog.yaml`", "A ratio of counts between two panels describes "
                  "these two fields: it is not the sensitivity of a platform", "gives no cause"):
        assert words in cap, words
    assert "depth is part of the comparison" not in cap and "**Not a comparison of like with like.**" in cap
    # what the reader needs comes first; colours as numbers, radii and addresses come under the heading Settings
    head, settings = cap.split("## Settings")
    assert "#ff00ff" not in head and "s3://" not in head and "radius" not in head and "s3://" in settings
    assert P.COVERAGE[:9] == ("panel", "dataset", "gene", "role", "on_panel", "name_in_dataset",
                              "molecules_in_dataset", "molecules_in_field", "relies_on"), "the earlier columns stay"
    assert (a_n["state"], b_n["state"], b_n["field_share_dots"]) == (P.MEASURED, P.NOT_LISTED, ""), (a_n, b_n)
    assert 0 < float(a_n["field_share_dots"]) < 0.1 and 0 < float(a_n["field_share_tissue"]) <= 1, a_n
    # where the fields lie: every Dataset's whole Sample with the field as a box, and its caption beside it
    where = np.asarray(Image.open(os.path.join(out, "field_locations.png")).convert("RGB"))
    assert np.all(where == (0, 255, 0), axis=2).sum() > 200, "the field is drawn as a box"
    with open(os.path.join(out, "field_locations.caption.md")) as fh:
        assert "2 Datasets" in fh.read()
    assert P.TITLES["draw"] == "a toy glomerulus: 2 panels, not a comparison (drawn anyway)", P.TITLES["draw"]
    with open(os.path.join(out, "settings.json")) as fh:
        st = json.load(fh)
    assert st["reader"] == "Python" and st["settings"]["scalebar_um"] == 20 and st["max_genes"] == 5
    assert st["panels"][1]["missing"] == ["Nphs2"] and st["panels"][1]["expansion"] == 1.0
    assert st["not_a_comparison"] == ["Nphs2 is not measured on 'Platform B, targeted' (not on the panel)."]
    assert st["panel_notes"]["full_share"] == P.FULL_SHARE and (st["min_panels"], st["min_regions"]) == (2, 2)
    assert st["panels"][1]["states"]["Nphs2"] == P.NOT_LISTED and st["panels"][0]["bin_um"] == 0.0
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
        P.run_draw(args(spec=spec, only=["Platform B, targeted"], draw_anyway=True), opener=opener, binary=False)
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


def check_states_and_rules():
    """A gene's state in a Dataset, and the two rules of a figure that compares."""
    assert P.gene_state(None, None) == P.NOT_LISTED and P.gene_state("A", 12) == P.MEASURED
    assert P.gene_state("A", 0) == P.NO_MOLECULES and P.gene_state("A", None) == P.NO_COUNTS
    assert P.gene_state("A", None, in_field=7) == P.MEASURED, "molecules in the field show the gene is measured"
    assert P.gene_state("A", 0, in_field=0) == P.NO_MOLECULES
    spec = {"genes": [{"gene": "M", "role": "main"}, {"gene": "A", "role": "added"}, {"gene": "C", "role": "context"}]}
    yes, no, zero, unk = P.MEASURED, P.NOT_LISTED, P.NO_MOLECULES, P.NO_COUNTS
    ok = [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": yes, "A": yes, "C": no})]
    assert P.shared_gene_problems(spec, ok) == ["C is not measured on 'two' (not on the panel)."], \
        "every gene of the figure on every panel, whatever its role: a context gene is no exception"
    ok = [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": yes, "A": yes, "C": yes})]
    assert P.shared_gene_problems(spec, ok) == []
    # a gene that names a region and is given the role context is held to the rule too (the check found a
    # region's gene kept as context to get past it)
    ctx = {"genes": [{"gene": "Prox1", "role": "main", "region": "dentate gyrus"},
                     {"gene": "Mbp", "role": "context", "region": "white matter"}]}
    assert P.shared_gene_problems(ctx, [("a", {"Prox1": yes, "Mbp": yes}), ("d", {"Prox1": yes, "Mbp": no})])[0] == \
        "Mbp (white matter) is not measured on 'd' (not on the panel)."
    # every main and added gene on every panel: a main gene one panel lacks is a problem although an added gene
    # is shared (no gene is swapped from one panel to the next)
    got = P.shared_gene_problems(spec, [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": no, "A": yes, "C": yes})])
    assert got == ["M is not measured on 'two' (not on the panel)."], got
    got = P.shared_gene_problems(spec, [("one", {"M": yes, "A": no, "C": yes}), ("two", {"M": no, "A": yes, "C": yes})])
    assert got == ["M is not measured on 'two' (not on the panel).", "A is not measured on 'one' (not on the panel)."], got
    # a gene with zero molecules is not measured; a panel with one gene is said too
    got = P.shared_gene_problems(spec, [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": zero, "A": yes, "C": no})])
    assert got == ["M is not measured on 'two' (listed, no molecules).", "C is not measured on 'two' (not on the "
                   "panel).", "'two' has only A of the 3 genes."], got
    got = P.shared_gene_problems(spec, [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": no, "A": no, "C": no}),
                                        ("three", {"M": no, "A": yes, "C": yes})])
    assert got == ["M is not measured on 'two' (not on the panel) and 'three' (not on the panel).",
                   "A is not measured on 'two' (not on the panel).", "C is not measured on 'two' (not on the panel).",
                   "'two' has none of the 3 genes."], got
    # counts not available: passes before the field is read, not after
    late = [("one", {"M": yes, "A": yes, "C": yes}), ("two", {"M": unk, "A": unk, "C": unk})]
    assert P.shared_gene_problems(spec, late, unknown_ok=True) == [] and len(P.shared_gene_problems(spec, late)) == 4
    # a spec of one gene needs that one gene
    one = {"genes": [{"gene": "M", "role": "main"}]}
    assert P.shared_gene_problems(one, [("a", {"M": yes}), ("b", {"M": yes})]) == []
    sentence = P.refusal(["X is so.", "Y is so."])
    assert "\n" not in sentence and sentence.endswith(".") and "--draw-anyway" in sentence
    assert sentence.startswith("Not drawn. X is so. Y is so. Mend the spec, or report this set as having no figure in one line"), sentence
    # the notes of a panel, at the stated thresholds
    assert P.panel_warnings({"A": P.FULL_SHARE, None: P.FULL_SHARE}, 1.0, 50)[0].startswith("full (A covers 50 %")
    assert P.panel_warnings({"A": P.FULL_SHARE - 0.01, None: 0.9}, 1.0, 50) == [], "full is about one gene"
    assert P.panel_warnings({"A": 0.01, None: P.EMPTY_SHARE - 0.001}, 1.0, 50)[0].startswith("nearly empty")
    assert P.panel_warnings({"A": 0.01, None: P.EMPTY_SHARE}, 1.0, 50) == []
    assert P.panel_warnings({None: 0.2}, P.TISSUE_MIN_SHARE - 0.01, P.TISSUE_MIN_PER_CELL) == \
        ["field partly outside tissue (tissue in 89 % of the field)"]
    assert P.panel_warnings({None: 0.2}, 0.3, P.TISSUE_MIN_PER_CELL - 1) == [], "a thin Dataset is not judged"
    assert P.panel_warnings({None: 0.2}, None, 0) == []
    assert (P.FULL_SHARE, P.EMPTY_SHARE, P.TISSUE_MIN_SHARE, P.TISSUE_CELL_UM) == (0.5, 0.05, 0.9, 50.0)


def check_shares_and_squares():
    """The share of the field under dots and under tissue; records that are squares are drawn without a mesh."""
    g = {"gene": "A", "name": "A", "color": "#ffff00", "radius_um": 2.0, "opacity": 1.0}
    # dots over the left half of a 100 x 100 µm field only
    rng = np.random.default_rng(1)
    x, y = rng.random(4000) * 50, rng.random(4000) * 100
    sh = {}
    P.render({"A": (x, y, np.ones(4000))}, [g], (50, 50), (200, 200), 0.5, shares=sh)
    assert 0.45 < sh["A"] < 0.56 and sh[None] == sh["A"], sh
    t, per = P.tissue_share(x, y, (50, 50), (200, 200), 0.5)
    assert t == 0.5 and per == 2000, (t, per)                     # 2 of the 4 squares of 50 µm hold molecules
    t3, _ = P.tissue_share(3 * x, 3 * y, (150, 150), (200, 200), 0.5, expansion=3.0)
    assert t3 == 0.5, "an expansion assay: the same tissue area"
    assert P.tissue_share(np.zeros(0), np.zeros(0), (50, 50), (200, 200), 0.5) == (0.0, 0.0)
    faint = dict(g, opacity=0.3)
    sh2 = {}
    P.render({"A": (np.array([50.0]), np.array([50.0]), np.array([1.0]))}, [faint], (50, 50), (200, 200), 0.5, shares=sh2)
    assert 0 < sh2["A"] < 0.01, "one faint dot still counts as covered where it lies"
    # squares of 2 µm, turned by one degree, each with 3 molecules; a few squares empty
    ii, jj = np.meshgrid(np.arange(60), np.arange(60))
    keep = rng.random(ii.size) > 0.1
    a = np.radians(1.0)
    lx = (2.0 * (ii.ravel() * np.cos(a) - jj.ravel() * np.sin(a)) + 4)[keep]
    ly = (2.0 * (ii.ravel() * np.sin(a) + jj.ravel() * np.cos(a)) + 1)[keep]
    step = P.lattice_step(lx, ly)
    assert 1.98 <= step <= 2.03, step
    assert P.lattice_step(rng.random(3000) * 100, rng.random(3000) * 100) == 0.0, "molecules with their own places"
    assert P.lattice_step(lx[:50], ly[:50]) == 0.0, "too few places to say"
    small = dict(g, radius_um=0.65, opacity=0.9)
    pts = {"A": (lx, ly, np.full(len(lx), 3.0))}
    before, after = {}, {}
    im0, d0 = P.render(pts, [small], (62, 62), (150, 150), 0.65, shares=before)
    im1, d1 = P.render(pts, [small], (62, 62), (150, 150), 0.65, shares=after, bin_units=step)
    im2, _ = P.render(pts, [small], (62, 62), (150, 150), 0.65, bin_units=step)
    assert np.array_equal(im1, im2), "the random places are the same in every run"
    assert abs(d1["A"] - d0["A"]) <= 0.03 * d0["A"], "the molecules are the same, but for a few at the edge"
    assert before[None] < 0.6 and after[None] > before[None] + 0.25, (before, after)   # the gaps between the discs fill

    def lined(img):          # how much of the dark lies in lines: dark pixels whose row or column is mostly dark
        dark = img.sum(axis=2) == 0
        return float((dark & ((dark.mean(axis=1) > 0.5)[:, None] | (dark.mean(axis=0) > 0.5)[None, :])).mean())
    # a lattice that is not turned: the discs at the squares' centres leave whole dark lines, the spread ones none
    sq = {"A": (2.0 * ii.ravel() + 4.3, 2.0 * jj.ravel() + 1.3, np.full(ii.size, 3.0))}
    m0, _ = P.render(sq, [small], (62, 62), (150, 150), 0.65)
    m1, _ = P.render(sq, [small], (62, 62), (150, 150), 0.65, bin_units=P.lattice_step(sq["A"][0], sq["A"][1]))
    assert lined(m0) > 0.01 and lined(m1) == 0.0, (lined(m0), lined(m1))
    sx, sy, sc = P.spread_in_squares([10.0], [20.0], [4.0], 2.0, np.random.default_rng(0))
    assert len(sx) == 4 and np.all(np.abs(sx - 10) <= 1) and np.all(np.abs(sy - 20) <= 1) and sc.sum() == 4
    assert "bin_um" in raises(lambda: P.normalize_spec(dict(_raw_spec(), panels=[dict(_raw_spec()["panels"][0],
                                                                                    bin_um="two")])))
    assert P.normalize_spec(dict(_raw_spec(), panels=[dict(_raw_spec()["panels"][0], bin_um=2)]))["panels"][0][
        "bin_um"] == 2.0


def _raw_spec():
    from cartoagent_lite import miniyaml
    return miniyaml.load(SPEC)


def check_scalebar_box():
    """The scale bar and its label sit on a dark box, and a panel carries no expansion note."""
    from cartoagent_lite import maps as M
    png = os.path.join(TMP, "yellow.png")
    Image.new("RGB", (400, 300), (255, 255, 0)).save(png)
    assert M.add_scalebar(png, P._Scale(0.5), 50, box=True, expansion=3, expansion_label=False) == 300
    im = np.asarray(Image.open(png).convert("RGB"))
    ys, xs = np.nonzero(np.all(im == 0, axis=2))
    assert len(ys) > 3000 and xs.min() < 400 - 12 - 300 and ys.max() > 300 - 12, "a black box around the bar"
    box = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    assert not np.all(box == (255, 255, 0), axis=2).any(), "no yellow shows inside the box"
    assert np.all(box == 255, axis=2).sum() > 300 * 3, "the bar and the label are white on it"
    plain = os.path.join(TMP, "yellow2.png")
    Image.new("RGB", (400, 300), (255, 255, 0)).save(plain)
    M.add_scalebar(plain, P._Scale(0.5), 50)
    assert not np.all(np.asarray(Image.open(plain).convert("RGB")) == 0, axis=2).any(), "no box unless asked for"
    # with the note and without: the note is one more line of text above the length
    def white(expansion_label):
        f = os.path.join(TMP, "black.png")
        Image.new("RGB", (400, 300), "black").save(f)
        M.add_scalebar(f, P._Scale(0.5), 20, expansion=3, expansion_label=expansion_label)
        return int((np.asarray(Image.open(f).convert("RGB")).sum(axis=2) > 0).any(axis=1).sum())
    assert white(True) > white(False) + 5


def check_draw_rules():
    """draw on toy Datasets: not drawn without a shared gene, drawn when overruled with the caption saying so;
    zero molecules and missing counts; the notes of a panel; several specs; several Datasets on one overview."""
    cats = datasets()
    c_pts = [(60 + dx, 60 + dy, "Nphs2", 1) for dx in (-6, 0, 6) for dy in (-6, 0, 6)] + [(30, 90, "Umod", 1)]
    C = toy_dataset("toy-c", {"Nphs2": None, "Umod": 50, "Ptgds": 0}, c_pts)       # no count for Nphs2, zero Ptgds
    cats[C.address.address] = C
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    raw = _raw_spec()
    buf = io.StringIO()

    def write(folder, spec, name="panels.json"):
        os.makedirs(os.path.join(TMP, folder), exist_ok=True)
        path = os.path.join(TMP, folder, name)
        with open(path, "w") as fh:
            json.dump(spec, fh)
        return path

    # 1. Nphs2 (main) and Umod (context) only: B lacks Nphs2, so nothing is shared and B has one gene
    two = dict(raw, genes=[g for g in raw["genes"] if g["gene"] != "Ptgds"])
    spec = write("refused", two)
    msg = raises(lambda: P.run_draw(args(spec=spec), opener=opener, binary=False))
    assert msg.startswith("Not drawn. Nphs2 is not measured on 'Platform B, targeted' (not on the panel). "), msg
    assert "'Platform B, targeted' has only Umod of the 2 genes." in msg and "--draw-anyway" in msg, msg
    assert os.listdir(os.path.join(TMP, "refused")) == ["panels.json"], "a figure that is not drawn writes nothing"
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args(spec=spec, draw_anyway=True, no_field_picture=True), opener=opener, binary=False) == 0
    assert "warning: this figure is not a comparison of like with like. Nphs2 is not measured" in buf.getvalue()
    with open(os.path.join(TMP, "refused", "figure.caption.md")) as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    assert lines[0] == "# Caption" and lines[1].startswith("**Not a comparison of like with like.** Nphs2 is not "
                                                           "measured on 'Platform B, targeted'"), lines[1]
    assert "--draw-anyway" in lines[1] and lines[2].startswith("**a toy glomerulus")
    with open(os.path.join(TMP, "refused", "settings.json")) as fh:
        st = json.load(fh)
    assert st["draw_anyway"] is True and len(st["not_a_comparison"]) == 2
    assert not os.path.exists(os.path.join(TMP, "refused", "field_locations.png")), "left out when asked"

    # 2. zero molecules and no counts: C lists Ptgds with 0 and Nphs2 without a number
    three = dict(raw, panels=[raw["panels"][0], {"label": "Platform C", "dataset": C.address.address,
                                                 "center": [60, 70]}])
    spec = write("states", three)
    msg = raises(lambda: P.run_draw(args(spec=spec), opener=opener, binary=False))
    assert "Ptgds is not measured on 'Platform C' (listed, no molecules)." in msg and "Nphs2" not in msg, msg
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args(spec=spec, draw_anyway=True), opener=opener, binary=False) == 0
    said = buf.getvalue()
    assert "Ptgds listed, but no molecules in this Dataset" in said, said
    with open(os.path.join(TMP, "states", "coverage.tsv")) as fh:
        cov = {(r["panel"], r["gene"]): r for r in csv.DictReader(fh, delimiter="\t")}
    assert cov[("Platform C", "Ptgds")]["state"] == P.NO_MOLECULES and cov[("Platform C", "Ptgds")]["on_panel"] == "yes"
    assert cov[("Platform C", "Nphs2")]["state"] == P.MEASURED, "no count in the table, 9 molecules in the field"
    assert cov[("Platform C", "Nphs2")]["molecules_in_field"] == "9"
    with open(os.path.join(TMP, "states", "figure.caption.md")) as fh:
        cap = fh.read()
    assert "- **Platform C**: Ptgds listed, but no molecules in this Dataset" in cap, cap
    # the panel is nearly empty (10 small dots in 100 x 80 µm), and the note is printed, in the table and the caption
    assert "warning, panel platform_c: nearly empty" in said and "nearly empty (the dots of all genes cover" in cap
    assert cov[("Platform C", "Umod")]["panel_notes"] == "nearly empty"
    # a gene with zero molecules is not "on every panel" for the gene table either
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args(datasets=[list(cats)[0], C.address.address], genes="Nphs2,Ptgds,Umod", tissue="",
                         out_dir=os.path.join(TMP, "genes-c")), opener=opener)
    said = buf.getvalue()
    assert "on every panel: Umod\n" in said and "0 (listed)" in said and "no counts" in said, said
    assert "listed, but with no molecules (not measured there): Ptgds in toy-c" in said
    assert "the Dataset gives no counts (look at an overview): Nphs2 in toy-c" in said
    with open(os.path.join(TMP, "genes-c", "gene_table.tsv")) as fh:
        tab = {(r["dataset"], r["gene"]): r["state"] for r in csv.DictReader(fh, delimiter="\t")}
    assert tab[("toy-c", "Ptgds")] == P.NO_MOLECULES and tab[("toy-c", "Nphs2")] == P.NO_COUNTS
    assert P.TITLES["genes"] == "Candidate genes in 2 Datasets (Nphs2, Ptgds, Umod)"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args(datasets=list(cats)[:2], genes="Nphs2,Dcx", tissue="", out_dir=os.path.join(TMP, "genes-n")),
                    opener=opener)
    assert "on every panel: none of the genes asked (with these genes the Datasets cannot be compared" in buf.getvalue()

    # 3. a full panel: large dots of one gene; and an expansion assay says so in the caption, not in the picture
    big = dict(raw, genes=[dict(raw["genes"][0], radius_um=30), raw["genes"][1], raw["genes"][2]],
               panels=[dict(raw["panels"][0], expansion=1), dict(raw["panels"][1], expansion=1)])
    spec = write("full", big)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_draw(args(spec=spec, no_field_picture=True, draw_anyway=True), opener=opener, binary=False)
    assert "warning, panel platform_a_whole_transcriptome: full (Nphs2 covers" in buf.getvalue(), buf.getvalue()
    pa = np.asarray(Image.open(os.path.join(TMP, "full", "out", "platform_a_whole_transcriptome.png")).convert("RGB"))
    assert tuple(pa[140, 150]) == (0, 0, 0) and tuple(pa[100, 60]) == (255, 0, 255), "the bar's box is dark on magenta"
    exp = dict(raw, panels=[dict(raw["panels"][0], expansion=3, center=[180, 210]), raw["panels"][1]])
    spec = write("expansion", exp)
    with contextlib.redirect_stdout(io.StringIO()):
        P.run_draw(args(spec=spec, draw_anyway=True, no_field_picture=True), opener=opener, binary=False)
    with open(os.path.join(TMP, "expansion", "figure.caption.md")) as fh:
        cap = fh.read()
    assert "an expansion assay, drawn at the same tissue size (3x expansion corrected)" in cap.split("## Settings")[0]
    e_png = np.asarray(Image.open(os.path.join(TMP, "expansion", "out", "platform_a_whole_transcriptome.png")).convert("RGB"))
    b_png = np.asarray(Image.open(os.path.join(TMP, "expansion", "out", "platform_b_targeted.png")).convert("RGB"))
    assert np.array_equal(np.all(e_png[120:] == 255, axis=2), np.all(b_png[120:] == 255, axis=2)), \
        "the same bar and label on the expansion panel: no note is drawn"

    # 4. several specs in one call: one folder each, one refused, the others drawn, the Datasets and title kept
    good = dict(raw, genes=raw["genes"][1:])        # Ptgds and Umod: both Datasets measure both
    s1 = write(os.path.join("many", "glom"), good)
    s2 = write(os.path.join("many", "none"), two)
    s3 = write(os.path.join("many", "third"), dict(good, structure="another structure"))
    a = args(spec=[s1, s2, s3], out_dir=os.path.join(TMP, "many-out"), no_field_picture=True)
    err, buf = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        msg = raises(lambda: P.run_draw(a, opener=opener, binary=False))
    assert "1 of the 3 specs gave no figure" in msg and "Not drawn. Nphs2 is not measured" in err.getvalue()
    assert sorted(os.listdir(os.path.join(TMP, "many-out"))) == ["glom", "third"]
    assert os.path.isfile(os.path.join(TMP, "many-out", "third", "figure.png"))
    assert a.datasets == list(cats)[:2], a.datasets
    assert P.TITLES["draw"] == "2 figures: a toy glomerulus; another structure", P.TITLES["draw"]
    assert "one spec" in raises(lambda: P.run_draw(args(spec=[s1, s3], only=["x"]), opener=opener, binary=False))
    assert [str(p) for p in P._out_dirs([s1, s3], None)] == [os.path.realpath(os.path.dirname(s)) for s in (s1, s3)]
    # the session log is told the Datasets and the title where it has the two functions, and is not needed
    from cartoagent_lite import session_log
    told, had = [], {n: getattr(session_log, n, None) for n in ("add_datasets", "set_title")}
    session_log.add_datasets = lambda addresses: told.append(("datasets", addresses))
    session_log.set_title = lambda text: told.append(("title", text))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            P.run_draw(args(spec=s1, no_field_picture=True), opener=opener, binary=False)
        assert told == [("datasets", list(cats)[:2]), ("title", "a toy glomerulus on 2 technologies")], told
        del session_log.add_datasets, session_log.set_title
        with contextlib.redirect_stdout(io.StringIO()):
            assert P.run_draw(args(spec=s1, no_field_picture=True), opener=opener, binary=False) == 0
    finally:
        for n, fn in had.items():
            if fn is not None:
                setattr(session_log, n, fn)
    assert P.STEP_ROLES == {"draw": "result", "overview": "working", "genes": "working"}
    # with --step several specs become one command line each, so that each figure is a step of its own
    lines = P._one_step_per_spec(["draw", "--spec", s1, s3, "--out-dir", "results", "--step", "fig", "--draw-anyway",
                                  "--min-panels", "2", "--max-genes", "4"])
    assert [ln[:3] for ln in lines] == [["draw", "--spec", s1], ["draw", "--spec", s3]], lines
    assert lines[0][-2:] == ["--step", "fig-glom"] and lines[1][-2:] == ["--step", "fig-third"]
    assert "--draw-anyway" in lines[0] and lines[0][lines[0].index("--out-dir") + 1] == "results"
    for ln in lines:                                 # the numbers of the figure go to every spec's own run
        assert ln[ln.index("--min-panels") + 1] == "2" and ln[ln.index("--max-genes") + 1] == "4", ln
        assert "--min-regions" not in ln, "an option that was not given is not added"
    assert P._one_step_per_spec(["draw", "--spec", s1, "--step", "fig"]) is None
    assert P._one_step_per_spec(["draw", "--spec", s1, s3]) is None and P._one_step_per_spec(["genes"]) is None

    # 5. several Datasets on one overview sheet; with a spec its colours, labels and fields
    over = os.path.join(TMP, "sheet")
    a = args(dataset=list(cats)[:2], genes="Nphs2,Ptgds", box=None, zoom=None, dot=None, name=None, out_dir=over)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_overview(a, opener=opener, binary=False) == 0
    assert "2 Datasets on one sheet" in buf.getvalue(), buf.getvalue()
    assert os.path.isfile(os.path.join(over, "overview.png"))
    with open(os.path.join(over, "overview.md")) as fh:
        note = fh.read()
    assert "- toy-a: `s3://toy-bucket/data/toy-a/catalog.yaml`: Nphs2, Ptgds" in note
    assert "- toy-b: `s3://toy-bucket/data/toy-b/catalog.yaml`: Ptgds; not on the panel: Nphs2" in note
    assert P.TITLES["overview"] == "Overview: 2 Datasets (Nphs2, Ptgds)" and a.dataset == list(cats)[:2]
    sheet = np.asarray(Image.open(os.path.join(over, "overview.png")).convert("RGB"))
    assert not np.all(sheet == (0, 255, 0), axis=2).any(), "no field without a spec"
    a = args(dataset=None, genes=None, spec=write("sheet-spec", raw), box=None, zoom=None, dot=None,
             name="with-fields", out_dir=over)
    with contextlib.redirect_stdout(io.StringIO()):
        assert P.run_overview(a, opener=opener, binary=False) == 0
    sheet = np.asarray(Image.open(os.path.join(over, "with-fields.png")).convert("RGB"))
    assert np.all(sheet == (0, 255, 0), axis=2).sum() > 200, "the field of each panel is drawn as a box"
    assert np.all(sheet == (255, 255, 255), axis=2).any() and np.all(sheet == (255, 0, 255), axis=2).any(), \
        "Ptgds is white and Nphs2 magenta, as in the spec"
    with open(os.path.join(over, "with-fields.md")) as fh:
        note = fh.read()
    assert "- Platform B, targeted: `s3://toy-bucket/data/toy-b/catalog.yaml`" in note and "The box is the field" in note
    assert P.TITLES["overview"] == "Overview: toy kidney, 2 Datasets (Nphs2, Ptgds, Umod)", P.TITLES["overview"]
    assert "one Dataset" in raises(lambda: P.run_overview(
        args(dataset=list(cats)[:2], genes="Umod", box="0,0,9,9", zoom=None, dot=None, name=None, out_dir=over),
        opener=opener, binary=False))
    assert "--dataset ADDRESS" in raises(lambda: P.run_overview(
        args(dataset=None, genes="Umod", box=None, zoom=None, dot=None, name=None, out_dir=over), opener=opener,
        binary=False))
    assert P.field_corners((100, 50), (40, 20)) == [(80, 40), (120, 40), (120, 60), (80, 60)]
    assert np.allclose(P.field_corners((0, 0), (40, 20), expansion=3, rotate=90), [(30, -60), (30, 60), (-30, 60),
                                                                                  (-30, -60)])


def check_old_panel_files():
    """A panel file written before the states existed still gives a caption and a table."""
    spec = P.normalize_spec(_raw_spec())
    old = {"label": "Old", "dataset": "d", "address": "s3://b/d/catalog.yaml", "center": [1, 2], "rotate": 0,
           "flip": False, "expansion": 3.0, "names": {"Nphs2": "Nphs2", "Ptgds": None, "Umod": "Umod"},
           "missing": ["Ptgds"], "drawn": {"Nphs2": 4, "Umod": 2}, "relies_on": ""}
    assert P._states_of(old) == {"Nphs2": P.MEASURED, "Ptgds": P.NOT_LISTED, "Umod": P.MEASURED}
    cap = P.caption_text(spec, [old])
    assert "- **Old**: no Ptgds on this panel; an expansion assay" in cap and "molecules in the field: Nphs2 4" in cap


def check_what_the_check_found():
    """The second review: a figure drawn all the same is working material with a title that says so; several
    specs with --step name the spec that gave no figure; two Datasets of one platform get labels of their own; a
    refusal writes nothing and takes away the figure an earlier run left; draw --help and a wrong command line are
    told once; a spec of one panel is not drawn; the spec is kept beside a figure drawn into another folder."""
    import subprocess
    from cartoagent_lite import session_log
    cats = datasets()
    C = toy_dataset("toy-d", {"Nphs2": None, "Umod": 50}, [(30, 90, "Umod", 1), (35, 90, "Umod", 1)])
    cats[C.address.address] = C
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    raw = _raw_spec()
    two = dict(raw, genes=[g for g in raw["genes"] if g["gene"] != "Ptgds"])     # refused: B lacks Nphs2

    def write(folder, spec, name="panels.json"):
        os.makedirs(os.path.join(TMP, "found", folder), exist_ok=True)
        path = os.path.join(TMP, "found", folder, name)
        with open(path, "w") as fh:
            json.dump(spec, fh)
        return path

    # 1. drawn with --draw-anyway: the step is working material, and its title says it is not a comparison
    told, had = [], getattr(session_log, "set_role", None)
    session_log.set_role = lambda role: told.append(role)
    try:
        sp = write("anyway", two)
        with contextlib.redirect_stdout(io.StringIO()):
            P.run_draw(args(spec=sp, draw_anyway=True, no_field_picture=True), opener=opener, binary=False)
        assert P.STEP_ROLES["draw"] == "working" and told == ["working"], (P.STEP_ROLES, told)
        assert P.TITLES["draw"] == "a toy glomerulus: 2 panels, not a comparison (drawn anyway)", P.TITLES["draw"]
        ok = write("comparison", dict(raw, genes=raw["genes"][1:]))
        with contextlib.redirect_stdout(io.StringIO()):
            P.run_draw(args(spec=ok, no_field_picture=True), opener=opener, binary=False)
        assert P.STEP_ROLES["draw"] == "result" and told[-1] == "result" and \
            P.TITLES["draw"] == "a toy glomerulus on 2 technologies"
        with contextlib.redirect_stdout(io.StringIO()):
            P.run_draw(args(spec=[ok, sp], draw_anyway=True, no_field_picture=True,
                            out_dir=os.path.join(TMP, "found", "both")), opener=opener, binary=False)
    finally:
        if had is None:
            del session_log.set_role
        else:
            session_log.set_role = had
    assert P.TITLES["draw"] == "2 figures: a toy glomerulus; a toy glomerulus (not a comparison)", P.TITLES["draw"]
    assert P.STEP_ROLES["draw"] == "result", "one real comparison among them: the step is a result"
    # ... and in the log itself, through session_log.run: role working, the title that says so
    root = os.path.join(TMP, "found", "logged")
    old_argv = sys.argv[:]
    sys.argv = ["platform_panels.py", "draw", "--spec", sp, "--out-dir", root, "--work", os.path.join(TMP, "work"),
                "--draw-anyway", "--no-field-picture", "--step", "fig"]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            session_log.run(lambda: P.run_draw(P._parser().parse_args(sys.argv[1:]), opener=opener, binary=False),
                            P.TITLES, role=P.STEP_ROLES)
    finally:
        sys.argv = old_argv
    line = session_log.read_log(root)[-1]
    assert line["role"] == "working" and "not a comparison" in line["title"], line

    # 2. several specs as one step each: the spec that gives no figure is named, and a last line names them all
    def run_one(line):
        a = P._parser().parse_args(line[:-2])            # the step's name is for the session log
        try:
            P.run_draw(a, opener=opener, binary=False)
        except P.PanelsError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return 0
    lines = P._one_step_per_spec(["draw", "--spec", ok, sp, "--out-dir", os.path.join(TMP, "found", "steps"),
                                  "--work", os.path.join(TMP, "work"), "--no-field-picture", "--min-panels", "2",
                                  "--step", "fig"])
    err = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
        assert P.draw_as_steps(lines, run_one) == 2
    said = err.getvalue().splitlines()
    assert said[0].startswith(f"error: {sp}: Not drawn. "), said
    assert said[-1].startswith(f"error: 1 of the 2 specs gave no figure ({sp})"), said
    assert not P.SPEC_IN_ERRORS and P.STEP_ROLES["draw"] == "result"

    # 3. a new spec: two Datasets of one platform get labels of their own, and the spec is read
    from types import SimpleNamespace as NS

    def ds(name):
        return NS(address=NS(catalog_id=name, address=f"s3://b/{name}/catalog.yaml"))
    rows = [(ds("vhd-a"), {"platform": "VisiumHD", "disease": "normal"}, 1),
            (ds("vhd-b"), {"platform": "VisiumHD", "disease": "normal"}, 1),
            (ds("xen"), {"platform": "Xenium-V1", "disease": "normal"}, 1)]
    labels = P.panel_labels(rows)
    assert len({P.safe_name(t) for t in labels}) == 3 and labels[0].endswith("vhd-a") and \
        labels[1].endswith("vhd-b") and not labels[2].endswith("xen"), labels
    from cartoagent_lite import miniyaml
    made = P.normalize_spec(miniyaml.load(P.spec_text("lymph node", rows, ["Cd3d"]).replace("TODO", "x")
                                          .replace("[0, 0]", "[1, 2]")))
    assert [p["label"] for p in made["panels"]] == labels

    # 4. a refusal writes nothing: refused only after the fields were read (D lists Nphs2 without counts and has
    # none in its field), so no panel picture; and the figure of an earlier run of the folder is taken away
    late = dict(raw, genes=[g for g in raw["genes"] if g["gene"] in ("Nphs2", "Umod")],
                panels=[raw["panels"][0], {"label": "Platform D", "dataset": C.address.address, "center": [60, 70]}])
    lp = write("late", late)
    with contextlib.redirect_stdout(io.StringIO()):
        msg = raises(lambda: P.run_draw(args(spec=lp, no_field_picture=True), opener=opener, binary=False))
    assert "Nphs2 is not measured on 'Platform D' (counts not available)." in msg, msg
    assert "'Platform D' has only Umod of the 2 genes." in msg, msg
    assert sorted(os.listdir(os.path.dirname(lp))) == ["panels.json"], os.listdir(os.path.dirname(lp))
    st = write("stale", dict(raw, genes=raw["genes"][1:]))
    with contextlib.redirect_stdout(io.StringIO()):
        P.run_draw(args(spec=st, no_field_picture=True), opener=opener, binary=False)
    assert os.path.isfile(os.path.join(TMP, "found", "stale", "figure.png"))
    st = write("stale", two)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        raises(lambda: P.run_draw(args(spec=st, no_field_picture=True), opener=opener, binary=False))
    left = sorted(os.listdir(os.path.join(TMP, "found", "stale")))
    assert left == ["out", "panels.json"] and os.listdir(os.path.join(TMP, "found", "stale", "out")) == [], left
    assert "the figure an earlier run drew" in buf.getvalue() and "figure.png" in buf.getvalue()
    mine = os.path.join(TMP, "found", "own")
    os.makedirs(mine)
    with open(os.path.join(mine, "figure.png"), "w") as fh:
        fh.write("a file of the user's own")
    assert P.remove_old_figure(mine) == [] and os.path.isfile(os.path.join(mine, "figure.png")), \
        "only a folder that draw wrote (its settings.json says so) loses its figure"

    # 5. draw --help is printed once, and so is the error of a wrong command line
    script = os.path.join(REPO_ROOT, "cartoagent_lite", "platform_panels.py")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg")
    r = subprocess.run([sys.executable, script, "draw", "--help"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and r.stdout.count("usage:") == 1, r.stdout
    r = subprocess.run([sys.executable, script, "draw", "--only", "x"], capture_output=True, text=True, env=env)
    assert r.returncode == 2 and r.stderr.count("error: the following") == 1, r.stderr
    assert P._one_step_per_spec(["draw", "--spec", ok, sp, "--step", "fig", "--help"]) is None

    # 6. one panel is not a comparison; drawn all the same, the caption says 1 Dataset; with no gene to show
    # anywhere, the picture of where the fields lie is not drawn and one line says so
    one = write("one", dict(raw, panels=raw["panels"][:1]))
    msg = raises(lambda: P.run_draw(args(spec=one, no_field_picture=True), opener=opener, binary=False))
    assert msg.startswith("Not drawn. The spec has one panel, and a comparison of technologies needs at least 2 "
                          "(option --min-panels).") and "--draw-anyway" in msg, msg
    with contextlib.redirect_stdout(io.StringIO()):
        P.run_draw(args(spec=one, draw_anyway=True, no_field_picture=True), opener=opener, binary=False)
    with open(os.path.join(TMP, "found", "one", "figure.caption.md")) as fh:
        cap = fh.read()
    assert "in 1 Dataset." in cap and "1 Datasets" not in cap, cap
    nothing = write("nothing", dict(raw, genes=[{"gene": "Nowhere1", "color": "#00ffff"},
                                                {"gene": "Nowhere2", "color": "#ff00ff"}]))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_draw(args(spec=nothing, draw_anyway=True), opener=opener, binary=False)
    # an overview leaves out a gene listed without molecules, and says so beside the picture
    zero = toy_dataset("toy-z", {"Nphs2": 0, "Umod": 50}, [(30, 90, "Umod", 1), (35, 90, "Umod", 1)])
    cats[zero.address.address] = zero
    with contextlib.redirect_stdout(io.StringIO()):
        P.run_overview(args(dataset=[zero.address.address, list(cats)[0]], genes="Nphs2,Umod", box=None, zoom=None,
                            dot=None, name="zero", out_dir=os.path.join(TMP, "found", "ov")), opener=opener,
                       binary=False)
    with open(os.path.join(TMP, "found", "ov", "zero.md")) as fh:
        assert "`s3://toy-bucket/data/toy-z/catalog.yaml`: Umod; listed, but no molecules in this Dataset: Nphs2" \
            in fh.read()
    assert "listed without any" in raises(lambda: P.run_overview(
        args(dataset=zero.address.address, genes="Nphs2", box=None, zoom=None, dot=None, name=None,
             out_dir=os.path.join(TMP, "found", "ov")), opener=opener, binary=False))
    assert "field_locations.png was not drawn" in buf.getvalue() and \
        "where the field lies is not shown for Platform A" in buf.getvalue(), buf.getvalue()

    # 7. a spec outside the figure's folder is kept beside the figure, so that the results folder holds it
    out = os.path.join(TMP, "found", "elsewhere")
    with contextlib.redirect_stdout(io.StringIO()):
        P.run_draw(args(spec=ok, out_dir=out, no_field_picture=True), opener=opener, binary=False)
    with open(os.path.join(out, "figure.spec.json")) as fh, open(ok) as gh:
        assert fh.read() == gh.read()
    assert not os.path.exists(os.path.join(TMP, "found", "comparison", "figure.spec.json")), \
        "a spec in the figure's own folder is not copied"
    # ... and a spec in the folder of the gene table's step, drawn with no --out-dir and no --step, stops
    root = os.path.join(TMP, "found", "results")
    os.makedirs(os.path.join(root, "01-genes"))
    session_log.append(root, {"step": 1, "time": "2026-12-03T10:00:00", "script": "platform_panels.py",
                              "command": "genes", "command_line": "", "title": "Candidate genes", "folder": "01-genes",
                              "numbered": True, "files": [], "datasets": []})
    inside = os.path.join(root, "01-genes", "panels.json")
    shutil.copyfile(ok, inside)
    msg = raises(lambda: P.run_draw(args(spec=inside, no_field_picture=True), opener=opener, binary=False))
    assert "lies in the folder of step 1 (Candidate genes)" in msg and "--step" in msg, msg
    assert sorted(os.listdir(os.path.join(root, "01-genes"))) == ["panels.json"]


def check_combined_figure():
    """One figure per set that combines regions: the region of a gene in the spec, the legend, the table, the
    title and the caption; and the rules draw checks by default, each with its option."""
    from cartoagent_lite import miniyaml
    cats = three_datasets()
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    raw = miniyaml.load(REGION_SPEC)
    base = os.path.join(TMP, "combined")

    def write(folder, spec):
        os.makedirs(os.path.join(base, folder), exist_ok=True)
        path = os.path.join(base, folder, "panels.json")
        with open(path, "w") as fh:
            json.dump(spec, fh)
        return path

    # 1. the spec: a short region per gene, beside the longer "marks"; a spec without regions is read as before
    S = P.normalize_spec(raw)
    assert [(g["gene"], g["region"], g["role"]) for g in S["genes"]] == \
        [("Ptgds", "glomerulus", "main"), ("Umod", "thick ascending limb", "main")]
    assert S["genes"][0]["marks"] == "the glomerular tuft" and S["structure"] == ""
    assert P.regions_of(S) == ["glomerulus", "thick ascending limb"]
    assert P.legend_entries(S) == [("glomerulus: Ptgds", "#ff00ff"), ("thick ascending limb: Umod", "#ffff00")]
    old = P.normalize_spec(_raw_spec())
    assert P.regions_of(old) == [] and [t for t, _ in P.legend_entries(old)] == ["Nphs2", "Ptgds", "Umod"]
    assert all(g["region"] == "" for g in old["genes"])
    long_region = dict(raw, genes=[dict(raw["genes"][0], region="x" * (P.REGION_MAX_CHARS + 1)), raw["genes"][1]])
    assert "short name of at most 40" in raises(lambda: P.normalize_spec(long_region))
    # at most five genes is a default: another number can be stated, and a sixth gene then needs its colour
    six = dict(raw, genes=["A", "B", "C", "D", "E", "F"])
    assert "give it a colour" in raises(lambda: P.normalize_spec(six, max_genes=6))
    six["genes"][5] = {"gene": "F", "color": "#00ff00"}
    assert len(P.normalize_spec(six, max_genes=6)["genes"]) == 6
    assert "at most 1 (option --max-genes)" in raises(lambda: P.normalize_spec(raw, max_genes=1))
    assert (P.MAX_GENES, P.MIN_PANELS, P.MIN_REGIONS) == (5, 3, 2), "the three defaults"

    # 2. the rules, one sentence each
    yes, no = P.MEASURED, P.NOT_LISTED
    full = {"Ptgds": yes, "Umod": yes}
    three = [("a", full), ("b", full), ("c", full)]
    assert P.figure_problems(S, three) == []
    assert P.figure_problems(S, three[:2]) == ["The spec has 2 panels, and a comparison of technologies needs at "
                                               "least 3 (option --min-panels)."]
    assert P.figure_problems(S, three[:2], min_panels=2) == [] and len(P.figure_problems(S, three, min_panels=4)) == 1
    lacking = three[:2] + [("c", {"Ptgds": yes, "Umod": no})]
    assert P.figure_problems(S, lacking) == ["Umod (thick ascending limb) is not measured on 'c' (not on the panel).",
                                             "'c' has only Ptgds of the 2 genes."]
    one_region = dict(S, genes=[S["genes"][0], dict(S["genes"][1], region="")])     # Umod outlines, no region
    assert P.figure_problems(one_region, three) == ["The genes name one region (glomerulus), and a figure that "
                                                    "combines regions needs at least 2 (option --min-regions)."]
    assert P.figure_problems(one_region, three, min_regions=1) == []
    assert len(P.figure_problems(S, three, min_regions=3)) == 1
    no_regions = dict(S, genes=[dict(g, region="") for g in S["genes"]])
    assert P.figure_problems(no_regions, three) == [], "a spec without regions is not asked for two regions"
    every = P.figure_problems(one_region, lacking[1:])
    assert len(every) == 4 and all(t.endswith(".") for t in every) and all(t[0].isupper() for t in every[:3]), every
    msg = P.refusal(every)
    assert msg.count("option --min-panels") == 1 and msg.count("option --min-regions") == 1 and \
        msg.count("is not measured on") == 1 and "\n" not in msg, msg

    # 3. drawn with every default: three panels, two regions, every gene on every panel
    sp = write("fig", raw)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args3(spec=sp, no_field_picture=True), opener=opener, binary=False) == 0
    out = os.path.dirname(sp)
    assert P.TITLES["draw"] == "toy kidney: glomerulus, thick ascending limb on 3 technologies", P.TITLES["draw"]
    assert P.STEP_ROLES["draw"] == "result"
    with open(os.path.join(out, "coverage.tsv")) as fh:
        cov = list(csv.DictReader(fh, delimiter="\t"))
    assert list(cov[0]) == list(P.COVERAGE) and P.COVERAGE[-1] == "region" and len(cov) == 6
    assert {(r["gene"], r["region"]) for r in cov} == {("Ptgds", "glomerulus"), ("Umod", "thick ascending limb")}
    assert all(r["state"] == P.MEASURED for r in cov), "the same genes on every panel"
    with open(os.path.join(out, "figure.caption.md")) as fh:
        cap = fh.read()
    assert "**toy kidney: glomerulus, thick ascending limb in 3 Datasets, one per technology.**" in cap, cap[:300]
    assert "- **glomerulus: Ptgds** (magenta): the glomerular tuft" in cap and \
        "- **thick ascending limb: Umod** (yellow)" in cap and "Not a comparison" not in cap
    assert "hold the same regions" in cap and "- Ptgds: #ff00ff, radius 2 µm, opacity 1; main; region: glomerulus " \
        "[a textbook]" in cap, cap
    with open(os.path.join(out, "settings.json")) as fh:
        st = json.load(fh)
    assert (st["min_panels"], st["min_regions"], st["max_genes"]) == (3, 2, 5) and st["not_a_comparison"] == []
    assert st["regions"] == ["glomerulus", "thick ascending limb"]
    fig = Image.open(os.path.join(out, "figure.png"))
    assert fig.size[0] == 3 * 200 + 2 * 6, fig.size

    # 4. the stops of draw, and the option that states another number
    two_panels = write("two-panels", dict(raw, panels=raw["panels"][:2]))
    msg = raises(lambda: P.run_draw(args3(spec=two_panels, no_field_picture=True), opener=opener, binary=False))
    assert msg.startswith("Not drawn. The spec has 2 panels, and a comparison of technologies needs at least 3 "
                          "(option --min-panels). Mend the spec"), msg
    assert os.listdir(os.path.dirname(two_panels)) == ["panels.json"], "nothing is written"
    with contextlib.redirect_stdout(io.StringIO()):
        assert P.run_draw(args3(spec=two_panels, no_field_picture=True, min_panels=2), opener=opener,
                          binary=False) == 0
    assert P.STEP_ROLES["draw"] == "result" and P.TITLES["draw"].endswith("on 2 technologies")
    one = write("one-region", dict(raw, genes=[raw["genes"][0], dict(raw["genes"][1], region="")]))
    msg = raises(lambda: P.run_draw(args3(spec=one, no_field_picture=True), opener=opener, binary=False))
    assert msg.startswith("Not drawn. The genes name one region (glomerulus)") and "--min-regions" in msg, msg
    with contextlib.redirect_stdout(io.StringIO()):
        assert P.run_draw(args3(spec=one, no_field_picture=True, min_regions=1), opener=opener, binary=False) == 0
    # a gene one panel lacks: never drawn by default, and never swapped for another gene on that panel
    swap = write("lacking", dict(raw, genes=[dict(raw["genes"][0], gene="Nphs2"), raw["genes"][1],
                                             {"gene": "Ptgds", "role": "added"}]))
    msg = raises(lambda: P.run_draw(args3(spec=swap, no_field_picture=True), opener=opener, binary=False))
    assert msg.startswith("Not drawn. Nphs2 (glomerulus) is not measured on 'Platform B, targeted' (not on the "
                          "panel). Mend the spec"), msg
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_draw(args3(spec=swap, no_field_picture=True, draw_anyway=True), opener=opener, binary=False) == 0
    assert P.STEP_ROLES["draw"] == "working", "drawn all the same: working material"
    assert P.TITLES["draw"] == "toy kidney: glomerulus, thick ascending limb: 3 panels, not a comparison (drawn " \
        "anyway)", P.TITLES["draw"]
    with open(os.path.join(os.path.dirname(swap), "figure.caption.md")) as fh:
        assert fh.read().splitlines()[2].startswith("**Not a comparison of like with like.** Nphs2 (glomerulus) is")
    assert "must be 1 or more" in raises(lambda: P.run_draw(args3(spec=sp, min_panels=0), opener=opener, binary=False))
    # the command line takes the three numbers
    ns = P._parser().parse_args(["draw", "--spec", sp, "--min-panels", "4", "--min-regions", "3", "--max-genes", "2"])
    assert P.figure_limits(ns) == {"min_panels": 4, "min_regions": 3, "max_genes": 2}
    assert P.figure_limits(P._parser().parse_args(["draw", "--spec", sp])) == \
        {"min_panels": 3, "min_regions": 2, "max_genes": 5}
    assert "at most 1" in raises(lambda: P.run_draw(args3(spec=sp, max_genes=1), opener=opener, binary=False))

    # 5. the legend wraps: with long regions on a narrow figure it takes more rows, and every swatch is drawn
    tile = os.path.join(base, "tile.png")
    Image.new("RGB", (240, 120), "black").save(tile)
    panels = [{"png": tile, "label": "one", "note": ""}, {"png": tile, "label": "two", "note": ""}]
    short = dict(S, columns=2, genes=[dict(g, region="") for g in S["genes"]])
    wide = dict(S, columns=2, genes=[dict(S["genes"][0], region=f"a rather long name of region number {i}", gene=n, color=c)
                                     for i, (n, c) in enumerate(zip("ABCDE", P.COLOURS))])
    f1, _ = P.assemble(short, panels, os.path.join(base, "legend-short", "figure.png"))
    f2, _ = P.assemble(wide, panels, os.path.join(base, "legend-wide", "figure.png"))
    im1, im2 = Image.open(f1), Image.open(f2)
    assert im1.size[0] == im2.size[0] and im2.size[1] > im1.size[1] + 30, (im1.size, im2.size)
    px = np.asarray(im2.convert("RGB"))[120 + 20:]                 # below the panels
    rows = set()
    for colour in ((255, 0, 255), (255, 255, 0), (0, 255, 255), (255, 140, 0)):
        ys, xs = np.nonzero(np.all(px == colour, axis=2))
        assert len(ys), f"no legend swatch in {colour}"
        assert xs.min() < 20, "every row of a legend of long entries starts at the left"
        rows.add(int(ys.min()))
    assert len(rows) == 4, "one row per entry when two do not fit side by side"


def check_genes_by_region():
    """The gene table by region: what is measured where, the advice by the stated rule, and the started spec."""
    assert P.parse_regions("dentate gyrus=Prox1,Calb1;  CA1 = Wfs1 , Fibcd1; ") == \
        {"dentate gyrus": ["Prox1", "Calb1"], "CA1": ["Wfs1", "Fibcd1"]}
    assert P.parse_regions(None) == {} and P.parse_regions("") == {}
    assert "is not read: 'CA1'" in raises(lambda: P.parse_regions("DG=Prox1; CA1"))
    assert "for two regions ('DG' and 'CA1')" in raises(lambda: P.parse_regions("DG=Prox1; CA1=prox1"))
    assert "twice" in raises(lambda: P.parse_regions("DG=Prox1; DG=Calb1"))
    assert "short name" in raises(lambda: P.parse_regions("x" * 41 + "=Prox1"))

    # the rule, case by case. has: {gene: the Datasets that measure it}
    def choose(regions, has, n=4, **kw):
        ids = [f"d{i}" for i in range(1, n + 1)]
        return P.choose_by_region(regions, ids, lambda d, g: d in has.get(g, ids), **kw)
    two = {"R1": ["G1", "G1b"], "R2": ["G2"]}
    c = choose(two, {})
    assert c["figure"] and c["chosen"] == [("R1", "G1"), ("R2", "G2")] and not c["left_out"] and not c["dropped"]
    assert c["advice"] == "one figure on 4 technologies with R1: G1; R2: G2", c["advice"]
    # prefer a gene measured on every Dataset over the first listed
    c = choose(two, {"G1": ["d1", "d2"]})
    assert c["chosen"][0] == ("R1", "G1b") and c["datasets"] == ["d1", "d2", "d3", "d4"]
    # R2 has no gene on every Dataset and the figure would have one region: the Dataset that lacks its gene is
    # left out, by name, as three stay
    c = choose(two, {"G2": ["d1", "d2", "d4"]})
    assert c["figure"] and c["left_out"] == [("d3", "lacks G2, the gene of R2")] and c["datasets"] == ["d1", "d2", "d4"]
    assert c["advice"] == "one figure on 3 technologies with R1: G1; R2: G2; leave out d3 (lacks G2, the gene of R2)"
    # of two candidates the one that costs fewer Datasets
    c = choose({"R1": ["G1"], "R2": ["G2", "G2b"]}, {"G2": ["d1", "d2"], "G2b": ["d1", "d2", "d3"]})
    assert c["chosen"][1] == ("R2", "G2b") and [d for d, _ in c["left_out"]] == ["d4"]
    # a region whose gene comes onto every Dataset once another Dataset was left out is kept too
    c = choose({"R1": ["G1"], "R2": ["G2"], "R3": ["G3"]}, {"G2": ["d1", "d2", "d4"], "G3": ["d1", "d2", "d4"]})
    assert [r for r, _ in c["chosen"]] == ["R1", "R2", "R3"] and [d for d, _ in c["left_out"]] == ["d3"]
    # fewer than three would stay: the region is dropped, and with one region left there is no figure
    c = choose(two, {"G2": ["d1", "d2"]})
    assert not c["figure"] and c["chosen"] == [("R1", "G1")] and c["dropped"][0][0] == "R2" and not c["left_out"]
    assert c["advice"] == ("no figure: 1 of the 2 regions has a gene measured on at least 3 technologies (R1: G1), and "
                           "a figure needs at least 2 regions (--min-regions)"), c["advice"]
    # ... but a third region keeps the figure, and the dropped region is named
    c = choose(dict(two, R3=["G3"]), {"G2": ["d1", "d2"]})
    assert c["figure"] and c["chosen"] == [("R1", "G1"), ("R3", "G3")] and "region dropped: R2 (" in c["advice"]
    # two regions are on every Dataset: no Dataset is left out for a third region; the line says how to keep it
    c = choose(dict(two, R3=["G3"]), {"G3": ["d1", "d2", "d4"]})
    assert c["chosen"] == [("R1", "G1"), ("R2", "G2")] and not c["left_out"] and len(c["datasets"]) == 4
    assert c["advice"] == ("one figure on 4 technologies with R1: G1; R2: G2; region dropped: R3 (it can be kept with "
                           "G3 by leaving out d3)"), c["advice"]
    # ... unless the prompt states three regions
    c = choose(dict(two, R3=["G3"]), {"G3": ["d1", "d2", "d4"]}, min_regions=3)
    assert c["figure"] and len(c["chosen"]) == 3 and [d for d, _ in c["left_out"]] == ["d3"]
    # the numbers are options
    assert choose(two, {"G2": ["d1", "d2"]}, min_panels=2)["figure"]
    assert choose(two, {"G2": ["d1", "d2"]}, min_regions=1)["figure"]
    c = choose(two, {}, n=2)
    assert not c["figure"] and c["advice"] == "no figure: 2 technologies, and a comparison needs at least 3 (--min-panels)"
    c = choose({f"R{i}": [f"G{i}"] for i in range(1, 5)}, {}, max_genes=3)
    assert [r for r, _ in c["chosen"]] == ["R1", "R2", "R3"] and c["dropped"] == [("R4", "a figure shows at most 3 genes (--max-genes)")]

    # the command: A has every gene, B lacks Nphs2, E has every gene, F lacks Umod
    cats = three_datasets()
    F = toy_dataset("toy-f", {"Ptgds": 10, "Nphs2": 3}, [(60, 60, "Ptgds", 1)])
    cats[F.address.address] = F
    opener = cats.__getitem__
    out = os.path.join(TMP, "by-region")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert P.run_genes(args3(datasets=list(cats), genes="Actb", tissue="toy kidney", out_dir=out,
                                 regions="glomerulus=Nphs2,Ptgds; thick ascending limb=Umod"), opener=opener) == 0
    said = buf.getvalue()
    for words in ("by region:\n  glomerulus: measured on every Dataset: Ptgds\n",
                  "    Nphs2: not measured on toy-b (not on the panel)\n",
                  "  thick ascending limb: measured on every Dataset: none of its genes\n",
                  "    Umod: not measured on toy-f (not on the panel)\n",
                  "advice: one figure on 3 technologies with glomerulus: Ptgds; thick ascending limb: Umod; leave out "
                  "toy-f (lacks Umod, the gene of thick ascending limb)\n"):
        assert words in said, (words, said)
    assert P.TITLES["genes"] == "Candidate genes in 4 Datasets (glomerulus, thick ascending limb)"
    with open(os.path.join(out, "gene_table.tsv")) as fh:
        tab = list(csv.DictReader(fh, delimiter="\t"))
    assert list(tab[0]) == list(P.GENE_TABLE) and P.GENE_TABLE[-1] == "region" and len(tab) == 16
    assert {(r["gene"], r["region"]) for r in tab} == {("Nphs2", "glomerulus"), ("Ptgds", "glomerulus"),
                                                       ("Umod", "thick ascending limb"), ("Actb", "")}
    with open(os.path.join(out, "panels.yaml")) as fh:
        text = fh.read()
    assert "# no panel: s3://toy-bucket/data/toy-f/catalog.yaml (lacks Umod, the gene of thick ascending limb)" in text
    assert "structure:" not in text and "    region: glomerulus\n" in text
    started = P.load_spec(os.path.join(out, "panels.yaml"), draft=True)    # as overview reads it
    assert [(g["gene"], g["region"]) for g in started["genes"]] == [("Ptgds", "glomerulus"),
                                                                     ("Umod", "thick ascending limb")]
    assert [p["dataset"] for p in started["panels"]] == list(cats)[:3], "the Dataset left out has no panel"
    with open(os.path.join(out, "SELECTION.md")) as fh:
        sel = fh.read()
    assert "| Ptgds | glomerulus |" in sel and "| Umod | thick ascending limb |" in sel and "| Nphs2 |" not in sel
    # a set that gives no figure: the advice says so, and no spec is started
    none = os.path.join(TMP, "by-region-none")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args3(datasets=list(cats)[:2], genes=None, tissue="", out_dir=none,
                          regions="glomerulus=Ptgds; thick ascending limb=Umod"), opener=opener)
    assert "advice: no figure: 2 technologies, and a comparison needs at least 3 (--min-panels)" in buf.getvalue()
    assert "panels.yaml was not started" in buf.getvalue() and not os.path.exists(os.path.join(none, "panels.yaml"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):                               # ... unless the prompt states two
        P.run_genes(args3(datasets=list(cats)[:2], genes=None, tissue="", out_dir=none, min_panels=2,
                          regions="glomerulus=Ptgds; thick ascending limb=Umod"), opener=opener)
    assert "advice: one figure on 2 technologies" in buf.getvalue() and os.path.isfile(os.path.join(none, "panels.yaml"))
    assert "--regions" in raises(lambda: P.run_genes(args3(datasets=list(cats), genes=None, regions=None, tissue="",
                                                           out_dir=none), opener=opener))
    # without --regions the command is what it was: the table, the line of shared genes, a spec of all genes
    plain = os.path.join(TMP, "by-region-plain")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args3(datasets=list(cats)[:2], genes="Ptgds,Umod", tissue="", out_dir=plain), opener=opener)
    assert "by region" not in buf.getvalue() and "advice" not in buf.getvalue()
    with open(os.path.join(plain, "panels.yaml")) as fh:
        assert "structure: TODO" in fh.read()


def check_what_the_combined_check_found():
    """The check of the combined figure: a region's gene kept as context is held to the rule; panels are one per
    Dataset and per technology, and the minimum counts technologies; the started spec (centres of [0, 0], TODO)
    is never drawn, and a field without molecules of the genes stops; a gene listed without counts is not taken
    for a gene the Dataset lacks; one gene per region, regions told apart without regard to capitals; more genes
    than colours through genes, overview and draw; a legend entry wider than the figure is wrapped."""
    from cartoagent_lite import miniyaml
    cats = three_datasets()
    NC = toy_dataset("toy-nc", {"Ptgds": None, "Umod": None, "Nphs2": 4},
                     [(60, 60, "Ptgds", 1), (60, 62, "Ptgds", 1), (30, 100, "Umod", 1)])
    cats[NC.address.address] = NC
    P.tile_source = lambda catalog, file: catalog.local
    opener = cats.__getitem__
    A, B, E = list(cats)[:3]
    raw = miniyaml.load(REGION_SPEC)
    base = os.path.join(TMP, "combined-check")

    def write(folder, spec):
        os.makedirs(os.path.join(base, folder), exist_ok=True)
        path = os.path.join(base, folder, "panels.json")
        with open(path, "w") as fh:
            json.dump(spec, fh)
        return path

    def draw(spec, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return P.run_draw(args3(spec=spec, no_field_picture=True, **kw), opener=opener, binary=False)

    # 1. a gene that names a region is a gene of the figure whatever its role: B lacks Nphs2, so no figure
    ctx = write("context-region", dict(raw, genes=raw["genes"] + [{"gene": "Nphs2", "region": "podocytes",
                                                                    "role": "context"}]))
    msg = raises(lambda: draw(ctx))
    assert "Nphs2 (podocytes) is not measured on 'Platform B, targeted' (not on the panel)." in msg, msg
    assert os.listdir(os.path.dirname(ctx)) == ["panels.json"]
    # ... and so is a context gene without a region (it would differ from one panel to the next)
    ctx2 = write("context-plain", dict(raw, genes=raw["genes"] + [{"gene": "Nphs2", "role": "context"}]))
    assert "Nphs2 is not measured on 'Platform B, targeted'" in raises(lambda: draw(ctx2))

    # 2. one panel per Dataset and per technology; the minimum counts technologies
    one = write("one-dataset", dict(raw, panels=[dict(raw["panels"][0], label=f"A {i}") for i in range(3)]))
    msg = raises(lambda: draw(one))
    assert "The spec has 3 panels of one technology, and a comparison of technologies needs at least 3 (option " \
        "--min-panels)." in msg and "'A 0' and 'A 1' and 'A 2' show one Dataset (toy-a)" in msg, msg
    assert "show one Dataset (toy-a)" in raises(lambda: draw(one, min_panels=1)), \
        "a Dataset twice is never a comparison, whatever the minimum"
    same = write("one-technology", dict(raw, panels=[dict(p, technology="Platform X" if i < 2 else "Platform Y")
                                                     for i, p in enumerate(raw["panels"])]))
    msg = raises(lambda: draw(same))
    assert "The spec has 3 panels of 2 technologies" in msg and "'Platform A (whole transcriptome)' and " \
        "'Platform B, targeted' are of one technology (Platform X)" in msg and "technology: <name>" in msg, msg
    # the technology comes from the CartoStore index (as the survey names it); a panel's technology: overrules it
    real = P.technology_name
    P.technology_name = lambda cat, row: {"toy-a": "Tech 1", "toy-b": "Tech 1"}.get(cat.address.catalog_id,
                                                                                    cat.address.catalog_id)
    try:
        assert "are of one technology (Tech 1)" in raises(lambda: draw(write("by-index", raw)))
        fixed = write("by-index-fixed", dict(raw, panels=[dict(raw["panels"][0], technology="Tech 2")]
                                         + raw["panels"][1:]))
        with contextlib.redirect_stdout(io.StringIO()):
            assert draw(fixed) == 0
        with open(os.path.join(base, "by-index-fixed", "settings.json")) as fh:
            assert [p["technology"] for p in json.load(fh)["panels"]] == ["Tech 2", "Tech 1", "toy-e"]
        # genes: a Dataset given twice counts once; of two Datasets of one technology the first given is used,
        # the other named and given no panel
        out = os.path.join(base, "genes-twins")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            P.run_genes(args3(datasets=[A, A, B, E], genes=None, tissue="toy kidney", out_dir=out,
                              regions="glomerulus=Ptgds; thick ascending limb=Umod"), opener=opener)
        said = buf.getvalue()
        assert f"note: {A} is given twice; it is counted once" in said and "Candidate genes in 3 Datasets" in \
            P.TITLES["genes"], said
        assert "note: toy-b is of the same technology as toy-a (Tech 1)" in said, said
        assert "advice: no figure: 2 technologies, and a comparison needs at least 3 (--min-panels)" in said, said
        with contextlib.redirect_stdout(io.StringIO()):
            P.run_genes(args3(datasets=[A, B, E], genes=None, tissue="toy kidney", out_dir=out, min_panels=2,
                              regions="glomerulus=Ptgds; thick ascending limb=Umod"), opener=opener)
        with open(os.path.join(out, "panels.yaml")) as fh:
            text = fh.read()
        assert f"# no panel: {B} (another Dataset of Tech 1, as toy-a; a figure has one panel per technology)" in text
        assert [p["dataset"] for p in P.load_spec(os.path.join(out, "panels.yaml"), draft=True)["panels"]] == [A, E]
    finally:
        P.technology_name = real

    # 3. the started spec is never drawn as it is, not even with --draw-anyway; a field without molecules stops
    started = write("started", dict(raw, panels=[dict(p, center=[0, 0]) for p in raw["panels"]]))
    msg = raises(lambda: draw(started, draw_anyway=True))
    assert msg == ("The centre of 'Platform A (whole transcriptome)', 'Platform B, targeted', 'Platform E' is still "
                   "[0, 0], the value the gene table leaves to be filled in: give each field's centre in its "
                   "Dataset's µm, read off the overview."), msg
    todo = write("todo", dict(raw, genes=[dict(raw["genes"][0], marks="TODO"), raw["genes"][1]]))
    assert "TODO for marks of Ptgds" in raises(lambda: draw(todo, draw_anyway=True))
    away = write("away", dict(raw, panels=raw["panels"][:2] + [dict(raw["panels"][2], center=[5000, 5000])]))
    msg = raises(lambda: draw(away))
    assert "The field of 'Platform E' holds no molecule of the genes" in msg, msg
    assert os.listdir(os.path.dirname(away)) == ["panels.json"], "a field read and refused writes nothing"
    # a gene that has molecules in the fields of fewer panels than the minimum cannot show its region
    small = write("small", dict(raw, field_um=[20, 20], panels=[dict(p, center=[60, 60]) for p in raw["panels"]]))
    msg = raises(lambda: draw(small))
    assert "Umod (thick ascending limb) has no molecule in the field of 'Platform A (whole transcriptome)' and " \
        "'Platform B, targeted' and 'Platform E', so it can be seen on 0 panels" in msg, msg
    # ... with one field without it and enough others, it is drawn, and the panel says so
    words = P.panel_words(P.normalize_spec(raw), {"states": {"Ptgds": P.MEASURED, "Umod": P.MEASURED},
                                                  "drawn": {"Ptgds": 9, "Umod": 0}})
    assert words == ["no molecule of Umod in the field"], words
    assert P.field_problems(P.normalize_spec(raw), [{"label": "a", "drawn": {"Ptgds": 9, "Umod": 0}},
                                                     {"label": "b", "drawn": {"Ptgds": 9, "Umod": 3}},
                                                     {"label": "c", "drawn": {"Ptgds": 9, "Umod": 3}},
                                                     {"label": "d", "drawn": {"Ptgds": 9, "Umod": 3}}]) == []

    # 4. a gene listed without counts is not a gene the Dataset lacks: it passes, is named, and keeps its panel
    out = os.path.join(base, "genes-nocounts")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args3(datasets=[A, E, NC.address.address], genes=None, tissue="toy kidney", out_dir=out,
                          regions="glomerulus=Ptgds; thick ascending limb=Umod"), opener=opener)
    said = buf.getvalue()
    assert "    Ptgds: listed, counts not available on toy-nc (look at the overview)\n" in said, said
    assert "lacks" not in said and "advice: one figure on 3 technologies with glomerulus: Ptgds; thick ascending " \
        "limb: Umod; no counts for Ptgds on toy-nc, for Umod on toy-nc: look at the overview before relying on " \
        "it\n" in said, said
    assert [p["dataset"] for p in P.load_spec(os.path.join(out, "panels.yaml"), draft=True)["panels"]] == [A, E, NC.address.address]
    # of two genes of a region, the one with counts on every Dataset comes first
    ids = ["d1", "d2", "d3"]
    c = P.choose_by_region({"R1": ["G1", "G1b"], "R2": ["G2"]}, ids, lambda d, g: True,
                           unsure=lambda d, g: g == "G1" and d == "d3")
    assert c["chosen"] == [("R1", "G1b"), ("R2", "G2")] and c["unsure"] == [], c

    # 5. one gene and one colour per region; two names that differ only in capitals are one region
    two = write("two-genes", dict(raw, genes=raw["genes"] + [{"gene": "Nphs2", "region": "Glomerulus"}],
                                  panels=[raw["panels"][0], raw["panels"][2], dict(raw["panels"][0], label="x")]))
    msg = raises(lambda: draw(two, draw_anyway=False))
    assert "The region glomerulus is named by 2 genes (Ptgds, Nphs2), written 'Glomerulus' and 'glomerulus'; a " \
        "figure has one gene and one colour per region" in msg, msg
    S = P.normalize_spec(dict(raw, genes=[dict(raw["genes"][0], region="CA1"), dict(raw["genes"][1], region="ca1")]))
    assert P.regions_of(S) == ["CA1"] and len(P.figure_problems(S, [(x, {"Ptgds": P.MEASURED, "Umod": P.MEASURED})
                                                                     for x in "abc"])) == 2
    assert "'CA1' and 'ca1' differ only in capitals" in raises(lambda: P.parse_regions("CA1=Wfs1; ca1=Fibcd1"))

    # 6. more genes than the script has colours: genes writes every one, the sixth with color TODO; overview
    # shows a spec of six genes; draw asks for the colour
    six = "r1=Ptgds; r2=Umod; r3=Nphs2; r4=Actb; r5=G5; r6=G6"
    out = os.path.join(base, "genes-six")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        P.run_genes(args3(datasets=[A, E, NC.address.address], genes=None, tissue="", out_dir=out, regions=six, max_genes=6,
                          min_regions=1, min_panels=1), opener=opener)
    with open(os.path.join(out, "panels.yaml")) as fh:
        text = fh.read()
    chosen = [g for _, g in P.choose_by_region(P.parse_regions(six), ["a"], lambda d, g: True, 1, 1, 6)["chosen"]]
    assert len(chosen) == 6
    spec = P.spec_text("x", [], chosen, {g: f"r{i}" for i, g in enumerate(chosen)}, max_genes=6)
    assert spec.count("  - gene: ") == 6 and spec.count("color: TODO") == 1, spec
    assert "a colour of its own" in spec.split("color: TODO")[1].splitlines()[0]
    six_spec = dict(raw, genes=[{"gene": g, "region": f"r{i}"} for i, g in enumerate(["Ptgds", "Umod", "Nphs2",
                                                                                      "Actb", "G5", "G6"])])
    six_spec["genes"][5]["color"] = "TODO"
    p6 = write("six", six_spec)
    assert "TODO for color of G6" in raises(lambda: draw(p6, max_genes=6))
    over = os.path.join(base, "six-overview")
    with contextlib.redirect_stdout(io.StringIO()):
        assert P.run_overview(args3(dataset=None, genes=None, spec=p6, box=None, zoom=None, dot=None, name=None,
                                    out_dir=over), opener=opener, binary=False) == 0
    assert os.path.isfile(os.path.join(over, "overview.png"))

    # 7. a legend entry wider than the figure is wrapped between words, so the gene name is never cut off
    width = len
    lines = P.wrap_text("dentate gyrus granule cell layer of hipp: Prox1", 20, width)
    assert all(len(ln) <= 20 for ln in lines) and " ".join(lines) == "dentate gyrus granule cell layer of hipp: Prox1"
    assert P.wrap_text("a" * 50, 20, width) == ["a" * 20, "a" * 20, "a" * 10], "a word wider than the room is cut"
    tile = os.path.join(base, "narrow.png")
    Image.new("RGB", (240, 160), "black").save(tile)
    S = P.normalize_spec(dict(raw, columns=1))
    names = ["dentate gyrus granule cell layer of hipp", "cortex layer 5 and 6 excitatory neurons"]
    narrow = dict(S, genes=[dict(g, region=n) for g, n in zip(S["genes"], names)])
    f, _ = P.assemble(narrow, [{"png": tile, "label": "one", "note": ""}], os.path.join(base, "narrow", "figure.png"))
    im = np.asarray(Image.open(f).convert("RGB"))
    below = int(np.nonzero(np.all(im == 0, axis=2).mean(axis=1) > 0.5)[0].max()) + 1     # under the panel
    assert im.shape[1] == 240 and np.all(im[below:, -2:] == 255), "nothing of the legend reaches the right edge"
    plain = dict(S, genes=[dict(g, region="") for g in S["genes"]])
    f2, _ = P.assemble(plain, [{"png": tile, "label": "one", "note": ""}], os.path.join(base, "plain", "figure.png"))
    assert im.shape[0] > Image.open(f2).size[1] + 40, "the long entries take more lines"


CHECKS = [check_names_and_expansion, check_spec, check_geometry, check_render, check_commands, check_script_stops,
          check_states_and_rules, check_shares_and_squares, check_scalebar_box, check_draw_rules,
          check_old_panel_files, check_what_the_check_found, check_combined_figure, check_genes_by_region,
          check_what_the_combined_check_found]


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
