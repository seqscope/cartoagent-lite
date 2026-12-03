#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the catalog survey). Transform: author. Standard library
#   only; offline (made-up index rows and gene count files).
"""catalog_survey: the shipped settings are read and hold every rule; each exclusion rule gives its decision and
its reason; technologies, stages, tissues and organism groups; which sets qualify and how they are ranked; the gene
count files are read once, with one line per failure; a user's settings file changes a rule; the script writes its
four files; and the rules page of the skill states every setting with its shipped value.

Run: python3 tests/test_catalog_survey.py
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(TESTS_DIR)
sys.path.insert(0, REPO_ROOT)

from cartoagent_lite import bookmark_file as bf  # noqa: E402
from cartoagent_lite import catalog_survey as S  # noqa: E402
from cartoagent_lite import miniyaml  # noqa: E402

TMP = tempfile.mkdtemp(prefix="cartoagent_lite_survey_test_")
INDEX = os.path.join(TESTS_DIR, "fixtures", "cartostore", "index")


def row(id_, platform, tissue, organism="Mouse (Mus musculus)", disease="normal", name=None, genes=300):
    return {"id": id_, "name": name or id_, "platform": platform, "tissue": tissue, "organism": organism,
            "disease": disease, "uri": f"s3://toy-bucket/data/{id_}", "yaml": "catalog.yaml",
            "N": {"n_genes": genes, "n_count": 1000.0}}


ROWS = [
    row("xen-liver-ffpe-a", "Xenium-V1", "liver", name="Liver FFPE section"),
    row("xen-liver-b", "Xenium-V1", "liver"),                              # preparation not stated
    row("xen-liver-ff-c", "Xenium-V1", "liver"),                           # FF from an id part
    row("vhd-liver-3prime-d", "VisiumHD", "liver", organism="Rattus norvegicus", genes=19000),
    row("vhd-liver-e", "VisiumHD", "liver", disease="fibrosis", genes=18000),
    row("xen-liver-tumor-f", "Xenium-V1", "liver", disease="cancer"),
    row("xen-liver-g", "Xenium-V1", "liver", name="Hepatocellular carcinoma section"),
    row("xen-heart-h", "Xenium-V1", "heart", name="Heart with the Multi-tissue Cancer Panel"),
    row("vhd-liver-p5crc", "VisiumHD", "liver", name="Normal_P5"),
    row("codex-spleen-i", "CODEX", "spleen"),
    row("ssx-spleen-j", "Seq-Scope-X", "spleen", name="Spleen proteomics"),
    row("xen-skin-k", "Xenium-V1", "skin"),                                # every channel a protein channel
    row("xen-kidney-l", "Xenium-V1", "kidney", organism="Human (Homo sapiens)"),   # RNA and protein
    row("zebra-m", "VisiumHD", "head", organism="Zebrafish (Danio rerio)"),
    row("mix-n", "VisiumHD", "liver", organism="Human + Mouse (Homo sapiens + Mus musculus)"),
    row("mer-embryo-o", "MERFISH", "embryo", name="Mouse embryo E14.5"),
    row("st-embryo-p", "Stereo-seq", "whole embryo", name="Whole embryo E16 fresh frozen"),
    row("mer-hippo-q", "MERFISH", "hippocampus"),
    row("mer-brain-fetal-r", "MERFISH", "brain", organism="Human (Homo sapiens)", name="GW20 fetal cortex"),
    row("xen-heart-s", "Xenium-V1", "heart", organism="Human (Homo sapiens)"),
    row("vhd-heart-t", "VisiumHD", "heart", organism="Macaca mulatta", genes=18000),
    row("cos-liver-u", "CosMx-SMI", "liver", genes=18900),
    row("cos-liver-v", "CosMx-SMI", "liver", genes=960),
]
GENES = {"xen-skin-k": [{"gene": "p-CD3", "count": 5}, {"gene": "p-CD8", "count": 7}],
         "xen-kidney-l": [{"gene": "NPHS2", "count": 50}, {"gene": "UMOD", "count": 70}, {"gene": "p-CD3", "count": 9}],
         "vhd-liver-3prime-d": {"Alb": {"count": 100}, "Cyp2e1": {"count": 20}}}


def settings():
    return S.load_settings()


def by_id(rows):
    return {r["dataset"]: r for r in rows}


def raises(fn):
    try:
        fn()
    except S.SurveyError as e:
        assert "\n" not in str(e) and str(e).endswith("."), str(e)
        return str(e)
    raise AssertionError("no SurveyError")


def check_settings():
    """The shipped file is read by lite's own reader, holds every key, and PyYAML reads the same values."""
    st = settings()
    assert sorted(st) == sorted(S.TOP_KEYS), sorted(st)
    assert st["minimum_technologies"] == 2 and st["ranking"]["whole_transcriptome_min_genes"] == 10000
    assert st["ranking"]["order"] == list(S.CRITERIA)
    assert st["exclude"]["protein"]["channel_prefix"] == "p-" and st["mixed_organism_mark"] == "+"
    assert st["technology"]["chemistry"][0]["label"] == "3'"
    assert st["tissue_merge"]["olfactory bulb"] == "brain" and st["same_region"][0]["value"] == "same"
    assert miniyaml.load(miniyaml.dump(st)) == st, "the settings a run writes can be given back with --settings"
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml is not None:
        with open(S.DEFAULT_SETTINGS, encoding="utf-8") as fh:
            assert yaml.safe_load(fh) == st, "PyYAML and miniyaml read the shipped settings differently"
    # a user's file replaces whole top-level keys; an unknown key is a stop
    mine = os.path.join(TMP, "mine.yaml")
    with open(mine, "w") as fh:
        fh.write("minimum_technologies: 3\ntissue_merge:\n  liver: gut\n")
    st2 = S.load_settings(mine)
    assert st2["minimum_technologies"] == 3 and st2["tissue_merge"] == {"liver": "gut"}
    assert st2["exclude"] == st["exclude"]
    with open(mine, "w") as fh:
        fh.write("min_tech: 3\n")
    assert "min_tech" in raises(lambda: S.load_settings(mine))
    assert "was not found" in raises(lambda: S.load_settings(os.path.join(TMP, "none.yaml")))
    bad = dict(st, ranking=dict(st["ranking"], order=["technologies", "luck"]))
    assert "luck" in raises(lambda: S.check_settings(bad))


