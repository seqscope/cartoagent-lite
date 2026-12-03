#!/usr/bin/env python3
# Provenance: authored for cartoagent-lite 2026-12-02 (the catalog survey). Transform: author. Standard library
#   only; offline (made-up index rows and gene count files).
"""catalog_survey: the shipped settings are read and hold every rule; each exclusion rule gives its decision and
its reason; technologies, stages, tissues and organism groups; which sets qualify and how they are ranked; the gene
count files are read once, with one line per failure; a user's settings file changes a rule; a Dataset whose stage
is not stated is marked and goes with the adult ones, a postnatal day is not adult; likely duplicate deposits are
marked and kept; sections of one part of an organ are counted apart; the Datasets of the ranked sets come first;
the script writes its four files; and the rules page of the skill states every setting with its shipped value.

Run: python3 tests/test_catalog_survey.py
"""

import contextlib
import io
import itertools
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


COUNTS = itertools.count(1000)   # every made-up Dataset has its own molecule count: none is a likely copy


def row(id_, platform, tissue, organism="Mouse (Mus musculus)", disease="normal", name=None, genes=300):
    return {"id": id_, "name": name or id_, "platform": platform, "tissue": tissue, "organism": organism,
            "disease": disease, "uri": f"s3://toy-bucket/data/{id_}", "yaml": "catalog.yaml",
            "N": {"n_genes": genes, "n_count": float(next(COUNTS))}}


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
    assert st["ranking"]["order"] == list(S.CRITERIA[:5]) and "technologies_whole_organ" in S.CRITERIA
    assert st["stages"][-1] == {"stage": "not stated"} and st["stage_not_stated_grouped_with"] == "adult"
    assert st["likely_duplicates"]["same"] == ["platform", "organism", "tissue", "n_rna_genes", "n_molecules"]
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
    assert S.has("embryo e14.5", None, None, [r"\be\d{1,2}(\.\d)?\b"]) == "e14.5", "a pattern gives the text it found"
    assert not S.has("gene", None, None, [r"\be\d"])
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
    assert R["xen-heart-h"]["decision"] == "included" and R["xen-heart-h"]["reason"] == \
        "included; stage not stated in the name or id: put with the adult Datasets"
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
    assert R["mer-brain-fetal-r"]["stage"] == "fetal" and R["mer-brain-fetal-r"]["stage_from"] == "fetal"
    assert (R["xen-liver-b"]["stage"], R["xen-liver-b"]["stage_from"], R["xen-liver-b"]["set_stage"]) == \
        ("not stated", "", "adult")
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


STAGE_ROWS = [
    row("xen-brain-d5", "Xenium-V1", "brain", name="Mouse Brain (day 5) FFPE sample, control"),
    row("mer-brain-p7", "MERFISH", "brain", name="Mouse brain P7 coronal"),
    row("vhd-brain-pnd", "VisiumHD", "brain", name="Mouse brain PND10"),
    row("xen-brain-adult-3d", "Xenium-V1", "brain", name="Adult mouse brain 3 days after injury"),
    row("cos-brain-18mo", "CosMx-SMI", "brain", name="Mouse brain from 18mo old mice"),
    row("vhd-brain-8wk", "VisiumHD", "brain", name="Mouse Brain (B6, 8wk)"),
    row("ste-brain-3wk", "Stereo-seq", "brain", name="Mouse brain, 3 week treatment"),
    row("xen-liver-p3", "Xenium-V1", "liver", organism="Human (Homo sapiens)", name="Liver of patient P3"),
    row("xen-colon-p5", "Xenium-V1", "colon", organism="Human (Homo sapiens)", name="Sample Normal_P5"),
    row("xen-pup-1day", "Xenium-V1", "whole pup", name="Whole Mouse Pup (1 day)"),
]


