#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-11-30 (dataset search), after cartoagent's tests/test_cartostore.py
#   and tests/test_dataset_links.py. Transform: author. Standard library only; offline (a made-up index).
"""The CartoStore index in lite: search filters, lookup, Catalog addresses, Collection names (exact, a '(v0)'
near-duplicate, two rows with one name), CartoScope links, every branch of resolve_dataset, and the one sentence
when the index cannot be read. Then the datasets script, which the find-datasets skill runs: `search`,
`collections` and `show` through main(), the table of model families, and one sentence for every stop.

Run: python3 tests/test_cartostore.py
"""

import contextlib
import io
import json
import os
import subprocess
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)

from cartoagent_lite import bookmark_file as bf  # noqa: E402
from cartoagent_lite import cartostore as cs  # noqa: E402
from cartoagent_lite import datasets as D  # noqa: E402

INDEX = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")
SINGLE = "s3://toy-bucket/data/toy-single/catalog.yaml"


def raises(fn, kind=cs.StoreError):
    try:
        fn()
    except kind as e:
        assert "\n" not in str(e), str(e)
        return e
    raise AssertionError(f"no {kind.__name__}")


def ids(rows):
    return [r["id"] for r in rows]


def index(notes=None):
    return cs.load_index(INDEX, note=None if notes is None else notes.append)


def check_source():
    old = os.environ.pop(cs.INDEX_ENV, None)
    try:
        assert cs.index_source() == cs.INDEX_URL == "https://cartostore.s3.amazonaws.com/metadb/"
        os.environ[cs.INDEX_ENV] = "/somewhere"
        assert cs.index_source() == "/somewhere" and cs.index_source("/given") == "/given"
    finally:
        os.environ.pop(cs.INDEX_ENV, None)
        if old is not None:
            os.environ[cs.INDEX_ENV] = old
    assert cs.load_index(INDEX) is cs.load_index(INDEX), "one read per process"


def check_search():
    ix = index()
    assert ids(ix.search()) == ["toy-single", "toy-multi-a", "toy-multi-b", "toy-old", "toy-dotplot", "toy-regions",
                                "toy-bookmark"]
    assert ids(ix.search("kidney")) == ["toy-single", "toy-old", "toy-bookmark"]
    assert ids(ix.search("toy BRAIN")) == ["toy-multi-a", "toy-multi-b"]          # every word, any case
    assert ids(ix.search("an OLDER copy")) == ["toy-old"]                         # the description counts
    assert ids(ix.search(disease="igan")) == ["toy-single", "toy-bookmark"]
    assert ids(ix.search(tissue="brain", organism="mouse", platform="seq")) == ["toy-multi-a", "toy-multi-b"]
    assert ids(ix.search(multisample=True)) == ["toy-multi-a", "toy-multi-b"]
    assert "toy-multi-a" not in ids(ix.search(multisample=False)) and len(ix.search(multisample=False)) == 5
    assert ids(ix.search(collection="toy-multi")) == ["toy-multi-a", "toy-multi-b"]
    assert ids(ix.search(collection="twin-1")) == ["toy-old"]                     # listed in `collections` only
    assert ids(ix.search(collection="toy kidney collection")) == ["toy-single", "toy-dotplot", "toy-regions",
                                                                  "toy-bookmark"]
    assert ids(ix.search("kidney", limit=1)) == ["toy-single"]
    assert ix.search("nothing-like-this") == []
    rows = ix.search("toy-multi-a")
    assert rows[0]["parent"] == "toy-multi" and ix.search("toy-single")[0]["parent"] == ""
    assert ix.dataset_columns[-1] == "parent" and ix.collection_columns[-1] == "id"
    rows[0]["parent"] = "changed"                                                 # rows are copies
    assert ix.search("toy-multi-a")[0]["parent"] == "toy-multi"