def check_words():
    assert S.has("Lung Tumors", ["tumor"]) == "tumor" and S.has("normal", ["tumor"]) is None
    assert S.has("a CRC sample", None, ["crc"]) == "crc" and S.has("accrcy", None, ["crc"]) is None
    assert S.has("Rattus norvegicus", None, ["rat"]) is None and S.has("rat liver", None, ["rat"]) == "rat"
    assert S.has("embryo e14.5", None, None, [r"\be\d{1,2}(\.\d)?\b"]) and not S.has("gene", None, None, [r"\be\d"])
    assert S.id_parts("a-b_ff-C") == ["a", "b", "ff", "c"]
    assert "regular expression" in raises(lambda: S.has("x", None, None, ["("]))


def check_classify():
    st = settings()
    counts = {k: S.gene_summary(v, "p-") for k, v in GENES.items()}
    assert counts["xen-kidney-l"] == {"rna": 2, "protein": 1, "molecules": 129}
    assert counts["vhd-liver-3prime-d"] == {"rna": 2, "protein": 0, "molecules": 120}
    rows, _ = S.survey(ROWS, counts, st)
    R = by_id(rows)
    assert len(rows) == len(ROWS) and all(set(r) == set(S.SURVEY_COLUMNS) for r in rows)

    def out(i, rule, *words):
        r = R[i]
        assert (r["decision"], r["rule"]) == ("excluded", rule), r
        for w in words:
            assert w in r["reason"], r["reason"]

    out("xen-liver-tumor-f", "cancer", "disease field is 'cancer'")
    out("xen-liver-g", "cancer", "the name holds 'carcinoma'")
    out("vhd-liver-p5crc", "label conflict", "ends in 'p5crc'", "contradict")
    out("codex-spleen-i", "protein", "protein-only platform (CODEX)")
    out("ssx-spleen-j", "protein", "the name holds 'proteom'")
    out("xen-skin-k", "protein", "no RNA gene")
    out("zebra-m", "organism", "Zebrafish")
    out("mix-n", "organism", "mixed organisms")
    # a cancer panel is not a cancer sample
    assert R["xen-heart-h"]["decision"] == "included" and R["xen-heart-h"]["reason"] == "included"
    # RNA with protein channels: kept for its RNA part
    k = R["xen-kidney-l"]
    assert (k["decision"], k["n_rna_genes"], k["n_protein_channels"]) == ("included", 2, 1), k
    assert "kept for its RNA part (1 protein channels not counted)" in k["reason"]
    # a disease that is not cancer stays in, and is marked
    assert R["vhd-liver-e"]["decision"] == "included" and "not a normal sample (disease: fibrosis)" in \
        R["vhd-liver-e"]["reason"]
    # organisms, tissues, stages, technologies
    assert R["vhd-liver-3prime-d"]["organism_group"] == "mouse_rodent" and R["vhd-heart-t"]["organism_group"] == \
        "human_primate"
    assert (R["mer-hippo-q"]["tissue_given"], R["mer-hippo-q"]["tissue"]) == ("hippocampus", "brain")
    assert R["mer-embryo-o"]["tissue"] == "whole embryo" and R["mer-embryo-o"]["stage"] == "embryonic"
    assert R["mer-brain-fetal-r"]["stage"] == "fetal" and R["xen-liver-b"]["stage"] == "adult"
    tech = {i: R[i]["technology"] for i in R}
    assert tech["xen-liver-ffpe-a"] == "Xenium-V1 FFPE" and tech["xen-liver-b"] == "Xenium-V1"
    assert tech["xen-liver-ff-c"] == "Xenium-V1 FF" and tech["vhd-liver-3prime-d"] == "VisiumHD 3'"
    assert tech["vhd-liver-e"] == "VisiumHD probe" and tech["st-embryo-p"] == "Stereo-seq FF"
    assert tech["cos-liver-u"] == "CosMx-SMI WTx" and tech["cos-liver-v"] == "CosMx-SMI 1k"
    assert R["xen-liver-b"]["address"] == "s3://toy-bucket/data/xen-liver-b/catalog.yaml"
    # a gene count file that could not be read: kept, with the reason and the index's number of genes
    rows2, _ = S.survey(ROWS[:1], {"xen-liver-ffpe-a": {"error": "HTTP 404"}}, st)
    assert rows2[0]["decision"] == "included" and "gene counts not read (HTTP 404)" in rows2[0]["reason"]
    assert rows2[0]["n_rna_genes"] == "" and rows2[0]["n_genes_index"] == 300