def check_stages():
    """A stage read from the name or id gives its text; a day after birth past the first is postnatal, not adult;
    "P7" is postnatal only for rodents; a stage not stated is marked and goes with the adult Datasets, or forms sets
    of its own when the setting is empty."""
    st = settings()
    rows, sets = S.survey(STAGE_ROWS, {}, st)
    R = by_id(rows)
    got = {i: (R[i]["stage"], R[i]["stage_from"]) for i in R}
    assert got["xen-brain-d5"] == ("postnatal", "day 5"), got["xen-brain-d5"]
    assert got["mer-brain-p7"] == ("postnatal", "p7") and got["vhd-brain-pnd"] == ("postnatal", "pnd10"), got
    assert got["xen-brain-adult-3d"] == ("adult", "adult"), "an adult treated 3 days ago stays adult"
    assert got["cos-brain-18mo"] == ("adult", "18mo old") and got["vhd-brain-8wk"] == ("adult", "8wk"), got
    assert got["ste-brain-3wk"] == ("not stated", ""), "3 weeks of treatment is not an age"
    assert got["xen-liver-p3"] == ("not stated", ""), "P3 of a human name is a patient"
    assert got["xen-colon-p5"] == ("not stated", "") and got["xen-pup-1day"] == ("neonate", "pup"), got
    assert "stage postnatal (the name or id holds 'day 5')" in R["xen-brain-d5"]["reason"]
    assert R["xen-brain-d5"]["set_stage"] == "postnatal" and R["ste-brain-3wk"]["set_stage"] == "adult"
    key = {(s["tissue"], s["stage"]): s for s in sets}
    assert key[("brain", "postnatal")]["n_datasets"] == 3 and key[("brain", "adult")]["n_datasets"] == 4
    assert key[("brain", "adult")]["n_stage_not_stated"] == 1, key[("brain", "adult")]
    text = S.survey_markdown(rows, sets, st, "x", "y", today="2026-01-01")
    assert "Stage: 3 of the 10 included Datasets state no stage" in text and "put with the adult" in text
    # with the setting empty, a stage that is not stated forms sets of its own
    own = dict(st, stage_not_stated_grouped_with="")
    rows2, sets2 = S.survey(STAGE_ROWS, {}, own)
    key2 = {(s["tissue"], s["stage"]): s for s in sets2}
    assert key2[("brain", "adult")]["n_datasets"] == 3 and key2[("brain", "not stated")]["n_datasets"] == 1
    assert "stage not stated in the name or id" in by_id(rows2)["ste-brain-3wk"]["reason"]
    assert "put with" not in by_id(rows2)["ste-brain-3wk"]["reason"]
    # a settings file of an older run (its stages end with adult, and it has none of the newer keys) still runs
    # and groups as it did then
    old = os.path.join(TMP, "old.yaml")
    with open(old, "w") as fh:
        fh.write("stages:\n  - stage: neonate\n    words: [1 day]\n  - stage: adult\n")
    st_old = S.load_settings(old)
    rows3, sets3 = S.survey(STAGE_ROWS, {}, st_old)
    R3 = by_id(rows3)
    assert (R3["xen-brain-d5"]["stage"], R3["xen-brain-d5"]["set_stage"]) == ("adult", "adult")
    # ... and its summary does not say "marked 'not stated'": the column stage says adult there
    text3 = S.survey_markdown(rows3, sets3, st_old, "x", "y", today="2026-01-01")
    assert "marked 'not stated'" not in text3 and "only the empty column stage_from" in text3, text3
    assert "marked 'not stated' in the column stage" in text
    assert "They form sets of their own (stage 'not stated')." in S.survey_markdown(rows2, sets2, own, "x", "y")
    # the setting names a stage of the settings, or is empty; a stage rule has only keys the script knows
    assert "adlut" in raises(lambda: S.check_settings(dict(st, stage_not_stated_grouped_with="adlut")))
    bad = dict(st, stages=st["stages"][:-1] + [{"stage": "not stated", "unless_word": ["x"]}])
    assert "unless_word" in raises(lambda: S.check_settings(bad))