def check_lookup():
    ix = index()
    kind, row = ix.lookup("toy-multi")
    assert kind == "multisample" and row["datasets"] == ["toy-multi-a", "toy-multi-b"]
    assert ix.lookup("toy-coll")[0] == "collection" and ix.lookup("toy-coll")[1]["multisample"] == ""
    assert ix.lookup(" toy-single ")[0] == "dataset" and ix.lookup("nope") is None
    assert ix.catalog_url("toy-single") == SINGLE
    assert ix.catalog_url("toy-multi") == "s3://toy-bucket/data/toy-multi/multi-catalog.yaml"
    assert ix.catalog_url("toy-coll") is None and ix.catalog_url("nope") is None
    assert ids(ix.multisample_datasets()) == ["toy-multi"]
    assert ix.parent_multisample(ix.lookup("toy-multi-b")[1]) == {
        "id": "toy-multi", "multi_catalog": "s3://toy-bucket/data/toy-multi/multi-catalog.yaml", "sample": "b"}
    assert ix.parent_multisample(ix.lookup("toy-single")[1]) is None
    assert ix.close_matches("toy-mult")[:2] == ["toy-multi-a", "toy-multi-b"]
    assert ix.close_matches("zzzz") == []
    assert ix.lookup_uri("https://toy-bucket.s3.amazonaws.com/data/toy-single/catalog.yaml")[1]["id"] == "toy-single"
    assert ix.lookup_uri("s3://toy-bucket/data/toy-multi/") == ("multisample", ix.lookup("toy-multi")[1])
    assert ix.lookup_uri("s3://toy-bucket/data/nowhere") is None
    assert ix.collection_members(ix.lookup("toy-coll")[1]) == ["toy-single", "toy-dotplot", "toy-regions",
                                                              "toy-bookmark"]
    assert ix.collection_members(ix.lookup("toy-coll")[1], "xenium") == ["toy-single", "toy-bookmark"]


def check_collection_names():
    notes = []
    ix = index(notes)
    assert ix.find_collection("toy+kidney+COLLECTION")["id"] == "toy-coll"        # exact; the (v0) twin is noted
    assert notes == ["Collection 'toy+kidney+COLLECTION': exact match toy-coll; near-duplicates not used: "
                     "toy-coll-v0 (Toy Kidney Collection (v0))"], notes
    assert ix.find_collection("Toy Kidney Collection (v0)")["id"] == "toy-coll-v0"
    assert ix.collection_id("toy-coll-v0") == "toy-coll-v0" and ix.collection_id("toy brain samples") == "toy-multi"
    e = raises(lambda: ix.find_collection("twin name"), cs.AmbiguousName)          # two rows, one name
    assert e.choices == ["twin-1", "twin-2"] and "matches 2 rows" in str(e)
    e = raises(lambda: ix.find_collection("Toy Kidney"), cs.AmbiguousName)         # only part of a name
    assert e.choices == ["toy-coll-v0", "toy-coll"] and "no Collection is named exactly 'Toy Kidney'" in str(e)
    e = raises(lambda: ix.find_collection("toy brain sample"), cs.AmbiguousName)   # one close name still asks
    assert e.choices == ["toy-multi"]
    e = raises(lambda: ix.find_collection("nothing like this at all"))
    assert str(e) == ("no Collection named 'nothing like this at all' in the CartoStore index. List them with the "
                      "`collections` command of datasets.py")
    assert str(raises(lambda: ix.find_collection("  "))) == "empty Collection name"
    cs.load_index(INDEX)   # takes the note function off the shared index again


def check_links():
    assert cs.parse_link("toy-single") is None and cs.parse_link("s3://b/k") is None
    assert cs.parse_link("https://example.org/page") is None
    link = cs.parse_link("https://main.cartoscope.app/dataset?uri=s3%2Ftoy-bucket%2Fdata%2Ftoy-single")
    assert link["kind"] == "uri" and link["address"] == "s3://toy-bucket/data/toy-single"
    link = cs.parse_link("https://x.example.org/dataset?uri=https://toy-bucket.s3.us-east-2.amazonaws.com/data/a+b/")
    assert link["address"] == "s3://toy-bucket/data/a+b"                           # a '+' in a key stays a '+'
    link = cs.parse_link("https://main.cartoscope.app/datasets?collections=toy+kidney+collection&platform=Xenium-V1")
    assert (link["kind"], link["collection"], link["platform"]) == ("gallery", "toy kidney collection", "Xenium-V1")
    assert cs.parse_link("https://main.cartoscope.app/?bookmark=abc")["kind"] == "bookmark"
    assert cs.parse_link("https://main.cartoscope.app/about")["kind"] == "other"
    assert "is neither" in str(raises(lambda: cs.parse_link("https://main.cartoscope.app/dataset?uri=gs/x/y")))
    assert cs.to_s3("https://b.s3.amazonaws.com/k/x") == "s3://b/k/x" and cs.to_https("s3://b/k") == \
        "https://b.s3.amazonaws.com/k"