def check_sets():
    st = settings()
    rows, sets = S.survey(ROWS, {}, st)
    key = {(s["tissue"], s["stage"], s["organism_group"]): s for s in sets}
    liver = key[("liver", "adult", "mouse_rodent")]
    # Xenium FF and FFPE are two; the Xenium Dataset with no stated preparation adds none; Visium HD 3' and probe
    assert liver["technologies"] == "CosMx-SMI 1k; CosMx-SMI WTx; VisiumHD 3'; VisiumHD probe; Xenium-V1 FF; " \
                                    "Xenium-V1 FFPE", liver["technologies"]
    assert (liver["n_technologies"], liver["n_technologies_normal"], liver["rank"]) == (6, 5, 1), liver
    assert liver["whole_transcriptome_reference"] == "yes" and liver["same_region"] == "same"
    assert liver["datasets"].split("; ") == sorted(r["id"] for r in ROWS if r["tissue"] == "liver" and r["id"] not in
                                                   ("xen-liver-tumor-f", "xen-liver-g", "vhd-liver-p5crc", "mix-n"))
    embryo = key[("whole embryo", "embryonic", "mouse_rodent")]
    heart = key[("heart", "adult", "human_primate")]
    assert embryo["qualifies"] == heart["qualifies"] == "yes" and embryo["technologies"] == "MERFISH; Stereo-seq FF"
    # 2 technologies each; both judged 'partly'; the heart set has a whole-transcriptome reference
    assert (heart["rank"], embryo["rank"]) == (2, 3), (heart["rank"], embryo["rank"])
    # human and mouse heart are never one set; one technology does not qualify
    mouse_heart = key[("heart", "adult", "mouse_rodent")]
    assert mouse_heart["qualifies"] == "no" and mouse_heart["rank"] == "" and mouse_heart["n_datasets"] == 1
    assert key[("brain", "fetal", "human_primate")]["qualifies"] == "no"
    assert [s["qualifies"] for s in sets] == sorted((s["qualifies"] for s in sets), reverse=True)
    # another order of the criteria, and another minimum, are settings
    st2 = dict(st, ranking=dict(st["ranking"], order=["same_region", "technologies"]))
    assert [s["tissue"] for s in S.survey(ROWS, {}, st2)[1][:3]] == ["liver", "heart", "whole embryo"]
    st3 = dict(st, minimum_technologies=3)
    assert [s["tissue"] for s in S.survey(ROWS, {}, st3)[1] if s["qualifies"] == "yes"] == ["liver"]
    st4 = dict(st, technology=dict(st["technology"], unstated_preparation_counts=True))
    assert "Xenium-V1; Xenium-V1 FF; Xenium-V1 FFPE" in by_id_set(S.survey(ROWS, {}, st4)[1], "liver")
    text = S.survey_markdown(rows, sets, st, "a made-up index", "the shipped settings", today="2026-01-01")
    for words in ("| 1 | liver | adult | mouse_rodent | 6 (5) | same | yes |", "### 2. heart, adult, human_primate",
                  "`s3://toy-bucket/data/xen-heart-s/catalog.yaml`", "| excluded | the id says cancer",
                  "## Sets that do not qualify", "- brain, fetal, human_primate: MERFISH (1 Dataset)"):
        assert words in text, words