def check_stage_words():
    """What the stage rules read, and what they must not read: a postnatal day 10 or a 21-day-old mouse is not a
    neonate; P and a number is not a day when it is a gene, a slide, a panel or P56; a day after a treatment, of an
    organoid or after transplant, and a gestational week, are not an age after birth; the reason says which rule
    was skipped and why."""
    st = settings()
    mouse, human = "mouse_rodent", "human_primate"
    want = {("Mouse Brain postnatal day 10", mouse): "postnatal",
            ("Mouse Brain postnatal day 14 FFPE", mouse): "postnatal",
            ("Mouse brain postnatal day 1", mouse): "neonate",
            ("Mouse Brain (21 days old)", mouse): "postnatal",
            ("Mouse brain 21 day old", mouse): "postnatal",
            ("Mouse 1-day-old brain", mouse): "neonate",
            ("Mouse liver p53 knockout", mouse): "not stated",
            ("mouse-liver-p53-ko", mouse): "not stated",
            ("Mouse kidney p21 reporter", mouse): "not stated",
            ("Mouse brain, slide P2", mouse): "not stated",
            ("Mouse brain panel P1 5K", mouse): "not stated",
            ("Mouse brain P56", mouse): "not stated",
            ("Mouse brain P0", mouse): "neonate",
            ("Mouse brain P1 coronal", mouse): "neonate",
            ("Mouse brain P14", mouse): "postnatal",
            ("Mouse kidney day 14 after ischemia", mouse): "not stated",
            ("Human kidney biopsy day 7 after transplant", human): "not stated",
            ("Human colon organoid day 30", human): "not stated",
            ("Mouse colon organoid day 30", mouse): "not stated",
            ("Mouse brain day 56", mouse): "adult",
            ("Mouse brain 8-week-old", mouse): "adult",
            ("Mouse brain 1mo old", mouse): "postnatal",
            ("Mouse brain 3 weeks old", mouse): "postnatal",
            ("Human heart 12 weeks post conception", human): "fetal",
            ("Human heart 8 weeks", human): "not stated",
            ("Human brain 18mo old", human): "not stated"}
    got = {k: S.stage_of(k[0], "", st, k[1])[0] for k in want}
    wrong = {k[0]: (got[k], v) for k, v in want.items() if got[k] != v}
    assert not wrong, f"(got, wanted): {wrong}"
    skipped = []
    assert S.stage_of("Mouse kidney day 14 after ischemia", "", st, mouse, skipped) == ("not stated", "")
    assert skipped == [("postnatal", "day 14", "after")], skipped
    r = S.classify(row("vhd-kidney-d14", "VisiumHD", "kidney", name="Mouse kidney day 14 after ischemia"), None, st)
    assert "'day 14' is not read as the stage postnatal, since the name or id also holds 'after'" in r["reason"], r


DUP_ROWS = [dict(row("cos-brain-a", "CosMx-SMI", "brain", genes=960), N={"n_genes": 960, "n_count": 500.0}),
            dict(row("cos-brain-b", "CosMx-SMI", "brain", genes=960), N={"n_genes": 960, "n_count": 500.0}),
            dict(row("cos-brain-c", "CosMx-SMI", "hippocampus", genes=960), N={"n_genes": 960, "n_count": 500.0}),
            dict(row("cos-brain-d", "CosMx-SMI", "brain", genes=960), N={"n_genes": 960, "n_count": 501.0}),
            dict(row("cos-brain-e", "CosMx-SMI", "brain", genes=960, disease="glioma"),
                 N={"n_genes": 960, "n_count": 500.0}),
            dict(row("xen-brain-f", "Xenium-V1", "brain", genes=960), N={"n_genes": 960, "n_count": 500.0}),
            dict(row("cos-brain-rat", "CosMx-SMI", "brain", genes=960, organism="Rattus norvegicus"),
                 N={"n_genes": 960, "n_count": 500.0}),
            dict(row("xen-brain-g", "Xenium-V1", "brain", genes=300), N={"n_genes": 300, "n_count": 0}),
            dict(row("xen-brain-h", "Xenium-V1", "brain", genes=300), N={"n_genes": 300, "n_count": 0}),
            row("pix-ob-i", "Pixel-seq", "brain", name="Pixel-seq Mouse Olfactory Bulb"),
            row("ste-ob-j", "Stereo-seq", "olfactory bulb", name="Stereo-seq bulb fresh frozen"),
            row("ste-brain-k", "Stereo-seq", "brain", name="Stereo-seq half brain fresh frozen")]