def check_resolve():
    ix = index()

    class NoIndex:
        def __getattr__(self, name):
            raise AssertionError("the index was asked although the Dataset was given by its address")

    # 1. an address: as it is, the index is not read
    for a in (SINGLE, "s3://toy-bucket/data/toy-single", "https://toy-bucket.s3.amazonaws.com/data/toy-single/"):
        assert cs.resolve_dataset(f" {a} ", index=NoIndex()) == cs.Resolved(a, None, "address")
    # 2. a CartoScope dataset link
    r = cs.resolve_dataset("https://main.cartoscope.app/dataset?uri=s3%2Ftoy-bucket%2Fdata%2Ftoy-single",
                           index=NoIndex())
    assert r == cs.Resolved("s3://toy-bucket/data/toy-single", None, "link")
    # 3. a name of the catalogs file
    reg = {"mine": {"catalog_id": "my-dataset", "s3_base": "s3://my-bucket/a/my-dataset/"},
           "web": {"catalog_id": "w", "http_base": "https://my-bucket.s3.amazonaws.com/a/w"}}
    assert cs.resolve_dataset("mine", index=NoIndex(), registry=reg) == \
        cs.Resolved("s3://my-bucket/a/my-dataset/catalog.yaml", "my-dataset", "registry")
    assert cs.resolve_dataset("web", index=NoIndex(), registry=reg).address == "s3://my-bucket/a/w/catalog.yaml"
    default = cs.resolve_dataset("t18", index=NoIndex())                           # data/catalogs.json
    assert default.how == "registry" and default.address.startswith("s3://") and default.address.endswith(
        "/catalog.yaml")
    # 4. a Dataset id
    assert cs.resolve_dataset("toy-single", index=ix, registry={}) == cs.Resolved(SINGLE, "toy-single", "id")
    assert cs.resolve_dataset("toy-multi-a", index=ix, registry={}).address == \
        "s3://toy-bucket/data/toy-multi/toy-multi-a/catalog.yaml"
    # 5. a Multi-sample dataset id
    assert str(raises(lambda: cs.resolve_dataset("toy-multi", index=ix, registry={}))) == \
        "toy-multi holds the Samples a, b: give one of the ids toy-multi-a, toy-multi-b."
    assert cs.resolve_dataset("toy-multi", index=ix, registry={}, multisample=True) == \
        cs.Resolved("s3://toy-bucket/data/toy-multi/multi-catalog.yaml", "toy-multi", "multisample")
    # 6. a Collection id
    assert str(raises(lambda: cs.resolve_dataset("toy-coll", index=ix, registry={}))) == \
        ("toy-coll is a Collection of 4 separate Datasets: give one of the ids toy-single, toy-dotplot, "
         "toy-regions, toy-bookmark.")
    # 7. anything else
    assert str(raises(lambda: cs.resolve_dataset("toy-singel", index=ix, registry={}))) == \
        "'toy-singel' is not a Catalog address, a name in data/catalogs.json or a CartoStore id (close: toy-single)."
    assert str(raises(lambda: cs.resolve_dataset("qqqq", index=ix, registry={}))) == \
        "'qqqq' is not a Catalog address, a name in data/catalogs.json or a CartoStore id."
    assert "gallery link" in str(raises(lambda: cs.resolve_dataset(
        "https://main.cartoscope.app/datasets?platform=Xenium-V1", index=NoIndex())))
    assert "Bookmark link" in str(raises(lambda: cs.resolve_dataset("https://main.cartoscope.app/?bookmark=abc",
                                                                    index=NoIndex())))
    assert "is not an s3:// address" in str(raises(lambda: cs.resolve_dataset("https://example.org/x/catalog.yaml",
                                                                             index=NoIndex())))
    assert "Give a Dataset" in str(raises(lambda: cs.resolve_dataset("  ", index=NoIndex())))