def by_id_set(sets, tissue):
    return next(s["technologies"] for s in sets if s["tissue"] == tissue and s["organism_group"] == "mouse_rodent")


def check_gene_counts():
    """Each file is read once and kept; a failed read is one line and the run goes on."""
    st = settings()
    calls, said = [], []

    def fetch(url, start=None, length=None):
        calls.append(url)
        did = url.split("/")[-2]
        if did not in GENES:
            raise bf.FetchError(f"{url} could not be read (HTTP 404).", url=url, status=404)
        return json.dumps(GENES[did]).encode()

    work = os.path.join(TMP, "work")
    rows = [r for r in ROWS if r["id"] in ("xen-kidney-l", "xen-skin-k", "xen-liver-b")]
    got = S.read_gene_counts(rows, st, work, fetcher=fetch, jobs=2, note=said.append)
    assert got["xen-kidney-l"] == {"rna": 2, "protein": 1, "molecules": 129} and got["xen-skin-k"]["rna"] == 0
    assert got["xen-liver-b"] == {"error": "HTTP 404"}
    assert "https://toy-bucket.s3.amazonaws.com/data/xen-kidney-l/genes_bin_counts.json" in calls
    assert said[0] == "gene counts not read: xen-liver-b (HTTP 404)" and len(said) == 2, said
    assert said[1] == "gene counts: 3 Datasets, 0 from the working folder, 1 not read", said
    n = len(calls)
    again = S.read_gene_counts(rows, st, work, fetcher=fetch, note=said.append)
    assert again == got and len(calls) == n + 1, "only the file that failed is asked for again"
    assert "2 from the working folder" in said[-1]