def check_duplicates_and_parts():
    """Datasets that agree on platform, tissue, genes and molecules are marked as likely copies of each other (a
    molecule count of 0 never agrees) and none is dropped; a section of one part of an organ counts in its set but
    not among the technologies that hold the whole organ; the Datasets of the ranked sets come first."""
    st = settings()
    rows, sets = S.survey(DUP_ROWS, {}, st)
    R = by_id(rows)
    assert R["cos-brain-a"]["likely_duplicates"] == "cos-brain-b, cos-brain-c, cos-brain-e", R["cos-brain-a"]
    assert R["cos-brain-e"]["decision"] == "excluded" and R["cos-brain-e"]["likely_duplicates"]
    assert "likely the same deposit as cos-brain-b, cos-brain-c, cos-brain-e" in R["cos-brain-a"]["reason"]
    assert R["cos-brain-d"]["likely_duplicates"] == "" and R["xen-brain-f"]["likely_duplicates"] == ""
    assert R["cos-brain-rat"]["likely_duplicates"] == "", "another organism is not a copy"
    assert R["xen-brain-g"]["likely_duplicates"] == "", "a molecule count of 0 is not a match"
    brain = next(s for s in sets if s["tissue"] == "brain")
    assert brain["n_datasets"] == 11 and brain["n_likely_extra_copies"] == 2, brain
    # the olfactory bulb by its tissue field, and by its name
    assert R["ste-ob-j"]["organ_part"] == "olfactory bulb" and R["pix-ob-i"]["organ_part"] == "olfactory bulb"
    assert R["cos-brain-c"]["organ_part"] == "hippocampus" and R["ste-brain-k"]["organ_part"] == ""
    assert "a section of one part of the brain (olfactory bulb)" in R["pix-ob-i"]["reason"]
    assert brain["n_technologies"] == 4 and brain["n_technologies_whole_organ"] == 3, brain
    assert brain["technologies_part_only"] == "Pixel-seq", brain
    text = S.survey_markdown(rows, sets, st, "x", "y", today="2026-01-01")
    assert "| 4 (4) |" in text and "| 3 (one part only: Pixel-seq) |" in text
    assert "## Likely duplicate deposits" in text and "- cos-brain-a, cos-brain-b, cos-brain-c, cos-brain-e" in text
    # the sentence that explains the column names the columns of the setting, whatever they are
    assert "another one of the set on platform, organism, tissue, number of genes, number of molecules" in text
    st_dup = dict(st, likely_duplicates={"same": ["platform", "n_molecules"]})
    text2 = S.survey_markdown(*S.survey(DUP_ROWS, {}, st_dup), st_dup, "x", "y", today="2026-01-01")
    assert "another one of the set on platform, number of molecules (setting" in text2
    assert "platform, tissue, number of genes and number of molecules" not in text + text2
    # a summary page shows the first 12 columns of a table: the new counts are among them
    for col in ("n_technologies_whole_organ", "n_stage_not_stated", "n_likely_extra_copies", "same_region"):
        assert S.SET_COLUMNS.index(col) < 12, col
    for col in ("stage", "set_stage", "organ_part", "likely_duplicates", "decision"):
        assert S.SURVEY_COLUMNS.index(col) < 12, col
    assert "one part only: olfactory bulb" in text
    # the whole-organ count can rank the sets; a column the rule does not know is a stop
    assert "technologies_whole_organ" in S.CRITERIA
    st2 = dict(st, ranking=dict(st["ranking"], order=["technologies_whole_organ"]))
    S.check_settings(st2)
    bad = dict(st, likely_duplicates={"same": ["platform", "size"]})
    assert "size" in raises(lambda: S.survey(DUP_ROWS, {}, bad))
    # the included Datasets of the ranked sets come first, in rank order
    rows3, sets3 = S.survey(ROWS, {}, st)
    ranks = [r["set_rank"] for r in rows3]
    n = sum(1 for x in ranks if x != "")
    assert ranks[:n] == sorted(ranks[:n]) and all(x == "" for x in ranks[n:]) and ranks[0] == 1, ranks
    assert rows3[0]["tissue"] == "liver" and rows3[-1]["set_rank"] == ""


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
              + [w for v in st["part_of_organ"].values() for w in v.get("tissue_given", []) + v.get("name_words", [])]
              + list(st["part_of_organ"]) + st["likely_duplicates"]["same"]
              + [st["stage_not_stated_grouped_with"], "day", "P7", "PND"]
              + [c["platform"] for c in T["chemistry"]] + [p["label"] for p in T["preparation"]]
              + R["order"] + R["normal_disease"] + list(st["known_structures"])
              + [str(st["minimum_technologies"]), str(R["whole_transcriptome_min_genes"]), st["gene_counts_file"],
                 "15000", f"{len(st['same_region'])} sets judged"])
    for word in listed:
        assert str(word) in page, f"rules.md does not state the shipped value {word!r}"
    for sub in ("exclude.cancer.not_the_sample", "exclude.cancer.id_last_part_words", "exclude.protein.platforms",
                "exclude.protein.channel_prefix", "technology.chemistry", "technology.preparation",
                "technology.unstated_preparation_counts", "ranking.order", "ranking.whole_transcriptome_min_genes",
                "likely_duplicates.same", "part_of_organ",
                "ranking.same_region_points", "ranking.normal_disease"):
        assert f"`{sub}`" in page, sub
        node = st
        for part in sub.split("."):
            node = node[part]


CHECKS = [check_settings, check_words, check_classify, check_sets, check_stages, check_stage_words,
          check_duplicates_and_parts,
          check_gene_counts, check_script, check_rules_page]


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