def check_for_script():
    old = os.environ.get(cs.INDEX_ENV)
    os.environ[cs.INDEX_ENV] = INDEX
    try:
        out = io.StringIO()
        assert cs.resolve_for_script("toy-single", out=out) == SINGLE
        assert out.getvalue() == f"dataset toy-single = {SINGLE}\n"
        out = io.StringIO()
        assert cs.resolve_for_script(SINGLE, out=out) == SINGLE and out.getvalue() == ""
    finally:
        os.environ.pop(cs.INDEX_ENV, None)
        if old is not None:
            os.environ[cs.INDEX_ENV] = old


def check_unreadable():
    def refused(url, start=None, length=None):
        raise bf.FetchError(f"{url} could not be read (Tunnel connection failed: 403 Forbidden).", url=url)

    def missing(url, start=None, length=None):
        raise bf.FetchError(f"{url} could not be read (HTTP 404).", url=url, status=404)

    ix = cs.load_index(fetcher=refused)
    assert str(raises(lambda: ix.search("kidney"))) == (
        "The CartoStore index (https://cartostore.s3.amazonaws.com/metadb/datasets.parquet) could not be read "
        "(Tunnel connection failed: 403 Forbidden): allow the host cartostore.s3.amazonaws.com, or give the "
        "Dataset's s3:// address.")
    ix = cs.load_index("s3://other-bucket/metadb", fetcher=missing)
    assert str(raises(lambda: ix.collections())) == (
        "The CartoStore index (https://other-bucket.s3.amazonaws.com/metadb/collections.parquet) could not be read "
        "(HTTP 404): allow the host other-bucket.s3.amazonaws.com, or give the Dataset's s3:// address.")
    assert ix.close_matches("anything") == []                                      # never an error of its own
    # an address is resolved although the index cannot be read
    assert cs.resolve_dataset(SINGLE, index=ix).address == SINGLE
    assert "could not be read" in str(raises(lambda: cs.resolve_dataset("toy-single", index=ix, registry={})))
    # a folder without the files, a file that is no Parquet file, a form the reader does not know
    e = raises(lambda: cs.load_index(os.path.join(INDEX, "nowhere")).datasets())
    assert "was not found: give --index the folder that holds datasets.parquet and collections.parquet." in str(e)
    served = {"datasets.parquet": b"<html>sign in</html>"}
    ix = cs.load_index(fetcher=lambda url, start=None, length=None: served[url.rsplit("/", 1)[1]])
    assert str(raises(lambda: ix.datasets())) == ("The CartoStore index file datasets.parquet is not a Parquet file "
                                                  "(it does not start with PAR1).")
    with open(os.path.join(INDEX, "..", "other", "zstd.parquet"), "rb") as f:
        served["datasets.parquet"] = f.read()
    had = {k: sys.modules.get(k) for k in ("pyarrow", "pyarrow.parquet")}
    sys.modules["pyarrow"] = sys.modules["pyarrow.parquet"] = None   # as on a machine with no pyarrow
    try:
        ix = cs.load_index(fetcher=lambda url, start=None, length=None: served[url.rsplit("/", 1)[1]])
        said = str(raises(lambda: ix.datasets()))
    finally:
        for k, v in had.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    assert said == ("The CartoStore index file datasets.parquet uses ZSTD compression, which this reader does not "
                    "know: install pyarrow (pip install pyarrow) to read it."), said


# ---------------------------------------------------------------- the datasets script
# `search`, `collections` and `show` through main(), with --index and --catalog-dir; the table of model families; and
# one sentence, no traceback, for every stop. Offline: made-up Dataset folders, tests/fixtures/cartostore/.
# (Until 2026-12-16 in tests/test_datasets.py.)
FIX = os.path.join(TESTS_DIR, "fixtures", "cartostore")
DATA = os.path.join(FIX, "toy-bucket", "data")
SINGLE_DIR = os.path.join(DATA, "toy-single")
MULTI_DIR = os.path.join(DATA, "toy-multi")
SCRIPT = os.path.join(REPO_ROOT, "cartoagent_lite", "datasets.py")