def check_script():
    """The script on the made-up index of the cartostore tests: four files, and the settings used."""
    out = os.path.join(TMP, "out")
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = S.main(["--index", INDEX, "--no-gene-counts", "--out-dir", out, "--work", os.path.join(TMP, "w2"),
                       "--min-technologies", "1"])
    assert code == 0, err.getvalue()
    assert sorted(os.listdir(out)) == ["SURVEY.md", "survey.tsv", "survey_sets.tsv", "survey_settings.yaml"]
    with open(os.path.join(out, "survey.tsv")) as fh:
        lines = fh.read().splitlines()
    assert lines[0].split("\t") == list(S.SURVEY_COLUMNS) and len(lines) == 8, len(lines)
    used = miniyaml.loads_file(os.path.join(out, "survey_settings.yaml"))
    assert used["minimum_technologies"] == 1 and used["exclude"] == settings()["exclude"]
    with open(os.path.join(out, "SURVEY.md")) as fh:
        assert "--min-technologies 1" in fh.read()
    assert "Datasets included" in buf.getvalue()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        code = S.main(["--index", os.path.join(TMP, "no-index"), "--no-gene-counts", "--out-dir", out])
    assert code == 2 and err.getvalue().startswith("error: ") and err.getvalue().count("\n") == 1, err.getvalue()


def check_rules_page():
    """The rules page of the skill names every setting and states the shipped values."""
    st = settings()
    with open(os.path.join(REPO_ROOT, "skills", "catalog-survey", "reference", "rules.md"), encoding="utf-8") as fh:
        page = fh.read()
    for key in S.TOP_KEYS:
        assert f"`{key}" in page, f"rules.md does not name the setting {key}"
    C, P, T, R = st["exclude"]["cancer"], st["exclude"]["protein"], st["technology"], st["ranking"]
    listed = (C["words"] + C["whole_words"] + C["not_the_sample"] + C["id_last_part_words"] + P["platforms"]
              + P["name_words"] + [P["channel_prefix"]] + list(st["tissue_merge"]) + list(st["tissue_merge"].values())
              + [g["group"] for g in st["organism_groups"]]
              + [w for g in st["organism_groups"] for w in g.get("words", []) + g.get("whole_words", [])]
              + [s["stage"] for s in st["stages"]] + [c["label"] for c in T["chemistry"]]
              + [c["platform"] for c in T["chemistry"]] + [p["label"] for p in T["preparation"]]
              + R["order"] + R["normal_disease"] + list(st["known_structures"])
              + [str(st["minimum_technologies"]), str(R["whole_transcriptome_min_genes"]), st["gene_counts_file"],
                 "15000", f"{len(st['same_region'])} sets judged"])
    for word in listed:
        assert str(word) in page, f"rules.md does not state the shipped value {word!r}"
    for sub in ("exclude.cancer.not_the_sample", "exclude.cancer.id_last_part_words", "exclude.protein.platforms",
                "exclude.protein.channel_prefix", "technology.chemistry", "technology.preparation",
                "technology.unstated_preparation_counts", "ranking.order", "ranking.whole_transcriptome_min_genes",
                "ranking.same_region_points", "ranking.normal_disease"):
        assert f"`{sub}`" in page, sub
        node = st
        for part in sub.split("."):
            node = node[part]


CHECKS = [check_settings, check_words, check_classify, check_sets, check_gene_counts, check_script,
          check_rules_page]


def main():
    try:
        for fn in CHECKS:
            fn()
            print(f"  ok: {fn.__name__[len('check_'):]}")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print(f"PASS tests/test_catalog_survey.py ({len(CHECKS)} checks)")


if __name__ == "__main__":
    main()