def run(argv):
    """(exit code, stdout, stderr) of main(argv), with the made-up index."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = D.main(list(argv) + ["--index", INDEX])
    return code, out.getvalue(), err.getvalue()


def ok(argv):
    code, out, err = run(argv)
    assert code == 0, (argv, code, err)
    return out, err


def stops(argv, sentence):
    code, out, err = run(argv)
    assert code == 2 and err == f"error: {sentence}\n", (argv, code, err)
    assert "Traceback" not in err


def check_script_families():
    for mid, entry, want in (
            ("t12-f48", None, "lda"), ("t12_f48", {}, "lda"), ("t18-f192-pixel", None, "lda"),
            ("scres10", None, "external"), ("anything", {"kind": "external"}, "external"),
            ("seg", {"cells_id": "seg"}, "cell"), ("seg", {"kind": "cell"}, "cell"), ("seg-cell", None, "cell"),
            ("sq016", {"square_id": "sq016"}, "square"), ("sq", {"kind": "square", "cells_id": "x"}, "square"),
            ("t12-f48", {"cells_id": "x"}, "cell"), (None, None, "external"), ("t12-f48-p12-a6", None, "external")):
        assert D.model_family(mid, entry) == want, (mid, entry, D.model_family(mid, entry))
    assert D.model_family("t12-f48", is_cell=True) == "cell"
    assert D.canonical_model_id("t12_f48_pixel") == "t12-f48" and D.canonical_model_id(None) is None
    assert D.k_from_id("t12-f48") == 48 and D.k_from_id("t18-f192-p18-a6") == 192 and D.k_from_id("seg") is None


def check_script_search():
    out, _ = ok(["search", "kidney"])
    assert out.splitlines() == [
        "id            platform   tissue  disease  organism              parent",
        "toy-single    Xenium-V1  kidney  IgAN     Human (Homo sapiens)  -",
        "toy-old       Xenium-V1  kidney  normal   Human (Homo sapiens)  -",
        "toy-bookmark  Xenium-V1  kidney  IgAN     Human (Homo sapiens)  -",
        "3 Dataset(s)"], out
    out, _ = ok(["search", "--tissue", "brain", "--multisample"])
    assert "toy-multi-a  Seq-Scope  brain   normal   Mouse (Mus musculus)  toy-multi" in out and \
        out.endswith("2 Dataset(s)\n"), out
    out, _ = ok(["search", "--limit", "2"])
    assert out.endswith("7 Dataset(s); showing 2 (--limit 0 for all)\n") and len(out.splitlines()) == 4, out
    assert len(ok(["search", "--limit", "0"])[0].splitlines()) == 9
    out, err = ok(["search", "--collection", "Toy Kidney Collection", "--platform", "xenium"])
    assert out.endswith("2 Dataset(s) in toy-coll on platform 'xenium'\n"), out
    assert err == ("note: Collection 'Toy Kidney Collection': exact match toy-coll; near-duplicates not used: "
                   "toy-coll-v0 (Toy Kidney Collection (v0))\n"), err
    out, _ = ok(["search", "https://main.cartoscope.app/datasets?collections=toy+brain+samples&platform=Seq-Scope"])
    assert out.endswith("2 Dataset(s) in toy-multi on platform 'Seq-Scope'\n"), out
    assert ok(["search", "nothing-like-this"])[0] == "0 Dataset(s)\n"
    res = json.loads(ok(["search", "igan", "--no-multisample", "--json"])[0])
    assert res["n_matches"] == 2 and [r["id"] for r in res["rows"]] == ["toy-single", "toy-bookmark"]
    assert res["rows"][0]["N"] == {"n_count": 123456.0, "n_genes": 6} and res["rows"][0]["description"] is None
    assert res["rows"][0]["collections"] == ["toy-coll"] and res["collection"] is None
    stops(["search", "--collection", "twin name"],
          "Collection name 'twin name' matches 2 rows of the CartoStore index: twin-1 (Twin Name); twin-2 (Twin  "
          "name). Pick one by id")
    stops(["search", "--collection", "no such thing"],
          "no Collection named 'no such thing' in the CartoStore index. List them with the `collections` command "
          "of datasets.py")
    stops(["search", "--limit", "-1"], "--limit is 0 (all) or a positive number.")
    stops(["search", "https://main.cartoscope.app/dataset?uri=s3%2Fb%2Fk"],
          "https://main.cartoscope.app/dataset?uri=s3%2Fb%2Fk is not a CartoScope gallery link "
          "(.../datasets?collections=NAME or ?platform=P); open a dataset link with the show command.")


def check_script_collections():
    out, _ = ok(["collections"])
    lines = out.splitlines()
    assert lines[0].split() == ["id", "kind", "N_datasets", "platform", "tissue", "name"]
    assert lines[-1] == "4 Collection(s), 1 Multi-sample dataset(s)" and len(lines) == 7, out
    assert "toy-multi    multisample  2           Seq-Scope  brain   Toy Brain Samples" in out
    assert ok(["collections", "--multisample"])[0].endswith("0 Collection(s), 1 Multi-sample dataset(s)\n")
    assert ok(["collections", "--no-multisample"])[0].endswith("4 Collection(s), 0 Multi-sample dataset(s)\n")
    res = json.loads(ok(["collections", "--json"])[0])
    assert [r["id"] for r in res["rows"]] == ["toy-coll-v0", "toy-coll", "toy-multi", "twin-1", "twin-2"]
    assert res["rows"][2]["kind"] == "multisample" and res["rows"][1]["description"] is None


def check_script_show_single():
    out, _ = ok(["show", "toy-single", "--catalog-dir", SINGLE_DIR])
    assert out.splitlines() == [
        "Dataset  toy-single",
        "name      Toy kidney section with IgA nephropathy – µm scale",
        "platform  Xenium-V1   tissue kidney   disease IgAN   organism Human (Homo sapiens)",
        "size      6 genes, 123,456 molecules",
        f"catalog   {SINGLE}",
        "",
        "model    family    K  layers         hexagons",
        "t12-f3   lda       3  t12-f3         -",     # K from the id
        "refmap   external  4  refmap         -",     # K from the rows of its colour table
        "seg      cell      5  seg, seg-cell  -",     # K from the Catalog; decoded per pixel and by cell: two layers
        "sq016    square    ?  sq016-cell     -",     # square bins: by position only
        "plat     cell      ?  plat-cell      -",     # not decoded per pixel; its colour table cannot be read
        "nocells  cell      ?  -              -",     # nothing to read it from
    ], out
    # an address needs no index row; a Sample of a Multi-sample dataset says so
    out, _ = ok(["show", SINGLE, "--catalog-dir", SINGLE_DIR])
    assert out.startswith(f"catalog   {SINGLE}\n\nmodel ") and "Dataset " not in out, out
    out, _ = ok(["show", "toy-multi-b", "--catalog-dir", os.path.join(MULTI_DIR, "toy-multi-b")])
    assert "sample    'b' of Multi-sample dataset toy-multi" in out and "size      ? genes, 2,000 molecules" in out
    assert "about     Made up: Sample b of two." in out
    link = "https://main.cartoscope.app/dataset?uri=s3%2Ftoy-bucket%2Fdata%2Ftoy-single"
    assert ok(["show", link, "--catalog-dir", SINGLE_DIR])[0].startswith("Dataset  toy-single\n")
    res = json.loads(ok(["show", "toy-single", "--catalog-dir", SINGLE_DIR, "--json", "--genes", "UMOD"])[0])
    assert res["kind"] == "dataset" and res["catalog"] == SINGLE and res["parent"] is None
    assert res["models"][1] == {"id": "refmap", "family": "external", "K": 4, "k_from": "colour table",
                                "layers": ["refmap"], "hexagons": None, "hexagons_not_used": None}
    assert [m["k_from"] for m in res["models"]] == ["id", "colour table", "catalog", None, None, None]
    assert res["genes"] == [{"gene": "UMOD", "on_panel": True, "count": 900, "close": []}]


HEXAGONS = "s3://toy-bucket/data/toy-hexagons"
HEXAGONS_DIR = os.path.join(DATA, "toy-hexagons")


def check_script_hexagon_rule():
    """The hexagon file of a model: 'hex' when the Catalog lists it, else 'hex_coarse'; never 'hex_fine'. One model of
    the toy-hexagons Catalog for each way of listing it (cartoagent's tests read the same table)."""
    from cartoagent_lite import miniyaml
    with open(os.path.join(HEXAGONS_DIR, "catalog.yaml"), encoding="utf-8") as fh:
        entries = {e["id"]: e for e in D._factor_entries(miniyaml.load(fh.read()))}
    assert {m: D.hexagon_file(e) for m, e in entries.items()} == {
        "t12-f4": ("hex", "t12-f4.pmtiles"),             # hex only
        "t18-f5": ("hex_coarse", "t18-f5.pmtiles"),      # hex_coarse + hex_fine
        "t18-f6": ("hex", "t18-f6.pmtiles"),             # all three, hex listed last
        "t18-f7": (None, None),                          # hex_fine only
        "t18-f8": (None, None)}                          # none
    assert D.hexagon_stop(entries["t18-f7"], "t18-f7") == (
        "The only hexagon file of model t18-f7 in the Catalog (hex_fine) has hexagons that overlap, so it is not used.")
    assert [D.hexagon_stop(entries[m], m) for m in ("t12-f4", "t18-f5", "t18-f6", "t18-f8")] == [None] * 4
    assert D.hexagon_file({"pmtiles": {"hex": "", "hex_coarse": "c.pmtiles"}}) == ("hex_coarse", "c.pmtiles")
    assert D.hexagon_file({"pmtiles": "x.pmtiles"}) == (None, None) and D.hexagon_file(None) == (None, None)


def check_script_show_hexagons():
    out, _ = ok(["show", HEXAGONS, "--catalog-dir", HEXAGONS_DIR])
    assert out.splitlines()[2:] == [
        "model   family  K  layers  hexagons",
        "t12-f4  lda     4  t12-f4  hex: t12-f4.pmtiles",
        "t18-f5  lda     5  t18-f5  hex_coarse: t18-f5.pmtiles",
        "t18-f6  lda     6  t18-f6  hex: t18-f6.pmtiles",
        "t18-f7  lda     7  t18-f7  - (hex_fine only: overlapping hexagons, not used)",
        "t18-f8  lda     8  t18-f8  -"], out
    res = json.loads(ok(["show", HEXAGONS, "--catalog-dir", HEXAGONS_DIR, "--json"])[0])
    assert [(m["hexagons"], m["hexagons_not_used"]) for m in res["models"]] == [
        ({"key": "hex", "file": "t12-f4.pmtiles"}, None), ({"key": "hex_coarse", "file": "t18-f5.pmtiles"}, None),
        ({"key": "hex", "file": "t18-f6.pmtiles"}, None), (None, "hex_fine"), (None, None)]


def check_script_show_genes():
    out, _ = ok(["show", "toy-single", "--catalog-dir", SINGLE_DIR, "--genes", "UMOD, nphs1,NPHS3,ZZZ,ALB"])
    assert out.splitlines()[-5:] == [
        "gene UMOD: on the panel, 900 molecules",
        "gene nphs1: NOT on the panel (close spellings: NPHS1)",       # the other case comes first
        "gene NPHS3: NOT on the panel (close spellings: NPHS2, NPHS1)",
        "gene ZZZ: NOT on the panel",
        "gene ALB: on the panel, 0 molecules"], out


def check_script_show_multi_and_collection():
    out, _ = ok(["show", "toy-multi", "--catalog-dir", MULTI_DIR, "--genes", "UMOD"])
    assert out.splitlines() == [
        "Multi-sample dataset  toy-multi",
        "name      Toy Brain Samples",
        "members   toy-multi-a, toy-multi-b",
        "about     Made up.",
        "catalog   s3://toy-bucket/data/toy-multi/multi-catalog.yaml",
        "",
        "sample  dataset id",
        "a       toy-multi-a",
        "b       toy-multi-b",
        "models fitted on all Samples together: t12-f3, refmap",
        "This is a Multi-sample dataset: pick one Sample and show it by its dataset id.",
        "The genes were not looked up: show one Sample to see its panel."], out
    # the folder of a Multi-sample dataset, given by address or by link, is found without the index row
    out, _ = ok(["show", "s3://toy-bucket/data/toy-multi", "--catalog-dir", MULTI_DIR])
    assert out.startswith("catalog   s3://toy-bucket/data/toy-multi/multi-catalog.yaml\n")
    assert "a       toy-multi-a" in out
    res = json.loads(ok(["show", "toy-multi", "--catalog-dir", MULTI_DIR, "--json"])[0])
    assert res["samples"] == [{"key": "a", "id": "toy-multi-a"}, {"key": "b", "id": "toy-multi-b"}]
    assert res["shared_models"] == ["t12-f3", "refmap"] and res["members"] == ["toy-multi-a", "toy-multi-b"]
    out, _ = ok(["show", "toy-coll"])
    assert out.splitlines() == [
        "Collection  toy-coll",
        "name      Toy Kidney Collection",
        "members   toy-single, toy-dotplot, toy-regions, toy-bookmark",
        "catalog   - (a Collection has no Catalog; show one of its members)"], out
    out, _ = ok(["show", "https://main.cartoscope.app/datasets?collections=toy+kidney+collection+(v0)"])
    assert out.startswith("Collection  toy-coll-v0\n")


def check_script_stops():
    stops(["show", "toy-singel"],
          "'toy-singel' is not a Catalog address, a name in data/catalogs.json or a CartoStore id (close: "
          "toy-single).")
    stops(["show", "https://main.cartoscope.app/?bookmark=abc"],
          "https://main.cartoscope.app/?bookmark=abc is a CartoScope Bookmark link (a saved view), not a Dataset: "
          "give the dataset link (/dataset?uri=...) or the Dataset's id.")
    stops(["show", "s3://toy-bucket/data/empty", "--catalog-dir", FIX],
          "s3://toy-bucket/data/empty holds no catalog.yaml and no multi-catalog.yaml: check the address.")
    sample_dir = os.path.join(MULTI_DIR, "toy-multi-a")
    stops(["show", "toy-multi-a", "--catalog-dir", sample_dir, "--genes", "UMOD"],
          "https://toy-bucket.s3.amazonaws.com/data/toy-multi/toy-multi-a/genes_bin_counts.json could not be read "
          f"(no file genes_bin_counts.json in {sample_dir}): check the address; if it is right, the network "
          "settings of this session must allow toy-bucket.s3.amazonaws.com.")
    # an index that is not there, and the script run as a file
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = D.main(["search", "kidney", "--index", os.path.join(FIX, "nowhere")])
    assert code == 2 and err.getvalue().startswith("error: The CartoStore index file ") and \
        err.getvalue().count("\n") == 1, err.getvalue()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CARTOAGENT_LITE_INDEX=INDEX)
    r = subprocess.run([sys.executable, SCRIPT, "search", "brain", "--organism", "mouse"], capture_output=True,
                       text=True, env=env)
    assert r.returncode == 0 and r.stdout.endswith("2 Dataset(s)\n") and r.stderr == "", r.stderr
    r = subprocess.run([sys.executable, SCRIPT, "show", "toy-coll-v1"], capture_output=True, text=True, env=env)
    assert r.returncode == 2 and r.stdout == "" and r.stderr.startswith("error: 'toy-coll-v1' is not a Catalog "
                                                                         "address") and "Traceback" not in r.stderr
    r = subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and "search" in r.stdout and "collections" in r.stdout and "show" in r.stdout


CHECKS = [check_source, check_search, check_lookup, check_collection_names, check_links, check_resolve,
          check_for_script, check_unreadable]


SCRIPT_CHECKS = [check_script_families, check_script_search, check_script_collections, check_script_show_single,
                 check_script_hexagon_rule, check_script_show_hexagons, check_script_show_genes, check_script_show_multi_and_collection,
                 check_script_stops]


def main():
    with contextlib.redirect_stderr(sys.stdout):
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    for fn in SCRIPT_CHECKS:
        fn()
        print(f"  ok: {fn.__name__[len('check_'):]}")
    print(f"PASS tests/test_cartostore.py ({len(CHECKS) + len(SCRIPT_CHECKS)} checks)")


if __name__ == "__main__":
    main()
